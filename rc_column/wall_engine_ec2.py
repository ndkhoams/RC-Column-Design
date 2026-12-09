"""Engine vách EC2 EN 1992-1-1 — lát A2 (2026-12-08).

Cùng shape dict trả về với wall_tcvn_full (xem wall_engine.py và
wall_engine_common.py): dc, ok, ok_all (= ok N–M), boundary,
shear_in, shear_out, sliding, detailing, ok_detail,
checks_included, checks_pending, slend, sec, meta, winp, details.

Điều khoản (đã đối chiếu văn bản thật):
- N–M: strain compatibility qua fiber model (EC2Capacity — cùng
  primitive với cột). γc/γs qua code cột sẵn có (γc = 1,5,
  γs = 1,15, αcc = 1,0).
- Độ mảnh + bậc 2: EC2 §5.8.3.1 (λlim = 20·A·B·C/√n) +
  §5.8.7 phương pháp độ cứng danh nghĩa qua ec2_design_moment
  của cột (method = "stiffness" như cột; unbraced = False;
  const_moment = True — mô men bậc 1 coi như không đổi dọc
  chiều cao, phía bảo thủ, như cột). φef = 1,21 (fallback của
  cột — vách chưa có tải dài hạn từng tổ hợp TX_*). M_top =
  M_bot = |M| 1 tiết diện (như cột). Dấu mô men thiết kế khôi
  phục theo dấu mô men bậc 1 gốc (như cột: M = 0 -> dấu +).
  pd_method "none" -> M_d = M gốc, factor = 1,0 (λ/λlim vẫn
  tính để hiển thị).
- Cắt trong MP: EN 1992-1-1 §6.2 (ec2_shear_check của cột) +
  DCM: VEd = 1,5 × V phân tích (EN 1998-1 §5.4.2.4(7)).
  Envelope Figure 5.4 cho hệ kép KHÔNG áp (chỉ kiểm 1 tiết
  diện chân vách — ghi rõ). Tường nhẹ §5.4.2.5 là loại tường
  KHÁC, không áp cho tường dẻo DCM.
- Cắt ngoài MP: §6.2 với tiết diện ngoài MP tương tự (không
  phóng đại DCM). C/U ngoài MP: GIỮ CHƯA KIỂM (Q1, user chốt
  vĩnh viễn).
- Cấu tạo: EN 1992-1-1 §9.6.2/§9.6.3/§9.6.4 —
  xem wall_detailing_aci_ec2.py.
- Vùng biên EC2/EN 1998-1 (§5.4.3.4 DCM): lát A2b — DCM bật ->
  bắt buộc (trừ miễn (7)), Lc sàn, ρ ≥ 0,5%, đai (5.18),
  νd ≤ 0,4, ε_edge điểm thiết kế (máy parabola-rectangle, chỉ
  ghi nhận — xem rc_column/wall_boundary_aci_ec2.py).
- Trượt mạch ngừng: CHƯA KIỂM vĩnh viễn — sliding ok=None (Q3,
  user chốt bỏ qua lát A5 2026-12-09; điều khoản EC2 §6.2.5 đã
  tra, không mượn công thức chéo chuẩn).
- PDF: không đổi (giữ gate pdf_mixin.py, GĐ B).

ÁNH XẠ (ghi rõ là ánh xạ của app, không phải điều khoản riêng
cho vách trong chuẩn): trục trong MP, L0 = ψ × L, Asl =
As_vert/2, θ = 45°, ν1 = 0,6·(1−fck/250) (Note 1 của (6.6N),
như code cột), NEd kẹp ≥ 0 (như code cột) — xem
wall_shear_aci_ec2.py.
"""

import math

from .ec2_checker import (EC2Capacity, ec2_design_moment,
                          ec2_neutral_axis_at_N,
                          ec2_second_order_stiffness)
from .checker import section_inertia
from .wall_detailing_aci_ec2 import check_wall_detailing_ec2
from .wall_engine import _rot_vec, _rot_vec_inv
from .wall_engine_common import (PENDING_SLIDING_A2,
                                 assemble_wall_result, wall_alpha,
                                 wall_l0_m, wall_loads, wall_pending_dict,
                                 wall_poly_frame, wall_rect_frame,
                                 wall_sigma_edge, wall_shear_geom)
from .wall_section import build_wall_section
from .wall_shear_aci_ec2 import check_wall_shear_ec2

PHI_EF = 1.21  # fallback của cột (vách chưa có TX_* từng tổ hợp)
SEISMIC_SHEAR_FACTOR_DCM = 1.5  # EN 1998-1 §5.4.2.4(7)


def _ec2_dir(N, M_dir, l0_mm, i_mm, h_mm, Ic_mm4, Is_mm4, Ac_mm2,
             As_mm2, conc, steel, d_mm, pd_method):
    """Mô men thiết kế 1 phương theo EC2 (mirror cột).

    Trả dict {M_d, factor, Ncr, lambda_sl, lambda_lim, e0, ea,
    second_order, dm} với M_d đã khôi phục dấu theo dấu M gốc
    (M = 0 -> dấu +, như cột). Ncr luôn là số (param table
    format Ncr bằng f"{:.0f}"): khi không mảnh/kéo, NB tính
    thêm qua ec2_second_order_stiffness chỉ để hiển thị.
    pd_method == "none": M_d = M gốc, factor = 1,0 (λ/λlim/ei
    vẫn tính để hiển thị)."""
    dm = ec2_design_moment(
        NEd_kN=N, M_top_kNm=abs(M_dir), M_bot_kNm=abs(M_dir),
        l0_mm=l0_mm, i_mm=i_mm, h_mm=h_mm, Ac_mm2=Ac_mm2,
        As_mm2=As_mm2, fcd_MPa=conc.fcd, fyd_MPa=steel.fyd,
        Ecm_MPa=conc.Ecm, Ic_mm4=Ic_mm4, Is_mm4=Is_mm4,
        Es_MPa=steel.Es, fck_MPa=conc.fck, unbraced=False,
        method="stiffness", d_mm=d_mm, eps_yd=steel.eps_yd,
        n_bal=0.0, const_moment=True, phi_ef=PHI_EF)
    med = float(dm.get("MEd", abs(M_dir)))
    sgn = 1.0 if M_dir >= 0 else -1.0
    if pd_method == "none":
        m_d = M_dir
        factor = 1.0
    else:
        m_d = sgn * med
        # ec2_design_moment ghi hệ số bậc 2 vào "so_factor" khi
        # mảnh (nhánh second_order), "factor" = 1,0 khi không mảnh.
        factor = float(dm.get("so_factor", dm.get("factor", 1.0))) \
            if dm.get("second_order") else 1.0
    ncr = dm.get("so_NB_kN")
    if ncr is None:
        # Không mảnh/kéo: NB không tính trong dm — tính thêm
        # chỉ để hiển thị (cùng công thức độ cứng §5.8.7).
        try:
            so = ec2_second_order_stiffness(
                N, dm.get("M01_imp", abs(M_dir)),
                dm.get("M02_imp", abs(M_dir)), l0_mm, conc.Ecm,
                Ic_mm4, Is_mm4, steel.Es, conc.fck,
                dm.get("n_rel", 0.0), dm.get("lambda_sl", 0.0),
                const_moment=True, phi_ef=PHI_EF)
            ncr = so.get("NB_kN")
        except Exception:
            ncr = 0.0
    e0 = abs(m_d) / N * 1000.0 if N > 0 else 0.0
    ea = float(dm.get("ei_mm", 0.0))
    return {"M_d": m_d, "factor": factor, "Ncr": ncr,
            "lambda_sl": float(dm.get("lambda_sl", 0.0)),
            "lambda_lim": float(dm.get("lambda_lim", float("inf"))),
            "e0": e0, "ea": ea,
            "second_order": bool(dm.get("second_order", False)),
            "dm": dm}


def wall_ec2_full(winp, conc, steel, model: str = "ec2",
                  loads: dict = None, case_info: dict = None,
                  mesh_step: float = None, n_angles: int = 24,
                  steel_sw=None, seismic_shear: bool = False) -> dict:
    """Kiểm tra N–M vách theo EC2 cho 1 tổ hợp (engine thuần).

    winp: WallInput; conc: EC2Concrete; steel: EC2Steel (thép dọc);
    steel_sw: EC2Steel thép ngang (GUI truyền từ ô fyk_sw; None ->
    fallback thép dọc). seismic_shear: True = tổ hợp động đất
    (hoặc nhập tay khi cờ DCM bật) -> cắt trong MP kiểm ở
    VEd = 1,5 × V_in (EN 1998-1 §5.4.2.4(7)); False -> V_d = V_in.
    N–M không đổi trong mọi trường hợp. Đơn vị: kN, kN·m, mm, MPa.
    N nén dương.
    """
    N, M_in, M_out, V_in, V_out, T = wall_loads(winp, loads)

    sec, meta = build_wall_section(winp, conc, steel,
                                   mesh_step=mesh_step)
    is_poly = (getattr(sec, "kind", "rect") == "poly")
    stype = str(getattr(winp, "section_type", "rect") or "rect")
    pd_method = str(getattr(winp, "pd_method", "tcvn") or "tcvn")
    l0 = wall_l0_m(winp)
    l0_in_m, l0_out_m = l0["l0_in_m"], l0["l0_out_m"]

    # Thép ngang: GUI truyền EC2Steel(fyk=fyk_sw); None -> thép dọc.
    fyd_sw = float(getattr(steel_sw, "fyd", 0.0) or 0.0) \
        if steel_sw is not None else float(getattr(steel, "fyd", 0.0) or 0.0)
    if steel_sw is None:
        steel_sw = steel

    # Hình học cắt tính TRƯỚC để lấy d (h0) cho ec2_design_moment
    # (chỉ dùng cho phương pháp độ cong; stiffness không dùng d,
    # nhưng giữ đúng quy ước cột: d = max(h − cover − dia_h −
    # dia_v, 0,5·h)).
    gin, gout, pending_out, _ag = wall_shear_geom(winp, sec, is_poly)

    if not is_poly:
        frame = wall_rect_frame(sec, winp)
        Lw, tw = frame["Lw"], frame["tw"]
        Ix, Iy, Isx, Isy = (frame["Ix"], frame["Iy"],
                            frame["Isx"], frame["Isy"])
        Ag = frame["Ag"]
        axis_in_rot = "x"
        rot = 0
        d_in = max(float(gin["h0"]) if gin else 0.0, 0.5 * Lw)
        d_out = max(float(gout["h0"]) if gout else 0.0, 0.5 * tw)
        din = _ec2_dir(N, M_in, l0_in_m * 1000.0, frame["iy"], Lw,
                       Iy, Isy, Ag, sec.steel_area, conc, steel,
                       d_in, pd_method)
        dout = _ec2_dir(N, M_out, l0_out_m * 1000.0, frame["ix"], tw,
                        Ix, Isx, Ag, sec.steel_area, conc, steel,
                        d_out, pd_method)
        M_in_d, M_out_d = din["M_d"], dout["M_d"]
        fac_in, fac_out = din["factor"], dout["factor"]
        ncr_in, ncr_out = din["Ncr"], dout["Ncr"]
        lam_in, lam_out = din["lambda_sl"], dout["lambda_sl"]
        lam_lim_in, lam_lim_out = din["lambda_lim"], dout["lambda_lim"]
        e0_in, ea_in = din["e0"], din["ea"]
        e0_out, ea_out = dout["e0"], dout["ea"]
        Mx_d, My_d = M_out_d, M_in_d
        Ig_in = Iy
        d_edge = Lw / 2.0
        slend_note = (
            "EC2 §5.8.3.1 + §5.8.7 (phương pháp độ cứng danh nghĩa, "
            "như cột): λlim = 20·A·B·C/√n; φef = 1,21 (fallback của "
            "cột — vách chưa có tải dài hạn từng tổ hợp TX_*); "
            "M_top = M_bot = |M| 1 tiết diện; const_moment = True "
            "(mô men bậc 1 không đổi dọc chiều cao, phía bảo thủ). "
            "pd_method 'none' -> M_d = M gốc, factor = 1,0.")
    else:
        pf = wall_poly_frame(sec, winp)
        axis_in_rot = pf["axis_in"]
        rot = pf["rot"]
        Lw, tw = pf["cx_r"], pf["cy_r"]
        Ix, Iy, Isx, Isy = pf["Ix"], pf["Iy"], pf["Isx"], pf["Isy"]
        Ag = pf["Ag"]
        d_in = max(float(gin["h0"]) if gin else 0.0, 0.5 * pf["h_in"])
        d_out = max(float(gout["h0"]) if gout else 0.0, 0.5 * pf["h_out"])
        din = _ec2_dir(N, M_in, pf["l0_in_m"] * 1000.0, pf["i_in"],
                       pf["h_in"], pf["Ig_in"], pf["Is_in"], Ag,
                       sec.steel_area, conc, steel, d_in, pd_method)
        dout = _ec2_dir(N, M_out, pf["l0_out_m"] * 1000.0, pf["i_out"],
                        pf["h_out"], pf["Ig_out"], pf["Is_out"], Ag,
                        sec.steel_area, conc, steel, d_out, pd_method)
        M_in_d, M_out_d = din["M_d"], dout["M_d"]
        fac_in, fac_out = din["factor"], dout["factor"]
        ncr_in, ncr_out = din["Ncr"], dout["Ncr"]
        lam_in, lam_out = din["lambda_sl"], dout["lambda_sl"]
        lam_lim_in, lam_lim_out = din["lambda_lim"], dout["lambda_lim"]
        e0_in, ea_in = din["e0"], din["ea"]
        e0_out, ea_out = dout["e0"], dout["ea"]
        if axis_in_rot == "x":
            Mx_dr, My_dr = M_out_d, M_in_d
        else:
            Mx_dr, My_dr = M_in_d, M_out_d
        Mx_d, My_d = _rot_vec_inv(Mx_dr, My_dr, rot)
        Ig_in = pf["Ig_in"]
        d_edge = pf["d_edge"]
        slend_note = (
            "Đa giác (EC2): §5.8.3.1 + §5.8.7 như vách phẳng, mỗi "
            "phương độc lập với (L0, Ig, Is, i, h) của phương đó "
            "(Ig/i từ đa giác thật quanh trọng tâm, khung đã xoay; "
            "λ = L0/i). φef = 1,21 (fallback cột). Tải N/M hiểu "
            "tại trọng tâm tiết diện nguyên (khung trọng tâm).")
        if stype == "dxf":
            slend_note = (
                f"Tiết diện DXF (file "
                f"{str(getattr(winp, 'dxf_file', '') or '—')}; bbox "
                f"{float(sec.cx):.0f}x{float(sec.cy):.0f} mm; trục "
                f"trong MP đã chọn: {axis_in_rot} — theo cạnh bbox "
                f"dài nhất). " + slend_note)

    sigma_edge = wall_sigma_edge(N, M_in, Ag, Ig_in, d_edge)

    # --- Sức bền tiết diện: solver fiber exact (tia song trục) ---
    cap = EC2Capacity(sec, conc, steel, n_angles=n_angles)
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
        na_info = ec2_neutral_axis_at_N(sec, conc, steel, r["BN"],
                                        alpha_solver)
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
        f"λlim = {lam_lim_out:.1f}, "
        f"e0 = {e0_out:.1f} mm (ei = {ea_out:.1f} mm), "
        f"NB = {ncr_out:.0f} kN, factor = {fac_out:.3f} "
        f"-> M_out* = {M_out_d:.1f} kN·m" if N > 0 else
        f"Ngoài mặt phẳng (Phương Y): L0 = ψ x L = {l0['psi_y']:g} x "
        f"{l0['Ly_m']:.2f} = {l0_out_m:.2f} m, λ = {lam_out:.1f}; "
        f"N <= 0 nên không áp sai lệch/emin/bậc 2 "
        f"-> M_out* = {M_out_d:.1f} kN·m",
        f"Trong mặt phẳng (Phương X): L0 = ψ x L = {l0['psi_x']:g} x "
        f"{l0['Lx_m']:.2f} = {l0_in_m:.2f} m, λ = {lam_in:.1f}, "
        f"λlim = {lam_lim_in:.1f}, "
        f"e0 = {e0_in:.1f} mm (ei = {ea_in:.1f} mm), "
        f"NB = {ncr_in:.0f} kN, factor = {fac_in:.3f} "
        f"-> M_in* = {M_in_d:.1f} kN·m" if N > 0 else
        f"Trong mặt phẳng (Phương X): L0 = ψ x L = {l0['psi_x']:g} x "
        f"{l0['Lx_m']:.2f} = {l0_in_m:.2f} m, λ = {lam_in:.1f}; "
        f"N <= 0 nên không áp sai lệch/emin/bậc 2 "
        f"-> M_in* = {M_in_d:.1f} kN·m",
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
                       "(M_d = M gốc cả 2 phương theo mục 4).")
    if c_neutral is not None and math.isfinite(c_neutral):
        details.append(f"Chiều cao vùng nén tại điểm biên B: "
                       f"c = {c_neutral:.0f} mm")
    details.append(f"Ứng suất nén mép (đàn hồi): σ = {sigma_edge:.2f} MPa "
                   f"(chỉ ghi nhận; vùng biên EC2 xem mục 6)")

    # --- Cắt: tính SAU và ĐỘC LẬP với N–M; lỗi 1 phương chỉ làm
    # phương đó pending. DCM 1,5× chỉ cắt trong MP.
    seis_factor = SEISMIC_SHEAR_FACTOR_DCM if seismic_shear else 1.0
    v_in_d = seis_factor * V_in
    shear_in = {"V_d": v_in_d, "V_raw": V_in,
                "seismic_factor": seis_factor,
                "seismic_applied": bool(seismic_shear),
                "V_cap": None, "dc": None, "ok": None, "parts": {},
                "note": "Cắt trong mặt phẳng: lỗi khi tính (xem chi tiết)"}
    shear_lines = []
    try:
        if gin is None:
            raise ValueError(pending_out or "không tính được hình học cắt")
        shear_in = check_wall_shear_ec2(v_in_d, N, conc.fck, fyd_sw,
                                        gin, Ag, sec.steel_area)
        shear_in["V_raw"] = V_in
        shear_in["seismic_factor"] = seis_factor
        shear_in["seismic_applied"] = bool(seismic_shear)
        shear_in["parts"]["V_raw"] = V_in
        shear_in["parts"]["seismic_factor"] = seis_factor
        shear_in["parts"]["seismic_applied"] = bool(seismic_shear)
        p = shear_in["parts"]
        dc_txt = (f"{shear_in['dc']:.3f}"
                  if shear_in["dc"] is not None
                  and math.isfinite(shear_in["dc"]) else "∞")
        if seismic_shear:
            shear_lines.append(
                f"Phóng đại cắt kháng chấn DCM (EN 1998-1 "
                f"§5.4.2.4(7)): VEd = 1,5 × V2 = 1,5 × {V_in:.1f} = "
                f"{v_in_d:.1f} kN — toàn bộ kiểm tra §6.2 dưới đây "
                f"xét ở VEd này; cắt ngoài mặt phẳng không phóng đại; "
                f"envelope Figure 5.4 cho hệ kép không áp (chỉ kiểm "
                f"1 tiết diện chân vách).")
        shear_lines.append(
            f"Cắt trong mặt phẳng (EN 1992-1-1 §6.2): V2 = {V_in:.1f} "
            f"kN; b = {p['b']:.0f} mm, d = {p['h0']:.0f} mm, thép ngang "
            f"{p['sw_txt']} (fyd = {fyd_sw:.0f} MPa, "
            f"Asw = {p['Asw']:.0f} mm²); VRd,c = {p['VRd_c']:.1f} kN, "
            f"VRd,max = {p['VRd_max']:.1f} kN, VRd,s = "
            f"{p['VRd_s']:.1f} kN (θ = 45°)")
        shear_lines.append(
            f"  V_cap = VRd = {shear_in['V_cap']:.1f} kN, D/C cắt = "
            f"{dc_txt} -> {'ĐẠT' if shear_in['ok'] else 'KHÔNG ĐẠT'} "
            f"(kết luận cắt RIÊNG, không đổi kết luận N–M)")
    except Exception as ex:
        shear_in = {"V_d": v_in_d, "V_raw": V_in,
                    "seismic_factor": seis_factor,
                    "seismic_applied": bool(seismic_shear),
                    "V_cap": None, "dc": None, "ok": None, "parts": {},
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
            shear_out = check_wall_shear_ec2(V_out, N, conc.fck, fyd_sw,
                                             gout, Ag, sec.steel_area)
            q = shear_out["parts"]
            dc_o_txt = (f"{shear_out['dc']:.3f}"
                        if shear_out["dc"] is not None
                        and math.isfinite(shear_out["dc"]) else "∞")
            shear_out_lines.append(
                f"Cắt ngoài mặt phẳng (EN 1992-1-1 §6.2): V3 = "
                f"{V_out:.1f} kN; b = Lw = {q['b']:.0f} mm, "
                f"d = {q['h0']:.0f} mm (tw − cover − dia_v − dia_h/2), "
                f"thép ngang {q['sw_txt']} (fyd = {fyd_sw:.0f} MPa, "
                f"Asw = {q['Asw']:.0f} mm²); VRd,c = {q['VRd_c']:.1f} "
                f"kN, VRd,max = {q['VRd_max']:.1f} kN, VRd,s = "
                f"{q['VRd_s']:.1f} kN (θ = 45°; không phóng đại DCM)")
            shear_out_lines.append(
                f"  V_cap = VRd = {shear_out['V_cap']:.1f} kN, D/C cắt "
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

    # --- Vùng biên EC2/EN 1998-1 (§5.4.3.4 DCM): lát A2b — chỉ thay
    # dict boundary; không chạm N–M/cắt. Lỗi -> ok=None (pending),
    # không đánh sập kết quả N–M/cắt.
    try:
        from .wall_boundary_aci_ec2 import check_wall_boundary_ec2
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
        boundary = check_wall_boundary_ec2(
            winp, conc, steel, cap=cap, sec=sec, N=N, M_in_d=M_in_d,
            M_out_d=M_out_d, Mx_d=Mx_d, My_d=My_d, Ag=Ag, Lw=Lw,
            tw=tw, c_neutral=c_neutral, axis_in=axis_in_rot,
            rot_deg=_b_rot, u_min=_b_u_min, u_max=_b_u_max,
            stype=stype, seismic=bool(seismic_shear))
    except Exception as _b_ex:
        boundary = wall_pending_dict(
            "boundary",
            "Vùng biên EC2 (§5.4.3.4): lỗi khi tính: "
            f"{_b_ex}")
    details.append(f"Vùng biên EC2 (§5.4.3.4): {boundary['note']}")
    sliding = wall_pending_dict("sliding", PENDING_SLIDING_A2)

    # --- Cấu tạo & ρmin EC2 §9.6 ---
    try:
        detailing = check_wall_detailing_ec2(
            winp, sec=sec, meta=meta, Ag=Ag, Lw=Lw, tw=tw,
            axis_in=axis_in_rot, rot_deg=rot)
    except Exception as d_ex:
        detailing = {"items": [], "ok": None, "As_vert": None,
                     "rho_v": None, "rho_h": None,
                     "note": f"Cấu tạo: lỗi khi tính: {d_ex}"}

    slend = {
        "l0_out": l0_out_m * 1000.0, "lambda_out": lam_out,
        "l0_in": l0_in_m * 1000.0, "lambda_in": lam_in,
        "pd_method": pd_method,
        "psi_x": l0["psi_x"], "psi_y": l0["psi_y"],
        "Lx_m": l0["Lx_m"], "Ly_m": l0["Ly_m"],
        "lambda_lim": lam_lim_in,
        "lambda_lim_in": lam_lim_in, "lambda_lim_out": lam_lim_out,
        "second_order": bool(din["second_order"] or dout["second_order"]),
        "factor_out": fac_out, "Ncr_out": ncr_out,
        "factor_in": fac_in, "Ncr_in": ncr_in,
        "note": slend_note,
    }

    return assemble_wall_result(
        std="ec2", winp=winp, sec=sec, meta=meta, model=model,
        case_info=case_info, N=N, M_in=M_in, M_out=M_out,
        V_in=V_in, V_out=V_out, T=T,
        M_in_d=M_in_d, M_out_d=M_out_d, Mx_d=Mx_d, My_d=My_d, r=r,
        cap=cap, alpha_deg=alpha_deg, alpha_solver_deg=alpha_solver,
        Malpha=Malpha, M_cap=M_cap, na_info=na_info,
        c_neutral=c_neutral, sigma_edge=sigma_edge,
        Ix=Ix, Iy=Iy, Isx=Isx, Isy=Isy,
        phi_L=PHI_EF, phi_L_in=PHI_EF, phi_L_out=PHI_EF,
        lt_has_data=False, e0_in=e0_in, ea_in=ea_in,
        e0_out=e0_out, ea_out=ea_out, slend=slend,
        axis_in_rot=axis_in_rot, stype=stype,
        boundary=boundary, shear_in=shear_in, shear_out=shear_out,
        sliding=sliding, detailing=detailing, details=details)
