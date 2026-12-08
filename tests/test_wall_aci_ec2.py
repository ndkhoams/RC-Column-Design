"""Vách ACI 318-19 + EC2 EN 1992-1-1 — lát A2 (2026-12-08).

Ca mẫu cùng hình học/tải với ca mẫu TCVN (lát A1/A4):
vách phẳng Lw=2500, tw=350, B30/C30, thép chu vi d12 a200
2 lớp, cover 25 (tới mặt ngoài thép ngang), Lb=500 mỗi đầu,
đai vùng biên d10 s100, DCM bật, L mục 4 = 5,75 m, ψ=0,8.
N=2528,65 kN, M_in=202,86, M_out=275,23, V_in=800, V_out=0.

Kỳ vọng tính tay (ghi rõ trong từng test):
- ACI special: dc N–M 0,4400; Ve=2308,8 (Ωv=2,22, ωv=1,3,
  ns=6), φVn=1671,3, dc cắt trong MP 1,3814 KHÔNG ĐẠT;
  cắt ngoài MP dc 0,0 ĐẠT; detailing ĐẠT.
- ACI ordinary: dc N–M 0,4400; dc cắt trong MP 0,4787 ĐẠT.
- EC2 DCM: dc N–M 0,7275; VEd=1200, VRd=1087,4,
  dc cắt trong MP 1,1036 KHÔNG ĐẠT; cắt ngoài MP dc 0,0 ĐẠT;
  detailing ĐẠT.
- EC2 DCM tắt: dc cắt trong MP 0,7357 ĐẠT.
- N–M TCVN + cắt TCVN + số cột không đổi (suite chung kiểm).
"""

import math

import pytest

from rc_column.aci_materials import ACIConcrete, ACISteel
from rc_column.ec2_materials import EC2Concrete, EC2Steel
from rc_column.materials import (CONCRETE_GRADES, STEEL_GRADES,
                                 ConcreteMaterial, SteelMaterial)
from rc_column.wall_engine import wall_tcvn_full
from rc_column.wall_engine_aci import wall_aci_full
from rc_column.wall_engine_ec2 import wall_ec2_full
from rc_column.wall_input import WallInput

LOADS = {"N": 2528.65, "M_in": 202.86, "M_out": 275.23,
         "V_in": 800.0, "V_out": 0.0, "T": 0.0}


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


def _aci():
    return ACIConcrete(30.0), ACISteel(500.0)


def _aci_sw():
    return ACISteel(500.0)


def _ec2():
    return EC2Concrete(30), EC2Steel(500.0)


def _ec2_sw():
    return EC2Steel(500.0)


# ---------------- ACI special (DCM bật, tường đặc biệt) ----------------

def test_aci_special_sample_nm():
    conc, steel = _aci()
    full = wall_aci_full(_winp(), conc, steel, loads=LOADS,
                         steel_sw=_aci_sw(), seismic_shear=True)
    assert full["std"] == "aci"
    assert full["ok"] is True
    assert full["ok_all"] == full["ok"]
    assert full["dc"] == pytest.approx(0.4400, abs=0.001)
    assert full["M_in_d"] == pytest.approx(203.4, abs=0.5)
    assert full["M_out_d"] == pytest.approx(314.8, abs=0.5)
    assert full["alpha_deg"] == pytest.approx(57.1, abs=0.2)
    assert full["M_capacity"] == pytest.approx(692.9, abs=1.0)
    assert full["BN"] == pytest.approx(5746.4, abs=1.0)
    assert full["slend"]["lambda_in"] == pytest.approx(6.4, abs=0.1)
    assert full["slend"]["lambda_out"] == pytest.approx(45.5, abs=0.1)
    assert full["slend"]["factor_in"] == pytest.approx(1.002, abs=0.005)
    assert full["slend"]["factor_out"] == pytest.approx(1.144, abs=0.005)


def test_aci_special_sample_shear_in():
    conc, steel = _aci()
    full = wall_aci_full(_winp(), conc, steel, loads=LOADS,
                         steel_sw=_aci_sw(), seismic_shear=True)
    sh = full["shear_in"]
    assert sh["seismic_applied"] is True
    assert sh["V_d"] == pytest.approx(2308.8, abs=1.0)
    assert sh["V_cap"] == pytest.approx(1671.3, abs=1.0)
    assert sh["dc"] == pytest.approx(1.3814, abs=0.002)
    assert sh["ok"] is False
    p = sh["parts"]
    assert p["Omega_v"] == pytest.approx(2.22, abs=0.01)
    assert p["omega_v"] == pytest.approx(1.3, abs=0.01)
    assert p["ns"] == 6
    assert p["Vn"] == pytest.approx(2228.45, abs=1.0)
    # Cap §11.5.4.2/§18.10.4.4 = 0,66·√f'c·Acv = 3163,2 kN (> Vn).
    assert p["Vn_cap"] == pytest.approx(3163.2, abs=1.0)


def test_aci_special_sample_shear_out_and_detailing():
    conc, steel = _aci()
    full = wall_aci_full(_winp(), conc, steel, loads=LOADS,
                         steel_sw=_aci_sw(), seismic_shear=True)
    sh = full["shear_out"]
    assert sh["V_d"] == pytest.approx(0.0, abs=1e-9)
    assert sh["dc"] == pytest.approx(0.0, abs=1e-9)
    assert sh["ok"] is True
    assert full["detailing"]["ok"] is True
    assert full["checks_included"] == ["N-M", "shear_in",
                                       "shear_out", "boundary",
                                       "detailing"]
    assert full["checks_pending"] == ["sliding"]
    assert full["boundary"]["ok"] is True  # A2b: §18.10.6.5
    assert full["sliding"]["ok"] is None


# ---------------- ACI ordinary / special + seismic tắt ----------------

def test_aci_ordinary_sample_shear():
    conc, steel = _aci()
    full = wall_aci_full(_winp(seismic_class="ordinary"), conc, steel,
                         loads=LOADS, steel_sw=_aci_sw(),
                         seismic_shear=True)
    assert full["dc"] == pytest.approx(0.4400, abs=0.001)
    sh = full["shear_in"]
    assert sh["seismic_applied"] is False
    assert sh["V_d"] == pytest.approx(800.0, abs=1e-9)
    assert sh["V_cap"] == pytest.approx(1671.3, abs=1.0)
    assert sh["dc"] == pytest.approx(0.4787, abs=0.002)
    assert sh["ok"] is True
    items = {it["key"]: it for it in full["detailing"]["items"]}
    assert items["rho_l"]["ok"] is True
    assert items["rho_t"]["ok"] is True
    assert items["spacing_v"]["ok"] is True
    # Ordinary: không có giới hạn rõ cho spacing ngang trong
    # §11.7 — mục này chỉ ghi nhận, không tính vào ok_detail.
    assert items["spacing_h"]["ok"] is None


def test_aci_special_seismic_off_no_ve():
    conc, steel = _aci()
    full = wall_aci_full(_winp(), conc, steel, loads=LOADS,
                         steel_sw=_aci_sw(), seismic_shear=False)
    sh = full["shear_in"]
    assert sh["seismic_applied"] is False
    assert sh["V_d"] == pytest.approx(800.0, abs=1e-9)
    assert sh["dc"] == pytest.approx(0.4787, abs=0.002)
    assert sh["ok"] is True


# ---------------- EC2 DCM bật / tắt ----------------

def test_ec2_dcm_sample_nm():
    conc, steel = _ec2()
    full = wall_ec2_full(_winp(), conc, steel, loads=LOADS,
                         steel_sw=_ec2_sw(), seismic_shear=True)
    assert full["std"] == "ec2"
    assert full["ok"] is True
    assert full["ok_all"] == full["ok"]
    assert full["dc"] == pytest.approx(0.7275, abs=0.001)
    assert full["M_in_d"] == pytest.approx(230.0, abs=0.5)
    assert full["M_out_d"] == pytest.approx(488.6, abs=0.5)
    assert full["alpha_deg"] == pytest.approx(64.8, abs=0.2)
    assert full["M_capacity"] == pytest.approx(626.3, abs=1.0)
    assert full["BN"] == pytest.approx(3476.0, abs=1.0)
    assert full["slend"]["lambda_lim"] == pytest.approx(32.1, abs=0.2)
    assert full["slend"]["factor_in"] == pytest.approx(1.0, abs=0.01)
    assert full["slend"]["factor_out"] == pytest.approx(1.616, abs=0.01)
    assert full["slend"]["Ncr_out"] == pytest.approx(7592.0, abs=5.0)


def test_ec2_dcm_sample_shear_in():
    conc, steel = _ec2()
    full = wall_ec2_full(_winp(), conc, steel, loads=LOADS,
                         steel_sw=_ec2_sw(), seismic_shear=True)
    sh = full["shear_in"]
    assert sh["seismic_applied"] is True
    assert sh["V_d"] == pytest.approx(1200.0, abs=1e-9)
    assert sh["V_cap"] == pytest.approx(1087.4, abs=1.0)
    assert sh["dc"] == pytest.approx(1.1036, abs=0.002)
    assert sh["ok"] is False
    p = sh["parts"]
    assert p["VRd_c"] == pytest.approx(613.0, abs=1.0)
    assert p["VRd_max"] == pytest.approx(4086.5, abs=1.0)
    assert p["VRd_s"] == pytest.approx(1087.4, abs=1.0)


def test_ec2_dcm_sample_shear_out_and_detailing():
    conc, steel = _ec2()
    full = wall_ec2_full(_winp(), conc, steel, loads=LOADS,
                         steel_sw=_ec2_sw(), seismic_shear=True)
    sh = full["shear_out"]
    assert sh["V_d"] == pytest.approx(0.0, abs=1e-9)
    assert sh["dc"] == pytest.approx(0.0, abs=1e-9)
    assert sh["ok"] is True
    assert full["detailing"]["ok"] is True
    assert full["checks_included"] == ["N-M", "shear_in",
                                       "shear_out", "boundary",
                                       "detailing"]
    assert full["checks_pending"] == ["sliding"]
    assert full["boundary"]["ok"] is True  # A2b + D3: EC2 không yêu cầu vùng biên (ε_edge=0,00126 ≤ 0,0035)
    assert full["sliding"]["ok"] is None


def test_ec2_seismic_off_shear():
    conc, steel = _ec2()
    full = wall_ec2_full(_winp(), conc, steel, loads=LOADS,
                         steel_sw=_ec2_sw(), seismic_shear=False)
    sh = full["shear_in"]
    assert sh["seismic_applied"] is False
    assert sh["V_d"] == pytest.approx(800.0, abs=1e-9)
    assert sh["dc"] == pytest.approx(0.7357, abs=0.002)
    assert sh["ok"] is True


# ---------------- Shape dict + smoke 6 loại + DXF ----------------

def test_aci_ec2_result_shape_matches_tcvn_keys():
    conc_t = ConcreteMaterial(CONCRETE_GRADES["B30"], 0.85)
    steel_t = SteelMaterial(STEEL_GRADES["CB500-V"], 1.0)
    ref = wall_tcvn_full(_winp(), conc_t, steel_t, loads=LOADS,
                         seismic_shear=True)
    conc_a, steel_a = _aci()
    fa = wall_aci_full(_winp(), conc_a, steel_a, loads=LOADS,
                       steel_sw=_aci_sw(), seismic_shear=True)
    conc_e, steel_e = _ec2()
    fe = wall_ec2_full(_winp(), conc_e, steel_e, loads=LOADS,
                       steel_sw=_ec2_sw(), seismic_shear=True)
    for key in ("dc", "ok", "ok_all", "boundary", "shear_in",
                "shear_out", "sliding", "detailing", "ok_detail",
                "checks_included", "checks_pending", "slend", "sec",
                "meta", "winp", "details", "M_in_d", "M_out_d",
                "Mx_d", "My_d", "Bx", "By", "BN", "alpha_deg",
                "Malpha", "M_capacity", "m2m3", "sigma_edge",
                "phi_L", "e0_in", "e0_out", "wall_section_type"):
        assert key in fa, f"ACI thiếu khóa {key}"
        assert key in fe, f"EC2 thiếu khóa {key}"
    # TCVN không đổi số (kiểm chéo tại chỗ, trước suite chung).
    assert ref["dc"] == pytest.approx(0.45907315723873987, rel=1e-9)
    assert ref["shear_in"]["dc"] == pytest.approx(
        0.6038785083332399, rel=1e-9)


@pytest.mark.parametrize("stype,kw", [
    ("rect", {}),
    ("barbell", {}),
    ("tee", dict(sec_bf=1500.0, sec_t=300.0)),
    ("ell", dict(sec_L1=2000.0, sec_L2=1800.0, sec_t=300.0)),
    ("c-core", dict(Lw=3000.0, sec_bf=1500.0, sec_t=300.0)),
    ("u-core", dict(Lw=3000.0, sec_bf=1500.0, sec_t=300.0)),
])
def test_aci_ec2_six_types_smoke(stype, kw):
    conc_a, steel_a = _aci()
    fa = wall_aci_full(_winp(section_type=stype, **kw), conc_a, steel_a,
                       loads=LOADS, steel_sw=_aci_sw(),
                       seismic_shear=True)
    assert math.isfinite(fa["dc"])
    assert fa["ok"] in (True, False)
    conc_e, steel_e = _ec2()
    fe = wall_ec2_full(_winp(section_type=stype, **kw), conc_e, steel_e,
                       loads=LOADS, steel_sw=_ec2_sw(),
                       seismic_shear=True)
    assert math.isfinite(fe["dc"])
    assert fe["ok"] in (True, False)
    # C/U ngoài MP giữ CHƯA KIỂM (Q1) ở cả 2 chuẩn.
    if stype in ("c-core", "u-core"):
        assert fa["shear_out"]["V_cap"] is None
        assert fe["shear_out"]["V_cap"] is None


def test_aci_ec2_dxf_smoke(tmp_path):
    import ezdxf

    doc = ezdxf.new("R2010")
    # Đơn vị mm ($INSUNITS=4): ezdxf.new mặc định $INSUNITS=6 (m)
    # -> read_dxf_section sẽ nhân ×1000 và lưới fiber bùng nổ.
    doc.header["$INSUNITS"] = 4
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (2500, 0), (2500, 350), (0, 350)],
                       close=True, dxfattribs={"layer": "BT"})
    for cx, cy in ((150, 175), (2350, 175), (1250, 175)):
        msp.add_circle((cx, cy), 6.0, dxfattribs={"layer": "THEP"})
    path = tmp_path / "wall.dxf"
    doc.saveas(str(path))
    from rc_column.dxf_import import build_polygon_section
    from rc_column.wall_section import single_dxf_outline
    from rc_column.dxf_import import read_dxf_section

    dxf = read_dxf_section(str(path))
    poly = single_dxf_outline(dxf.outlines)
    conc_a, steel_a = _aci()
    sec_a = build_polygon_section(dxf, conc_a, steel_a,
                                  fiber_step=10.0)
    assert sec_a.kind == "poly"
    conc_e, steel_e = _ec2()
    sec_e = build_polygon_section(dxf, conc_e, steel_e,
                                  fiber_step=10.0)
    assert sec_e.kind == "poly"


# ---------------- Batch Pier 1 combo mỗi chuẩn ----------------

def test_aci_ec2_batch_one_combo():
    from rc_column.etabs_import import EtabsForce
    from rc_column.wall_batch import run_wall_batch

    forces = [EtabsForce(story="F3", column="P1", case="ULS1",
                         case_type="Combination", station=0.0,
                         N=2528.65, Mx=275.23, My=202.86,
                         Q2=800.0, Q3=0.0, location="Bottom")]
    conc_a, steel_a = _aci()
    rows_a = run_wall_batch(_winp(), conc_a, steel_a, "aci", forces,
                            steel_sw=_aci_sw(),
                            calc=lambda loads, case_info,
                            seismic_shear: wall_aci_full(
                                _winp(), conc_a, steel_a, loads=loads,
                                case_info=case_info,
                                steel_sw=_aci_sw(),
                                seismic_shear=seismic_shear))
    assert len(rows_a) == 1
    assert rows_a[0]["dc_nm"] == pytest.approx(0.4400, abs=0.001)
    conc_e, steel_e = _ec2()
    rows_e = run_wall_batch(_winp(), conc_e, steel_e, "ec2", forces,
                            steel_sw=_ec2_sw(),
                            calc=lambda loads, case_info,
                            seismic_shear: wall_ec2_full(
                                _winp(), conc_e, steel_e, loads=loads,
                                case_info=case_info,
                                steel_sw=_ec2_sw(),
                                seismic_shear=seismic_shear))
    assert len(rows_e) == 1
    assert rows_e[0]["dc_nm"] == pytest.approx(0.7275, abs=0.001)


# ---------------- Bảng cắt + thẻ Chi tiết GUI (không cần Tk) ----------------

def test_gui_shear_rows_and_detail_sections_aci_ec2():
    from gui.wall_mixin import build_wall_shear_rows
    from rc_column.wall_detail import build_wall_detail_sections

    conc_a, steel_a = _aci()
    fa = wall_aci_full(_winp(), conc_a, steel_a, loads=LOADS,
                       steel_sw=_aci_sw(), seismic_shear=True)
    rows_a = build_wall_shear_rows(fa)
    assert any("αc" in lab for lab, _, _ in rows_a)
    assert any("φVn" in lab for lab, _, _ in rows_a)
    assert any("Ve, ACI 318-19" in v for _, v, _ in rows_a)
    secs_a = build_wall_detail_sections(fa)
    assert [s["num"] for s in secs_a] == [1, 2, 3, 4, 5, 6]
    assert any("ACI 318-19" in s["ref"] for s in secs_a)

    conc_e, steel_e = _ec2()
    fe = wall_ec2_full(_winp(), conc_e, steel_e, loads=LOADS,
                       steel_sw=_ec2_sw(), seismic_shear=True)
    rows_e = build_wall_shear_rows(fe)
    assert any("VRd,c" in lab for lab, _, _ in rows_e)
    assert any("1.5 VEd, EN 1998-1" in v for _, v, _ in rows_e)
    secs_e = build_wall_detail_sections(fe)
    assert [s["num"] for s in secs_e] == [1, 2, 3, 4, 5, 6]
    assert any("EC2" in s["ref"] or "EN 1992" in s["ref"]
               for s in secs_e)
