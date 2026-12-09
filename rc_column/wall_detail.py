"""Nội dung "Chi tiết tính toán" vách TCVN — NGUỒN DUY NHẤT cho cả
tab Chi tiết app (Tk, qua report_widgets.render_report_sections) và
PDF chi tiết vách (ReportLab, qua wall_pdf_report).

QUY TẮC (theo AGENTS.md + spec detail_format_spec.md §4/§4b/§4c):
- Mọi số đọc từ dict kết quả của wall_tcvn_full (đã tính 1 lần),
  KHÔNG tính lại engine. Các phép hiển thị duy nhất là số học trực
  tiếp trên số đã lưu (vd e1 = |M|/N, i = h/√12, |B| = hypot(Bx, By),
  Mx* theo quy trình chuẩn = N·e0/1000) — không gọi lại solver.
- Nhãn app: X = trong mặt phẳng (theo Lw), Y = ngoài mặt phẳng
  (theo tw). Trang web Vietcons gắn nhãn độ lệch tâm ĐẢO ngược
  (xem ghi chú mục 4) — KHÔNG copy nhãn web, KHÔNG đổi engine.
- Thẻ η trình bày ĐÚNG đường tính thật của app (η từ
  buckling_factors khi bật P–δ, ĐÃ CÓ cổng λ > 14 theo
  TCVN §8.1.2.1.2 — phương án A user chốt 2026-10-24, thay phương
  án B cũ): phương λ ≤ 14 ghi giá trị áp dụng η = 1,0 kèm căn cứ
  §8.1.2.1.2, KHÔNG còn khối đối chiếu "app vs quy trình chuẩn"
  (nay hai bên khớp nhau); phương λ > 14 giữ nguyên cách trình
  bày theo CT (44)–(48).
- Trích dẫn độ mảnh: "TCVN 5574:2018 Mục 10.2.2", KHÔNG ghi "Bảng 30"
  (đã xác minh là sai địa chỉ). Giới hạn độ mảnh áp dụng cho vách
  là 120 theo TCVN 5574:2018 §10.2.2 (user chốt 2026-10-24).
- KHÔNG có banner/kết luận chung: mỗi phần kết luận riêng ngay
  dưới phần đó (mục 3 độ mảnh, mục 6 N–M, mục 7 diễn giải lại
  N–M, mục 8 cắt trong/ngoài MP + trượt CHƯA KIỂM, mục 9 vùng
  biên TCVN từ lát A1 + cấu tạo từ lát A4 + phần CHƯA KIỂM còn
  lại (trượt)).
  Khóa "ok_all" vẫn giữ trong dict kết quả (= ok N–M) chỉ để
  tương thích file/code cũ — không còn render thành banner và
  không được dùng làm kết luận tổng.
"""

import math

from .cover_migration import cover_long
from .wall_shear import qb_formula_sub


def _f(x, nd=1):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return "—"
    if not math.isfinite(v):
        return "∞" if v > 0 else ("-∞" if v < 0 else "—")
    return f"{v:,.{nd}f}"


def _fm(x):
    """Cường độ tra bảng: cắt số 0 thừa (như pdf_export._fm)."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return "—"
    if not math.isfinite(v):
        return "—"
    s = f"{v:.6f}".rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


def _wrap(text, width=95):
    """Tách một ghi chú dài thành nhiều dòng ≤ width ký tự (để card
    Tk không bị tràn; PDF tự ngắt dòng lại nên không hại)."""
    words = str(text).split()
    lines, cur = [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines or [""]


def _card(title, ref, lines, result=""):
    return {"title": title, "ref": ref, "lines": list(lines),
            "result": result}


def _lam_badge(lam):
    """Badge độ mảnh theo giới hạn 120 (TCVN 5574:2018 §10.2.2,
    user chốt 2026-10-24). Chỉ là câu chữ hiển thị — không tham
    gia kết luận N–M của engine."""
    if lam <= 120.0:
        return f"λ = {_f(lam, 2)} ≤ 120: ĐẠT"
    return f"λ = {_f(lam, 2)} > 120: KHÔNG ĐẠT"


def _slend_conclusion_card(lam_in, lam_out):
    """Thẻ kết luận cuối mục 3: độ mảnh ĐẠT chỉ khi CẢ 2 phương
    ≤ 120 (TCVN 5574:2018 §10.2.2). Đây là kết luận độ mảnh
    riêng — §10.2.2 dùng chữ “nên”, không phải điều kiện bền,
    nên không đổi kết luận N–M ở mục 6."""
    ok = lam_in <= 120.0 and lam_out <= 120.0
    if ok:
        lines = [f"λx = {_f(lam_in, 2)} ≤ 120 và λy = {_f(lam_out, 2)} "
                 "≤ 120 → cả 2 phương đều trong giới hạn.",
                 "§10.2.2 dùng chữ “nên”, không phải điều kiện bền "
                 "— kết luận này không đổi kết luận N–M (mục 6)."]
        result = "Kết luận độ mảnh: ĐẠT (λ ≤ 120)"
    else:
        _bad = []
        if lam_in > 120.0:
            _bad.append(f"λx = {_f(lam_in, 2)} > 120")
        if lam_out > 120.0:
            _bad.append(f"λy = {_f(lam_out, 2)} > 120")
        lines = ["; ".join(_bad) + " → vượt giới hạn độ mảnh.",
                 "§10.2.2 dùng chữ “nên”, không phải điều kiện bền "
                 "— kết luận này không đổi kết luận N–M (mục 6)."]
        result = "Kết luận độ mảnh: KHÔNG ĐẠT (λ > 120)"
    card = _card("Kết luận độ mảnh", "TCVN 5574:2018 Mục 10.2.2",
                 lines, result)
    card["full"] = True
    return card


def _m2m3_reinterpret_card(full):
    """Thẻ diễn giải cuối mục 7: M2–M3 chỉ là lát cắt tại N = BN
    của cùng mặt tương tác N–M (mục 6) nên KHÔNG tự tạo thêm
    một ĐẠT/KHÔNG ĐẠT độc lập — chỉ diễn giải lại kết luận N–M
    cùng D/C đó."""
    dc_val = float(full["dc"])
    ok_nm = bool(full["ok"])
    card = _card(
        "Diễn giải kết luận M2–M3",
        "Cùng khả năng N–M (mục 6)",
        ["M2–M3 chỉ là lát cắt tại N = BN của cùng mặt tương tác "
         "N–M ở mục 6, không phải kiểm tra độc lập.",
         "Vì vậy không tự tạo thêm một ĐẠT/KHÔNG ĐẠT mới có thể "
         "mâu thuẫn N–M: diễn giải lại kết luận N–M cùng D/C đó "
         "(không phải kết luận độc lập)."],
        f"Diễn giải M2–M3: cùng kết luận N–M — "
        f"D/C = {_f(dc_val, 3)} — "
        f"{'ĐẠT' if ok_nm else 'KHÔNG ĐẠT'}")
    card["full"] = True
    return card


def _eta_card(direction, lam, L0_m, h_mm, N, e0, ea, eta, Ncr,
              M_star, M_orig, pd_method, phi_L,
              m_sym=None, m_star_sym=None, eta_clamped=False):
    """Thẻ hệ số uốn dọc 1 phương. direction: 'X' (trong MP) hoặc
    'Y' (ngoài MP). M_star/M_orig: mô men đã/ chưa phóng đại của
    phương đó (M_in_d/M_in cho X, M_out_d/M_out cho Y).
    m_sym/m_star_sym: ký hiệu solver của mô men phương đó —
    mặc định X = M3, Y = M2 (vách phẳng); đa giác C/U (trục trong
    MP là y) đảo thành X = M2, Y = M3 (xem build_wall_detail_sections)."""
    if m_sym is None or m_star_sym is None:
        if direction == "X":
            m_sym, m_star_sym = "M3", "M3*"
        else:
            m_sym, m_star_sym = "M2", "M2*"
    if direction == "X":
        title = "η & mô men phóng đại — Phương X (trong MP)"
        ref = "Mục 8.1.2.1.2 & 8.1.2.4.2"
    else:
        title = "η & mô men phóng đại — Phương Y (ngoài MP)"
        ref = "Mục 8.1.2.1.2 & 8.1.2.4.2"
    if pd_method == "none":
        lines = [
            f"Ncr = {_f(Ncr, 0)} kN (chỉ để đối chiếu);  "
            f"φL = {_f(phi_L, 2)}",
            "Phương pháp mục 4: KHÔNG xét bổ sung uốn dọc "
            "(η = 1 cả 2 phương).",
        ]
        if direction == "X":
            lines.append(
                f"{m_star_sym} = N × e0x × ηx / 1000 "
                f"= {_f(N, 1)} × {_f(e0, 2)} × 1.000 / 1000 "
                f"(sàn lệch tâm e0 trong MP vẫn áp)")
        elif N > 0:
            lines.append(
                f"{m_star_sym} = N × e0 × η / 1000 "
                f"= {_f(N, 1)} × {_f(e0, 2)} × 1.000 / 1000 "
                f"(sàn lệch tâm e0 ngoài MP vẫn áp; dấu theo M gốc, "
                f"M gốc = 0 → dấu sàn −)")
        else:
            lines.append(f"{m_star_sym} = {m_sym} (không nhân η)")
        result = f"{m_star_sym} = {_f(M_star, 2)} kN·m (η = 1,000)"
        return _card(title, ref, lines, result)
    # P–δ bật: η đã qua cổng §8.1.2.1.2 trong buckling_factors
    # (λ > 14 mới nhân η, từng phương độc lập — chung luật với cột).
    if lam is not None and lam <= 14.0:
        # Phương bị cổng: giá trị áp dụng là η = 1,0 — KHÔNG còn
        # khối đối chiếu "app vs quy trình chuẩn" (nay hai bên khớp
        # nhau theo phương án A); Ncr chỉ để đối chiếu.
        lines = [
            f"Ncr = {_f(Ncr, 0)} kN (chỉ để đối chiếu);  "
            f"φL = {_f(phi_L, 2)}",
            f"λ = {_f(lam, 2)} ≤ 14 → theo 8.1.2.1.2 không nhân η: "
            f"η = 1,000.",
        ]
        if direction == "X":
            if N > 0:
                lines.append(
                    f"{m_star_sym} = N × e0x × ηx / 1000 "
                    f"= {_f(N, 1)} × {_f(e0, 2)} × 1.000 / 1000 "
                    f"(sàn lệch tâm e0 trong MP vẫn áp)")
            else:
                lines.append(
                    f"{m_star_sym} = {m_sym} (N ≤ 0: không dựng mô men "
                    f"từ sàn lệch tâm; η = 1,000)")
        elif N > 0:
            lines.append(
                f"{m_star_sym} = N × e0 × η / 1000 "
                f"= {_f(N, 1)} × {_f(e0, 2)} × 1.000 / 1000 "
                f"(sàn lệch tâm e0; dấu theo M gốc, M gốc = 0 → "
                f"dấu sàn −)")
        else:
            lines.append(
                f"{m_star_sym} = ηy × {m_sym} "
                f"= 1.000 × {_f(M_orig, 2)}")
        result = f"{m_star_sym} = {_f(M_star, 2)} kN·m (η = 1,000)"
        return _card(title, ref, lines, result)
    lines = [
        f"η = 1 / (1 − N / Ncr) = 1 / (1 − {_f(N, 1)} / {_f(Ncr, 0)})",
        f"Ncr = {_f(Ncr, 0)} kN;  φL = {_f(phi_L, 2)}",
    ]
    if direction == "X":
        lines.append(
            f"{m_star_sym} = N × e0x × ηx / 1000 "
            f"= {_f(N, 1)} × {_f(e0, 2)} × {_f(eta, 3)} / 1000")
    elif N > 0:
        lines.append(
            f"{m_star_sym} = N × e0 × ηy / 1000 "
            f"= {_f(N, 1)} × {_f(e0, 2)} × {_f(eta, 3)} / 1000 "
            f"(sàn lệch tâm e0; dấu theo M gốc, M gốc = 0 → "
            f"dấu sàn −)")
    else:
        lines.append(
            f"{m_star_sym} = ηy × {m_sym} "
            f"= {_f(eta, 3)} × {_f(M_orig, 2)}")
    result = f"{m_star_sym} = {_f(M_star, 2)} kN·m (η = {_f(eta, 3)})"
    if lam is not None:
        lines.append(
            f"λ = {_f(lam, 2)} > 14 → xét uốn dọc theo 8.1.2.1.2; "
            f"η theo CT (44)–(48).")
    if eta_clamped:
        # 2026-10-28 (quyết sau đối chiếu BXD QĐ 862): η = 10,0 là
        # giá trị kẹp tùy tiện của app khi Ncr ≤ |N|, không có
        # trong chuẩn — phải cảnh báo kèm Ncr/N, không để số
        # M* do kẹp trông như số vật lý.
        lines.append(
            f"CẢNH BÁO: η đã bị kẹp ở 10,0 vì Ncr = {_f(Ncr, 0)} kN "
            f"≤ |N| = {_f(abs(N), 1)} kN — giá trị này không phải "
            f"giá trị vật lý, cần kiểm tra lại độ mảnh/tiết diện "
            f"(giảm L0, tăng tiết diện hoặc tăng thép) trước khi "
            f"dùng mô men phóng đại này.")
    return _card(title, ref, lines, result)


def build_wall_detail_sections(full):
    """Dựng các mục chi tiết từ dict kết quả wall_tcvn_full.

    Trả về list section dict {num, title, ref, cards} tương thích
    report_widgets.render_report_sections (Tk) và wall_pdf_report
    (ReportLab) — CÙNG nội dung và số, chỉ khác vật chứa.
    """
    winp = full["winp"]
    sec = full["sec"]
    meta = full.get("meta") or {}
    sl = full["slend"]
    conc = sec.concrete
    steel = sec.steel
    N = float(full["N"])
    M_in = float(full["M_in"])
    M_out = float(full["M_out"])
    V_in = float(full["V_in"])
    V_out = float(full["V_out"])
    Lw_eff = float(sec.cx)
    tw_eff = float(sec.cy)
    Ag = Lw_eff * tw_eff
    As = float(sec.steel_area)
    mu = float(sec.reinforcement_ratio) * 100.0
    rot = int(getattr(winp, "rot_deg", 0) or 0) % 360
    # Lát N–M: đa giác dùng Ag/I thật (không Lw×tw, không h/√12);
    # ký hiệu solver theo trục trong MP (C/U: trong = M2).
    _is_poly = sec.kind == "poly"
    _axis_y = bool(full.get("wall_axis_in") == "y")
    _sym_in = "M2" if _axis_y else "M3"
    _sym_out = "M3" if _axis_y else "M2"
    mode = str(meta.get("steel_mode") or getattr(winp, "steel_mode",
                                                 "boundary"))
    mode_txt = {"perimeter": "Phân bố đều theo chu vi",
                "boundary": "Tập trung vùng biên"}.get(mode, "Lát 1 cũ")
    pd_method = str(sl.get("pd_method") or "tcvn")

    # ================= NHÁNH ACI/EC2 (lát A2) =================
    # Đường TCVN phía dưới giữ nguyên; nhánh này dùng chung helper
    # _card và chỉ đọc dict kết quả đã lưu (không tính lại). Các mục
    # riêng TCVN (Rb/Rs, η TCVN, vùng biên TCVN, Qb) không xuất hiện
    # ở nhánh này.
    _std = str(full.get("std", "tcvn") or "tcvn")
    if _std in ("aci", "ec2"):
        _is_aci = _std == "aci"
        _std_name = "ACI 318-19" if _is_aci else "EC2 EN 1992-1-1"
        _sections = []
        # ---- Mục 1: vật liệu ----
        if _is_aci:
            _conc_lines = [
                f"f'c = {_fm(conc.fc)} MPa",
                f"Ec = 4700√f'c = {_fm(conc.Ec)} MPa;  εcu = 0,003",
                f"β1 = {_fm(conc.beta1)};  khối ứng suất 0,85·f'c",
            ]
            _steel_lines = [
                f"fy = {_fm(steel.fy)} MPa;  Es = {_fm(steel.Es)} MPa",
                f"εy = fy/Es = {_f(steel.eps_y, 5)}",
            ]
            _conc_ref = "ACI 318-19 §19.2.2 & §22.2.2"
            _steel_ref = "ACI 318-19 §20.2.2"
        else:
            _conc_lines = [
                f"fck = {_fm(conc.fck)} MPa;  fcd = {_fm(conc.fcd)} MPa",
                f"Ecm = {_fm(conc.Ecm)} MPa;  εcu = 0,0035",
                f"λ = {_fm(conc.lam)};  η = {_fm(conc.eta)} "
                f"(khối ứng suất chữ nhật §6.1)",
            ]
            _steel_lines = [
                f"fyk = {_fm(steel.fyk)} MPa;  "
                f"fyd = {_fm(steel.fyd)} MPa",
                f"Es = {_fm(steel.Es)} MPa;  "
                f"εyd = {_f(steel.eps_yd, 5)}",
            ]
            _conc_ref = "EN 1992-1-1 §3.1.6 & §5.8.6"
            _steel_ref = "EN 1992-1-1 §3.2.7"
        _sections.append({
            "num": 1, "title": "VẬT LIỆU",
            "ref": _std_name,
            "cards": [
                _card("Bê tông", _conc_ref, _conc_lines),
                _card("Cốt thép dọc", _steel_ref, _steel_lines),
            ]})
        # ---- Mục 2: tiết diện & thép ----
        _sec_lines = [
            f"Lw × tw (hiệu dụng sau xoay {rot}°) = "
            f"{Lw_eff:.0f} × {tw_eff:.0f} mm",
            f"Ag = {Ag:,.0f} mm²",
            f"Lớp bảo vệ cốt đai, c = {float(winp.cover):.0f} mm "
            f"(c_dọc = c + dia_h = "
            f"{cover_long(float(winp.cover), float(getattr(winp, 'dia_h', 0.0) or 0.0)):.0f} mm)",
        ]
        _steel2_lines = [f"Chế độ: {mode_txt}"]
        _layout_txt = meta.get("layout_text")
        if _layout_txt:
            _steel2_lines += _wrap(_layout_txt)
        else:
            _steel2_lines.append(
                f"{len(sec.rebars)} thanh — As = {As:,.0f} mm²")
        for zname, zn, zdia in (meta.get("zones") or []):
            from .sections import bar_area as _ba
            _steel2_lines.append(
                f"{zname}: {zn} thanh d{zdia:.0f} — "
                f"As = {_ba(float(zdia)) * zn:,.0f} mm²")
        _steel2_lines.append(
            f"Tổng As = {As:,.0f} mm²;  μ = {mu:.2f}%")
        for _w in (meta.get("warnings") or []):
            _steel2_lines += _wrap(f"Cảnh báo bố trí: {_w}")
        _sections.append({
            "num": 2, "title": "TIẾT DIỆN & BỐ TRÍ THÉP",
            "ref": _std_name,
            "cards": [
                _card("Tiết diện", "", _sec_lines,
                      f"{Lw_eff:.0f} × {tw_eff:.0f} mm;  "
                      f"Ag = {Ag:,.0f} mm²"),
                _card("Bố trí thép dọc", "", _steel2_lines,
                      f"{len(sec.rebars)} thanh;  As = {As:,.0f} mm²;  "
                      f"μ = {mu:.2f}%"),
            ]})
        # ---- Mục 3: độ mảnh & bậc 2 ----
        _l0_in_m = float(sl.get("l0_in", 0.0) or 0.0) / 1000.0
        _l0_out_m = float(sl.get("l0_out", 0.0) or 0.0) / 1000.0
        _lam_in = float(sl.get("lambda_in", 0.0) or 0.0)
        _lam_out = float(sl.get("lambda_out", 0.0) or 0.0)
        if _is_aci:
            _fac_lab = "δns (ACI §6.6.4)"
            _fac_ref = "ACI 318-19 §6.6.4"
            _lim_line = ("Không có giới hạn λ cứng trong §6.6.4 — "
                         "phóng đại luôn áp dụng như code cột "
                         "(không có cổng §6.2.5.1).")
        else:
            _fac_lab = "Hệ số hiệu ứng bậc 2 (EC2 §5.8.7)"
            _fac_ref = "EN 1992-1-1 §5.8.3.1 & §5.8.7"
            _lim_line = (f"λlim = {_f(sl.get('lambda_lim'), 1)} "
                         f"(§5.8.3.1); slender khi λ > λlim.")
        _sl_cards = [
            _card("L0 & độ mảnh — trong MP", _fac_ref,
                  [f"L0 = {_f(_l0_in_m, 3)} m;  "
                   f"λ = {_f(_lam_in, 1)}",
                   f"{_fac_lab} = {_f(sl.get('factor_in', 1.0), 3)};  "
                   f"Ncr = {_f(sl.get('Ncr_in'), 0)} kN",
                   _lim_line]),
            _card("L0 & độ mảnh — ngoài MP", _fac_ref,
                  [f"L0 = {_f(_l0_out_m, 3)} m;  "
                   f"λ = {_f(_lam_out, 1)}",
                   f"{_fac_lab} = {_f(sl.get('factor_out', 1.0), 3)};  "
                   f"Ncr = {_f(sl.get('Ncr_out'), 0)} kN",
                   _lim_line]),
        ]
        _sections.append({
            "num": 3, "title": "CHIỀU DÀI TÍNH TOÁN & BẬC 2",
            "ref": _fac_ref,
            "cards": _sl_cards})
        # ---- Mục 4: N–M ----
        _nm_lines = [
            f"N = {_f(N, 1)} kN;  "
            f"{_sym_in} (trong MP) = {_f(M_in, 1)} kN·m;  "
            f"{_sym_out} (ngoài MP) = {_f(M_out, 1)} kN·m",
            f"Mô men thiết kế: {_sym_in}* = {_f(full['M_in_d'], 1)} kN·m;  "
            f"{_sym_out}* = {_f(full['M_out_d'], 1)} kN·m",
            f"α = {_f(full['alpha_deg'], 1)}°;  "
            f"Mα = {_f(full['Malpha'], 1)} kN·m;  "
            f"Mα,u = {_f(full['M_capacity'], 1)} kN·m",
            f"B: N = {_f(full['BN'], 1)} kN;  "
            f"|B| = {_f(math.hypot(float(full['Bx']), float(full['By'])), 1)} kN·m",
        ]
        _nm_res = ("ĐẠT" if full["ok"] else "KHÔNG ĐẠT")
        _sections.append({
            "num": 4, "title": "KIỂM TRA N–M (SONG TRỤC)",
            "ref": (_std_name + " — fiber model, strain compatibility"),
            "cards": [
                _card("N–M song trục",
                      "ACI 318-19 §22.4" if _is_aci
                      else "EN 1992-1-1 §5.8.6",
                      _nm_lines,
                      f"D/C = {_f(full['dc'], 3)} → {_nm_res}"),
            ]})
        # ---- Mục 5: cắt ----
        def _sh_card(sh, in_plane):
            _p = (sh or {}).get("parts") or {}
            _v = _f(sh.get("V_d"), 1)
            _vcap = _f(sh.get("V_cap"), 1)
            _dc = _f(sh.get("dc"), 3)
            _ok = sh.get("ok")
            _verd = ("ĐẠT" if _ok else "KHÔNG ĐẠT")
            if _is_aci:
                _lines = [
                    f"V_d = {_v} kN"
                    + (" (Ve, §18.10.3.1)" if sh.get("seismic_applied")
                       else ""),
                    f"φVn = {_vcap} kN (φ = 0,75)",
                    f"Vn = {_f(_p.get('Vn'), 1)} kN"
                    if in_plane else
                    f"Vc = {_f(_p.get('Vc'), 1)} kN;  "
                    f"Vs = {_f(_p.get('Vs'), 1)} kN",
                    f"b × d = {_f(_p.get('b'), 0)} × {_f(_p.get('h0'), 0)} mm;  "
                    f"Asw = {_f(_p.get('Asw'), 0)} mm²",
                ]
                _ref = ("ACI 318-19 §18.10.4" if in_plane
                        else "ACI 318-19 §22.5")
            else:
                _lines = [
                    f"VEd = {_v} kN"
                    + (" (1,5×V, EN 1998-1 §5.4.2.4(7))"
                       if sh.get("seismic_applied") else ""),
                    f"VRd = {_vcap} kN",
                    f"VRd,c = {_f(_p.get('VRd_c'), 1)} kN;  "
                    f"VRd,max = {_f(_p.get('VRd_max'), 1)} kN;  "
                    f"VRd,s = {_f(_p.get('VRd_s'), 1)} kN",
                    f"b × d = {_f(_p.get('b'), 0)} × {_f(_p.get('h0'), 0)} mm;  "
                    f"Asw/s bố trí = {_f(_p.get('Asw_s'), 3)} mm²/mm;  "
                    f"yêu cầu = {_f(_p.get('Asw_s_req'), 3)} mm²/mm",
                ]
                _ref = "EN 1992-1-1 §6.2"
            if sh.get("V_cap") is None:
                return _card("Cắt trong MP" if in_plane
                             else "Cắt ngoài MP",
                             _ref, [sh.get("note") or "CHƯA KIỂM"],
                             "CHƯA KIỂM")
            return _card("Cắt trong MP" if in_plane
                         else "Cắt ngoài MP",
                         _ref, _lines,
                         f"D/C = {_dc} → {_verd}")

        _sections.append({
            "num": 5, "title": "KIỂM TRA CẮT",
            "ref": _std_name,
            "cards": [
                _sh_card(full.get("shear_in"), True),
                _sh_card(full.get("shear_out"), False),
            ]})
        # ---- Mục 6: cấu tạo + phần chưa kiểm ----
        _det = full.get("detailing") or {}
        _det_items = _det.get("items") or []
        if _det.get("ok") is None:
            _det_lines = ["Cấu tạo / ρmin: CHƯA KIỂM — "
                          + (_det.get("note") or "lát sau") + "."]
        else:
            _det_lines = []
            for _it in _det_items:
                _ok = _it.get("ok")
                _verdict = ("ĐẠT" if _ok is True else
                            "KHÔNG ĐẠT" if _ok is False else "CHƯA KIỂM")
                _det_lines.append(
                    f"{_it.get('title')} ({_it.get('clause')}): "
                    f"{_verdict} — {_it.get('note') or ''}")
        _bnd_ref = ("ACI 318-19 §18.10.6" if _is_aci
                    else "EN 1998-1 §5.4.3.4")
        _bnd = full.get("boundary") or {}
        _bnd_items = _bnd.get("items") or []
        if _bnd.get("ok") is None:
            _bnd_lines = ["Vùng biên: CHƯA KIỂM — "
                          + (_bnd.get("note") or "lát sau") + "."]
            _bnd_verdict = "CHƯA KIỂM"
        else:
            _bnd_lines = [_bnd.get("note") or ""]
            for _it in _bnd_items:
                _ok = _it.get("ok")
                _verdict = ("ĐẠT" if _ok is True else
                            "KHÔNG ĐẠT" if _ok is False else "CHƯA KIỂM")
                _bnd_lines.append(
                    f"{_it.get('title')} ({_it.get('clause')}): "
                    f"{_verdict} — {_it.get('note') or ''}")
            _bnd_verdict = ("ĐẠT" if _bnd.get("ok") else "KHÔNG ĐẠT")
        _sections.append({
            "num": 6, "title": "CẤU TẠO & PHẦN CHƯA KIỂM",
            "ref": _std_name,
            "cards": [
                _card("Cấu tạo / ρmin",
                      "ACI §11.6–§11.7 / §18.10.2" if _is_aci
                      else "EN 1992-1-1 §9.6",
                      _det_lines,
                      "ĐẠT" if _det.get("ok") else
                      ("KHÔNG ĐẠT" if _det.get("ok") is False
                       else "CHƯA KIỂM")),
                _card("Vùng biên", _bnd_ref,
                      _bnd_lines, _bnd_verdict),
                _card("Trượt mạch ngừng", "CHƯA KIỂM",
                      [(full.get("sliding") or {}).get("note")
                       or "Trượt mạch ngừng chân vách: CHƯA KIỂM "
                          "vĩnh viễn (Q3)."],
                      "CHƯA KIỂM"),
                _card("Ghi chú phạm vi kết luận",
                      "Không có kết luận chung",
                      ["Không có kết luận chung: mỗi phần kết luận "
                       "riêng tại mục của nó — mục 3 (độ mảnh & bậc 2), "
                       "mục 4 (N–M), mục 5 (cắt trong và ngoài MP; "
                       "C/U ngoài MP CHƯA KIỂM theo quyết Q1).",
                       ("Cắt trong mặt phẳng ĐÃ kể phóng đại kháng chấn "
                        "trong lần tính này."
                        if (full.get("shear_in") or {}).get("seismic_applied")
                        else "Cắt trong mặt phẳng CHƯA kể phóng đại cắt "
                        "kháng chấn trong lần tính này (combo không phải "
                        "động đất / cờ DCM đang tắt).")],
                      "Không có kết luận chung — xem kết luận từng mục"),
            ]})
        return _sections
    # Độ lệch tâm tĩnh học (hiển thị từ N/M đã lưu; engine dùng
    # đúng công thức này trong stability.eccentricities).
    if N > 0:
        e1_in = abs(M_in) * 1000.0 / N
        e1_out = abs(M_out) * 1000.0 / N
    else:
        e1_in = None
        e1_out = None
    e0_in = float(full["e0_in"])
    ea_in = float(full["ea_in"])
    e0_out = float(full["e0_out"])
    ea_out = float(full["ea_out"])
    Lx_m = float(sl.get("Lx_m", 0.0) or 0.0)
    Ly_m = float(sl.get("Ly_m", 0.0) or 0.0)
    psi_x = float(sl.get("psi_x", 0.0) or 0.0)
    psi_y = float(sl.get("psi_y", 0.0) or 0.0)
    l0_in_m = float(sl.get("l0_in", 0.0) or 0.0) / 1000.0
    l0_out_m = float(sl.get("l0_out", 0.0) or 0.0) / 1000.0
    lam_in = float(sl.get("lambda_in", 0.0) or 0.0)
    lam_out = float(sl.get("lambda_out", 0.0) or 0.0)
    ix = Lw_eff / math.sqrt(12.0)
    iy = tw_eff / math.sqrt(12.0)
    L0h_in = l0_in_m / (Lw_eff / 1000.0) if Lw_eff > 0 else 0.0
    L0h_out = l0_out_m / (tw_eff / 1000.0) if tw_eff > 0 else 0.0
    if _is_poly:
        # full["Ix"]/["Iy"] là quán tính khung đã xoay (quanh
        # trọng tâm): trong MP -> Iy nếu trục 'x', Ix nếu 'y'.
        Ag = sec.gross_area
        _I_in = float(full["Iy"]) if not _axis_y else float(full["Ix"])
        _I_out = float(full["Ix"]) if not _axis_y else float(full["Iy"])
        ix = math.sqrt(_I_in / Ag) if Ag > 0 else 0.0
        iy = math.sqrt(_I_out / Ag) if Ag > 0 else 0.0
        _cx_r = float(sec.cy) if rot in (90, 270) else float(sec.cx)
        _cy_r = float(sec.cx) if rot in (90, 270) else float(sec.cy)
        _c_in = _cx_r if not _axis_y else _cy_r
        _c_out = _cy_r if not _axis_y else _cx_r
        L0h_in = l0_in_m / (_c_in / 1000.0) if _c_in > 0 else 0.0
        L0h_out = l0_out_m / (_c_out / 1000.0) if _c_out > 0 else 0.0

    sections = []

    # ================= MỤC 1: VẬT LIỆU =================
    conc_lines = [
        f"Rb = γb × Rb,bảng = {_fm(conc.gamma_b)} × "
        f"{_fm(conc.grade.Rb)} = {_fm(conc.Rb)} MPa",
        f"Rbt = γb × Rbt,bảng = {_fm(conc.gamma_b)} × "
        f"{_fm(conc.grade.Rbt)} = {_fm(conc.Rbt)} MPa",
        f"Eb = {_fm(conc.Eb)} MPa;  γb = {_fm(conc.gamma_b)}",
    ]
    steel_lines = [
        f"Rs = γs × Rs,bảng = {_fm(steel.gamma_s)} × "
        f"{_fm(steel.grade.Rs)} = {_fm(steel.Rs)} MPa",
        f"Rsc = γs × Rsc,bảng = {_fm(steel.gamma_s)} × "
        f"{_fm(steel.grade.Rsc)} = {_fm(steel.Rsc)} MPa",
        f"Es = {_fm(steel.Es)} MPa;  γs = {_fm(steel.gamma_s)}",
        f"Mô hình bê tông: {full.get('model', '3line')}",
    ]
    sections.append({
        "num": 1, "title": "VẬT LIỆU",
        "ref": "TCVN 5574:2018 Mục 6.1 & 6.2",
        "cards": [
            _card(f"Bê tông ({conc.grade.name})",
                  "Bảng 6, Bảng 10 & Mục 6.1.2.3", conc_lines,
                  f"Rb = {_fm(conc.Rb)} MPa;  Rbt = {_fm(conc.Rbt)} MPa"),
            _card(f"Cốt thép dọc ({steel.grade.name})",
                  "Bảng 13 & Mục 6.2.2", steel_lines,
                  f"Rs = {_fm(steel.Rs)} MPa;  "
                  f"Rsc = {_fm(steel.Rsc)} MPa"),
        ]})

    # ================= MỤC 2: TIẾT DIỆN & THÉP =================
    sec_lines = [
        f"Lw × tw (hiệu dụng sau xoay {rot}°) = "
        f"{Lw_eff:.0f} × {tw_eff:.0f} mm",
    ]
    if rot in (90, 270):
        sec_lines.append(
            f"(Lw/tw nhập: {float(winp.Lw):.0f} × "
            f"{float(winp.tw):.0f} mm — đã hoán đổi khi tính)")
    sec_lines += [
        f"Ag = Lw × tw = {Ag:,.0f} mm²",
        f"Ix (trong MP) = tw × Lw³ / 12 = "
        f"{tw_eff * Lw_eff ** 3 / 12.0 / 1e12:.4g} m⁴",
        f"Iy (ngoài MP) = Lw × tw³ / 12 = "
        f"{Lw_eff * tw_eff ** 3 / 12.0 / 1e12:.4g} m⁴",
        f"Lớp bảo vệ cốt đai, c = {float(winp.cover):.0f} mm "
        f"(c_dọc = c + dia_h = "
        f"{cover_long(float(winp.cover), float(getattr(winp, 'dia_h', 0.0) or 0.0)):.0f} mm)",
    ]
    if _is_poly:
        # Đa giác: dòng đầu + Ag/Ix/Iy theo số thật (quanh trọng
        # tâm); dòng cover giữ nguyên (dòng cuối của sec_lines).
        sec_lines = [
            f"Loại tiết diện đa giác: "
            f"{str(getattr(winp, 'section_type', ''))} "
            f"(khung trọng tâm; trục trong MP: "
            f"{'y (thân Lw)' if _axis_y else 'x (Lw/L1)'}; "
            f"bbox sau xoay {rot}° = {Lw_eff:.0f} × {tw_eff:.0f} mm)",
            f"Ag = diện tích đa giác = {Ag:,.0f} mm²",
            f"Ix (trong MP, quanh trọng tâm) = {_I_in / 1e12:.4g} m⁴",
            f"Iy (ngoài MP, quanh trọng tâm) = {_I_out / 1e12:.4g} m⁴",
            sec_lines[-1],
        ]
    steel2_lines = [f"Chế độ: {mode_txt}"]
    layout_txt = meta.get("layout_text")
    if layout_txt:
        steel2_lines += _wrap(layout_txt)
    else:
        steel2_lines.append(
            f"{len(sec.rebars)} thanh — As = {As:,.0f} mm²")
    for zname, zn, zdia in (meta.get("zones") or []):
        from .sections import bar_area as _ba
        steel2_lines.append(
            f"{zname}: {zn} thanh d{zdia:.0f} — "
            f"As = {_ba(float(zdia)) * zn:,.0f} mm²")
    steel2_lines.append(
        f"Tổng As = {As:,.0f} mm²;  μ = {mu:.2f}%")
    for _w in (meta.get("warnings") or []):
        steel2_lines += _wrap(f"Cảnh báo bố trí: {_w}")
    sections.append({
        "num": 2, "title": "TIẾT DIỆN & BỐ TRÍ THÉP",
        "ref": ("Tiết diện đa giác — lát N–M" if _is_poly
                else "Vách chữ nhật đặc — GĐ1"),
        "cards": [
            _card("Tiết diện", "", sec_lines,
                  f"{Lw_eff:.0f} × {tw_eff:.0f} mm;  "
                  f"Ag = {Ag:,.0f} mm²"),
            _card("Bố trí thép dọc", "", steel2_lines,
                  f"{len(sec.rebars)} thanh;  As = {As:,.0f} mm²;  "
                  f"μ = {mu:.2f}%"),
        ]})

    # ================= MỤC 3: L0 & ĐỘ MẢNH =================
    def _l0_card(direction):
        if direction == "X":
            if _is_poly:
                _ix_lines = [
                    f"ix = √(Ix/Ag) = {_f(ix, 2)} mm "
                    f"(Ix quanh trọng tâm)",
                    f"L0x / c = {_f(L0h_in, 2)}"]
            else:
                _ix_lines = [
                    f"ix = Lw / √12 = {Lw_eff:.0f} / 3,464 = "
                    f"{_f(ix, 2)} mm",
                    f"L0x / Lw = {_f(L0h_in, 2)}"]
            return _card(
                "L0 & độ mảnh — Phương X (trong MP)",
                "Mục 8.1.2.4.4 & 10.2.2",
                [f"L0x = ψx × Lx = {_fm(psi_x)} × {_f(Lx_m, 2)} "
                 f"= {_f(l0_in_m, 3)} m ({l0_in_m * 1000.0:.0f} mm)",
                 _ix_lines[0],
                 f"λx = L0x / ix = {l0_in_m * 1000.0:.0f} / {_f(ix, 2)} "
                 f"= {_f(lam_in, 2)}",
                 _ix_lines[1]],
                _lam_badge(lam_in))
        if _is_poly:
            _iy_lines = [
                f"iy = √(Iy/Ag) = {_f(iy, 2)} mm "
                f"(Iy quanh trọng tâm)",
                f"L0y / c = {_f(L0h_out, 2)}"]
        else:
            _iy_lines = [
                f"iy = tw / √12 = {tw_eff:.0f} / 3,464 = "
                f"{_f(iy, 2)} mm",
                f"L0y / tw = {_f(L0h_out, 2)}"]
        return _card(
            "L0 & độ mảnh — Phương Y (ngoài MP)",
            "Mục 8.1.2.4.4 & 10.2.2",
            [f"L0y = ψy × Ly = {_fm(psi_y)} × {_f(Ly_m, 2)} "
             f"= {_f(l0_out_m, 3)} m ({l0_out_m * 1000.0:.0f} mm)",
             _iy_lines[0],
             f"λy = L0y / iy = {l0_out_m * 1000.0:.0f} / {_f(iy, 2)} "
             f"= {_f(lam_out, 2)}",
             _iy_lines[1]],
            _lam_badge(lam_out))

    sections.append({
        "num": 3, "title": "CHIỀU DÀI TÍNH TOÁN & KIỂM TRA ĐỘ MẢNH",
        "ref": "TCVN 5574:2018 Mục 8.1.2.4.4 & Mục 10.2.2",
        "cards": [
            _l0_card("X"),
            _l0_card("Y"),
            _card("Ghi chú giới hạn độ mảnh",
                  "TCVN 5574:2018 Mục 10.2.2",
                  ["Giới hạn độ mảnh áp dụng cho vách: λ ≤ 120 "
                   "theo TCVN 5574:2018 Mục 10.2.2 "
                   "(user chốt 2026-10-24). §10.2.2 dùng chữ "
                   "“nên”, không phải điều kiện bền cứng.",
                   "Không trích dẫn “Bảng 30” cho giới hạn này — "
                   "đã xác minh là sai địa chỉ."],
                  "", ),
        ]})
    # Card ghi chú chiếm full-width trong cả 2 vật chứa.
    sections[-1]["cards"][-1]["full"] = True
    # Kết luận độ mảnh ở CUỐI mục 3 (sau ghi chú).
    sections[-1]["cards"].append(
        _slend_conclusion_card(lam_in, lam_out))

    # ================= MỤC 4: ĐỘ LỆCH TÂM =================
    def _ecc_card(direction):
        # Ký hiệu mô men trong công thức e1 theo trục solver
        # (C/U: trong MP = M2, ngoài MP = M3); nhãn e1x/e0x ở
        # đây là "theo phương X (trong MP)" của thẻ, giữ nguyên
        # cho cả 2 trường hợp. c trong ea: đa giác dùng bề rộng
        # bbox đã xoay theo phương (c_in/c_out), phẳng dùng Lw/tw.
        _cx_txt = f"{_c_in:.0f}" if _is_poly else "Lw"
        _cy_txt = f"{_c_out:.0f}" if _is_poly else "tw"
        _cx30 = _c_in / 30.0 if _is_poly else Lw_eff / 30.0
        _cy30 = _c_out / 30.0 if _is_poly else tw_eff / 30.0
        if direction == "X":
            e1_txt = (f"e1x = |{_sym_in}| / N = {_f(abs(M_in), 2)} "
                      f"× 1000 / {_f(N, 1)} = {_f(e1_in, 2)} mm"
                      if e1_in is not None else
                      "e1x: N ≤ 0 — không xác định e1")
            lines = [
                e1_txt,
                f"eax = max(Lx/600, {_cx_txt}/30, 10) = max("
                f"{_f(Lx_m * 1000.0 / 600.0, 2)}, "
                f"{_f(_cx30, 2)}, 10) = {_f(ea_in, 2)} mm",
                f"e0x = max(e1x, eax) = {_f(e0_in, 2)} mm",
            ]
            return _card("Độ lệch tâm — Phương X (trong MP)",
                         "Mục 8.1.2.2.4", lines,
                         f"e0x = {_f(e0_in, 2)} mm")
        e1_txt = (f"e1y = |{_sym_out}| / N = {_f(abs(M_out), 2)} "
                  f"× 1000 / {_f(N, 1)} = {_f(e1_out, 2)} mm"
                  if e1_out is not None else
                  "e1y: N ≤ 0 — không xác định e1")
        lines = [
            e1_txt,
            f"eay = max(Ly/600, {_cy_txt}/30, 10) = max("
            f"{_f(Ly_m * 1000.0 / 600.0, 2)}, "
            f"{_f(_cy30, 2)}, 10) = {_f(ea_out, 2)} mm",
            f"e0y = max(e1y, eay) = {_f(e0_out, 2)} mm",
        ]
        return _card("Độ lệch tâm — Phương Y (ngoài MP)",
                     "Mục 8.1.2.2.4", lines,
                     f"e0y = {_f(e0_out, 2)} mm")

    note4_lines = [
        "Ghi chú đối chiếu nhãn (không đổi nhãn app, không đổi engine):",
        "Trang web gắn nhãn độ lệch tâm ĐẢO NGƯỢC so với nhãn độ mảnh "
        "của chính nó và so với app. Ở ca này:",
    ]
    if e1_in is not None and e1_out is not None:
        note4_lines += [
            f"Cặp web gắn nhãn “X” (e1x = {_f(e1_out, 2)} mm, "
            f"eax = {_f(ea_out, 2)} mm) chính là cặp NGOÀI mặt phẳng "
            "của app (Y).",
            f"Cặp web gắn nhãn “Y” (e1y = {_f(e1_in, 2)} mm, "
            f"eay = {_f(ea_in, 2)} mm) chính là cặp TRONG mặt phẳng "
            "của app (X).",
        ]
    note4_lines.append(
        "Chi tiết này giữ nhãn app: X = trong mặt phẳng (theo Lw), "
        "Y = ngoài mặt phẳng (theo tw), với số của engine app.")
    sections.append({
        "num": 4,
        "title": "ĐỘ LỆCH TÂM TĨNH HỌC, NGẪU NHIÊN & BAN ĐẦU",
        "ref": "TCVN 5574:2018 Mục 8.1.2.2.4",
        "cards": [_ecc_card("X"), _ecc_card("Y")]})
    _note4 = _card("Đối chiếu nhãn độ lệch tâm với trang web", "",
                   note4_lines, "")
    _note4["full"] = True
    # Ghi chú đối chiếu web chỉ có nghĩa cho vách phẳng (web gắn
    # nhãn X/Y cho tiết diện chữ nhật); đa giác bỏ qua.
    if not _is_poly:
        sections[-1]["cards"].append(_note4)

    # ================= MỤC 5: η & M* =================
    _phi_in = float(full.get("phi_L_in", full["phi_L"]))
    _phi_out = float(full.get("phi_L_out", full["phi_L"]))
    sections.append({
        "num": 5, "title": "HỆ SỐ UỐN DỌC & MÔ MEN PHÓNG ĐẠI",
        "ref": "TCVN 5574:2018 Mục 8.1.2.1.2 & 8.1.2.4.2",
        "cards": [
            _eta_card("X", lam_in, l0_in_m, Lw_eff, N, e0_in, ea_in,
                      float(sl.get("factor_in", 1.0) or 1.0),
                      float(sl.get("Ncr_in", 0.0) or 0.0),
                      float(full["M_in_d"]), M_in, pd_method,
                      _phi_in,
                      m_sym=_sym_in, m_star_sym=f"{_sym_in}*",
                      eta_clamped=bool(full.get("eta_clamped_in"))
                      and pd_method != "none"),
            _eta_card("Y", lam_out, l0_out_m, tw_eff, N, e0_out, ea_out,
                      float(sl.get("factor_out", 1.0) or 1.0),
                      float(sl.get("Ncr_out", 0.0) or 0.0),
                      float(full["M_out_d"]), M_out, pd_method,
                      _phi_out,
                      m_sym=_sym_out, m_star_sym=f"{_sym_out}*",
                      eta_clamped=bool(full.get("eta_clamped_out"))
                      and pd_method != "none"),
        ]})
    # Kết quả mục 5 ở CUỐI mục: mô men thiết kế dùng cho mục 6
    # (không phải ĐẠT/KHÔNG ĐẠT — η/M* là đầu vào, không phải
    # kiểm tra bền).
    _sec5_res = _card(
        "Kết quả mục 5 — Mô men thiết kế",
        "Dùng cho kiểm tra N–M (mục 6)",
        [f"{_sym_in}* (trong MP) = {_f(float(full['M_in_d']), 2)} kN·m",
         f"{_sym_out}* (ngoài MP) = {_f(float(full['M_out_d']), 2)} kN·m",
         f"α = {_f(float(full['alpha_deg']), 2)}° "
         f"(từ trục M3, chuẩn hoá [0, 360))",
         "M* = sign·N·e0·η mỗi phương độc lập (e0 = max(e1, ea); "
         "M gốc = 0 → dấu sàn: trong MP +, ngoài MP −). Sàn ea "
         "không phải bao bảo thủ theo D/C ở tiết diện không đối "
         "xứng (có thể làm D/C giảm, vd L thuần ngoài MP)."],
        f"Mô men dùng cho kiểm tra N–M (mục 6): "
        f"{_sym_in}* = {_f(float(full['M_in_d']), 2)} kN·m;  "
        f"{_sym_out}* = {_f(float(full['M_out_d']), 2)} kN·m;  "
        f"Mα = {_f(float(full['Malpha']), 2)} kN·m")
    _sec5_res["full"] = True
    sections[-1]["cards"].append(_sec5_res)
    # Ghi chú phạm vi & phương pháp (2026-10-28, 5 quyết sau đối
    # chiếu Hướng dẫn BXD QĐ 862) — chỉ ghi chú, không đổi số:
    # (1) e0 = max(e1, ea) là quy tắc SIÊU TĨNH; (2) ngoài MP chỉ
    # kiểm tia song trục duy nhất, không kiểm φ tách rời kiểu
    # ví dụ §7; (5) không áp η theo thành phần tải kiểu §7.
    _lt_has = bool(full.get("lt_has_data"))
    if _lt_has:
        _phi_txt = (
            f"φl tính từ tải dài hạn nhập tay ở mục 4 theo "
            f"Hướng dẫn BXD §5.1.2 (5-31): φl = 1 + M1l/M1 (kẹp "
            f"≤ 2), từng phương độc lập; trong MP φl = "
            f"{_f(_phi_in, 3)}, ngoài MP φl = {_f(_phi_out, 3)}. "
            f"a trong (h0 − a')/2 lấy tới lớp thép dọc ngoài cùng "
            f"(cover_đai + dia_h + dia_dọc/2) — giả định của app "
            f"(ví dụ §7 dùng trọng tâm cả nhóm thép vùng biên).")
    else:
        _phi_txt = (
            "φl = 2,0 (mặc định khi không nhập tải dài hạn ở mục 4 "
            "— giới hạn trên, thiên an toàn, đúng hành vi cũ).")
    _sec5_scope = _card(
        "Phạm vi & phương pháp — đọc trước khi đối chiếu",
        "Hướng dẫn BXD QĐ 862 §5.1.2, §7 (đối chiếu 2026-10-28)",
        ["e0 = max(e1, ea) là quy tắc cho kết cấu SIÊU TĨNH theo "
         "Hướng dẫn BXD §5.1.2. Cấu kiện TĨNH ĐỊNH theo tài liệu "
         "phải dùng e0 = e1 + ea nên NẰM NGOÀI phạm vi hiện tại "
         "của app (app chưa có lựa chọn tĩnh định).",
         "Kiểm tra ngoài mặt phẳng: app dùng MỘT kiểm tra song "
         "trục duy nhất trên tia (N, M_in*, M_out*) — không làm "
         "kiểm tra φ tách rời như ví dụ §7 của Hướng dẫn BXD. "
         "Kiểm tra song trục chặt hơn kiểm tra tách rời nên kết "
         "luận có thể khác ví dụ §7 ở cùng tiết diện.",
         "η: app dùng MỘT η mỗi phương theo chữ §5.1.2 (nhân e0 "
         "tổng của phương đó); không áp η theo thành phần tải "
         "như ví dụ §7 (ηv cho tải đứng, ηh cho tải gió).",
         _phi_txt],
        "")
    _sec5_scope["full"] = True
    sections[-1]["cards"].append(_sec5_scope)

    # ================= MỤC 6: N–Mα & D/C =================
    lam_ray = float(full["lambda_ray"])
    fs_val = float(full["fs"])
    dc_val = float(full["dc"])
    ok_nm = bool(full["ok"])
    Malpha = float(full["Malpha"])
    Mcap_N = float(full["M_capacity"])
    BN = float(full["BN"])
    Bx = float(full["Bx"])
    By = float(full["By"])
    Bmag = math.hypot(Bx, By)
    c_txt = (f"{float(full['c_neutral']):.0f} mm"
             if full.get("c_neutral") is not None
             and math.isfinite(float(full["c_neutral"])) else "—")
    dc_card = _card(
        "Tỷ số sử dụng (D/C) — N–M",
        "D/C tia 3D (kết luận N–M)",
        [f"Điểm tải A: N = {_f(N, 1)} kN, Mα = {_f(Malpha, 2)} kN·m "
         f"(α = {_f(float(full['alpha_deg']), 2)}°)",
         f"Điểm giới hạn B: BN = {_f(BN, 1)} kN, "
         f"|B| = λ × Mα = {_f(lam_ray, 3)} × {_f(Malpha, 2)} "
         f"= {_f(Bmag, 2)} kN·m",
         f"Mα,u tại N tải = {_f(Mcap_N, 2)} kN·m;  "
         f"chiều cao vùng nén tại B: c = {c_txt}",
         f"Ứng suất nén mép (đàn hồi): "
         f"σ = {_f(float(full['sigma_edge']), 2)} MPa"],
        f"D/C = {_f(dc_val, 3)} (FS = {_f(fs_val, 2)}) — "
        f"{'ĐẠT' if ok_nm else 'KHÔNG ĐẠT'} (chỉ N–M)")
    dc_card["dc_conclusion"] = True
    dc_card["ok"] = ok_nm
    dc_card["dc"] = dc_val
    dc_card["fs"] = fs_val
    sections.append({
        "num": 6, "title": "MẶT TƯƠNG TÁC N–Mα & D/C",
        "ref": "TCVN 5574:2018 Mục 8.1.2 — mặt tương tác N–Mα (solver fiber)",
        "cards": [
            _card("Điểm tải A",
                  "Mô men đã phóng đại (mục 5)",
                  [f"N = {_f(N, 1)} kN",
                   f"{_sym_in}* (trong MP) = {_f(float(full['M_in_d']), 2)} kN·m",
                   f"{_sym_out}* (ngoài MP) = {_f(float(full['M_out_d']), 2)} kN·m",
                   f"α = {_f(float(full['alpha_deg']), 2)}° "
                   f"(từ trục M3, chuẩn hoá [0, 360))",
                   "Ghi chú: α web đo theo khung sơ đồ web nên "
                   "không cùng định nghĩa với α ETABS này "
                   "(đối chiếu 27/10: L/U lệch 90°); chỉ đối "
                   "chiếu D/C/Mα, không so α trực tiếp.",
                   f"Mα = {_f(Malpha, 2)} kN·m"],
                  f"A: N = {_f(N, 1)} kN;  Mα = {_f(Malpha, 2)} kN·m"),
            _card("Điểm giới hạn B",
                  "Trên tia O–A–B",
                  [f"BN = {_f(BN, 1)} kN",
                   f"Bx (M2) = {_f(Bx, 2)} kN·m;  "
                   f"By (M3) = {_f(By, 2)} kN·m",
                   f"|B| = {_f(Bmag, 2)} kN·m;  λ = {_f(lam_ray, 5)}",
                   f"Chiều cao vùng nén tại B: c = {c_txt}"],
                  f"B: BN = {_f(BN, 1)} kN;  |B| = {_f(Bmag, 2)} kN·m"),
            dc_card,
        ]})
    sections[-1]["cards"][-1]["full"] = True

    # ================= MỤC 7: M2–M3 =================
    m2m3 = full.get("m2m3") or {}
    if m2m3:
        m_cards = [
            _card("Đường bao M2–M3",
                  "Trục ETABS: hoành = M3, tung = M2",
                  [f"Lát cắt tại N = BN = {_f(float(m2m3['N_level']), 1)} kN",
                   f"Số điểm đường bao: {len(m2m3['M3'])} (khép kín)",
                   "Chỉ lát cắt tại BN mới đi đúng qua B; lát cắt "
                   "tại N tải lệch B 8–19% ở các ca vách nên không dùng."],
                  f"Đường bao tại N = {_f(float(m2m3['N_level']), 1)} kN"),
            _card("Điểm A / B trên M2–M3",
                  "A = mô men thiết kế; B = điểm giới hạn",
                  [f"A: M3 = {_f(float(m2m3['A_M3']), 2)} kN·m, "
                   f"M2 = {_f(float(m2m3['A_M2']), 2)} kN·m",
                   f"B: M3 = {_f(float(m2m3['B_M3']), 2)} kN·m, "
                   f"M2 = {_f(float(m2m3['B_M2']), 2)} kN·m"],
                  f"B: ({_f(float(m2m3['B_M3']), 2)}; "
                  f"{_f(float(m2m3['B_M2']), 2)}) kN·m"),
        ]
    else:
        m_cards = [_card("Đường bao M2–M3", "",
                         ["Chưa có dữ liệu biểu đồ M2–M3 trong dict "
                          "kết quả."], "—")]
        m_cards[0]["full"] = True
    sections.append({
        "num": 7, "title": "MẶT CẮT M2–M3",
        "ref": "Lát cắt mặt tương tác tại N = BN",
        "cards": m_cards})
    # Diễn giải kết luận M2–M3 ở CUỐI mục 7 (chỉ khi có dữ liệu
    # đường bao; khi chưa có dữ liệu thì thẻ trên đã ghi rõ và
    # không kết luận gì thêm).
    if m2m3:
        sections[-1]["cards"].append(_m2m3_reinterpret_card(full))

    # ================= MỤC 8: CẮT =================
    sh = full.get("shear_in") or {}
    shp = sh.get("parts") or {}
    sh_cards = []
    if sh.get("V_cap") is not None:
        sh_lines = [
            f"V2 = {_f(V_in, 1)} kN (lực cắt trong mặt phẳng)",
        ]
        if sh.get("seismic_applied"):
            sh_lines.append(
                f"Phóng đại kháng chấn DCM (TCVN 9386-1:2025 "
                f"§5.4.2.4(7)): V_Ed = 1,5 × V2 = "
                f"{_f(float(sh.get('V_d', V_in)), 1)} kN — toàn bộ "
                f"kiểm tra §8.1.3 dưới đây xét ở V_Ed này "
                f"(kể cả ĐK (98) với s_max theo V_Ed); cắt ngoài "
                f"mặt phẳng không phóng đại.")
        else:
            sh_lines.append(
                "Không phóng đại cắt kháng chấn (combo không phải "
                "động đất / cờ DCM đang tắt): "
                f"V_Ed = V2 = {_f(float(sh.get('V_d', V_in)), 1)} kN.")
        # Phần 2/7: mở rộng thẻ trong MP cho ĐỦ số trung gian như
        # bảng tab Kết quả (cùng dict shear, khớp từng chữ số):
        # cấp thép, ĐK (96) luôn hiện (không chỉ khi hỏng),
        # Asw/s yêu cầu + bố trí. Hàng (98) vẫn không có hàng riêng
        # theo quy ước cột (engine vẫn kiểm; qsw dưới đây đã trừ
        # nhóm vi phạm, chỉ ghi chú thêm khi có nhóm bị loại).
        _rsw = float(shp.get("Rsw", 0.0) or 0.0)
        _qmin = float(shp.get("qsw_min96", 0.0) or 0.0)
        _sh_s = float(shp.get("s_h", 0.0) or 0.0)
        _sh_asw = float(shp.get("Asw", 0.0) or 0.0)
        _req_txt = (f"{_qmin / _rsw:.3f} mm²/mm" if _rsw > 0
                    else "— (không có thép)")
        _prov_txt = (f"{_sh_asw / _sh_s:.3f} mm²/mm" if _sh_s > 0
                     else "—")
        if shp.get("qb_mode") == "NONE":
            _c96_txt = "— (không có thép)"
        elif shp.get("cond96_ok"):
            _c96_txt = (f"ĐẠT (qsw được kể "
                        f"{shp.get('qsw', 0):.1f} ≥ tối thiểu "
                        f"{_qmin:.1f} N/mm)")
        else:
            _c96_txt = (f"KHÔNG ĐẠT (qsw được kể "
                        f"{shp.get('qsw', 0):.1f} < tối thiểu "
                        f"{_qmin:.1f} N/mm) → Qb theo (97), thép "
                        f"ngang vẫn được kể")
        sh_lines += [
            f"b × h0 = {shp.get('b', 0):.0f} × {shp.get('h0', 0):.0f} mm;  "
            f"thép ngang: {shp.get('sw_txt', '—')}",
            f"Asw = {shp.get('Asw', 0):,.0f} mm²;  "
            f"Rsw = {shp.get('Rsw', 0):.0f} MPa"
            + (f" (cấp {shp.get('steel_grade')})"
               if shp.get("steel_grade") else ""),
            f"qsw bố trí = {shp.get('qsw_arr', 0):.1f} N/mm;  "
            f"qsw được kể = {shp.get('qsw', 0):.1f} N/mm"
            + (" (đã loại nhóm vi phạm (98))"
               if shp.get("dropped98") else ""),
            f"φn = {shp.get('phi_n', 0):.3f} "
            f"(§8.1.3.3.2 — chỉ nhân số hạng bê tông)",
            f"ĐK (96): qsw ≥ 0,25 × Rbt × b → {_c96_txt}",
            f"Asw/s yêu cầu (tối thiểu theo (96)) = "
            f"qsw_min96 / Rsw = {_qmin:.1f} / {_rsw:.0f} = "
            f"{_req_txt} (phép đổi đơn vị từ số đã có trong dict "
            f"shear, không tính lại khả năng cắt)",
            f"Asw/s bố trí = Asw / s_h = {_sh_asw:.0f} / "
            f"{_sh_s:.0f} = {_prov_txt}",
            f"ĐK1 (88) dải nén xiên: [Q]1 = "
            f"{shp.get('Qcap1', 0):,.1f} kN → "
            f"{'ĐẠT' if shp.get('ok1') else 'KHÔNG ĐẠT'}",
            f"Công thức Qb (§8.1.3): khảo sát C ∈ [h0, 2h0], "
            f"[Q]2 = Qb + Qsw nhỏ nhất; (90) Qb = "
            f"φn×1,5×Rbt×b×h0²/C khi (96) đạt, (97) Qb = "
            f"φn×4×1,5×h0²×qsw/C khi (96) không đạt, "
            f"Qsw = 0,75×qsw×C, Qb chặn [0,5; 2,5]×Rbt×b×h0 "
            f"→ thay số: {qb_formula_sub(shp, float(conc.Rbt))}",
            f"ĐK2 vết nứt xiên: C = {shp.get('C_opt', 0):.0f} mm, "
            f"Qb = {shp.get('Qb', 0):,.1f} kN, "
            f"Qsw = {shp.get('Qsw', 0):,.1f} kN, "
            f"[Q]2 = {shp.get('Qcap2', 0):,.1f} kN → "
            f"{'ĐẠT' if shp.get('ok2') else 'KHÔNG ĐẠT'}",
        ]
        if shp.get("geom_note"):
            # Đa giác: ghi rõ ánh xạ là giả định tương đương (phẳng
            # không có khóa này nên không đổi chữ nào).
            sh_lines.append(f"Ánh xạ: {shp.get('geom_note')}")
        if not shp.get("cond98_ok", True):
            sh_lines.append(
                f"ĐK (98) KHÔNG thỏa: s_h = {shp.get('s_h', 0):.0f} mm > "
                f"s_max = {shp.get('s_max', 0):.0f} mm → thép ngang "
                f"không được kể, Qsw = 0")
        sh_dc = sh.get("dc")
        sh_dc_txt = (_f(sh_dc, 3) if sh_dc is not None
                     and math.isfinite(float(sh_dc)) else "∞")
        sh_lines.append(
            f"Vcap = min([Q]1, [Q]2) = {float(sh['V_cap']):,.1f} kN")
        sh_cards.append(_card(
            "Kiểm tra cắt — Trong mặt phẳng (V2)",
            "§8.1.3 (ánh xạ vách)",
            sh_lines,
            f"D/C cắt = {sh_dc_txt} — "
            f"{'ĐẠT' if sh.get('ok') else 'KHÔNG ĐẠT'} "
            f"(kết luận cắt RIÊNG, không đổi kết luận N–M)"))
    else:
        _nc = _card("Kiểm tra cắt — Trong mặt phẳng (V2)",
                    "§8.1.3 (ánh xạ vách)",
                    [f"Chưa tính được: {sh.get('note', '—')}"],
                    "—")
        _nc["full"] = True
        sh_cards.append(_nc)
    # --- Cắt ngoài mặt phẳng (lát 4 — phần 4): thẻ riêng, cùng
    # builder với PDF chi tiết nên số tab/PDF khớp nhau; chỉ đọc
    # dict shear_out đã tính 1 lần ở wall_tcvn_full, không tính lại.
    sho = full.get("shear_out") or {}
    shop = sho.get("parts") or {}
    if sho.get("V_cap") is not None:
        _o_dc = sho.get("dc")
        _o_dc_txt = (_f(_o_dc, 3) if _o_dc is not None
                      and math.isfinite(float(_o_dc)) else "∞")
        # Thẻ ngoài MP nay đủ số trung gian như thẻ trong MP (cùng
        # dict shear, khớp từng chữ số): thép ngang ngoài MP mặc
        # định 2 nhánh × φ(dia_h) @ s_h cùng cấp thép với trong MP
        # (quyết user 2026-10-25, thay thế quyết P4 cũ Qsw = 0).
        _o_rsw = float(shop.get("Rsw", 0.0) or 0.0)
        _o_qmin = float(shop.get("qsw_min96", 0.0) or 0.0)
        _o_s = float(shop.get("s_h", 0.0) or 0.0)
        _o_asw = float(shop.get("Asw", 0.0) or 0.0)
        _o_req_txt = (f"{_o_qmin / _o_rsw:.3f} mm²/mm" if _o_rsw > 0
                      else "— (không có thép)")
        _o_prov_txt = (f"{_o_asw / _o_s:.3f} mm²/mm" if _o_s > 0
                       else "—")
        if shop.get("qb_mode") == "NONE":
            _o_c96_txt = "— (không có thép)"
        elif shop.get("cond96_ok"):
            _o_c96_txt = (f"ĐẠT (qsw được kể "
                          f"{shop.get('qsw', 0):.1f} ≥ tối thiểu "
                          f"{_o_qmin:.1f} N/mm)")
        else:
            _o_c96_txt = (f"KHÔNG ĐẠT (qsw được kể "
                          f"{shop.get('qsw', 0):.1f} < tối thiểu "
                          f"{_o_qmin:.1f} N/mm) → Qb theo (97), thép "
                          f"ngang vẫn được kể")
        _o_lines = [
            f"V3 = {_f(V_out, 1)} kN (lực cắt ngoài mặt phẳng — "
            f"Q3 nhập tay / V3 pier)",
            f"V_Ed = V3 = {_f(float(sho.get('V_d', V_out)), 1)} kN "
            f"(không phóng đại — TCVN 9386-1:2025 §5.4.2.4(7) chỉ "
            f"áp cho cắt trong mặt phẳng)",
            f"b × h0 = Lw × (tw − cover − dia_v − dia_h/2) = "
            f"{_f(shop.get('Lw', 0), 0)} × "
            f"({_f(shop.get('tw', 0), 0)} − "
            f"{_f(shop.get('cover', 0), 0)} − "
            f"{_f(shop.get('dia_v', 0), 0)} − "
            f"{_f(shop.get('dia_h', 0) / 2.0, 1)}) = "
            f"{shop.get('b', 0):.0f} × {shop.get('h0', 0):.0f} mm",
            f"thép ngang ngoài MP (mặc định — quyết user "
            f"2026-10-25): {shop.get('sw_txt', '—')}"
            + (f" (cấp {shop.get('steel_grade')})"
               if shop.get("steel_grade") else ""),
            f"Asw = {shop.get('Asw', 0):,.0f} mm²;  "
            f"Rsw = {shop.get('Rsw', 0):.0f} MPa"
            + (f" (cấp {shop.get('steel_grade')})"
               if shop.get("steel_grade") else ""),
            f"qsw bố trí = {shop.get('qsw_arr', 0):.1f} N/mm;  "
            f"qsw được kể = {shop.get('qsw', 0):.1f} N/mm"
            + (" (đã loại nhóm vi phạm (98))"
               if shop.get("dropped98") else ""),
            f"φn = {shop.get('phi_n', 0):.3f} "
            f"(§8.1.3.3.2 — chỉ nhân số hạng bê tông)",
            f"ĐK (96): qsw ≥ 0,25 × Rbt × b → {_o_c96_txt}",
            f"Asw/s yêu cầu (tối thiểu theo (96)) = "
            f"qsw_min96 / Rsw = {_o_qmin:.1f} / {_o_rsw:.0f} = "
            f"{_o_req_txt} (phép đổi đơn vị từ số đã có trong dict "
            f"shear, không tính lại khả năng cắt)",
            f"Asw/s bố trí = Asw / s_h = {_o_asw:.0f} / "
            f"{_o_s:.0f} = {_o_prov_txt}",
            f"Công thức Qb (§8.1.3): khảo sát C ∈ [h0, 2h0], "
            f"[Q]2 = Qb + Qsw nhỏ nhất; (90) Qb = "
            f"φn×1,5×Rbt×b×h0²/C khi (96) đạt, (97) Qb = "
            f"φn×4×1,5×h0²×qsw/C khi (96) không đạt, "
            f"Qsw = 0,75×qsw×C, Qb chặn [0,5; 2,5]×Rbt×b×h0 "
            f"→ thay số: {qb_formula_sub(shop, float(conc.Rbt))}",
            f"ĐK1 (88) dải nén xiên: [Q]1 = φn × 0,3 × Rb × b × h0 "
            f"= {shop.get('phi_n', 0):.3f} × 0,3 × {_fm(conc.Rb)} × "
            f"{shop.get('b', 0):.0f} × {shop.get('h0', 0):.0f} / 1000 "
            f"= {shop.get('Qcap1', 0):,.1f} kN → "
            f"{'ĐẠT' if shop.get('ok1') else 'KHÔNG ĐẠT'}",
            f"ĐK2 vết nứt xiên: C = {shop.get('C_opt', 0):.0f} mm, "
            f"Qb = {shop.get('Qb', 0):,.1f} kN, "
            f"Qsw = {shop.get('Qsw', 0):,.1f} kN, "
            f"[Q]2 = {shop.get('Qcap2', 0):,.1f} kN → "
            f"{'ĐẠT' if shop.get('ok2') else 'KHÔNG ĐẠT'}",
        ]
        if shop.get("h0_expansion"):
            # Đa giác: thay dòng khai triển phẳng (Lw/tw) bằng khai
            # triển đúng của hình học vật lý đang kiểm (phẳng không
            # có khóa này nên không đổi chữ nào).
            for _i, _ln in enumerate(_o_lines):
                if _ln.startswith("b × h0 = Lw"):
                    _o_lines[_i] = (
                        f"b × h0 = {shop.get('b', 0):.0f} × "
                        f"h0 = {shop.get('b', 0):.0f} × "
                        f"({shop.get('h0_expansion')})")
                    break
        if shop.get("geom_note"):
            _o_lines.append(f"Ánh xạ: {shop.get('geom_note')}")
        if not shop.get("cond98_ok", True):
            _o_lines.append(
                f"ĐK (98) KHÔNG thỏa: s_h = {shop.get('s_h', 0):.0f} mm > "
                f"s_max = {shop.get('s_max', 0):.0f} mm → thép ngang "
                f"không được kể, Qsw = 0")
        _o_lines.append(
            f"Vcap = min([Q]1, [Q]2) = {float(sho['V_cap']):,.1f} kN")
        sh_cards.append(_card(
            "Kiểm tra cắt — Ngoài mặt phẳng (V3)",
            "§8.1.3 (ánh xạ vách)",
            _o_lines,
            f"D/C cắt ngoài MP = {_o_dc_txt} — "
            f"{'ĐẠT' if sho.get('ok') else 'KHÔNG ĐẠT'} "
            f"(kết luận cắt RIÊNG, không đổi kết luận N–M)"))
    else:
        _nc_o = _card("Kiểm tra cắt — Ngoài mặt phẳng (V3)",
                      "§8.1.3 (ánh xạ vách)",
                      [f"Chưa tính được: {sho.get('note', '—')}"],
                      "—")
        _nc_o["full"] = True
        sh_cards.append(_nc_o)
    # Trượt mạch ngừng CHƯA KIỂM vĩnh viễn (Q3, user chốt
    # 2026-12-08; mở rộng cả 3 chuẩn + bỏ qua lát A5 2026-12-09):
    # hiển thị đúng ghi chú engine (nguồn duy nhất).
    sliding_note = (full.get("sliding") or {}).get("note") or ""
    slide_lines = (
        _wrap(sliding_note) if sliding_note else
        ["Trượt mạch ngừng chân vách: CHƯA KIỂM vĩnh viễn (Q3)."])
    sh_cards.append(_card("Trượt mạch ngừng chân vách",
                          "CHƯA KIỂM", slide_lines, "CHƯA KIỂM"))
    sections.append({
        "num": 8, "title": "KIỂM TRA CẮT",
        "ref": "TCVN 5574:2018 §8.1.3 (ánh xạ vách — xem ghi chú)",
        "cards": sh_cards})

    # ================= MỤC 9: PHẠM VI & CHƯA KIỂM =================
    # Dòng ánh xạ cắt: phẳng giữ nguyên văn cũ; đa giác thay bằng
    # ánh xạ của lát cắt (giả định tương đương, kèm phương pending
    # nếu có) — không để thẻ đa giác ghi sai ánh xạ phẳng.
    _stype9 = str(full.get("wall_section_type", "rect") or "rect")
    if _stype9 == "rect":
        _shear_map_line = (
            "Ánh xạ cắt §8.1.3 sang vách (trong MP: b = tw, h0 "
            "theo Lw, qsw từ thép ngang phân bố; ngoài MP: "
            "b = Lw, h0 theo tw, thép ngang mặc định 2 nhánh "
            "× φ(dia_h) @ s_h cùng cấp thép với trong MP) là "
            "quyết định kỹ thuật "
            "của lát, KHÔNG phải điều khoản riêng cho vách "
            "trong tiêu chuẩn — cần thẩm tra xác nhận trước "
            "khi dùng cho thiết kế chính thức.")
    else:
        _pin9 = (full.get("shear_in") or {}).get("parts") or {}
        _pout9 = (full.get("shear_out") or {}).get("parts") or {}
        _in9 = (f"trong MP: b = {_pin9.get('b', 0):.0f} mm, "
                f"h0 = {_pin9.get('h0', 0):.0f} mm"
                if _pin9 else "trong MP: CHƯA KIỂM")
        _out9 = (f"ngoài MP: b = {_pout9.get('b', 0):.0f} mm, "
                 f"h0 = {_pout9.get('h0', 0):.0f} mm"
                 if _pout9 else "ngoài MP: CHƯA KIỂM (lõi hở C/U — "
                 "xem thẻ mục 8)")
        _shear_map_line = (
            f"Ánh xạ cắt §8.1.3 sang tiết diện đa giác {_stype9} "
            f"({_in9}; {_out9}; b = thân mỏng nhất, h0 theo bbox "
            f"trừ cover, thép ngang theo quy đổi phẳng) là GIẢ "
            f"ĐỊNH TƯƠNG ĐƯƠNG, KHÔNG phải điều khoản riêng cho "
            f"đa giác trong tiêu chuẩn — cần thẩm tra xác nhận "
            f"trước khi dùng cho thiết kế chính thức.")
    bnd = full.get("boundary") or {}
    # Dòng cấu tạo (lát A4, 2026-12-08): khi engine đã tính (ok khác
    # None) thì hiển thị đúng dict đã lưu, từng hạng + điều khoản;
    # khi ok None giữ văn bản CHƯA KIỂM. Dùng chung cho cả 2 nhánh
    # thẻ vùng biên vì cấu tạo không gắn cờ kháng chấn.
    det = full.get("detailing") or {}
    _det_items = det.get("items") or []
    if det.get("ok") is None:
        _det_lines = ["Cấu tạo / ρmin: CHƯA KIỂM — "
                      + (det.get("note") or "lát sau") + "."]
    else:
        _det_lines = []
        for _it in _det_items:
            _ok = _it.get("ok")
            _verdict = ("ĐẠT" if _ok is True else
                        "KHÔNG ĐẠT" if _ok is False else "CHƯA KIỂM")
            _det_lines.append(
                f"{_it.get('title')} ({_it.get('clause')}): "
                f"{_verdict} — {_it.get('note') or ''}")
    # Thẻ vùng biên (lát A1, 2026-12-08): khi engine đã tính (ok khác
    # None) thì hiển thị đúng dict đã lưu; khi ok None (DCM tắt / lỗi)
    # giữ nguyên văn bản CHƯA KIỂM cũ để test + file cũ không đổi.
    if bnd.get("ok") is None:
        _bnd_card = _card(
            "Vùng biên & cấu tạo",
            "CHƯA KIỂM",
            [f"Lb bố trí: trái {float(bnd.get('Lb_prov_left', 0) or 0):.0f} mm, "
             f"phải {float(bnd.get('Lb_prov_right', 0) or 0):.0f} mm "
             f"(chỉ ghi nhận, chưa đối chiếu yêu cầu)",
             "Vùng biên: CHƯA KIỂM — "
             + (bnd.get("note") or "kháng chấn DCM đang tắt."),
             *_det_lines],
            "CHƯA KIỂM")
    else:
        _tie = bnd.get("tie") or {}
        _bnd_lines = [
            f"νd = N/(Ac·Rb) = {_f(bnd.get('nu_d'), 3)} "
            f"(giới hạn §5.4.3.4.1(2): νd ≤ {_f(bnd.get('nu_d_max'), 2)}) -> "
            f"{'ĐẠT' if bnd.get('nu_ok') else 'KHÔNG ĐẠT'}; "
            f"tiêu chí kích hoạt: {bnd.get('criterion') or '—'}",
            f"Chiều cao vùng tới hạn hcr = {_f(bnd.get('hcr'), 0)} mm "
            f"(§5.4.3.4.2(1): max(Lw; Hw/6), chặn (5.19b), "
            f"{bnd.get('n_storeys') or '—'} tầng)",
            f"Lc yêu cầu = max(0,15·Lw; 1,5·bw) = "
            f"{_f(bnd.get('Lc_req'), 0)} mm (§5.4.3.4.2(6)); "
            f"Lb bố trí trái/phải = "
            f"{_f(bnd.get('Lb_prov_left'), 0)}/"
            f"{_f(bnd.get('Lb_prov_right'), 0)} mm -> "
            f"{'ĐẠT' if bnd.get('lc_ok') else 'KHÔNG ĐẠT'}",
            f"ρ thép dọc vùng biên: trái "
            f"{_f((bnd.get('rho_be_left') or 0.0) * 100.0, 2)}%, phải "
            f"{_f((bnd.get('rho_be_right') or 0.0) * 100.0, 2)}% "
            f"(yêu cầu ≥ {_f((bnd.get('rho_be_min') or 0.0) * 100.0, 2)}%, "
            f"§5.4.3.4.2(8)) -> "
            f"{'ĐẠT' if bnd.get('rho_ok') else 'KHÔNG ĐẠT'}",
            f"Đai vùng biên: s bố trí = {_f(_tie.get('s_prov'), 0)} mm, "
            f"s cho phép = {_f(_tie.get('s_max'), 0)} mm "
            f"(v1 user chốt: min(bo/3; 125; 6·dbL), bo = "
            f"{_f(_tie.get('bo'), 0)} mm, dbL nhỏ nhất = "
            f"{_f(_tie.get('dbL_min'), 0)} mm; đường kính đai = "
            f"{_f(_tie.get('dia'), 0)} mm ≥ "
            f"{_f(_tie.get('dia_min'), 0)} mm) -> "
            f"{'ĐẠT' if _tie.get('ok') else 'KHÔNG ĐẠT'}",
            f"Bề dày bw (yêu cầu ≥ {_f(bnd.get('bw_min'), 0)} mm và ≥ "
            f"{_f(bnd.get('bw_req_hs'), 0)} mm theo hs, §5.4.3.4.2(10)) -> "
            f"{'ĐẠT' if bnd.get('bw_ok') else 'KHÔNG ĐẠT'}",
            "ωwd: sàn yêu cầu 0,08 (§5.4.3.2.2(9) qua §5.4.3.4.2(9)); "
            "ωwd bố trí và công thức đầy đủ (5.20) cần μφ/q0 — hoãn "
            "sang v1b, không bịa số. Lc theo biến dạng ở (6) cũng "
            "hoãn sang v1b; v1 chỉ kiểm sàn Lc.",
            *_det_lines,
        ]
        _bnd_card = _card(
            "Vùng biên TCVN (TCVN 9386-1:2025 §5.4.3.4, DCM)",
            "ĐẠT" if bnd.get("ok") else "KHÔNG ĐẠT",
            _bnd_lines,
            "ĐẠT" if bnd.get("ok") else "KHÔNG ĐẠT")
    sections.append({
        "num": 9, "title": "PHẠM VI & PHẦN CHƯA KIỂM",
        "ref": "Phạm vi GĐ1",
        "cards": [
            _bnd_card,
            _card("Ghi chú phạm vi kết luận",
                  "Không có kết luận chung",
                  ["Không có kết luận chung: mỗi phần kết "
                   "luận riêng tại mục của nó — mục 3 (độ mảnh), "
                   "mục 6 (N–M), mục 7 (diễn giải lại N–M, không "
                   "phải kết luận độc lập), mục 8 (cắt trong và "
                   "ngoài MP; trượt mạch ngừng CHƯA KIỂM).",
                   ("Cắt trong mặt phẳng ĐÃ kể phóng đại kháng chấn "
                    "TCVN 9386-1:2025 §5.4.2.4(7) DCM (V_Ed = 1,5 × V2) "
                    "trong lần tính này; cắt ngoài mặt phẳng không "
                    "phóng đại."
                    if (full.get("shear_in") or {}).get("seismic_applied")
                    else "Cắt trong mặt phẳng CHƯA kể phóng đại cắt "
                    "kháng chấn trong lần tính này (combo không phải "
                    "động đất / cờ DCM đang tắt): V_Ed = V2; cắt ngoài "
                    "mặt phẳng không bao giờ phóng đại."),
                   _shear_map_line],
                  "Không có kết luận chung — xem kết luận từng mục"),
        ]})

    return sections


def wall_detail_header(full):
    """Dòng tiêu đề + nội lực cho đầu tab/PDF chi tiết."""
    _axis_y = bool(full.get("wall_axis_in") == "y")
    _sym_in = "M2" if _axis_y else "M3"
    _sym_out = "M3" if _axis_y else "M2"
    _std = str(full.get("std", "tcvn") or "tcvn")
    _title = {"tcvn": "THUYẾT MINH KIỂM TRA VÁCH — TCVN 5574:2018",
              "aci": "THUYẾT MINH KIỂM TRA VÁCH — ACI 318-19",
              "ec2": "THUYẾT MINH KIỂM TRA VÁCH — EC2 EN 1992-1-1"}.get(
                  _std, "THUYẾT MINH KIỂM TRA VÁCH — TCVN 5574:2018")
    return {
        "title": _title,
        "loads": (f"N = {_f(float(full['N']), 1)} kN, "
                  f"{_sym_in} (trong MP) = {_f(float(full['M_in']), 1)} kN·m, "
                  f"{_sym_out} (ngoài MP) = {_f(float(full['M_out']), 1)} kN·m, "
                  f"V2 = {_f(float(full['V_in']), 1)} kN, "
                  f"V3 = {_f(float(full['V_out']), 1)} kN"),
    }
