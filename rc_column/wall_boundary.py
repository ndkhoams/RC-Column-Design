"""Vùng biên vách TCVN — TCVN 9386-1:2025 §5.4.3.4 (cấp dẻo DCM).

Lát A1 (2026-12-08, user chốt v1): CHỈ TCVN. ACI/EC2 vách vẫn chặn ở
GUI nên vùng biên ACI/EC2 làm ở lát sau (mở rộng module này).

Điều khoản đã đối chiếu văn bản thật TCVN 9386-1:2025 §5.4.3.4:
- §5.4.3.4.1(2): νd ≤ 0,4 với vách chịu động đất chính
  (νd = NEd / (Ac·fcd)).
- §5.4.3.4.2(1): hcr = max[Lw; Hw/6] (5.19a), chặn (5.19b):
  hcr ≤ min(2·Lw, hs) khi số tầng n ≤ 6; ≤ min(2·Lw, 2·hs) khi n ≥ 7.
- §5.4.3.4.2(6): Lc (chiều dài vùng biên bó, đo từ thớ nén ngoài cùng)
  ≥ max(0,15·Lw; 1,50·bw).
- §5.4.3.4.2(8): hàm lượng thép dọc vùng biên ≥ 0,5%.
- §5.4.3.4.2(9): §5.4.3.2.2(9) và (11) áp dụng trong vùng biên;
  đai kín chồng lấn, mọi thanh dọc được giữ bởi đai kín hoặc giằng.
- §5.4.3.2.2(9) (qua (9)): sàn ωwd tối thiểu = 0,08 trong vùng tới
  hạn tại chân vách.
- §5.4.3.2.2(10P) (qua (9)): đường kính đai kín ≥ 6 mm.
- §5.4.3.4.2(10): bw của phần bó ≥ 200 mm; nếu Lc ≤ max(2·bw; 0,2·Lw)
  thì bw ≥ hs/15, ngược lại bw ≥ hs/10.
- §5.4.3.4.2(12): thép ngang vùng biên được theo EN 1992-1-1 chỉ khi
  (a) νd ≤ 0,15 hoặc (b) νd ≤ 0,20 và q giảm 15%. Đảo lại: với q bình
  thường, vùng biên bó là BẮT BUỘC khi νd > 0,15 — đó là trigger của
  v1. Nhánh (b) không áp ở v1 vì app chưa có ô nhập q.

ÁNH XẠ (ghi rõ, không phải điều khoản chuẩn): TCVN 5574:2018 không
định nghĩa fcd; ở đây fcd tương đương = Rb của TCVN 5574 (cường độ
chịu nén TÍNH TOÁN, đã gồm γb qua ConcreteMaterial.Rb — ví dụ B30
γb = 0,85 → Rb = 14,45 MPa). Tương tự fyd tương đương = Rs.
νd = N / (Ac·Rb) với N tính bằng N (kN × 1000), Ac tính bằng mm².

HOÃN SANG v1b (không bịa số): công thức ωwd đầy đủ (5.20)
α·ωwd ≥ 30·μφ·(νd + ωv)·εsy,d·bc/bo − 0,035 (§5.4.3.4.2(4)) cần μφ
theo §5.2.3.4(3) (5.4)/(5.5) với q0 thay bằng q0·max(MEd/MRd) ở chân
vách (§5.4.3.4.2(2)) — app chưa có ô nhập q0/T1/Tc nên v1 CHỈ kiểm
sàn ωwd ≥ 0,08 và báo ωwd_prov = chưa tính. Tương tự, Lc theo biến
dạng xu·(1 − εcu2/εcu2,c) ở (6) (εcu2,c = 0,0035 + 0,1·α·ωwd) cũng
hoãn sang v1b; v1 chỉ kiểm sàn Lc max(0,15·Lw; 1,5·bw).

ĐAI v1 (user chốt 2026-12-08, ghi rõ trong code + thuyết minh):
s ≤ min(bo/3; 125; 6·dbL) — chặt hơn MỌI vế của §5.4.3.2.2(11)
(s ≤ min(b0/2; 175; 8·dbL)) qua §5.4.3.4.2(9), trong đó bo là bề
rộng lõi bó tới tim đai, dbL là đường kính nhỏ nhất của thép dọc
trong vùng biên. Đây là giá trị user chốt cho v1, KHÔNG phải số
điều khoản gốc — khi mở rộng sang ACI/EC2 hoặc khi user đổi ý thì
sửa đúng hằng số này.

Module thuần: không GUI, không file IO. Mọi kiểm tra trả về cả số
lẫn cờ để test và thuyết minh hiển thị được, không chỉ boolean.
"""

import math

# --- Hằng số điều khoản (TCVN 9386-1:2025 §5.4.3.4, DCM) ---
NU_D_TRIGGER = 0.15    # §5.4.3.4.2(12)(a): νd > 0,15 -> bắt buộc bó
NU_D_MAX = 0.4         # §5.4.3.4.1(2): νd ≤ 0,4 (vách chịu động đất chính)
LC_FRAC_LW = 0.15      # §5.4.3.4.2(6): Lc ≥ 0,15·Lw
LC_MIN_BW = 1.5        # §5.4.3.4.2(6): Lc ≥ 1,50·bw
RHO_BE_MIN = 0.005     # §5.4.3.4.2(8): ρ dọc vùng biên ≥ 0,5%
OMEGA_WD_MIN = 0.08    # §5.4.3.2.2(9) qua §5.4.3.4.2(9): sàn ωwd = 0,08
TIE_DIA_MIN = 6.0      # §5.4.3.2.2(10P) qua §5.4.3.4.2(9): đai ≥ 6 mm
BW_MIN = 200.0         # §5.4.3.4.2(10): bw phần bó ≥ 200 mm
# Đai v1 user chốt (xem docstring module): chặt hơn §5.4.3.2.2(11).
TIE_S_BO_DIV = 3.0     # bo/3 (chuẩn: b0/2)
TIE_S_MAX = 125.0      # 125 mm (chuẩn: 175 mm)
TIE_S_DBL = 6.0        # 6·dbL (chuẩn: 8·dbL)


def _rot_vec(x, y, deg):
    """Xoay vectơ (x, y) ngược chiều kim đồng hồ deg độ (deg ∈ {0, 90,
    180, 270}) — cùng quy ước _rot_vec của wall_engine (copy cục bộ
    để module này không import ngược engine)."""
    deg = int(deg or 0) % 360
    if deg == 90:
        return (-y, x)
    if deg == 180:
        return (-x, -y)
    if deg == 270:
        return (y, -x)
    return (x, y)


def _bar_area(dia):
    return math.pi * float(dia) ** 2 / 4.0


def _norm_bars(bars):
    """Chuẩn hoá danh sách thép thành [(x, y, dia)] ở khung trọng tâm
    canonical. bars: Rebar (có .x/.y/.dia) hoặc tuple (x, y, dia)."""
    out = []
    for b in bars or []:
        try:
            if hasattr(b, "x") and hasattr(b, "y"):
                x, y, d = float(b.x), float(b.y), float(b.dia)
            else:
                x, y, d = float(b[0]), float(b[1]), float(b[2])
        except (TypeError, ValueError, IndexError):
            continue
        if d > 0:
            out.append((x, y, d))
    return out


def check_wall_boundary_tcvn(winp, conc, steel, *, N, Ag, Lw, tw,
                             bars, axis_in="x", rot_deg=0,
                             u_min=None, u_max=None, seismic=True):
    """Kiểm tra vùng biên vách TCVN (DCM) cho 1 tổ hợp.

    winp: WallInput (đọc h_story/h_total theo mm, Lb_left/Lb_right,
    cover, tie_dia_be/tie_s_be, be_dia/per_dia để fallback dbL).
    conc/steel: ConcreteMaterial/SteelMaterial TCVN (Rb đã gồm γb).
    N: kN, nén dương. Ag: mm² (diện tích thật; đa giác = gross_area).
    Lw/tw: mm, kích thước HIỆU DỤNG theo trục trong/ngoài MP (rect:
    wall_dims đã hoán đổi khi xoay; đa giác: bbox đã xoay).
    bars: thép tiết diện (sec.rebars) ở khung trọng tâm canonical;
    axis_in: trục trong MP sau xoay ("x"/"y"); rot_deg: góc xoay
    (rect: 0 vì bars đã ở khung hiệu dụng; đa giác: winp.rot_deg).
    u_min/u_max: tọa độ mép tiết diện theo trục trong MP ở khung
    vật lý đã xoay (rect: ±Lw/2; đa giác: min/max của poly_verts
    đã xoay); None -> lấy theo biên thép (fallback, ghi rõ).
    seismic: True = tổ hợp đang kiểm thuộc DCM (tham số seismic_shear
    của wall_tcvn_full: nhập tay = cờ DCM, batch = từng combo).
    Trả về dict với các khóa như engine placeholder cũ + khóa mới
    (nu_d, Lc_req, rho_be_left/right, bw_ok, omega_wd_*...).
    """
    Lw = float(Lw)
    tw = float(tw)
    Ag = float(Ag)
    Rb = float(conc.Rb)
    if Lw <= 0 or tw <= 0:
        raise ValueError(
            f"Kích thước vách không hợp lệ cho vùng biên: Lw={Lw}, tw={tw}")
    if Ag <= 0 or Rb <= 0:
        raise ValueError(
            f"Ag/Rb không hợp lệ cho vùng biên: Ag={Ag}, Rb={Rb}")
    N = float(N)

    # --- νd (§5.4.3.4.1(2), §5.4.3.4.2(12)) ---
    nu_d = N * 1000.0 / (Ag * Rb)
    nu_ok = bool(nu_d <= NU_D_MAX)

    # --- hcr (§5.4.3.4.2(1), (5.19a)/(5.19b)) ---
    # h_story/h_total trong WallInput tính bằng mm (3300/19800 mặc
    # định; Ly_m <- h_story/1000 ở normalize_wall_dict chứng minh
    # h_story là mm). hs = chiều cao tầng thông thủy (hs trong chuẩn).
    hs_mm = float(getattr(winp, "h_story", 0.0) or 0.0)
    Hw_mm = float(getattr(winp, "h_total", 0.0) or 0.0)
    if hs_mm > 0 and Hw_mm > 0:
        n_storeys = max(1, int(round(Hw_mm / hs_mm)))
    else:
        n_storeys = 1
        hs_mm = hs_mm or 0.0
        Hw_mm = Hw_mm or 0.0
    hcr_raw = max(Lw, Hw_mm / 6.0) if Hw_mm > 0 else Lw
    if hs_mm > 0:
        hcr_cap = (min(2.0 * Lw, hs_mm) if n_storeys <= 6
                   else min(2.0 * Lw, 2.0 * hs_mm))
        hcr = min(hcr_raw, hcr_cap)
    else:
        hcr = hcr_raw

    # --- Lc yêu cầu (§5.4.3.4.2(6), sàn; Lc theo biến dạng hoãn v1b) ---
    Lc_req = max(LC_FRAC_LW * Lw, LC_MIN_BW * tw)
    Lb_left = float(getattr(winp, "Lb_left", 0.0) or 0.0)
    Lb_right = float(getattr(winp, "Lb_right", 0.0) or 0.0)

    # --- Thép trong 2 vùng biên: đếm theo tọa độ trong MP ---
    _bars = _norm_bars(bars)
    _us = []
    for (x, y, d) in _bars:
        rx, ry = _rot_vec(x, y, rot_deg)
        _us.append((rx if str(axis_in) == "x" else ry, d))
    if u_min is None or u_max is None:
        if _us:
            _all_u = [u for (u, _d) in _us]
            u_min = min(_all_u) if u_min is None else u_min
            u_max = max(_all_u) if u_max is None else u_max
        else:
            u_min = -Lw / 2.0 if u_min is None else u_min
            u_max = Lw / 2.0 if u_max is None else u_max
    As_left = sum(_bar_area(d) for (u, d) in _us
                  if u <= u_min + Lb_left) if Lb_left > 0 else 0.0
    As_right = sum(_bar_area(d) for (u, d) in _us
                   if u >= u_max - Lb_right) if Lb_right > 0 else 0.0
    rho_left = As_left / (Lb_left * tw) if Lb_left > 0 else 0.0
    rho_right = As_right / (Lb_right * tw) if Lb_right > 0 else 0.0
    rho_be = min(rho_left, rho_right)
    _zone_dias = [d for (u, d) in _us
                  if (Lb_left > 0 and u <= u_min + Lb_left)
                  or (Lb_right > 0 and u >= u_max - Lb_right)]
    if _zone_dias:
        dbL_min = min(_zone_dias)
    else:
        # Không có thanh nào trong vùng biên bố trí: fallback theo
        # đường kính vùng biên/chu vi để s_max vẫn định nghĩa được;
        # ρ = 0 đã fail nên fallback này không làm đổi kết luận.
        _fb = float(getattr(winp, "be_dia", 0.0) or 0.0)
        if str(getattr(winp, "steel_mode", "") or "") == "boundary" \
                and _fb > 0:
            dbL_min = _fb
        else:
            dbL_min = float(getattr(winp, "per_dia", 0.0) or 0.0) or None

    # --- Đai vùng biên (user chốt v1, chặt hơn §5.4.3.2.2(11)) ---
    cover = float(getattr(winp, "cover", 0.0) or 0.0)
    tie_dia = float(getattr(winp, "tie_dia_be", 0.0) or 0.0)
    tie_s = float(getattr(winp, "tie_s_be", 0.0) or 0.0)
    bo = tw - 2.0 * (cover + tie_dia / 2.0)
    if dbL_min:
        s_max = min(bo / TIE_S_BO_DIV, TIE_S_MAX, TIE_S_DBL * dbL_min)
    else:
        s_max = None
    dia_ok = bool(tie_dia >= TIE_DIA_MIN)
    s_ok = bool(s_max is not None and tie_s > 0 and tie_s <= s_max)

    # --- bw (§5.4.3.4.2(10)) ---
    # Lc trong (10) là chiều dài vùng biên bó bố trí: lấy max 2 đầu.
    Lc_prov_max = max(Lb_left, Lb_right)
    bw_req_hs = (hs_mm / 15.0 if Lc_prov_max <= max(2.0 * tw, 0.2 * Lw)
                 else hs_mm / 10.0) if hs_mm > 0 else 0.0
    bw_ok = bool(tw >= BW_MIN and tw >= bw_req_hs)

    # --- Các cờ từng hạng (chỉ có nghĩa khi bắt buộc bó) ---
    lc_ok = bool(Lb_left >= Lc_req and Lb_right >= Lc_req)
    rho_ok = bool(rho_left >= RHO_BE_MIN and rho_right >= RHO_BE_MIN)
    tie_ok = bool(dia_ok and s_ok)

    if not seismic:
        return {
            "required": False, "criterion": None, "seismic": False,
            "nu_d": nu_d, "nu_d_max": NU_D_MAX, "nu_ok": None,
            "hcr": hcr, "hcr_raw": hcr_raw, "n_storeys": n_storeys,
            "h_total_mm": Hw_mm, "h_story_mm": hs_mm,
            "Lc_req": Lc_req, "Lb_req_left": Lc_req,
            "Lb_req_right": Lc_req,
            "Lb_prov_left": Lb_left, "Lb_prov_right": Lb_right,
            "lc_ok": None, "rho_be_left": rho_left,
            "rho_be_right": rho_right, "rho_be": rho_be,
            "rho_be_min": RHO_BE_MIN, "rho_ok": None,
            "As_be_left": As_left, "As_be_right": As_right,
            "tie": {"ok": None, "s_prov": tie_s, "s_max": s_max,
                    "dia": tie_dia, "dia_min": TIE_DIA_MIN,
                    "dia_ok": dia_ok, "s_ok": None, "bo": bo,
                    "dbL_min": dbL_min},
            "bw_ok": None, "bw_min": BW_MIN, "bw_req_hs": bw_req_hs,
            "omega_wd_req": OMEGA_WD_MIN, "omega_wd_prov": None,
            "ok": None,
            "note": ("Không xét vùng biên: kháng chấn DCM đang tắt "
                     "(seismic_shear=False) — vùng biên TCVN 9386-1:2025 "
                     "§5.4.3.4 chỉ áp cho vách chịu động đất DCM."),
        }

    if nu_d <= NU_D_TRIGGER:
        return {
            "required": False,
            "criterion": ("νd ≤ 0,15 (§5.4.3.4.2(12)(a))"),
            "seismic": True,
            "nu_d": nu_d, "nu_d_max": NU_D_MAX, "nu_ok": True,
            "hcr": hcr, "hcr_raw": hcr_raw, "n_storeys": n_storeys,
            "h_total_mm": Hw_mm, "h_story_mm": hs_mm,
            "Lc_req": Lc_req, "Lb_req_left": Lc_req,
            "Lb_req_right": Lc_req,
            "Lb_prov_left": Lb_left, "Lb_prov_right": Lb_right,
            "lc_ok": None, "rho_be_left": rho_left,
            "rho_be_right": rho_right, "rho_be": rho_be,
            "rho_be_min": RHO_BE_MIN, "rho_ok": None,
            "As_be_left": As_left, "As_be_right": As_right,
            "tie": {"ok": None, "s_prov": tie_s, "s_max": s_max,
                    "dia": tie_dia, "dia_min": TIE_DIA_MIN,
                    "dia_ok": dia_ok, "s_ok": None, "bo": bo,
                    "dbL_min": dbL_min},
            "bw_ok": None, "bw_min": BW_MIN, "bw_req_hs": bw_req_hs,
            "omega_wd_req": OMEGA_WD_MIN, "omega_wd_prov": None,
            "ok": True,
            "note": ("Không yêu cầu vùng biên bó: νd ≤ 0,15 nên thép "
                     "ngang vùng biên được theo EN 1992-1-1 "
                     "(TCVN 9386-1:2025 §5.4.3.4.2(12)(a))."),
        }

    ok = bool(nu_ok and lc_ok and rho_ok and tie_ok and bw_ok)
    return {
        "required": True,
        "criterion": ("νd > 0,15 (§5.4.3.4.2(12)(a))"),
        "seismic": True,
        "nu_d": nu_d, "nu_d_max": NU_D_MAX, "nu_ok": nu_ok,
        "hcr": hcr, "hcr_raw": hcr_raw, "n_storeys": n_storeys,
        "h_total_mm": Hw_mm, "h_story_mm": hs_mm,
        "Lc_req": Lc_req, "Lb_req_left": Lc_req,
        "Lb_req_right": Lc_req,
        "Lb_prov_left": Lb_left, "Lb_prov_right": Lb_right,
        "lc_ok": lc_ok, "rho_be_left": rho_left,
        "rho_be_right": rho_right, "rho_be": rho_be,
        "rho_be_min": RHO_BE_MIN, "rho_ok": rho_ok,
        "As_be_left": As_left, "As_be_right": As_right,
        "tie": {"ok": tie_ok, "s_prov": tie_s, "s_max": s_max,
                "dia": tie_dia, "dia_min": TIE_DIA_MIN,
                "dia_ok": dia_ok, "s_ok": s_ok, "bo": bo,
                "dbL_min": dbL_min},
        "bw_ok": bw_ok, "bw_min": BW_MIN, "bw_req_hs": bw_req_hs,
        "omega_wd_req": OMEGA_WD_MIN, "omega_wd_prov": None,
        "ok": ok,
        "note": ("Vùng biên bó bắt buộc (νd > 0,15, "
                 "§5.4.3.4.2(12)(a)). ωwd đầy đủ theo (5.20) và Lc "
                 "theo biến dạng ở (6) hoãn sang v1b (cần μφ/q0 — "
                 "xem ghi chú module); v1 chỉ kiểm sàn ωwd ≥ 0,08 "
                 "và sàn Lc max(0,15·Lw; 1,5·bw)."),
    }
