"""Thẻ tóm tắt tab Kết quả + thẻ trượt/hàng C/U tab Chi tiết (lát B1).

CHỈ trình bày, không tính lại: mọi số đọc từ dict wall_*_full đã
tính ở GĐ A. Số kỳ vọng tính TAY (không lấy lại từ engine):

- Ca mẫu 2500x350 (N=2528,65; M_in=202,86; M_out=275,23; V=800/0):
  TCVN N–M dc 0,459 / vùng biên KHÔNG ĐẠT (νd 0,200; Lc 525 > Lb
  500; ρ 0,452% < 0,5%; đai s 100 > 72) / cấu tạo 5/5 ĐẠT;
  ACI N–M dc 0,440 / vùng biên không yêu cầu (σ 3,45 ≤ 6,00 MPa);
  EC2 N–M dc 0,727 / vùng biên D3 không kích hoạt (ε 0,001259).
- C-core rot 0 (N=3000; M2=600; M3=1000; V2=500; V3=100):
  N–M dc 0,183; cắt ngoài MP CHƯA KIỂM (Q1).
- ACI kích hoạt (N=5000; M_in=1500): σ 9,83 > 6,00 MPa -> yêu cầu
  special boundary, Lb_req 109,2 mm (c 218,3 mm), s_max 60 mm.
"""

import inspect
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from rc_column.aci_materials import ACIConcrete, ACISteel
from rc_column.ec2_materials import EC2Concrete, EC2Steel
from rc_column.materials import (CONCRETE_GRADES, STEEL_GRADES,
                                 ConcreteMaterial, SteelMaterial)
from rc_column.wall_detail import build_wall_detail_sections
from rc_column.wall_engine import wall_tcvn_full
from rc_column.wall_engine_aci import wall_aci_full
from rc_column.wall_engine_ec2 import wall_ec2_full
from rc_column.wall_input import WallInput, wall_from_dict

LOADS = {"N": 2528.65, "M_in": 202.86, "M_out": 275.23,
         "V_in": 800.0, "V_out": 0.0, "T": 0.0}
LOADS_CU = {"N": 3000.0, "M_in": 600.0, "M_out": 1000.0,
            "V_in": 500.0, "V_out": 100.0, "T": 0.0}


def _winp(**kw):
    base = dict(Lw=2500.0, tw=350.0, cover=25.0, dia_v=12.0,
                s_v=200.0, layers_v=2, dia_h=12.0, s_h=200.0,
                layers_h=2, h_story=3300.0, h_total=19800.0,
                Lb_left=500.0, Lb_right=500.0, be_Lb=500.0,
                be_dia=20.0, be_n_Lb=4, be_n_tw=2,
                tie_dia_be=10.0, tie_s_be=100.0, tie_legs_be=2,
                steel_mode="perimeter", per_dia=12.0, per_s=200.0,
                seismic_class="special", seismic_on=True,
                Lx_m=5.75, Ly_m=5.75, psi_x=0.8, psi_y=0.8)
    base.update(kw)
    return WallInput(**base)


_CONC = ConcreteMaterial(CONCRETE_GRADES["B30"], 0.85)
_STEEL = SteelMaterial(STEEL_GRADES["CB500-V"], 1.0)


def _tcvn(winp, loads, seis=True):
    return wall_tcvn_full(wall_from_dict(winp.__dict__), _CONC, _STEEL,
                          loads=dict(loads), seismic_shear=seis)


def _aci(winp, loads, seis=True):
    return wall_aci_full(wall_from_dict(winp.__dict__),
                         ACIConcrete(30.0), ACISteel(500.0),
                         loads=dict(loads), steel_sw=ACISteel(500.0),
                         seismic_shear=seis)


def _ec2(winp, loads, seis=True):
    return wall_ec2_full(wall_from_dict(winp.__dict__),
                         EC2Concrete(30), EC2Steel(500.0),
                         loads=dict(loads), steel_sw=EC2Steel(500.0),
                         seismic_shear=seis)


@pytest.fixture(scope="module")
def full_tcvn():
    return _tcvn(_winp(), LOADS)


@pytest.fixture(scope="module")
def full_aci():
    return _aci(_winp(), LOADS)


@pytest.fixture(scope="module")
def full_ec2():
    return _ec2(_winp(), LOADS)


@pytest.fixture(scope="module")
def full_cu():
    return _tcvn(_winp(section_type="c-core", Lw=3000.0, sec_bf=1500.0,
                       sec_lr=600.0, sec_t=300.0), LOADS_CU)


@pytest.fixture(scope="module")
def full_tcvn_dcm_off():
    return _tcvn(_winp(), LOADS, seis=False)


@pytest.fixture(scope="module")
def full_aci_triggered():
    return _aci(_winp(), {"N": 5000.0, "M_in": 1500.0, "M_out": 275.23,
                          "V_in": 800.0, "V_out": 0.0, "T": 0.0})


@pytest.fixture(scope="module")
def full_ec2_triggered():
    return _ec2(_winp(), {k: v * 1.3 if k in ("N", "M_in", "M_out")
                          else v for k, v in LOADS.items()})


def _cards(full):
    from gui.wall_mixin import build_wall_summary_cards
    return build_wall_summary_cards(full)


def _by_title(cards, title):
    for c in cards:
        if c["title"] == title:
            return c
    raise AssertionError(f"không có thẻ {title!r}")


def _joined(card):
    return "\n".join(card.get("lines", []))


# ---------------- Builder thuần: ca mẫu 3 chuẩn ----------------

def test_cards_tcvn_sample(full_tcvn):
    assert abs(full_tcvn["dc"] - 0.45907315723873987) < 1e-9
    cards = _cards(full_tcvn)
    assert [c["title"] for c in cards] == [
        "Vùng biên", "Cấu tạo / ρmin", "Trượt mạch ngừng"]
    bnd = _by_title(cards, "Vùng biên")
    assert bnd["verdict"] == "KHÔNG ĐẠT" and bnd["verdict_ok"] is False
    assert "TCVN 9386-1:2025 §5.4.3.4" in bnd["ref"]
    txt = _joined(bnd)
    assert "νd = 0.200" in txt and "525 mm" in txt and "500 mm" in txt
    assert "0.45%" in txt and "100/72 mm" in txt
    det = _by_title(cards, "Cấu tạo / ρmin")
    assert det["verdict"] == "ĐẠT" and det["verdict_ok"] is True
    assert det["lines"][0] == "ĐẠT 5/5 hạng bắt buộc."
    assert "lỗ mở" in _joined(det) and "Giằng" in _joined(det)
    sld = _by_title(cards, "Trượt mạch ngừng")
    assert sld["verdict"] == "CHƯA KIỂM vĩnh viễn"
    assert sld["verdict_ok"] is None
    assert "vĩnh viễn" in _joined(sld) and "Q3" in _joined(sld)
    assert "không có điều khoản riêng" in _joined(sld)


def test_cards_aci_sample(full_aci):
    assert abs(full_aci["dc"] - 0.440039) < 1e-4
    cards = _cards(full_aci)
    bnd = _by_title(cards, "Vùng biên")
    assert bnd["verdict"] == "ĐẠT — không yêu cầu"
    assert bnd["verdict_ok"] is True
    assert "3.45" in _joined(bnd) and "6.00" in _joined(bnd)
    det = _by_title(cards, "Cấu tạo / ρmin")
    assert det["verdict"] == "ĐẠT"
    assert det["lines"][0] == "ĐẠT 5/5 hạng bắt buộc."
    sld = _by_title(cards, "Trượt mạch ngừng")
    assert "§22.9" in _joined(sld) and "vĩnh viễn" in _joined(sld)


def test_cards_ec2_sample(full_ec2):
    assert abs(full_ec2["dc"] - 0.727458) < 1e-4
    cards = _cards(full_ec2)
    bnd = _by_title(cards, "Vùng biên")
    assert bnd["verdict"] == "ĐẠT — không yêu cầu"
    assert "D3 không kích hoạt" in _joined(bnd)
    assert "0.001259" in _joined(bnd)
    det = _by_title(cards, "Cấu tạo / ρmin")
    assert det["verdict"] == "ĐẠT"
    assert det["lines"][0] == "ĐẠT 4/4 hạng bắt buộc."
    sld = _by_title(cards, "Trượt mạch ngừng")
    assert "§6.2.5" in _joined(sld) and "vĩnh viễn" in _joined(sld)


# ---------------- Builder thuần: biên DCM tắt / kích hoạt / C-U ----------------

def test_cards_tcvn_dcm_off(full_tcvn_dcm_off):
    bnd = _by_title(_cards(full_tcvn_dcm_off), "Vùng biên")
    assert bnd["verdict"] == "CHƯA KIỂM" and bnd["verdict_ok"] is None
    assert "DCM đang tắt" in _joined(bnd)
    det = _by_title(_cards(full_tcvn_dcm_off), "Cấu tạo / ρmin")
    assert det["verdict"] == "ĐẠT"


def test_cards_aci_triggered(full_aci_triggered):
    bnd = _by_title(_cards(full_aci_triggered), "Vùng biên")
    assert bnd["verdict"] == "KHÔNG ĐẠT" and bnd["verdict_ok"] is False
    txt = _joined(bnd)
    assert "9.83" in txt and "6.00" in txt
    assert "Lb yêu cầu" in txt and "Ash/(s·bc)" in txt


def test_cards_ec2_triggered_beyond_surface(full_ec2_triggered):
    bnd = _by_title(_cards(full_ec2_triggered), "Vùng biên")
    assert bnd["verdict"] == "KHÔNG ĐẠT" and bnd["verdict_ok"] is False
    assert "ngoài mặt sức bền" in _joined(bnd)


def test_cards_cu(full_cu):
    assert abs(full_cu["dc"] - 0.1831) < 1e-3
    assert full_cu["shear_out"]["V_cap"] is None
    assert "CHƯA KIỂM" in (full_cu["shear_out"]["note"] or "")
    bnd = _by_title(_cards(full_cu), "Vùng biên")
    assert bnd["verdict"] == "ĐẠT — không yêu cầu"
    assert "νd ≤ 0,15" in _joined(bnd)


# ---------------- Builder không gọi engine ----------------

def test_display_code_does_not_call_engine():
    """Code hiển thị mới chỉ đọc dict đã tính: không import/không
    gọi hàm tính nào trong builder + renderer + bảng cắt."""
    from gui import wall_mixin
    src = ""
    for fn in (wall_mixin.build_wall_summary_cards,
               wall_mixin._wall_boundary_detail_lines,
               wall_mixin.WallMixin._build_wall_result_cards,
               wall_mixin.WallMixin._build_wall_shear_table):
        src += inspect.getsource(fn)
    # Chỉ cấm pattern GỌI/import engine thật — tên hàm hiển thị
    # (vd _build_wall_shear_table) tự chứa "wall_shear" nên không
    # cấm substring trần.
    for banned in ("wall_tcvn_full(", "wall_aci_full(",
                   "wall_ec2_full(", "wall_engine.",
                   "wall_boundary_aci_ec2", "wall_detailing",
                   "wall_shear.", "from rc_column.wall_engine",
                   "import wall_"):
        assert banned not in src, banned


# ---------------- Tab Chi tiết: thẻ trượt + hàng C/U ----------------

def _card(sections, num, title):
    for s in sections:
        if s["num"] == num:
            for c in s["cards"]:
                if c["title"] == title:
                    return c
    raise AssertionError(f"không có thẻ {title!r} ở mục {num}")


def test_detail_sliding_cards(full_tcvn, full_aci, full_ec2):
    for full, clause in ((full_tcvn, "TCVN"), (full_aci, "§22.9"),
                         (full_ec2, "§6.2.5")):
        secs = build_wall_detail_sections(full)
        if full["std"] == "tcvn":
            card = _card(secs, 8, "Trượt mạch ngừng chân vách")
        else:
            card = _card(secs, 6, "Trượt mạch ngừng")
        assert card["result"] == "CHƯA KIỂM"
        txt = "\n".join(card.get("lines", []))
        assert "vĩnh viễn" in txt
        # Văn bản cũ "làm ở lát A5" / "CHƯA KIỂM — lát A5" đã bỏ;
        # ghi chú mới vẫn nhắc "bỏ qua lát A5" (quyết hủy) là đúng.
        assert "làm ở lát A5" not in txt
        assert "CHƯA KIỂM — lát A5" not in txt
        assert clause in txt


def test_detail_tcvn_boundary_dcm_off(full_tcvn_dcm_off):
    secs = build_wall_detail_sections(full_tcvn_dcm_off)
    card = _card(secs, 9, "Vùng biên & cấu tạo")
    assert card["result"] == "CHƯA KIỂM"
    txt = "\n".join(card.get("lines", []))
    assert "lát 3" not in txt
    assert "DCM đang tắt" in txt


def test_detail_cu_out_card(full_cu, full_tcvn, full_aci):
    # C/U: hàng ngoài MP CHƯA KIỂM + hiện đúng lý do (Q1).
    secs = build_wall_detail_sections(full_cu)
    card = _card(secs, 8, "Kiểm tra cắt — Ngoài mặt phẳng (V3)")
    assert card["result"] == "—"
    assert "lõi hở C/U" in "\n".join(card.get("lines", []))
    # Rect: hàng ngoài MP có số.
    secs = build_wall_detail_sections(full_tcvn)
    card = _card(secs, 8, "Kiểm tra cắt — Ngoài mặt phẳng (V3)")
    assert card["result"].startswith("D/C cắt ngoài MP = ")
    secs = build_wall_detail_sections(full_aci)
    card = _card(secs, 5, "Cắt ngoài MP")
    assert card["result"].startswith("D/C =")


# ---------------- GUI Xvfb: tab Kết quả + batch ----------------

def _tk_probe():
    try:
        import tkinter as tk
        r = tk.Tk()
        r.withdraw()
        r.destroy()
    except Exception:
        pytest.skip("không có display Tk")


def _frame_texts(frame):
    out = []

    def _walk(w):
        try:
            txt = w.cget("text")
        except Exception:
            txt = ""
        if txt:
            out.append(str(txt))
        for ch in w.winfo_children():
            _walk(ch)

    _walk(frame)
    return out


def _new_app():
    from gui.app import App
    app = App()
    app.update_idletasks()
    app.cb_member.set("Vách")
    app._toggle_member()
    app.update_idletasks()
    return app


def test_result_cards_gui_xvfb(full_tcvn):
    """Tab Kết quả nhập tay ca mẫu: thẻ mới hiện đúng chữ/số;
    không còn text 'lát A5'; D/C N–M không đổi."""
    _tk_probe()
    from gui.app import App
    app = App()
    try:
        app.update_idletasks()
        app.cb_member.set("Vách")
        app._toggle_member()
        app.update_idletasks()
        app.var_load_mode.set("manual")
        app.w_var_seismic.set(True)

        def _set(entry, val):
            entry.delete(0, "end")
            entry.insert(0, str(val))

        _set(app.en_N, 2528.65)
        _set(app.en_Mx, 275.23)
        _set(app.en_My, 202.86)
        _set(app.en_Q2, 800)
        _set(app.en_Q3, 0)
        app._on_check_wall()
        app.update_idletasks()
        full = getattr(app, "_tcvn_wall_full", None)
        assert full is not None
        assert abs(full["dc"] - 0.45907315723873987) < 1e-9
        frame = getattr(app, "_wall_summary_cards_frame", None)
        assert frame is not None and frame.winfo_exists()
        texts = _frame_texts(frame)
        joined = "\n".join(texts)
        assert "Vùng biên" in joined and "KHÔNG ĐẠT" in joined
        assert "νd = 0.200" in joined and "525 mm" in joined
        assert "Cấu tạo / ρmin" in joined
        assert "ĐẠT 5/5 hạng bắt buộc." in joined
        assert "Trượt mạch ngừng" in joined
        assert "CHƯA KIỂM vĩnh viễn" in joined
        assert "làm ở lát A5" not in joined
        assert "CHƯA KIỂM — lát A5" not in joined
        # Thẻ mới nằm dưới bảng cắt (row 5), không chen vào ô cũ.
        assert frame.grid_info()["row"] == 5
    finally:
        try:
            app.destroy()
        except Exception:
            pass


def test_result_cards_cu_footer_gui_xvfb():
    """Tab Kết quả lõi C nhập tay: footer Q1 hiện lý do C/U;
    thẻ vùng biên hiện 'không yêu cầu' (νd ≤ 0,15)."""
    _tk_probe()
    from gui.app import App
    app = App()
    try:
        app.update_idletasks()
        app.cb_member.set("Vách")
        app._toggle_member()
        app.update_idletasks()
        app.w_cb_sectype.set("Lõi chữ C")
        app._on_wall_sectype()
        app.update_idletasks()
        app.var_load_mode.set("manual")
        app.w_var_seismic.set(True)

        def _set(entry, val):
            entry.delete(0, "end")
            entry.insert(0, str(val))

        _set(app.en_N, 3000)
        _set(app.en_Mx, 600)
        _set(app.en_My, 1000)
        _set(app.en_Q2, 500)
        _set(app.en_Q3, 100)
        app._on_check_wall()
        app.update_idletasks()
        full = getattr(app, "_tcvn_wall_full", None)
        assert full is not None
        assert full["shear_out"]["V_cap"] is None
        texts = _frame_texts(app._sum_inner)
        joined = "\n".join(texts)
        assert "Q1 — giữ CHƯA KIỂM vĩnh viễn" in joined
        assert "lõi hở C/U" in joined
        frame = getattr(app, "_wall_summary_cards_frame", None)
        assert frame is not None
        assert "ĐẠT — không yêu cầu" in "\n".join(_frame_texts(frame))
    finally:
        try:
            app.destroy()
        except Exception:
            pass


def test_result_cards_batch_row_gui_xvfb(full_tcvn, full_cu):
    """Batch: chọn dòng khác -> thẻ tab Kết quả cập nhật theo dòng."""
    _tk_probe()
    app = _new_app()
    try:
        app._load_wall_batch_row({"full": full_tcvn})
        app.update_idletasks()
        frame = getattr(app, "_wall_summary_cards_frame", None)
        assert frame is not None
        joined1 = "\n".join(_frame_texts(frame))
        assert "KHÔNG ĐẠT" in joined1 and "νd = 0.200" in joined1
        app._load_wall_batch_row({"full": full_cu})
        app.update_idletasks()
        frame = getattr(app, "_wall_summary_cards_frame", None)
        assert frame is not None
        joined2 = "\n".join(_frame_texts(frame))
        assert "ĐẠT — không yêu cầu" in joined2
        assert "νd = 0.200" not in joined2
        assert "Q1 — giữ CHƯA KIỂM vĩnh viễn" in "\n".join(
            _frame_texts(app._sum_inner))
    finally:
        try:
            app.destroy()
        except Exception:
            pass
