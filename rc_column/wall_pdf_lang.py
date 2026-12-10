"""Nhãn song ngữ (VN/EN) cho 2 PDF vách — lát B2+B3 (2026-12-09).

Theo đúng pattern PDF EN của cột (`aci_pdf_summary.py`): bảng cục
bộ tra TRƯỚC, thiếu key mới nhờ tới `lang.T(vi, lang)` trung tâm.
`lang="VN"` (mặc định): trả nguyên chuỗi — PDF tiếng Việt không đổi
một ký tự. `lang="EN"`: tra bảng WALL_EN dưới đây.

PHẠM VI DỊCH (user chốt B3 2026-12-09: mỗi loại vách xuất 2 PDF
VN + EN, SỐ LIỆU GIỐNG HỆT, chỉ khác ngôn ngữ):
- PDF tóm tắt: dịch ĐẦY ĐỦ mọi nhãn/tiêu đề/cột bảng (builder tự
  dựng chuỗi nên mọi nhãn đều qua T()).
- PDF chi tiết: dịch khung (tiêu đề, phụ đề theo chuẩn/loại, caption
  hình, box D/C, ghi chú phạm vi) + tiêu đề mục/thẻ (bảng
  DETAIL_TITLES_EN) + từ kết luận trong `result` (ĐẠT/KHÔNG ĐẠT/
  CHƯA KIỂM). Dòng diễn giải trong thân thẻ (công thức + trích dẫn
  điều khoản, số liệu đã giống hệt) GIỮ TIẾNG VIỆT ở lát này —
  dịch toàn bộ thân thẻ cần luồn `lang` qua `build_wall_detail_sections`
  (hàng trăm chuỗi), làm riêng nếu user yêu cầu sau.

Tiêu đề metadata (đặt theo mẫu cột — VN 'KIỂM TRA KNCL CỘT BTCT',
EN 'RC COLUMN DESIGN REPORT'):
- Vách VN: 'KIỂM TRA KNCL VÁCH BTCT'; vách EN: 'RC WALL DESIGN REPORT'.
  (Trước B2, cả 2 PDF vách ghi nhầm tiêu đề metadata của CỘT.)
"""

from .lang import T as _T_central

WALL_EN = {
    # --- Tiêu đề tài liệu ---
    "KIỂM TRA KHẢ NĂNG CHỊU LỰC VÁCH BÊ TÔNG CỐT THÉP":
        "REINFORCED CONCRETE WALL STRENGTH CHECK",
    "KIỂM TRA KNCL VÁCH BTCT": "RC WALL DESIGN REPORT",
    "THUYẾT MINH TÍNH TOÁN VÁCH BTCT":
        "RC WALL DESIGN CALCULATION REPORT",
    # --- Tên loại tiết diện ---
    "Vách chữ nhật": "Rectangular wall",
    "Vách đầu to (Barbell)": "Barbell wall",
    "Vách chữ T": "T-shaped wall",
    "Vách chữ L": "L-shaped wall",
    "Lõi C": "C-core",
    "Lõi U": "U-core",
    "Tiết diện DXF": "DXF section",
    # --- Tiêu đề mục PDF tóm tắt ---
    "THÔNG TIN CHUNG": "GENERAL INFORMATION",
    "VẬT LIỆU": "MATERIALS",
    "TIẾT DIỆN": "SECTION",
    "BỐ TRÍ CỐT THÉP DỌC": "LONGITUDINAL REINFORCEMENT LAYOUT",
    "NỘI LỰC KIỂM TRA": "DESIGN INTERNAL FORCES",
    "CHIỀU DÀI TÍNH TOÁN & HIỆU ỨNG UỐN DỌC":
        "EFFECTIVE LENGTH & SECOND-ORDER EFFECTS",
    "KẾT QUẢ KIỂM TRA KHẢ NĂNG CHỊU LỰC":
        "AXIAL-BENDING CAPACITY CHECK RESULTS",
    "KIỂM TRA KHẢ NĂNG CHỊU CẮT": "SHEAR CAPACITY CHECK",
    # --- Nhãn hàng: thông tin chung / vật liệu ---
    "Tiêu chuẩn": "Standard",
    "Cấu kiện": "Member",
    "Bê tông": "Concrete",
    "Cường độ chịu nén, R<sub>b</sub>":
        "Compressive strength, R<sub>b</sub>",
    "Cường độ chịu kéo, R<sub>bt</sub>":
        "Tensile strength, R<sub>bt</sub>",
    "Mô đun đàn hồi, E<sub>b</sub>":
        "Modulus of elasticity, E<sub>b</sub>",
    "Cốt thép dọc": "Longitudinal reinforcement",
    "Cường độ chịu kéo, R<sub>s</sub>":
        "Tensile strength, R<sub>s</sub>",
    "Cường độ chịu nén, R<sub>sc</sub>":
        "Compressive strength, R<sub>sc</sub>",
    "Mô đun đàn hồi, E<sub>s</sub>":
        "Modulus of elasticity, E<sub>s</sub>",
    "Thép đai": "Stirrup steel",
    "Cường độ chịu cắt, R<sub>sw</sub>":
        "Shear strength, R<sub>sw</sub>",
    "Cường độ bê tông, f'c": "Concrete strength, f'c",
    "Mô đun đàn hồi bê tông, Ec":
        "Concrete modulus of elasticity, Ec",
    "Cường độ thép dọc, fy": "Longitudinal steel strength, fy",
    "Cường độ thép đai, fyt": "Stirrup steel strength, fyt",
    "Mô đun đàn hồi thép, Es": "Steel modulus of elasticity, Es",
    "Cường độ bê tông, fck": "Concrete strength, fck",
    "Cường độ tính toán, fcd": "Design strength, fcd",
    "Mô đun đàn hồi, Ecm": "Modulus of elasticity, Ecm",
    "Cường độ thép dọc, fyk": "Longitudinal steel strength, fyk",
    "Cường độ tính toán, fyd": "Design strength, fyd",
    "Cường độ thép đai, fyd": "Stirrup steel strength, fyd",
    # --- Nhãn hàng: tiết diện / thép / nội lực ---
    "Loại tiết diện": "Section type",
    "Kích thước Lw × tw": "Dimensions Lw × tw",
    "Kích thước (bbox) Lw × tw": "Dimensions (bbox) Lw × tw",
    "Diện tích bê tông, A<sub>g</sub>": "Concrete area, A<sub>g</sub>",
    "Lớp bảo vệ cốt đai, c": "Stirrup cover, c",
    "Số lượng thép": "Number of bars",
    "Diện tích thép, A<sub>s</sub>": "Steel area, A<sub>s</sub>",
    "Hàm lượng thép dọc, μ": "Longitudinal reinforcement ratio, μ",
    "Lực dọc tính toán, N": "Design axial force, N",
    "Mô men ban đầu, M2, M3": "Initial moments, M2, M3",
    # --- Nhãn hàng: độ mảnh & bậc 2 ---
    "Chiều cao Lx, Ly": "Heights Lx, Ly",
    "Hệ số ψx, ψy": "Factors ψx, ψy",
    "Chiều dài tính toán, L0x, L0y": "Effective lengths, L0x, L0y",
    "Độ mảnh, λx, λy (giới hạn 120 — §10.2.2)":
        "Slenderness, λx, λy (limit 120 — §10.2.2)",
    "Độ mảnh, λx, λy": "Slenderness, λx, λy",
    "Giới hạn độ mảnh, λlim": "Slenderness limit, λlim",
    "Kết luận độ mảnh (§10.2.2)": "Slenderness verdict (§10.2.2)",
    "Kết luận độ mảnh": "Slenderness verdict",
    "Độ lệch tâm ban đầu, e0x, e0y":
        "Initial eccentricities, e0x, e0y",
    "Lực tới hạn Euler, Ncr,x, Ncr,y":
        "Euler critical loads, Ncr,x, Ncr,y",
    "Hệ số uốn dọc, ηx, ηy": "Second-order factors, ηx, ηy",
    "Hệ số phóng đại, δns": "Magnification factors, δns",
    "Hệ số bậc 2": "Second-order factors",
    # --- Nhãn hàng: kết quả N–M ---
    "Mô men sau uốn dọc, M2*, M3*": "Magnified moments, M2*, M3*",
    "Mô men tổng, Mα": "Resultant moment, Mα",
    "Lực dọc giới hạn, BN": "Limit axial force, BN",
    "Mô men giới hạn tại N, Mα,u": "Limit moment at N, Mα,u",
    "Tỉ số sử dụng, D/C (FS)": "Utilisation ratio, D/C (FS)",
    "Kết luận N–M": "N–M verdict",
    # --- Caption biểu đồ ---
    "Biểu đồ tương tác N–Mα": "N–Mα interaction diagram",
    "Mặt cắt M2–M3": "M2–M3 section",
    "Mặt cắt tiết diện vách (có vùng nén tại điểm B)":
        "Wall section (with compression zone at point B)",
    "Mặt cắt tiết diện vách": "Wall section",
    # --- Bảng cắt ---
    "Trong mặt phẳng": "In-plane",
    "Ngoài mặt phẳng": "Out-of-plane",
    "Thép ngang bố trí": "Horizontal steel provided",
    "Lực cắt tính toán, V2 / V3": "Design shear forces, V2 / V3",
    "Lực cắt tính toán, V_d": "Design shear force, V_d",
    "Lực cắt tính toán, V_Ed": "Design shear force, V_Ed",
    "Kích thước tiết diện, b × h<sub>0</sub>":
        "Section size, b × h<sub>0</sub>",
    "Kích thước tiết diện, b × d": "Section size, b × d",
    "q<sub>sw</sub> được kể": "q<sub>sw</sub> counted",
    "Hệ số φ<sub>n</sub> (§8.1.3.3.2)": "Factor φ<sub>n</sub> (§8.1.3.3.2)",
    "[Q]<sub>1</sub> (dải nén xiên, (88))":
        "[Q]<sub>1</sub> (inclined compression strut, (88))",
    "Q<sub>b</sub> (vết nứt xiên)": "Q<sub>b</sub> (inclined crack)",
    "Q<sub>sw</sub> (vết nứt xiên)": "Q<sub>sw</sub> (inclined crack)",
    "[Q]<sub>2</sub> (vết nứt xiên)": "[Q]<sub>2</sub> (inclined crack)",
    "Khả năng chịu cắt, V<sub>cap</sub>":
        "Shear capacity, V<sub>cap</sub>",
    "Tỉ số sử dụng, D/C": "Utilisation ratio, D/C",
    "Khả năng chịu cắt của bê tông": "Concrete shear capacity",
    "Khả năng chịu cắt của thép": "Steel shear capacity",
    "Khả năng chịu cắt danh nghĩa, Vn": "Nominal shear strength, Vn",
    "Giới hạn Vn, Vn,max": "Vn limit, Vn,max",
    "Khả năng chịu cắt, φVn": "Shear capacity, φVn",
    "Khả năng chịu cắt của bê tông, V_Rd,c":
        "Concrete shear capacity, V_Rd,c",
    "Khả năng chịu cắt của thép, V_Rd,s":
        "Steel shear capacity, V_Rd,s",
    "Giới hạn nén xiên, V_Rd,max": "Crushing limit, V_Rd,max",
    "Khả năng chịu cắt, V_Rd": "Shear capacity, V_Rd",
    # --- Từ kết luận ---
    "ĐẠT": "PASS",
    "KHÔNG ĐẠT": "FAIL",
    "ĐẠT — λx, λy ≤ 120": "PASS — λx, λy ≤ 120",
    "KHÔNG ĐẠT — có λ > 120": "FAIL — some λ > 120",
    "CHƯA KIỂM": "NOT CHECKED",
    "— (chưa tính được)": "— (not computed)",
    "(không phóng đại)": "(not amplified)",
    "— (không có thép ngang)": "— (no horizontal steel)",
}

# Tiêu đề mục/thẻ PDF chi tiết (build_wall_detail_sections) -> EN.
# Chỉ dịch tiêu đề; dòng diễn giải trong thân thẻ giữ tiếng Việt
# ở lát B2+B3 (xem ghi chú đầu module).
DETAIL_TITLES_EN = {
    # Mục
    "VẬT LIỆU": "MATERIALS",
    "TIẾT DIỆN & BỐ TRÍ THÉP": "SECTION & REINFORCEMENT LAYOUT",
    "CHIỀU DÀI TÍNH TOÁN & BẬC 2":
        "EFFECTIVE LENGTH & SECOND-ORDER EFFECTS",
    "CHIỀU DÀI TÍNH TOÁN & KIỂM TRA ĐỘ MẢNH":
        "EFFECTIVE LENGTH & SLENDERNESS CHECK",
    "ĐỘ LỆCH TÂM TĨNH HỌC, NGẪU NHIÊN & BAN ĐẦU":
        "STATIC, ACCIDENTAL & INITIAL ECCENTRICITIES",
    "HỆ SỐ UỐN DỌC & MÔ MEN PHÓNG ĐẠI":
        "SECOND-ORDER FACTORS & MAGNIFIED MOMENTS",
    "MẶT TƯƠNG TÁC N–Mα & D/C": "N–Mα INTERACTION SURFACE & D/C",
    "MẶT CẮT M2–M3": "M2–M3 SECTION",
    "KIỂM TRA N–M (SONG TRỤC)": "N–M CHECK (BIAXIAL)",
    "KIỂM TRA CẮT": "SHEAR CHECK",
    "CẤU TẠO & PHẦN CHƯA KIỂM": "DETAILING & UNCHECKED ITEMS",
    "PHẠM VI & PHẦN CHƯA KIỂM": "SCOPE & UNCHECKED ITEMS",
    # Thẻ
    "Bê tông": "Concrete",
    "Cốt thép dọc": "Longitudinal reinforcement",
    "Bố trí thép dọc": "Longitudinal reinforcement layout",
    "Tiết diện": "Section",
    "Cấu tạo / ρmin": "Detailing / ρmin",
    "Cắt trong MP": "In-plane shear",
    "Diễn giải kết luận M2–M3": "M2–M3 verdict notes",
    "Ghi chú giới hạn độ mảnh": "Slenderness limit note",
    "Ghi chú phạm vi kết luận": "Scope of verdicts note",
    "Kiểm tra cắt — Ngoài mặt phẳng (V3)":
        "Shear check — Out-of-plane (V3)",
    "Kiểm tra cắt — Trong mặt phẳng (V2)":
        "Shear check — In-plane (V2)",
    "Kết luận độ mảnh": "Slenderness verdict",
    "Kết quả mục 5 — Mô men thiết kế":
        "Section 5 results — Design moments",
    "L0 & độ mảnh — Phương X (trong MP)":
        "L0 & slenderness — Direction X (in-plane)",
    "L0 & độ mảnh — Phương Y (ngoài MP)":
        "L0 & slenderness — Direction Y (out-of-plane)",
    "L0 & độ mảnh — ngoài MP": "L0 & slenderness — out-of-plane",
    "L0 & độ mảnh — trong MP": "L0 & slenderness — in-plane",
    "N–M song trục": "Biaxial N–M",
    "Phạm vi & phương pháp — đọc trước khi đối chiếu":
        "Scope & method — read before checking",
    "Trượt mạch ngừng": "Sliding at construction joint",
    "Trượt mạch ngừng chân vách":
        "Sliding at wall-base construction joint",
    "Tỷ số sử dụng (D/C) — N–M": "Utilisation ratio (D/C) — N–M",
    "Vùng biên": "Boundary element",
    "Vùng biên & cấu tạo": "Boundary element & detailing",
    "Vùng biên TCVN (TCVN 9386-1:2025 §5.4.3.4, DCM)":
        "TCVN boundary element (TCVN 9386-1:2025 §5.4.3.4, DCM)",
    "X": "X",
    "Y": "Y",
    "Điểm A / B trên M2–M3": "Points A / B on M2–M3",
    "Điểm giới hạn B": "Limit point B",
    "Điểm tải A": "Load point A",
    "Đường bao M2–M3": "M2–M3 envelope",
    "Đối chiếu nhãn độ lệch tâm với trang web":
        "Eccentricity label check against website",
    "Độ lệch tâm — Phương X (trong MP)":
        "Eccentricity — Direction X (in-plane)",
    "Độ lệch tâm — Phương Y (ngoài MP)":
        "Eccentricity — Direction Y (out-of-plane)",
}

SECTION_TYPE_VN = {
    "rect": "Vách chữ nhật",
    "barbell": "Vách đầu to (Barbell)",
    "tee": "Vách chữ T",
    "ell": "Vách chữ L",
    "c-core": "Lõi C",
    "u-core": "Lõi U",
    "dxf": "Tiết diện DXF",
}

STD_NAME = {
    "tcvn": "TCVN 5574:2018",
    "aci": "ACI 318-19",
    "ec2": "EC2 EN 1992-1-1",
}


def T(vi: str, lang: str = "VN") -> str:
    """Dịch chuỗi VN sang EN cho PDF vách (pattern cột).

    lang="VN" (mặc định): trả nguyên chuỗi. lang="EN": tra bảng
    WALL_EN trước, thiếu key mới nhờ tới T(vi, lang) trung tâm.
    """
    if lang != "EN":
        return vi
    hit = WALL_EN.get(vi)
    if hit is not None:
        return hit
    try:
        return _T_central(vi, lang)
    except Exception:
        return vi


def section_type_name(stype, lang: str = "VN") -> str:
    """Tên loại tiết diện theo ngôn ngữ."""
    vn = SECTION_TYPE_VN.get(str(stype or "rect") or "rect",
                             "Vách chữ nhật")
    return T(vn, lang)


def detail_title(title, lang: str = "VN") -> str:
    """Dịch tiêu đề mục/thẻ PDF chi tiết; không có trong bảng
    thì giữ nguyên (không đoán).

    Tiêu đề động dạng "Gốc (hậu tố)" — vd "Bê tông (B30)" — thì
    dịch phần gốc theo bảng và giữ nguyên hậu tố (tên cấp)."""
    if lang != "EN":
        return title
    s = str(title)
    hit = DETAIL_TITLES_EN.get(s)
    if hit is not None:
        return hit
    if s.endswith(")") and " (" in s:
        base, suffix = s.rsplit(" (", 1)
        hit = DETAIL_TITLES_EN.get(base)
        if hit is not None:
            return f"{hit} ({suffix}"
    return s


def verdict_token(text, lang: str = "VN") -> str:
    """Dịch từ kết luận trong chuỗi `result` của thẻ (ĐẠT /
    KHÔNG ĐẠT / CHƯA KIỂM). Thứ tự quan trọng: KHÔNG ĐẠT trước
    ĐẠT để không dịch chồng."""
    if lang != "EN" or text is None:
        return text
    s = str(text)
    s = s.replace("KHÔNG ĐẠT", "FAIL")
    s = s.replace("CHƯA KIỂM", "NOT CHECKED")
    s = s.replace("ĐẠT", "PASS")
    return s


def meta_title(lang: str = "VN") -> str:
    """Tiêu đề metadata PDF vách theo ngôn ngữ."""
    return T("KIỂM TRA KNCL VÁCH BTCT", lang)
