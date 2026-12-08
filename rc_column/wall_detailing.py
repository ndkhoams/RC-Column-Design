"""Cấu tạo & hàm lượng tối thiểu vách TCVN — TCVN 5574:2018 §10.3.3/§10.4.

Lát A4 (2026-12-08): CHỈ TCVN. ACI/EC2 vách vẫn chặn ở GUI nên
cấu tạo ACI/EC2 làm ở lát sau (mở rộng module này).

Điều khoản đã đối chiếu văn bản thật TCVN 5574:2018 (file
TCVN_QCVN_so_TCVN_5574_2018...doc, đã chuyển text):
- §10.3.3.1: μs = (As/(b·h0))·100% tối thiểu: 0,1% cho uốn / kéo
  lệch tâm / nén lệch tâm khi L0/h ≤ 5 (tiết diện chữ nhật; L0/i ≤
  17 nói chung); 0,25% cho nén lệch tâm khi L0/h ≥ 25 (L0/i ≥ 87);
  độ mảnh trung gian nội suy tuyến tính. Cấu kiện có cốt thép dọc
  bố trí đều theo chu vi tiết diện, và cấu kiện chịu kéo đúng tâm:
  diện tích tối thiểu toàn bộ cốt thép dọc lấy GẤP ĐÔI các giá trị
  trên và tính trên toàn bộ diện tích tiết diện bê tông.
- §10.3.3.2: cốt thép cấu tạo bắt buộc: tại vị trí thay đổi kích
  thước tiết diện; trong tường bê tông ở vị trí dưới và trên các lỗ
  mở; trong cấu kiện chịu nén lệch tâm về phía các biên nơi xuất
  hiện ứng suất kéo — khi đó μs ≥ 0,025%.
- §10.3.3.3: khoảng cách tối đa giữa các thanh thép dọc — trong
  tường bê tông cốt thép: thép đứng ≤ 2t và 400 mm (t = chiều dày
  tường), thép ngang ≤ 400 mm.
- §10.4.3: tường NÊN bố trí thép đứng + ngang đối xứng ở hai mặt
  bên, có giằng ngang (đai móc) nối thép đứng/ngang ở hai mặt đối
  diện. Khoảng cách tối đa thép đứng/ngang và giằng ngang lấy sao
  cho ngăn thép đứng chịu nén bị phình và đảm bảo tiếp nhận đều
  lực cắt. (Chữ "nên" trong chuẩn — ghi rõ trong thuyết minh.)
- §10.4.4: vùng đầu tường dọc theo chiều cao cần thép ngang dạng
  chữ U hoặc đai khép kín để neo đầu thép ngang và ngăn thép đứng
  chịu nén ở đầu tường bị phình.
- §10.4.7: số lượng thép đứng/ngang trong tường xác định theo nội
  lực; bố trí đều theo diện tích tường, tăng cường ở đầu tường và
  gần lỗ mở. (Chữ "nên" — chỉ báo cáo, không kết luận ĐẠT/KHÔNG.)

CÁCH ÁP DỤNG (ghi rõ, là diễn giải áp dụng của app, KHÔNG phải
văn bản điều khoản): §10.3.3.1 định nghĩa As là thép dọc chịu kéo
(cũng như chịu nén nếu cần theo tính toán) và mẫu số b·h0 của
tiết diện chữ nhật. Với vách, app áp dụng cho TỔNG thép đứng của
tiết diện (As_vert = tổng diện tích mọi thanh đứng trong
sec.rebars) vì vách chịu N–M hai dấu, thép đứng hai đầu đều có thể
chịu kéo/nén tùy tổ hợp; mẫu số b·h0 = tw·h0_in (h0_in = chiều
cao làm việc trong mặt phẳng mà shear đã dùng). Riêng chế độ
thép phân bố đều theo chu vi (steel_mode == "perimeter") thì áp
đúng vế "gấp đôi, tính trên toàn bộ diện tích": yêu cầu As_vert
≥ 2·μs_min·Ag.

Q1/Q3 (user chốt 2026-12-08, giữ CHƯA KIỂM vĩnh viễn, không giả
định) KHÔNG thuộc module này: cắt ngoài MP lõi C/U và trượt mạch
ngừng TCVN vẫn pending ở engine. Q2: kết luận cấu tạo RIÊNG,
không gộp vào ok_all (ok_all vẫn = ok N–M).

Module thuần: không GUI, không file IO. Mỗi hạng trả về cả số
lẫn cờ để test và thuyết minh hiển thị được, không chỉ boolean.
"""

import math

# --- Hằng số điều khoản (TCVN 5574:2018 §10.3.3/§10.4) ---
MU_S_MIN_LOW = 0.001    # §10.3.3.1: 0,1% khi L0/h ≤ 5
MU_S_MIN_HIGH = 0.0025  # §10.3.3.1: 0,25% khi L0/h ≥ 25
LAM_LOW = 5.0           # §10.3.3.1: mốc L0/h = 5
LAM_HIGH = 25.0         # §10.3.3.1: mốc L0/h = 25
MU_S_EDGE_MIN = 0.00025  # §10.3.3.2: μs ≥ 0,025% phía biên chịu kéo
SPACING_V_MAX = 400.0   # §10.3.3.3: thép đứng ≤ 2t và 400 mm
SPACING_H_MAX = 400.0   # §10.3.3.3: thép ngang ≤ 400 mm
TIE_DIA_MIN = 6.0       # §5.4.3.2.2(10P) TCVN 9386-1 qua A1: đai ≥ 6 mm


def _rot_vec(x, y, deg):
    """Xoay vectơ (x, y) ngược chiều kim đồng hồ deg độ (deg ∈ {0, 90,
    180, 270}) — cùng quy ước _rot_vec của wall_engine/wall_boundary
    (copy cục bộ để module này không import ngược engine)."""
    deg = int(deg or 0) % 360
    if deg == 90:
        return (-y, x)
    if deg == 180:
        return (-x, -y)
    if deg == 270:
        return (y, -x)
    return (x, y)


def _bar_area(dia):
    return math.pi * float(dia) ** 2 / 4.0


def _norm_bars(bars):
    """Chuẩn hoá danh sách thép thành [(x, y, dia)] ở khung trọng tâm
    canonical. bars: Rebar (có .x/.y/.dia) hoặc tuple (x, y, dia)."""
    out = []
    for b in bars or []:
        try:
            if hasattr(b, "x") and hasattr(b, "y"):
                x, y, d = float(b.x), float(b.y), float(b.dia)
            else:
                x, y, d = float(b[0]), float(b[1]), float(b[2])
        except (TypeError, ValueError, IndexError):
            continue
        if d > 0:
            out.append((x, y, d))
    return out


def mu_s_min(l0, h):
    """μs tối thiểu §10.3.3.1 theo độ mảnh L0/h (chữ nhật):
    ≤ 5 -> 0,001; ≥ 25 -> 0,0025; giữa nội suy tuyến tính."""
    if h <= 0:
        return MU_S_MIN_LOW
    lam = float(l0) / float(h)
    if lam <= LAM_LOW:
        return MU_S_MIN_LOW
    if lam >= LAM_HIGH:
        return MU_S_MIN_HIGH
    return MU_S_MIN_LOW + (MU_S_MIN_HIGH - MU_S_MIN_LOW) * (
        lam - LAM_LOW) / (LAM_HIGH - LAM_LOW)


def check_wall_detailing_tcvn(winp, *, sec, meta, Ag, Lw, tw,
                              h0_in, l0_in, boundary=None,
                              axis_in="x", rot_deg=0):
    """Kiểm tra cấu tạo & ρmin vách TCVN cho 1 tổ hợp.

    winp: WallInput (đọc steel_mode, s_h, layers_v/layers_h,
    tie_dia_be/tie_s_be). sec: Section (sec.rebars, sec.steel_area).
    meta: dict từ build_wall_section (không bắt buộc dùng, giữ để
    mở rộng). Ag/Lw/tw: mm²/mm/mm, kích thước HIỆU DỤNG theo trục
    trong/ngoài MP. h0_in: mm, chiều cao làm việc trong MP mà shear
    đã dùng (wall_shear_geometry / geom_in). l0_in: mm, chiều dài
    tính toán trong MP (slend["l0_in"]). boundary: dict vùng biên A1
    (chỉ ghi nhận, không dùng để kết luận cấu tạo). axis_in/rot_deg:
    trục trong MP sau xoay và góc xoay (như wall_boundary).
    Trả về {"items": [...], "ok": True/False/None, "note": ...};
    mỗi item {"key","title","clause","value","req","ok","note",
    "mandatory"}; ok=True khi mọi hạng BẮT BUỘC đều True (hạng
    ok=None không tính); ok=None khi không có hạng bắt buộc nào
    cho kết luận.
    """
    Lw = float(Lw)
    tw = float(tw)
    Ag = float(Ag)
    items = []

    # --- Thép đứng: tọa độ theo trục trong MP đã xoay ---
    _bars = _norm_bars(getattr(sec, "rebars", []) or [])
    _us = []
    for (x, y, d) in _bars:
        rx, ry = _rot_vec(x, y, rot_deg)
        _us.append((rx if str(axis_in) == "x" else ry, d))
    As_vert = sum(_bar_area(d) for (_u, d) in _us)

    # --- (a) μs thép đứng (§10.3.3.1) ---
    mu_min = mu_s_min(l0_in, Lw)
    lam = float(l0_in) / Lw if Lw > 0 else 0.0
    if str(getattr(winp, "steel_mode", "") or "") == "perimeter":
        # Thép phân bố đều theo chu vi: gấp đôi, trên toàn bộ Ag.
        req_As = 2.0 * mu_min * Ag
        mu_prov = As_vert / Ag if Ag > 0 else 0.0
        items.append({
            "key": "mu_s", "title": "Hàm lượng thép đứng μs",
            "clause": "TCVN 5574:2018 §10.3.3.1",
            "value": As_vert, "req": req_As,
            "ok": bool(As_vert >= req_As), "mandatory": True,
            "note": (f"Chế độ thép phân bố đều theo chu vi: yêu cầu "
                     f"As ≥ 2·μs_min·Ag = 2·{mu_min * 100:.3f}%·"
                     f"{Ag:.0f} = {req_As:.0f} mm² (μs_prov = "
                     f"{mu_prov * 100:.3f}% trên Ag). L0/h = {lam:.2f} "
                     f"-> μs_min = {mu_min * 100:.3f}%. Áp dụng tổng "
                     f"thép đứng — xem ghi chú module."),
        })
    else:
        if h0_in is None or float(h0_in) <= 0:
            items.append({
                "key": "mu_s", "title": "Hàm lượng thép đứng μs",
                "clause": "TCVN 5574:2018 §10.3.3.1",
                "value": As_vert, "req": None,
                "ok": None, "mandatory": True,
                "note": ("Không tính được h0 trong mặt phẳng nên μs "
                         "chưa kiểm được (h0_in thiếu)."),
            })
        else:
            mu_prov = As_vert / (tw * float(h0_in))
            items.append({
                "key": "mu_s", "title": "Hàm lượng thép đứng μs",
                "clause": "TCVN 5574:2018 §10.3.3.1",
                "value": mu_prov, "req": mu_min,
                "ok": bool(mu_prov >= mu_min), "mandatory": True,
                "note": (f"μs = As/(tw·h0) = {As_vert:.0f}/"
                         f"({tw:.0f}·{float(h0_in):.0f}) = "
                         f"{mu_prov * 100:.3f}%. L0/h = {lam:.2f} -> "
                         f"μs_min = {mu_min * 100:.3f}%. Áp dụng tổng "
                         f"thép đứng — xem ghi chú module."),
            })

    # --- (b) Khoảng cách thép đứng (§10.3.3.3): theo tọa độ thật ---
    _uniq_u = sorted({round(u, 6) for (u, _d) in _us})
    if len(_uniq_u) < 2:
        items.append({
            "key": "spacing_v", "title": "Khoảng cách thép đứng",
            "clause": "TCVN 5574:2018 §10.3.3.3",
            "value": None, "req": min(2.0 * tw, SPACING_V_MAX),
            "ok": None, "mandatory": True,
            "note": ("Chỉ có < 2 vị trí thép đứng phân biệt nên "
                     "không đo được khoảng cách lớn nhất."),
        })
    else:
        gaps = [_uniq_u[i + 1] - _uniq_u[i]
                for i in range(len(_uniq_u) - 1)]
        max_gap = max(gaps)
        lim_v = min(2.0 * tw, SPACING_V_MAX)
        items.append({
            "key": "spacing_v", "title": "Khoảng cách thép đứng",
            "clause": "TCVN 5574:2018 §10.3.3.3",
            "value": max_gap, "req": lim_v,
            "ok": bool(max_gap <= lim_v), "mandatory": True,
            "note": (f"Khe lớn nhất giữa 2 thanh đứng kề nhau (theo "
                     f"tọa độ thật) = {max_gap:.0f} mm; giới hạn "
                     f"min(2t; 400) = min({2.0 * tw:.0f}; 400) = "
                     f"{lim_v:.0f} mm."),
        })

    # --- (c) Khoảng cách thép ngang (§10.3.3.3) ---
    s_h = float(getattr(winp, "s_h", 0.0) or 0.0)
    items.append({
        "key": "spacing_h", "title": "Khoảng cách thép ngang",
        "clause": "TCVN 5574:2018 §10.3.3.3",
        "value": s_h, "req": SPACING_H_MAX,
        "ok": bool(s_h > 0 and s_h <= SPACING_H_MAX), "mandatory": True,
        "note": ("Thép ngang không có tọa độ thanh trong model tiết "
                 "diện nên kiểm theo bước s_h nhập vào; giới hạn "
                 "400 mm."),
    })

    # --- (d) Hai mặt (§10.4.3 — chữ "nên") ---
    layers_v = int(getattr(winp, "layers_v", 0) or 0)
    layers_h = int(getattr(winp, "layers_h", 0) or 0)
    items.append({
        "key": "two_faces", "title": "Thép 2 mặt (đứng + ngang)",
        "clause": "TCVN 5574:2018 §10.4.3",
        "value": (layers_v, layers_h), "req": (2, 2),
        "ok": bool(layers_v >= 2 and layers_h >= 2), "mandatory": True,
        "note": (f"Số lớp thép đứng/ngang = {layers_v}/{layers_h} "
                 f"(yêu cầu 2/2 để đối xứng 2 mặt). §10.4.3 dùng chữ "
                 f'"nên" (khuyến nghị) — app vẫn kiểm như hạng bắt '
                 f"buộc và ghi rõ nguồn chữ."),
    })

    # --- (e) Thép ngang vùng đầu tường (§10.4.4) ---
    tie_dia = float(getattr(winp, "tie_dia_be", 0.0) or 0.0)
    tie_s = float(getattr(winp, "tie_s_be", 0.0) or 0.0)
    items.append({
        "key": "end_ties", "title": "Thép ngang vùng đầu tường",
        "clause": "TCVN 5574:2018 §10.4.4",
        "value": (tie_dia, tie_s), "req": (TIE_DIA_MIN, None),
        "ok": bool(tie_dia >= TIE_DIA_MIN and tie_s > 0),
        "mandatory": True,
        "note": (f"Đai vùng đầu tường d{tie_dia:.0f} a{tie_s:.0f} "
                 f"(dạng chữ U hoặc đai khép kín; đường kính ≥ "
                 f"6 mm theo §5.4.3.2.2(10P) TCVN 9386-1:2025 qua "
                 f"A1). Thiếu đai = không neo được đầu thép ngang."),
    })

    # --- (f) Lỗ mở (§10.3.3.2): CHƯA KIỂM ---
    items.append({
        "key": "openings", "title": "Thép cấu tạo quanh lỗ mở",
        "clause": "TCVN 5574:2018 §10.3.3.2",
        "value": None, "req": None, "ok": None, "mandatory": False,
        "note": ("CHƯA KIỂM — app chưa có dữ liệu lỗ mở (chỉ DXF có "
                 "holes, chưa có thép quanh lỗ trong model). Phần "
                 "μs ≥ 0,025% phía biên chịu kéo đã được bao bởi "
                 "hạng (a) vì μs_min ≥ 0,1% > 0,025%."),
    })

    # --- (g) Giằng ngang thân (§10.4.3): CHƯA KIỂM ---
    items.append({
        "key": "web_ties", "title": "Giằng ngang thân vách (đai móc)",
        "clause": "TCVN 5574:2018 §10.4.3",
        "value": None, "req": None, "ok": None, "mandatory": False,
        "note": ("CHƯA KIỂM — app chưa có ô nhập giằng ngang thân "
                 "vách (Qsw cắt ngoài MP cũng = 0 vì lý do này)."),
    })

    # --- (h) §10.4.7 phân bố đều + tăng cường đầu: chỉ báo cáo ---
    _max_gap = None
    for it in items:
        if it["key"] == "spacing_v" and it["value"] is not None:
            _max_gap = it["value"]
    _strengthened = str(
        getattr(winp, "steel_mode", "") or "") == "boundary"
    if _max_gap is not None:
        _dist_note = (f"Chỉ báo cáo (chuẩn dùng chữ 'nên'): khe "
                      f"thép đứng lớn nhất = {_max_gap:.0f} mm")
    else:
        _dist_note = ("Chỉ báo cáo (chuẩn dùng chữ 'nên'): chưa đo "
                      "được khe thép đứng")
    _dist_note += ("; đầu tường đã tăng cường (chế độ thép tập "
                   "trung vùng biên)." if _strengthened else
                   "; đầu tường CHƯA tăng cường riêng (chế độ thép "
                   "phân bố đều theo chu vi).")
    items.append({
        "key": "distribution", "title": "Phân bố đều + tăng cường đầu",
        "clause": "TCVN 5574:2018 §10.4.7",
        "value": _max_gap, "req": None, "ok": None, "mandatory": False,
        "note": _dist_note,
    })

    mand = [it for it in items if it.get("mandatory")]
    vals = [it["ok"] for it in mand if it["ok"] is not None]
    ok = (bool(all(vals)) if vals else None)
    return {
        "items": items, "ok": ok,
        "As_vert": As_vert, "mu_s_min": mu_min, "l0_h": lam,
        "note": ("Cấu tạo & ρmin vách TCVN 5574:2018 §10.3.3/§10.4; "
                 "kết luận RIÊNG từng hạng, không gộp vào D/C N–M "
                 "(Q2)."),
    }
