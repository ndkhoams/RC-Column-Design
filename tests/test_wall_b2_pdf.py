"""Lát B2+B3 — PDF cho 5 loại vách mới + PDF tiếng Anh (2026-12-09).

Ma trận xuất headless (không GUI, không display):
- Tóm tắt: 6 loại tiết diện (rect/Barbell/T/L/C/U/DXF) × 3 chuẩn
  × VN (đủ) + EN (rect/C/U × 3 chuẩn) — LUÔN đúng 1 trang.
- Chi tiết: rect × 3 chuẩn × VN/EN + C/U/Tee/DXF × TCVN VN.
Số trong PDF khớp tab (neo ca mẫu 2500×350: TCVN N–M 0,459 /
cắt 0,604; ACI 0,440 / 1,381; EC2 0,727 / 1,104). PDF EN không
còn sót tiêu đề/nhãn VN ở khung chính; số liệu EN = VN.
PDF chi tiết C/U có hàng cắt ngoài MP CHƯA KIỂM (Q1) + thẻ
trượt CHƯA KIỂM (Q3); đủ mục vùng biên/cấu tạo.
Gate chặn non-rect ở pdf_mixin đã gỡ (khóa bằng test đọc source).
"""

import io

import pytest

from rc_column.aci_checker import ACIConcrete, ACISteel
from rc_column.ec2_checker import EC2Concrete, EC2Steel
from rc_column.materials import (CONCRETE_GRADES, STEEL_GRADES,
                                 ConcreteMaterial, SteelMaterial)
from rc_column.wall_engine import wall_tcvn_full
from rc_column.wall_engine_aci import wall_aci_full
from rc_column.wall_engine_ec2 import wall_ec2_full
from rc_column.wall_input import WallInput
from rc_column.wall_pdf_report import export_wall_pdf_cards
from rc_column.wall_pdf_summary import export_wall_summary_pdf
from rc_column.wall_section import _gen_perimeter

_CONC = ConcreteMaterial(CONCRETE_GRADES["B30"], 0.85)
_STEEL = SteelMaterial(STEEL_GRADES["CB500-V"], 1.0)

# Ca mẫu neo (rect 2500×350, cover 25, per d12 a200, DCM bật).
_LOADS_SAMPLE = {"N": 2528.65, "M_in": 202.86, "M_out": 275.23,
                 "V_in": 800.0, "V_out": 0.0, "T": 0.0}

# (section_type, kw, rot, loads) — lấy từ fixture lát A6.
_CASES = [
    ("rect", dict(Lw=2500, tw=350), 0, _LOADS_SAMPLE),
    ("barbell", dict(Lw=3000, tw=300, sec_bf=1000, sec_tf=450), 270,
     {"N": 3000.0, "M_in": 300.0, "M_out": 1500.0,
      "V_in": 400.0, "V_out": 80.0, "T": 0.0}),
    ("tee", dict(Lw=2500, sec_bf=1500, sec_t=300), 0,
     {"N": 2000.0, "M_in": 800.0, "M_out": 200.0,
      "V_in": 300.0, "V_out": 50.0, "T": 0.0}),
    ("tee", dict(Lw=2500, sec_bf=1500, sec_t=300), 90,
     {"N": 2000.0, "M_in": 200.0, "M_out": 800.0,
      "V_in": 300.0, "V_out": 50.0, "T": 0.0}),
    ("ell", dict(Lw=2500, sec_bf=1500, sec_t=300), 0,
     {"N": 2000.0, "M_in": 800.0, "M_out": 200.0,
      "V_in": 300.0, "V_out": 50.0, "T": 0.0}),
    ("c-core", dict(Lw=3000, sec_bf=1500, sec_lr=600, sec_t=300), 0,
     {"N": 3000.0, "M_in": 1000.0, "M_out": 600.0,
      "V_in": 500.0, "V_out": 100.0, "T": 0.0}),
    ("u-core", dict(Lw=3000, sec_bf=1500, sec_t=300), 0,
     {"N": 3000.0, "M_in": 1200.0, "M_out": 400.0,
      "V_in": 500.0, "V_out": 100.0, "T": 0.0}),
]


def _mk(st, kw, rot=0):
    w = WallInput(section_type=st, cover=28, dia_h=12,
                  per_dia=12, per_s=200, rot_deg=rot)
    for k, v in kw.items():
        setattr(w, k, v)
    return w


def _run_all(w, loads):
    """Dict kết quả cả 3 chuẩn cho cùng winp + nội lực."""
    out = {}
    out["tcvn"] = wall_tcvn_full(w, _CONC, _STEEL, loads=dict(loads),
                                 seismic_shear=True)
    out["aci"] = wall_aci_full(w, ACIConcrete(30.0), ACISteel(500.0),
                               loads=dict(loads), steel_sw=ACISteel(500.0),
                               seismic_shear=True)
    out["ec2"] = wall_ec2_full(w, EC2Concrete(30), EC2Steel(500.0),
                               loads=dict(loads), steel_sw=EC2Steel(500.0),
                               seismic_shear=True)
    return out


def _dxf_full():
    """Vách DXF phẳng 2500×350, thép chu vi 30×d12 (như test_walldxf)."""
    bars, _runs, _extra = _gen_perimeter(2500, 350, 13, 12, 200,
                                         dia_h=12)
    poly = [[0, 0], [2500, 0], [2500, 350], [0, 350]]
    dxf_bars = [[x + 1250.0, y + 175.0, d] for x, y, d in bars]
    w = WallInput(section_type="dxf", cover=13, dxf_poly=poly,
                  dxf_bars=dxf_bars, dxf_file="flat.dxf")
    return _run_all(w, dict(_LOADS_SAMPLE))


def _pdf_text(fn, full, lang):
    buf = io.BytesIO()
    fn(full, buf, member_name="VACH", show_compression=True, lang=lang)
    data = buf.getvalue()
    try:
        from pypdf import PdfReader
    except Exception:
        from PyPDF2 import PdfReader
    r = PdfReader(io.BytesIO(data))
    txt = "\n".join((p.extract_text() or "") for p in r.pages)
    return len(r.pages), txt


def _pdf_bytes(fn, full, lang):
    buf = io.BytesIO()
    fn(full, buf, member_name="VACH", show_compression=True, lang=lang)
    return buf.getvalue()


# ----------------------------------------------------------------------
# Tóm tắt: 1 trang cho mọi loại × 3 chuẩn (VN) + EN (rect/C/U)
# ----------------------------------------------------------------------

def test_summary_one_page_all_types_vn():
    for st, kw, rot, loads in _CASES:
        w = _mk(st, kw, rot)
        fulls = _run_all(w, loads)
        for std, f in fulls.items():
            pages, _txt = _pdf_text(export_wall_summary_pdf, f, "VN")
            assert pages == 1, (st, rot, std, pages)


def test_summary_one_page_dxf_vn():
    for std, f in _dxf_full().items():
        pages, _txt = _pdf_text(export_wall_summary_pdf, f, "VN")
        assert pages == 1, ("dxf", std, pages)


def test_summary_one_page_en_rect_cu():
    for st, kw, rot, loads in _CASES:
        if st not in ("rect", "c-core"):
            continue
        w = _mk(st, kw, rot)
        fulls = _run_all(w, loads)
        for std, f in fulls.items():
            pages, _txt = _pdf_text(export_wall_summary_pdf, f, "EN")
            assert pages == 1, (st, rot, std, "EN", pages)


# ----------------------------------------------------------------------
# Tóm tắt: số neo + EN không sót nhãn VN ở khung chính
# ----------------------------------------------------------------------

def test_summary_anchor_numbers_vn_en():
    w = WallInput()  # rect 2500×350 mặc định, cover 25
    fulls = _run_all(w, _LOADS_SAMPLE)
    want = {"tcvn": "0.459", "aci": "0.440", "ec2": "0.727"}
    for std, f in fulls.items():
        pages, txt_vn = _pdf_text(export_wall_summary_pdf, f, "VN")
        assert pages == 1
        assert want[std] in txt_vn, (std, "VN dc")
        assert "KIỂM TRA KHẢ NĂNG CHỊU LỰC VÁCH" in txt_vn
        assert "THÔNG TIN CHUNG" in txt_vn
        pages, txt_en = _pdf_text(export_wall_summary_pdf, f, "EN")
        assert pages == 1
        # Số liệu giống hệt VN.
        assert want[std] in txt_en, (std, "EN dc")
        assert "REINFORCED CONCRETE WALL STRENGTH CHECK" in txt_en
        assert "GENERAL INFORMATION" in txt_en
        # Không sót tiêu đề/nhãn VN ở khung chính.
        assert "KIỂM TRA KHẢ NĂNG CHỊU LỰC VÁCH" not in txt_en
        assert "THÔNG TIN CHUNG" not in txt_en
        assert "VẬT LIỆU" not in txt_en
        assert "KIỂM TRA KHẢ NĂNG CHỊU CẮT" not in txt_en


def test_summary_ag_poly_not_bbox():
    """Ag tóm tắt = gross_area thật (đa giác), không phải cx×cy."""
    w = _mk("tee", dict(Lw=2500, sec_bf=1500, sec_t=300), 0)
    f = wall_tcvn_full(
        w, _CONC, _STEEL,
        loads={"N": 2000.0, "M_in": 800.0, "M_out": 200.0,
               "V_in": 300.0, "V_out": 50.0, "T": 0.0},
        seismic_shear=True)
    ag = float(f["sec"].gross_area)
    assert ag < float(f["sec"].cx) * float(f["sec"].cy)
    _pages, txt = _pdf_text(export_wall_summary_pdf, f, "VN")
    assert f"{ag:,.0f}" in txt
    assert f"{float(f['sec'].cx) * float(f['sec'].cy):,.0f}" not in txt


def test_summary_cu_q1_row():
    """C/U: bảng cắt tóm tắt có hàng Q1 (ngoài MP CHƯA KIỂM)."""
    w = _mk("c-core", dict(Lw=3000, sec_bf=1500, sec_lr=600,
                           sec_t=300), 0)
    f = wall_tcvn_full(
        w, _CONC, _STEEL,
        loads={"N": 3000.0, "M_in": 1000.0, "M_out": 600.0,
               "V_in": 500.0, "V_out": 100.0, "T": 0.0},
        seismic_shear=True)
    assert f["shear_out"].get("V_cap") is None
    _pages, txt_vn = _pdf_text(export_wall_summary_pdf, f, "VN")
    assert "Q1" in txt_vn
    assert "CHƯA KIỂM" in txt_vn
    _pages, txt_en = _pdf_text(export_wall_summary_pdf, f, "EN")
    assert "Q1" in txt_en
    assert "NOT CHECKED" in txt_en


# ----------------------------------------------------------------------
# Chi tiết: đủ mục, biểu đồ vẽ được, D/C đúng vị trí, EN khung đúng
# ----------------------------------------------------------------------

def test_detail_rect_charts_and_dc_placement():
    w = WallInput()
    fulls = _run_all(w, _LOADS_SAMPLE)
    for std, f in fulls.items():
        _pages, txt = _pdf_text(export_wall_pdf_cards, f, "VN")
        # Cả 2 biểu đồ đều vẽ được (trước B2 ACI/EC2 in
        # "(Không vẽ được biểu đồ N–Mα)").
        assert "Không vẽ được biểu đồ" not in txt, std
        assert "Mặt cắt M2–M3" in txt, std
        # Box D/C nằm sau mục N–M, trước mục cắt (ACI/EC2: mục 4
        # N–M, mục 5 cắt; TCVN: mục 6 N–M, mục 8 cắt).
        _dc_box = ("TỶ SỐ SỬ DỤNG (D/C) N–M = "
                   f"{float(f['dc']):.3f}")
        assert _dc_box in txt, std
        assert txt.index(_dc_box) < txt.index("KIỂM TRA CẮT"), std
        # Đủ mục vùng biên + cấu tạo + trượt.
        assert "Vùng biên" in txt, std
        assert "Trượt mạch ngừng" in txt, std


def test_detail_en_frame_rect():
    w = WallInput()
    fulls = _run_all(w, _LOADS_SAMPLE)
    for std, f in fulls.items():
        pages, txt = _pdf_text(export_wall_pdf_cards, f, "EN")
        assert pages >= 2, std
        assert "RC WALL DESIGN CALCULATION REPORT" in txt, std
        assert "THUYẾT MINH TÍNH TOÁN VÁCH BTCT" not in txt, std
        assert "MATERIALS" in txt, std
        assert "UTILISATION RATIO (D/C)" in txt, std
        # Số liệu giống hệt VN.
        assert f"{float(f['dc']):.3f}" in txt, std


def test_detail_cu_sliding_and_q1():
    """Chi tiết C/U: thẻ trượt CHƯA KIỂM + mục cắt ghi ngoài MP
    CHƯA KIỂM (Q1); đủ mục vùng biên/cấu tạo."""
    w = _mk("c-core", dict(Lw=3000, sec_bf=1500, sec_lr=600,
                           sec_t=300), 0)
    loads = {"N": 3000.0, "M_in": 1000.0, "M_out": 600.0,
             "V_in": 500.0, "V_out": 100.0, "T": 0.0}
    for std, f in _run_all(w, loads).items():
        _pages, txt = _pdf_text(export_wall_pdf_cards, f, "VN")
        assert "Trượt mạch ngừng" in txt, std
        assert "CHƯA KIỂM" in txt, std
        assert "Vùng biên" in txt, std
        # Cấu tạo/ρmin: TCVN in thành dòng trong thẻ vùng biên (mục 8,
        # không có thẻ riêng); ACI/EC2 có thẻ "Cấu tạo / ρmin" (mục 6).
        if std == "tcvn":
            assert "Hàm lượng thép đứng" in txt, std
        else:
            assert "Cấu tạo" in txt, std


def test_detail_poly_types_vn():
    for st, kw, rot, loads in _CASES:
        if st == "rect":
            continue
        w = _mk(st, kw, rot)
        f = wall_tcvn_full(w, _CONC, _STEEL, loads=dict(loads),
                           seismic_shear=True)
        pages, txt = _pdf_text(export_wall_pdf_cards, f, "VN")
        assert pages >= 2, (st, rot)
        assert "Không vẽ được biểu đồ" not in txt, (st, rot)
    for std, f in _dxf_full().items():
        if std != "tcvn":
            continue
        pages, txt = _pdf_text(export_wall_pdf_cards, f, "VN")
        assert pages >= 2
        assert "Không vẽ được biểu đồ" not in txt


# ----------------------------------------------------------------------
# Gate đã gỡ + metadata title vách
# ----------------------------------------------------------------------

def test_gate_removed_and_lang_param():
    import inspect
    from pathlib import Path
    src = Path("gui/pdf_mixin.py").read_text(encoding="utf-8")
    assert "PDF cho loại này đang làm ở lát sau" not in src
    assert 'if _st != "rect"' not in src
    sig = inspect.signature(export_wall_summary_pdf)
    assert "lang" in sig.parameters
    sig2 = inspect.signature(export_wall_pdf_cards)
    assert "lang" in sig2.parameters


def test_meta_title_wall_not_column():
    """Metadata title PDF vách là VÁCH (trước B2 ghi nhầm CỘT)."""
    from pypdf import PdfReader
    w = WallInput()
    f = wall_tcvn_full(w, _CONC, _STEEL, loads=dict(_LOADS_SAMPLE),
                       seismic_shear=True)
    for lang, want in (("VN", "KIỂM TRA KNCL VÁCH BTCT"),
                       ("EN", "RC WALL DESIGN REPORT")):
        data = _pdf_bytes(export_wall_summary_pdf, f, lang)
        r = PdfReader(io.BytesIO(data))
        assert (r.metadata.title or "") == want, (lang,
                                                   r.metadata.title)
        data2 = _pdf_bytes(export_wall_pdf_cards, f, lang)
        r2 = PdfReader(io.BytesIO(data2))
        assert (r2.metadata.title or "") == want, (lang,
                                                    r2.metadata.title)
