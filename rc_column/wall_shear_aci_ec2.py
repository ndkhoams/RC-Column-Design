"""Kiểm tra cắt vách ACI 318-19 + EC2 EN 1992-1-1 — lát A2 (2026-12-08).

Điều khoản đã đối chiếu văn bản thật (SI edition cho ACI — app làm
việc bằng MPa/mm nên dùng ACI 318M-19 SI; xem ghi chú về §11.6 ở
cuối module):
- ACI §11.5.4 (cắt trong MP): Vn = (αc·λ·√f'c + ρt·fyt)·Acv
  (11.5.4.3); αc = 0,25 (hw/lw ≤ 1,5) / 0,17 (hw/lw ≥ 2,0), nội suy
  giữa; Vn ≤ 0,66·λ·√f'c·Acv (11.5.4.2); khi chịu kéo dọc thuần
  αc = 0,17·(1 + Nu/(3,45·Ag)) ≥ 0 (11.5.4.4, Nu âm khi kéo, Nu
  tính bằng N, Ag bằng mm²). φ = 0,75 (§21.2.1).
- ACI §11.5.5 → §22.5 (cắt ngoài MP): tái dùng nguyên vẹn
  ``aci_shear_check`` (§22.5.5.1) của cột, chỉ ánh xạ hình học
  vách (b = Lw, d = tw − cover − dia_v − dia_h/2, thép ngang mặc
  định 2 nhánh × φ(dia_h) @ s_h — cùng quy ước app với TCVN,
  quyết user 2026-10-25).
- ACI §18.10.3.1 (tường đặc biệt): Ve = Ωv·ωv·Vu ≤ 3Vu; Table
  18.10.3.1.2: Ωv = max(Mpr/Mu, 1,5) khi hwcs/lw > 1,5, ngược lại
  1,0; §18.10.3.1.3: ωv = 1,0 khi hwcs/lw < 2,0, ngược lại
  ωv = 0,9 + ns/10 ≤ 1,3 (ns ≤ 6) / 1,3 + ns/30 ≤ 1,8 (ns > 6),
  ns ≥ 0,00028·hwcs (dạng SI đã verify từ ACI 318M-19 SI, PDF
  tr.322). Vn theo §18.10.4.1 (cùng dạng §11.5.4.3), giới hạn
  §18.10.4.4: Vn ≤ 0,66·λ·√f'c·Acv chung và ≤ 0,83·λ·√f'c·Acw
  từng đoạn (app kiểm 1 đoạn duy nhất nên 2 giới hạn trùng nhau
  khi Acw = Acv — ghi rõ, không bịa thêm đoạn).
- EC2 §6.2: tái dùng nguyên vẹn ``ec2_shear_check`` của cột
  (§6.2.2 VRd,c + §6.2.3 VRd,s/VRd,max, θ = 45° như quy ước cột,
  ν1 = 0,6·(1 − fck/250) theo Note 1 của (6.6N) như code cột,
  Asl = As_vert/2 như quy ước cột, NEd kẹp ≥ 0 như code cột).
  DCM: VEd = 1,5 × V phân tích (EN 1998-1 §5.4.2.4(7)) — engine
  áp trước khi gọi, như TCVN.

ÁNH XẠ HÌNH HỌC (ghi rõ là ánh xạ của app, không phải điều khoản
riêng cho vách trong chuẩn — chuẩn chỉ viết công thức cho tiết
diện chữ nhật):
- Trong MP: b = bề dày nhánh mỏng nhất (tw phẳng; t_branch đa
  giác), h0 = E_thân − cover − dia_h − dia_v/2 (phẳng) hoặc theo
  geom đa giác; Acv = b × E_thân (diện tích thân — phẳng trùng
  tw × Lw = Ag); ρt = (layers_h·Ah/s_h)/b; hw = h_total,
  lw = E_thân.
- Ngoài MP: b = E_ngang, h0 = E_ngang − cover − dia_v − dia_h/2
  (gương phẳng); thép ngang 2 nhánh × φ(dia_h) @ s_h.
- C/U ngoài MP: GIỮ CHƯA KIỂM (Q1, user chốt vĩnh viễn) — hàm
  hình học trả out = None + lý do pending như TCVN.

GHI CHÚ VỀ §11.6 (ngưỡng Table 11.6.1 / §11.6.2): bản SI in
"Vu ≤ 0,04·φ·αc·λ·√f'c·Acv" ở cả §11.6.1, §11.6.2 và tiêu đề
Bảng 11.6.1 (đã đọc trực tiếp glyph trên ACI 318M-19 SI, tr.171),
trong khi bản inch-pound in "0,5·φ·αc·λ·√f'c·Acv" (αc = 3/2).
Hai bản lệch nhau ~12,5 lần ở ngưỡng này (lỗi đổi đơn vị của
bản SI — αc đã chia 12 mà hệ số 0,5 cũng chia ~12). Module
cấu tạo dùng ĐÚNG VĂN BẢN SI (0,04 với αc SI 0,25/0,17) vì app
làm việc bằng SI, và ghi rõ lệch này trong report để user quyết
nếu muốn đổi sang cách đọc theo bản inch-pound (chỉ đổi 1 hằng
số ACI_116_THRESHOLD_COEF). Với ca mẫu (Vu = 800 kN) cả 2 cách
đọc đều rơi vào §11.6.2 nên số ca mẫu không đổi.

Module thuần: không GUI, không file IO. Hàm kiểm tra cắt trả về
cùng khung dict với TCVN (V_d, V_raw, V_cap, dc, ok, parts, note)
để GUI/Chi tiết/batch đọc chung không tính lại.
"""

import math

from .aci_checker import aci_shear_check
from .ec2_checker import ec2_shear_check
from .sections import bar_area
from .wall_shear import (wall_shear_geometry,
                         wall_shear_geometry_out_of_plane,
                         wall_shear_geometry_poly)

# --- Hằng số điều khoản (ACI 318M-19 SI) ---
LAMBDA_NW = 1.0        # bê tông thường: λ = 1,0
PHI_SHEAR_ACI = 0.75   # §21.2.1: φ cắt = 0,75
ACI_AC_LOW = 0.25      # §11.5.4.3 SI: αc khi hw/lw ≤ 1,5
ACI_AC_HIGH = 0.17     # §11.5.4.3 SI: αc khi hw/lw ≥ 2,0
ACI_VN_CAP_COEF = 0.66  # §11.5.4.2/§18.10.4.4 SI: Vn ≤ 0,66·λ√f'c·Acv
ACI_VN_SEG_COEF = 0.83  # §18.10.4.4/§18.10.4.5 SI: 0,83·λ√f'c·Acw
ACI_TENSION_AC_BASE = 0.17  # §11.5.4.4 SI: αc = 0,17·(1 + Nu/(3,45·Ag))
ACI_TENSION_DIVISOR = 3.45  # ... (Nu tính bằng N, Ag bằng mm²)
ACI_116_THRESHOLD_COEF = 0.04  # §11.6.1/§11.6.2 SI (xem ghi chú đầu module)
ACI_1810_RHO_MIN = 0.0025     # §18.10.2.1: ρl, ρt ≥ 0,0025
ACI_1810_RHO_EXC = 0.083      # §18.10.2.1 SI: Vu ≤ 0,083·λ√f'c·Acv
ACI_1810_TWO_CURTAIN = 0.17   # §18.10.2.2 SI: Vu > 0,17·λ√f'c·Acv
ACI_1810_SPACING_MAX = 450.0  # §18.10.2.1: spacing ≤ 18 in = 450 mm


def aci_alpha_c(hw_mm, lw_mm, N_kN=None, Ag_mm2=None):
    """αc cho cắt trong MP (ACI 318M-19 SI §11.5.4.3/§11.5.4.4).

    hw/lw: chiều cao tổng / chiều dài vách (mm). N_kN < 0 (kéo dọc
    thuần) -> αc theo (11.5.4.4), thay hẳn αc theo hw/lw.
    """
    hw = float(hw_mm)
    lw = float(lw_mm) if lw_mm else 0.0
    ratio = hw / lw if lw > 0 else float("inf")
    if ratio <= 1.5:
        ac = ACI_AC_LOW
    elif ratio >= 2.0:
        ac = ACI_AC_HIGH
    else:
        ac = ACI_AC_LOW + (ACI_AC_HIGH - ACI_AC_LOW) * (ratio - 1.5) / 0.5
    if N_kN is not None and float(N_kN) < 0 and Ag_mm2 and float(Ag_mm2) > 0:
        ac = max(0.0, ACI_TENSION_AC_BASE * (
            1.0 + (float(N_kN) * 1000.0)
            / (ACI_TENSION_DIVISOR * float(Ag_mm2))))
    return ac


def aci_shear_wall_geometry(winp, Lw=None, tw=None):
    """Hình học cắt ACI/EC2 cho vách (trong + ngoài MP).

    Tái dùng đúng hình học TCVN (wall_shear_geometry[_poly]) rồi
    hoán đổi theo rot như engine TCVN — chỉ khác: dict trả về thêm
    các khóa dùng chung cho ACI/EC2 (Acv_in, rho_t... tính ở hàm
    kiểm tra). Trả về {"in": geom|None, "out": geom|None,
    "pending_out": str|None, "Ag": float}.
    geom mỗi hướng có: b, h0, Asw, s_h, branches (số nhánh thép
    ngang), sw_txt, E_depth (chiều dài theo hướng đó), E_other,
    t_branch, direction, section_type.
    """
    from .wall_section import wall_dims
    stype = str(getattr(winp, "section_type", "rect") or "rect")
    if stype == "rect":
        Lw_eff, tw_eff = (wall_dims(winp) if Lw is None or tw is None
                          else (float(Lw), float(tw)))
        gin = wall_shear_geometry(winp, Lw_eff, tw_eff)
        gout = wall_shear_geometry_out_of_plane(winp, Lw_eff, tw_eff)
        dia_h = float(getattr(winp, "dia_h", 0.0) or 0.0)
        s_h = float(getattr(winp, "s_h", 0.0) or 0.0)
        try:
            layers_h = int(getattr(winp, "layers_h", 0) or 0)
        except Exception:
            layers_h = 0
        ah = bar_area(dia_h) if dia_h > 0 else 0.0
        gin = dict(gin)
        gin.update({
            "direction": "in", "E_depth": Lw_eff, "E_other": tw_eff,
            "t_branch": tw_eff, "branches": layers_h,
            "Asw": layers_h * ah if layers_h > 0 else 0.0,
            "s_h": s_h,
            "sw_txt": (f"{layers_h}φ{dia_h:.0f} a{s_h:.0f}"
                       if layers_h > 0 and dia_h > 0 and s_h > 0
                       else "không có thép ngang"),
            "section_type": "rect",
        })
        gout = dict(gout)
        gout.update({
            "direction": "out", "E_depth": Lw_eff, "E_other": tw_eff,
            "t_branch": tw_eff, "branches": 2,
            "Asw": 2 * ah if dia_h > 0 else 0.0,
            "s_h": s_h,
            "sw_txt": (f"2φ{dia_h:.0f} a{s_h:.0f}"
                       if dia_h > 0 and s_h > 0
                       else "không có thép ngang"),
            "section_type": "rect",
        })
        return {"in": gin, "out": gout, "pending_out": None,
                "Ag": Lw_eff * tw_eff}
    # Đa giác + DXF: cùng hình học vật lý với TCVN.
    pgeom = wall_shear_geometry_poly(winp)
    rot = int(getattr(winp, "rot_deg", 0) or 0) % 360
    if rot in (90, 270):
        gin, gout = pgeom["geom_out"], pgeom["geom_in"]
    else:
        gin, gout = pgeom["geom_in"], pgeom["geom_out"]
    return {"in": gin, "out": gout,
            "pending_out": pgeom.get("pending_out"),
            "Ag": None}  # Ag lấy từ sec.gross_area ở engine


def check_wall_shear_aci_in_plane(V_ed, N_kN, fc_MPa, fyt_MPa,
                                  hw_mm, lw_mm, Acv_mm2, rho_t,
                                  Ag_mm2, geom, lambda_=LAMBDA_NW,
                                  special=False, ve_info=None):
    """Cắt trong MP ACI: §11.5.4 (ordinary) / §18.10.4 (special).

    V_ed: lực cắt thiết kế đã áp Ve (special) hoặc V_in (ordinary)
    — engine tính Ve trước khi gọi. Vn = (αc·λ·√f'c + ρt·fyt)·Acv;
    cap §11.5.4.2/§18.10.4.4 = 0,66·λ·√f'c·Acv. φVn với φ = 0,75.
    ve_info: dict {Omega_v, omega_v, ns, Mpr_kNm, Mu_kNm, Vu_kN}
    khi special (để ghi vào parts); None khi ordinary.
    Trả dict {V_d, V_cap, dc, ok, parts, note} (V_cap = φVn).
    """
    fc = float(fc_MPa)
    fyt = float(fyt_MPa)
    acv = float(Acv_mm2)
    ag = float(Ag_mm2)
    alpha_c = aci_alpha_c(hw_mm, lw_mm, N_kN, ag)
    sqrt_fc = math.sqrt(max(fc, 0.0))
    vn_conc = alpha_c * float(lambda_) * sqrt_fc * acv / 1000.0  # kN
    vn_steel = float(rho_t) * fyt * acv / 1000.0  # kN
    vn = vn_conc + vn_steel
    vn_cap = (ACI_VN_CAP_COEF * float(lambda_) * sqrt_fc * acv
              / 1000.0)  # kN (§11.5.4.2 / §18.10.4.4)
    vn_used = min(vn, vn_cap)
    phi_vn = PHI_SHEAR_ACI * vn_used
    v_d = float(V_ed)
    if phi_vn > 0:
        dc = abs(v_d) / phi_vn
    else:
        dc = 0.0 if abs(v_d) <= 1e-12 else float("inf")
    parts = {
        "b": float(geom.get("b", 0.0)), "h0": float(geom.get("h0", 0.0)),
        "Lw": float(geom.get("E_depth", 0.0)),
        "tw": float(geom.get("t_branch", 0.0)),
        "cover": float(geom.get("cover", 0.0)),
        "dia_h": float(geom.get("dia_h", 0.0)),
        "dia_v": float(geom.get("dia_v", 0.0)),
        "s_h": float(geom.get("s_h", 0.0)),
        "layers_h": int(geom.get("branches", 0) or 0),
        "Asw": float(geom.get("Asw", 0.0)),
        "sw_txt": geom.get("sw_txt", "—"),
        "steel_grade": f"fyt = {fyt:.0f} MPa",
        "Acv": acv, "Ag": ag, "fc": fc, "fyt": fyt,
        "lambda_": float(lambda_),
        "hw_lw": (float(hw_mm) / float(lw_mm)
                  if lw_mm else float("inf")),
        "alpha_c": alpha_c, "rho_t": float(rho_t),
        "Vn_conc": vn_conc, "Vn_steel": vn_steel, "Vn": vn,
        "Vn_cap": vn_cap, "phi": PHI_SHEAR_ACI, "phi_Vn": phi_vn,
        "special": bool(special),
    }
    if ve_info:
        parts.update({
            "Omega_v": ve_info.get("Omega_v"),
            "omega_v": ve_info.get("omega_v"),
            "ns": ve_info.get("ns"),
            "Mpr": ve_info.get("Mpr_kNm"),
            "Mu": ve_info.get("Mu_kNm"),
            "Vu": ve_info.get("Vu_kN"),
        })
    clause = ("ACI 318-19 §18.10.4 (tường đặc biệt — Ve theo "
              "§18.10.3.1)" if special
              else "ACI 318-19 §11.5.4 (tường thường)")
    note = (f"{clause}: Vn = (αc·λ·√f'c + ρt·fyt)·Acv, "
            f"αc = {alpha_c:.3f}, ρt = {float(rho_t):.5f}; "
            f"Vn ≤ 0,66·λ·√f'c·Acv (§11.5.4.2/§18.10.4.4); "
            f"φ = 0,75 (§21.2.1). Acv = b·lw (thân).")
    return {"V_d": v_d, "V_cap": phi_vn, "dc": dc,
            "ok": bool(phi_vn >= abs(v_d)), "parts": parts,
            "note": note}


def check_wall_shear_aci_out_of_plane(V_out, N_kN, fc_MPa, fyt_MPa,
                                      geom, Ag_mm2, As_vert_mm2,
                                      lambda_=LAMBDA_NW):
    """Cắt ngoài MP ACI: §11.5.5 → §22.5 (aci_shear_check của cột).

    geom: hình học ngoài MP (b = Lw, h0 theo tw). Thép ngang 2
    nhánh × φ(dia_h) @ s_h (quy ước app, quyết user 2026-10-25).
    rho_w = (As_vert/2)/(b·d) (thép dọc chịu kéo 1 mặt). Có/không
    thép tối thiểu theo Table 9.6.3.4 SI: Av,min/s = max(0,062·
    √f'c·bw/fyt; 0,35·bw/fyt). Trả dict cùng khung TCVN.
    """
    b = float(geom.get("b", 0.0))
    d = float(geom.get("h0", 0.0))
    s_h = float(geom.get("s_h", 0.0))
    asw = float(geom.get("Asw", 0.0))
    acv = b * d
    rho_w = ((float(As_vert_mm2) / 2.0) / (b * d)
             if b * d > 0 else 0.0)
    fyt = float(fyt_MPa)
    sqrt_fc = math.sqrt(max(float(fc_MPa), 0.0))
    av_min_s = (max(0.062 * sqrt_fc, 0.35) * b / fyt
                if fyt > 0 and b > 0 else 0.0)  # mm²/mm, Table 9.6.3.4 SI
    av_s_prov = asw / s_h if s_h > 0 and asw > 0 else 0.0
    has_min = bool(av_s_prov >= av_min_s) if av_min_s > 0 else True
    sh = aci_shear_check(Acv_mm2=acv, Ag_mm2=float(Ag_mm2),
                         fc_MPa=float(fc_MPa), Nu_kN=float(N_kN),
                         Vu_kN=abs(float(V_out)), Av_mm2=asw,
                         fyt_MPa=fyt, s_mm=s_h if s_h > 0 else 0.0,
                         d_mm=d, lambda_=float(lambda_),
                         has_min_shear=has_min, rho_w=rho_w)
    phi_vn = float(sh["phi_Vn_kN"])
    v_d = float(V_out)
    if phi_vn > 0:
        dc = abs(v_d) / phi_vn
    else:
        dc = 0.0 if abs(v_d) <= 1e-12 else float("inf")
    parts = {
        "b": b, "h0": d, "Lw": float(geom.get("E_depth", 0.0)),
        "tw": float(geom.get("t_branch", 0.0)),
        "cover": float(geom.get("cover", 0.0)),
        "dia_h": float(geom.get("dia_h", 0.0)),
        "dia_v": float(geom.get("dia_v", 0.0)),
        "s_h": s_h, "layers_h": int(geom.get("branches", 0) or 0),
        "Asw": asw, "sw_txt": geom.get("sw_txt", "—"),
        "steel_grade": f"fyt = {fyt:.0f} MPa",
        "Acv": acv, "Ag": float(Ag_mm2), "fc": float(fc_MPa),
        "fyt": fyt, "lambda_": float(lambda_),
        "rho_w": rho_w, "has_min_shear": has_min,
        "Av_min_s": av_min_s, "Av_s_prov": av_s_prov,
        "lambda_s": sh.get("lambda_s"),
        "Vc": sh.get("Vc_kN"), "Vs": sh.get("Vs_kN"),
        "phi": PHI_SHEAR_ACI, "phi_Vn": phi_vn,
        "Av_s_req": sh.get("Av_s_req"),
    }
    note = ("ACI 318-19 §11.5.5 → §22.5.5.1 (cắt một phương, qua "
            "aci_shear_check của cột): Vc theo (22.5.5.1) có/không "
            "thép tối thiểu Table 9.6.3.4; Vs = Av·fyt·d/s; "
            "φ = 0,75. b = Lw, d = tw − cover − dia_v − dia_h/2; "
            "thép ngang mặc định 2 nhánh × φ(dia_h) @ s_h (quy ước "
            "app, quyết user 2026-10-25).")
    return {"V_d": v_d, "V_cap": phi_vn, "dc": dc,
            "ok": bool(phi_vn >= abs(v_d)), "parts": parts,
            "note": note}


def check_wall_shear_ec2(V_ed, N_kN, fck_MPa, fyd_sw_MPa, geom,
                         Ag_mm2, As_vert_mm2, theta_deg=45.0):
    """Cắt EC2 §6.2 (trong hoặc ngoài MP — chỉ khác hình học).

    Tái dùng nguyên vẹn ec2_shear_check của cột (§6.2.2 VRd,c +
    §6.2.3 VRd,s/VRd,max; θ = 45°, ν1 = 0,6·(1−fck/250),
    Asl = As_vert/2, NEd kẹp ≥ 0 — đúng quy ước code cột).
    Asw/s = thép ngang của hướng đang kiểm / s_h.
    Trả dict cùng khung TCVN (V_cap = VRd).
    """
    bw = float(geom.get("b", 0.0))
    d = float(geom.get("h0", 0.0))
    s_h = float(geom.get("s_h", 0.0))
    asw = float(geom.get("Asw", 0.0))
    asw_s = asw / s_h if s_h > 0 and asw > 0 else 0.0
    asl = float(As_vert_mm2) / 2.0
    sh = ec2_shear_check(bw_mm=bw, d_mm=d, Ac_mm2=float(Ag_mm2),
                         fck_MPa=float(fck_MPa),
                         NEd_kN=max(float(N_kN), 0.0),
                         VEd_kN=abs(float(V_ed)), Asl_mm2=asl,
                         fyd_MPa=float(fyd_sw_MPa),
                         Asw_s_mm2mm=asw_s, theta_deg=theta_deg)
    vrd = float(sh["VRd_kN"])
    v_d = float(V_ed)
    if vrd > 0:
        dc = abs(v_d) / vrd
    else:
        dc = 0.0 if abs(v_d) <= 1e-12 else float("inf")
    parts = {
        "b": bw, "h0": d, "Lw": float(geom.get("E_depth", 0.0)),
        "tw": float(geom.get("t_branch", 0.0)),
        "cover": float(geom.get("cover", 0.0)),
        "dia_h": float(geom.get("dia_h", 0.0)),
        "dia_v": float(geom.get("dia_v", 0.0)),
        "s_h": s_h, "layers_h": int(geom.get("branches", 0) or 0),
        "Asw": asw, "sw_txt": geom.get("sw_txt", "—"),
        "steel_grade": f"fyd = {float(fyd_sw_MPa):.0f} MPa",
        "Ac": float(Ag_mm2), "fck": float(fck_MPa),
        "fyd_sw": float(fyd_sw_MPa),
        "Asl": asl, "Asw_s": asw_s,
        "VRd_c": sh.get("VRd_c_kN"), "VRd_max": sh.get("VRd_max_kN"),
        "VRd_s": sh.get("VRd_s_kN"), "VRd": vrd,
        "k": sh.get("k"), "rho_l": sh.get("rho_l"),
        "sigma_cp": sh.get("sigma_cp"), "vmin": sh.get("vmin"),
        "z_mm": sh.get("z_mm"), "theta_deg": float(theta_deg),
        "Asw_s_req": sh.get("Asw_s_req"),
        "reason": sh.get("reason", ""),
    }
    note = ("EN 1992-1-1 §6.2 (qua ec2_shear_check của cột): "
            "VRd,c theo §6.2.2, VRd,s/VRd,max theo §6.2.3, θ = 45°, "
            "ν1 = 0,6·(1−fck/250), Asl = As_vert/2, NEd kẹp ≥ 0 "
            "(đúng quy ước code cột).")
    return {"V_d": v_d, "V_cap": vrd, "dc": dc,
            "ok": bool(sh.get("ok", False)), "parts": parts,
            "note": note}
