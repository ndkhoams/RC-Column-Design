"""Vùng biên vách ACI 318-19 (§18.10.6) + EC2/EN 1998-1 (§5.4.3.4.2)
— lát A2b (2026-12-08).

MẪU KIẾN TRÚC: theo rc_column/wall_boundary.py (TCVN v1) — dict kết
quả, gating theo cờ kháng chấn, kết luận RIÊNG từng phần (Q2:
ok_all giữ = ok N–M, không gộp), items có mandatory/ok/note, hạng
không có input -> CHƯA KIỂM (ok=None, không tính vào ok).

ĐIỀU KHOẢN (đã đối chiếu văn bản thật; trích đoạn ở
goals/.../files/):
- ACI 318M-19 SI: §18.10.6.1/.2/.3/.4/.5 + Table 18.10.6.4(g) +
  Table 18.10.6.5(b); §18.7.5.2/.3 (đai kháng chấn); §25.7.2.2
  (đường kính đai); §18.10.5.2 (bề rộng cánh hiệu dụng).
- EN 1998-1:2004 §5.4.3.4.2(1)-(9) + §5.4.3.4.1(2) (νd ≤ 0,4) +
  §5.4.3.2.2(9)/(11) (ωwd ≥ 0,08; s ≤ min{bo/2; 175; 8dbL}).

QUYẾT ĐỊNH ĐÃ CHỐT (không mở lại):
- D4: ACI CHỈ dùng tiêu chí ứng suất §18.10.6.3, KHÔNG dùng tiêu
  chí chuyển vị §18.10.6.2, không nhập δu/hw.
- Gating như TCVN v1: ACI chỉ tính khi seismic_class = "special"
  VÀ seismic_shear bật; EC2 chỉ tính khi DCM bật. Tắt -> ok=None,
  ở lại checks_pending.
- Q2: kết luận vùng biên riêng; ok_all = ok N–M.

ĐIỂM KỸ THUẬT ĐÃ CHỐT BẰNG VĂN BẢN (ghi rõ trong code từng chỗ):
- hu (ACI Ch.2): "laterally unsupported height at extreme
  compression fiber of wall or wall pier, equivalent to lu for
  compression members" -> chiều cao thông thủy tầng = h_story
  (3300 mm mẫu) -> hu/16 = 206,25 mm. Dùng L = 5750 mm sẽ cho
  359,4 mm > tw 350 và đổi kết luận nên KHÔNG dùng L.
- c danh nghĩa ACI §18.10.6.4(a): chiều cao vùng nén LỚN NHẤT
  tại (Pu, Mn danh nghĩa) — KHÔNG phải c_neutral tại điểm B
  (điểm B trên đường cong φ-giảm) và KHÔNG phải c tại điểm thiết
  kế. Lấy từ đường cong NOMINAL (φ=1) bằng lặp φ trên
  boundary_fine (mức thiết kế Nd = φ·Pu, lặp φ từ eps_t; khi
  lặp điểm cố định dao động trong vùng chuyển tiếp φ thì chia
  đôi trên h(φ)=φ_new−φ — xem _c_nominal_aci; na trả về là
  c_nominal) — cùng mẫu với _mpr_at_N (capacity/φ) trong
  wall_engine_aci.py. Lấy max trên θ và θ+180° ("largest").
  Verify bằng _state_nom: N danh nghĩa khớp Pu trong ~1%
  (ca mẫu c=69,5 mm; ca kích hoạt N=5000/M=1500 c=218,3 mm;
  ca N=9000/M=1500 thuần trong MP c=1211,7 mm).
- Table 18.10.6.5(b): fy=500 không có trong bảng (chỉ 420/550/
  690) -> dùng hàng 550 (bảo thủ hơn: min(5db; 150) ở vùng tới
  hạn). Quy tắc chung: fy ≤ 420 -> hàng 420; 420 < fy ≤ 550 ->
  hàng 550; fy > 550 -> hàng 690. Riêng §18.7.5.3(b)/(c) chỉ có
  Grade 420 (6db) / Grade 550 (5db): fy > 420 dùng 5db.
- λ (ACI): app không có input bê tông nhẹ -> λ = 1,0 (ghi rõ).
- "Single critical section" §18.10.6.4(c): app chỉ mô hình 1
  tiết diện lăng trụ suốt chiều cao (không có input đổi tiết
  diện) -> coi là 1 mặt cắt tới hạn duy nhất (giả định của app,
  ghi rõ).
- hx: khoảng cách lớn nhất giữa 2 thanh dọc ĐƯỢC KẸP kề nhau
  (R18.7.5.2: "largest value of xi") — TÍNH DỌC CHIỀU DÀI vùng
  biên (hướng Lb) theo số nhánh đai (tie_legs_be): hoop kẹp 2
  thanh góc + (legs-2) giằng phân bố đều dọc Lb. Hướng QUA
  CHIỀU DÀY không tính vào hx (quy ước áp dụng của app, ghi
  rõ): 2 lớp thép qua chiều dày chỉ kẹp cách nhau ~b, luôn vượt
  200/233 mm dù bố trí đúng; giới hạn chân đai ≤ 2b
  (§18.10.6.4(f)) mới là điều khoản khống chế hướng này. Cự ly
  2 lớp qua chiều dày được báo riêng dạng info ở hạng hx/đai;
  cần input giằng 2 phương ở lát sau mới kiểm chặt được.
- Ash Table 18.10.6.4(g): Ash = số nhánh × A_đai cho mỗi phương
  (hoop 2 nhánh đúng cả 2 phương; legs > 2 giả định đủ nhánh
  cho phương đang kiểm). Ag = Lb·b, Ach = bc1·bc2 (R18.10.6.4).
- EC2 — D3 LÀM CỔNG (user chốt 2026-12-08): vùng biên EC2 chỉ
  yêu cầu khi ε_edge tại điểm thiết kế > εcu2 = 0,0035 (nghiêm
  ngặt) VÀ DCM bật VÀ không miễn hết cả 2 đầu theo (7). Lưu ý
  điều khoản §5.4.3.4.2 KHÔNG có trigger này: (2) là độ cong dẻo
  yêu cầu μφ (cần q0 — hoãn v1b); (6) lấy xu tại ĐỘ CONG CỰC
  HẠN, εcu2 là biến dạng spalling. D3 là quyết định của user,
  ghi rõ là cổng của app, không phải điều khoản. Hệ quả: tường
  ĐẠT N–M thì ε_edge gần như luôn < εcu2 nên cổng hiếm khi mở.
  Máy PR chặn ε_top ≤ εcu2 nên trạng thái trong mặt không bao giờ
  vượt ngưỡng; điểm ngoài mặt sức bền (không có trạng thái cân
  bằng nào với ε ≤ εcu2 — máy trả None) tính là kích hoạt, vì
  biến dạng cần để cân bằng đã vượt εcu2 (tường đã vượt sức bền
  danh nghĩa). Điểm đúng bằng εcu2 (gần biên, cờ approx) KHÔNG
  kích hoạt (ngưỡng > nghiêm ngặt).
- ε_edge tại điểm thiết kế (EC2): khối chữ nhật §3.1.7(3) CHỈ
  có nghĩa tại εcu2 (khối áp đủ ứng suất fcd dù biến dạng ~0 —
  tính thử cho Mpar ~3097 kN·m tại ε_top→0, vượt xa khả năng
  danh nghĩa ~700 kN·m) nên KHÔNG dùng khối chữ nhật cho điểm
  trong. Dùng biểu đồ parabola-rectangle EN 1992-1-1 §3.1.7(1)
  (n=2, ε_c2=0,002, εcu2=0,0035, fck ≤ 50) trên cùng lưới fiber
  của EC2Capacity + thép clip ±fyd (trừ ứng suất bê tông tại
  vị trí thép khi nén, cùng quy ước với solver) rồi giải cân
  bằng (γ, ε_top, na) bằng chặt đôi lồng nhau + nội suy dây
  cung qua bước nhảy fiber (cùng quy ước với _state_at_N_fine).
  γ khởi từ trạng thái biên tại N_t (boundary_fine), KHÔNG từ
  hướng moment φ (vách 2500×350 rất dị hướng: γ* ≈ 89,5° trong
  khi φ = 64,8°). Verify: PR tại trạng thái biên B khớp solver
  khối trong ~1% (N 3522,8 vs 3476; M 737,7 vs 742,4); điểm
  thiết kế ca mẫu giải ra N/M khớp target (M3 lệch 0,8 kN·m).
  Gần biên (dc≈1): mặt PR nhỏ hơn mặt khối ~0,5% nên điểm
  dc=1 (khối) nằm ngoài mặt PR — khi đó lấy ε_edge = εcu2 với
  cờ at_boundary_approx (tỉ lệ vượt ≤ 5%).
- ωwd đầy đủ (5.20) + Lc theo biến dạng (6): HOÃN như TCVN v1b
  (cần μφ/q0, app chưa có input); v1 chỉ kiểm sàn Lc ≥
  max(0,15·Lw; 1,5·bw) + báo ωwd_prov chưa tính.
- (5.21) xu cho vách có cánh: tính khi xác định được bc/bo;
  nếu xu > sâu cánh sau spalling thì "general method" -> CHƯA
  KIỂM (không bịa).

PHẠM VI: cả 6 loại tiết diện + DXF, nhập tay + batch Pier.
Không đổi số N–M/cắt/ρmin; không đụng PDF, không đụng TCVN.
"""

import math

import numpy as np

from .sections import bar_area

# Parabola-rectangle EN 1992-1-1 §3.1.7(1), fck <= 50 MPa.
EC2_EPS_C2 = 0.002
EC2_EPS_CU2 = 0.0035
EC2_N_PAR = 2.0


def _rot_vec(x, y, deg):
    rad = math.radians(float(deg or 0))
    c, s = math.cos(rad), math.sin(rad)
    return (x * c - y * s, x * s + y * c)


def _norm_bars(rebars):
    out = []
    for rb in (rebars or []):
        try:
            x = float(getattr(rb, "x", 0.0) or 0.0)
            y = float(getattr(rb, "y", 0.0) or 0.0)
            d = float(getattr(rb, "dia", 0.0) or 0.0)
        except Exception:
            continue
        if d > 0:
            out.append((x, y, d))
    return out


def _bar_uv(bars, axis_in, rot_deg):
    """Thép -> (u, v, dia) trong khung đã xoay, u = trục trong MP."""
    out = []
    for (x, y, d) in bars:
        rx, ry = _rot_vec(x, y, rot_deg)
        u = rx if str(axis_in) == "x" else ry
        v = ry if str(axis_in) == "x" else rx
        out.append((u, v, d))
    return out


def _end_widths(sec, axis_in, rot_deg, u_min, u_max, tw):
    """Bề rộng ngoài MP (b) tại 2 đầu vách = "width of the flexural
    compression zone" (§18.10.6.4(b), gồm cánh nếu có; R18.10.6.2:
    đầu có cánh lấy bằng bề rộng cánh hiệu dụng, đầu không cánh
    lấy bằng dày tường). Rect -> (tw, tw). Đa giác/DXF -> v-extent
    của đa giác tại u_min/u_max (đã xoay)."""
    if getattr(sec, "kind", "rect") != "poly":
        return float(tw), float(tw)
    verts = (getattr(sec, "poly_verts", None) or [[]])[0] or []
    if not verts:
        return float(tw), float(tw)
    uv = []
    for (vx, vy) in verts:
        rx, ry = _rot_vec(vx, vy, rot_deg)
        u = rx if str(axis_in) == "x" else ry
        v = ry if str(axis_in) == "x" else rx
        uv.append((u, v))
    out = []
    for u_e in (u_min, u_max):
        vs = [v for (u, v) in uv if abs(u - u_e) <= 1e-6]
        if not vs:
            # đa giác không trực giao / không có đỉnh đúng tại mép:
            # lấy v-extent của các đỉnh gần mép nhất (1 mm).
            near = [v for (u, v) in uv if abs(u - u_e) <= 1.0]
            vs = near if near else [v for (_u, v) in uv]
        out.append(max(vs) - min(vs) if vs else float(tw))
    return float(out[0]), float(out[1])


def _flange_depths(stype, winp, rot_deg):
    """Sâu cánh (dọc tường) tại 2 đầu (u_min, u_max), theo tham số
    loại tiết diện (khung canonical, xem _poly_* trong
    wall_section.py). Trả (d_left, d_right); None = không xác
    định được (DXF). Rect/Ell: 0 (không có cánh ở đầu).
    Barbell: Tf/Tf2; Tee: cánh ở đầu canonical x0 (t ở đó, 0 ở
    đầu thân); C/U: t ở cả 2 đầu. Khi sec_sym (mặc định) 2 đầu
    bằng nhau nên quy tắc xoay chỉ quan trọng khi không đối xứng.
    """
    st = str(stype or "rect")
    rot = int(rot_deg or 0) % 360
    first_is_min = rot in (0, 90)
    if st == "rect":
        return 0.0, 0.0
    if st == "barbell":
        tf = float(getattr(winp, "sec_tf", 0.0) or 0.0)
        tf2 = float(getattr(winp, "sec_tf2", tf) or tf)
        return (tf, tf2) if first_is_min else (tf2, tf)
    if st == "tee":
        t = float(getattr(winp, "sec_t", 0.0) or 0.0)
        return (t, 0.0) if first_is_min else (0.0, t)
    if st == "ell":
        return 0.0, 0.0
    if st in ("c-core", "u-core"):
        t = float(getattr(winp, "sec_t", 0.0) or 0.0)
        return t, t
    return None, None  # dxf / loại lạ: không xác định được cánh


def _boundary_bars(uvs, u_min, u_max, Lb_left, Lb_right):
    """Thép dọc trong 2 vùng biên: u <= u_min+Lb_left (trái) và
    u >= u_max-Lb_right (phải). Trả (As_left, As_right,
    bars_left, bars_right) với bars là (u, v, dia)."""
    bl, br = [], []
    for (u, v, d) in uvs:
        if u <= u_min + float(Lb_left) + 1e-9:
            bl.append((u, v, d))
        if u >= u_max - float(Lb_right) - 1e-9:
            br.append((u, v, d))
    as_l = sum(bar_area(d) for (_u, _v, d) in bl)
    as_r = sum(bar_area(d) for (_u, _v, d) in br)
    return as_l, as_r, bl, br


def _rho_be(As, Lb, b):
    den = float(Lb) * float(b)
    return (float(As) / den) if den > 0 else 0.0


def _hcr(Lw, h_total, h_story):
    """hcr = max(Lw; Hw/6), chặn (5.19b) như TCVN v1: n ≤ 6 ->
    min(2·Lw; hs); n ≥ 7 -> min(2·Lw; 2·hs)."""
    hw = float(h_total)
    hs = float(h_story)
    n = int(round(hw / hs)) if hs > 0 else 0
    raw = max(float(Lw), hw / 6.0)
    cap = min(2.0 * float(Lw), hs if n <= 6 else 2.0 * hs)
    return min(raw, cap), raw, n


def _core_dims(Lb, b, cover, tie_dia):
    """Kích thước lõi giam (tới tim đai): bc1 (dọc tường), bc2
    (ngang dày), bo = min(bc1; bc2) — "minimum dimension of the
    concrete core (to the centreline of the hoops)"."""
    c = float(cover) + float(tie_dia) / 2.0
    bc1 = max(0.0, float(Lb) - 2.0 * c)
    bc2 = max(0.0, float(b) - 2.0 * c)
    return bc1, bc2, min(bc1, bc2)


def _hx(legs, Lb, b):
    """hx = khoảng cách lớn nhất giữa 2 thanh dọc được kẹp kề nhau
    DỌC CHIỀU DÀI vùng biên (R18.7.5.2: largest xi). Giả định của
    app (không có input vị trí giằng): hoop kẹp 2 thanh góc +
    (legs-2) giằng phân bố đều dọc Lb. Hướng QUA CHIỀU DÀY
    không tính vào hx: 2 lớp thép qua chiều dày chỉ có thể kẹp
    cách nhau ~b (vách tw=350 -> ~264-350 mm), luôn vượt giới
    hạn 200/233 mm dù bố trí đúng — giới hạn chân đai ≤ 2b
    (§18.10.6.4(f)) mới là điều khoản khống chế hướng này; cự
    ly 2 lớp qua chiều dày được báo riêng dạng info ở hạng hx/
    đai (cần input giằng 2 hướng sau này mới kiểm chặt được).
    legs < 2 -> coi như 2."""
    n_leg = max(2, int(legs or 2))
    hx_len = float(Lb) / max(1, n_leg - 1)
    return hx_len, hx_len


def _items_ok(items):
    mand = [it for it in items if it.get("mandatory")]
    if not mand:
        return None
    vals = [it.get("ok") for it in mand]
    if all(v is True for v in vals):
        return True
    if any(v is False for v in vals):
        return False
    return None


def _grade_row_aci(fy):
    """Hàng Table 18.10.6.5(b) + hệ số db §18.7.5.3 theo grade.
    fy=500 không có trong bảng -> hàng 550 (bảo thủ). Trả
    (grade, db_factor, table_crit, table_other) với db_factor
    cho §18.7.5.3 (chỉ có Grade 420: 6db / Grade 550: 5db)."""
    fy = float(fy or 0.0)
    if fy <= 420.0:
        return "420", 6.0, ("crit", 6.0, 150.0), ("other", 8.0, 200.0)
    if fy <= 550.0:
        return "550", 5.0, ("crit", 5.0, 150.0), ("other", 6.0, 150.0)
    return "690", 5.0, ("crit", 4.0, 150.0), ("other", 6.0, 150.0)


def _table_18_10_6_5b(fy, dbL):
    """Spacing đứng tối đa vùng tới hạn (critical region — kiểm
    tại chân vách) theo Table 18.10.6.5(b): min(k·db; 150).
    db = đường kính thanh dọc chịu uốn nhỏ nhất."""
    _g, _df, crit, _other = _grade_row_aci(fy)
    _tag, k, cap = crit
    return min(k * float(dbL), cap)


def _tie_dia_min_25_7_2_2(dbL_max):
    """§25.7.2.2: đai ≥ No.10 (10 mm) với thép dọc ≤ No.32
    (32 mm); ≥ No.13 (13 mm) với thép dọc ≥ No.36 hoặc bó."""
    return 13.0 if float(dbL_max) >= 36.0 else 10.0


# ---------------------------------------------------------------- ACI

def _c_nominal_aci(cap, Pu, theta_deg, tied=True):
    """c danh nghĩa tại (Pu, Mn): lặp φ trên boundary_fine.

    boundary_fine(Nd, θ) trả trạng thái biên THIẾT KẾ tại Nd
    (N danh nghĩa = Nd/φ). Muốn trạng thái danh nghĩa tại Pu thì
    Nd = φ·Pu với φ của chính trạng thái đó -> tìm φ* sao cho
    φ(εt(Nd=φ*·Pu)) = φ*. Lặp điểm cố định thường hội tụ sau
    1-3 lần; khi nó DAO ĐỘNG (vùng chuyển tiếp φ, εt quanh
    [εy; 0,005] — đã gặp ở Pu=9000, θ=0°: lặp kẹp giữa φ=0,65
    và φ≈0,82, trạng thái cuối sai Nn tới +21%) thì chia đôi
    trên h(φ)=φ_new(φ)−φ (h giảm đơn điệu: Nd lớn -> nén sâu
    -> εt nhỏ -> φ_new nhỏ; h(0,65)≥0, h(0,90)≤0). Trả
    (c, gamma_deg, phi, eps_t) hoặc None (không tìm được trạng
    thái: Pu ngoài miền danh nghĩa / solver không có nghiệm).
    Dùng boundary_fine (bản fine như aci_neutral_axis_at_N dùng
    cho c tại B), KHÔNG dùng boundary_fast (nội suy lưới thô
    lệch tới 2,2% ở N).
    """
    try:
        from .aci_materials import phi_factor
    except Exception:
        return None
    if Pu is None or not math.isfinite(Pu):
        return None
    eps_y = float(getattr(cap.steel, "eps_y", 0.0) or 0.0)

    def _phi_at(phi_try):
        """φ(εt) của trạng thái biên thiết kế tại Nd=φ_try·Pu.
        Trả (φ_new, state) hoặc (None, None)."""
        try:
            b = cap._exact.boundary_fine(phi_try * Pu, float(theta_deg))
        except Exception:
            return None, None
        if b is None:
            return None, None
        try:
            phi_new = phi_factor(max(float(b.get("eps_t", 0.0)), 0.0),
                                 eps_y, tied)
        except Exception:
            return None, None
        na = b.get("na")
        if na is None or (not math.isfinite(float(na))):
            return None, None
        return float(phi_new), b

    def _pack(b, phi_new):
        return (float(b["na"]), float(b.get("gamma_deg", 0.0)),
                float(phi_new), float(b.get("eps_t", 0.0)))

    # --- lặp điểm cố định (thường hội tụ 1-3 lần) ---
    phi = 0.65
    best = None
    converged = False
    for _ in range(50):
        phi_new, b = _phi_at(phi)
        if b is None:
            return None
        best = _pack(b, phi_new)
        if abs(phi_new - phi) < 1e-12:
            converged = True
            break
        phi = phi_new
    if not converged:
        # --- chia đôi trên h(φ) = φ_new(φ) − φ ---
        lo, hi = 0.65, 0.90
        glo, _ = _phi_at(lo)
        ghi, _ = _phi_at(hi)
        if glo is None or ghi is None:
            return None
        if glo - lo < 0 or ghi - hi > 0:
            return None
        best = None
        for _ in range(25):
            mid = 0.5 * (lo + hi)
            gm, b = _phi_at(mid)
            if b is None:
                return None
            best = _pack(b, gm)
            if hi - lo < 1e-7:
                break
            if gm - mid > 0:
                lo = mid
            elif gm - mid < 0:
                hi = mid
            else:
                break
        phi_star = 0.5 * (lo + hi)
        _pn, b = _phi_at(phi_star)
        if b is not None:
            best = _pack(b, _pn)
    if best is None:
        return None
    c, gamma_deg, phi_v, eps_t = best
    if c <= 0:
        return None
    return {"c": c, "gamma_deg": gamma_deg, "phi": phi_v,
            "eps_t": eps_t}


def _pending_aci(winp, note):
    return {"std": "aci", "required": False, "criterion": None,
            "seismic": False, "sigma": None, "sigma_02fc": None,
            "sigma_015fc": None, "c_nom": None, "c_nom_gamma_deg": None,
            "c_nom_phi": None, "Lb_req": None, "Lb_req_left": None,
            "Lb_req_right": None,
            "Lb_prov_left": float(getattr(winp, "Lb_left", 0.0) or 0.0),
            "Lb_prov_right": float(getattr(winp, "Lb_right", 0.0) or 0.0),
            "lc_ok": None, "hu_mm": None, "hu_16": None,
            "b_left": None, "b_right": None, "b_ok": None,
            "c_lw": None, "hw_lw": None, "c300_applies": None,
            "b300_ok": None, "rho_be_left": None, "rho_be_right": None,
            "rho_be": None, "rho_be_max": None, "rho_ok": None,
            "vu": None, "vu_hook_threshold": None,
            "hooks_needed": None, "horiz_end_gap": None,
            "horiz_end_ok": None, "tie": {"ok": None},
            "items": [], "ok": None, "note": note}


def check_wall_boundary_aci(winp, conc, steel, *, cap, sec, N, M_in,
                            V_in, Ag, Lw, tw, Ig_in, d_edge, sigma_edge,
                            alpha_solver_deg, c_neutral, axis_in,
                            rot_deg, u_min, u_max, stype, fyt_MPa,
                            seismic):
    """Vùng biên ACI 318-19 §18.10.6 cho 1 tổ hợp.

    conc: ACIConcrete (fc); steel: ACISteel thép dọc (fy);
    fyt_MPa: fy thép đai vùng biên; cap: ACICapacity (c danh
    nghĩa); sigma_edge: σ mép đàn hồi đã tính ở engine (N, M_in
    gốc, tiết diện gross); alpha_solver_deg: hướng moment thiết
    kế θ; c_neutral: c tại điểm B (chỉ ghi nhận); seismic: True
    = special + seismic_shear. Đơn vị: kN, kN·m, mm, MPa.
    """
    fc = float(getattr(conc, "fc", 0.0) or 0.0)
    fy = float(getattr(steel, "fy", 0.0) or 0.0)
    fyt = float(fyt_MPa or 0.0) or fy
    Lb_l = float(getattr(winp, "Lb_left", 0.0) or 0.0)
    Lb_r = float(getattr(winp, "Lb_right", 0.0) or 0.0)
    cover = float(getattr(winp, "cover", 0.0) or 0.0)
    tie_dia = float(getattr(winp, "tie_dia_be", 0.0) or 0.0)
    tie_s = float(getattr(winp, "tie_s_be", 0.0) or 0.0)
    tie_legs = int(getattr(winp, "tie_legs_be", 2) or 2)
    h_story = float(getattr(winp, "h_story", 0.0) or 0.0)
    h_total = float(getattr(winp, "h_total", 0.0) or 0.0)
    dia_h = float(getattr(winp, "dia_h", 0.0) or 0.0)

    if not seismic:
        return _pending_aci(
            winp, "Vùng biên ACI: không tính — chỉ áp cho tường đặc "
            "biệt (seismic_class special) khi cờ kháng chấn bật; "
            "ok=None, ở lại checks_pending.")
    if fc <= 0 or Ag <= 0 or Lw <= 0:
        return _pending_aci(winp, "Vùng biên ACI: lỗi dữ liệu "
                            "(fc/Ag/Lw không hợp lệ).")

    sig = float(sigma_edge) if sigma_edge is not None else float("nan")
    sig_02 = 0.2 * fc
    sig_015 = 0.15 * fc
    required = bool(math.isfinite(sig) and sig > sig_02)
    # b tại 2 đầu (gồm cánh nếu có) + sâu cánh
    b_l, b_r = _end_widths(sec, axis_in, rot_deg, u_min, u_max, tw)
    fl_l, fl_r = _flange_depths(stype, winp, rot_deg)
    # thép dọc trong vùng biên + ρ
    uvs = _bar_uv(_norm_bars(getattr(sec, "rebars", []) or []),
                  axis_in, rot_deg)
    as_l, as_r, _bl, _br = _boundary_bars(uvs, u_min, u_max, Lb_l, Lb_r)
    rho_l = _rho_be(as_l, Lb_l, b_l)
    rho_r = _rho_be(as_r, Lb_r, b_r)
    rho_be = max(rho_l, rho_r)
    # Cự ly 2 lớp thép qua chiều dày (info riêng, không tính vào
    # hx — xem docstring _hx).
    _vs = [v for (_u, v, _d) in _bl] + [v for (_u, v, _d) in _br]
    v_gap = (max(_vs) - min(_vs)) if len(set(round(v, 3)
                                             for v in _vs)) >= 2 else None
    # dbL cho đai: đường kính thép dọc TRONG vùng biên (các thanh
    # được đai kẹp — cùng quy ước TCVN v1); fallback toàn bộ thép
    # khi vùng biên không có thanh.
    _be_dias = ([d for (_u, _v, d) in _bl]
                + [d for (_u, _v, d) in _br])
    _all_dias = [d for (_u, _v, d) in uvs]
    _use_dias = _be_dias if _be_dias else _all_dias
    dbL_min = min(_use_dias) if _use_dias else None
    dbL_max = max(_use_dias) if _use_dias else None
    # hcr (thông tin, như TCVN v1)
    hcr, _hcr_raw, n_st = _hcr(Lw, h_total, h_story)
    hw_lw = (float(h_total) / float(Lw)) if Lw > 0 else float("inf")
    # hu Ch.2 = h_story (chiều cao thông thủy tầng)
    hu = h_story
    hu_16 = hu / 16.0 if hu > 0 else float("inf")

    items = []
    note_parts = []
    c_nom = None
    c_nom_gamma = None
    c_nom_phi = None
    Lb_req = None
    rho_ok = None
    hooks_needed = None
    horiz_ok = None

    # --- c danh nghĩa: cần khi required, hoặc khi §18.10.6.5(b)
    # kích hoạt (đai trên đoạn (a)). Tính trước khi quyết nhánh.
    rho_lim_65b = 2.8 / fy if fy > 0 else float("inf")
    rho_trig_65b = bool(fy > 0 and rho_be > rho_lim_65b)
    need_c = required or rho_trig_65b
    if need_c and cap is not None:
        cands = []
        for th in (float(alpha_solver_deg),
                   float(alpha_solver_deg) + 180.0):
            r = _c_nominal_aci(cap, float(N), th)
            if r is not None:
                cands.append(r)
        if cands:
            best = max(cands, key=lambda r: r["c"])
            c_nom = best["c"]
            c_nom_gamma = best["gamma_deg"]
            c_nom_phi = best["phi"]
            Lb_req = max(c_nom - 0.1 * float(Lw), c_nom / 2.0)

    # --- (a)/(b)/(c)/(d): chỉ khi required ----------------------
    lc_ok = None
    b_ok = None
    b300_ok = None
    c300_applies = None
    c_lw = (c_nom / float(Lw)) if c_nom is not None else None
    if required:
        if Lb_req is None:
            items.append({"key": "lb_len", "title": "Chiều dài vùng "
                          "biên Lb", "clause": "§18.10.6.4(a)",
                          "ok": None, "mandatory": True,
                          "note": "Không tính được c danh nghĩa "
                          "(solver không có trạng thái tại (Pu, Mn)) "
                          "nên chưa kiểm được Lb yêu cầu."})
            lc_ok = None
        else:
            lc_ok = bool(Lb_l >= Lb_req and Lb_r >= Lb_req)
            items.append({"key": "lb_len", "title": "Chiều dài vùng "
                          "biên Lb", "clause": "§18.10.6.4(a)",
                          "ok": lc_ok, "mandatory": True,
                          "note": f"c danh nghĩa = {c_nom:.0f} mm "
                          f"(γ = {c_nom_gamma:.1f}°, φ = {c_nom_phi:.2f}); "
                          f"Lb yêu cầu = max(c−0,1·Lw; c/2) = "
                          f"{Lb_req:.0f} mm; Lb bố trí trái/phải = "
                          f"{Lb_l:.0f}/{Lb_r:.0f} mm."})
        b_min = min(b_l, b_r)
        b_ok = bool(b_min >= hu_16)
        items.append({"key": "b_hu16", "title": "Bề dày vùng nén b "
                      "≥ hu/16", "clause": "§18.10.6.4(b)",
                      "ok": b_ok, "mandatory": True,
                      "note": f"hu = h_story = {hu:.0f} mm (Ch.2) -> "
                      f"hu/16 = {hu_16:.0f} mm; b trái/phải = "
                      f"{b_l:.0f}/{b_r:.0f} mm."})
        # (c): hw/lw ≥ 2 + 1 mặt cắt tới hạn (giả định app: 1 tiết
        # diện lăng trụ) + c/lw ≥ 3/8
        if hw_lw >= 2.0 and c_lw is not None and c_lw >= 3.0 / 8.0:
            c300_applies = True
            b300_ok = bool(min(b_l, b_r) >= 300.0)
            items.append({"key": "b_300", "title": "Bề dày vùng nén "
                          "b ≥ 300 mm", "clause": "§18.10.6.4(c)",
                          "ok": b300_ok, "mandatory": True,
                          "note": f"hw/lw = {hw_lw:.2f} ≥ 2, c/lw = "
                          f"{c_lw:.3f} ≥ 3/8 -> b ≥ 300 mm; b = "
                          f"{min(b_l, b_r):.0f} mm."})
        else:
            c300_applies = False
            items.append({"key": "b_300", "title": "Bề dày vùng nén "
                          "b ≥ 300 mm", "clause": "§18.10.6.4(c)",
                          "ok": None, "mandatory": False,
                          "note": "Không áp dụng (cần hw/lw ≥ 2 và "
                          f"c/lw ≥ 3/8; hiện hw/lw = {hw_lw:.2f}, "
                          f"c/lw = {c_lw if c_lw is not None else float('nan'):.3f})."})
        # (d): vách có cánh
        if fl_l is None or fl_r is None:
            items.append({"key": "flange_d", "title": "Vùng biên ở "
                          "đầu có cánh", "clause": "§18.10.6.4(d)",
                          "ok": None, "mandatory": False,
                          "note": "Tiết diện DXF: không xác định được "
                          "cánh từ outline nên chưa kiểm (d)."})
        elif fl_l <= 0 and fl_r <= 0:
            items.append({"key": "flange_d", "title": "Vùng biên ở "
                          "đầu có cánh", "clause": "§18.10.6.4(d)",
                          "ok": None, "mandatory": False,
                          "note": "Vách chữ nhật (không cánh): (d) "
                          "không áp dụng."})
        else:
            req_l = (fl_l + 300.0) if fl_l > 0 else None
            req_r = (fl_r + 300.0) if fl_r > 0 else None
            ok_d = True
            det = []
            if req_l is not None:
                ok_d = ok_d and Lb_l >= req_l
                det.append(f"trái: sâu cánh {fl_l:.0f} mm -> Lb ≥ "
                           f"{req_l:.0f} mm, bố trí {Lb_l:.0f} mm")
            if req_r is not None:
                ok_d = ok_d and Lb_r >= req_r
                det.append(f"phải: sâu cánh {fl_r:.0f} mm -> Lb ≥ "
                           f"{req_r:.0f} mm, bố trí {Lb_r:.0f} mm")
            items.append({"key": "flange_d", "title": "Vùng biên ở "
                          "đầu có cánh (gồm bề rộng cánh hiệu dụng, "
                          "≥ 300 mm vào thân)",
                          "clause": "§18.10.6.4(d)",
                          "ok": bool(ok_d), "mandatory": True,
                          "note": "; ".join(det) + ". Bề rộng cánh "
                          "hiệu dụng §18.10.5.2: vách độc lập (không "
                          "có vách kề) -> giới hạn 25% chiều cao tường "
                          f"= {0.25 * float(h_total):.0f} mm mỗi bên, "
                          "cánh hiện tại nằm trong giới hạn nên lấy "
                          "toàn bộ cánh."})

    # --- đai vùng biên (e)/(f)/(g) và 18.10.6.5(b) ---------------
    # s_max theo §18.7.5.3 với (a) -> 1/3 cạnh nhỏ nhất của vùng
    # biên (18.10.6.4(e)) khi required; trên đường 18.10.6.5(b)
    # thì (a) giữ 1/4 (18.10.6.4(e) không áp) và spacing chỉ theo
    # Table 18.10.6.5(b).
    grade, db_factor, _crit, _other = _grade_row_aci(fy)
    dbL = dbL_min if dbL_min is not None else 0.0
    # hx riêng từng đầu (Lb/b khác nhau): lấy max 2 đầu.
    hx_l, _ = _hx(tie_legs, Lb_l, b_l)
    hx_r, _ = _hx(tie_legs, Lb_r, b_r)
    hx = max(hx_l, hx_r)
    so = None
    if hx is not None:
        so = min(150.0, max(100.0, 100.0 + (350.0 - hx) / 3.0))
    table_max = _table_18_10_6_5b(fy, dbL) if dbL > 0 else None
    # Ash Table 18.10.6.4(g), hoop chữ nhật
    ash = {"ok": None}
    if tie_dia > 0 and tie_s > 0 and fyt > 0 and fc > 0:
        a_tie = bar_area(tie_dia)
        ash_s = tie_legs * a_tie / tie_s  # mm2/mm mỗi phương
        reqs = {}
        oks = {}
        for tag, Lb_p, b_p in (("left", Lb_l, b_l),
                               ("right", Lb_r, b_r)):
            bc1, bc2, _bo = _core_dims(Lb_p, b_p, cover, tie_dia)
            ag_be = Lb_p * b_p
            ach = bc1 * bc2
            if ag_be > 0 and ach > 0:
                r_a = 0.3 * (ag_be / ach - 1.0) * fc / fyt
                r_b = 0.09 * fc / fyt
                req = max(r_a, r_b)
                reqs[tag] = {"req": req, "bc1": bc1, "bc2": bc2,
                             "Ag": ag_be, "Ach": ach,
                             "r_a": r_a, "r_b": r_b}
                v1 = ash_s / bc1 if bc1 > 0 else 0.0
                v2 = ash_s / bc2 if bc2 > 0 else 0.0
                oks[tag] = bool(v1 >= req and v2 >= req)
                reqs[tag]["prov_bc1"] = v1
                reqs[tag]["prov_bc2"] = v2
        ash = {"Ash_s": ash_s, "A_tie": a_tie, "legs": tie_legs,
               "reqs": reqs,
               "ok": (all(oks.values()) if oks else None),
               "ok_by_end": oks}
    tie_dia_min = _tie_dia_min_25_7_2_2(dbL_max) \
        if dbL_max is not None else None
    tie_dia_ok = (bool(tie_dia >= tie_dia_min)
                  if tie_dia_min is not None else None)

    if required:
        b_least = min(min(Lb_l, b_l), min(Lb_r, b_r))
        cands = [b_least / 3.0]
        if dbL > 0:
            cands.append(db_factor * dbL)
        if so is not None:
            cands.append(so)
        if table_max is not None:
            cands.append(table_max)
        s_max = min(cands) if cands else None
        s_ok = bool(s_max is not None and tie_s <= s_max)
        tie_ok = bool(s_ok and (tie_dia_ok is True))
        tie = {"s_prov": tie_s, "s_max": s_max,
               "s_max_parts": {"b_least_3": b_least / 3.0,
                               "db_factor": db_factor * dbL
                               if dbL > 0 else None,
                               "so": so, "table_max": table_max,
                               "grade_row": grade},
               "dia": tie_dia, "dia_min": tie_dia_min,
               "dia_ok": tie_dia_ok, "s_ok": s_ok,
               "hx": hx, "hx_max": min(350.0, 2.0 / 3.0 * max(b_l, b_r)),
               "hx_ok": None, "ash": ash, "ok": tie_ok}
        items.append({"key": "ties", "title": "Đai vùng biên "
                      "(spacing + đường kính)",
                      "clause": "§18.10.6.4(e) qua §18.7.5.2/§18.7.5.3",
                      "ok": tie_ok, "mandatory": True,
                      "note": f"s bố trí = {tie_s:.0f} mm ≤ s_max = "
                      f"{s_max:.0f} mm (min(1/3 cạnh nhỏ nhất = "
                      f"{b_least / 3.0:.0f}; {db_factor:.0f}·dbL = "
                      f"{db_factor * dbL:.0f}; so = {so:.0f}; Table "
                      f"18.10.6.5(b) hàng {grade} = {table_max:.0f}); "
                      f"đai d{tie_dia:.0f} ≥ {tie_dia_min:.0f} mm "
                      f"(§25.7.2.2, dbL max = {dbL_max:.0f} mm). "
                      f"18.7.5.2(a)-(c) (loại hoop/móc/giằng): không "
                      f"có input loại móc -> ghi nhận mô hình đai là "
                      f"hoop chữ nhật; (d) giằng theo §25.7.2.3: xem "
                      f"hạng hx."})
        hx_max_f = min(350.0, 2.0 / 3.0 * max(b_l, b_r))
        hx_ok = bool(hx <= hx_max_f)
        # Chiều dài chân đai ~ cạnh lõi bc1/bc2 mỗi đầu (hoop ôm
        # lõi giam); giới hạn 2·b (§18.10.6.4(f)).
        _bc1_l, _bc2_l, _ = _core_dims(Lb_l, b_l, cover, tie_dia)
        _bc1_r, _bc2_r, _ = _core_dims(Lb_r, b_r, cover, tie_dia)
        leg_max = 2.0 * max(b_l, b_r)
        leg_prov = max(_bc1_l, _bc2_l, _bc1_r, _bc2_r)
        leg_ok = bool(leg_prov <= leg_max)
        tie["hx_ok"] = bool(hx_ok and leg_ok)
        tie["leg_ok"] = leg_ok
        tie["leg_max"] = leg_max
        tie["leg_prov"] = leg_prov
        items.append({"key": "hx", "title": "Khoảng cách thanh "
                      "được kẹp hx + chiều dài chân đai",
                      "clause": "§18.10.6.4(f)",
                      "ok": bool(hx_ok and leg_ok), "mandatory": True,
                      "note": f"hx = {hx:.0f} mm (giả định giằng "
                      f"phân bố đều dọc Lb, xem docstring) ≤ min(350; "
                      f"2/3·b = {hx_max_f:.0f}) mm; chân đai dài nhất "
                      f"= {leg_prov:.0f} mm ≤ "
                      f"{leg_max:.0f} mm (2·b). "
                      + (f"Cự ly 2 lớp thép qua chiều dày = "
                         f"{v_gap:.0f} mm — ghi nhận riêng, không tính "
                         f"vào hx (app chưa có input giằng qua chiều "
                         f"dày). " if v_gap is not None else "")
                      + "Chồng đai ≥ min(150; "
                      f"2b/3) mm: không có input vị trí chồng -> chỉ "
                      f"ghi nhận, không tính vào ok."})
        ash_ok = ash.get("ok")
        items.append({"key": "ash", "title": "Hàm lượng đai Ash",
                      "clause": "Table 18.10.6.4(g)",
                      "ok": ash_ok, "mandatory": True,
                      "note": (_ash_note(ash, fyt, fc)
                               if ash_ok is not None else
                               "Không tính được Ash (thiếu input đai "
                               "/ vật liệu).")})
        gap = cover
        horiz_ok = bool(gap <= 150.0)
        items.append({"key": "horiz", "title": "Thép ngang thân tới "
                      "trong 150 mm từ đầu vách",
                      "clause": "§18.10.6.4(k)",
                      "ok": horiz_ok, "mandatory": True,
                      "note": f"Khoảng cách từ đầu vách tới đầu thép "
                      f"ngang = cover = {gap:.0f} mm ≤ 150 mm. Neo "
                      f"phát triển fy trong lõi giam (móc/đầu neo "
                      f"hoặc đủ dài phát triển): app chưa có input "
                      f"ℓd thép ngang nên chưa kiểm phần neo."})
        for key, title, clause in (
                ("floor_conc", "Bê tông sàn tại vùng biên ≥ 0,7f'c",
                 "§18.10.6.4(h)"),
                ("web_brace", "Giằng thép đứng thân gần mặt cắt tới "
                 "hạn (spacing ≤ 300 mm)",
                 "§18.10.6.4(i)"),
                ("support_ext", "Đai vùng biên kéo vào móng ≥ ℓd / "
                 "300 mm", "§18.10.6.4(j)")):
            items.append({"key": key, "title": title, "clause": clause,
                          "ok": None, "mandatory": False,
                          "note": "Không có input (bê tông sàn / "
                          "giằng thân / móng) nên chưa kiểm, không "
                          "tính vào ok."})
    else:
        tie = {"s_prov": tie_s, "s_max": None, "dia": tie_dia,
               "dia_min": tie_dia_min, "dia_ok": tie_dia_ok,
               "hx": hx, "ash": ash, "ok": None}
        # §18.10.6.5(a): móc/U-stirrup ở đầu vách
        acv = float(Ag)
        vu = abs(float(V_in))
        thr = 0.083 * 1.0 * math.sqrt(fc) * acv / 1000.0
        hooks_needed = bool(vu >= thr)
        if not hooks_needed:
            items.append({"key": "hooks", "title": "Móc/U-stirrup ở "
                          "đầu vách", "clause": "§18.10.6.5(a)",
                          "ok": True, "mandatory": True,
                          "note": f"Vu = {vu:.0f} kN < 0,083·λ·√f'c·"
                          f"Acv = {thr:.0f} kN (λ = 1,0; Acv = "
                          f"{acv:.0f} mm²) nên không yêu cầu móc."})
        else:
            items.append({"key": "hooks", "title": "Móc/U-stirrup ở "
                          "đầu vách", "clause": "§18.10.6.5(a)",
                          "ok": None, "mandatory": False,
                          "note": f"Vu = {vu:.0f} kN ≥ 0,083·λ·√f'c·"
                          f"Acv = {thr:.0f} kN nên cần móc tiêu chuẩn "
                          f"hoặc U-stirrup ở đầu vách — app không có "
                          f"input kiểm móc nên chưa kiểm, không tính "
                          f"vào ok."})
        # §18.10.6.5(b): ρ biên > 2,8/fy -> đai biên
        rho_ok = bool(not rho_trig_65b)
        items.append({"key": "rho_65b", "title": "ρ thép dọc vùng "
                      "biên ≤ 2,8/fy (không cần đai biên)",
                      "clause": "§18.10.6.5(b)",
                      "ok": rho_ok, "mandatory": True,
                      "note": f"ρ biên max = {rho_be * 100:.3f}% "
                      f"(trái {rho_l * 100:.3f}%, phải "
                      f"{rho_r * 100:.3f}%; As/(Lb·b)); giới hạn "
                      f"2,8/fy = {rho_lim_65b * 100:.3f}%."})
        if rho_trig_65b:
            # đai biên theo 18.7.5.2(a)-(e) trên đoạn (a); spacing
            # theo Table 18.10.6.5(b) (không qua 18.7.5.3).
            if Lb_req is None:
                items.append({"key": "lb_len_65b", "title": "Chiều "
                              "dài đặt đai biên (đoạn (a))",
                              "clause": "§18.10.6.5(b) qua §18.10.6.4(a)",
                              "ok": None, "mandatory": True,
                              "note": "Không tính được c danh nghĩa "
                              "nên chưa kiểm được đoạn (a)."})
                lc_ok = None
            else:
                lc_ok = bool(Lb_l >= Lb_req and Lb_r >= Lb_req)
                items.append({"key": "lb_len_65b", "title": "Chiều "
                              "dài đặt đai biên (đoạn (a))",
                              "clause": "§18.10.6.5(b) qua §18.10.6.4(a)",
                              "ok": lc_ok, "mandatory": True,
                              "note": f"c danh nghĩa = {c_nom:.0f} mm; "
                              f"đoạn (a) = max(c−0,1·Lw; c/2) = "
                              f"{Lb_req:.0f} mm; Lb bố trí "
                              f"{Lb_l:.0f}/{Lb_r:.0f} mm."})
            s_ok65 = bool(table_max is not None
                          and tie_s <= table_max)
            hx_ok65 = bool(hx <= 350.0)
            tie65_ok = bool(s_ok65 and hx_ok65
                            and (tie_dia_ok is True))
            tie["s_max"] = table_max
            tie["s_ok"] = s_ok65
            tie["hx_max"] = 350.0
            tie["hx_ok"] = hx_ok65
            tie["ok"] = tie65_ok
            items.append({"key": "ties_65b", "title": "Đai biên "
                          "(spacing Table + hx ≤ 350)",
                          "clause": "§18.10.6.5(b) qua §18.7.5.2(a)-(e)",
                          "ok": tie65_ok, "mandatory": True,
                          "note": f"s bố trí = {tie_s:.0f} mm ≤ Table "
                          f"18.10.6.5(b) hàng {grade} (vùng tới hạn) = "
                          f"{table_max:.0f} mm; hx = {hx:.0f} mm ≤ 350 "
                          f"mm (§18.7.5.2(e)); đai d{tie_dia:.0f} ≥ "
                          f"{tie_dia_min:.0f} mm (§25.7.2.2)."})
        else:
            lc_ok = None

    ok = _items_ok(items)
    if required:
        note_parts.append(
            f"σ_max = {sig:.2f} MPa > 0,2f'c = {sig_02:.2f} MPa "
            f"(§18.10.6.3) -> yêu cầu special boundary element; "
            f"được dừng khi σ < 0,15f'c = {sig_015:.2f} MPa.")
    else:
        note_parts.append(
            f"σ_max = {sig:.2f} MPa ≤ 0,2f'c = {sig_02:.2f} MPa "
            f"(§18.10.6.3) -> không yêu cầu special boundary "
            f"element; kiểm theo §18.10.6.5.")
    note_parts.append(
        f"hcr = {hcr:.0f} mm (thông tin, {n_st} tầng).")
    if c_nom is not None:
        note_parts.append(
            f"c danh nghĩa = {c_nom:.0f} mm (γ = {c_nom_gamma:.1f}°, "
            f"φ = {c_nom_phi:.2f}); c tại điểm B = "
            f"{c_neutral if c_neutral is not None else float('nan'):.0f} mm "
            f"(chỉ ghi nhận — c tại B KHÔNG dùng cho (a)).")
    return {"std": "aci", "required": required,
            "criterion": "ACI 318-19 §18.10.6.3 (σ_max > 0,2f'c)",
            "seismic": True, "sigma": sig, "sigma_02fc": sig_02,
            "sigma_015fc": sig_015, "c_nom": c_nom,
            "c_nom_gamma_deg": c_nom_gamma, "c_nom_phi": c_nom_phi,
            "Lb_req": Lb_req, "Lb_req_left": Lb_req,
            "Lb_req_right": Lb_req,
            "Lb_prov_left": Lb_l, "Lb_prov_right": Lb_r,
            "lc_ok": lc_ok, "hu_mm": hu, "hu_16": hu_16,
            "b_left": b_l, "b_right": b_r, "b_ok": b_ok,
            "c_lw": c_lw, "hw_lw": hw_lw,
            "c300_applies": c300_applies, "b300_ok": b300_ok,
            "rho_be_left": rho_l, "rho_be_right": rho_r,
            "rho_be": rho_be, "rho_be_max": rho_lim_65b,
            "rho_ok": rho_ok,
            "vu": abs(float(V_in)),
            "vu_hook_threshold": (0.083 * math.sqrt(fc) * float(Ag)
                                  / 1000.0 if fc > 0 else None),
            "hooks_needed": hooks_needed,
            "horiz_end_gap": cover if required else None,
            "horiz_end_ok": horiz_ok,
            "tie": tie, "hcr": hcr, "hcr_raw": _hcr_raw,
            "n_storeys": n_st, "h_total_mm": float(h_total),
            "h_story_mm": float(h_story),
            "c_neutral_B": c_neutral,
            "items": items, "ok": ok,
            "note": " ".join(note_parts)}


def _ash_note(ash, fyt, fc):
    reqs = ash.get("reqs") or {}
    parts = []
    for tag in ("left", "right"):
        r = reqs.get(tag)
        if not r:
            continue
        parts.append(
            f"{'trái' if tag == 'left' else 'phải'}: Ash/s bố trí = "
            f"{ash.get('Ash_s', 0.0):.3f} mm²/mm ({ash.get('legs')} "
            f"nhánh d{math.sqrt(4 * ash.get('A_tie', 0.0) / math.pi):.0f}); "
            f"yêu cầu Ash/(s·bc) ≥ max(0,3·(Ag/Ach−1)·f'c/fyt = "
            f"{r['r_a']:.5f}; 0,09·f'c/fyt = {r['r_b']:.5f}) = "
            f"{r['req']:.5f}; bố trí/(s·bc1) = {r['prov_bc1']:.5f}, "
            f"bố trí/(s·bc2) = {r['prov_bc2']:.5f} "
            f"(Ag = {r['Ag']:.0f}, Ach = {r['Ach']:.0f} mm²).")
    return " ".join(parts) if parts else "Không tính được Ash."


# ---------------------------------------------------------------- EC2

def _sig_c_pr(eps, fcd):
    """Biểu đồ parabola-rectangle EN 1992-1-1 §3.1.7(1), fck ≤ 50:
    σ = fcd·[1−(1−ε/ε_c2)^n] với 0 < ε ≤ ε_c2; σ = fcd với
    ε_c2 < ε ≤ εcu2; σ = 0 với ε ≤ 0 (không chịu kéo)."""
    eps = np.asarray(eps, dtype=float)
    out = np.zeros_like(eps)
    m1 = (eps > 0.0) & (eps <= EC2_EPS_C2)
    out[m1] = fcd * (1.0 - (1.0 - eps[m1] / EC2_EPS_C2) ** EC2_N_PAR)
    m2 = (eps > EC2_EPS_C2) & (eps <= EC2_EPS_CU2 + 1e-12)
    out[m2] = fcd
    return out


class _EC2PRState:
    """Trạng thái biến dạng phẳng theo parabola-rectangle trên cùng
    lưới fiber của EC2Capacity (xem docstring module: khối chữ
    nhật §3.1.7(3) không dùng được cho điểm trong). Thép: σ =
    clip(Es·ε, ±fyd), trừ ứng suất bê tông tại vị trí thép khi
    nén (cùng quy ước trừ f_block của solver)."""

    def __init__(self, cap):
        ex = cap._exact
        self.fx, self.fy, self.fa = ex.fx, ex.fy, ex.fa
        self.rx, self.ry, self.ra = ex.rx, ex.ry, ex.ra
        self.Es = float(cap.steel.Es)
        self.fyd = float(cap.steel.fyd)
        self.fcd = float(cap.conc.fcd)
        self.eps_cu = EC2_EPS_CU2

    def state(self, gamma_rad, eps_top, na):
        cg, sg = math.cos(gamma_rad), math.sin(gamma_rad)
        s_f = self.fx * cg + self.fy * sg
        s_r = self.rx * cg + self.ry * sg
        s_max = float(s_f.max()) if len(s_f) else 0.0
        if math.isinf(na):
            eps_f = np.full(len(self.fx), eps_top)
            eps_r = np.full(len(self.rx), eps_top)
        else:
            kappa = eps_top / na if na > 0 else 0.0
            eps_f = eps_top - kappa * (s_max - s_f)
            eps_r = eps_top - kappa * (s_max - s_r)
        sig_f = _sig_c_pr(eps_f, self.fcd)
        fs = np.clip(self.Es * eps_r, -self.fyd, self.fyd)
        sub = np.where(fs > 0.0, _sig_c_pr(eps_r, self.fcd), 0.0)
        fs = fs - sub
        cf = sig_f * self.fa
        cs = fs * self.ra
        N = (cf.sum() + cs.sum()) / 1000.0
        M2 = (float(cf @ self.fy) + float(cs @ self.ry)) / 1.0e6
        M3 = (float(cf @ self.fx) + float(cs @ self.rx)) / 1.0e6
        return N, M2, M3

    def solve(self, N_t, M2_t, M3_t, gamma0_deg=None):
        """Điểm thiết kế (N_t, M2_t, M3_t) -> dict(eps_top, na,
        gamma_deg, N, M2, M3, at_boundary_approx) hoặc None.

        N_t ≤ 0 -> None (điểm chịu kéo: không có biến dạng nén
        mép theo nghĩa trigger). M_t ≈ 0 -> trạng thái nén đều.
        Gần biên (điểm dc≈1 theo khối chữ nhật nằm ngoài mặt PR
        trong 5%) -> trả trạng thái biên ε_top = εcu2 với cờ
        at_boundary_approx=True. Ngoài mặt xa hơn -> None.
        """
        if N_t is None or N_t <= 0:
            return None
        Mt = math.hypot(M2_t, M3_t)
        phi = math.atan2(M2_t, M3_t) if Mt > 1e-12 else 0.0
        if Mt <= 1e-12:
            lo, hi = 0.0, self.eps_cu
            for _ in range(60):
                mid = 0.5 * (lo + hi)
                if self.state(0.0, mid, math.inf)[0] < N_t:
                    lo = mid
                else:
                    hi = mid
            eps = 0.5 * (lo + hi)
            N, M2, M3 = self.state(0.0, eps, math.inf)
            return {"eps_top": eps, "na": math.inf, "gamma_deg": 0.0,
                    "N": N, "M2": M2, "M3": M3,
                    "at_boundary_approx": False}
        cg, sg = math.cos(phi), math.sin(phi)
        s_f = self.fx * cg + self.fy * sg
        h_s = max(float(s_f.max()) - float(s_f.min()), 1e-9)

        def _na_for_N(gamma, eps_top):
            """na sao cho N = N_t (chặt đôi + nội suy dây cung qua
            bước nhảy fiber, cùng quy ước _state_at_N_fine)."""
            def _N(na):
                return self.state(gamma, eps_top, na)[0]
            n_lo = _N(h_s * 1e-3)
            n_hi = _N(h_s * 100.0)
            if not (n_lo <= N_t <= n_hi):
                return None
            lo, hi = h_s * 1e-3, h_s * 100.0
            for _ in range(40):
                mid = 0.5 * (lo + hi)
                if _N(mid) < N_t:
                    lo = mid
                else:
                    hi = mid
            Nlo, M2lo, M3lo = self.state(gamma, eps_top, lo)
            Nhi, M2hi, M3hi = self.state(gamma, eps_top, hi)
            t = ((N_t - Nlo) / (Nhi - Nlo)
                 if Nhi - Nlo > 1e-12 else 0.5)
            na = lo + t * (hi - lo)
            return (na, Nlo + t * (Nhi - Nlo),
                    M2lo + t * (M2hi - M2lo),
                    M3lo + t * (M3hi - M3lo))

        def _solve_gamma(gamma):
            """Trạng thái tại gamma cố định: (eps_top, na, N, M2,
            M3, approx) hoặc None."""
            ux, uy = math.sin(gamma), math.cos(gamma)
            mpar_t = M2_t * ux + M3_t * uy

            def _Nuni(eps):
                return self.state(gamma, eps, math.inf)[0]
            if _Nuni(self.eps_cu) < N_t:
                return None
            lo, hi = 0.0, self.eps_cu
            for _ in range(50):
                mid = 0.5 * (lo + hi)
                if _Nuni(mid) < N_t:
                    lo = mid
                else:
                    hi = mid
            eps_lo = hi  # đầu trên bracket: N_uni >= N_t chắc chắn

            def _Mpar(eps_top):
                r = _na_for_N(gamma, eps_top)
                if r is None:
                    return None
                na, N, M2, M3 = r
                return (M2 * ux + M3 * uy, eps_top, na, N, M2, M3)
            # Mpar tại eps_lo: trạng thái đều (na=inf).
            _Nlo, _M2lo, _M3lo = self.state(gamma, eps_lo, math.inf)
            m_lo = (_M2lo * ux + _M3lo * uy, eps_lo, math.inf,
                    _Nlo, _M2lo, _M3lo)
            m_hi = _Mpar(self.eps_cu)
            if m_hi is None:
                return None
            if m_hi[0] < mpar_t:
                # Điểm ngoài mặt PR: nếu chỉ vượt trong 5% (sai
                # khác mô hình khối vs PR gần biên) thì lấy trạng
                # thái biên; xa hơn -> không có trạng thái.
                ratio = mpar_t / m_hi[0] if m_hi[0] > 0 else float("inf")
                if ratio <= 1.05:
                    r = _na_for_N(gamma, self.eps_cu)
                    if r is None:
                        return None
                    na, N, M2, M3 = r
                    return (self.eps_cu, na, N, M2, M3, True)
                return None
            lo_e, hi_e = eps_lo, self.eps_cu
            vlo, vhi = m_lo, m_hi
            for _ in range(40):
                mid = 0.5 * (lo_e + hi_e)
                vm = _Mpar(mid)
                if vm is None:
                    break
                if vm[0] < mpar_t:
                    lo_e, vlo = mid, vm
                else:
                    hi_e, vhi = mid, vm
            t = ((mpar_t - vlo[0]) / (vhi[0] - vlo[0])
                 if vhi[0] - vlo[0] > 1e-12 else 0.5)
            eps_top = vlo[1] + t * (vhi[1] - vlo[1])
            na = vlo[2] + t * (vhi[2] - vlo[2])
            N = vlo[3] + t * (vhi[3] - vlo[3])
            M2 = vlo[4] + t * (vhi[4] - vlo[4])
            M3 = vlo[5] + t * (vhi[5] - vlo[5])
            return (eps_top, na, N, M2, M3, False)

        def _mperp(gamma, st):
            px, py = math.cos(gamma), -math.sin(gamma)
            mperp_t = M2_t * px + M3_t * py
            mperp_s = st[3] * px + st[4] * py
            return mperp_s - mperp_t
        tol = max(0.2, 0.001 * Mt)
        g0 = (math.radians(gamma0_deg)
              if gamma0_deg is not None else phi)
        st0 = _solve_gamma(g0)
        if st0 is None:
            return None
        if abs(_mperp(g0, st0)) <= tol:
            gamma, st = g0, st0
        else:
            g1 = g0 + math.radians(2.0)
            st1 = _solve_gamma(g1)
            if st1 is None:
                gamma, st = g0, st0
            else:
                f0, f1 = _mperp(g0, st0), _mperp(g1, st1)
                gamma, st = g1, st1
                for _ in range(6):
                    if abs(f1) <= tol:
                        break
                    if abs(f1 - f0) < 1e-12:
                        break
                    g2 = g1 - f1 * (g1 - g0) / (f1 - f0)
                    st2 = _solve_gamma(g2)
                    if st2 is None:
                        break
                    g0, f0, g1, f1 = g1, f1, g2, _mperp(g2, st2)
                    gamma, st = g1, st2
        eps_top, na, N, M2, M3, approx = st
        return {"eps_top": eps_top, "na": na,
                "gamma_deg": math.degrees(gamma) % 360.0,
                "N": N, "M2": M2, "M3": M3,
                "at_boundary_approx": bool(approx)}


def ec2_design_point_state(cap, N, M2, M3):
    """Biến dạng mép + chiều cao vùng nén tại điểm thiết kế EC2
    (xem _EC2PRState.solve). Trả dict hoặc None (N ≤ 0 / fck >
    50 / không giải được). gamma0 lấy từ trạng thái biên tại N
    (boundary_fine) — nghiệm γ* gần γ biên hơn hướng moment φ."""
    try:
        if float(getattr(cap.conc, "fck", 0.0) or 0.0) > 50.0:
            return None
        if N is None or float(N) <= 0:
            return None
        phi = math.degrees(math.atan2(M2, M3)) \
            if math.hypot(M2, M3) > 1e-12 else 0.0
        gamma0 = None
        try:
            b = cap._exact.boundary_fine(float(N), phi)
            if b is not None:
                gamma0 = float(b.get("gamma_deg"))
        except Exception:
            gamma0 = None
        pr = _EC2PRState(cap)
        return pr.solve(float(N), float(M2), float(M3),
                        gamma0_deg=gamma0)
    except Exception:
        return None


def _xu_521(N, Asv, Lw, bc, bo, fcd, fyd):
    """xu tại độ cong cực hạn theo EN 1998-1 (5.21) cho vách có
    cánh/barbell: xu = (νd + ωv)·lw·bc/bo với νd = N/(lw·bc·fcd),
    ωv = (Asv/(lw·bc))·(fyd/fcd). Trả (xu, nu_d, omega_v)."""
    if bc is None or bo is None or bo <= 0 or Lw <= 0:
        return None
    nu_d = float(N) * 1000.0 / (float(Lw) * float(bc) * fcd) \
        if fcd > 0 else 0.0
    om_v = (float(Asv) / (float(Lw) * float(bc))) * (fyd / fcd) \
        if fcd > 0 else 0.0
    xu = (nu_d + om_v) * float(Lw) * float(bc) / float(bo)
    return {"xu": xu, "nu_d": nu_d, "omega_v": om_v}


def _pending_ec2(winp, note):
    return {"std": "ec2", "required": False, "criterion": None,
            "seismic": False, "nu_d": None, "nu_d_max": 0.4,
            "nu_ok": None, "hcr": None, "hcr_raw": None,
            "n_storeys": None, "h_total_mm": None, "h_story_mm": None,
            "Lc_req": None, "Lb_req_left": None, "Lb_req_right": None,
            "Lb_prov_left": float(getattr(winp, "Lb_left", 0.0) or 0.0),
            "Lb_prov_right": float(getattr(winp, "Lb_right", 0.0) or 0.0),
            "lc_ok": None, "rho_be_left": None, "rho_be_right": None,
            "rho_be": None, "rho_be_min": 0.005, "rho_ok": None,
            "tie": {"ok": None}, "omega_wd_req": 0.08,
            "omega_wd_prov": None, "eps_edge": None,
            "eps_cu2": EC2_EPS_CU2, "eps_trigger_d3": None,
            "xu_design": None, "xu_ult": None, "xu_521": None,
            "flange_exempt_left": None, "flange_exempt_right": None,
            "items": [], "ok": None, "note": note}


def check_wall_boundary_ec2(winp, conc, steel, *, cap, sec, N, M_in_d,
                            M_out_d, Mx_d, My_d, Ag, Lw, tw, c_neutral,
                            axis_in, rot_deg, u_min, u_max, stype,
                            seismic):
    """Vùng biên EC2/EN 1998-1 §5.4.3.4.2 cho 1 tổ hợp.

    conc: EC2Concrete (fck, fcd); steel: EC2Steel (fyk, fyd);
    cap: EC2Capacity (máy ε_edge điểm thiết kế); Mx_d/My_d: mô
    men thiết kế khung trọng tâm (target cho máy ε_edge);
    c_neutral: xu tại điểm biên B (chỉ ghi nhận); seismic: True
    = DCM bật. Đơn vị: kN, kN·m, mm, MPa.

    required theo D3 (user chốt 2026-12-08): DCM bật VÀ ε_edge tại
    điểm thiết kế > εcu2 = 0,0035 (nghiêm ngặt) VÀ không miễn hết
    cả 2 đầu theo (7). Điểm ngoài mặt sức bền (máy PR trả None)
    tính là kích hoạt (xem docstring module).
    """
    fck = float(getattr(conc, "fck", 0.0) or 0.0)
    fcd = float(getattr(conc, "fcd", 0.0) or 0.0)
    fyd = float(getattr(steel, "fyd", 0.0) or 0.0)
    Lb_l = float(getattr(winp, "Lb_left", 0.0) or 0.0)
    Lb_r = float(getattr(winp, "Lb_right", 0.0) or 0.0)
    cover = float(getattr(winp, "cover", 0.0) or 0.0)
    tie_dia = float(getattr(winp, "tie_dia_be", 0.0) or 0.0)
    tie_s = float(getattr(winp, "tie_s_be", 0.0) or 0.0)
    tie_legs = int(getattr(winp, "tie_legs_be", 2) or 2)
    h_story = float(getattr(winp, "h_story", 0.0) or 0.0)
    h_total = float(getattr(winp, "h_total", 0.0) or 0.0)

    if not seismic:
        return _pending_ec2(
            winp, "Vùng biên EC2: không tính — chỉ áp khi DCM bật "
            "(cờ kháng chấn); ok=None, ở lại checks_pending.")
    if fcd <= 0 or Ag <= 0 or Lw <= 0:
        return _pending_ec2(winp, "Vùng biên EC2: lỗi dữ liệu "
                            "(fcd/Ag/Lw không hợp lệ).")

    nu_d = float(N) * 1000.0 / (float(Ag) * fcd)
    nu_ok = bool(nu_d <= 0.4)
    hcr, hcr_raw, n_st = _hcr(Lw, h_total, h_story)
    Lc_req = max(0.15 * float(Lw), 1.5 * float(tw))
    b_l, b_r = _end_widths(sec, axis_in, rot_deg, u_min, u_max, tw)
    fl_l, fl_r = _flange_depths(stype, winp, rot_deg)
    uvs = _bar_uv(_norm_bars(getattr(sec, "rebars", []) or []),
                  axis_in, rot_deg)
    as_l, as_r, _bl, _br = _boundary_bars(uvs, u_min, u_max, Lb_l, Lb_r)
    rho_l = _rho_be(as_l, Lb_l, b_l)
    rho_r = _rho_be(as_r, Lb_r, b_r)
    rho_be = max(rho_l, rho_r)
    # Cự ly 2 lớp thép qua chiều dày (info riêng, không tính vào
    # hx — xem docstring _hx).
    _vs = [v for (_u, v, _d) in _bl] + [v for (_u, v, _d) in _br]
    v_gap = (max(_vs) - min(_vs)) if len(set(round(v, 3)
                                             for v in _vs)) >= 2 else None
    # dbL nhỏ nhất trong vùng biên (cho (5.18)); fallback toàn bộ
    # thép khi vùng biên không có thanh (cùng quy ước TCVN v1).
    be_dias = [d for (u, _v, d) in uvs
               if u <= u_min + Lb_l + 1e-9
               or u >= u_max - Lb_r - 1e-9]
    all_dias = [d for (_u, _v, d) in uvs]
    _use = be_dias if be_dias else all_dias
    dbL_min = min(_use) if _use else None

    # --- miễn (7) theo từng đầu: bf > hs/15 và lf > hs/5 -------
    hs15 = float(h_story) / 15.0
    hs5 = float(h_story) / 5.0
    ex_l = ex_r = False
    ex_note = []
    for tag, fl, b_e in (("left", fl_l, b_l), ("right", fl_r, b_r)):
        if fl is None:
            ex_note.append(f"{'trái' if tag == 'left' else 'phải'}: "
                           f"không xác định được cánh (DXF) nên "
                           f"không miễn (7) — lấy bảo thủ là cần "
                           f"vùng biên.")
            continue
        if fl > 0 and fl > hs15 and b_e > hs5:
            if tag == "left":
                ex_l = True
            else:
                ex_r = True
            ex_note.append(f"{'trái' if tag == 'left' else 'phải'}: "
                           f"cánh bf = {fl:.0f} mm > hs/15 = "
                           f"{hs15:.0f} mm và lf = {b_e:.0f} mm > "
                           f"hs/5 = {hs5:.0f} mm -> miễn vùng biên "
                           f"theo (7).")
    exempt_both = bool(ex_l and ex_r)

    # --- ε_edge tại điểm thiết kế (máy PR) = CỔNG D3 -------------
    # D3 (user chốt 2026-12-08): yêu cầu vùng biên chỉ khi ε_edge
    # tại điểm thiết kế > εcu2 = 0,0035 (nghiêm ngặt). Máy PR chặn
    # ε_top ≤ εcu2 nên trạng thái trong mặt không bao giờ vượt;
    # điểm ngoài mặt sức bền (máy trả None vì không có trạng thái
    # cân bằng nào với ε ≤ εcu2) tính là kích hoạt: biến dạng cần
    # để cân bằng đã vượt εcu2 (tường đã vượt sức bền danh nghĩa).
    # Điểm đúng bằng εcu2 (gần biên, cờ approx) KHÔNG kích hoạt.
    eps_state = None
    eps_note = ""
    eps_beyond = False
    if cap is not None:
        try:
            eps_state = ec2_design_point_state(cap, float(N),
                                               float(Mx_d), float(My_d))
        except Exception:
            eps_state = None
    if eps_state is not None:
        eps_edge = eps_state["eps_top"]
        xu_design = eps_state["na"]
        eps_trig = bool(eps_edge > EC2_EPS_CU2)
        eps_note = (f"ε_edge tại điểm thiết kế = {eps_edge:.6f} "
                    f"(xu_thiết kế = {xu_design:.0f} mm, γ = "
                    f"{eps_state['gamma_deg']:.1f}°"
                    + ("; gần biên: lấy εcu2 do điểm dc≈1 nằm ngoài "
                       "mặt PR trong 5%"
                       if eps_state.get("at_boundary_approx") else "")
                    + f"; D3 {'kích hoạt' if eps_trig else 'không '
                       'kích hoạt'} (εcu2 = {EC2_EPS_CU2}, ngưỡng > "
                       "nghiêm ngặt — user chốt 2026-12-08).")
    else:
        eps_edge = None
        xu_design = None
        if float(N) <= 0:
            # Chịu kéo: không có vùng nén -> cổng không thể kích hoạt.
            eps_trig = False
            eps_note = ("Không tính được ε_edge tại điểm thiết kế "
                        "(N ≤ 0: điểm chịu kéo, không có vùng nén) "
                        "-> D3 không kích hoạt.")
        elif fck > 50:
            # Máy PR chưa hỗ trợ fck > 50 -> không đánh giá được cổng.
            eps_trig = None
            eps_note = ("Không tính được ε_edge tại điểm thiết kế "
                        "(fck > 50: tham số parabola-rectangle chưa "
                        "hỗ trợ) -> không đánh giá được cổng D3.")
        else:
            # Ngoài mặt sức bền: mọi đường None của _EC2PRState.solve
            # (N > 0, fck ≤ 50) đều là điểm ngoài mặt — xem docstring.
            eps_beyond = True
            eps_trig = True
            eps_note = ("Không có trạng thái cân bằng nào với ε ≤ "
                        "εcu2 = 0,0035 (điểm thiết kế ngoài mặt sức "
                        "bền PR — D/C N–M > 1): biến dạng cần để cân "
                        "bằng đã vượt εcu2 -> D3 kích hoạt.")

    # --- Cổng D3 ---------------------------------------------------
    if eps_trig is None:
        # fck > 50: không đánh giá được cổng -> pending (ok=None),
        # giữ các số đã tính được để ghi nhận.
        _pd = _pending_ec2(
            winp, "Vùng biên EC2: không đánh giá được cổng D3 — "
            + eps_note)
        _pd.update({
            "seismic": True, "nu_d": nu_d, "nu_ok": None,
            "hcr": hcr, "hcr_raw": hcr_raw, "n_storeys": n_st,
            "h_total_mm": float(h_total), "h_story_mm": float(h_story),
            "Lc_req": Lc_req, "Lb_req_left": Lc_req,
            "Lb_req_right": Lc_req,
            "rho_be_left": rho_l, "rho_be_right": rho_r,
            "rho_be": rho_be,
            "flange_exempt_left": ex_l, "flange_exempt_right": ex_r,
            "xu_ult": c_neutral})
        return _pd
    d3_triggered = bool(eps_trig)
    required = (not exempt_both) and d3_triggered
    # Khi D3 không kích hoạt, cả 2 đầu đều "không kiểm" (mirror
    # TCVN not-required: lc/rho/tie = None) — dùng miễn hiệu dụng
    # cho các hạng Lc/ρ/đai; hạng νd và (7) giữ miễn thật.
    ex_l_eff = bool(ex_l or not d3_triggered)
    ex_r_eff = bool(ex_r or not d3_triggered)
    _skip_reasons = []
    if ex_l or ex_r:
        _skip_reasons.append("đầu miễn (7) không kiểm")
    if not d3_triggered:
        _skip_reasons.append("D3 không kích hoạt nên không kiểm")
    _skip_txt = (" (" + "; ".join(_skip_reasons) + ")"
                 if _skip_reasons else "")

    # --- xu theo (5.21) cho vách có cánh/barbell ----------------
    xu_521 = None
    if stype in ("barbell", "tee", "c-core", "u-core"):
        # Asv: thép đứng thân (nằm giữa 2 vùng biên)
        asv = sum(bar_area(d) for (u, _v, d) in uvs
                  if u_min + Lb_l + 1e-9 < u < u_max - Lb_r - 1e-9)
        per_end = {}
        for tag, fl, b_e in (("left", fl_l, b_l),
                             ("right", fl_r, b_r)):
            if fl is None or fl <= 0:
                per_end[tag] = None
                continue
            _bc1, bc2, bo = _core_dims(Lb_l if tag == "left" else Lb_r,
                                      b_e, cover, tie_dia)
            # bo cho (5.21) là bề rộng lõi giam TRONG cánh/barbell
            bo_fl = max(0.0, b_e - 2.0 * (cover + tie_dia / 2.0))
            r = _xu_521(N, asv, Lw, b_e, bo_fl, fcd, fyd)
            if r is None:
                per_end[tag] = None
                continue
            depth_spall = fl - (cover + tie_dia / 2.0)
            per_end[tag] = dict(r, bc=b_e, bo=bo_fl,
                                depth_spalled=depth_spall,
                                branch_520=(r["xu"] <= depth_spall))
        xu_521 = {"Asv": asv, "per_end": per_end}

    items = []
    # νd §5.4.3.4.1(2) — bắt buộc cả khi miễn (7)
    items.append({"key": "nu", "title": "Lực dọc chuẩn hóa νd ≤ 0,4",
                  "clause": "§5.4.3.4.1(2)", "ok": nu_ok,
                  "mandatory": True,
                  "note": f"νd = N/(Ac·fcd) = {nu_d:.4f} "
                  f"(N = {float(N):.1f} kN, Ac = {float(Ag):.0f} mm², "
                  f"fcd = {fcd:.1f} MPa)."})
    # (7) miễn — thông tin
    items.append({"key": "flange_exempt", "title": "Miễn vùng biên "
                  "trên cánh", "clause": "§5.4.3.4.2(7)",
                  "ok": (True if (ex_l and ex_r) else None),
                  "mandatory": False,
                  "note": ("; ".join(ex_note) if ex_note else
                           "Không có cánh đủ lớn để miễn (7).")})
    # Lc sàn (6) — theo từng đầu không miễn
    def _end_ok(exempt, prov, req):
        return None if exempt else bool(prov >= req)
    lc_l = _end_ok(ex_l_eff, Lb_l, Lc_req)
    lc_r = _end_ok(ex_r_eff, Lb_r, Lc_req)
    lc_vals = [v for v in (lc_l, lc_r) if v is not None]
    lc_ok = (all(lc_vals) if lc_vals else None)
    items.append({"key": "lc_floor", "title": "Chiều dài vùng biên "
                  "Lc (sàn)", "clause": "§5.4.3.4.2(6)",
                  "ok": lc_ok, "mandatory": bool(lc_vals),
                  "note": f"Lc yêu cầu ≥ max(0,15·Lw; 1,5·bw) = "
                  f"{Lc_req:.0f} mm; Lb bố trí trái/phải = "
                  f"{Lb_l:.0f}/{Lb_r:.0f} mm"
                  + _skip_txt
                  + ". Lc theo biến dạng xu·(1−εcu2/εcu2,c) cần "
                  "ωwd_prov — hoãn v1b."})
    # ρ (8)
    rho_vals = []
    if not ex_l_eff:
        rho_vals.append(bool(rho_l >= 0.005))
    if not ex_r_eff:
        rho_vals.append(bool(rho_r >= 0.005))
    rho_ok = (all(rho_vals) if rho_vals else None)
    items.append({"key": "rho", "title": "ρ thép dọc vùng biên ≥ 0,5%",
                  "clause": "§5.4.3.4.2(8)", "ok": rho_ok,
                  "mandatory": bool(rho_vals),
                  "note": f"ρ trái = {rho_l * 100:.3f}%, phải = "
                  f"{rho_r * 100:.3f}% (As/(Lb·b))"
                  + _skip_txt + "."})
    # đai (9) qua §5.4.3.2.2(11)
    tie = {"ok": None}
    if dbL_min is not None:
        s_max_l = None
        s_max_r = None
        tie_ok_vals = []
        dia_ok = bool(tie_dia >= 6.0)
        hx_l2, _ = _hx(tie_legs, Lb_l, b_l)
        hx_r2, _ = _hx(tie_legs, Lb_r, b_r)
        _hx_vals = [h for h, ex in ((hx_l2, ex_l_eff), (hx_r2, ex_r_eff))
                    if not ex]
        hx = max(_hx_vals) if _hx_vals else None
        hx_ok = (bool(hx <= 200.0) if hx is not None else None)
        for tag, Lb_p, b_p, ex in (("left", Lb_l, b_l, ex_l_eff),
                                   ("right", Lb_r, b_r, ex_r_eff)):
            _bc1, _bc2, bo = _core_dims(Lb_p, b_p, cover, tie_dia)
            s_max = min(bo / 2.0, 175.0, 8.0 * dbL_min)
            if tag == "left":
                s_max_l = s_max
            else:
                s_max_r = s_max
            if not ex:
                tie_ok_vals.append(bool(tie_s <= s_max))
        s_ok = (all(tie_ok_vals) if tie_ok_vals else None)
        tie_ok = (bool(s_ok and dia_ok and hx_ok)
                  if tie_ok_vals else None)
        tie = {"s_prov": tie_s, "s_max_left": s_max_l,
               "s_max_right": s_max_r,
               "s_max": min(v for v in (s_max_l, s_max_r)
                            if v is not None),
               "bo_left": _core_dims(Lb_l, b_l, cover, tie_dia)[2],
               "bo_right": _core_dims(Lb_r, b_r, cover, tie_dia)[2],
               "dia": tie_dia, "dia_min": 6.0, "dia_ok": dia_ok,
               "dbL_min": dbL_min, "s_ok": s_ok,
               "hx": hx, "hx_max": 200.0, "hx_ok": hx_ok,
               "ok": tie_ok}
        _hx_txt = (f"được kẹp hx = {hx:.0f} mm ≤ 200 mm "
                   f"(§5.4.3.2.2(11)(b)). "
                   if hx is not None else
                   ("hx: D3 không kích hoạt nên không kiểm. "
                    if not d3_triggered else
                    "hx: cả 2 đầu đều miễn (7) nên không kiểm. "))
        _vgap_txt = (f"Cự ly 2 lớp thép qua chiều dày = {v_gap:.0f} "
                     "mm — ghi nhận riêng, không tính vào hx (app "
                     "chưa có input giằng qua chiều dày). "
                     if v_gap is not None else "")
        items.append({"key": "ties", "title": "Đai vùng biên",
                      "clause": "§5.4.3.4.2(9) qua §5.4.3.2.2(11)",
                      "ok": tie_ok, "mandatory": bool(tie_ok_vals),
                      "note": f"s bố trí = {tie_s:.0f} mm ≤ s_max = "
                      f"min(bo/2; 175; 8·dbL) = {s_max_l:.0f}/"
                      f"{s_max_r:.0f} mm (trái/phải; bo = "
                      f"{tie['bo_left']:.0f}/{tie['bo_right']:.0f} mm, "
                      f"dbL nhỏ nhất = {dbL_min:.0f} mm); đai "
                      f"d{tie_dia:.0f} ≥ 6 mm; khoảng cách thanh "
                      + _hx_txt + _vgap_txt +
                      "Overlapping hoops kẹp "
                      "mỗi thanh thứ 2: không có input bố trí hoop "
                      "-> chỉ ghi nhận."})
    else:
        items.append({"key": "ties", "title": "Đai vùng biên",
                      "clause": "§5.4.3.4.2(9) qua §5.4.3.2.2(11)",
                      "ok": None, "mandatory": False,
                      "note": "Không có thép dọc trong vùng biên nên "
                      "không xác định được dbL — chưa kiểm đai."})
    # ωwd sàn (4)/(9) — chỉ báo sàn
    items.append({"key": "omega_wd", "title": "Hàm lượng đai giam "
                  "ωwd", "clause": "§5.4.3.4.2(4) + (9)",
                  "ok": None, "mandatory": False,
                  "note": "Sàn yêu cầu ωwd ≥ 0,08 (§5.4.3.2.2(9) "
                  "qua (9)); ωwd bố trí và công thức đầy đủ (5.20) "
                  "cần μφ/q0 — hoãn sang v1b, không bịa số."})
    # (5) xu cho vách có cánh — thông tin
    if xu_521 is not None:
        det = []
        for tag in ("left", "right"):
            r = xu_521["per_end"].get(tag)
            if r is None:
                det.append(f"{'trái' if tag == 'left' else 'phải'}: "
                           f"không cánh / chưa tính được.")
            else:
                det.append(
                    f"{'trái' if tag == 'left' else 'phải'}: xu = "
                    f"{r['xu']:.0f} mm (νd = {r['nu_d']:.4f}, ωv = "
                    f"{r['omega_v']:.4f}, bc = {r['bc']:.0f} mm, bo = "
                    f"{r['bo']:.0f} mm) so sâu cánh sau spalling = "
                    f"{r['depth_spalled']:.0f} mm -> "
                    + ("dùng (5.20) với bề rộng cánh (hoãn v1b: cần "
                       "μφ)." if r["branch_520"] else
                       "vượt sâu cánh -> phương pháp tổng quát "
                       "(5)(b) — CHƯA KIỂM."))
        items.append({"key": "xu_521", "title": "Chiều cao vùng nén "
                      "xu (5.21) — vách có cánh",
                      "clause": "§5.4.3.4.2(5)", "ok": None,
                      "mandatory": False, "note": " ".join(det)})
    else:
        items.append({"key": "xu_521", "title": "Chiều cao vùng nén "
                      "xu (5.21) — vách có cánh",
                      "clause": "§5.4.3.4.2(5)", "ok": None,
                      "mandatory": False,
                      "note": ("Vách chữ nhật: (5) không áp dụng "
                               "(dùng (4) — hoãn v1b)."
                               if stype == "rect" else
                               "Chưa tính được xu theo (5.21) (không "
                               "xác định được bc/bo cho loại tiết diện "
                               "này) — CHƯA KIỂM, không bịa.")})
    # ε_edge (D3) — cổng yêu cầu vùng biên (user chốt 2026-12-08)
    items.append({"key": "eps_d3", "title": "Biến dạng nén mép tại "
                  "điểm thiết kế (D3)", "clause": "D3 (user chốt "
                  "2026-12-08)",
                  "ok": None, "mandatory": False, "note": eps_note})

    ok = _items_ok(items)
    if not required:
        # Không yêu cầu (D3 không kích hoạt / miễn (7) cả 2 đầu):
        # ok theo νd (mirror TCVN not-required).
        ok = bool(nu_ok)
    if not d3_triggered:
        _req_txt = (" D3 không kích hoạt (ε_edge ≤ εcu2 tại điểm thiết "
                    "kế) -> không yêu cầu vùng biên (user chốt "
                    "2026-12-08).")
    elif exempt_both:
        _req_txt = " Miễn (7) cả 2 đầu -> không yêu cầu vùng biên."
    else:
        _req_txt = (" D3 kích hoạt (ε_edge > εcu2 hoặc điểm ngoài mặt "
                    "sức bền) -> yêu cầu vùng biên (trừ đầu miễn (7)).")
    note = (f"νd = {nu_d:.4f} (≤ 0,4); hcr = {hcr:.0f} mm "
            f"(thông tin, {n_st} tầng); Lc sàn = {Lc_req:.0f} mm; "
            f"xu tại điểm biên B = "
            f"{c_neutral if c_neutral is not None else float('nan'):.0f} mm "
            f"(chỉ ghi nhận)."
            + _req_txt)
    return {"std": "ec2", "required": required,
            "criterion": "EN 1998-1 §5.4.3.4.2 (DCM) — cổng D3: "
                         "ε_edge > εcu2 (user chốt 2026-12-08)",
            "seismic": True, "nu_d": nu_d, "nu_d_max": 0.4,
            "nu_ok": nu_ok, "hcr": hcr, "hcr_raw": hcr_raw,
            "n_storeys": n_st, "h_total_mm": float(h_total),
            "h_story_mm": float(h_story),
            "Lc_req": Lc_req, "Lb_req_left": Lc_req,
            "Lb_req_right": Lc_req,
            "Lb_prov_left": Lb_l, "Lb_prov_right": Lb_r,
            "lc_ok": lc_ok, "rho_be_left": rho_l,
            "rho_be_right": rho_r, "rho_be": rho_be,
            "rho_be_min": 0.005, "rho_ok": rho_ok,
            "tie": tie, "omega_wd_req": 0.08, "omega_wd_prov": None,
            "eps_edge": eps_edge, "eps_cu2": EC2_EPS_CU2,
            "eps_trigger_d3": eps_trig,
            "eps_beyond_surface": eps_beyond,
            "xu_design": xu_design, "xu_ult": c_neutral,
            "xu_521": xu_521,
            "flange_exempt_left": ex_l, "flange_exempt_right": ex_r,
            "items": items, "ok": ok, "note": note}
