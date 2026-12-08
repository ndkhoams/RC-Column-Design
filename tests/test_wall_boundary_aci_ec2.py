"""Kiểm chứng vùng biên vách ACI + EC2 (lát A2b) — ACI 318-19
§18.10.6, EN 1998-1 §5.4.3.4.2.

Mọi số kỳ vọng tính TAY từ công thức chuẩn / verify độc lập qua
_state_nom, không gọi lại engine để lấy số rồi so với chính nó:

ACI (§18.10.6, SI):
- Trigger §18.10.6.3: σ_max = N/Ag + M_in·y/I (đàn hồi, tiết diện
  gross, M gốc) > 0,2f'c. Ca mẫu: Ag = 875000 mm², I =
  2500³·350/12 = 4,557·10¹¹ mm⁴, y = 1250 mm -> σ = N/875 +
  M_in·0,002742 (N kN, M_in kN·m, σ MPa). N=2528,65/M=202,86 ->
  σ = 2,89 + 0,56 = 3,45 MPa = 0,115f'c (không kích hoạt).
  Ngưỡng 0,2f'c = 6,00 MPa tại N ≈ 4766 kN (M=202,86).
- c danh nghĩa §18.10.6.4(a) = max trên θ và θ+180° của trạng
  thái danh nghĩa tại (Pu, Mn), verify bằng _state_nom (Nn khớp
  Pu trong ~1%): ca mẫu c = 69,5 mm (γ = 89,4°, φ = 0,90);
  ca kích hoạt N=5000/M_in=1500/M_out=275,23 c = 218,3 mm
  (γ = 85,3°, φ = 0,77) -> Lb_req = max(218,3−250; 109,2) =
  109,2 mm; ca thuần trong MP N=9000/M_in=1500/M_out=0 c =
  1211,7 mm (γ = 0°, φ = 0,70) -> c/lw = 0,485 ≥ 3/8,
  Lb_req = max(961,7; 605,9) = 961,7 mm.
- (b) hu = h_story = 3300 mm (Ch.2) -> hu/16 = 206,25 mm.
- Table 18.10.6.5(b) vùng tới hạn (dbL = 12 mm): hàng 420 ->
  min(6·12; 150) = 72; hàng 550 -> min(5·12; 150) = 60;
  hàng 690 -> min(4·12; 150) = 48. fy=500 dùng hàng 550.
- §18.10.6.5(a): ngưỡng móc 0,083·λ·√f'c·Acv = 0,083·√30·
  875000/1000 = 397,9 kN; Vu mẫu = 800 kN >= ngưỡng -> cần móc.
- §18.10.6.5(b): giới hạn ρ = 2,8/fy = 0,560% (fy=500);
  ρ biên mẫu = 0,452% (không cần đai biên); thép biên d20 ->
  ρ = 1,795% (cần đai biên trên đoạn (a)).
- Ash Table 18.10.6.4(g) (hoop chữ nhật, Lb 500, bc1 = 440,
  bc2 = 290, Ag = 175000, Ach = 127600 mm²): yêu cầu
  max(0,3·(175000/127600−1)·30/500; 0,09·30/500) = 0,006687;
  bố trí 2 nhánh d10/s100: Ash/s = 1,571 mm²/mm -> tỉ lệ
  0,00357 (bc1) / 0,00542 (bc2) -> KHÔNG ĐẠT.

EC2 (EN 1998-1 §5.4.3.4.2, DCM):
- νd = N/(Ac·fcd) = N/17500 (N kN, fcd = 20 MPa); mẫu =
  0,1445 ≤ 0,4; νd = 0,4 đúng tại N = 7000 kN.
- Lc sàn (6) = max(0,15·Lw; 1,5·bw) = max(375; 525) = 525 mm.
- Đai (5.18): bo = min(440; 290) = 290 mm; s_max = min(145;
  175; 8·12 = 96) = 96 mm; hx ≤ 200 mm.
- D3 LÀM CỔNG (user chốt 2026-12-08): required chỉ khi ε_edge
  tại điểm thiết kế > εcu2 = 0,0035 (nghiêm ngặt). Máy PR chặn
  ε_top ≤ εcu2 nên điểm trong mặt không bao giờ vượt; điểm ngoài
  mặt sức bền (máy trả None) tính là kích hoạt (biến dạng cần để
  cân bằng đã vượt εcu2).
- ε_edge điểm thiết kế (máy parabola-rectangle): mẫu = 0,001259
  (xu = 128 mm, γ = 89,5°) -> D3 không kích hoạt -> không yêu cầu
  vùng biên (ok=True theo νd). Tải ×1,2 -> dc ≈ 1,024, ε_edge =
  0,0035 (lấy tại biên, cờ gần biên) -> đúng bằng ngưỡng nên KHÔNG
  kích hoạt. Tải ×1,3 (dc ≈ 1,197) và N=7000/8000 -> ngoài mặt,
  ε_edge=None -> D3 kích hoạt qua ngoài-mặt. Setup đạt (d20/Lb
  600/s90/4 nhánh) kích hoạt ở tải ×2,5 (dc ≈ 1,239, νd = 0,361).
- hcr = max(Lw; Hw/6) = 3300 mm (6 tầng, Hw = 19800 mm).
"""

import math
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from rc_column.aci_materials import ACIConcrete, ACISteel
from rc_column.ec2_materials import EC2Concrete, EC2Steel
from rc_column.wall_detail import build_wall_detail_sections
from rc_column.wall_engine_aci import wall_aci_full
from rc_column.wall_engine_ec2 import wall_ec2_full
from rc_column.wall_input import WallInput

LOADS = {"N": 2528.65, "M_in": 202.86, "M_out": 275.23,
         "V_in": 800.0, "V_out": 0.0, "T": 0.0}

# σ = N/875 + M_in·0,002742 (tay, xem docstring)
SIG_PER_M = 1250.0 / (2500.0 ** 3 * 350.0 / 12.0) * 1e6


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


def _item(bnd, key):
    for it in bnd.get("items", []):
        if it.get("key") == key:
            return it
    return None


def _sigma_hand(N, M_in):
    return N / 875.0 + M_in * SIG_PER_M


# ---------------- ACI: trigger §18.10.6.3 ----------------

def test_aci_sample_not_triggered():
    conc, steel = _aci()
    fa = wall_aci_full(_winp(), conc, steel, loads=LOADS,
                       steel_sw=_aci_sw(), seismic_shear=True)
    b = fa["boundary"]
    assert b["required"] is False
    assert b["ok"] is True
    assert b["sigma"] == pytest.approx(_sigma_hand(2528.65, 202.86),
                                       abs=0.02)
    assert b["sigma"] == pytest.approx(3.45, abs=0.02)
    assert b["sigma_02fc"] == pytest.approx(6.0, abs=0.01)
    # §18.10.6.5(a): Vu 800 >= 397,9 -> cần móc, app chưa kiểm.
    hooks = _item(b, "hooks")
    assert hooks is not None and hooks["ok"] is None
    assert "398" in hooks["note"]
    # §18.10.6.5(b): ρ 0,452% <= 0,560% -> không cần đai biên.
    rho = _item(b, "rho_65b")
    assert rho is not None and rho["ok"] is True
    assert b["rho_be"] == pytest.approx(0.00452, abs=0.0002)
    assert b["rho_be_max"] == pytest.approx(2.8 / 500.0, abs=1e-6)
    # Số N–M/cắt không đổi; chỉ còn trượt pending.
    assert fa["dc"] == pytest.approx(0.4400, abs=0.001)
    assert fa["shear_in"]["dc"] == pytest.approx(1.3814, abs=0.001)
    assert "boundary" in fa["checks_included"]
    assert fa["checks_pending"] == ["sliding"]


def test_aci_trigger_threshold_both_sides():
    conc, steel = _aci()
    # N=4760: σ = 5,44 + 0,56 = 5,9965 < 6,00 -> không kích hoạt.
    fa = wall_aci_full(_winp(), conc, steel,
                       loads=dict(LOADS, N=4760.0),
                       steel_sw=_aci_sw(), seismic_shear=True)
    assert fa["boundary"]["required"] is False
    assert fa["boundary"]["sigma"] == pytest.approx(5.9965, abs=0.01)
    # N=4800: σ = 5,49 + 0,56 = 6,04 > 6,00 -> kích hoạt.
    fa = wall_aci_full(_winp(), conc, steel,
                       loads=dict(LOADS, N=4800.0),
                       steel_sw=_aci_sw(), seismic_shear=True)
    assert fa["boundary"]["required"] is True
    assert fa["boundary"]["sigma"] == pytest.approx(6.0422, abs=0.01)


def test_aci_triggered_sample_items():
    conc, steel = _aci()
    fa = wall_aci_full(_winp(), conc, steel,
                       loads=dict(LOADS, N=5000.0, M_in=1500.0),
                       steel_sw=_aci_sw(), seismic_shear=True)
    b = fa["boundary"]
    assert b["required"] is True
    assert b["ok"] is False
    assert b["sigma"] == pytest.approx(9.83, abs=0.03)
    # (a) c danh nghĩa 218,3 mm -> Lb_req 109,2 mm <= 500 ĐẠT.
    assert b["c_nom"] == pytest.approx(218.3, abs=5.0)
    assert b["c_nom_phi"] == pytest.approx(0.77, abs=0.03)
    assert b["Lb_req"] == pytest.approx(109.2, abs=5.0)
    assert _item(b, "lb_len")["ok"] is True
    # (b) hu/16 = 206,25 mm <= 350 ĐẠT.
    assert b["hu_mm"] == pytest.approx(3300.0, abs=1.0)
    assert b["hu_16"] == pytest.approx(206.25, abs=0.01)
    assert _item(b, "b_hu16")["ok"] is True
    # (c) c/lw = 0,087 < 3/8 -> không áp dụng.
    assert b["c_lw"] == pytest.approx(0.087, abs=0.01)
    assert _item(b, "b_300")["ok"] is None
    # (d) vách chữ nhật -> không áp dụng.
    assert _item(b, "flange_d")["ok"] is None
    # (e) s_max = 60 mm (5·dbL = 60 chi phối) -> s=100 KHÔNG ĐẠT.
    tie = b["tie"]
    assert tie["s_max"] == pytest.approx(60.0, abs=1.0)
    assert tie["s_max_parts"]["table_max"] == pytest.approx(60.0,
                                                            abs=1.0)
    assert tie["s_max_parts"]["grade_row"] == "550"
    assert _item(b, "ties")["ok"] is False
    # (f) hx = 500 > min(350; 233) -> KHÔNG ĐẠT; chân đai 440 <= 700.
    assert tie["hx"] == pytest.approx(500.0, abs=1.0)
    assert tie["hx_max"] == pytest.approx(350.0 * 2.0 / 3.0, abs=1.0)
    assert tie["leg_prov"] == pytest.approx(440.0, abs=1.0)
    assert _item(b, "hx")["ok"] is False
    # (g) Ash yêu cầu 0,006687; bố trí 0,00357/0,00542 -> KHÔNG ĐẠT.
    ash = tie["ash"]
    assert ash["ok"] is False
    assert ash["reqs"]["left"]["req"] == pytest.approx(0.006687,
                                                      abs=0.0001)
    assert ash["reqs"]["left"]["prov_bc1"] == pytest.approx(0.00357,
                                                           abs=0.0002)
    assert ash["reqs"]["left"]["prov_bc2"] == pytest.approx(0.00542,
                                                           abs=0.0002)
    # (k) cover 25 <= 150 ĐẠT; (h)/(i)/(j) không input -> CHƯA KIỂM.
    assert _item(b, "horiz")["ok"] is True
    assert b["hcr"] == pytest.approx(3300.0, abs=1.0)


def test_aci_c_nominal_bisection_zone():
    # Thuần trong MP, N=9000/M_in=1500: lặp φ cũ dao động, cho
    # c=1441,5 mm sai (+21% Nn); chia đôi cho c=1211,7 mm.
    conc, steel = _aci()
    fa = wall_aci_full(_winp(), conc, steel,
                       loads=dict(LOADS, N=9000.0, M_in=1500.0,
                                  M_out=0.0),
                       steel_sw=_aci_sw(), seismic_shear=True)
    b = fa["boundary"]
    assert b["required"] is True
    assert b["c_nom"] == pytest.approx(1211.7, abs=15.0)
    assert b["c_lw"] == pytest.approx(0.485, abs=0.01)
    assert b["c300_applies"] is True
    assert b["b300_ok"] is True
    assert _item(b, "b_300")["ok"] is True
    # Lb_req = max(1211,7−250; 605,9) = 961,7 > 500 -> KHÔNG ĐẠT.
    assert b["Lb_req"] == pytest.approx(961.7, abs=15.0)
    assert _item(b, "lb_len")["ok"] is False


def test_aci_b_hu16_thin_thick():
    conc, steel = _aci()
    loads = dict(LOADS, N=5000.0, M_in=1500.0)
    # tw=200: b=200 < hu/16=206,25 -> (b) KHÔNG ĐẠT.
    fa = wall_aci_full(_winp(tw=200.0), conc, steel, loads=loads,
                       steel_sw=_aci_sw(), seismic_shear=True)
    assert fa["boundary"]["required"] is True
    assert _item(fa["boundary"], "b_hu16")["ok"] is False
    # tw=500: b=500 >= 206,25 -> (b) ĐẠT.
    fa = wall_aci_full(_winp(tw=500.0), conc, steel, loads=loads,
                       steel_sw=_aci_sw(), seismic_shear=True)
    assert fa["boundary"]["required"] is True
    assert _item(fa["boundary"], "b_hu16")["ok"] is True


def test_aci_table_18_10_6_5b_by_grade():
    conc_a = ACIConcrete(30.0)
    loads = dict(LOADS, N=5000.0, M_in=1500.0)
    # dbL = 12 mm: hàng 420 -> 72; hàng 550 -> 60; hàng 690 -> 48.
    for fy, row, expect in ((420.0, 420, 72.0),
                            (550.0, 550, 60.0),
                            (690.0, 690, 48.0)):
        fa = wall_aci_full(_winp(), conc_a, ACISteel(fy), loads=loads,
                           steel_sw=_aci_sw(), seismic_shear=True)
        tie = fa["boundary"]["tie"]
        assert tie["s_max_parts"]["grade_row"] == str(row)
        assert tie["s_max_parts"]["table_max"] == pytest.approx(
            expect, abs=1.0)
        assert tie["s_max"] == pytest.approx(expect, abs=1.0)
    # fy=500 (mẫu) dùng hàng 550, không phải hàng 420.
    fa = wall_aci_full(_winp(), conc_a, ACISteel(500.0), loads=loads,
                       steel_sw=_aci_sw(), seismic_shear=True)
    assert fa["boundary"]["tie"]["s_max_parts"]["grade_row"] == "550"


def test_aci_65b_rho_over_limit():
    # Thép biên d20: ρ = 1,795% > 2,8/fy = 0,560% -> cần đai biên.
    conc, steel = _aci()
    fa = wall_aci_full(_winp(steel_mode="boundary"), conc, steel,
                       loads=LOADS, steel_sw=_aci_sw(),
                       seismic_shear=True)
    b = fa["boundary"]
    assert b["required"] is False
    assert b["ok"] is False
    assert b["rho_be"] == pytest.approx(0.01795, abs=0.001)
    assert _item(b, "rho_65b")["ok"] is False
    # Đoạn (a) tính được (c danh nghĩa có) và Lb 500 đủ.
    assert b["Lb_req"] is not None and b["Lb_req"] <= 500.0
    assert _item(b, "lb_len_65b")["ok"] is True
    # Đai (b): s=100 <= Table 100 (tại giới hạn) nhưng hx=500 >
    # 350 -> KHÔNG ĐẠT.
    assert _item(b, "ties_65b")["ok"] is False
    assert b["tie"]["s_max"] == pytest.approx(100.0, abs=1.0)


def test_aci_hooks_not_needed_low_vu():
    conc, steel = _aci()
    fa = wall_aci_full(_winp(), conc, steel,
                       loads=dict(LOADS, V_in=300.0),
                       steel_sw=_aci_sw(), seismic_shear=True)
    hooks = _item(fa["boundary"], "hooks")
    assert hooks is not None and hooks["ok"] is True


def test_aci_gating_and_hcr():
    conc, steel = _aci()
    # Ordinary (không special) -> boundary ok=None, pending.
    fa = wall_aci_full(_winp(seismic_class="ordinary"), conc, steel,
                       loads=LOADS, steel_sw=_aci_sw(),
                       seismic_shear=True)
    assert fa["boundary"]["ok"] is None
    assert "boundary" in fa["checks_pending"]
    # DCM/cờ cắt tắt -> boundary ok=None, pending.
    fa = wall_aci_full(_winp(), conc, steel, loads=LOADS,
                       steel_sw=_aci_sw(), seismic_shear=False)
    assert fa["boundary"]["ok"] is None
    assert "boundary" in fa["checks_pending"]
    # hcr theo hw/Lw: Hw=19800 -> 3300; Hw=2500 -> 2500.
    fa = wall_aci_full(_winp(), conc, steel, loads=LOADS,
                       steel_sw=_aci_sw(), seismic_shear=True)
    assert fa["boundary"]["hcr"] == pytest.approx(3300.0, abs=1.0)
    fa = wall_aci_full(_winp(h_total=2500.0), conc, steel,
                       loads=LOADS, steel_sw=_aci_sw(),
                       seismic_shear=True)
    assert fa["boundary"]["hcr"] == pytest.approx(2500.0, abs=1.0)
    # hw/lw = 1,6 < 2 -> (c) không áp dụng (dù đã kích hoạt).
    fa = wall_aci_full(_winp(h_total=4000.0), conc, steel,
                       loads=dict(LOADS, N=5000.0, M_in=1500.0),
                       steel_sw=_aci_sw(), seismic_shear=True)
    assert fa["boundary"]["hw_lw"] == pytest.approx(1.6, abs=0.01)
    assert _item(fa["boundary"], "b_300")["ok"] is None


# ---------------- EC2: §5.4.3.4.2 ----------------

def test_ec2_sample():
    # D3 làm cổng (user chốt 2026-12-08): ε_edge mẫu = 0,001259
    # ≤ εcu2 = 0,0035 -> KHÔNG yêu cầu vùng biên; ok=True theo νd
    # (mirror TCVN not-required); Lc/ρ/đai không kiểm (ok=None).
    conc, steel = _ec2()
    fe = wall_ec2_full(_winp(), conc, steel, loads=LOADS,
                       steel_sw=_ec2_sw(), seismic_shear=True)
    b = fe["boundary"]
    assert b["required"] is False
    assert b["ok"] is True
    # νd = 2528,65/17500 = 0,1445 <= 0,4 ĐẠT.
    assert b["nu_d"] == pytest.approx(0.1445, abs=0.001)
    assert _item(b, "nu")["ok"] is True
    assert b["hcr"] == pytest.approx(3300.0, abs=1.0)
    # Lc sàn 525 > Lb 500, ρ 0,452% < 0,5%, đai s_max 96 < 100:
    # các hạng này chỉ được kiểm khi D3 kích hoạt -> ok=None.
    assert b["Lc_req"] == pytest.approx(525.0, abs=1.0)
    assert _item(b, "lc_floor")["ok"] is None
    assert b["rho_be"] == pytest.approx(0.00452, abs=0.0002)
    assert _item(b, "rho")["ok"] is None
    tie = b["tie"]
    assert tie["ok"] is None
    # Sàn đai vẫn tính được để ghi nhận (s_max 96), nhưng hx
    # không kiểm khi D3 không kích hoạt.
    assert tie["s_max"] == pytest.approx(96.0, abs=1.0)
    assert tie["hx"] is None
    assert _item(b, "ties")["ok"] is None
    # ωwd bố trí chưa tính (hoãn v1b); D3 không kích hoạt.
    assert b["omega_wd_prov"] is None
    assert b["eps_edge"] == pytest.approx(0.001259, abs=0.00005)
    assert b["xu_design"] == pytest.approx(128.1, abs=3.0)
    assert b["eps_trigger_d3"] is False
    assert b["eps_beyond_surface"] is False
    assert "D3 không kích hoạt" in b["note"]
    # Số N–M/cắt không đổi; boundary đã tính (ok khác None) nên
    # chỉ còn trượt pending.
    assert fe["dc"] == pytest.approx(0.7275, abs=0.001)
    assert fe["shear_in"]["dc"] == pytest.approx(1.1036, abs=0.001)
    assert "boundary" in fe["checks_included"]
    assert fe["checks_pending"] == ["sliding"]


def test_ec2_nu_d_threshold():
    conc, steel = _ec2()
    # N=7000 -> νd = 0,4 đúng -> ĐẠT (<=). Điểm ngoài mặt sức bền
    # (dc = 1,094) -> D3 kích hoạt qua ngoài-mặt; Lc/ρ/đai mẫu
    # vẫn rớt nên ok=False.
    fe = wall_ec2_full(_winp(), conc, steel,
                       loads=dict(LOADS, N=7000.0),
                       steel_sw=_ec2_sw(), seismic_shear=True)
    assert fe["boundary"]["nu_d"] == pytest.approx(0.4, abs=1e-9)
    assert _item(fe["boundary"], "nu")["ok"] is True
    assert fe["boundary"]["eps_edge"] is None
    assert fe["boundary"]["eps_trigger_d3"] is True
    assert fe["boundary"]["eps_beyond_surface"] is True
    assert fe["boundary"]["required"] is True
    assert fe["boundary"]["ok"] is False
    # N=8000 -> νd = 0,457 > 0,4 -> KHÔNG ĐẠT.
    fe = wall_ec2_full(_winp(), conc, steel,
                       loads=dict(LOADS, N=8000.0),
                       steel_sw=_ec2_sw(), seismic_shear=True)
    assert fe["boundary"]["nu_d"] == pytest.approx(0.4571, abs=0.001)
    assert _item(fe["boundary"], "nu")["ok"] is False
    assert fe["boundary"]["eps_trigger_d3"] is True
    assert fe["boundary"]["ok"] is False


def test_ec2_passing_setup():
    # Thép biên d20 + Lb 600 + đai s90 + 4 nhánh: ĐẠT toàn bộ
    # hạng bắt buộc (νd 0,3612; Lc 525 <= 600; ρ 1,604% >= 0,5%;
    # s_max 96 >= 90; hx = 600/3 = 200 <= 200). Tải mẫu ×2,5 để
    # D3 kích hoạt (điểm ngoài mặt sức bền, dc ≈ 1,239): tải mẫu
    # ×1,0 không kích hoạt D3 (ε_edge = 0,00104 với thép biên d20).
    conc, steel = _ec2()
    loads = {k: v * 2.5 for k, v in LOADS.items()
             if k in ("N", "M_in", "M_out")}
    loads.update({"V_in": 800.0, "V_out": 0.0, "T": 0.0})
    fe = wall_ec2_full(_winp(steel_mode="boundary", Lb_left=600.0,
                             Lb_right=600.0, tie_s_be=90.0,
                             tie_legs_be=4),
                       conc, steel, loads=loads,
                       steel_sw=_ec2_sw(), seismic_shear=True)
    b = fe["boundary"]
    assert b["required"] is True
    assert b["eps_trigger_d3"] is True
    assert b["eps_beyond_surface"] is True
    assert b["ok"] is True
    assert _item(b, "lc_floor")["ok"] is True
    assert _item(b, "rho")["ok"] is True
    assert _item(b, "ties")["ok"] is True
    assert b["tie"]["hx"] == pytest.approx(200.0, abs=1.0)
    assert fe["dc"] == pytest.approx(1.2393, abs=0.01)


def test_ec2_near_boundary_d3():
    # Tải ×1,2 -> dc ≈ 1,024 (điểm nằm ngoài mặt PR trong 5%):
    # ε_edge lấy tại biên = εcu2 = 0,0035, ghi "gần biên".
    # Đúng bằng ngưỡng nên KHÔNG kích hoạt (D3: > nghiêm ngặt)
    # -> không yêu cầu vùng biên, ok=True theo νd.
    conc, steel = _ec2()
    loads = {k: v * 1.2 for k, v in LOADS.items()
             if k in ("N", "M_in", "M_out")}
    loads.update({"V_in": 800.0, "V_out": 0.0, "T": 0.0})
    fe = wall_ec2_full(_winp(), conc, steel, loads=loads,
                       steel_sw=_ec2_sw(), seismic_shear=True)
    assert fe["dc"] == pytest.approx(1.0236, abs=0.01)
    b = fe["boundary"]
    assert b["eps_edge"] == pytest.approx(0.0035, abs=0.00005)
    assert b["eps_trigger_d3"] is False  # bằng, không vượt
    assert b["eps_beyond_surface"] is False
    assert b["required"] is False
    assert b["ok"] is True
    assert "gần biên" in _item(b, "eps_d3")["note"]


def test_ec2_d3_triggered_beyond_surface():
    # Tải mẫu ×1,3 -> dc ≈ 1,197: điểm ngoài mặt sức bền PR
    # (máy trả None) -> D3 kích hoạt qua ngoài-mặt; thép mẫu rớt
    # cả 3 hạng Lc/ρ/đai nên ok=False.
    conc, steel = _ec2()
    loads = {k: v * 1.3 for k, v in LOADS.items()
             if k in ("N", "M_in", "M_out")}
    loads.update({"V_in": 800.0, "V_out": 0.0, "T": 0.0})
    fe = wall_ec2_full(_winp(), conc, steel, loads=loads,
                       steel_sw=_ec2_sw(), seismic_shear=True)
    assert fe["dc"] == pytest.approx(1.1965, abs=0.01)
    b = fe["boundary"]
    assert b["eps_edge"] is None
    assert b["eps_trigger_d3"] is True
    assert b["eps_beyond_surface"] is True
    assert b["required"] is True
    assert b["ok"] is False
    assert _item(b, "nu")["ok"] is True  # νd = 0,1878 <= 0,4
    assert _item(b, "lc_floor")["ok"] is False  # 525 > 500
    assert _item(b, "rho")["ok"] is False  # 0,452% < 0,5%
    assert _item(b, "ties")["ok"] is False  # s_max 96 < 100
    assert "D3 kích hoạt" in b["note"]


def test_ec2_flange_exempt_tee():
    conc, steel = _ec2()
    fe = wall_ec2_full(_winp(section_type="tee",
                             sec_bf=1500.0, sec_t=300.0),
                       conc, steel, loads=LOADS,
                       steel_sw=_ec2_sw(), seismic_shear=True)
    b = fe["boundary"]
    # Cánh trái bf=300 > hs/15=220 và lf=1000 > hs/5=660 -> miễn
    # (7) đầu trái. Nhưng D3 không kích hoạt (ε_edge = 0,00023)
    # nên không yêu cầu vùng biên cả 2 đầu; ok=True theo νd.
    assert b["flange_exempt_left"] is True
    assert b["required"] is False
    assert b["ok"] is True
    assert b["eps_trigger_d3"] is False
    assert "miễn" in _item(b, "flange_exempt")["note"]
    assert "đầu miễn (7) không kiểm" in _item(b, "rho")["note"]
    assert "D3 không kích hoạt" in _item(b, "rho")["note"]
    # xu (5.21) đầu trái: 111,7 mm, <= sâu cánh sau spalling 270 mm
    # -> nhánh dùng (5.20) với bề rộng cánh. Tay: (νd+ωv)·lw·bc/bo
    # = (0,0337+0,00918)·2500·1500/1440 = 111,7 mm.
    xu = b["xu_521"]["per_end"]["left"]
    assert xu["xu"] == pytest.approx(111.7, abs=2.0)
    assert xu["branch_520"] is True


def test_ec2_gating():
    conc, steel = _ec2()
    fe = wall_ec2_full(_winp(), conc, steel, loads=LOADS,
                       steel_sw=_ec2_sw(), seismic_shear=False)
    assert fe["boundary"]["ok"] is None
    assert "boundary" in fe["checks_pending"]


# ---------------- Tích hợp: 6 loại + DXF + batch + thẻ Chi tiết ----------------

@pytest.mark.parametrize("stype,kw", [
    ("rect", {}),
    ("barbell", {}),
    ("tee", dict(sec_bf=1500.0, sec_t=300.0)),
    ("ell", dict(sec_L1=2000.0, sec_L2=1800.0, sec_t=300.0)),
    ("c-core", dict(Lw=3000.0, sec_bf=1500.0, sec_t=300.0)),
    ("u-core", dict(Lw=3000.0, sec_bf=1500.0, sec_t=300.0)),
])
def test_boundary_six_types_smoke(stype, kw):
    conc_a, steel_a = _aci()
    fa = wall_aci_full(_winp(section_type=stype, **kw), conc_a, steel_a,
                       loads=LOADS, steel_sw=_aci_sw(),
                       seismic_shear=True)
    assert fa["boundary"]["ok"] in (True, False, None)
    assert fa["boundary"]["items"]
    conc_e, steel_e = _ec2()
    fe = wall_ec2_full(_winp(section_type=stype, **kw), conc_e, steel_e,
                       loads=LOADS, steel_sw=_ec2_sw(),
                       seismic_shear=True)
    assert fe["boundary"]["ok"] in (True, False, None)
    assert fe["boundary"]["items"]


def test_boundary_dxf_smoke(tmp_path):
    import ezdxf

    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4  # mm (mặc định 6 = m -> bùng lưới)
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (2500, 0), (2500, 350), (0, 350)],
                       close=True, dxfattribs={"layer": "BT"})
    for cx, cy in ((150, 175), (2350, 175), (1250, 175)):
        msp.add_circle((cx, cy), 6.0, dxfattribs={"layer": "THEP"})
    path = tmp_path / "wall.dxf"
    doc.saveas(str(path))
    from rc_column.dxf_import import build_polygon_section
    from rc_column.dxf_import import read_dxf_section
    from rc_column.wall_section import single_dxf_outline

    dxf = read_dxf_section(str(path))
    poly = single_dxf_outline(dxf.outlines)
    assert poly is not None
    conc_a, steel_a = _aci()
    sec_a = build_polygon_section(dxf, conc_a, steel_a,
                                  fiber_step=10.0)
    assert sec_a.kind == "poly"
    conc_e, steel_e = _ec2()
    sec_e = build_polygon_section(dxf, conc_e, steel_e,
                                  fiber_step=10.0)
    assert sec_e.kind == "poly"


def test_boundary_batch_one_combo():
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


def test_detail_sections_boundary_card():
    from rc_column.wall_detail import build_wall_detail_sections

    conc_a, steel_a = _aci()
    fa = wall_aci_full(_winp(), conc_a, steel_a, loads=LOADS,
                       steel_sw=_aci_sw(), seismic_shear=True)
    secs_a = build_wall_detail_sections(fa)
    assert [s["num"] for s in secs_a] == [1, 2, 3, 4, 5, 6]
    sec6 = [s for s in secs_a if s["num"] == 6][0]
    card_a = [c for c in sec6["cards"] if c["title"] == "Vùng biên"][0]
    assert card_a["result"] == "ĐẠT"
    assert any("§18.10.6.3" in ln for ln in card_a["lines"])
    assert not any("lát A2b" in ln for ln in card_a["lines"])

    conc_e, steel_e = _ec2()
    fe = wall_ec2_full(_winp(), conc_e, steel_e, loads=LOADS,
                       steel_sw=_ec2_sw(), seismic_shear=True)
    secs_e = build_wall_detail_sections(fe)
    sec6 = [s for s in secs_e if s["num"] == 6][0]
    card_e = [c for c in sec6["cards"] if c["title"] == "Vùng biên"][0]
    # D3 không kích hoạt với tải mẫu -> không yêu cầu vùng biên.
    assert card_e["result"] == "ĐẠT"
    assert any("D3" in ln for ln in card_e["lines"])
    assert any("không kích hoạt" in ln for ln in card_e["lines"])
    assert not any("lát A2b" in ln for ln in card_e["lines"])
