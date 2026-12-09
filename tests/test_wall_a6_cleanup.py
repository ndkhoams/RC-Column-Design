"""Lát A6 — dọn tồn đọng tính toán, khóa sổ GĐ A (2026-12-09).

Mục 1 — Thống nhất ánh xạ (M2, M3) -> (M_in, M_out) giữa nhập tay
và batch theo đúng trục engine (``wall_loads_from_m2m3``):
trục "x" (phẳng/Barbell/T/L): M_in = M3, M_out = M2; trục "y"
(C/U, xoay 90/270°, DXF bbox cao): M_in = M2, M_out = M3.
Cắt giữ nguyên mọi loại: V_in = V2, V_out = V3.

BẢNG TRƯỚC/SAU (ca _mk dưới đây, cover 28, per d12 a200):
- C rot 0:    TCVN 0,156483 -> 0,183113 | ACI 0,137891 -> 0,163315
               | EC2 0,113917 -> 0,134964  (nhập tay cũ THIẾU, sai)
- U rot 0:    TCVN 0,178340 -> 0,262211 | ACI 0,152915 -> 0,230214
               | EC2 0,127044 -> 0,191103  (nhập tay cũ THIẾU, sai)
- C rot 90:   0,141322 / 0,127655 / 0,105611 (không đổi)
- Tee rot 90: TCVN 0,197900 -> 0,488013 | ACI 0,169511 -> 0,411870
               | EC2 0,142541 -> 0,376781  (nhập tay cũ THIẾU, sai)
- Tee rot 0:  0,181971 / 0,161025 / 0,133933 (không đổi)
- Barbell 270: TCVN 0,847109 -> 0,228142 | ACI 0,626356 -> 0,193121
               | EC2 0,673528 -> 0,163751  (nhập tay cũ THỪA, sai)
- Rect rot 0: 0,462955 / 0,443471 / 0,765745 (không đổi)
Cột "sau" = số batch (đúng) — nay nhập tay cũng ra số đó. Cắt
trong/ngoài MP không đổi ở mọi ca (chỉ N–M đổi).

Mục 2 — ``Section.gross_area`` trừ lỗ DXF (BT_HOLE): trước đây chỉ
cộng outline nên Ag tính thừa (875.000 thay vì 800.000 với lỗ
500×150); fiber concrete_area vốn đã trừ lỗ nên N–M TCVN/ACI
không đổi, EC2 đổi nhẹ qua điểm nén thuần N_Rd_max = (Ag−As)·fcd
(0,610308 -> 0,602975), cắt trong MP TCVN 0,417075 -> 0,413882
(σcp = N/A trên diện tích net). Không lỗ -> số cũ không đổi.

Mục 3 — Cắt ngoài MP dùng thép ngang 2 nhánh (quyết user
2026-10-25) cho CẢ 3 chuẩn; chỉ khi không có thép ngang
(dia_h = 0 hoặc s_h = 0) thì Qsw/Vs/VRd,s = 0 thật. Lựa chọn (a):
giữ nguyên hành vi + ghi chú đã có sẵn trong code 3 hàm ngoài MP
(wall_shear.py:718, wall_shear_aci_ec2.py:250/303) — không bịa
thép giằng xuyên dày, không thêm ô nhập.
"""
import math
from types import SimpleNamespace

import pytest

from rc_column.aci_checker import ACIConcrete, ACISteel
from rc_column.ec2_checker import EC2Concrete, EC2Steel
from rc_column.materials import (CONCRETE_GRADES, STEEL_GRADES,
                                 ConcreteMaterial, SteelMaterial)
from rc_column.sections import Section
from rc_column.wall_batch import (pier_to_wall_loads,
                                  wall_axis_in_for,
                                  wall_loads_from_m2m3)
from rc_column.wall_engine import wall_tcvn_full
from rc_column.wall_engine_aci import wall_aci_full
from rc_column.wall_engine_ec2 import wall_ec2_full
from rc_column.wall_input import WallInput
from rc_column.wall_section import _gen_perimeter

_CONC = ConcreteMaterial(CONCRETE_GRADES["B30"], 0.85)
_STEEL = SteelMaterial(STEEL_GRADES["CB500-V"], 1.0)
_SW = SteelMaterial(STEEL_GRADES["CB400-V"], 1.0)


# ----------------------------------------------------------------------
# Mục 1 — ánh xạ nhập tay == batch
# ----------------------------------------------------------------------

def _mk(st, kw, rot=0):
    """Fixture ca _mk (y hệt script chụp số trước A6)."""
    w = WallInput(section_type=st, cover=28, dia_h=12,
                  per_dia=12, per_s=200, rot_deg=rot)
    for k, v in kw.items():
        setattr(w, k, v)
    return w


def _run_all(w, loads):
    out = {}
    f = wall_tcvn_full(w, _CONC, _STEEL, loads=dict(loads))
    out["TCVN"] = (f["dc"], f["shear_in"]["dc"], f["shear_out"]["dc"])
    f = wall_aci_full(w, ACIConcrete(30.0), ACISteel(500.0),
                      loads=dict(loads), steel_sw=ACISteel(500.0))
    out["ACI"] = (f["dc"], f["shear_in"]["dc"], f["shear_out"]["dc"])
    f = wall_ec2_full(w, EC2Concrete(30), EC2Steel(500.0),
                      loads=dict(loads), steel_sw=EC2Steel(500.0))
    out["EC2"] = (f["dc"], f["shear_in"]["dc"], f["shear_out"]["dc"])
    return out


_CASES = [
    # (section_type, kw, rot, (N, M2, M3, V2, V3), dc batch đúng)
    ("c-core", dict(Lw=3000, sec_bf=1500, sec_lr=600, sec_t=300), 0,
     (3000.0, 600.0, 1000.0, 500.0, 100.0),
     {"TCVN": 0.183113, "ACI": 0.163315, "EC2": 0.134964}),
    ("u-core", dict(Lw=3000, sec_bf=1500, sec_t=300), 0,
     (3000.0, 400.0, 1200.0, 500.0, 100.0),
     {"TCVN": 0.262211, "ACI": 0.230214, "EC2": 0.191103}),
    ("c-core", dict(Lw=3000, sec_bf=1500, sec_lr=600, sec_t=300), 90,
     (3000.0, 600.0, 1000.0, 500.0, 100.0),
     {"TCVN": 0.141322, "ACI": 0.127655, "EC2": 0.105611}),
    ("tee", dict(Lw=2500, sec_bf=1500, sec_t=300), 90,
     (2000.0, 200.0, 800.0, 300.0, 50.0),
     {"TCVN": 0.488013, "ACI": 0.411870, "EC2": 0.376781}),
    ("tee", dict(Lw=2500, sec_bf=1500, sec_t=300), 0,
     (2000.0, 200.0, 800.0, 300.0, 50.0),
     {"TCVN": 0.181971, "ACI": 0.161025, "EC2": 0.133933}),
    ("barbell", dict(Lw=3000, tw=300, sec_bf=1000, sec_tf=450), 270,
     (3000.0, 1500.0, 300.0, 400.0, 80.0),
     {"TCVN": 0.228142, "ACI": 0.193121, "EC2": 0.163751}),
    ("rect", dict(Lw=2500, tw=350), 0,
     (2528.65, 275.23, 202.86, 800.0, 0.0),
     {"TCVN": 0.462955, "ACI": 0.443471, "EC2": 0.765745}),
]


def test_a6_axis_rule_spot():
    # Trục y (C/U, xoay 90/270°, DXF bbox cao): M_in = M2.
    assert wall_axis_in_for("c-core", 0) == "y"
    assert wall_axis_in_for("u-core", 180) == "y"
    assert wall_axis_in_for("tee", 90) == "y"
    assert wall_axis_in_for("barbell", 270) == "y"
    assert wall_axis_in_for("dxf", 0, bbox=(350.0, 2500.0)) == "y"
    # Trục x (phẳng/Barbell/T/L, C/U xoay 90/270°, DXF bbox rộng):
    # M_in = M3. Rect luôn "x" (engine hardcode, GUI ép rot 0).
    assert wall_axis_in_for("c-core", 90) == "x"
    assert wall_axis_in_for("tee", 0) == "x"
    assert wall_axis_in_for("barbell", 0) == "x"
    assert wall_axis_in_for("dxf", 0, bbox=(2500.0, 350.0)) == "x"
    assert wall_axis_in_for("rect", 90) == "x"
    loads = wall_loads_from_m2m3(1000.0, 600.0, 1000.0, 500.0, 100.0,
                                 section_type="c-core", rot_deg=0)
    assert loads["M_in"] == 600.0 and loads["M_out"] == 1000.0
    loads = wall_loads_from_m2m3(1000.0, 600.0, 1000.0, 500.0, 100.0,
                                 section_type="c-core", rot_deg=90)
    assert loads["M_in"] == 1000.0 and loads["M_out"] == 600.0
    # Cắt giữ nguyên mọi loại: V_in = V2, V_out = V3.
    assert loads["V_in"] == 500.0 and loads["V_out"] == 100.0


def test_a6_mapping_manual_equals_batch_all_types_rot():
    force = SimpleNamespace(N=3000.0, Mx=600.0, My=1000.0,
                            Q2=500.0, Q3=100.0, case="TH1")
    for st in ("rect", "barbell", "tee", "ell", "c-core", "u-core"):
        for rot in (0, 90, 180, 270):
            manual = wall_loads_from_m2m3(
                force.N, force.Mx, force.My, force.Q2, force.Q3,
                section_type=st, rot_deg=rot)
            batch = pier_to_wall_loads(force, st, rot)
            assert manual == batch, (st, rot, manual, batch)
    # DXF: bbox quyết trục (rộng -> x, cao -> y).
    for bbox, m_in in (((2500.0, 350.0), 1000.0),
                       ((350.0, 2500.0), 600.0)):
        manual = wall_loads_from_m2m3(
            force.N, force.Mx, force.My, force.Q2, force.Q3,
            section_type="dxf", rot_deg=0, bbox=bbox)
        batch = pier_to_wall_loads(force, "dxf", 0, bbox=bbox)
        assert manual == batch
        assert manual["M_in"] == m_in


def test_a6_engine_dc_manual_equals_batch():
    for st, kw, rot, (N, M2, M3, V2, V3), dc_ok in _CASES:
        w = _mk(st, kw, rot)
        force = SimpleNamespace(N=N, Mx=M2, My=M3, Q2=V2, Q3=V3,
                                case="TH1")
        manual = wall_loads_from_m2m3(N, M2, M3, V2, V3,
                                      section_type=st, rot_deg=rot)
        batch = pier_to_wall_loads(force, st, rot)
        assert manual == batch, (st, rot)
        r_man = _run_all(w, manual)
        r_bat = _run_all(w, batch)
        for std in ("TCVN", "ACI", "EC2"):
            assert r_man[std] == r_bat[std], (st, rot, std)
            # dc sau A6 = số batch đúng đã chụp trước (bảng đầu file).
            assert abs(r_man[std][0] - dc_ok[std]) < 1e-6, \
                (st, rot, std, r_man[std][0], dc_ok[std])


def _sample_winp(**kw):
    """Ca mẫu neo 2500×350 (y hệt test_wall_aci_ec2._winp)."""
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


_SAMPLE_LOADS = {"N": 2528.65, "M_in": 202.86, "M_out": 275.23,
                 "V_in": 800.0, "V_out": 0.0, "T": 0.0}


def test_a6_rect_sample_nm_unchanged():
    """Ca mẫu neo không đổi số sau A6 (rect, trục x)."""
    w = _sample_winp()
    f = wall_tcvn_full(w, _CONC, _STEEL, loads=dict(_SAMPLE_LOADS),
                       steel_sw=_SW)
    assert abs(f["dc"] - 0.459073) < 1e-6
    f = wall_aci_full(w, ACIConcrete(30.0), ACISteel(500.0),
                      loads=dict(_SAMPLE_LOADS),
                      steel_sw=ACISteel(500.0))
    assert abs(f["dc"] - 0.440039) < 1e-6
    f = wall_ec2_full(w, EC2Concrete(30), EC2Steel(500.0),
                      loads=dict(_SAMPLE_LOADS),
                      steel_sw=EC2Steel(500.0))
    assert abs(f["dc"] - 0.727458) < 1e-6


# ----------------------------------------------------------------------
# Mục 2 — gross_area trừ lỗ DXF
# ----------------------------------------------------------------------

def test_a6_gross_area_subtracts_holes():
    outline = [(0.0, 0.0), (2500.0, 0.0), (2500.0, 350.0), (0.0, 350.0)]
    hole = [(500.0, 100.0), (1000.0, 100.0),
            (1000.0, 250.0), (500.0, 250.0)]  # 500×150 = 75.000
    sec = Section(kind="poly", cx=2500.0, cy=350.0,
                  poly_verts=[outline], poly_holes=[hole])
    assert abs(sec.gross_area - 800000.0) < 1e-6
    sec2 = Section(kind="poly", cx=2500.0, cy=350.0,
                   poly_verts=[outline], poly_holes=[])
    assert abs(sec2.gross_area - 875000.0) < 1e-6
    sec3 = Section(kind="poly", cx=2500.0, cy=350.0,
                   poly_verts=[outline],
                   poly_holes=[hole, [(100.0, 100.0), (200.0, 100.0),
                                      (200.0, 200.0), (100.0, 200.0)]])
    assert abs(sec3.gross_area - (800000.0 - 10000.0)) < 1e-6
    assert abs(Section(kind="rect", cx=2500.0,
                       cy=350.0).gross_area - 875000.0) < 1e-6


def _dxf_winp(holes):
    bars = _gen_perimeter(2500, 350, 13, 12, 200, dia_h=12)[0]
    dxf_bars = [[x + 1250.0, y + 175.0, d] for x, y, d in bars]
    poly = [[0, 0], [2500, 0], [2500, 350], [0, 350]]
    w = WallInput(cover=28, dia_h=12, s_h=200, layers_h=2,
                  sw_steel_grade="CB400-V",
                  Lx_m=5.75, Ly_m=5.75, psi_x=0.8, psi_y=0.8,
                  section_type="dxf", dxf_poly=poly, dxf_holes=holes,
                  dxf_bars=dxf_bars, dxf_file="hole.dxf")
    return w


_HOLE = [[500, 100], [1000, 100], [1000, 250], [500, 250]]
_DXF_LOADS = {"N": 2528.65, "M_in": 202.86, "M_out": 275.23,
              "V_in": 800.0, "V_out": 0.0, "T": 0.0}


def test_a6_dxf_hole_engine_after():
    """Ca DXF có lỗ: Ag = 800.000; N–M TCVN/ACI không đổi (fiber đã
    trừ lỗ từ trước), EC2 0,610308 -> 0,602975, cắt TCVN
    0,417075 -> 0,413882 (số trước ở docstring đầu file)."""
    w = _dxf_winp([_HOLE])
    f = wall_tcvn_full(w, _CONC, _STEEL, loads=dict(_DXF_LOADS),
                       steel_sw=_SW)
    assert abs(f["sec"].gross_area - 800000.0) < 1e-6
    assert abs(f["dc"] - 0.450182) < 1e-6
    assert abs(f["shear_in"]["dc"] - 0.413882) < 1e-6
    f = wall_aci_full(w, ACIConcrete(30.0), ACISteel(500.0),
                      loads=dict(_DXF_LOADS),
                      steel_sw=ACISteel(500.0))
    assert abs(f["sec"].gross_area - 800000.0) < 1e-6
    assert abs(f["dc"] - 0.432217) < 1e-6
    assert abs(f["shear_in"]["dc"] - 0.478658) < 1e-6
    f = wall_ec2_full(w, EC2Concrete(30), EC2Steel(500.0),
                      loads=dict(_DXF_LOADS),
                      steel_sw=EC2Steel(500.0))
    assert abs(f["sec"].gross_area - 800000.0) < 1e-6
    assert abs(f["dc"] - 0.602975) < 1e-6
    assert abs(f["shear_in"]["dc"] - 0.736628) < 1e-6


def test_a6_dxf_no_hole_unchanged():
    """Hồi quy: DXF không lỗ -> số cũ không đổi."""
    w = _dxf_winp([])
    f = wall_tcvn_full(w, _CONC, _STEEL, loads=dict(_DXF_LOADS),
                       steel_sw=_SW)
    assert abs(f["sec"].gross_area - 875000.0) < 1e-6
    assert abs(f["dc"] - 0.442964) < 1e-6
    f = wall_aci_full(w, ACIConcrete(30.0), ACISteel(500.0),
                      loads=dict(_DXF_LOADS),
                      steel_sw=ACISteel(500.0))
    assert abs(f["dc"] - 0.415899) < 1e-6
    f = wall_ec2_full(w, EC2Concrete(30), EC2Steel(500.0),
                      loads=dict(_DXF_LOADS),
                      steel_sw=EC2Steel(500.0))
    assert abs(f["dc"] - 0.609008) < 1e-6


# ----------------------------------------------------------------------
# Mục 3 — cắt ngoài MP: thép ngang 2 nhánh; không thép -> Qsw/Vs = 0
# ----------------------------------------------------------------------

def _out_loads(v_out):
    loads = dict(_SAMPLE_LOADS)
    loads["V_out"] = v_out
    return loads


def test_a6_out_of_plane_sample_v300():
    """Ca mẫu neo, V_out = 300 kN: cả 3 chuẩn dùng thép ngang
    2φ12 a200 (Asw = 226,195 mm²) làm cốt cắt ngoài MP."""
    w = _sample_winp()
    f = wall_tcvn_full(w, _CONC, _STEEL, loads=_out_loads(300.0),
                       steel_sw=_SW)
    so = f["shear_out"]
    p = so["parts"]
    assert abs(p["Asw"] - 226.195) < 1e-3
    assert abs(p["qsw_arr"] - 280.0 * 226.195 / 200.0) < 1e-3
    assert abs(p["Qsw"] - 0.75 * p["qsw"] * p["C_opt"] / 1000.0) < 1e-3
    assert abs(p["Qcap2"] - (p["Qb"] + p["Qsw"])) < 1e-6
    assert abs(so["V_cap"] - 579.078) < 0.01
    assert abs(so["dc"] - 0.518065) < 1e-4
    assert "2026-10-25" in (so.get("note") or "")

    f = wall_aci_full(w, ACIConcrete(30.0), ACISteel(500.0),
                      loads=_out_loads(300.0),
                      steel_sw=ACISteel(500.0))
    so = f["shear_out"]
    p = so["parts"]
    assert abs(p["Asw"] - 226.195) < 1e-3
    assert abs(p["Av_s_prov"] - 226.195 / 200.0) < 1e-3
    assert p["Av_s_prov"] < p["Av_min_s"]  # 1,131 < 1,75
    assert p["has_min_shear"] is False
    assert abs(p["Vs"] - 226.195 * 500.0 * 307.0 / 200.0 / 1000.0) < 1e-3
    assert abs(p["Vc"] - 715.812) < 0.5
    assert abs(p["phi_Vn"] - 0.75 * (p["Vc"] + p["Vs"])) < 1e-3
    assert abs(so["V_cap"] - 667.062) < 0.01
    assert abs(so["dc"] - 0.449733) < 1e-4

    f = wall_ec2_full(w, EC2Concrete(30), EC2Steel(500.0),
                      loads=_out_loads(300.0),
                      steel_sw=EC2Steel(500.0))
    so = f["shear_out"]
    p = so["parts"]
    assert abs(p["Asw"] - 226.195) < 1e-3
    assert abs(p["Asw_s"] - 226.195 / 200.0) < 1e-3
    assert abs(p["Asl"] - 1696.46) < 0.01
    # VRd,c tay: max(0,12·k·(100·ρl·fck)^(1/3) + 0,15·σcp;
    #               vmin + 0,15·σcp) × bw·d — số hạng vmin thắng.
    k, rho_l, sig = p["k"], p["rho_l"], p["sigma_cp"]
    v1 = (0.12 * k * (100.0 * rho_l * 30.0) ** (1.0 / 3.0)
          + 0.15 * sig) * 2500.0 * 307.0 / 1000.0
    v2 = (p["vmin"] + 0.15 * sig) * 2500.0 * 307.0 / 1000.0
    assert abs(p["VRd_c"] - max(v1, v2)) < 1.0
    assert abs(p["VRd_c"] - 690.129) < 0.5
    assert p["VRd_s"] == 0.0  # VEd < VRd,c: không cần cốt đai
    assert abs(so["V_cap"] - 690.129) < 0.01
    assert abs(so["dc"] - 0.434701) < 1e-4


def test_a6_out_of_plane_no_steel():
    """Không thép ngang (dia_h = 0, s_h = 0): Qsw/Vs/VRd,s = 0 thật,
    chỉ còn khả năng bê tông (Qb/Vc/VRd,c)."""
    w = _sample_winp(dia_h=0, s_h=0)
    f = wall_tcvn_full(w, _CONC, _STEEL, loads=_out_loads(300.0),
                       steel_sw=_SW)
    so = f["shear_out"]
    assert so["parts"]["Asw"] == 0.0
    assert so["parts"]["Qsw"] == 0.0
    assert abs(so["V_cap"] - 718.330) < 0.01
    assert abs(so["dc"] - 0.417635) < 1e-4

    f = wall_aci_full(w, ACIConcrete(30.0), ACISteel(500.0),
                      loads=_out_loads(300.0),
                      steel_sw=ACISteel(500.0))
    so = f["shear_out"]
    assert so["parts"]["Av_s_prov"] == 0.0
    assert so["parts"]["Vs"] == 0.0
    assert abs(so["V_cap"] - 544.254) < 0.01
    assert abs(so["dc"] - 0.551213) < 1e-4

    f = wall_ec2_full(w, EC2Concrete(30), EC2Steel(500.0),
                      loads=_out_loads(300.0),
                      steel_sw=EC2Steel(500.0))
    so = f["shear_out"]
    assert so["parts"]["Asw_s"] == 0.0
    assert so["parts"]["VRd_s"] == 0.0
    assert abs(so["V_cap"] - 701.269) < 0.01
    assert abs(so["dc"] - 0.427796) < 1e-4
