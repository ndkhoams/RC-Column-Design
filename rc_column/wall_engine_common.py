"""Khung chung cho engine vách ACI/EC2 (lát A2) — phần KHÔNG phụ
thuộc tiêu chuẩn, trích từ khung của wall_tcvn_full để 2 engine
mới (wall_engine_aci / wall_engine_ec2) cùng shape dict trả về
với TCVN mà không nhân đôi code khung.

KHÔNG chứa điều khoản nào của riêng chuẩn nào: mọi điều kiện
kiểm tra (phóng đại mô men, cắt, cấu tạo) nằm ở engine của từng
chuẩn. Module này chỉ: đọc tải, tính L0, dựng khung hình học
rect/poly (trục trong MP, xoay, Ix/Iy, Ag, λ hình học, σ mép),
góc α, M2–M3, hình học cắt, và lắp dict kết quả cuối cùng.
"""

import math

from .checker import section_inertia
from .wall_engine import (PENDING_SLIDING, _poly_axis_in_rot, _rot_vec,
                          _rot_vec_inv)
from .wall_m2m3 import build_wall_m2m3
from .wall_section import build_wall_section, wall_dims
from .wall_shear_aci_ec2 import aci_shear_wall_geometry

PENDING_BOUNDARY_A2 = ("Vùng biên: CHƯA KIỂM ở lát A2 — vùng biên "
                       "ACI (§18.10.6) / EC2-EN 1998-1 (§5.4.3.4) "
                       "làm ở lát A2b.")
PENDING_SLIDING_A2 = ("Trượt mạch ngừng chân vách: CHƯA KIỂM — "
                      "làm ở lát A5 theo điều khoản của từng chuẩn "
                      "(ACI §22.9 / EC2 §6.2.5), không mượn công thức "
                      "chéo chuẩn.")


def wall_loads(winp, loads):
    """Tải 1 tổ hợp: {N, M_in, M_out, V_in, V_out, T} (kN, kN·m)."""
    if loads is None:
        loads = {"N": winp.N, "M_in": winp.M_in, "M_out": winp.M_out,
                 "V_in": winp.V_in, "V_out": winp.V_out, "T": winp.T}
    return (float(loads.get("N", 0.0)), float(loads.get("M_in", 0.0)),
            float(loads.get("M_out", 0.0)), float(loads.get("V_in", 0.0)),
            float(loads.get("V_out", 0.0)), float(loads.get("T", 0.0)))


def wall_l0_m(winp):
    """L0 2 phương (m): l0_in = ψx·Lx, l0_out = ψy·Ly (như TCVN:
    L0 = ψ × L lấy từ mục 4 tại thời điểm tính)."""
    Lx_m = float(getattr(winp, "Lx_m", 0.0) or 0.0) \
        or float(winp.h_story) / 1000.0
    Ly_m = float(getattr(winp, "Ly_m", 0.0) or 0.0) \
        or float(winp.h_story) / 1000.0
    psi_x = float(getattr(winp, "psi_x", 0.0) or 0.0) \
        or float(winp.l0_out_factor)
    psi_y = float(getattr(winp, "psi_y", 0.0) or 0.0) \
        or float(winp.l0_out_factor)
    return {"Lx_m": Lx_m, "Ly_m": Ly_m, "psi_x": psi_x, "psi_y": psi_y,
            "l0_in_m": psi_x * Lx_m, "l0_out_m": psi_y * Ly_m}


def wall_rect_frame(sec, winp):
    """Khung hình học vách phẳng: Lw/tw hiệu dụng (đã xoay),
    Ix/Iy/Is, Ag. Trả dict."""
    Lw, tw = wall_dims(winp)
    Ix, Iy, ix, iy, Isx, Isy = section_inertia(sec)
    return {"Lw": Lw, "tw": tw, "Ix": Ix, "Iy": Iy, "ix": ix, "iy": iy,
            "Isx": Isx, "Isy": Isy, "Ag": Lw * tw}


def wall_poly_frame(sec, winp):
    """Khung hình học đa giác/DXF (khung đã xoay như TCVN):
    trục trong MP, Ix/Iy/Is đã hoán đổi khi rot 90/270°,
    cx_r/cy_r (bbox đã xoay), Ag, Ig_in/Ig_out, h_in/h_out,
    i_in/i_out, λ hình học 2 phương, d_edge, σ mép.
    Trả dict; engine của từng chuẩn chỉ việc đưa (l0, i, h, I, Is)
    của từng phương vào hàm phóng đại của chuẩn đó.
    """
    stype = str(getattr(winp, "section_type", "rect") or "rect")
    rot = int(getattr(winp, "rot_deg", 0) or 0) % 360
    axis_in = _poly_axis_in_rot(stype, rot, sec=sec)
    Ix_c, Iy_c, ix_c, iy_c, Isx_c, Isy_c = section_inertia(sec)
    if rot in (90, 270):
        Ix, Iy, Isx, Isy = Iy_c, Ix_c, Isy_c, Isx_c
        cx_r, cy_r = float(sec.cy), float(sec.cx)
    else:
        Ix, Iy, Isx, Isy = Ix_c, Iy_c, Isx_c, Isy_c
        cx_r, cy_r = float(sec.cx), float(sec.cy)
    Ag = sec.gross_area
    ix_r = math.sqrt(Ix / Ag) if Ag > 0 else 0.0
    iy_r = math.sqrt(Iy / Ag) if Ag > 0 else 0.0
    l0 = wall_l0_m(winp)
    # Ánh xạ khe solver: trục 'x' -> M_in ↔ My, M_out ↔ Mx;
    # trục 'y' -> ngược lại (như TCVN).
    mx_is_in = (axis_in == "y")
    l0_Mx = l0["l0_in_m"] if mx_is_in else l0["l0_out_m"]
    l0_My = l0["l0_out_m"] if mx_is_in else l0["l0_in_m"]
    lam_Mx = l0_Mx * 1000.0 / ix_r if ix_r > 0 else float("inf")
    lam_My = l0_My * 1000.0 / iy_r if iy_r > 0 else float("inf")
    lam_in = lam_My if axis_in == "x" else lam_Mx
    lam_out = lam_Mx if axis_in == "x" else lam_My
    h_in = cx_r if axis_in == "x" else cy_r
    h_out = cy_r if axis_in == "x" else cx_r
    Ig_in = Iy if axis_in == "x" else Ix
    Ig_out = Ix if axis_in == "x" else Iy
    Is_in = Isy if axis_in == "x" else Isx
    Is_out = Isx if axis_in == "x" else Isy
    i_in = math.sqrt(Ig_in / Ag) if Ag > 0 else 0.0
    i_out = math.sqrt(Ig_out / Ag) if Ag > 0 else 0.0
    rv = [_rot_vec(x, y, rot) for (x, y) in sec.poly_verts[0]] \
        if sec.poly_verts else []
    if rv:
        coords = [p[0] if axis_in == "x" else p[1] for p in rv]
        d_edge = max(abs(min(coords)), abs(max(coords)))
    else:
        d_edge = (cx_r if axis_in == "x" else cy_r) / 2.0
    return {"axis_in": axis_in, "rot": rot, "Ix": Ix, "Iy": Iy,
            "Isx": Isx, "Isy": Isy, "cx_r": cx_r, "cy_r": cy_r,
            "Ag": Ag, "ix_r": ix_r, "iy_r": iy_r,
            "l0_in_m": l0["l0_in_m"], "l0_out_m": l0["l0_out_m"],
            "Lx_m": l0["Lx_m"], "Ly_m": l0["Ly_m"],
            "psi_x": l0["psi_x"], "psi_y": l0["psi_y"],
            "lam_in": lam_in, "lam_out": lam_out,
            "lam_Mx": lam_Mx, "lam_My": lam_My,
            "l0_Mx": l0_Mx, "l0_My": l0_My,
            "h_in": h_in, "h_out": h_out,
            "Ig_in": Ig_in, "Ig_out": Ig_out,
            "Is_in": Is_in, "Is_out": Is_out,
            "i_in": i_in, "i_out": i_out, "d_edge": d_edge,
            "mx_is_in": mx_is_in}


def wall_sigma_edge(N, M_in, Ag, Ig_in, d_edge):
    """Ứng suất nén mép (đàn hồi, tiết diện nguyên) — đầu vào
    tiêu chí vùng biên lát A2b, không đổi kết luận N–M."""
    if Ig_in and Ig_in > 0:
        return N * 1000.0 / Ag + abs(M_in) * 1e6 * d_edge / Ig_in
    return float("inf")


def wall_alpha(M_out_d, M_in_d):
    """α hiển thị (quy ước ETABS đã chốt): α = atan2(M2, M3) với
    M2 = M_out_d, M3 = M_in_d — cặp mô men thiết kế đã phóng đại,
    có dấu, chuẩn hoá [0, 360)."""
    if abs(M_out_d) + abs(M_in_d) > 1e-9:
        return math.degrees(math.atan2(M_out_d, M_in_d)) % 360.0
    return 0.0


def wall_m2m3_for(cap, r, Mx_d, My_d):
    """Biểu đồ M2–M3: lát cắt mặt tương tác tại N = BN (đi đúng
    qua B, như TCVN)."""
    n_level = r["BN"] if math.isfinite(r["BN"]) else 0.0
    return build_wall_m2m3(cap, n_level, Mx_d, My_d,
                           r["Bx"], r["By"])


def wall_shear_geom(winp, sec, is_poly):
    """Hình học cắt ACI/EC2 (trong + ngoài MP) + pending ngoài MP
    cho C/U. Trả (geom_in, geom_out, pending_out, Ag)."""
    try:
        g = aci_shear_wall_geometry(winp)
    except Exception as ex:
        return None, None, f"Cắt: lỗi khi tính hình học: {ex}", \
            float(sec.gross_area)
    gin, gout = g["in"], g["out"]
    ag = g["Ag"]
    if ag is None:
        ag = float(sec.gross_area)
    if is_poly:
        rot = int(getattr(winp, "rot_deg", 0) or 0) % 360
        if rot in (90, 270):
            gin, gout = gout, gin
    return gin, gout, g.get("pending_out"), ag


def wall_pending_dict(kind, note):
    """Dict pending cho 1 hạng chưa kiểm (boundary/sliding)."""
    if kind == "boundary":
        return {"required": None, "criterion": None, "seismic": None,
                "nu_d": None, "nu_d_max": None, "nu_ok": None,
                "hcr": None, "hcr_raw": None, "n_storeys": None,
                "h_total_mm": None, "h_story_mm": None,
                "Lc_req": None, "Lb_req_left": None,
                "Lb_req_right": None, "Lb_prov_left": None,
                "Lb_prov_right": None, "lc_ok": None,
                "rho_be_left": None, "rho_be_right": None,
                "rho_be": None, "rho_be_min": None, "rho_ok": None,
                "As_be_left": None, "As_be_right": None,
                "tie": {"ok": None}, "bw_ok": None, "bw_min": None,
                "bw_req_hs": None, "omega_wd_req": None,
                "omega_wd_prov": None, "ok": None, "note": note}
    return {"V_cap": None, "dc": None, "ok": None, "mu": None,
            "parts": {}, "note": note}


def assemble_wall_result(*, std, winp, sec, meta, model, case_info,
                         N, M_in, M_out, V_in, V_out, T,
                         M_in_d, M_out_d, Mx_d, My_d, r, cap,
                         alpha_deg, alpha_solver_deg, Malpha, M_cap,
                         na_info, c_neutral, sigma_edge,
                         Ix, Iy, Isx, Isy, phi_L, phi_L_in, phi_L_out,
                         lt_has_data, e0_in, ea_in, e0_out, ea_out,
                         slend, axis_in_rot, stype,
                         boundary, shear_in, shear_out, sliding,
                         detailing, details):
    """Lắp dict kết quả vách — CÙNG SHAPE với wall_tcvn_full
    (xem wall_engine.py): mọi khóa hiển thị/batch/PDF đọc đều có
    mặt. fs_obj = None (ACICapacity/EC2Capacity không có .fs;
    khóa này không nơi nào đọc). ok_all = ok N–M (quyết Q2)."""
    dc = r["dc"]
    fs_val = 1.0 / dc if dc > 1e-12 else float("inf")
    m2m3 = wall_m2m3_for(cap, r, Mx_d, My_d)
    return {
        "member_type": "wall", "std": std,
        "winp": winp, "sec": sec, "meta": meta, "model": model,
        "fs_obj": None,
        "case_info": case_info,
        "N": N, "M_in": M_in, "M_out": M_out,
        "V_in": V_in, "V_out": V_out, "T": T,
        "M_in_d": M_in_d, "M_out_d": M_out_d,
        "Mx_d": Mx_d, "My_d": My_d,
        "Bx_can": r["Bx"], "By_can": r["By"],
        "wall_axis_in": axis_in_rot,
        "wall_section_type": stype,
        "dc": dc, "fs": fs_val, "ok": bool(r["ok"]),
        "alpha_deg": alpha_deg, "alpha_solver_deg": alpha_solver_deg,
        "Malpha": Malpha, "M_capacity": M_cap,
        "Bx": r["Bx"], "By": r["By"], "BN": r["BN"],
        "lambda_ray": r["lambda_max"],
        "m2m3": m2m3,
        "gamma_deg": r.get("gamma_deg"), "na_info": na_info,
        "c_neutral": c_neutral, "sigma_edge": sigma_edge,
        "Ix": Ix, "Iy": Iy, "Isx": Isx, "Isy": Isy,
        "phi_L": phi_L, "phi_L_in": phi_L_in, "phi_L_out": phi_L_out,
        "lt_has_data": bool(lt_has_data),
        "eta_clamped_in": False, "eta_clamped_out": False,
        "e0_out": e0_out, "ea_out": ea_out,
        "e0_in": e0_in, "ea_in": ea_in,
        "slend": slend,
        "boundary": boundary,
        "shear_in": shear_in,
        "shear_out": shear_out,
        "sliding": sliding,
        "detailing": detailing, "ok_detail": detailing.get("ok"),
        "ok_all": bool(r["ok"]),
        "checks_included": (["N-M"]
                            + (["shear_in"]
                               if shear_in.get("ok") is not None else [])
                            + (["shear_out"]
                               if shear_out.get("ok") is not None else [])
                            + (["boundary"]
                               if boundary.get("ok") is not None else [])
                            + (["detailing"]
                               if detailing.get("ok") is not None else [])),
        "checks_pending": ((["boundary"]
                            if boundary.get("ok") is None else [])
                           + (["shear_in"]
                              if shear_in.get("ok") is None else [])
                           + (["shear_out"]
                              if shear_out.get("ok") is None else [])
                           + (["detailing"]
                              if detailing.get("ok") is None else [])
                           + ["sliding"]),
        "details": details,
    }
