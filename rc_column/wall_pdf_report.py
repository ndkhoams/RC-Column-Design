"""PDF thuyết minh chi tiết vách TCVN (cards) — CÙNG nội dung và số
với tab Chi tiết app, vì cùng đọc từ
rc_column.wall_detail.build_wall_detail_sections(full) (dict kết
quả đã tính 1 lần). Chỉ khác vật chứa: ReportLab thay cho Tk.

Bố cục bám pdf_report_cards.py của cột: tiêu đề, header mục có chấm
màu + căn cứ điều khoản góc phải (qua _sec_head), cards 2 cột (_two),
card full-width, box D/C, ảnh mặt cắt + N–Mα + M2–M3.
"""

import io
import math
from xml.sax.saxutils import escape as _esc

from .wall_detail import build_wall_detail_sections, wall_detail_header
from .wall_pdf_figs import wall_nm_alpha_png, wall_section_png
from .wall_m2m3 import wall_m2m3_figure


def _img_from_bytes(png_bytes, w_mm, max_h=None):
    """Image giữ tỉ lệ gốc; nếu ảnh dọc (vd mặt cắt xoay 90°) cao
    vượt max_h_mm thì thu nhỏ theo chiều cao để không vượt trang."""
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


def _full_card(P, st, card):
    """Card chiếm trọn chiều ngang (ghi chú / kết luận)."""
    from reportlab.platypus import Table, TableStyle
    from reportlab.lib.colors import HexColor
    from reportlab.lib.units import mm
    rows = []
    if card.get("title"):
        rows.append([P(f"<b>{_esc(card['title'])}</b>",
                       st["card_title"])])
    if card.get("ref"):
        rows.append([P(_esc(card["ref"]), st["card_ref"])])
    for ln in card.get("lines", []):
        rows.append([P(_esc(ln), st["formula"])])
    if card.get("result"):
        rows.append([P(f"<b>{_esc(card['result'])}</b>",
                       st["result"])])
    if not rows:
        rows.append([P("", st["formula"])])
    t = Table(rows)
    sty = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]
    if len(rows) > 1:
        sty += [
            ("BACKGROUND", (0, 1), (-1, -1), HexColor("#F9FAFB")),
            ("LINEBEFORE", (0, 1), (0, -1), 2, HexColor("#D1D5DB")),
            ("LEFTPADDING", (0, 1), (-1, -1), 10),
        ]
    t.setStyle(TableStyle(sty))
    return t


def export_wall_pdf_cards(full, filepath: str, member_name: str = None,
                          show_compression: bool = True,
                          lang: str = "VN"):
    """Xuất PDF thuyết minh chi tiết vách từ dict kết quả đã lưu.

    lang: "VN" (mặc định) hoặc "EN" (lát B3) — khung (tiêu đề,
    phụ đề theo chuẩn/loại tiết diện, caption hình, box D/C,
    ghi chú phạm vi) + tiêu đề mục/thẻ dịch sang EN; dòng diễn
    giải trong thân thẻ giữ tiếng Việt (xem wall_pdf_lang);
    SỐ LIỆU GIỐNG HỆT VN. Box D/C + biểu đồ đặt sau mục N–M
    theo từng chuẩn (TCVN mục 6, ACI/EC2 mục 4 — lát B2 sửa
    vị trí cũ: trước đây box D/C luôn đặt sau mục 6 và M2–M3
    sau mục 7 nên ACI/EC2 bị lệch/thiếu hình)."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                    Image, Table, TableStyle)
    from reportlab.lib.colors import HexColor
    from .pdf_report_cards import _get_styles, _mk, _sec_head, _two
    from .wall_pdf_lang import T as _TL, meta_title, detail_title, \
        verdict_token, section_type_name, STD_NAME

    def _T(s):
        return _TL(s, lang)

    _std = str(full.get("std", "tcvn") or "tcvn")
    _std_name = STD_NAME.get(_std, "TCVN 5574:2018")
    _stype = str(getattr(full.get("winp"), "section_type", "rect")
                 or "rect")
    _type_name = section_type_name(_stype, lang)
    # Mục N–M / M2–M3 theo từng chuẩn (TCVN 9 mục: N–M 6, M2–M3
    # 7; ACI/EC2 6 mục: N–M 4, M2–M3 gắn ngay sau mục 4).
    _nm_num = 4 if _std in ("aci", "ec2") else 6
    _m2_num = 4 if _std in ("aci", "ec2") else 7

    st = _get_styles(lang)
    P = Paragraph
    hdr = wall_detail_header(full)
    secs = build_wall_detail_sections(full)
    doc = SimpleDocTemplate(filepath, pagesize=A4,
                            leftMargin=10 * mm, rightMargin=10 * mm,
                            topMargin=10 * mm, bottomMargin=10 * mm,
                            title=meta_title(lang))
    S = []
    S.append(P(_T("THUYẾT MINH TÍNH TOÁN VÁCH BTCT"), st["title"]))
    S.append(P(f"({_std_name} — {_type_name})", st["sub"]))
    if member_name:
        S.append(P(f"{_T('Cấu kiện')}: {_esc(str(member_name).upper())}",
                   st["sec_title"]))
    S.append(P(_esc(hdr["loads"]), st["note"]))
    # Ảnh mặt cắt (có vùng nén tại điểm B khi show_compression).
    try:
        _sec_png = wall_section_png(full, show_compression=show_compression)
        _im = _img_from_bytes(_sec_png, 170 * mm, 180 * mm)
        _t = Table([[_im]], colWidths=[190 * mm], hAlign="CENTER")
        _t.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ]))
        S.append(_t)
        S.append(P(_T("Mặt cắt tiết diện vách (có vùng nén tại điểm B)")
                   if show_compression
                   else _T("Mặt cắt tiết diện vách"),
                   st["cap"]))
    except Exception as ex:
        S.append(P(f"(Không vẽ được mặt cắt: {ex})", st["note"]))

    for sec in secs:
        S.append(_sec_head(P, st, sec["num"],
                           _esc(detail_title(sec["title"], lang)),
                           _esc(sec.get("ref", ""))))
        cards = sec.get("cards", [])
        i = 0
        while i < len(cards):
            c = cards[i]
            if c.get("full"):
                _fc = dict(c)
                _fc["title"] = detail_title(c.get("title", ""), lang)
                _fc["result"] = verdict_token(c.get("result", ""),
                                              lang)
                S.append(_full_card(P, st, _fc))
                S.append(Spacer(1, 4 * mm))
                i += 1
                continue
            c1 = _mk(_esc(detail_title(c.get("title", ""), lang)),
                     _esc(c.get("ref", "")),
                     [_esc(ln) for ln in c.get("lines", [])],
                     _esc(verdict_token(c.get("result", ""), lang))
                     if c.get("result") else "")
            nxt = cards[i + 1] if i + 1 < len(cards) else None
            if nxt is not None and not nxt.get("full"):
                c2 = _mk(_esc(detail_title(nxt.get("title", ""), lang)),
                         _esc(nxt.get("ref", "")),
                         [_esc(ln) for ln in nxt.get("lines", [])],
                         _esc(verdict_token(nxt.get("result", ""), lang))
                         if nxt.get("result") else "")
                S.extend(_two(P, st, c1, c2))
                i += 2
            else:
                from .pdf_report_cards import _EMPTY
                S.extend(_two(P, st, c1, _EMPTY))
                i += 1
        # Box D/C + biểu đồ N–Mα sau mục N–M (TCVN 6, ACI/EC2 4).
        if sec["num"] == _nm_num:
            _ok = bool(full["ok"])
            _dc = float(full["dc"])
            _fs = float(full["fs"])
            if lang == "EN":
                _dc_txt = (f"UTILISATION RATIO (D/C) N–M = {_dc:.3f} "
                           f"(FS = {_fs:.2f}) — "
                           f"{'PASS' if _ok else 'FAIL'} (N–M only; "
                           f"shear concluded separately)")
            else:
                _dc_txt = (f"TỶ SỐ SỬ DỤNG (D/C) N–M = {_dc:.3f} "
                           f"(FS = {_fs:.2f}) — "
                           f"{'ĐẠT' if _ok else 'KHÔNG ĐẠT'} (chỉ N–M; "
                           f"cắt kết luận riêng)")
            S.append(P(_dc_txt, st["dc_ok"] if _ok else st["dc_ng"]))
            try:
                _nm_png = wall_nm_alpha_png(full)
                _im = _img_from_bytes(_nm_png, 120 * mm, 150 * mm)
                _t = Table([[_im]], colWidths=[190 * mm],
                           hAlign="CENTER")
                _t.setStyle(TableStyle([
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ]))
                S.append(_t)
                S.append(P(f"{_T('Biểu đồ tương tác N–Mα')} "
                           f"(α = {float(full['alpha_deg']):.1f}°)",
                           st["cap"]))
            except Exception as ex:
                S.append(P(f"(Không vẽ được biểu đồ N–Mα: {ex})",
                           st["note"]))
        # Biểu đồ M2–M3 sau mục 7 (TCVN) / ngay sau mục N–M (ACI/EC2).
        if sec["num"] == _m2_num and full.get("m2m3") is not None:
            try:
                _m_png = wall_m2m3_figure(full)
                _im = _img_from_bytes(_m_png, 120 * mm, 150 * mm)
                _t = Table([[_im]], colWidths=[190 * mm],
                           hAlign="CENTER")
                _t.setStyle(TableStyle([
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ]))
                S.append(_t)
                S.append(P(_T("Mặt cắt M2–M3"), st["cap"]))
                # Diễn giải M2–M3 NGAY DƯỚI hình (cùng thẻ trong
                # builder mục 7): chỉ diễn giải lại kết luận N–M,
                # không phải kết luận độc lập.
                _ok7 = bool(full["ok"])
                if lang == "EN":
                    _m2_note = (
                        f"M2–M3 notes: same N–M verdict — "
                        f"D/C = {float(full['dc']):.3f} — "
                        f"{'PASS' if _ok7 else 'FAIL'} "
                        f"(not a separate verdict; section at "
                        f"N = BN of the same N–M capacity)")
                else:
                    _m2_note = (
                        f"Diễn giải M2–M3: cùng kết luận N–M — "
                        f"D/C = {float(full['dc']):.3f} — "
                        f"{'ĐẠT' if _ok7 else 'KHÔNG ĐẠT'} "
                        f"(không phải kết luận độc lập; lát cắt tại "
                        f"N = BN của cùng khả năng N–M)")
                S.append(P(_m2_note, st["note"]))
            except Exception as ex:
                S.append(P(f"(Không vẽ được biểu đồ M2–M3: {ex})",
                           st["note"]))

    # Ghi chú phạm vi cuối: số mục theo từng chuẩn (TCVN 9 mục,
    # ACI/EC2 6 mục) — trước đây ghi cứng số mục TCVN cho cả 3.
    if lang == "EN":
        if _std in ("aci", "ec2"):
            _scope = ("Scope: no overall verdict — each part concludes "
                      "separately in its own section (section 3 "
                      "slenderness, section 4 N–M, section 5 in-plane "
                      "and out-of-plane shear; boundary element, "
                      "sliding at construction joint and detailing: "
                      "NOT CHECKED).")
        else:
            _scope = ("Scope: no overall verdict — each part concludes "
                      "separately in its own section (section 3 "
                      "slenderness, section 6 N–M, section 7 M2–M3 "
                      "re-states N–M, section 8 in-plane and "
                      "out-of-plane shear); boundary element, sliding "
                      "at construction joint and detailing: "
                      "NOT CHECKED.")
    else:
        if _std in ("aci", "ec2"):
            _scope = ("Phạm vi: không có kết luận chung — mỗi mục kết "
                      "luận riêng tại mục của nó (mục 3 độ mảnh, mục 4 "
                      "N–M, mục 5 cắt trong và ngoài mặt phẳng); vùng "
                      "biên, trượt mạch ngừng và cấu tạo: CHƯA KIỂM.")
        else:
            _scope = ("Phạm vi: không có kết luận chung — mỗi mục kết "
                      "luận riêng tại mục của nó (mục 3 độ mảnh, mục 6 "
                      "N–M, mục 7 diễn giải lại N–M, mục 8 cắt trong "
                      "và ngoài mặt phẳng); vùng biên, trượt mạch "
                      "ngừng và cấu tạo: CHƯA KIỂM.")
    S.append(P(_scope, st["note"]))
    doc.build(S)
    return filepath
