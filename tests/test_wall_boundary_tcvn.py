"""Kiểm chứng vùng biên vách TCVN (lát A1, v1) — TCVN 9386-1:2025 §5.4.3.4.

Mọi số kỳ vọng tính TAY trong test từ công thức chuẩn, không gọi
lại engine để lấy số rồi so với chính nó:
- νd = N/(Ac·Rb), Rb B30 γb=0,85 = 14,45 MPa; Ac mẫu 2500×350
  = 875000 mm² -> νd = N/12643,75 (N tính bằng kN).
- Trigger §5.4.3.4.2(12)(a): νd > 0,15; trần §5.4.3.4.1(2): νd ≤ 0,4.
- Lc ≥ max(0,15·Lw; 1,5·bw) (§5.4.3.4.2(6)); ρ ≥ 0,5% (§5.4.3.4.2(8)).
- Đai v1 user chốt: s ≤ min(bo/3; 125; 6·dbL), bo = tw − 2·(cover +
  tie_dia/2); đai ≥ 6 mm (§5.4.3.2.2(10P) qua (9)).
- bw ≥ 200 mm; Lc ≤ max(2·bw; 0,2·Lw) -> bw ≥ hs/15, ngược lại
  bw ≥ hs/10 (§5.4.3.4.2(10)).
- hcr = max(Lw; Hw/6), chặn min(2·Lw; hs) khi n ≤ 6, min(2·Lw; 2·hs)
  khi n ≥ 7 (§5.4.3.4.2(1)).
"""

import math
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from rc_column.materials import (CONCRETE_GRADES, STEEL_GRADES,
                                 ConcreteMaterial, SteelMaterial)
from rc_column.sections import bar_area
from rc_column.wall_boundary import check_wall_boundary_tcvn
from rc_column.wall_detail import build_wall_detail_sections
from rc_column.wall_engine import wall_tcvn_full
from rc_column.wall_input import WallInput

RB = 14.45          # B30, gamma_b = 0,85
AG = 875000.0       # 2500 x 350
NU = AG * RB / 1000.0   # 12643,75 -> nu_d = N_kN / NU


def _mats():
    return (ConcreteMaterial(CONCRETE_GRADES["B30"], 0.85),
            SteelMaterial(STEEL_GRADES["CB500-V"], 1.0))


def _winp(**kw):
    d = dict(h_story=3300.0, h_total=19800.0, Lb_left=500.0,
             Lb_right=500.0, cover=25.0, tie_dia_be=10.0,
             tie_s_be=100.0, tie_legs_be=2, be_dia=20.0,
             per_dia=12.0, steel_mode="perimeter")
    d.update(kw)
    return SimpleNamespace(**d)


def _end_bars(n, dia, u_end=-1250.0, step=50.0):
    """n thanh ở đầu trái (u âm) + n thanh ở đầu phải, cách mép
    50 mm rồi bước step (bước 50 để cả 10 thanh nằm gọn trong
    Lb 500 lẫn 600) — tọa độ (x, y, dia) khung canonical."""
    bars = []
    for i in range(n):
        u = u_end + 50.0 + i * step
        bars.append((u, 0.0, dia))
        bars.append((-u, 0.0, dia))
    return bars


def _call(winp, N, bars, Lw=2500.0, tw=350.0, seismic=True):
    conc, steel = _mats()
    return check_wall_boundary_tcvn(
        winp, conc, steel, N=N, Ag=Lw * tw, Lw=Lw, tw=tw, bars=bars,
        axis_in="x", rot_deg=0, u_min=-Lw / 2.0, u_max=Lw / 2.0,
        seismic=seismic)


def _passing_setup():
    """Cấu hình ĐẠT toàn bộ (tính tay): Lb 600, 10×d20 mỗi đầu,
    s = 90 ≤ min(290/3; 125; 6·20) = 96,67; ρ = 3141,6/(600·350)
    = 0,01496 ≥ 0,005; Lc_req 525 ≤ 600; bw 350 ≥ 220."""
    return _winp(Lb_left=600.0, Lb_right=600.0, tie_s_be=90.0)


# --- trigger νd (§5.4.3.4.2(12)(a)) ------------------------------------

def test_trigger_at_exactly_015_not_required():
    # N = 0,15 × 12643,75 = 1896,5625 kN -> νd = 0,15 đúng ngưỡng
    b = _call(_winp(), 1896.5625, _end_bars(4, 12))
    assert abs(b["nu_d"] - 0.15) < 1e-9
    assert b["required"] is False
    assert b["ok"] is True


def test_trigger_just_above_015_required():
    b = _call(_winp(), 1900.0, _end_bars(4, 12))
    assert b["nu_d"] > 0.15
    assert b["required"] is True


def test_nu_cap_passes_at_exactly_04():
    # N = 0,4 × 12643,75 = 5057,5 kN; cấu hình còn lại đều ĐẠT
    b = _call(_passing_setup(), 5057.5, _end_bars(10, 20))
    assert abs(b["nu_d"] - 0.4) < 1e-9
    assert b["nu_ok"] is True
    assert b["ok"] is True


def test_nu_cap_fails_above_04():
    b = _call(_passing_setup(), 6000.0, _end_bars(10, 20))
    assert b["nu_d"] > 0.4
    assert b["nu_ok"] is False
    assert b["ok"] is False


# --- Lc (§5.4.3.4.2(6)) ------------------------------------------------

def test_lc_req_tw_governs():
    # max(0,15·2500 = 375; 1,5·350 = 525) = 525
    b = _call(_winp(), 3000.0, _end_bars(10, 20))
    assert b["Lc_req"] == 525.0
    assert b["lc_ok"] is False  # Lb bố trí 500 < 525


def test_lc_req_lw_governs():
    # max(0,15·2500 = 375; 1,5·100 = 150) = 375 (tw mỏng 100)
    b = _call(_winp(), 3000.0, _end_bars(10, 20), Lw=2500.0, tw=100.0)
    assert b["Lc_req"] == 375.0


def test_lc_pass_when_lb_ge_req():
    b = _call(_passing_setup(), 3000.0, _end_bars(10, 20))
    assert b["lc_ok"] is True


# --- ρ vùng biên (§5.4.3.4.2(8)) ---------------------------------------

def test_rho_fails_with_4d12():
    # As = 4 × 113,10 = 452,39; ρ = 452,39/(500·350) = 0,002585 < 0,005
    b = _call(_winp(), 3000.0, _end_bars(4, 12))
    assert abs(b["As_be_left"] - 4 * bar_area(12.0)) < 1e-6
    assert abs(b["rho_be_left"] - 452.3893421169302 / 175000.0) < 1e-9
    assert b["rho_ok"] is False


def test_rho_passes_with_10d20():
    b = _call(_passing_setup(), 3000.0, _end_bars(10, 20))
    # As = 10 × 314,16 = 3141,59; ρ = 3141,59/(600·350) = 0,01496
    assert abs(b["rho_be_left"] - 10 * bar_area(20.0) / 210000.0) < 1e-9
    assert b["rho_ok"] is True


def test_rho_denominator_uses_provided_lb():
    # Cùng thép, Lb 500 vs 600 -> ρ tỉ lệ nghịch với Lb bố trí
    b500 = _call(_winp(), 3000.0, _end_bars(10, 20))
    b600 = _call(_passing_setup(), 3000.0, _end_bars(10, 20))
    assert abs(b500["rho_be_left"] / b600["rho_be_left"] - 600.0 / 500.0) < 1e-9


# --- đai (§5.4.3.2.2(11) qua (9); v1 user chốt chặt hơn) --------------

def test_tie_spacing_fails_with_d12():
    # bo = 350 − 2·(25+5) = 290; s_max = min(290/3; 125; 6·12) = 72
    b = _call(_winp(), 3000.0, _end_bars(4, 12))
    assert b["tie"]["bo"] == 290.0
    assert b["tie"]["dbL_min"] == 12.0
    assert abs(b["tie"]["s_max"] - 72.0) < 1e-9
    assert b["tie"]["s_ok"] is False  # s bố trí 100 > 72


def test_tie_spacing_passes_with_d20_s90():
    # s_max = min(290/3 = 96,67; 125; 120) = 96,67; s = 90 ĐẠT
    b = _call(_passing_setup(), 3000.0, _end_bars(10, 20))
    assert abs(b["tie"]["s_max"] - 290.0 / 3.0) < 1e-9
    assert b["tie"]["s_ok"] is True
    assert b["tie"]["ok"] is True


def test_tie_dia_below_6mm_fails():
    b = _call(_passing_setup(), 3000.0, _end_bars(10, 20))
    # đổi đai 10 -> 5 mm: dia_ok False, tie ok False, ρ/Lc vẫn ĐẠT
    w5 = _passing_setup()
    w5.tie_dia_be = 5.0
    b5 = _call(w5, 3000.0, _end_bars(10, 20))
    assert b5["tie"]["dia_ok"] is False
    assert b5["tie"]["ok"] is False
    assert b5["lc_ok"] is True and b5["rho_ok"] is True


# --- bw (§5.4.3.4.2(10)) ------------------------------------------------

def test_bw_hs15_branch_passes():
    # Lc_prov 500 ≤ max(2·350; 0,2·2500) = 700 -> bw ≥ 3300/15 = 220
    b = _call(_winp(), 3000.0, _end_bars(4, 12))
    assert abs(b["bw_req_hs"] - 220.0) < 1e-9
    assert b["bw_ok"] is True


def test_bw_hs10_branch_fails():
    # tw 250, Lc_prov 900 > max(2·250; 500) = 500 -> bw ≥ 3300/10 = 330
    w = _winp(Lb_left=900.0, Lb_right=900.0)
    b = _call(w, 3000.0, _end_bars(10, 20), Lw=2500.0, tw=250.0)
    assert abs(b["bw_req_hs"] - 330.0) < 1e-9
    assert b["bw_ok"] is False


def test_bw_below_200_fails():
    b = _call(_winp(), 3000.0, _end_bars(10, 20), Lw=2500.0, tw=180.0)
    assert b["bw_ok"] is False


# --- hcr (§5.4.3.4.2(1)) -------------------------------------------------

def test_hcr_6_storeys():
    # max(2500; 19800/6 = 3300) = 3300; chặn min(5000; 3300) = 3300
    b = _call(_winp(), 3000.0, _end_bars(10, 20))
    assert b["n_storeys"] == 6
    assert b["hcr"] == 3300.0


def test_hcr_7_storeys():
    # Hw 23100 -> n = 7; max(2500; 3850) = 3850; chặn min(5000; 6600)
    w = _winp(h_total=23100.0)
    b = _call(w, 3000.0, _end_bars(10, 20))
    assert b["n_storeys"] == 7
    assert b["hcr"] == 3850.0


def test_hcr_capped_by_storey_height():
    # Lw 6000 -> raw max(6000; 3300) = 6000 nhưng chặn min(12000; 3300)
    w = _winp(Lb_left=600.0, Lb_right=600.0)
    b = _call(w, 3000.0, _end_bars(10, 20), Lw=6000.0, tw=350.0)
    assert b["hcr"] == 3300.0


# --- DCM tắt / ωwd -------------------------------------------------------

def test_seismic_off_stays_pending():
    b = _call(_winp(), 3000.0, _end_bars(10, 20), seismic=False)
    assert b["required"] is False
    assert b["ok"] is None
    assert b["nu_ok"] is None


def test_omega_wd_floor_reported_prov_none():
    b = _call(_winp(), 3000.0, _end_bars(10, 20))
    assert b["omega_wd_req"] == 0.08
    assert b["omega_wd_prov"] is None  # v1b mới tính (cần μφ/q0)


# --- engine tích hợp: ca mẫu web ----------------------------------------

def _sample_loads(V_in=800.0):
    return {"N": 2528.65, "M_in": 202.86, "M_out": 275.23,
            "V_in": V_in, "V_out": 0.0, "T": 0.0}


def test_sample_wall_boundary_fails_as_expected():
    conc, steel = _mats()
    full = wall_tcvn_full(WallInput(), conc, steel,
                          loads=_sample_loads(), seismic_shear=True)
    b = full["boundary"]
    # νd = 2528,65/12643,75 = 0,19999209 -> bắt buộc bó; Lc_req 525 > Lb 500
    assert abs(b["nu_d"] - 2528.65 / 12643.75) < 1e-12
    assert b["required"] is True
    assert b["Lc_req"] == 525.0
    assert b["Lb_prov_left"] == 500.0 and b["Lb_prov_right"] == 500.0
    assert b["lc_ok"] is False
    # ρ: đếm độc lập từ sec.rebars (thép chu vi d12 trong Lb 500
    # mỗi đầu) — kỳ vọng khớp module, và < 0,005
    sec = full["sec"]
    as_l = sum(bar_area(r.dia) for r in sec.rebars if r.x <= -750.0)
    as_r = sum(bar_area(r.dia) for r in sec.rebars if r.x >= 750.0)
    assert abs(b["As_be_left"] - as_l) < 1e-6
    assert abs(b["As_be_right"] - as_r) < 1e-6
    assert b["rho_ok"] is False
    # đai: s_max 72 < s bố trí 100
    assert abs(b["tie"]["s_max"] - 72.0) < 1e-9
    assert b["tie"]["s_ok"] is False
    assert b["bw_ok"] is True
    assert b["ok"] is False
    assert "boundary" in full["checks_included"]
    assert "boundary" not in full["checks_pending"]


def test_sample_wall_nm_and_shear_unchanged():
    # Hồi quy: N–M và cắt KHÔNG đổi sau khi nối vùng biên
    conc, steel = _mats()
    full = wall_tcvn_full(WallInput(), conc, steel,
                          loads=_sample_loads(), seismic_shear=True)
    assert abs(full["dc"] - 0.45907315723873987) < 1e-9
    assert abs(full["shear_in"]["dc"] - 0.6038785) < 1e-6


def test_sample_wall_dcm_off_boundary_pending_nm_same():
    conc, steel = _mats()
    on = wall_tcvn_full(WallInput(), conc, steel,
                        loads=_sample_loads(), seismic_shear=True)
    off = wall_tcvn_full(WallInput(), conc, steel,
                         loads=_sample_loads(), seismic_shear=False)
    assert off["boundary"]["ok"] is None
    assert "boundary" in off["checks_pending"]
    assert "boundary" not in off["checks_included"]
    # D/C N–M giống hệt dù DCM bật hay tắt
    assert abs(off["dc"] - on["dc"]) < 1e-12


def test_sample_wall_passing_config_ok_true():
    # Lb 600 + thép biên 8×d20/đầu + đai s90 -> vùng biên ĐẠT
    conc, steel = _mats()
    w = WallInput()
    w.steel_mode = "boundary"
    w.be_Lb = 600.0
    w.Lb_left = 600.0
    w.Lb_right = 600.0
    w.be_dia = 20.0
    w.be_n_Lb = 4
    w.be_n_tw = 2
    w.tie_s_be = 90.0
    full = wall_tcvn_full(w, conc, steel,
                          loads=_sample_loads(), seismic_shear=True)
    b = full["boundary"]
    assert b["required"] is True
    assert b["lc_ok"] is True
    assert b["rho_ok"] is True
    assert b["tie"]["ok"] is True
    assert b["ok"] is True


# --- đa giác (T) + thuyết minh -------------------------------------------

def test_tee_poly_boundary_uses_gross_area():
    conc, steel = _mats()
    w = WallInput(section_type="tee", cover=28, dia_h=12,
                  per_dia=12, per_s=200, rot_deg=0,
                  Lw=2500, sec_bf=1500, sec_t=300)
    full = wall_tcvn_full(w, conc, steel,
                          loads={"N": 2000.0, "M_in": 800.0,
                                 "M_out": 200.0, "V_in": 0.0,
                                 "V_out": 0.0, "T": 0.0},
                          seismic_shear=True)
    b = full["boundary"]
    ag = float(full["sec"].gross_area)
    assert abs(b["nu_d"] - 2000.0 * 1000.0 / (ag * RB)) < 1e-9
    assert b["ok"] is not None
    assert "boundary" in full["checks_included"]


def test_detail_renders_boundary_and_pending():
    conc, steel = _mats()
    full = wall_tcvn_full(WallInput(), conc, steel,
                          loads=_sample_loads(), seismic_shear=True)
    secs = build_wall_detail_sections(full)
    s9 = [s for s in secs if s["num"] == 9][0]
    txt = "\n".join(str(c) for c in s9["cards"])
    assert "νd" in txt and "KHÔNG ĐẠT" in txt
    assert "5.4.3.4" in txt
    off = wall_tcvn_full(WallInput(), conc, steel,
                         loads=_sample_loads(), seismic_shear=False)
    secs_off = build_wall_detail_sections(off)
    s9_off = [s for s in secs_off if s["num"] == 9][0]
    txt_off = "\n".join(str(c) for c in s9_off["cards"])
    assert "CHƯA KIỂM" in txt_off
