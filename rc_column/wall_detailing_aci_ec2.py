"""Kiểm tra cấu tạo & ρmin vách ACI 318-19 + EC2 EN 1992-1-1 — lát A2.

Điều khoản đã đối chiếu văn bản thật (SI edition cho ACI):
- ACI Table 11.6.1 (cast-in-place, deformed bars; dạng SI đã
  verify từ ACI 318M-19 SI tr.172): bar ≤ No.16 (16 mm) và
  fy ≥ 420 MPa -> ρl = 0,0012, ρt = 0,0020; bar ≤ No.16 và
  fy < 420 MPa -> 0,0015/0,0025; bar > No.16 (mọi fy) ->
  0,0015/0,0025; precast 0,0010/0,0010 (app chỉ làm cast-in-place
  nên không áp hàng precast). Ngưỡng chọn bảng hay §11.6.2:
  Vu ≤ 0,04·φ·αc·λ·√f'c·Acv (SI — xem ghi chú lệch 0,04 vs 0,5
  của bản inch-pound trong wall_shear_aci_ec2.py).
- ACI §11.6.2: khi Vu > ngưỡng trên: ρl ≥ max(0,0025 +
  0,5(2,5 − hw/lw)(ρt − 0,0025); 0,0025), "need not exceed ρt
  required for strength by 11.5.4.3" — app áp: ρl_req =
  min(max(formula; 0,0025); ρt_req_strength), ρt ≥ 0,0025.
- ACI §11.7.2.1: khoảng cách thép dọc ≤ min(3h, 450 mm); nếu
  cần thép cắt cho sức bền trong MP thì ≤ lw/3 (giới hạn lw/3
  áp cho thép DỌC). Không có giới hạn riêng cho bước thép ngang
  trong §11.7 — app ghi hạng spacing_h dạng info (ok = None),
  KHÔNG tự bịa giới hạn.
- ACI §18.10.2.1 (tường đặc biệt): ρl, ρt ≥ 0,0025; trừ khi
  Vu ≤ 0,083·λ·√f'c·Acv thì ρt được giảm về §11.6; khoảng cách
  mỗi phương ≤ 450 mm.
- ACI §18.10.2.2: hai lớp lưới (cả 2 phương) khi
  Vu > 0,17·λ·√f'c·Acv hoặc hw/lw ≥ 2,0.
- ACI §18.10.4.3: thép phân bố 2 phương; hw/lw ≤ 2,0 thì ρl ≥ ρt.
- EC2 §9.6.2: As,vmin = 0,002·Ac (khuyến nghị), As,vmax =
  0,04·Ac ngoài vùng nối; (2) khi thép tối thiểu chi phối, một
  nửa ở mỗi mặt; (3) bước thép đứng ≤ min(3t, 400 mm).
- EC2 §9.6.3: (1) thép ngang ≥ max(25% thép đứng, 0,001·Ac)
  ở mỗi mặt; (2) bước thép ngang ≤ 400 mm. ÁP DỤNG CỦA APP:
  điều khoản viết cho diện tích tuyệt đối trên chiều cao; app
  kiểm theo tỷ lệ trên bề dày (per unit height): ρh =
  (layers_h·Ah/s_h)/tw ≥ max(0,25·ρv; 0,001) — ghi rõ là áp
  dụng, không phải chữ điều khoản.
- EC2 §9.6.4: (1) giằng ngang khi tổng thép đứng 2 mặt > 0,02·Ac
  (theo §9.5.3); (2) 4 giằng/m² khi thép chính sát mặt. App
  không có input giằng -> hạng info ok = None (không tính vào
  ok_detail), chỉ báo ngưỡng có kích hoạt hay không.

Shape trả về giống hệt TCVN (wall_detailing.py): {"items": [...],
"ok": True/False/None, "note": ...}; mỗi item {"key", "title",
"clause", "value", "req", "ok", "note", "mandatory"}.
ok = True khi mọi hạng BẮT BUỘC đều True; hạng ok = None không
tính vào ok_detail. ok_detail RIÊNG, không gộp vào ok_all của
engine (quyết Q2).
"""

import math

from .sections import bar_area

BAR_NO5_MM = 16.0      # No.5 = 16 mm (quy ước repo)
FY_THRESHOLD = 420.0   # 60.000 psi = 420 MPa (Table 11.6.1)
ACI_SPACING_MAX = 450.0
ACI_1810_RHO = 0.0025
ACI_1810_EXC_COEF = 0.083
ACI_1810_TWO_CURTAIN_COEF = 0.17
ACI_116_COEF = 0.04    # SI (xem ghi chú đầu wall_shear_aci_ec2)
EC2_RHO_V_MIN = 0.002
EC2_RHO_V_MAX = 0.04
EC2_RHO_H_MIN = 0.001
EC2_RHO_H_RATIO = 0.25
EC2_SPACING_V_MAX = 400.0
EC2_SPACING_H_MAX = 400.0
EC2_LINKS_TRIGGER = 0.02  # §9.6.4(1): As_vert > 0,02·Ac


def _norm_bars(rebars):
    """Chuẩn hoá danh sách thép thành (x, y, dia_mm)."""
    out = []
    for rb in (rebars or []):
        try:
            x = float(getattr(rb, "x", 0.0) or 0.0)
            y = float(getattr(rb, "y", 0.0) or 0.0)
            d = float(getattr(rb, "dia", 0.0) or 0.0)
        except Exception:
            continue
        if d > 0:
            out.append((x, y, d))
    return out


def _rot_vec(x, y, deg):
    rad = math.radians(float(deg or 0))
    c, s = math.cos(rad), math.sin(rad)
    return (x * c - y * s, x * s + y * c)


def _bar_coords_in_plane(sec, axis_in, rot_deg):
    """Tọa độ thép đứng dọc trục trong MP (đã xoay), như TCVN."""
    bars = _norm_bars(getattr(sec, "rebars", []) or [])
    us = []
    for (x, y, d) in bars:
        rx, ry = _rot_vec(x, y, rot_deg)
        us.append((rx if str(axis_in) == "x" else ry, d))
    return us


def _as_vert(us):
    return sum(bar_area(d) for (_u, d) in us)


def _max_gap(us):
    uniq = sorted({round(u, 6) for (u, _d) in us})
    if len(uniq) < 2:
        return None
    return max(uniq[i + 1] - uniq[i] for i in range(len(uniq) - 1))


def _ok(items):
    mand = [it for it in items if it.get("mandatory")]
    if not mand:
        return None
    vals = [it.get("ok") for it in mand]
    if all(v is True for v in vals):
        return True
    if any(v is False for v in vals):
        return False
    return None


def check_wall_detailing_aci(winp, *, sec, meta, Ag, Lw, tw, h0_in,
                             axis_in="x", rot_deg=0, Vu=None,
                             shear_in=None, fc_MPa=None, fy_MPa=None,
                             fyt_MPa=None, special=False,
                             rho_t_req_strength=None):
    """Cấu tạo & ρmin vách ACI (ordinary §11.6/§11.7 hoặc special
    §18.10.2/§18.10.4.3). Vu: lực cắt phân tích chưa nhân Ve
    (kN) — ngưỡng Table 11.6.1/§18.10.2 dùng Vu phân tích.
    rho_t_req_strength: ρt cần cho sức bền theo §11.5.4.3 (để
    áp "need not exceed" cho ρl §11.6.2); None thì không áp.
    shear_in: dict cắt trong MP (để lấy αc/Acv nếu fc không truyền
    trực tiếp). fc/fy/fyt: MPa.
    """
    Lw = float(Lw)
    tw = float(tw)
    Ag = float(Ag)
    items = []
    us = _bar_coords_in_plane(sec, axis_in, rot_deg)
    As_vert = _as_vert(us)
    rho_l = As_vert / Ag if Ag > 0 else 0.0

    dia_v = float(getattr(winp, "dia_v", 0.0) or 0.0)
    per_dia = float(getattr(winp, "per_dia", 0.0) or 0.0)
    if str(getattr(winp, "steel_mode", "") or "") == "perimeter":
        dia_bar = per_dia if per_dia > 0 else dia_v
    else:
        dia_bar = dia_v if dia_v > 0 else per_dia
    # Đường kính bar dùng cho Table 11.6.1: lấy đường kính thép
    # dọc lớn nhất trong vùng kiểm tra khi xác định được; nếu
    # không có thanh nào thì lấy hàng bảo thủ (0,0015/0,0025).
    dia_max = max((d for (_u, d) in us), default=0.0)
    dia_table = dia_max if dia_max > 0 else dia_bar
    fy = float(fy_MPa) if fy_MPa is not None else 0.0
    fyt = float(fyt_MPa) if fyt_MPa is not None else fy

    dia_h = float(getattr(winp, "dia_h", 0.0) or 0.0)
    s_h = float(getattr(winp, "s_h", 0.0) or 0.0)
    layers_h = int(getattr(winp, "layers_h", 0) or 0)
    rho_t = (layers_h * bar_area(dia_h) / s_h / tw
             if s_h > 0 and dia_h > 0 and tw > 0 else 0.0)

    h_total = float(getattr(winp, "h_total", 0.0) or 0.0)
    hw_lw = h_total / Lw if Lw > 0 and h_total > 0 else 0.0

    # --- αc, Acv, ngưỡng Vu (cần cho các điều khoản sau) ---
    fc = float(fc_MPa) if fc_MPa is not None else 0.0
    parts = (shear_in or {}).get("parts") or {}
    alpha_c = parts.get("alpha_c")
    acv = parts.get("Acv")
    if acv is None:
        acv = tw * Lw
    if alpha_c is None:
        from .wall_shear_aci_ec2 import aci_alpha_c
        alpha_c = aci_alpha_c(h_total, Lw,
                              None, Ag)
    phi = 0.75
    thr_116 = (ACI_116_COEF * phi * float(alpha_c) * 1.0
               * math.sqrt(max(fc, 0.0)) * float(acv) / 1000.0)  # kN
    vu = float(Vu) if Vu is not None else 0.0

    # --- (a) ρl / ρt: Table 11.6.1 (ordinary) hoặc §18.10.2.1 ---
    if dia_table > 0 and dia_table <= BAR_NO5_MM and fy >= FY_THRESHOLD:
        rho_l_min, rho_t_min = 0.0012, 0.0020
        row = (f"bar ≤ No.16 ({dia_table:.0f} mm) & fy ≥ 420 MPa")
    else:
        rho_l_min, rho_t_min = 0.0015, 0.0025
        row = (f"bar {dia_table:.0f} mm / fy {fy:.0f} MPa — hàng "
               f"bảo thủ Table 11.6.1")
    if special:
        # §18.10.2.1: ρl, ρt ≥ 0,0025; ρt được giảm về §11.6 khi
        # Vu ≤ 0,083·λ·√f'c·Acv.
        exc = 0.083 * 1.0 * math.sqrt(max(fc, 0.0)) * float(acv) / 1000.0
        if vu <= exc:
            rho_t_req = rho_t_min
            exc_note = (f"Vu = {vu:.0f} ≤ 0,083·λ·√f'c·Acv = "
                        f"{exc:.0f} kN -> ρt theo §11.6 "
                        f"({rho_t_min:.4f}).")
        else:
            rho_t_req = ACI_1810_RHO
            exc_note = (f"Vu = {vu:.0f} > 0,083·λ·√f'c·Acv = "
                        f"{exc:.0f} kN -> ρt ≥ 0,0025.")
        items.append({
            "key": "rho_l", "title": "Hàm lượng thép đứng ρl",
            "clause": "ACI 318-19 §18.10.2.1",
            "value": rho_l, "req": ACI_1810_RHO,
            "ok": bool(rho_l >= ACI_1810_RHO), "mandatory": True,
            "note": (f"ρl = As_vert/Ag = {As_vert:.0f}/{Ag:.0f} = "
                     f"{rho_l:.5f} ≥ 0,0025."),
        })
        items.append({
            "key": "rho_t", "title": "Hàm lượng thép ngang ρt",
            "clause": "ACI 318-19 §18.10.2.1",
            "value": rho_t, "req": rho_t_req,
            "ok": bool(rho_t >= rho_t_req), "mandatory": True,
            "note": (f"ρt = (layers_h·Ah/s_h)/tw = "
                     f"({layers_h}·{bar_area(dia_h):.0f}/{s_h:.0f})/"
                     f"{tw:.0f} = {rho_t:.5f}. {exc_note}"),
        })
    else:
        if vu <= thr_116:
            # Table 11.6.1.
            items.append({
                "key": "rho_l", "title": "Hàm lượng thép đứng ρl",
                "clause": "ACI 318-19 Table 11.6.1",
                "value": rho_l, "req": rho_l_min,
                "ok": bool(rho_l >= rho_l_min), "mandatory": True,
                "note": (f"Vu = {vu:.0f} ≤ 0,04·φ·αc·λ·√f'c·Acv = "
                         f"{thr_116:.0f} kN -> áp Table 11.6.1 "
                         f"({row}): ρl ≥ {rho_l_min:.4f}. "
                         f"ρl = {rho_l:.5f}. (Hệ số 0,04 bản SI; "
                         f"bản inch-pound in 0,5 — xem ghi chú "
                         f"wall_shear_aci_ec2.)"),
            })
            items.append({
                "key": "rho_t", "title": "Hàm lượng thép ngang ρt",
                "clause": "ACI 318-19 Table 11.6.1",
                "value": rho_t, "req": rho_t_min,
                "ok": bool(rho_t >= rho_t_min), "mandatory": True,
                "note": (f"ρt = {rho_t:.5f} ≥ {rho_t_min:.4f} "
                         f"(Table 11.6.1, {row})."),
            })
        else:
            # §11.6.2.
            rho_l_formula = max(
                0.0025 + 0.5 * (2.5 - hw_lw) * (rho_t - 0.0025), 0.0025)
            rho_l_req = rho_l_formula
            cap_note = ""
            if rho_t_req_strength is not None:
                rho_l_req = min(rho_l_req, float(rho_t_req_strength))
                cap_note = (f" Áp \"need not exceed ρt required "
                            f"for strength by 11.5.4.3\": "
                            f"ρl_req kẹp về {rho_l_req:.5f}.")
            items.append({
                "key": "rho_l", "title": "Hàm lượng thép đứng ρl",
                "clause": "ACI 318-19 §11.6.2",
                "value": rho_l, "req": rho_l_req,
                "ok": bool(rho_l >= rho_l_req), "mandatory": True,
                "note": (f"Vu = {vu:.0f} > 0,04·φ·αc·λ·√f'c·Acv = "
                         f"{thr_116:.0f} kN -> áp §11.6.2: ρl ≥ max("
                         f"0,0025 + 0,5(2,5 − hw/lw)(ρt − 0,0025); "
                         f"0,0025) = {rho_l_formula:.5f} (hw/lw = "
                         f"{hw_lw:.2f}, ρt = {rho_t:.5f})."
                         f"{cap_note} ρl = {rho_l:.5f}."),
            })
            items.append({
                "key": "rho_t", "title": "Hàm lượng thép ngang ρt",
                "clause": "ACI 318-19 §11.6.2",
                "value": rho_t, "req": 0.0025,
                "ok": bool(rho_t >= 0.0025), "mandatory": True,
                "note": (f"§11.6.2: ρt ≥ 0,0025. ρt = {rho_t:.5f}."),
            })

    # --- (b) Khoảng cách thép đứng (§11.7.2.1; special + §18.10.2.1) ---
    max_gap = _max_gap(us)
    lim_v = min(3.0 * tw, ACI_SPACING_MAX)
    shear_reinf_req = False
    if parts.get("Vn_conc") is not None and fc > 0:
        # Cần thép cắt cho sức bền trong MP khi Vd > φ·αc·λ·√f'c·Acv.
        cap_conc = (phi * float(alpha_c) * 1.0
                    * math.sqrt(fc) * float(acv) / 1000.0)
        shear_reinf_req = bool(vu > cap_conc)
    if shear_reinf_req:
        lim_v = min(lim_v, Lw / 3.0)
    if max_gap is None:
        items.append({
            "key": "spacing_v", "title": "Khoảng cách thép đứng",
            "clause": "ACI 318-19 §11.7.2.1",
            "value": None, "req": lim_v,
            "ok": None, "mandatory": True,
            "note": ("Chỉ có < 2 vị trí thép đứng phân biệt nên "
                     "không đo được khoảng cách lớn nhất."),
        })
    else:
        lw3_note = (f"; cần thép cắt cho sức bền trong MP nên thêm "
                    f"giới hạn lw/3 = {Lw / 3.0:.0f} mm"
                    if shear_reinf_req else "")
        items.append({
            "key": "spacing_v", "title": "Khoảng cách thép đứng",
            "clause": "ACI 318-19 §11.7.2.1"
                      + (" + §18.10.2.1" if special else ""),
            "value": max_gap, "req": lim_v,
            "ok": bool(max_gap <= lim_v), "mandatory": True,
            "note": (f"Khe lớn nhất giữa 2 thanh đứng kề nhau = "
                     f"{max_gap:.0f} mm; giới hạn min(3t; 450) = "
                     f"min({3.0 * tw:.0f}; 450) = "
                     f"{min(3.0 * tw, ACI_SPACING_MAX):.0f} mm"
                     f"{lw3_note}."),
        })

    # --- (c) Khoảng cách thép ngang: §11.7 KHÔNG giới hạn riêng ---
    items.append({
        "key": "spacing_h", "title": "Khoảng cách thép ngang",
        "clause": ("ACI 318-19 §18.10.2.1"
                   if special else "ACI 318-19 §11.7.2.1"),
        "value": s_h, "req": ACI_SPACING_MAX if special else None,
        "ok": (bool(s_h > 0 and s_h <= ACI_SPACING_MAX)
               if special else None),
        "mandatory": special,
        "note": ((f"Special: spacing mỗi phương ≤ 450 mm "
                  f"(§18.10.2.1); s_h = {s_h:.0f} mm.")
                 if special else
                 (f"§11.7 không giới hạn riêng bước thép ngang "
                  f"(giới hạn lw/3 ở §11.7.2.1 áp cho thép DỌC) "
                  f"— app ghi nhận s_h = {s_h:.0f} mm, không "
                  f"tự bịa giới hạn.")),
    })

    if special:
        # --- (d) Hai lớp lưới (§18.10.2.2) ---
        two_req = (vu > ACI_1810_TWO_CURTAIN_COEF * 1.0
                   * math.sqrt(max(fc, 0.0)) * float(acv) / 1000.0
                   ) or (hw_lw >= 2.0)
        layers_v = int(getattr(winp, "layers_v", 0) or 0)
        items.append({
            "key": "two_curtains", "title": "Hai lớp lưới thép",
            "clause": "ACI 318-19 §18.10.2.2",
            "value": (layers_v, layers_h),
            "req": (2, 2) if two_req else None,
            "ok": (bool(layers_v >= 2 and layers_h >= 2)
                   if two_req else True),
            "mandatory": True,
            "note": (f"Vu = {vu:.0f} kN; ngưỡng 0,17·λ·√f'c·Acv = "
                     f"{ACI_1810_TWO_CURTAIN_COEF * math.sqrt(max(fc, 0.0)) * float(acv) / 1000.0:.0f} kN; "
                     f"hw/lw = {hw_lw:.2f}. "
                     + ("Cần 2 lớp lưới (cả 2 phương): "
                        f"đứng/ngang = {layers_v}/{layers_h} lớp."
                        if two_req else
                        "Chưa cần 2 lớp lưới (Vu ≤ ngưỡng và "
                        "hw/lw < 2,0) — hạng vẫn đạt.")),
        })
        # --- (e) ρl ≥ ρt (§18.10.4.3 khi hw/lw ≤ 2,0) ---
        if hw_lw <= 2.0:
            items.append({
                "key": "rho_l_ge_rho_t",
                "title": "ρl ≥ ρt khi hw/lw ≤ 2,0",
                "clause": "ACI 318-19 §18.10.4.3",
                "value": rho_l, "req": rho_t,
                "ok": bool(rho_l >= rho_t), "mandatory": True,
                "note": (f"hw/lw = {hw_lw:.2f} ≤ 2,0 -> ρl ≥ ρt: "
                         f"{rho_l:.5f} so với {rho_t:.5f}."),
            })
        else:
            items.append({
                "key": "rho_l_ge_rho_t",
                "title": "ρl ≥ ρt khi hw/lw ≤ 2,0",
                "clause": "ACI 318-19 §18.10.4.3",
                "value": rho_l, "req": None,
                "ok": None, "mandatory": False,
                "note": (f"hw/lw = {hw_lw:.2f} > 2,0 nên §18.10.4.3 "
                         f"không yêu cầu ρl ≥ ρt."),
            })

    ok = _ok(items)
    note = (f"ACI 318-19 vách {'đặc biệt' if special else 'thường'}: "
            f"ρl = {rho_l:.5f}, ρt = {rho_t:.5f}, "
            f"As_vert = {As_vert:.0f} mm².")
    return {"items": items, "ok": ok, "note": note,
            "rho_l": rho_l, "rho_t": rho_t, "As_vert": As_vert,
            "hw_lw": hw_lw, "dia_table": dia_table}


def check_wall_detailing_ec2(winp, *, sec, meta, Ag, Lw, tw,
                             axis_in="x", rot_deg=0):
    """Cấu tạo & ρmin vách EC2 §9.6.2/§9.6.3/§9.6.4."""
    Lw = float(Lw)
    tw = float(tw)
    Ag = float(Ag)
    items = []
    us = _bar_coords_in_plane(sec, axis_in, rot_deg)
    As_vert = _as_vert(us)
    rho_v = As_vert / Ag if Ag > 0 else 0.0

    dia_h = float(getattr(winp, "dia_h", 0.0) or 0.0)
    s_h = float(getattr(winp, "s_h", 0.0) or 0.0)
    layers_h = int(getattr(winp, "layers_h", 0) or 0)
    # ρh theo tỷ lệ trên bề dày (per unit height) — áp dụng của
    # app, xem ghi chú đầu module.
    rho_h = (layers_h * bar_area(dia_h) / s_h / tw
             if s_h > 0 and dia_h > 0 and tw > 0 else 0.0)
    rho_h_req = max(EC2_RHO_H_RATIO * rho_v, EC2_RHO_H_MIN)

    # --- (a) Thép đứng (§9.6.2(1)): 0,002·Ac ≤ As ≤ 0,04·Ac ---
    items.append({
        "key": "rho_v", "title": "Hàm lượng thép đứng As,v",
        "clause": "EN 1992-1-1 §9.6.2(1)",
        "value": As_vert, "req": (EC2_RHO_V_MIN * Ag,
                                  EC2_RHO_V_MAX * Ag),
        "ok": bool(EC2_RHO_V_MIN * Ag <= As_vert
                   <= EC2_RHO_V_MAX * Ag),
        "mandatory": True,
        "note": (f"As,v = {As_vert:.0f} mm²; yêu cầu 0,002·Ac = "
                 f"{EC2_RHO_V_MIN * Ag:.0f} mm² ≤ As,v ≤ 0,04·Ac = "
                 f"{EC2_RHO_V_MAX * Ag:.0f} mm² (ρv = {rho_v:.5f}). "
                 f"Khi thép tối thiểu chi phối, một nửa ở mỗi mặt "
                 f"— app xây thép đối xứng 2 mặt nên điều kiện này "
                 f"tự thỏa khi số lớp đứng ≥ 2."),
    })

    # --- (b) Khoảng cách thép đứng (§9.6.2(3)): ≤ min(3t, 400) ---
    max_gap = _max_gap(us)
    lim_v = min(3.0 * tw, EC2_SPACING_V_MAX)
    if max_gap is None:
        items.append({
            "key": "spacing_v", "title": "Khoảng cách thép đứng",
            "clause": "EN 1992-1-1 §9.6.2(3)",
            "value": None, "req": lim_v,
            "ok": None, "mandatory": True,
            "note": ("Chỉ có < 2 vị trí thép đứng phân biệt nên "
                     "không đo được khoảng cách lớn nhất."),
        })
    else:
        items.append({
            "key": "spacing_v", "title": "Khoảng cách thép đứng",
            "clause": "EN 1992-1-1 §9.6.2(3)",
            "value": max_gap, "req": lim_v,
            "ok": bool(max_gap <= lim_v), "mandatory": True,
            "note": (f"Khe lớn nhất giữa 2 thanh đứng kề nhau = "
                     f"{max_gap:.0f} mm; giới hạn min(3t; 400) = "
                     f"min({3.0 * tw:.0f}; 400) = {lim_v:.0f} mm."),
        })

    # --- (c) Thép ngang (§9.6.3(1)): ≥ max(25% thép đứng, 0,001·Ac) ---
    items.append({
        "key": "rho_h", "title": "Hàm lượng thép ngang As,h",
        "clause": "EN 1992-1-1 §9.6.3(1)",
        "value": rho_h, "req": rho_h_req,
        "ok": bool(rho_h >= rho_h_req), "mandatory": True,
        "note": (f"ρh = (layers_h·Ah/s_h)/tw = {rho_h:.5f}; yêu cầu "
                 f"max(25%·ρv; 0,001) = max(0,25·{rho_v:.5f}; 0,001) "
                 f"= {rho_h_req:.5f}. ÁP DỤNG CỦA APP: điều khoản "
                 f"viết cho diện tích tuyệt đối; app kiểm theo tỷ "
                 f"lệ trên bề dày (per unit height) — không phải "
                 f"chữ điều khoản."),
    })

    # --- (d) Khoảng cách thép ngang (§9.6.3(2)): ≤ 400 mm ---
    items.append({
        "key": "spacing_h", "title": "Khoảng cách thép ngang",
        "clause": "EN 1992-1-1 §9.6.3(2)",
        "value": s_h, "req": EC2_SPACING_H_MAX,
        "ok": bool(s_h > 0 and s_h <= EC2_SPACING_H_MAX),
        "mandatory": True,
        "note": (f"s_h = {s_h:.0f} mm ≤ 400 mm. Thép ngang không "
                 f"có tọa độ thanh trong model tiết diện nên kiểm "
                 f"theo bước s_h nhập vào."),
    })

    # --- (e) Giằng ngang (§9.6.4): không có input -> info ---
    triggered = As_vert > EC2_LINKS_TRIGGER * Ag
    items.append({
        "key": "links", "title": "Giằng ngang (links)",
        "clause": "EN 1992-1-1 §9.6.4",
        "value": As_vert, "req": EC2_LINKS_TRIGGER * Ag,
        "ok": None, "mandatory": False,
        "note": ((f"Tổng thép đứng 2 mặt = {As_vert:.0f} mm² > "
                  f"0,02·Ac = {EC2_LINKS_TRIGGER * Ag:.0f} mm² "
                  f"-> §9.6.4(1) yêu cầu giằng ngang (theo §9.5.3) "
                  f"và §9.6.4(2) 4 giằng/m² khi thép chính sát mặt.")
                 if triggered else
                 (f"Tổng thép đứng 2 mặt = {As_vert:.0f} mm² ≤ "
                  f"0,02·Ac = {EC2_LINKS_TRIGGER * Ag:.0f} mm² "
                  f"-> §9.6.4(1) chưa kích hoạt."))
        + (" App chưa có input giằng nên hạng này chỉ ghi nhận, "
           "không tính vào kết luận cấu tạo."),
    })

    ok = _ok(items)
    note = (f"EN 1992-1-1 §9.6: ρv = {rho_v:.5f}, ρh = {rho_h:.5f}, "
            f"As_vert = {As_vert:.0f} mm².")
    return {"items": items, "ok": ok, "note": note,
            "rho_v": rho_v, "rho_h": rho_h, "As_vert": As_vert}
