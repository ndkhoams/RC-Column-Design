"""Kiểm chứng cấu tạo & ρmin vách TCVN (lát A4) — TCVN 5574:2018 §10.3.3/§10.4.

Mọi số kỳ vọng tính TAY trong test từ công thức chuẩn, không gọi
lại engine để lấy số rồi so với chính nó:
- §10.3.3.1: μs_min = 0,1% khi L0/h ≤ 5; 0,25% khi L0/h ≥ 25; giữa
  nội suy tuyến tính. Chu vi đều: yêu cầu As ≥ 2·μs_min·Ag.
- §10.3.3.3: thép đứng ≤ min(2t; 400) mm; thép ngang ≤ 400 mm.
- §10.4.3: 2 lớp đứng + 2 lớp ngang; §10.4.4: đai đầu tường d ≥ 6 mm.
"""

import math
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from rc_column.materials import (CONCRETE_GRADES, STEEL_GRADES,
                                 ConcreteMaterial, SteelMaterial)
from rc_column.sections import bar_area
from rc_column.wall_detail import build_wall_detail_sections
from rc_column.wall_detailing import check_wall_detailing_tcvn, mu_s_min
from rc_column.wall_engine import wall_tcvn_full
from rc_column.wall_input import WallInput

AG = 875000.0       # 2500 x 350
H0 = 2457.0         # 2500 - 25 (cover) - 12 (dia_h) - 6 (dia_v/2)


def _mats():
    return (ConcreteMaterial(CONCRETE_GRADES["B30"], 0.85),
            SteelMaterial(STEEL_GRADES["CB500-V"], 1.0))


def _winp(**kw):
    d = dict(steel_mode="perimeter", s_h=200.0, layers_v=2,
             layers_h=2, tie_dia_be=10.0, tie_s_be=100.0)
    d.update(kw)
    return SimpleNamespace(**d)


def _bars_at(us, dia=12.0):
    return [(float(u), 0.0, dia) for u in us]


def _call(winp, bars, *, Lw=2500.0, tw=350.0, h0_in=H0,
          l0_in=2875.0, steel_mode=None):
    if steel_mode is not None:
        winp.steel_mode = steel_mode
    return check_wall_detailing_tcvn(
        winp, sec=SimpleNamespace(rebars=list(bars)), meta={},
        Ag=Lw * tw, Lw=Lw, tw=tw, h0_in=h0_in, l0_in=l0_in,
        boundary=None, axis_in="x", rot_deg=0)


def _item(res, key):
    return next(it for it in res["items"] if it["key"] == key)


# --- μs_min nội suy (§10.3.3.1) ------------------------------------------

def test_mu_s_min_thresholds_and_interpolation():
    assert mu_s_min(5 * 2500.0, 2500.0) == 0.001
    assert mu_s_min(25 * 2500.0, 2500.0) == 0.0025
    # L0/h = 15 -> 0,001 + 0,0015 × (15-5)/20 = 0,00175
    assert abs(mu_s_min(15 * 2500.0, 2500.0) - 0.00175) < 1e-12
    assert mu_s_min(1.15 * 2500.0, 2500.0) == 0.001
    assert mu_s_min(30 * 2500.0, 2500.0) == 0.0025


# --- (a) μs nhánh chu vi: gấp đôi trên Ag --------------------------------

def test_mu_s_perimeter_pass():
    # L0/h = 2875/2500 = 1,15 -> μs_min 0,001; yêu cầu As ≥ 2·0,001·
    # 875000 = 1750 mm². 16×d12 = 1809,6 mm² -> ĐẠT
    us = [-1200 + 150 * i for i in range(16)]
    res = _call(_winp(), _bars_at(us), steel_mode="perimeter")
    it = _item(res, "mu_s")
    assert abs(it["req"] - 1750.0) < 1e-9
    assert abs(it["value"] - 16 * bar_area(12.0)) < 1e-9
    assert it["ok"] is True


def test_mu_s_perimeter_fail():
    # 15×d12 = 1696,5 mm² < 1750 -> KHÔNG ĐẠT
    us = [-1200 + 160 * i for i in range(15)]
    res = _call(_winp(), _bars_at(us), steel_mode="perimeter")
    it = _item(res, "mu_s")
    assert it["ok"] is False


# --- (a) μs nhánh tập trung vùng biên: trên tw·h0 ------------------------

def test_mu_s_boundary_mode_pass():
    # μs = As/(350·2457); yêu cầu 0,001 -> As ≥ 859,95 mm².
    # 8×d12 = 904,78 mm² -> μs = 0,001052 -> ĐẠT
    us = [-1200 + 100 * i for i in range(8)]
    res = _call(_winp(), _bars_at(us), steel_mode="boundary")
    it = _item(res, "mu_s")
    assert abs(it["req"] - 0.001) < 1e-12
    assert abs(it["value"] - 8 * bar_area(12.0) / (350.0 * H0)) < 1e-9
    assert it["ok"] is True


def test_mu_s_boundary_mode_fail():
    # 7×d12 = 791,68 mm² -> μs = 0,000921 < 0,001 -> KHÔNG ĐẠT
    us = [-1200 + 100 * i for i in range(7)]
    res = _call(_winp(), _bars_at(us), steel_mode="boundary")
    assert _item(res, "mu_s")["ok"] is False


def test_mu_s_boundary_mode_interpolated():
    # L0/h = 15 -> μs_min 0,00175; yêu cầu As ≥ 0,00175·859950 =
    # 1504,91 mm². 14×d12 = 1583,36 ĐẠT; 13×d12 = 1470,27 KHÔNG ĐẠT
    us14 = [-1200 + 100 * i for i in range(14)]
    res = _call(_winp(), _bars_at(us14), steel_mode="boundary",
                l0_in=15 * 2500.0)
    assert abs(_item(res, "mu_s")["req"] - 0.00175) < 1e-12
    assert _item(res, "mu_s")["ok"] is True
    us13 = [-1200 + 100 * i for i in range(13)]
    res13 = _call(_winp(), _bars_at(us13), steel_mode="boundary",
                  l0_in=15 * 2500.0)
    assert _item(res13, "mu_s")["ok"] is False


# --- (b) khoảng cách thép đứng theo tọa độ thật (§10.3.3.3) ---------------

def test_spacing_v_pass_from_coordinates():
    # bước 200 đều -> khe lớn nhất 200 ≤ min(700; 400) = 400
    us = [-1200 + 200 * i for i in range(13)]
    res = _call(_winp(), _bars_at(us))
    it = _item(res, "spacing_v")
    assert it["value"] == 200.0
    assert it["req"] == 400.0
    assert it["ok"] is True


def test_spacing_v_fail_from_coordinates():
    # khe 500 ở giữa -> KHÔNG ĐẠT dù s_v nhập vào là 200
    us = [-1200, -1000, -800, -300, 200, 700, 1200]
    res = _call(_winp(), _bars_at(us))
    assert _item(res, "spacing_v")["value"] == 500.0
    assert _item(res, "spacing_v")["ok"] is False


def test_spacing_v_boundary_cluster_gap_inside_lb():
    # Chế độ vùng biên: thép chụm 2 đầu, khe 450 NẰM TRONG Lb trái
    # (từ -1200 tới -750) và phải (750 tới 1200); thân giữa có
    # thanh bước ≤ 400 nên khe lớn nhất đúng là 450 trong Lb ->
    # KHÔNG ĐẠT; chứng minh kiểm theo tọa độ thật chứ không theo
    # s_v nhập vào.
    us = [-1200, -750, -700, -300, 100, 500, 700, 750, 1200]
    res = _call(_winp(), _bars_at(us), steel_mode="boundary")
    assert _item(res, "spacing_v")["value"] == 450.0
    assert _item(res, "spacing_v")["ok"] is False


def test_spacing_v_thin_wall_limit_is_2t():
    # tw 150 -> giới hạn min(300; 400) = 300; khe 350 -> KHÔNG ĐẠT
    us = [-1200, -850, -500, 500, 850, 1200]
    res = _call(_winp(), _bars_at(us), Lw=2500.0, tw=150.0)
    assert _item(res, "spacing_v")["req"] == 300.0
    assert _item(res, "spacing_v")["ok"] is False


# --- (c) khoảng cách thép ngang (§10.3.3.3) -------------------------------

def test_spacing_h_boundary_400():
    us = [-1200 + 200 * i for i in range(13)]
    assert _item(_call(_winp(s_h=400.0), _bars_at(us)),
                 "spacing_h")["ok"] is True
    assert _item(_call(_winp(s_h=401.0), _bars_at(us)),
                 "spacing_h")["ok"] is False


# --- (d) hai mặt (§10.4.3) / (e) đai đầu tường (§10.4.4) ------------------

def test_two_faces_requires_two_layers_each():
    us = [-1200 + 200 * i for i in range(13)]
    assert _item(_call(_winp(), _bars_at(us)),
                 "two_faces")["ok"] is True
    assert _item(_call(_winp(layers_v=1), _bars_at(us)),
                 "two_faces")["ok"] is False
    assert _item(_call(_winp(layers_h=1), _bars_at(us)),
                 "two_faces")["ok"] is False


def test_end_ties_present_and_dia_floor():
    us = [-1200 + 200 * i for i in range(13)]
    assert _item(_call(_winp(), _bars_at(us)),
                 "end_ties")["ok"] is True
    assert _item(_call(_winp(tie_dia_be=0.0), _bars_at(us)),
                 "end_ties")["ok"] is False
    assert _item(_call(_winp(tie_s_be=0.0), _bars_at(us)),
                 "end_ties")["ok"] is False
    # đai 5 mm < sàn 6 mm -> KHÔNG ĐẠT
    assert _item(_call(_winp(tie_dia_be=5.0), _bars_at(us)),
                 "end_ties")["ok"] is False


# --- hạng chỉ báo cáo / CHƯA KIỂM ----------------------------------------

def test_pending_items_not_counted():
    # 16×d12 bước 150: As = 1809,6 ≥ 1750 (μs ĐẠT), khe 150 ĐẠT,
    # nên ok tổng = True dù 3 hạng chỉ báo cáo là None
    us = [-1200 + 150 * i for i in range(16)]
    res = _call(_winp(), _bars_at(us))
    for key in ("openings", "web_ties", "distribution"):
        assert _item(res, key)["ok"] is None
        assert _item(res, key)["mandatory"] is False
    assert res["ok"] is True  # chỉ hạng bắt buộc tính kết luận


# --- engine tích hợp: ca mẫu web ----------------------------------------

def _sample_loads(V_in=800.0):
    return {"N": 2528.65, "M_in": 202.86, "M_out": 275.23,
            "V_in": V_in, "V_out": 0.0, "T": 0.0}


def test_sample_wall_detailing_all_pass():
    conc, steel = _mats()
    full = wall_tcvn_full(WallInput(), conc, steel,
                          loads=_sample_loads(), seismic_shear=True)
    det = full["detailing"]
    assert det["ok"] is True
    assert full["ok_detail"] is True
    assert "detailing" in full["checks_included"]
    assert "detailing" not in full["checks_pending"]
    # μs nhánh chu vi: L0/h từ slend dict, yêu cầu 2·μs_min·Ag;
    # As_vert đếm độc lập từ sec.rebars
    l0_in = full["slend"]["l0_in"]
    lam = l0_in / 2500.0
    mu_min = 0.001 if lam <= 5 else (
        0.0025 if lam >= 25 else
        0.001 + 0.0015 * (lam - 5) / 20)
    as_vert = sum(bar_area(r.dia) for r in full["sec"].rebars)
    assert abs(det["As_vert"] - as_vert) < 1e-6
    assert abs(det["mu_s_min"] - mu_min) < 1e-12
    mu_item = next(i for i in det["items"] if i["key"] == "mu_s")
    assert abs(mu_item["req"] - 2.0 * mu_min * AG) < 1e-6
    assert mu_item["ok"] is True
    for key in ("spacing_v", "spacing_h", "two_faces", "end_ties"):
        it = next(i for i in det["items"] if i["key"] == key)
        assert it["ok"] is True, key


def test_sample_wall_nm_shear_boundary_unchanged():
    # Hồi quy: N–M, cắt, vùng biên KHÔNG đổi sau khi nối cấu tạo
    conc, steel = _mats()
    full = wall_tcvn_full(WallInput(), conc, steel,
                          loads=_sample_loads(), seismic_shear=True)
    assert abs(full["dc"] - 0.45907315723873987) < 1e-9
    assert abs(full["shear_in"]["dc"] - 0.6038785) < 1e-6
    b = full["boundary"]
    assert abs(b["nu_d"] - 2528.65 / 12643.75) < 1e-12
    assert b["Lc_req"] == 525.0 and b["ok"] is False


def test_lightly_reinforced_wall_fails_mu_s_only():
    # d8 a400 chu vi: As nhỏ -> μs KHÔNG ĐẠT; nhưng N–M vẫn ĐẠT nên
    # ok_all (chỉ = ok N–M, Q2) không bị cấu tạo kéo xuống
    conc, steel = _mats()
    w = WallInput()
    w.per_dia = 8.0
    w.per_s = 400.0
    w.s_h = 400.0
    full = wall_tcvn_full(w, conc, steel,
                          loads=_sample_loads(), seismic_shear=True)
    det = full["detailing"]
    assert next(i for i in det["items"]
                if i["key"] == "mu_s")["ok"] is False
    assert det["ok"] is False
    assert full["ok_detail"] is False
    assert full["ok_all"] is True  # kết luận riêng, không gộp (Q2)


def test_tee_poly_detailing_computed():
    conc, steel = _mats()
    w = WallInput(section_type="tee", cover=28, dia_h=12,
                  per_dia=12, per_s=200, rot_deg=0,
                  Lw=2500, sec_bf=1500, sec_t=300)
    full = wall_tcvn_full(w, conc, steel,
                          loads={"N": 2000.0, "M_in": 800.0,
                                 "M_out": 200.0, "V_in": 0.0,
                                 "V_out": 0.0, "T": 0.0},
                          seismic_shear=True)
    det = full["detailing"]
    assert det["ok"] is not None
    assert "detailing" in full["checks_included"]
    assert next(i for i in det["items"]
                if i["key"] == "mu_s")["ok"] is not None


def test_detailing_same_dcm_on_and_off():
    # Cấu tạo không gắn cờ kháng chấn: DCM bật/tắt cho cùng dict
    conc, steel = _mats()
    on = wall_tcvn_full(WallInput(), conc, steel,
                        loads=_sample_loads(), seismic_shear=True)
    off = wall_tcvn_full(WallInput(), conc, steel,
                         loads=_sample_loads(), seismic_shear=False)
    assert off["detailing"] == on["detailing"]
    assert off["ok_detail"] == on["ok_detail"]


def test_detail_renders_detailing_items():
    conc, steel = _mats()
    full = wall_tcvn_full(WallInput(), conc, steel,
                          loads=_sample_loads(), seismic_shear=True)
    secs = build_wall_detail_sections(full)
    s9 = [s for s in secs if s["num"] == 9][0]
    txt = "\n".join(str(c) for c in s9["cards"])
    assert "Hàm lượng thép đứng" in txt
    assert "10.3.3.1" in txt and "10.3.3.3" in txt
    assert "CHƯA KIỂM" in txt  # hạng lỗ mở / giằng thân vẫn pending
    # DCM tắt: vùng biên pending nhưng cấu tạo vẫn hiển thị đã tính
    off = wall_tcvn_full(WallInput(), conc, steel,
                         loads=_sample_loads(), seismic_shear=False)
    secs_off = build_wall_detail_sections(off)
    s9_off = [s for s in secs_off if s["num"] == 9][0]
    txt_off = "\n".join(str(c) for c in s9_off["cards"])
    assert "Hàm lượng thép đứng" in txt_off
