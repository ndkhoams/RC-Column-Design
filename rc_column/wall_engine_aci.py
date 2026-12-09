"""Engine vách ACI 318-19 — lát A2 (2026-12-08).

Cùng shape dict trả về với wall_tcvn_full (xem wall_engine.py và
wall_engine_common.py): dc, ok, ok_all (= ok N–M), boundary,
shear_in, shear_out, sliding, detailing, ok_detail,
checks_included, checks_pending, slend, sec, meta, winp, details.

Điều khoản (đã đối chiếu văn bản thật, ACI 318M-19 SI):
- N–M: strain compatibility §22.4 qua fiber model (ACICapacity
  — cùng primitive với cột); KHÔNG dùng phương pháp đơn giản
  §11.5.3. φ theo §21.2 qua code cột sẵn có.
- Độ mảnh + bậc 2: ACI §6.6.4 qua moment_magnification của cột,
  nonsway δns, Qsway = 0 như cột; k = 1,0, Cm = 1,0 (M1 = M2 =
  mô men 1 tiết diện, như cột), EI = 0,4·Ec·Ig/(1+βdns).
  βdns = N_lt/N khi có tải dài hạn nhập tay (N_lt > 0, N > 0),
  ngược lại 0,6 (mặc định của cột). M2,min §6.6.4.5.4: code cột
  hiện KHÔNG áp (không có trong _aci_calculate_full) nên vách
  cũng KHÔNG áp — ghi rõ, không tự thêm. Không có cổng bỏ qua
  theo §6.2.5.1 như code cột (luôn phóng đại). λ hiển thị =
  k·Lu/r (r = √(Ig/Ag), k = 1,0) như cột — chỉ hiển thị.
- Cắt trong MP: §11.5.4 (ordinary) / §18.10.4 (special, Ve
  theo §18.10.3.1) — xem wall_shear_aci_ec2.py.
- Cắt ngoài MP: §11.5.5 → §22.5 (aci_shear_check của cột).
  C/U ngoài MP: GIỮ CHƯA KIỂM (Q1, user chốt vĩnh viễn).
- Cấu tạo: Table 11.6.1 / §11.6.2 / §11.7.2.1 (ordinary),
  §18.10.2.1/§18.10.2.2/§18.10.4.3 (special) —
  xem wall_detailing_aci_ec2.py.
- Vùng biên ACI (§18.10.6): lát A2b — trigger σ > 0,2f'c (§18.10.6.3),
  c danh nghĩa tại (Pu, Mn), (a)-(k) + §18.10.6.5 khi không kích
  hoạt (xem rc_column/wall_boundary_aci_ec2.py).
- Trượt mạch ngừng: CHƯA KIỂM vĩnh viễn — sliding ok=None (Q3,
  user chốt bỏ qua lát A5 2026-12-09; điều khoản ACI §22.9 đã
  tra, không mượn công thức chéo chuẩn).
- PDF: không đổi (giữ gate pdf_mixin.py, GĐ B).

ÁNH XẠ (ghi rõ là ánh xạ của app, không phải điều khoản riêng
cho vách trong chuẩn): trục trong MP, L0 = ψ × L, Acv = b ×
E_thân, hwcs = h_total, ns = round(h_total/h_story) — như TCVN.
Mpr cho Ωv: đường cong danh nghĩa (φ = 1,0) với fy × 1,25
(§18.10.3.1.2, thép dọc tại (N, θ_tải)); Mu = |Mα| (mô men
thiết kế hợp). hwcs/lw > 1,5 -> Ωv = max(Mpr/Mu, 1,5),
ngược lại 1,0.
"""

import math

from .aci_checker import (ACICapacity, aci_neutral_axis_at_N,
                          moment_magnification)
from .aci_materials import ACISteel, phi_factor
from .checker import section_inertia
from .wall_detailing_aci_ec2 import check_wall_detailing_aci
from .wall_engine import _rot_vec, _rot_vec_inv
from .wall_engine_common import (PENDING_SLIDING_A2,
                                 assemble_wall_result, wall_alpha,
                                 wall_l0_m, wall_loads, wall_pending_dict,
                                 wall_poly_frame, wall_rect_frame,
                                 wall_sigma_edge, wall_shear_geom)
from .wall_section import build_wall_section
from .wall_shear import wall_shear_geometry
from .wall_shear_aci_ec2 import (check_wall_shear_aci_in_plane,
                                 check_wall_shear_aci_out_of_plane)

BETA_DNS_DEFAULT = 0.6  # mặc định của cột khi không có tải dài hạn
PHI_EF_UNUSED = None


def _beta_dns(winp, N):
    """βdns (§6.6.4.4.1): tỷ số tải dọc dài hạn / tổng tải dọc.
    Có N_lt nhập tay (N_lt > 0, N > 0) -> N_lt/N; ngược lại 0,6
    (mặc định của cột). Trả (beta_dns, has_data)."""
    try:
        n_lt = float(getattr(winp, "N_lt", 0.0) or 0.0)
    except Exception:
        return BETA_DNS_DEFAULT, False
    if n_lt > 0 and N > 0:
        return n_lt / N, True
    return BETA_DNS_DEFAULT, False


def _magnify_dir(N, M_dir, l0_mm, Ig_mm4, Ec_MPa, beta_dns, pd_method):
    """Phóng đại 1 phương theo §6.6.4 (mirror cột): trả
    (M_d, delta_ns, Pc_kN, lambda_klu_r). pd_method == "none" ->
    δns = 1 (M_d = M_dir) nhưng Pc vẫn tính để hiển thị."""
    mm = moment_magnification(Pu_kN=N, M1_kNm=M_dir, M2_kNm=M_dir,
                              lu_mm=l0_mm, k=1.0, Ec_MPa=Ec_MPa,
                              Ig_mm4=Ig_mm4, beta_dns=beta_dns)
    pc = mm.get("Pc_kN")
    delta = mm.get("delta_ns", 1.0)
    if pd_method == "none":
        return M_dir, 1.0, pc, delta
    return M_dir * delta, delta, pc, delta


def _mpr_at_N(sec, conc, steel, N, theta_deg):
    """Mpr (§18.10.3.1.2): mô men DANH NGHĨA (φ = 1,0) tại (N, θ)
    với thép dọc fy × 1,25, mô men hướng đúng θ_tải.

    Lấy từ solver exact (boundary_fast của ACICapacity với
    fy×1.25 — cùng primitive với moment_capacity/dc_ratio),
    rồi chia lại φ của trạng thái đó để ra danh nghĩa:
    Mpr = capacity_thiết_kế / φ(eps_t). KHÔNG dùng
    aci_interaction_curve ở đây: đường cong đó quét mặt phẳng
    biến dạng với hướng gradient cố định và báo M = |ΣσA·yp|
    (thành phần mô men theo hướng gradient) — ở góc xiên nó
    KHÔNG phải khả năng theo hướng θ_tải (đã kiểm: θ=57,1°,
    N=2528 kN, curve cho 2447 kN·m trong khi exact cho
    ~1066 kN·m danh nghĩa), nên Mpr theo curve sẽ phóng đại
    Ωv và Ve sai. (check_column_aci chỉ dùng curve để hiển thị
    Mn tại B, không dùng cho kết luận.)"""
    try:
        fy_pr = float(getattr(steel, "fy", 0.0) or 0.0) * 1.25
        steel_pr = ACISteel(fy=fy_pr)
        cap_pr = ACICapacity(sec, conc, steel_pr, tied=True)
        b = cap_pr._exact.boundary_fast(N, float(theta_deg))
        if not b:
            return 0.0
        phi = phi_factor(max(float(b.get("eps_t", 0.0)), 0.0),
                         steel_pr.eps_y, True)
        if phi <= 1e-12:
            return 0.0
        return float(b["capacity"]) / phi
    except Exception:
        return 0.0


def _ve_special(sec, conc, steel, winp, N, V_in, Mu, alpha_deg,
                hw_mm, lw_mm):
    """Ve theo §18.10.3.1: Ωv·ωv·Vu ≤ 3Vu. Trả (Ve, ve_info)."""
    hwcs = float(hw_mm)
    lw = float(lw_mm)
    vu = abs(float(V_in))
    ratio = hwcs / lw if lw > 0 else float("inf")
    if ratio > 1.5:
        mpr = _mpr_at_N(sec, conc, steel, N, alpha_deg)
        omega_v_factor = max(mpr / Mu, 1.5) if Mu > 1e-9 else float("inf")
    else:
        mpr = None
        omega_v_factor = 1.0
    try:
        h_story = float(getattr(winp, "h_story", 0.0) or 0.0)
    except Exception:
        h_story = 0.0
    if h_story > 0:
        ns = max(round(hwcs / h_story), 0.00028 * hwcs)
    else:
        ns = max(1, 0.00028 * hwcs)
    if ratio < 2.0:
        omega_v = 1.0
    else:
        if ns <= 6:
            omega_v = min(0.9 + ns / 10.0, 1.3)
        else:
            omega_v = min(1.3 + ns / 30.0, 1.8)
    ve = min(omega_v_factor * omega_v * vu, 3.0 * vu)
    ve_info = {"Omega_v": omega_v_factor, "omega_v": omega_v,
               "ns": ns, "Mpr_kNm": mpr, "Mu_kNm": Mu, "Vu_kN": vu}
    return ve, ve_info


def wall_aci_full(winp, conc, steel, model: str = "aci",
                  loads: dict = None, case_info: dict = None,
                  mesh_step: float = None, n_angles: int = 24,
                  steel_sw=None, seismic_shear: bool = False) -> dict:
    """Kiểm tra N–M vách theo ACI 318-19 cho 1 tổ hợp (engine thuần).

    winp: WallInput; conc: ACIConcrete; steel: ACISteel (thép dọc);
    steel_sw: ACISteel thép ngang (GUI truyền từ ô fyt; None ->
    fallback thép dọc). seismic_shear: True = tổ hợp động đất
    (hoặc nhập tay khi cờ DCM bật) VÀ seismic_class = "special"
    -> cắt trong MP kiểm ở Ve (§18.10.3.1); ordinary hoặc
    seismic off -> V_d = V_in. N–M không đổi trong mọi trường hợp.
    Đơn vị: kN, kN·m, mm, MPa. N nén dương.
    """
    N, M_in, M_out, V_in, V_out, T = wall_loads(winp, loads)
    special = (str(getattr(winp, "seismic_class", "ordinary") or "")
               == "special") and bool(seismic_shear)

    sec, meta = build_wall_section(winp, conc, steel,
                                   mesh_step=mesh_step)
    is_poly = (getattr(sec, "kind", "rect") == "poly")
    stype = str(getattr(winp, "section_type", "rect") or "rect")
    pd_method = str(getattr(winp, "pd_method", "tcvn") or "tcvn")
    l0 = wall_l0_m(winp)
    l0_in_m, l0_out_m = l0["l0_in_m"], l0["l0_out_m"]
    beta_dns, lt_has = _beta_dns(winp, N)

    # Thép ngang: GUI truyền ACISteel(fy=fyt); None -> thép dọc.
    fyt_sw = float(getattr(steel_sw, "fy", 0.0) or 0.0) \
        if steel_sw is not None else float(getattr(steel, "fy", 0.0) or 0.0)
    if steel_sw is None:
        steel_sw = steel

    if not is_poly:
        frame = wall_rect_frame(sec, winp)
        Lw, tw = frame["Lw"], frame["tw"]
        Ix, Iy, Isx, Isy = (frame["Ix"], frame["Iy"],
                            frame["Isx"], frame["Isy"])
        Ag = frame["Ag"]
        ix_r, iy_r = frame["ix"], frame["iy"]
        axis_in_rot = "x"
        rot = 0
        lam_in = l0_in_m * 1000.0 / iy_r if iy_r > 0 else float("inf")
        lam_out = l0_out_m * 1000.0 / ix_r if ix_r > 0 else float("inf")
        # Trong MP <-> khe Iy (My = M_in); ngoài MP <-> khe Ix.
        M_in_d, fac_in, ncr_in, _ = _magnify_dir(
            N, M_in, l0_in_m * 1000.0, Iy, conc.Ec, beta_dns, pd_method)
        M_out_d, fac_out, ncr_out, _ = _magnify_dir(
            N, M_out, l0_out_m * 1000.0, Ix, conc.Ec, beta_dns,
            pd_method)
        e0_in = abs(M_in) / N * 1000.0 if N > 0 else 0.0
        e0_out = abs(M_out) / N * 1000.0 if N > 0 else 0.0
        ea_in = ea_out = 0.0  # ACI không có ea ngẫu nhiên trong luồng này
        Mx_d, My_d = M_out_d, M_in_d
        Ig_in = Iy
        d_edge = Lw / 2.0
        h_in, h_out = Lw, tw
        i_in, i_out = iy_r, ix_r
        slend_note = (
            "ACI 318-19 §6.6.4 (nonsway, Q = 0 như cột): δns theo "
            "(6.6.4.5.2), k = 1,0, Cm = 1,0, EI = 0,4·Ec·Ig/(1+βdns)"
            f", βdns = {beta_dns:.3f}"
            f"{' (từ tải dài hạn nhập tay)' if lt_has else ' (mặc định cột)'}; "
            "M2,min §6.6.4.5.4: code cột hiện KHÔNG áp nên vách "
            "cũng KHÔNG áp (ghi rõ). Không có cổng bỏ qua theo "
            "§6.2.5.1 như code cột (luôn phóng đại). λ hiển thị = "
            "k·Lu/r (r = √(Ig/Ag)) — chỉ hiển thị. "
            "pd_method 'none' -> δns = 1 cả 2 phương.")
    else:
        pf = wall_poly_frame(sec, winp)
        axis_in_rot = pf["axis_in"]
        rot = pf["rot"]
        Lw, tw = pf["cx_r"], pf["cy_r"]
        Ix, Iy, Isx, Isy = pf["Ix"], pf["Iy"], pf["Isx"], pf["Isy"]
        Ag = pf["Ag"]
        lam_in, lam_out = pf["lam_in"], pf["lam_out"]
        h_in, h_out = pf["h_in"], pf["h_out"]
        i_in, i_out = pf["i_in"], pf["i_out"]
        Ig_in = pf["Ig_in"]
        d_edge = pf["d_edge"]
        M_in_d, fac_in, ncr_in, _ = _magnify_dir(
            N, M_in, pf["l0_in_m"] * 1000.0, pf["Ig_in"], conc.Ec,
            beta_dns, pd_method)
        M_out_d, fac_out, ncr_out, _ = _magnify_dir(
            N, M_out, pf["l0_out_m"] * 1000.0, pf["Ig_out"], conc.Ec,
            beta_dns, pd_method)
        e0_in = abs(M_in) / N * 1000.0 if N > 0 else 0.0
        e0_out = abs(M_out) / N * 1000.0 if N > 0 else 0.0
        ea_in = ea_out = 0.0
        if axis_in_rot == "x":
            Mx_dr, My_dr = M_out_d, M_in_d
        else:
            Mx_dr, My_dr = M_in_d, M_out_d
        Mx_d, My_d = _rot_vec_inv(Mx_dr, My_dr, rot)
        slend_note = (
            "Đa giác (ACI): §6.6.4 như vách phẳng, mỗi phương độc "
            "lập với (L0, Ig, i) của phương đó (Ig/i từ đa giác "
            "thật quanh trọng tâm, khung đã xoay; λ = L0/i). "
            "M2,min §6.6.4.5.4: code cột hiện KHÔNG áp nên vách "
            "cũng KHÔNG áp. Không có cổng bỏ qua §6.2.5.1 như "
            "cột. Tải N/M hiểu tại trọng tâm tiết diện nguyên "
            "(khung trọng tâm).")
        if stype == "dxf":
            slend_note = (
                f"Tiết diện DXF (file "
                f"{str(getattr(winp, 'dxf_file', '') or '—')}; bbox "
                f"{float(sec.cx):.0f}x{float(sec.cy):.0f} mm; trục "
                f"trong MP đã chọn: {axis_in_rot} — theo cạnh bbox "
                f"dài nhất). " + slend_note)

    sigma_edge = wall_sigma_edge(N, M_in, Ag, Ig_in, d_edge)

    # --- Sức bền tiết diện: solver fiber exact (tia song trục) ---
    cap = ACICapacity(sec, conc, steel, tied=True, n_angles=n_angles)
    r = cap.dc_ratio(N, Mx_d, My_d)
    dc = r["dc"]
    fs_val = 1.0 / dc if dc > 1e-12 else float("inf")
    alpha_solver = (math.degrees(math.atan2(Mx_d, My_d)) % 360.0
                    if abs(Mx_d) + abs(My_d) > 1e-9 else 0.0)
    alpha_deg = wall_alpha(M_out_d, M_in_d)
    Malpha = math.hypot(Mx_d, My_d)
    M_cap = cap.moment_capacity(N, alpha_solver) \
        if Malpha > 1e-9 else 0.0

    c_neutral = None
    na_info = None
    try:
        na_info = aci_neutral_axis_at_N(sec, conc, steel, r["BN"],
                                        alpha_solver, tied=True)
        if na_info.get("found"):
            c_neutral = na_info.get("na_depth")
    except Exception:
        na_info = None

    # --- Chi tiết N–M (thuyết minh, không đổi số) ---
    if is_poly:
        _layout_line = meta.get("layout_text") or ""
        _sec_line = ((
            f"Tiết diện vách DXF (file "
            f"{str(getattr(winp, 'dxf_file', '') or '—')}; bbox "
            f"{float(sec.cx):.0f}x{float(sec.cy):.0f} mm, khung "
            f"trọng tâm; trục trong MP đã chọn: {axis_in_rot} — "
            f"theo cạnh bbox dài nhất (x nếu bbox_x >= bbox_y, "
            f"ngược lại y); Ag = {Ag:.0f} mm², "
            f"As = {sec.steel_area:.0f} mm² "
            f"(µ = {sec.reinforcement_ratio * 100:.2f}%)")
            if stype == "dxf" else
            f"Tiết diện vách đa giác {stype} (bbox "
            f"{float(sec.cx):.0f}x{float(sec.cy):.0f} mm, khung "
            f"trọng tâm; trục trong MP: {axis_in_rot} — "
            f"Ag = {Ag:.0f} mm², "
            f"As = {sec.steel_area:.0f} mm² "
            f"(µ = {sec.reinforcement_ratio * 100:.2f}%)")
    else:
        _layout_line = meta.get("layout_text") or (
            f"Thép: biên {meta['n_be_left'] + meta['n_be_right']} thanh "
            f"d{float(winp.dia_be):.0f}, phân bố đứng {meta['n_web']} thanh "
            f"d{float(winp.dia_v):.0f} (bước thực "
            f"{meta['s_v_actual'] if meta['s_v_actual'] else 0:.0f} mm)")
        _sec_line = (
            f"Tiết diện vách {Lw:.0f}x{tw:.0f} mm, Ag = {Ag:.0f} mm², "
            f"As = {sec.steel_area:.0f} mm² "
            f"(µ = {sec.reinforcement_ratio * 100:.2f}%)")
    details = [
        _sec_line,
        _layout_line,
        f"Ngoài mặt phẳng (Phương Y): L0 = ψ x L = {l0['psi_y']:g} x "
        f"{l0['Ly_m']:.2f} = {l0_out_m:.2f} m, λ = {lam_out:.1f}, "
        f"e1 = {abs(M_out) * 1000.0 / N:.1f} mm, "
        f"Ncr = {ncr_out:.0f} kN, δns = {fac_out:.3f} "
        f"-> M_out* = {M_out_d:.1f} kN·m" if N > 0 else
        f"Ngoài mặt phẳng (Phương Y): L0 = ψ x L = {l0['psi_y']:g} x "
        f"{l0['Ly_m']:.2f} = {l0_out_m:.2f} m, λ = {lam_out:.1f}; "
        f"N <= 0 nên không áp phóng đại -> M_out* = {M_out_d:.1f} kN·m",
        f"Trong mặt phẳng (Phương X): L0 = ψ x L = {l0['psi_x']:g} x "
        f"{l0['Lx_m']:.2f} = {l0_in_m:.2f} m, λ = {lam_in:.1f}, "
        f"e1 = {abs(M_in) * 1000.0 / N:.1f} mm, "
        f"Ncr = {ncr_in:.0f} kN, δns = {fac_in:.3f} "
        f"-> M_in* = {M_in_d:.1f} kN·m" if N > 0 else
        f"Trong mặt phẳng (Phương X): L0 = ψ x L = {l0['psi_x']:g} x "
        f"{l0['Lx_m']:.2f} = {l0_in_m:.2f} m, λ = {lam_in:.1f}; "
        f"N <= 0 nên không áp phóng đại -> M_in* = {M_in_d:.1f} kN·m",
        f"Góc α hiển thị (ETABS: atan2(M_out*, M_in*)) "
        f"= {alpha_deg:.1f}°, "
        f"góc solver (khung trọng tâm, dùng cho Mα,u/vùng nén) "
        f"= {alpha_solver:.1f}°, "
        f"Mα = {Malpha:.1f} kN·m, "
        f"Mα,u = {M_cap:.1f} kN·m tại N = {N:.1f} kN",
        f"D/C = {dc:.3f} (FS = {fs_val:.2f}) -> "
        f"{'ĐẠT' if r['ok'] else 'KHÔNG ĐẠT'} (chỉ N–M; cắt kết "
        f"luận riêng ở dưới, PDF cho loại này đang làm ở lát sau)"
        if is_poly else
        f"D/C = {dc:.3f} (FS = {fs_val:.2f}) -> "
        f"{'ĐẠT' if r['ok'] else 'KHÔNG ĐẠT'} (chỉ N–M)",
    ]
    if pd_method == "none":
        details.append("Phương pháp uốn dọc: KHÔNG xét bổ sung uốn dọc "
                       "(δns = 1 cả 2 phương theo mục 4).")
    if c_neutral is not None and math.isfinite(c_neutral):
        details.append(f"Chiều cao vùng nén tại điểm biên B: "
                       f"c = {c_neutral:.0f} mm")
    details.append(f"Ứng suất nén mép (đàn hồi): σ = {sigma_edge:.2f} MPa "
                   f"(tiêu chí kích hoạt vùng biên §18.10.6.3 — xem mục 6)")

    # --- Cắt: tính SAU và ĐỘC LẬP với N–M; lỗi 1 phương chỉ làm
    # phương đó pending. DCM/special chỉ cắt trong MP.
    gin, gout, pending_out, _ag = wall_shear_geom(winp, sec, is_poly)
    h_total = float(getattr(winp, "h_total", 0.0) or 0.0)
    shear_in = {"V_d": V_in, "V_raw": V_in, "seismic_factor": 1.0,
                "seismic_applied": False, "V_cap": None, "dc": None,
                "ok": None, "parts": {},
                "note": "Cắt trong mặt phẳng: lỗi khi tính (xem chi tiết)"}
    shear_lines = []
    try:
        if gin is None:
            raise ValueError(pending_out or "không tính được hình học cắt")
        lw_in = float(gin.get("E_depth", 0.0))
        acv_in = float(gin.get("b", 0.0)) * lw_in
        s_h = float(gin.get("s_h", 0.0))
        rho_t = (float(gin.get("Asw", 0.0)) / s_h / float(gin.get("b", 1.0))
                 if s_h > 0 and float(gin.get("b", 0.0)) > 0 else 0.0)
        ve_info = None
        v_in_d = V_in
        seis_factor = 1.0
        if special:
            ve, ve_info = _ve_special(sec, conc, steel, winp, N, V_in,
                                      Malpha, alpha_deg, h_total, lw_in)
            v_in_d = ve
            seis_factor = ve / V_in if V_in else 0.0
        shear_in = check_wall_shear_aci_in_plane(
            v_in_d, N, conc.fc, fyt_sw, h_total, lw_in, acv_in, rho_t,
            Ag, gin, lambda_=1.0, special=special, ve_info=ve_info)
        shear_in["V_raw"] = V_in
        shear_in["seismic_factor"] = seis_factor
        shear_in["seismic_applied"] = bool(special)
        shear_in["parts"]["V_raw"] = V_in
        shear_in["parts"]["seismic_factor"] = seis_factor
        shear_in["parts"]["seismic_applied"] = bool(special)
        p = shear_in["parts"]
        dc_txt = (f"{shear_in['dc']:.3f}"
                  if shear_in["dc"] is not None
                  and math.isfinite(shear_in["dc"]) else "∞")
        if special:
            shear_lines.append(
                f"Lực cắt thiết kế Ve (ACI 318-19 §18.10.3.1, tường "
                f"đặc biệt): Ve = Ωv·ωv·Vu ≤ 3Vu; Ωv = "
                f"{ve_info['Omega_v']:.2f}"
                f" (Mpr = {ve_info['Mpr_kNm']:.0f} kN·m, Mu = "
                f"{ve_info['Mu_kNm']:.0f} kN·m), ωv = "
                f"{ve_info['omega_v']:.2f} (ns = {ve_info['ns']:.2f}), "
                f"Vu = {V_in:.1f} kN -> Ve = {v_in_d:.1f} kN.")
        shear_lines.append(
            f"Cắt trong mặt phẳng (ACI 318-19 "
            f"{'§18.10.4 (tường đặc biệt)' if special else '§11.5.4 (tường thường)'}): "
            f"V2 = {V_in:.1f} kN; b = {p['b']:.0f} mm, h0 = {p['h0']:.0f} "
            f"mm, thép ngang {p['sw_txt']} (fyt = {fyt_sw:.0f} MPa, "
            f"Asw = {p['Asw']:.0f} mm²); αc = {p['alpha_c']:.3f}, "
            f"ρt = {p['rho_t']:.5f}, hw/lw = {p['hw_lw']:.2f}; "
            f"Vn = {p['Vn']:.1f} kN (bê tông {p['Vn_conc']:.1f} + thép "
            f"{p['Vn_steel']:.1f}), Vn ≤ {p['Vn_cap']:.1f} kN, "
            f"φVn = {p['phi_Vn']:.1f} kN (φ = 0,75)")
        shear_lines.append(
            f"  V_cap = φVn = {shear_in['V_cap']:.1f} kN, D/C cắt = "
            f"{dc_txt} -> {'ĐẠT' if shear_in['ok'] else 'KHÔNG ĐẠT'} "
            f"(kết luận cắt RIÊNG, không đổi kết luận N–M)")
    except Exception as ex:
        shear_in = {"V_d": V_in, "V_raw": V_in, "seismic_factor": 1.0,
                    "seismic_applied": False, "V_cap": None, "dc": None,
                    "ok": None, "parts": {},
                    "note": f"Cắt trong mặt phẳng: lỗi khi tính: {ex}"}
        shear_lines.append(f"Cắt trong mặt phẳng: lỗi khi tính: {ex}")
    details += shear_lines

    # --- Cắt ngoài MP ---
    shear_out = {"V_d": V_out, "V_cap": None, "dc": None, "ok": None,
                 "parts": {},
                 "note": "Cắt ngoài mặt phẳng: lỗi khi tính (xem chi tiết)"}
    shear_out_lines = []
    if gout is None:
        shear_out = {"V_d": V_out, "V_cap": None, "dc": None, "ok": None,
                     "parts": {},
                     "note": pending_out or
                     "Cắt ngoài mặt phẳng: CHƯA KIỂM"}
        shear_out_lines = [shear_out["note"]]
    else:
        try:
            shear_out = check_wall_shear_aci_out_of_plane(
                V_out, N, conc.fc, fyt_sw, gout, Ag, sec.steel_area)
            q = shear_out["parts"]
            dc_o_txt = (f"{shear_out['dc']:.3f}"
                        if shear_out["dc"] is not None
                        and math.isfinite(shear_out["dc"]) else "∞")
            shear_out_lines.append(
                f"Cắt ngoài mặt phẳng (ACI 318-19 §11.5.5 → §22.5.5.1): "
                f"V3 = {V_out:.1f} kN; b = Lw = {q['b']:.0f} mm, "
                f"h0 = {q['h0']:.0f} mm (tw − cover − dia_v − dia_h/2), "
                f"thép ngang {q['sw_txt']} (fyt = {fyt_sw:.0f} MPa, "
                f"Asw = {q['Asw']:.0f} mm²); Vc = {q['Vc']:.1f} kN, "
                f"Vs = {q['Vs']:.1f} kN, φVn = {q['phi_Vn']:.1f} kN "
                f"(φ = 0,75; không phóng đại DCM)")
            shear_out_lines.append(
                f"  V_cap = φVn = {shear_out['V_cap']:.1f} kN, D/C cắt "
                f"ngoài MP = {dc_o_txt} -> "
                f"{'ĐẠT' if shear_out['ok'] else 'KHÔNG ĐẠT'} "
                f"(kết luận cắt RIÊNG, không đổi kết luận N–M)")
        except Exception as ex:
            shear_out = {"V_d": V_out, "V_cap": None, "dc": None,
                         "ok": None, "parts": {},
                         "note": f"Cắt ngoài mặt phẳng: lỗi khi tính: {ex}"}
            shear_out_lines.append(
                f"Cắt ngoài mặt phẳng: lỗi khi tính: {ex}")
    details += shear_out_lines
    details.append("Trượt mạch ngừng chân vách: CHƯA kiểm — "
                   + PENDING_SLIDING_A2)

    # --- Vùng biên ACI (§18.10.6): lát A2b — chỉ thay dict
    # boundary; không chạm N–M/cắt. Lỗi -> ok=None (pending),
    # không đánh sập kết quả N–M/cắt.
    try:
        from .wall_boundary_aci_ec2 import check_wall_boundary_aci
        _b_rot = 0
        _b_u_min, _b_u_max = -Lw / 2.0, Lw / 2.0
        if is_poly:
            _b_rot = int(getattr(winp, "rot_deg", 0) or 0) % 360
            _b_verts = (getattr(sec, "poly_verts", None) or [[]])[0] or []
            if _b_verts:
                _b_uv = []
                for (_vx, _vy) in _b_verts:
                    _brx, _bry = _rot_vec(_vx, _vy, _b_rot)
                    _b_uv.append(_brx if axis_in_rot == "x" else _bry)
                _b_u_min, _b_u_max = min(_b_uv), max(_b_uv)
        boundary = check_wall_boundary_aci(
            winp, conc, steel, cap=cap, sec=sec, N=N, M_in=M_in,
            V_in=V_in, Ag=Ag, Lw=Lw, tw=tw, Ig_in=Ig_in,
            d_edge=d_edge, sigma_edge=sigma_edge,
            alpha_solver_deg=alpha_solver, c_neutral=c_neutral,
            axis_in=axis_in_rot, rot_deg=_b_rot,
            u_min=_b_u_min, u_max=_b_u_max, stype=stype,
            fyt_MPa=fyt_sw, seismic=bool(special))
    except Exception as _b_ex:
        boundary = wall_pending_dict(
            "boundary",
            f"Vùng biên ACI (§18.10.6): lỗi khi tính: {_b_ex}")
    details.append(f"Vùng biên ACI (§18.10.6): {boundary['note']}")
    sliding = wall_pending_dict("sliding", PENDING_SLIDING_A2)

    # --- Cấu tạo & ρmin ACI ---
    try:
        h0_in = float(gin["h0"]) if gin else None
        # ρt cần cho sức bền (§11.5.4.3) để áp "need not exceed"
        # cho ρl §11.6.2 (chỉ ordinary).
        rho_t_req = None
        if not special and shear_in.get("parts"):
            p = shear_in["parts"]
            acv = float(p.get("Acv", 0.0))
            if acv > 0 and fyt_sw > 0:
                v_ed = abs(float(shear_in.get("V_d", V_in)))
                rho_t_req = max(0.0, (v_ed / (0.75 * acv)
                                      - p["alpha_c"] * math.sqrt(conc.fc))
                                / fyt_sw)
        detailing = check_wall_detailing_aci(
            winp, sec=sec, meta=meta, Ag=Ag, Lw=Lw, tw=tw,
            h0_in=h0_in, axis_in=axis_in_rot, rot_deg=rot, Vu=V_in,
            shear_in=shear_in, fc_MPa=conc.fc,
            fy_MPa=float(getattr(steel, "fy", 0.0) or 0.0),
            fyt_MPa=fyt_sw, special=special,
            rho_t_req_strength=rho_t_req)
    except Exception as d_ex:
        detailing = {"items": [], "ok": None, "As_vert": None,
                     "rho_l": None, "rho_t": None, "hw_lw": None,
                     "note": f"Cấu tạo: lỗi khi tính: {d_ex}"}

    slend = {
        "l0_out": l0_out_m * 1000.0, "lambda_out": lam_out,
        "l0_in": l0_in_m * 1000.0, "lambda_in": lam_in,
        "pd_method": pd_method,
        "psi_x": l0["psi_x"], "psi_y": l0["psi_y"],
        "Lx_m": l0["Lx_m"], "Ly_m": l0["Ly_m"],
        "lambda_lim": None,
        "second_order": bool(fac_out > 1.0 or fac_in > 1.0),
        "factor_out": fac_out, "Ncr_out": ncr_out,
        "factor_in": fac_in, "Ncr_in": ncr_in,
        "note": slend_note,
    }

    return assemble_wall_result(
        std="aci", winp=winp, sec=sec, meta=meta, model=model,
        case_info=case_info, N=N, M_in=M_in, M_out=M_out,
        V_in=V_in, V_out=V_out, T=T,
        M_in_d=M_in_d, M_out_d=M_out_d, Mx_d=Mx_d, My_d=My_d, r=r,
        cap=cap, alpha_deg=alpha_deg, alpha_solver_deg=alpha_solver,
        Malpha=Malpha, M_cap=M_cap, na_info=na_info,
        c_neutral=c_neutral, sigma_edge=sigma_edge,
        Ix=Ix, Iy=Iy, Isx=Isx, Isy=Isy,
        phi_L=beta_dns, phi_L_in=beta_dns, phi_L_out=beta_dns,
        lt_has_data=lt_has, e0_in=e0_in, ea_in=ea_in,
        e0_out=e0_out, ea_out=ea_out, slend=slend,
        axis_in_rot=axis_in_rot, stype=stype,
        boundary=boundary, shear_in=shear_in, shear_out=shear_out,
        sliding=sliding, detailing=detailing, details=details)
