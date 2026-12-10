"""PDF tóm tắt vách — ĐÚNG 1 trang A4, 3 TIÊU CHUẨN × 2 NGÔN NGỮ
(lát B2+B3).

Bố cục bám export_summary_pdf của cột (pdf_export.py): tiêu đề,
bảng 2 cột chính (trái = các bảng thông số, phải = 3 hình: mặt cắt
có dim + vùng nén, N–Mα, M2–M3), bảng cắt full-width ở đáy, ép 1
trang bằng thang thu layout + giãn lấp đầy (tăng dần cỡ hình /
padding / khoảng cách cho tới khi khoảng trống cuối trang nhỏ).

Mọi số đọc từ dict kết quả wall_*_full đã lưu, không tính lại.
Hình mặt cắt dùng builder vẽ vách hiện có (wall_pdf_figs, kèm
FLOOR 6.0px cho thép — xem wall_pdf_figs); N–Mα / M2–M3 rẽ theo
chuẩn như tab Kết quả (wall_pdf_figs / wall_m2m3_figure).

Ngôn ngữ (B3): `lang="VN"` (mặc định, không đổi một ký tự) hoặc
`"EN"` — mọi nhãn/tiêu đề/cột bảng qua `wall_pdf_lang.T`;
SỐ LIỆU GIỐNG HỆT VN. Tiêu đề metadata theo ngôn ngữ
(VN 'KIỂM TRA KNCL VÁCH BTCT', EN 'RC WALL DESIGN REPORT').
"""

import io
import math
import os



def _fm(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return "—"
    if not math.isfinite(v):
        return "—"
    s = f"{v:.6f}".rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


def _f(x, nd=1):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return "—"
    if not math.isfinite(v):
        return "∞" if v > 0 else "—"
    return f"{v:,.{nd}f}"


def _img_from_bytes(png_bytes, w_mm, max_h=None):
    """Image giữ tỉ lệ gốc; ảnh dọc (mặt cắt xoay 90°) thu theo
    chiều cao tối đa để không phá layout 1 trang."""
    from reportlab.platypus import Image
    buf = io.BytesIO(png_bytes)
    try:
        from PIL import Image as _PIL
        pil = _PIL.open(buf)
        pw, ph = pil.size
        buf.seek(0)
        h_mm = w_mm * ph / pw if pw > 0 else w_mm
    except Exception:
        h_mm = w_mm
    if max_h is not None and h_mm > max_h:
        w_mm = w_mm * max_h / h_mm
        h_mm = max_h
    return Image(buf, width=w_mm, height=h_mm)


def _impl(full, buf, member_name, show_compression, pad, img_w, spacer,
          fill_pts=None, lang="VN"):
    """Build 1 bản PDF với tham số layout cho trước. Trả về
    (số trang, khoảng trống cuối trang theo pt, hoặc None).

    fill_pts (chỉ bản build cuối, không dùng trong vòng thử
    ladder/giãn): chiều cao spacer CỘNG THÊM giữa khối chính
    (t_main) và bảng cắt sao cho bảng cắt — nay là khối cuối trang
    sau khi ghi chú phạm vi bị bỏ — neo đúng đáy trang (lấp đầy
    1 trang). Giá trị này do caller tính từ gap ĐO ĐƯỢC của bản
    build không fill (frame còn trống bao nhiêu thì chèn bấy
    nhiêu, trừ safety) nên chính xác hơn đo wrap (wrap không tính
    spaceBefore/spaceAfter của các Paragraph). Neo dọc: mặt cắt
    CĂN TRÊN (VALIGN TOP của t_main, ngang đỉnh bảng thông tin),
    N–Mα CĂN GIỮA trong khoảng mặt cắt→M2–M3 (2 khe bằng nhau),
    M2–M3 CĂN DƯỚI (đáy khối chính, sát bảng cắt) — ghi chú
    user 2026-10-25 06:54, thay quy ước cũ "M2–M3 chảy tự nhiên".
    """
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib.colors import HexColor
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                    Image, Table, TableStyle, KeepTogether)
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from .pdf_export import _find_font, _find_font_bold
    from .wall_pdf_figs import wall_nm_alpha_png, wall_section_png
    from .wall_m2m3 import wall_m2m3_figure
    from .wall_pdf_lang import T as _TL, meta_title, section_type_name, \
        STD_NAME

    _std = str(full.get("std", "tcvn") or "tcvn")
    _std_name = STD_NAME.get(_std, "TCVN 5574:2018")
    _is_aci = _std == "aci"
    _is_ec2 = _std == "ec2"

    def _T(s):
        return _TL(s, lang)

    FN, FNB = "Helvetica", "Helvetica-Bold"
    try:
        pdfmetrics.registerFont(TTFont("DejaVu", _find_font()))
        FN = "DejaVu"
    except Exception:
        pass
    try:
        pdfmetrics.registerFont(TTFont("DejaVuB", _find_font_bold()))
        FNB = "DejaVuB"
    except Exception:
        pass

    st_title = ParagraphStyle("t", fontName=FNB, fontSize=14,
                              alignment=TA_CENTER, spaceAfter=4)
    st_sub = ParagraphStyle("sub", fontName=FN, fontSize=8,
                            alignment=TA_CENTER, spaceAfter=6,
                            textColor=HexColor("#6B7280"))
    st_cell = ParagraphStyle("c", fontName=FN, fontSize=7, leading=9)
    st_cell_b = ParagraphStyle("cb", fontName=FNB, fontSize=7, leading=9)
    st_lbl = ParagraphStyle("lbl", parent=st_cell, alignment=TA_LEFT)
    st_val = ParagraphStyle("val", parent=st_cell, alignment=TA_RIGHT)
    st_val_b = ParagraphStyle("val_b", parent=st_cell_b,
                              alignment=TA_RIGHT)
    st_sec_title = ParagraphStyle("sectitle", parent=st_cell_b,
                                  alignment=TA_LEFT)
    st_chart = ParagraphStyle("ct", parent=st_cell_b, alignment=TA_CENTER,
                              fontSize=8, spaceBefore=2, spaceAfter=2)
    st_note = ParagraphStyle("note", parent=st_cell, fontSize=7,
                             leading=9, textColor=HexColor("#6B7280"))
    st_hdr = ParagraphStyle("hdr", fontName=FNB, fontSize=7, leading=9,
                            alignment=TA_CENTER)
    st_hdr_left = ParagraphStyle("hdr_left", parent=st_hdr,
                                 alignment=TA_LEFT)

    def sec_table(title, rows):
        data = [[Paragraph(f"<b>{title}</b>", st_sec_title)]]
        for lbl, val in rows:
            vs = str(val)
            if "<b>" in vs:
                vc = vs.replace("<b>", "").replace("</b>", "")
                data.append([Paragraph(lbl, st_lbl),
                             Paragraph(vc, st_val_b)])
            else:
                data.append([Paragraph(lbl, st_lbl),
                             Paragraph(vs, st_val)])
        t = Table(data, colWidths=[55 * mm, 35 * mm], hAlign="LEFT")
        style = [
            ("SPAN", (0, 0), (1, 0)),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), pad),
            ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 2),
            ("LINEBELOW", (0, 0), (-1, 0), 0.8, HexColor("#111111")),
            ("BOTTOMPADDING", (0, 0), (-1, 0), pad + 1.0),
        ]
        for i in range(1, len(data)):
            if i % 2 == 0:
                style.append(("BACKGROUND", (0, i), (-1, i),
                              HexColor("#F2F2F2")))
        t.setStyle(TableStyle(style))
        return t

    def centered_img(png_bytes, w_mm):
        im = _img_from_bytes(png_bytes, w_mm * mm, 170 * mm)
        t = Table([[im]], colWidths=[90 * mm], hAlign="CENTER")
        t.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ]))
        return t

    winp = full["winp"]
    sec = full["sec"]
    sl = full["slend"]
    conc = sec.concrete
    steel = sec.steel
    sh = full.get("shear_in") or {}
    shp = sh.get("parts") or {}
    sho = full.get("shear_out") or {}
    shop = sho.get("parts") or {}
    ok_nm = bool(full["ok"])
    fs_txt = f"{float(full['fs']):.2f}" if math.isfinite(
        float(full["fs"])) else "∞"

    left_flow = []
    # 3 hàng "Loại vách / Chế độ thép dọc / Xoay tiết diện" đã bỏ
    # khỏi THÔNG TIN CHUNG theo ghi chú đỏ user 2026-10-25 (chỉ PDF
    # tóm tắt vách, không đụng PDF cột; ghi tiêu chuẩn vẫn còn ở
    # hàng "Tiêu chuẩn" dưới đây + tiêu đề bảng cắt).
    left_flow.append(sec_table(_T("THÔNG TIN CHUNG"), [
        (_T("Tiêu chuẩn"), _std_name),
        (_T("Cấu kiện"), (str(member_name).upper() if member_name else "—")),
    ]))
    # Thép đai (ghi chú user 2026-10-25, 02:53 — bổ sung vào
    # MỤC VẬT LIỆU, không vào bảng cắt): mác + Rsw lấy đúng từ
    # parts cắt của engine (shear_in, fallback shear_out) — chính
    # Rsw dùng tính qsw = Rsw×Asw/s, không hardcode, không suy
    # từ tên cấp. Bảng cắt KHÔNG thêm hàng Rsw/mác.
    _sw_grade = shp.get("steel_grade") or shop.get("steel_grade")
    _sw_rsw = shp.get("Rsw") if shp.get("Rsw") is not None \
        else shop.get("Rsw")
    # Tách thành 2 hàng riêng theo ghi chú user 2026-10-25
    # 07:12 (ảnh after_ca1.pdf khoanh hàng Thép đai): ghi thành
    # 2 dòng giống các vật liệu khác, không gộp "mác, Rsw" vào
    # 1 hàng nữa. Nhãn hàng cường độ theo đúng kiểu các hàng
    # thép dọc (chịu kéo Rs / chịu nén Rsc): thép đai chịu cắt
    # là Rsw. Thiếu giá trị nào thì hàng đó in "—", giữ hành vi
    # fallback cũ (không giấu cả hàng khi chỉ thiếu 1 giá trị).
    _sw_grade_txt = str(_sw_grade) if _sw_grade else "—"
    _sw_rsw_txt = f"{_fm(_sw_rsw)} MPa" \
        if _sw_rsw is not None else "—"
    if _is_aci:
        # ACI: f'c / Ec / fy / fyt / Es — không có Rsw (cắt dùng
        # fyt trực tiếp trong Vn); hàng thép đai ghi fyt.
        _fyt = shp.get("fyt") if shp.get("fyt") is not None \
            else shop.get("fyt")
        _mat_rows = [
            (_T("Cường độ bê tông, f'c"), f"{_fm(conc.fc)} MPa"),
            (_T("Mô đun đàn hồi bê tông, Ec"),
             f"{_fm(conc.Ec)} MPa"),
            (_T("Cường độ thép dọc, fy"), f"{_fm(steel.fy)} MPa"),
            (_T("Cường độ thép đai, fyt"),
             f"{_fm(_fyt)} MPa" if _fyt is not None else "—"),
            (_T("Mô đun đàn hồi thép, Es"), f"{_fm(steel.Es)} MPa"),
        ]
    elif _is_ec2:
        # EC2: fck / fcd / Ecm / fyk / fyd / fyd_sw.
        _fyd_sw = shp.get("fyd_sw") \
            if shp.get("fyd_sw") is not None \
            else shop.get("fyd_sw")
        _mat_rows = [
            (_T("Cường độ bê tông, fck"), f"{_fm(conc.fck)} MPa"),
            (_T("Cường độ tính toán, fcd"), f"{_fm(conc.fcd)} MPa"),
            (_T("Mô đun đàn hồi, Ecm"), f"{_fm(conc.Ecm)} MPa"),
            (_T("Cường độ thép dọc, fyk"), f"{_fm(steel.fyk)} MPa"),
            (_T("Cường độ tính toán, fyd"), f"{_fm(steel.fyd)} MPa"),
            (_T("Mô đun đàn hồi thép, Es"), f"{_fm(steel.Es)} MPa"),
            (_T("Cường độ thép đai, fyd"),
             f"{_fm(_fyd_sw)} MPa" if _fyd_sw is not None else "—"),
        ]
    else:
        _mat_rows = [
            (_T("Bê tông"), conc.grade.name),
            (_T("Cường độ chịu nén, R<sub>b</sub>"),
             f"{_fm(conc.Rb)} MPa"),
            (_T("Cường độ chịu kéo, R<sub>bt</sub>"),
             f"{_fm(conc.Rbt)} MPa"),
            (_T("Mô đun đàn hồi, E<sub>b</sub>"),
             f"{_fm(conc.Eb)} MPa"),
            (_T("Cốt thép dọc"), steel.grade.name),
            (_T("Cường độ chịu kéo, R<sub>s</sub>"),
             f"{_fm(steel.Rs)} MPa"),
            (_T("Cường độ chịu nén, R<sub>sc</sub>"),
             f"{_fm(steel.Rsc)} MPa"),
            (_T("Mô đun đàn hồi, E<sub>s</sub>"),
             f"{_fm(steel.Es)} MPa"),
            (_T("Thép đai"), _sw_grade_txt),
            (_T("Cường độ chịu cắt, R<sub>sw</sub>"), _sw_rsw_txt),
        ]
    left_flow.append(sec_table(_T("VẬT LIỆU"), _mat_rows))
    # Ag lấy từ sec.gross_area (lát A6: đã trừ lỗ DXF), KHÔNG
    # dùng cx×cy — cx×cy là bbox, sai với đa giác/T/C/U/DXF và
    # sai với tiết diện có lỗ. Kích thước vẫn là bbox hiệu dụng
    # sau xoay (cx × cy) như tab Chi tiết.
    _stype = str(getattr(winp, "section_type", "rect") or "rect")
    _ag = float(getattr(sec, "gross_area", 0.0) or 0.0)
    _dim_lbl = _T("Kích thước Lw × tw") if _stype == "rect" \
        else _T("Kích thước (bbox) Lw × tw")
    left_flow.append(sec_table(_T("TIẾT DIỆN"), [
        (_T("Loại tiết diện"), section_type_name(_stype, lang)),
        (_dim_lbl,
         f"{float(sec.cx):.0f} × {float(sec.cy):.0f} mm"),
        (_T("Diện tích bê tông, A<sub>g</sub>"),
         f"{_ag:,.0f} mm²"),
        # Hàng cover chỉ còn c (ghi chú user 2026-10-25 gạch bỏ
        # "(c_dọc = ...)" ở PDF tóm tắt vách; c_dọc vẫn do engine
        # tự tính và vẫn hiện ở PDF chi tiết/tab Chi tiết).
        (_T("Lớp bảo vệ cốt đai, c"),
         f"{float(winp.cover):.0f} mm"),
    ]))
    _parts = []
    from collections import Counter
    _cnt = Counter(r.dia for r in sec.rebars)
    for d in sorted(_cnt, reverse=True):
        _parts.append(f"{_cnt[d]}-d{d:.0f}")
    left_flow.append(sec_table(_T("BỐ TRÍ CỐT THÉP DỌC"), [
        (_T("Số lượng thép"), " + ".join(_parts)),
        (_T("Diện tích thép, A<sub>s</sub>"),
         f"{float(sec.steel_area):,.0f} mm²"),
        (_T("Hàm lượng thép dọc, μ"),
         f"{float(sec.reinforcement_ratio) * 100:.2f}%"),
    ]))
    left_flow.append(sec_table(_T("NỘI LỰC KIỂM TRA"), [
        (_T("Lực dọc tính toán, N"), f"{float(full['N']):.1f} kN"),
        (_T("Mô men ban đầu, M2, M3"),
         f"{float(full['M_out']):.1f} / {float(full['M_in']):.1f} kN·m"),
        # Hàng "Lực cắt, V2, V3" đã xóa theo ghi chú user 2026-10-25
        # 06:52 (gạch đỏ ảnh after_vach.pdf): lực cắt đã có đầy đủ
        # ở bảng kiểm tra chịu cắt phía dưới (kèm phóng đại DCM),
        # hàng trên là trùng lặp. Chỉ xóa ở PDF tóm tắt vách này;
        # hàng lực cắt trong bảng cắt phía dưới giữ nguyên.
    ]))
    # Độ mảnh & bậc 2 theo từng chuẩn (lát B2 — trước đây luôn
    # ghi kiểu TCVN: giới hạn λ 120 §10.2.2 + η). Các khóa
    # Lx/Ly/ψ/L0/λ/Ncr/factor có mặt ở cả 3 dict slend; λlim chỉ
    # EC2 có (TCVN/ACI = None).
    _lam_in = float(sl.get("lambda_in", 0) or 0)
    _lam_out = float(sl.get("lambda_out", 0) or 0)
    _sl_rows = [
        (_T("Chiều cao Lx, Ly"),
         f"{float(sl.get('Lx_m', 0)):.2f} / "
         f"{float(sl.get('Ly_m', 0)):.2f} m"),
        (_T("Hệ số ψx, ψy"),
         f"{float(sl.get('psi_x', 0)):.2f} / "
         f"{float(sl.get('psi_y', 0)):.2f}"),
        (_T("Chiều dài tính toán, L0x, L0y"),
         f"{float(sl.get('l0_in', 0)) / 1000.0:.2f} / "
         f"{float(sl.get('l0_out', 0)) / 1000.0:.2f} m"),
    ]
    if _is_aci:
        # ACI §6.6.4: không có giới hạn λ cứng — phóng đại luôn
        # áp dụng như code cột (xem thẻ chi tiết mục 3).
        _sl_rows += [
            (_T("Độ mảnh, λx, λy"),
             f"{_lam_in:.2f} / {_lam_out:.2f}"),
            (_T("Hệ số phóng đại, δns"),
             f"{float(sl.get('factor_in', 1)):.3f} / "
             f"{float(sl.get('factor_out', 1)):.3f}"),
        ]
    elif _is_ec2:
        _ll_in = sl.get("lambda_lim_in")
        _ll_out = sl.get("lambda_lim_out")
        _ll_txt = (f"{float(_ll_in):.1f} / {float(_ll_out):.1f}"
                   if _ll_in is not None and _ll_out is not None
                   else "—")
        _sl_rows += [
            (_T("Độ mảnh, λx, λy"),
             f"{_lam_in:.2f} / {_lam_out:.2f}"),
            (_T("Giới hạn độ mảnh, λlim"), _ll_txt),
            (_T("Hệ số bậc 2"),
             f"{float(sl.get('factor_in', 1)):.3f} / "
             f"{float(sl.get('factor_out', 1)):.3f}"),
        ]
    else:
        _sl_rows += [
            (_T("Độ mảnh, λx, λy (giới hạn 120 — §10.2.2)"),
             f"{_lam_in:.2f} / {_lam_out:.2f}"),
            (_T("Kết luận độ mảnh (§10.2.2)"),
             (_T("ĐẠT — λx, λy ≤ 120")
              if _lam_in <= 120.0 and _lam_out <= 120.0
              else _T("KHÔNG ĐẠT — có λ > 120"))),
        ]
    _sl_rows += [
        (_T("Độ lệch tâm ban đầu, e0x, e0y"),
         f"{float(full['e0_in']):.1f} / "
         f"{float(full['e0_out']):.1f} mm"),
        (_T("Lực tới hạn Euler, Ncr,x, Ncr,y"),
         f"{float(sl.get('Ncr_in', 0)):,.0f} / "
         f"{float(sl.get('Ncr_out', 0)):,.0f} kN"),
    ]
    if not _is_aci and not _is_ec2:
        _sl_rows.append(
            (_T("Hệ số uốn dọc, ηx, ηy"),
             f"{float(sl.get('factor_in', 1)):.3f} / "
             f"{float(sl.get('factor_out', 1)):.3f}"))
    left_flow.append(sec_table(
        _T("CHIỀU DÀI TÍNH TOÁN & HIỆU ỨNG UỐN DỌC"), _sl_rows))
    _ok_txt = f"<b>{_T('ĐẠT' if ok_nm else 'KHÔNG ĐẠT')}</b>"
    res_rows = [
        (_T("Mô men sau uốn dọc, M2*, M3*"),
         f"{float(full['M_out_d']):.1f} / "
         f"{float(full['M_in_d']):.1f} kN·m"),
        (_T("Mô men tổng, Mα") + f" (α = {float(full['alpha_deg']):.1f}°)",
         f"{float(full['Malpha']):.1f} kN·m"),
        (_T("Lực dọc giới hạn, BN"),
         f"{float(full['BN']):.1f} kN"),
        (_T("Mô men giới hạn tại N, Mα,u"),
         f"{float(full['M_capacity']):.1f} kN·m"),
        (_T("Tỉ số sử dụng, D/C (FS)"),
         f"{float(full['dc']):.3f} ({fs_txt})"),
        (_T("Kết luận N–M"), _ok_txt),
    ]
    left_flow.append(sec_table(_T("KẾT QUẢ KIỂM TRA KHẢ NĂNG CHỊU LỰC"),
                               res_rows))

    # Cột phải — neo dọc theo ghi chú user 2026-10-25 06:54:
    # mặt cắt CĂN TRÊN, M2–M3 ĐẨY XUỐNG CĂN DƯỚI (đáy khối chính,
    # sát phía trên bảng cắt), N–Mα (P–M) CĂN GIỮA trong khoảng
    # giữa mặt cắt và M2–M3. Trước đây M2–M3 chỉ "chảy tự nhiên"
    # với 2 spacer đều, để lại ~58pt trống dưới nó (đo PyMuPDF
    # ca VACH/ca1 trước sửa: M2–M3 y1 ≈ 563, bảng cắt y ≈ 622).
    # Cách tính: chiều cao cột trái = tổng wrap các sec_table;
    # chiều cao nội dung phải = tổng wrap các phần tử phải.
    # Phần dư E = trái − phải (>0 khi cột trái cao hơn). Đặt 2
    # khe bằng nhau E/2 trước và sau N–Mα → N–Mα nằm chính giữa
    # khoảng mặt cắt→M2–M3, và tổng phải ≈ trái → đáy M2–M3
    # trùng đáy cột trái (căn dưới). Trừ safety 1pt để tổng phải
    # không vượt trái do sai số wrap; nếu E ≤ 0 (cột phải đã
    # cao hơn, M2–M3 vốn đã ở đáy) hoặc thiếu M2–M3 thì giữ
    # spacer cũ. Chiều cao t_main không tăng do neo này (hoặc
    # tăng không đáng kể và được vòng fill bảng cắt hấp thụ),
    # bảng cắt vẫn neo đáy, vẫn 1 trang.
    # KHÔNG còn dòng kết luận dưới biểu đồ N–Mα (ghi chú user
    # 2026-10-25 gạch bỏ): kết luận N–M vẫn ở bảng KẾT QUẢ
    # bên trái (hàng "Kết luận N–M").
    # KHÔNG còn caption diễn giải dưới biểu đồ M2–M3 (ghi chú
    # user 2026-10-25 gạch bỏ cùng với dòng kết luận N–Mα):
    # biểu đồ M2–M3 vẫn giữ nguyên, chỉ là lát cắt tại N = BN
    # của cùng khả năng N–M.
    try:
        _sec_el = centered_img(wall_section_png(
            full, show_compression=show_compression), img_w)
    except Exception as ex:
        _sec_el = Paragraph(f"(Không vẽ được mặt cắt: {ex})", st_cell)
    _nm_title = Paragraph(
        f"<b>{_T('Biểu đồ tương tác N–Mα')}</b> "
        f"(α = {float(full['alpha_deg']):.1f}°)", st_chart)
    try:
        _nm_el = centered_img(wall_nm_alpha_png(full), img_w)
    except Exception as ex:
        _nm_el = Paragraph(f"(Không vẽ được N–Mα: {ex})", st_cell)
    _m2_title = None
    _m2_el = None
    if full.get("m2m3") is not None:
        # Quyết user 2026-10-25 08:06: caption PDF tóm tắt vách CÓ LẠI
        # "(N = …)" (khôi phục đúng format trước 39dc9a0) — CHỈ caption
        # này; tiêu đề trong axes vẫn rỗng (việc B), caption cột và
        # PDF chi tiết vách không dùng builder này nên không lan sang.
        # N_level = BN (wall_engine: _n_level = r["BN"]), khớp chip N
        # xanh ở GUI (ca user: BN = 8264.8 kN).
        _m2_title = Paragraph(
            f"<b>{_T('Mặt cắt M2–M3')}</b> "
            f"(N = {float(full['m2m3']['N_level']):,.0f} kN)",
            st_chart)
        try:
            _m2_el = centered_img(wall_m2m3_figure(full), img_w)
        except Exception as ex:
            _m2_el = Paragraph(f"(Không vẽ được M2–M3: {ex})", st_cell)

    def _wrap_h(el):
        try:
            return float(el.wrap(90 * mm, 10000)[1])
        except Exception:
            return 0.0

    right_flow = [_sec_el]
    if _m2_el is not None:
        _left_h = sum(_wrap_h(t) for t in left_flow)
        _right_h = (_wrap_h(_sec_el) + _wrap_h(_nm_title)
                    + _wrap_h(_nm_el) + _wrap_h(_m2_title)
                    + _wrap_h(_m2_el))
        _extra = _left_h - _right_h
        if _extra > 1.0:
            _gap = max((_extra - 1.0) / 2.0, 0.0)
            right_flow.append(Spacer(1, _gap))
            right_flow.append(_nm_title)
            right_flow.append(_nm_el)
            right_flow.append(Spacer(1, _gap))
            right_flow.append(_m2_title)
            right_flow.append(_m2_el)
        else:
            right_flow.append(Spacer(1, spacer))
            right_flow.append(_nm_title)
            right_flow.append(_nm_el)
            right_flow.append(Spacer(1, spacer))
            right_flow.append(_m2_title)
            right_flow.append(_m2_el)
    else:
        right_flow.append(Spacer(1, spacer))
        right_flow.append(_nm_title)
        right_flow.append(_nm_el)

    t_main = Table([[left_flow, right_flow]],
                   colWidths=[90 * mm, 90 * mm], hAlign="CENTER")
    t_main.setStyle(TableStyle([
        ("VALIGN", (0, 0), (0, 0), "TOP"),
        ("VALIGN", (1, 0), (1, 0), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))

    story = []
    story.append(Paragraph(
        _T("KIỂM TRA KHẢ NĂNG CHỊU LỰC VÁCH BÊ TÔNG CỐT THÉP"), st_title))
    # Dòng phụ "(TCVN 5574:2018 — vách chữ nhật đặc, GĐ1)" đã bỏ
    # theo ghi chú user 2026-10-25 (thừa vì đã có ghi tiêu chuẩn
    # bên dưới: hàng "Tiêu chuẩn" + tiêu đề bảng cắt); các ghi
    # tiêu chuẩn còn lại giữ nguyên.
    story.append(t_main)
    # Bảng cắt full-width, 3 cột (ghi chú user 2026-10-25: "check 2
    # cột trong và ngoài riêng"): [Hạng mục | Trong MP | Ngoài MP]
    # thay cho 2 cột với các hàng trong/ngoài xếp chồng dọc. Chỉ
    # đổi trình bày — mọi số lấy từ cùng dict sh/shp (trong) và
    # sho/shop (ngoài). Cột ngoài MP nay hiện đủ giá trị thép
    # (thép ngang mặc định 2 nhánh — quyết user 2026-10-25),
    # không còn "—" ở các hàng thép/Asw/qsw/φn/Qsw/[Q]2. Tóm tắt
    # chỉ hiện giá trị; công thức → thay số → kết luận riêng ở
    # PDF chi tiết.
    st_cell_c = ParagraphStyle("cc", parent=st_cell,
                               alignment=TA_CENTER)
    st_cell_bc = ParagraphStyle("ccb", parent=st_cell_b,
                                alignment=TA_CENTER)
    st_lbl_note = ParagraphStyle("lblnote", parent=st_cell,
                                 fontSize=6, leading=7.5,
                                 textColor=HexColor("#555555"))
    sw_data = [[Paragraph(f"<b>{_T('KIỂM TRA KHẢ NĂNG CHỊU CẮT')}</b>",
                          st_hdr_left),
                Paragraph(f"<b>{_T('Trong mặt phẳng')}</b>", st_hdr),
                Paragraph(f"<b>{_T('Ngoài mặt phẳng')}</b>", st_hdr)]]
    _in_ok = sh.get("V_cap") is not None
    _out_ok = sho.get("V_cap") is not None
    _dc_sh = sh.get("dc") if _in_ok else None
    _dc_sh_txt = (f"{_dc_sh:.3f}" if _dc_sh is not None
                  and math.isfinite(float(_dc_sh)) else "∞")
    _dc_sho = sho.get("dc") if _out_ok else None
    _dc_sho_txt = (f"{_dc_sho:.3f}" if _dc_sho is not None
                   and math.isfinite(float(_dc_sho)) else "∞")
    # Hậu tố phóng đại kháng chấn bên cạnh V_d trong MP (lát B2:
    # TCVN giữ hậu tố đã chốt 2026-10-25; ACI special ghi Ve;
    # EC2 DCM ghi 1.5 VEd — đều lấy từ cờ của engine, không so
    # V_d với V_raw). Ngoài MP không phóng đại (cả 3 chuẩn).
    _seis_factor = sh.get("seismic_factor")
    if _seis_factor is None:
        _seis_factor = shp.get("seismic_factor")
    _seis_in = bool(sh.get("seismic_applied")
                    or shp.get("seismic_applied")
                    or (_seis_factor is not None
                        and float(_seis_factor) == 1.5))
    if _is_aci:
        _sfx_in = (" (Ve, §18.10.3.1)"
                   if shp.get("special") else "")
    elif _is_ec2:
        _sfx_in = (" (1.5 VEd, EN 1998-1 §5.4.2.4(7))"
                   if _seis_in else "")
    else:
        _sfx_in = (" (1.5 Ved, TCVN 9386-1:2025 §5.4.2.4(7))"
                   if _seis_in else "")
    if _in_ok:
        _v_in_val = float(sh.get('V_d', full['V_in']))
        _v_in = f"{_v_in_val:.1f} kN{_sfx_in}"
    else:
        _v_in = _T("— (chưa tính được)")
    _v_out = (f"{float(full['V_out']):.1f} kN "
              f"{_T('(không phóng đại)')}"
              if _out_ok else _T("— (chưa tính được)"))
    _dash = "—"
    # Thép bố trí ở PDF TÓM TẮT VÁCH: KHÔNG kèm cấp thép trong
    # ngoặc (ghi chú user 2026-10-25 06:54 "xoá (CB400) ở bảng"):
    # mác thép đai nay đã có ở hàng "Thép đai" trong mục VẬT LIỆU
    # phía trên, để lại ở bảng cắt là trùng lặp. Chỉ strip ở tầng
    # PDF này (dùng sw_txt trần, không hardcode tên cấp — cấp nào
    # cũng strip ngoặc); tab Kết quả (wall_mixin.py:596) và thẻ
    # chi tiết tự dựng chuỗi riêng nên không đổi, engine không đổi.
    # Cột ngoài MP nay có thép thật nên không còn "—".
    _sw_in = _dash if not _in_ok else shp.get("sw_txt", "—")
    _sw_out = _dash if not _out_ok else shop.get("sw_txt", "—")
    # Mỗi hàng: (nhãn, trong MP, ngoài MP, in đậm 2 ô giá trị?).
    _dc_row = lambda _dctxt, _ok, _has: (
        f"{_dctxt} — {_T('ĐẠT' if _ok else 'KHÔNG ĐẠT')}"
        if _has else _dash)
    if _is_aci:
        # ACI §11.5.4/§18.10.4 trong MP (Vn = Vn,c + Vn,s, cap
        # 0,66, φVn), §11.5.5→§22.5 ngoài MP (Vc + Vs, φVn).
        # Hàng Vn danh nghĩa / giới hạn chỉ có trong MP.
        sw_rows = [
            (_T("Thép ngang bố trí"), _sw_in, _sw_out, False),
            (_T("Lực cắt tính toán, V_d"), _v_in, _v_out, False),
            (_T("Kích thước tiết diện, b × d"),
             (f"{shp.get('b', 0):.0f} × {shp.get('h0', 0):.0f} mm"
              if _in_ok else _dash),
             (f"{shop.get('b', 0):.0f} × {shop.get('h0', 0):.0f} mm"
              if _out_ok else _dash),
             False),
            ("A<sub>sw</sub>",
             (f"{shp.get('Asw', 0):,.0f} mm²" if _in_ok else _dash),
             (f"{shop.get('Asw', 0):,.0f} mm²" if _out_ok else _dash),
             False),
            (_T("Khả năng chịu cắt của bê tông"),
             (f"{shp.get('Vn_conc', 0):,.1f} kN" if _in_ok else _dash),
             (f"{shop.get('Vc', 0):,.1f} kN" if _out_ok else _dash),
             False),
            (_T("Khả năng chịu cắt của thép"),
             (f"{shp.get('Vn_steel', 0):,.1f} kN" if _in_ok else _dash),
             (f"{shop.get('Vs', 0):,.1f} kN" if _out_ok else _dash),
             False),
            (_T("Khả năng chịu cắt danh nghĩa, Vn"),
             (f"{shp.get('Vn', 0):,.1f} kN" if _in_ok else _dash),
             _dash, False),
            (_T("Giới hạn Vn, Vn,max"),
             (f"{shp.get('Vn_cap', 0):,.1f} kN" if _in_ok else _dash),
             _dash, False),
            (_T("Khả năng chịu cắt, φVn"),
             (f"{float(sh['V_cap']):,.1f} kN" if _in_ok
              else _T("— (chưa tính được)")),
             (f"{float(sho['V_cap']):,.1f} kN" if _out_ok
              else _T("— (chưa tính được)")),
             False),
            (_T("Tỉ số sử dụng, D/C"),
             _dc_row(_dc_sh_txt, sh.get("ok"), _in_ok),
             _dc_row(_dc_sho_txt, sho.get("ok"), _out_ok), True),
        ]
    elif _is_ec2:
        # EC2 §6.2: VRd,c / VRd,s / VRd,max / VRd — cùng hàng
        # cả 2 phương (chỉ khác hình học b × d).
        sw_rows = [
            (_T("Thép ngang bố trí"), _sw_in, _sw_out, False),
            (_T("Lực cắt tính toán, V_Ed"), _v_in, _v_out, False),
            (_T("Kích thước tiết diện, b × d"),
             (f"{shp.get('b', 0):.0f} × {shp.get('h0', 0):.0f} mm"
              if _in_ok else _dash),
             (f"{shop.get('b', 0):.0f} × {shop.get('h0', 0):.0f} mm"
              if _out_ok else _dash),
             False),
            ("A<sub>sw</sub>",
             (f"{shp.get('Asw', 0):,.0f} mm²" if _in_ok else _dash),
             (f"{shop.get('Asw', 0):,.0f} mm²" if _out_ok else _dash),
             False),
            (_T("Khả năng chịu cắt của bê tông, V_Rd,c"),
             (f"{shp.get('VRd_c', 0):,.1f} kN" if _in_ok else _dash),
             (f"{shop.get('VRd_c', 0):,.1f} kN" if _out_ok else _dash),
             False),
            (_T("Khả năng chịu cắt của thép, V_Rd,s"),
             (f"{shp.get('VRd_s', 0):,.1f} kN" if _in_ok else _dash),
             (f"{shop.get('VRd_s', 0):,.1f} kN" if _out_ok else _dash),
             False),
            (_T("Giới hạn nén xiên, V_Rd,max"),
             (f"{shp.get('VRd_max', 0):,.1f} kN" if _in_ok else _dash),
             (f"{shop.get('VRd_max', 0):,.1f} kN" if _out_ok else _dash),
             False),
            (_T("Khả năng chịu cắt, V_Rd"),
             (f"{float(sh['V_cap']):,.1f} kN" if _in_ok
              else _T("— (chưa tính được)")),
             (f"{float(sho['V_cap']):,.1f} kN" if _out_ok
              else _T("— (chưa tính được)")),
             False),
            (_T("Tỉ số sử dụng, D/C"),
             _dc_row(_dc_sh_txt, sh.get("ok"), _in_ok),
             _dc_row(_dc_sho_txt, sho.get("ok"), _out_ok), True),
        ]
    else:
        sw_rows = [
            (_T("Thép ngang bố trí"), _sw_in, _sw_out, False),
            ([Paragraph(_T("Lực cắt tính toán, V2 / V3"), st_lbl)],
             _v_in, _v_out, False),
            (_T("Kích thước tiết diện, b × h<sub>0</sub>"),
             (f"{shp.get('b', 0):.0f} × {shp.get('h0', 0):.0f} mm"
              if _in_ok else _dash),
             (f"{shop.get('b', 0):.0f} × {shop.get('h0', 0):.0f} mm"
              if _out_ok else _dash),
             False),
            ("A<sub>sw</sub>",
             (f"{shp.get('Asw', 0):,.0f} mm²" if _in_ok else _dash),
             (f"{shop.get('Asw', 0):,.0f} mm²" if _out_ok else _dash),
             False),
            (_T("q<sub>sw</sub> được kể"),
             (f"{shp.get('qsw', 0):.1f} N/mm" if _in_ok else _dash),
             (f"{shop.get('qsw', 0):.1f} N/mm" if _out_ok else _dash),
             False),
            (_T("Hệ số φ<sub>n</sub> (§8.1.3.3.2)"),
             (f"{shp.get('phi_n', 0):.3f}" if _in_ok else _dash),
             (f"{shop.get('phi_n', 0):.3f}" if _out_ok else _dash),
             False),
            (_T("[Q]<sub>1</sub> (dải nén xiên, (88))"),
             (f"{shp.get('Qcap1', 0):,.1f} kN" if _in_ok else _dash),
             (f"{shop.get('Qcap1', 0):,.1f} kN" if _out_ok else _dash),
             False),
            (_T("Q<sub>b</sub> (vết nứt xiên)"),
             (f"{shp.get('Qb', 0):,.1f} kN" if _in_ok else _dash),
             (f"{shop.get('Qb', 0):,.1f} kN" if _out_ok else _dash),
             False),
            (_T("Q<sub>sw</sub> (vết nứt xiên)"),
             (f"{shp.get('Qsw', 0):,.1f} kN" if _in_ok else _dash),
             (f"{shop.get('Qsw', 0):,.1f} kN" if _out_ok else _dash),
             False),
            (_T("[Q]<sub>2</sub> (vết nứt xiên)"),
             (f"{shp.get('Qcap2', 0):,.1f} kN" if _in_ok else _dash),
             (f"{shop.get('Qcap2', 0):,.1f} kN" if _out_ok else _dash),
             False),
            (_T("Khả năng chịu cắt, V<sub>cap</sub>"),
             (f"{float(sh['V_cap']):,.1f} kN" if _in_ok
              else _T("— (chưa tính được)")),
             (f"{float(sho['V_cap']):,.1f} kN" if _out_ok
              else _T("— (chưa tính được)")),
             False),
            (_T("Tỉ số sử dụng, D/C"),
             _dc_row(_dc_sh_txt, sh.get("ok"), _in_ok),
             _dc_row(_dc_sho_txt, sho.get("ok"), _out_ok), True),
        ]
    for _lab, _bi, _bo, _bold in sw_rows:
        _cell_lab = _lab if isinstance(_lab, list) \
            else Paragraph(_lab, st_lbl)
        _sty = st_cell_bc if _bold else st_cell_c
        sw_data.append([_cell_lab, Paragraph(_bi, _sty),
                        Paragraph(_bo, _sty)])
    # Hàng Q1 (lát B2): phương nào chưa tính được (V_cap = None,
    # vd cắt ngoài MP lõi C/U) thì ghi rõ lý do từ note của
    # engine thay vì để "—" trơ trọi — cùng câu footer Q1 của
    # tab Kết quả (B1). Ghi chú thân (lý do chi tiết) giữ tiếng
    # Việt cả 2 ngôn ngữ (văn bản engine), chỉ tiền tố Q1 dịch.
    _pend_notes = []
    for _sh in (sh, sho):
        _sh = _sh or {}
        if _sh.get("V_cap") is None and _sh.get("note"):
            _pend_notes.append(str(_sh["note"]))
    if _pend_notes:
        if lang == "EN":
            _q1_prefix = ("Q1 — kept NOT CHECKED permanently "
                          "(user decision 2026-12-08), no assumed "
                          "model: ")
        else:
            _q1_prefix = ("Q1 — giữ CHƯA KIỂM vĩnh viễn "
                          "(user chốt 2026-12-08), không giả định "
                          "mô hình: ")
        sw_data.append([Paragraph(
            _q1_prefix + " ".join(_pend_notes), st_lbl_note),
            "", ""])
        _q1_row = len(sw_data) - 1
    else:
        _q1_row = None
    # Độ rộng cột bảng cắt: nới cột Trong MP 56 → 68 mm để
    # hậu tố dài "(1.5 Ved, TCVN 9386-1:2025 §5.4.2.4(7))"
    # nằm gọn 1 dòng ở cỡ 7pt (đo DejaVu: "1200.0 kN …" =
    # 184.8pt < 190.8pt khả dụng ở cột 68 mm); thu nhãn
    # 68 → 60 mm (nhãn dài nhất ~109pt, vẫn thừa) và cột
    # Ngoài MP 56 → 52 mm (giá trị dài nhất "(không phóng
    # đại)" ~89pt, vẫn thừa). Tổng vẫn 180 mm nên mép trái
    # bảng cắt giữ nguyên 42.5pt, thẳng với bảng trên.
    t_sw = Table(sw_data, colWidths=[60 * mm, 68 * mm, 52 * mm],
                 hAlign="CENTER")
    sw_style = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), pad),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, HexColor("#111111")),
        ("BOTTOMPADDING", (0, 0), (-1, 0), pad + 1.0),
    ]
    for i in range(1, len(sw_data)):
        if i % 2 == 0:
            sw_style.append(("BACKGROUND", (0, i), (-1, i),
                             HexColor("#F2F2F2")))
    # Hàng Q1 (nếu có): tràn 3 cột để ghi chú dài đọc được.
    if _q1_row is not None:
        sw_style.append(("SPAN", (0, _q1_row), (-1, _q1_row)))
        sw_style.append(("VALIGN", (0, _q1_row), (-1, _q1_row),
                         "TOP"))
    # BUG đã sửa (ghi chú user 2026-10-25: bảng cắt mất căn lề +
    # không có dải màu): sw_style đã định nghĩa sẵn nhưng CHƯA
    # BAO GIỜ được áp dụng (thiếu setStyle) nên ReportLab dùng
    # padding mặc định 6pt → text bảng cắt x0 = 48.5pt thay vì
    # 42.5pt như bảng trên, và không có BACKGROUND xen kẽ.
    # Áp đúng style này: LEFTPADDING 0 đưa mép trái về 42.5pt,
    # BACKGROUND #F2F2F2 đúng nhịp bảng thông tin phía trên.
    t_sw.setStyle(TableStyle(sw_style))
    # Spacer giữa khối chính và bảng cắt: mặc định 4pt; ở bản
    # build cuối (fill_pts) cộng thêm đúng khoảng trống đo được
    # để bảng cắt — khối cuối trang — neo đáy trang.
    if fill_pts is not None:
        story.append(Spacer(1, 4 + max(float(fill_pts), 0.0)))
    else:
        story.append(Spacer(1, 4))
    story.append(KeepTogether(t_sw))
    # Ghi chú phạm vi cuối trang đã BỎ HẲN theo ghi chú user
    # 2026-10-25 (02:11, chốt ngược suy luận giữ lại trước đó):
    # bảng cắt nay là khối cuối trang. Chỉ bỏ ở PDF tóm tắt vách
    # này; ghi chú phạm vi ở nơi khác (tab Chi tiết/PDF chi tiết)
    # giữ nguyên.

    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm,
                            rightMargin=15 * mm, topMargin=10 * mm,
                            bottomMargin=10 * mm,
                            title=meta_title(lang))
    doc.build(story)
    pages = getattr(doc, "page", 1)
    gap = None
    if pages == 1:
        try:
            # Khoảng trống KHẢ DỤNG thật: _y là vị trí chèn hiện
            # tại, _y1p = đáy khung + bottomPadding (6pt mặc định
            # của Frame) — đo _y − _y1 (không trừ padding) sẽ
            # phóng đại khoảng trống 6pt và spacer fill theo đó
            # sẽ tràn sang trang 2 (đã dính: gap báo 7,13pt nhưng
            # fill 2pt cũng tràn vì khả dụng thật chỉ 1,13pt).
            gap = doc.frame._y - doc.frame._y1p
        except Exception:
            gap = None
    return pages, gap


def _try_impl(full, member_name, show_compression, params,
              fill_pts=None, lang="VN"):
    """Build thử 1 tham số layout. ReportLab raise LayoutError khi
    bảng chính cao hơn cả khung trang (không tách được) — đó cũng
    chỉ là "tham số này không cho 1 trang", không phải lỗi chết:
    trả về pages=999 để thang thu tiếp tục thu hẹp."""
    buf = io.BytesIO()
    try:
        pages, gap = _impl(full, buf, member_name, show_compression,
                           *params, fill_pts=fill_pts, lang=lang)
        return pages, gap, buf.getvalue(), None
    except Exception as ex:
        return 999, None, None, ex


def export_wall_summary_pdf(full, filepath: str, member_name: str = None,
                            show_compression: bool = True,
                            lang: str = "VN"):
    """Xuất PDF tóm tắt vách — LUÔN đúng 1 trang A4 (ép + giãn).

    lang: "VN" (mặc định) hoặc "EN" — nhãn/tiêu đề/cột bảng dịch
    sang EN, số liệu giống hệt VN (lát B3)."""
    # Thang thu layout: thử từ vừa tới chặt, lấy bản đầu tiên 1 trang.
    ladder = [(2.0, 66.0, 2.0), (1.2, 62.0, 1.5),
              (0.8, 58.0, 1.0), (0.6, 54.0, 1.0),
              # Mức sâu cho ca mặt cắt dọc (xoay 90°): ảnh mặt cắt
              # portrait chiếm chiều cao lớn nên phải thu hình thêm.
              (0.6, 50.0, 1.0), (0.5, 46.0, 1.0),
              # Nấc sâu thêm cho 4 hàng cắt ngoài MP (lát 4 — phần 4):
              # ca xoay 90° + 4 hàng vượt 1 trang ở nấc 46 mm, vừa ở
              # 42 mm (gap ~39 pt); vòng giãn phía dưới sẽ nở lại
              # hình/padding trong khi vẫn giữ 1 trang.
              (0.5, 42.0, 1.0),
              # Nấc sâu hơn cho phần 2/7 (thêm 1 hàng kết luận độ
              # mảnh + 2 chú thích kết luận dưới biểu đồ N–Mα và
              # M2–M3): ca xoay 90° vượt 1 trang ở nấc 42 mm, phải
              # thu hình thêm mới vừa; các ca đã vừa ở nấc trên
              # không bị ảnh hưởng vì thang dừng ở nấc vừa đầu
              # tiên, vòng giãn sau đó nở lại trong khi giữ 1 trang.
              (0.5, 38.0, 1.0), (0.5, 34.0, 1.0),
              (0.4, 30.0, 1.0)]
    best = None
    best_params = None
    best_gap = None
    last_err = None
    for params in ladder:
        pages, gap, data, err = _try_impl(
            full, member_name, show_compression, params, lang=lang)
        if err is not None:
            last_err = err
            continue
        if pages <= 1:
            best = data
            best_params = params
            best_gap = gap
            break
        best = data
        best_params = params
        best_gap = gap
    if best_params is None:
        raise RuntimeError(
            "Không dựng được PDF tóm tắt vách (mọi mức layout đều "
            f"không vừa 1 trang): {last_err}")
    # Giãn lấp đầy: tăng dần cỡ hình/padding/spacer trong khi vẫn
    # 1 trang và khoảng trống cuối trang còn lớn. Bước pad phải nhỏ
    # (0.05): đo thực tế gap giảm ~5.4pt mỗi 0.05 pad; bước 0.3 làm
    # bản giãn nhảy vọt sang 2 trang và vòng giãn dừng sớm ở gap
    # ~37pt trong khi vẫn còn dư địa tới ~10pt.
    pad, img_w, spacer = best_params
    gap = best_gap
    for _ in range(30):
        if gap is None or gap <= 12.0:
            break
        if img_w >= 82.0 and pad >= 3.0 and spacer >= 8.0:
            break
        nparams = (min(3.0, pad + 0.05), min(82.0, img_w + 1.0),
                   min(8.0, spacer + 0.5))
        pages, ngap, data, err = _try_impl(
            full, member_name, show_compression, nparams, lang=lang)
        if err is not None or pages != 1:
            break
        if ngap is not None and gap is not None and ngap >= gap:
            break
        best = data
        pad, img_w, spacer = nparams
        gap = ngap
    # Bản build cuối: neo bảng cắt (khối cuối trang) xuống đáy bằng
    # spacer tính toán từ gap ĐO ĐƯỢC của bản best (gap còn trống
    # bao nhiêu thì chèn bấy nhiêu, trừ safety 2pt) — chỉ nhận khi
    # vẫn đúng 1 trang, ngược lại giữ bản best không fill.
    _fill_pts = max(gap - 2.0, 0.0) if gap is not None else None
    _fpages, _fgap, _fdata, _ferr = _try_impl(
        full, member_name, show_compression, (pad, img_w, spacer),
        fill_pts=_fill_pts, lang=lang)
    if _ferr is None and _fpages == 1:
        best = _fdata
    if hasattr(filepath, "write"):
        filepath.write(best)
    else:
        with open(filepath, "wb") as fh:
            fh.write(best)
    return filepath
