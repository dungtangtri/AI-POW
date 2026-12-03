from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
AI_SERVICE_DIR = str(PROJECT_ROOT / "ai-rbac-service")
if AI_SERVICE_DIR not in sys.path:
    sys.path.insert(0, AI_SERVICE_DIR)

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor

from src.data_generator import (
    generate_benchmark_dataset,
    generate_historical_logs,
    generate_users,
)
from src.ml_engine import (
    PrivilegeCreepAnalyzer,
    UEBAAnomalyDetector,
    evaluate_benchmark,
)
from src.policy_engine import PolicyEngine

HUST_RED = RGBColor(0xAA, 0x1D, 0x2B)
NAVY = RGBColor(0x0F, 0x3D, 0x6E)
TEXT_DARK = RGBColor(0x11, 0x18, 0x27)
MUTED = RGBColor(0x4B, 0x55, 0x63)


def _set_cell_shading(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_margins(cell, top: int = 90, bottom: int = 90, left: int = 120, right: int = 120) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _set_table_borders(table, color: str = "94A3B8") -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'  <w:bottom w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'  <w:left w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'  <w:right w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        f'  <w:insideV w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def _apply_cover_page_border(section) -> None:
    sectPr = section._sectPr
    pgBorders = parse_xml(
        f'<w:pgBorders {nsdecls("w")} w:offsetFrom="page">'
        f'  <w:top w:val="double" w:sz="12" w:space="24" w:color="AA1D2B"/>'
        f'  <w:left w:val="double" w:sz="12" w:space="24" w:color="AA1D2B"/>'
        f'  <w:bottom w:val="double" w:sz="12" w:space="24" w:color="AA1D2B"/>'
        f'  <w:right w:val="double" w:sz="12" w:space="24" w:color="AA1D2B"/>'
        f'</w:pgBorders>'
    )
    sectPr.append(pgBorders)


def _clear_section_borders(section) -> None:
    sectPr = section._sectPr
    pgBorders = parse_xml(
        f'<w:pgBorders {nsdecls("w")} w:offsetFrom="page">'
        f'  <w:top w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:bottom w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'</w:pgBorders>'
    )
    sectPr.append(pgBorders)


def _add_page_number_field(paragraph) -> None:
    run = paragraph.add_run()
    run.font.name = "Times New Roman"
    run.font.size = Pt(11)
    fld = parse_xml(f'<w:fldSimple {nsdecls("w")} w:instr="PAGE"/>')
    paragraph._p.append(fld)


def _configure_hust_margins(section) -> None:
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(3.5)
    section.right_margin = Cm(2.0)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)


def _configure_styles(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(13)
    normal.font.color.rgb = TEXT_DARK
    rPr = normal._element.get_or_add_rPr()
    rFonts = parse_xml(
        f'<w:rFonts {nsdecls("w")} w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
    )
    rPr.append(rFonts)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def _add_body(doc: Document, text: str, indent: bool = True, bold_prefix: str | None = None) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.first_line_indent = Cm(1.0) if indent else Cm(0)
    if bold_prefix:
        r0 = p.add_run(bold_prefix)
        r0.bold = True
        r0.font.name = "Times New Roman"
        r0.font.size = Pt(13)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(13)


def _add_bullet(doc: Document, bold_prefix: str, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(4)
    r0 = p.add_run(bold_prefix)
    r0.bold = True
    r0.font.name = "Times New Roman"
    r0.font.size = Pt(13)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(13)


def _add_chapter(doc: Document, title: str, page_break_before: bool = False) -> None:
    if page_break_before:
        doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(title)
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(15)
    r.font.color.rgb = NAVY


def _add_sec(doc: Document, title: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(title)
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(13.5)
    r.font.color.rgb = HUST_RED


def _add_styled_table(
    doc: Document,
    caption: str,
    headers: list[str],
    rows: list[list[str]],
    col_widths_cm: list[float],
    font_pt: int = 11,
) -> None:
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(6)
    cap.paragraph_format.space_after = Pt(4)
    cap.paragraph_format.keep_with_next = True
    rc = cap.add_run(caption)
    rc.bold = True
    rc.italic = True
    rc.font.name = "Times New Roman"
    rc.font.size = Pt(12)
    rc.font.color.rgb = NAVY

    table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(table)

    for j, h in enumerate(headers):
        cell = table.cell(0, j)
        cell.width = Cm(col_widths_cm[j])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_cell_shading(cell, "0F3D6E")
        _set_cell_margins(cell)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Times New Roman"
        r.font.size = Pt(font_pt)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for i, row in enumerate(rows, start=1):
        bg = "FFFFFF" if i % 2 == 1 else "F8FAFC"
        for j, val in enumerate(row):
            cell = table.cell(i, j)
            cell.width = Cm(col_widths_cm[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_shading(cell, bg)
            _set_cell_margins(cell)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(val)
            r.bold = (j == 0)
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_pt)
            r.font.color.rgb = TEXT_DARK

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def _add_figure(doc: Document, img_path: Path, caption: str, width_cm: float = 14.5) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Cm(width_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(8)
    rc = p_cap.add_run(caption)
    rc.italic = True
    rc.bold = True
    rc.font.name = "Times New Roman"
    rc.font.size = Pt(12)
    rc.font.color.rgb = NAVY


def build_hust_midterm_report(output_path: Path) -> None:
    assets_dir = Path(__file__).resolve().parent / "assets_hust"
    arch_png = assets_dir / "architecture_light.png"
    creep_png = assets_dir / "privilege_creep_light.png"
    bm_png = assets_dir / "benchmark_light.png"

    # Compute exact live metrics so report matches code & slides 100%
    users = generate_users()
    user_map = {u.user_id: u for u in users}
    hist_logs = generate_historical_logs(users, days=30, seed=42)
    detector = UEBAAnomalyDetector(contamination=0.05, random_state=42).fit(hist_logs)
    engine = PolicyEngine(detector)
    bm_reqs, bm_labels = generate_benchmark_dataset(users, seed=42)
    bm = evaluate_benchmark(engine, user_map, bm_reqs, bm_labels)
    s_m = bm["static_rbac"]
    a_m = bm["ai_rbac"]
    findings = PrivilegeCreepAnalyzer().analyze(users, hist_logs)

    doc = Document()
    _configure_styles(doc)

    # =========================================================================
    # SECTION 1: HUST POSTGRADUATE COVER PAGE
    # =========================================================================
    sec1 = doc.sections[0]
    _configure_hust_margins(sec1)
    _apply_cover_page_border(sec1)

    def cover_line(text: str, size: int, bold: bool = False, italic: bool = False,
                   color: RGBColor = TEXT_DARK, space_after: int = 6) -> None:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.25
        r = p.add_run(text)
        r.bold = bold
        r.italic = italic
        r.font.name = "Times New Roman"
        r.font.size = Pt(size)
        r.font.color.rgb = color

    cover_line("ĐẠI HỌC BÁCH KHOA HÀ NỘI", 15, bold=True, color=NAVY, space_after=2)
    cover_line("TRƯỜNG CÔNG NGHỆ THÔNG TIN VÀ TRUYỀN THÔNG", 14, bold=True, color=NAVY, space_after=4)
    cover_line("──────────────────────────", 12, color=HUST_RED, space_after=24)

    cover_line("BÁO CÁO TIẾN ĐỘ GIỮA KÌ", 22, bold=True, color=HUST_RED, space_after=6)
    cover_line("BẬC ĐÀO TẠO: SAU ĐẠI HỌC (THẠC SĨ)", 13, bold=True, color=NAVY, space_after=20)

    cover_line("HỌC PHẦN: IT6012 - GIẢI PHÁP AN NINH MẠNG CHO DOANH NGHIỆP", 13.5, bold=True, color=TEXT_DARK, space_after=18)

    cover_line("ĐỀ TÀI NGHIÊN CỨU & TRIỂN KHAI:", 13, bold=True, color=MUTED, space_after=6)
    cover_line(
        "Phân tích và Hiện thực hóa Mô hình AI-Powered RBAC\ntrong Kiến trúc Zero Trust Doanh nghiệp",
        17, bold=True, color=NAVY, space_after=6,
    )
    cover_line(
        "(Dựa trên bài báo: AI-Powered Role-Based Access Control (RBAC): Automating Policy Enforcement in Enterprise Environments, JACS, 02/2025)",
        11.5, italic=True, color=MUTED, space_after=24,
    )

    p_gv = doc.add_paragraph()
    p_gv.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_gv.paragraph_format.left_indent = Cm(0.8)
    p_gv.paragraph_format.space_after = Pt(14)
    r_gv = p_gv.add_run("Giảng viên hướng dẫn: ....................................................................................")
    r_gv.bold = True
    r_gv.font.name = "Times New Roman"
    r_gv.font.size = Pt(13)

    _add_styled_table(
        doc,
        caption="Danh sách Học viên Thực hiện (Nhóm 3 Thành viên)",
        headers=["STT", "Họ và tên", "Mã học viên", "Email HUST", "Vai trò chính"],
        rows=[
            ["1", "Trần Minh Quang", "20261269M", "Quang.TM261269M@sis.hust.edu.vn", "Frontend React, Docker/Colab, Phản biện & Báo cáo"],
            ["2", "Nguyễn Khánh Linh", "20261272M", "linh.nk261272M@sis.hust.edu.vn", "AI-RBAC FastAPI PDP, ML UEBA & Benchmark"],
            ["3", "Tăng Trí Dũng", "20261277M", "Dung.TT261277M@sis.hust.edu.vn", "Kiến trúc Zero Trust, Spring Boot PEP & PostgreSQL"],
        ],
        col_widths_cm=[1.1, 3.6, 2.5, 4.9, 3.4],
        font_pt=10.5,
    )

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(28)
    cover_line("Hà Nội, tháng 12 năm 2026", 13, bold=True, color=NAVY, space_after=0)

    # =========================================================================
    # SECTION 2: MAIN BODY (NO PAGE BORDER, HEADER & FOOTER PAGE NUMBERS)
    # =========================================================================
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    _configure_hust_margins(sec2)
    _clear_section_borders(sec2)

    sec2.header.is_linked_to_previous = False
    hp = sec2.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run("ĐHBK Hà Nội — Trường CNTT&TT | IT6012 - Giải Pháp An Ninh Mạng Cho Doanh Nghiệp")
    hr.italic = True
    hr.font.name = "Times New Roman"
    hr.font.size = Pt(10)
    hr.font.color.rgb = MUTED

    sec2.footer.is_linked_to_previous = False
    fp = sec2.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr_lbl = fp.add_run("Trang ")
    fr_lbl.font.name = "Times New Roman"
    fr_lbl.font.size = Pt(11)
    _add_page_number_field(fp)

    # Front Matter: Table of Contents + Acronyms + List of Figures/Tables
    _add_chapter(doc, "MỤC LỤC")
    _add_styled_table(
        doc,
        caption="Cấu trúc Nội dung Báo cáo Giữa kì (Cập nhật số trang tự động trong Word khi cần)",
        headers=["Mục", "Nội dung chính"],
        rows=[
            ["Mở đầu", "Danh mục các chữ viết tắt; Danh mục hình vẽ và bảng biểu"],
            ["Chương 1", "Đặt vấn đề và Đánh giá Phản biện Bài báo Gốc (1.1 – 1.3)"],
            ["Chương 2", "Cơ sở Lý thuyết và Kiến trúc Hệ thống Đề xuất (2.1 – 2.4)"],
            ["Chương 3", "Kết quả Triển khai và Kiểm chứng Bước đầu — Tiến độ Giữa kì (3.1 – 3.3)"],
            ["Chương 4", "Phân công Nhóm, Hạn chế Hiện tại và Kế hoạch Hoàn thiện Cuối kì (4.1 – 4.3)"],
            ["Tham khảo", "Danh mục Tài liệu Tham khảo chuẩn IEEE ([1]–[9])"],
        ],
        col_widths_cm=[3.2, 12.3],
        font_pt=11.5,
    )

    _add_chapter(doc, "DANH MỤC CÁC CHỮ VIẾT TẮT")
    _add_styled_table(
        doc,
        caption="Bảng 0.1: Giải thích các thuật ngữ viết tắt sử dụng trong báo cáo",
        headers=["Chữ viết tắt", "Tiếng Anh đầy đủ", "Nghĩa tiếng Việt / Vai trò"],
        rows=[
            ["RBAC", "Role-Based Access Control", "Kiểm soát truy cập dựa trên vai trò"],
            ["ABAC", "Attribute-Based Access Control", "Kiểm soát truy cập dựa trên thuộc tính ngữ cảnh"],
            ["IAM", "Identity and Access Management", "Quản trị danh tính và quyền truy cập"],
            ["ZTA", "Zero Trust Architecture", "Kiến trúc Không tin cậy mặc định (NIST SP 800-207)"],
            ["PEP", "Policy Enforcement Point", "Điểm thực thi chính sách (Spring Boot Backend)"],
            ["PDP", "Policy Decision Point", "Điểm ra quyết định chính sách (FastAPI AI Service)"],
            ["UEBA", "User and Entity Behavior Analytics", "Phân tích hành vi người dùng và thực thể"],
            ["XAI", "Explainable Artificial Intelligence", "Trí tuệ nhân tạo có khả năng giải thích"],
            ["SoD", "Separation of Duties", "Nguyên tắc phân tách nhiệm vụ chống xung đột quyền"],
            ["HMAC", "Hash-based Message Authentication Code", "Mã xác thực thông điệp băm dùng khóa bí mật chung"],
            ["JWT", "JSON Web Token", "Chuỗi xác thực phiên mang thông tin danh tính"],
            ["MFA", "Multi-Factor Authentication", "Xác thực đa yếu tố"],
            ["HIPAA / GDPR", "Health Insurance Portability / General Data Protection", "Quy định bảo vệ dữ liệu y tế (Mỹ) và cá nhân (EU)"],
            ["SOX / PCI-DSS", "Sarbanes-Oxley / Payment Card Industry DSS", "Chuẩn kiểm soát tài chính và bảo mật dữ liệu thẻ"],
        ],
        col_widths_cm=[2.8, 6.1, 6.6],
        font_pt=10.5,
    )

    _add_chapter(doc, "DANH MỤC HÌNH VẼ VÀ BẢNG BIỂU")
    _add_bullet(doc, "Hình 2.1: ", "Kiến trúc Hệ thống Microservice Zero Trust 2 Chiều (NIST SP 800-207).")
    _add_bullet(doc, "Hình 3.1: ", "Phát hiện và Thu hồi Tự động Privilege Creep trên 30 ngày Logs.")
    _add_bullet(doc, "Hình 3.2: ", "So sánh Hiệu năng Bảo mật Static RBAC vs AI-Powered RBAC (300 Benchmark Requests).")
    _add_bullet(doc, "Bảng 2.1: ", "Ánh xạ các chuẩn tuân thủ doanh nghiệp vào tài nguyên hệ thống FinHealth.")
    _add_bullet(doc, "Bảng 3.1: ", "Lược đồ 7 bảng cơ sở dữ liệu PostgreSQL 16 (Flyway V1 & V2).")
    _add_bullet(doc, "Bảng 3.2: ", "Tổng hợp kết quả kiểm thử tự động và tích hợp hai chiều tính đến Giữa kì.")
    _add_bullet(doc, "Bảng 3.3: ", "Số liệu đánh giá định lượng trên tập 300 truy vấn mô phỏng.")
    _add_bullet(doc, "Bảng 4.1 & 4.2: ", "Phân công tiến độ Giữa kì và Lộ trình hoàn thiện Cuối kì của 3 học viên.")

    # =========================================================================
    # CHƯƠNG 1
    # =========================================================================
    _add_chapter(doc, "CHƯƠNG 1: ĐẶT VẤN ĐỀ VÀ ĐÁNH GIÁ PHẢN BIỆN BÀI BÁO GỐC", page_break_before=True)

    _add_sec(doc, "1.1 Bối cảnh bài toán và hạn chế của RBAC truyền thống")
    _add_body(
        doc,
        "Sự dịch chuyển mạnh mẽ của các doanh nghiệp sang hạ tầng điện toán đám mây (Cloud) và kiến trúc vi dịch vụ (Microservices) "
        "đặt ra yêu cầu cấp thiết về kiểm soát truy cập đối với các tài nguyên nhạy cảm như hồ sơ bệnh án điện tử, giao dịch tài chính và dữ liệu nhân sự [1]. "
        "Trong suốt nhiều thập kỷ, mô hình Kiểm soát truy cập dựa trên vai trò (RBAC — Role-Based Access Control) theo chuẩn NIST [2] đã chứng minh "
        "tính hiệu quả nhờ nguyên tắc tách biệt người dùng khỏi quyền trực tiếp thông qua vai trò công việc.",
    )
    _add_body(
        doc,
        "Tuy nhiên, khi quy mô tổ chức mở rộng lên hàng nghìn nhân sự và hàng trăm dịch vụ phân tán, RBAC truyền thống bộc lộ ba hạn chế nghiêm trọng. "
        "Thứ nhất là hiện tượng bùng nổ vai trò (Role Explosion) và lỗi cấu hình thủ công khi quản trị viên phải duy trì ma trận quyền phức tạp. "
        "Thứ hai là tính chất mù ngữ cảnh (Context-blindness): RBAC tĩnh chỉ trả lời câu hỏi 'Ai có quyền gì?' tại thời điểm cấp quyền, hoàn toàn bỏ qua ngữ cảnh lúc truy cập "
        "như thời điểm nửa đêm, thiết bị chưa được quản lý, địa chỉ IP bất thường hay hành vi tải xuống hàng loạt dữ liệu. "
        "Thứ ba là hiểm họa tích tụ đặc quyền (Privilege Creep): nhân sự khi luân chuyển phòng ban, tham gia dự án mới hoặc thăng chức thường được cấp thêm quyền mới nhưng quyền cũ bị quên thu hồi, "
        "làm phình bề mặt tấn công (Attack Surface) và vi phạm nguyên tắc Đặc quyền tối thiểu (Least Privilege).",
    )

    _add_sec(doc, "1.2 Tổng quan phương pháp luận của bài báo Muppalaneni et al. (2025)")
    _add_body(
        doc,
        "Bài báo gốc 'AI-Powered Role-Based Access Control (RBAC): Automating Policy Enforcement in Enterprise Environments' của nhóm tác giả Muppalaneni et al. "
        "(Journal of Advanced Computing Systems, 02/2025) [1] đề xuất tích hợp Học máy (Machine Learning) và phân tích hành vi vào vòng đời RBAC thông qua ba giai đoạn khép kín. "
        "Ở Pha 1 (Defining Roles and Access Control Policies), AI phân tích dữ liệu lịch sử truy cập và cơ cấu tổ chức để tự động gợi ý vai trò, đồng thời ánh xạ chính sách tuân thủ theo các tiêu chuẩn như GDPR, HIPAA và SOC 2. "
        "Ở Pha 2 (AI-Driven Policy Enforcement), hệ thống giám sát liên tục hoạt động người dùng theo thời gian thực để phát hiện truy cập trái phép, duy trì Least Privilege và tự động sinh nhật ký kiểm toán (Automated Audit Trails). "
        "Ở Pha 3 (ML for Continuous Improvement), mô hình học máy vận hành chu trình 6 bước gồm thu thập dữ liệu, phân tích, phát hiện bất thường, phản ứng sự cố (kích hoạt MFA hoặc khóa tạm thời), nhận diện Privilege Creep và tối ưu hóa chính sách.",
    )

    _add_sec(doc, "1.3 Đánh giá phản biện khoa học và mục tiêu mở rộng của nhóm")
    _add_body(
        doc,
        "Dưới góc độ nghiên cứu bậc Sau đại học, nhóm nhận thấy bài báo gốc có giá trị định hướng tổng quan tốt khi nhấn mạnh vào bài toán Privilege Creep và xu hướng hội tụ với Zero Trust. "
        "Tuy nhiên, đây là một bài báo tổng quan khái niệm (Conceptual Survey) nên vẫn tồn tại ba khoảng trống khoa học quan trọng mà nhóm đã chủ động khắc phục trong đề tài này:",
    )
    _add_bullet(
        doc,
        "Thiếu kiến trúc kỹ thuật và thuật toán cụ thể: ",
        "Bài báo chỉ đề cập chung chung đến 'AI/ML' mà chưa chỉ rõ mô hình thuật toán nào được dùng cho phát hiện bất thường hay khai phá quyền, cũng như chưa có công thức kết hợp điểm rủi ro và cơ chế giải thích (XAI).",
    )
    _add_bullet(
        doc,
        "Thiếu dữ liệu thực nghiệm và số liệu định lượng: ",
        "Bài báo không trình bày tập dữ liệu thử nghiệm hay các chỉ số đánh giá kinh điển như Precision, Recall, F1-Score và tỷ lệ báo động giả (FPR).",
    )
    _add_bullet(
        doc,
        "Chất lượng tài liệu tham khảo chưa đồng đều: ",
        "Một số nguồn trích dẫn trong bài gốc chưa thực sự sát với bài toán kiểm soát truy cập doanh nghiệp (ví dụ tài liệu [7] của bài gốc bàn về nhận diện vi phạm tốc độ giao thông bằng CNN+IoT, hay [14–15] bàn về AI trong tuyển dụng nhân sự). Do đó, nhóm giữ khung ý tưởng của bài gốc nhưng chuẩn hóa cơ sở lý thuyết bằng các tài liệu uy tín của NIST, IEEE và ACM [2]–[8].",
    )

    # =========================================================================
    # CHƯƠNG 2
    # =========================================================================
    _add_chapter(doc, "CHƯƠNG 2: CƠ SỞ LÝ THUYẾT VÀ KIẾN TRÚC HỆ THỐNG ĐỀ XUẤT", page_break_before=True)

    _add_sec(doc, "2.1 Chuẩn hóa theo NIST RBAC và Kiến trúc Zero Trust (NIST SP 800-207)")
    _add_body(
        doc,
        "Thay vì loại bỏ RBAC truyền thống, giải pháp của nhóm kết hợp nền tảng NIST RBAC [2] với kiến trúc Zero Trust Architecture theo chuẩn NIST SP 800-207 [3] dựa trên nguyên lý 'Không tin cậy mặc định, luôn luôn xác minh' (Never Trust, Always Verify). "
        "Lớp luật cứng RBAC và Phân tách nhiệm vụ (Separation of Duties — SoD) luôn được kiểm tra trước nhằm đảm bảo trí tuệ nhân tạo không bao giờ được phép cấp quyền vượt quá ranh giới chức danh công việc. "
        "Sau khi vượt qua lớp kiểm tra tĩnh, mọi yêu cầu truy cập đều phải đi qua Điểm thực thi chính sách (PEP — Policy Enforcement Point) để hỏi ý kiến Điểm ra quyết định chính sách (PDP — Policy Decision Point) về điểm rủi ro hành vi và ngữ cảnh theo thời gian thực.",
    )

    _add_sec(doc, "2.2 Kiến trúc Microservice 2 chiều và Giao tiếp giữa các Thành phần")
    _add_body(
        doc,
        "Để chứng minh tính khả thi trong môi trường triển khai thực tế của doanh nghiệp, nhóm xây dựng hệ thống theo kiến trúc Microservice gồm ba dịch vụ độc lập kết nối với cơ sở dữ liệu PostgreSQL 16 (Hình 2.1). "
        "Dịch vụ backend-spring (Java 21 + Spring Boot 3.4) đóng vai trò PEP, quản trị danh tính IAM và cung cấp API nghiệp vụ gắn với PostgreSQL. "
        "Dịch vụ ai-rbac-service (Python + FastAPI) đóng vai trò PDP chứa mô hình học máy UEBA và bộ phân tích Privilege Creep. "
        "Giao diện frontend-web (React 18 + TypeScript + Tailwind CSS) phục vụ người dùng cuối và quản trị viên an ninh mạng (SOC).",
    )
    _add_figure(
        doc,
        arch_png,
        "Hình 2.1: Kiến trúc Hệ thống Microservice Zero Trust 2 Chiều (NIST SP 800-207).",
        width_cm=15.0,
    )
    _add_body(
        doc,
        "Hệ thống hiện thực hóa hai luồng giao tiếp hai chiều rõ rệt: (1) Ở chiều kiểm soát truy cập thời gian thực, khi người dùng gọi API nghiệp vụ, Spring AOP Aspect chặn yêu cầu và gọi POST /api/v1/evaluate sang FastAPI PDP kèm toàn bộ ngữ cảnh (giờ truy cập, trạng thái thiết bị tin cậy, điểm rủi ro IP, số lượng bản ghi, trạng thái MFA) để cưỡng chế HTTP 200, 428 hoặc 403; "
        "(2) Ở chiều quản trị chủ động, AI Service định kỳ gọi GET /api/internal/iam/snapshot để thu thập trạng thái quyền và lịch sử 30 ngày từ PostgreSQL, sau đó chủ động gọi ngược POST /api/internal/permissions/revoke sang Spring Boot để thu hồi quyền dư thừa trực tiếp trong cơ sở dữ liệu.",
    )

    _add_sec(doc, "2.3 Thiết kế Cơ chế Bảo mật Truyền thông, Vô hiệu hóa JWT và Tuân thủ")
    _add_body(
        doc,
        "Khi triển khai mô hình Microservice có luồng gọi ngược thu hồi quyền từ AI Service sang Backend, việc bảo vệ các endpoint quản trị nội bộ là yêu cầu bắt buộc về an toàn thông tin. Nhóm thiết kế ba lớp bảo vệ chuyên sâu trên backend-spring:",
    )
    _add_bullet(
        doc,
        "Xác thực Service-to-Service bằng HMAC-SHA256: ",
        "Mọi yêu cầu tới /api/internal/** phải đi qua bộ lọc HmacInternalAuthFilter, bắt buộc mang ba header X-Service-Id, X-Timestamp và X-Signature = HMAC_SHA256(secret, timestamp + '.' + method + '.' + path + '.' + body). Bộ lọc kiểm tra độ lệch thời gian tối đa ±60 giây nhằm chống tấn công phát lại (Replay Attack) và sử dụng MessageDigest.isEqual nhằm chống tấn công đo thời gian (Timing Attack).",
    )
    _add_bullet(
        doc,
        "Vô hiệu hóa JWT tức thời qua token_version: ",
        "Do JWT mang tính phi trạng thái (stateless), nếu chỉ xóa quyền trong bảng user_permissions thì token cũ chưa hết hạn vẫn có thể còn giá trị phiên. Khi thực thi lệnh revoke từ AI Service, Spring Boot đồng thời tăng cột token_version trong bảng users lên 1 đơn vị. Bộ lọc JwtAuthFilter đối chiếu claim 'ver' trong JWT với PostgreSQL và trả về ngay mã lỗi 401 TOKEN_INVALIDATED_BY_REVOCATION nếu token đã lỗi thời.",
    )
    _add_bullet(
        doc,
        "Chính sách Fail-Closed và Fallback khi PDP gặp sự cố: ",
        "Spring Boot đặt ngưỡng timeout 1.5 giây khi gọi FastAPI. Nếu AI Service không phản hồi, hệ thống áp dụng Fail-Closed (từ chối truy cập và ghi cờ FAIL_CLOSED) đối với các tài nguyên nhạy cảm cao (HIPAA, SOX, PCI-DSS, GDPR, SOC 2), và chỉ cho phép Fallback về Static RBAC đối với dữ liệu công khai/ít nhạy cảm.",
    )

    _add_styled_table(
        doc,
        caption="Bảng 2.1: Ánh xạ các chuẩn tuân thủ doanh nghiệp vào tài nguyên hệ thống FinHealth",
        headers=["Chuẩn tuân thủ", "Tài nguyên bảo vệ", "Độ nhạy cảm", "Biện pháp kiểm soát chính"],
        rows=[
            ["HIPAA", "patient_records, non_sensitive_patient_info", "0.95 / 0.40", "Bảo vệ hồ sơ bệnh án PHI, chống xem trộm trái ca trực"],
            ["GDPR", "employee_hr_data", "0.75", "Giới hạn truy cập dữ liệu nhân sự, phát hiện export hàng loạt"],
            ["SOX", "financial_reports, client_transactions", "0.85 / 0.95", "Áp dụng Separation of Duties (SoD) & Audit Trail bất biến"],
            ["PCI-DSS", "client_transactions", "0.95", "Kiểm soát chặt export dữ liệu giao dịch thẻ & bắt buộc MFA"],
            ["SOC 2", "system_configs", "0.80", "Giám sát thay đổi cấu hình hệ thống & lưu vết không chối bỏ"],
        ],
        col_widths_cm=[2.6, 5.2, 2.4, 5.3],
        font_pt=10.5,
    )

    _add_sec(doc, "2.4 Mô hình Học máy UEBA, Chấm điểm Rủi ro XAI và Phát hiện Privilege Creep")
    _add_body(
        doc,
        "Trong ai-rbac-service, nhóm sử dụng thuật toán học không giám sát Isolation Forest [4] (150 cây quyết định, contamination = 0.05) thay vì mạng học sâu có giám sát, bởi trong doanh nghiệp thực tế lượng log bình thường rất lớn nhưng mẫu tấn công có nhãn cực kỳ khan hiếm và độ trễ suy luận cần đạt mức mili-giây. "
        "Mô hình tiếp nhận 9 đặc trưng hành vi: mã hóa chu kỳ giờ truy cập (sin/cos), cờ ngoài giờ hành chính (< 7h hoặc >= 20h), cờ cuối tuần, độ tin cậy thiết bị, điểm rủi ro IP, độ nhạy cảm tài nguyên, mức độ hành động (read = 0.20, write = 0.50, export = 0.85, delete = 1.00) và log1p(số bản ghi yêu cầu). "
        "Điểm bất thường ML được chuẩn hóa về [0.0, 1.0] theo phân vị P10–P99 trên tập log lịch sử 30 ngày.",
    )
    _add_body(
        doc,
        "Để đảm bảo tính minh bạch khi kiểm toán (Explainable AI — XAI), điểm rủi ro tổng hợp kết hợp điểm học máy với 5 trọng số ngữ cảnh Zero Trust (ngoài giờ +0.20, thiết bị lạ +0.25, IP rủi ro cao +0.25 hoặc trung bình +0.12, export/delete khối lượng lớn >= 100 bản ghi +0.20, thiếu MFA trên tài nguyên nhạy cảm +0.10) theo công thức: Risk = min(1.0, 0.35 * ML_Score + 0.70 * Contextual_Risk). "
        "PEP phân tầng phản ứng thành ba mức: ALLOW (Risk < 0.40), STEP_UP_MFA (0.40 <= Risk < 0.70 — trả HTTP 428 để xác thực OTP bổ sung tránh gián đoạn công việc) và DENY_AND_ALERT (Risk >= 0.70 — chặn HTTP 403 và cảnh báo SOC).",
    )
    _add_body(
        doc,
        "Đối với bài toán Privilege Creep, mô-đun PrivilegeCreepAnalyzer đối chiếu tập quyền hiện hành của từng tài khoản trong PostgreSQL với hai tham chiếu: (1) tập quyền thực tế được sử dụng trong cửa sổ 30 ngày gần nhất và (2) đường cơ sở nhóm đồng cấp (Peer-Group Baseline — những quyền được ít nhất 50% nhân sự cùng vai trò sử dụng). Bất kỳ quyền nào không dùng và lệch chuẩn đồng cấp đều được đánh dấu là quyền dư thừa để AI Service phát lệnh thu hồi.",
    )

    # =========================================================================
    # CHƯƠNG 3
    # =========================================================================
    _add_chapter(doc, "CHƯƠNG 3: KẾT QUẢ TRIỂN KHAI VÀ KIỂM CHỨNG BƯỚC ĐẦU (TIẾN ĐỘ GIỮA KÌ)", page_break_before=True)

    _add_sec(doc, "3.1 Tổ chức mã nguồn Monorepo và Lược đồ Cơ sở dữ liệu PostgreSQL 16")
    _add_body(
        doc,
        "Tính đến thời điểm báo cáo giữa kì, nhóm đã hoàn thiện triển khai và đồng bộ toàn bộ mã nguồn lên GitHub (https://github.com/dungtangtri/AI-POW) với cấu trúc phân tách rõ ràng từng thư mục cấu phần gồm: backend-spring/ (Java 21 + Spring Boot 3.4), ai-rbac-service/ (Python FastAPI + ML Engine), frontend-web/ (React 18 + Vite + TypeScript), colab-poc/ (Streamlit & Google Colab chạy trực tuyến cho nhóm), slides/ và docs/, đi kèm docker-compose.yml để triển khai đồng bộ cùng PostgreSQL 16.",
    )
    _add_body(
        doc,
        "Thay vì dùng cơ sở dữ liệu nhúng bộ nhớ tạm (như H2), toàn bộ hệ thống chạy trên PostgreSQL 16 thật với công cụ quản lý phiên bản lược đồ Flyway (V1__init_schema.sql và V2__widen_audit_resource.sql) gồm 7 bảng như mô tả ở Bảng 3.1.",
    )

    _add_styled_table(
        doc,
        caption="Bảng 3.1: Lược đồ 7 bảng cơ sở dữ liệu PostgreSQL 16 (Flyway V1 & V2)",
        headers=["Tên bảng", "Các trường trọng tâm", "Vai trò trong hệ thống"],
        rows=[
            ["users", "id, username, password_hash, role, department, previous_department, token_version", "Lưu danh tính IAM, vai trò và phiên bản JWT chống dùng lại token cũ"],
            ["user_permissions", "id, user_id (FK), permission_key, active, granted_at, revoked_at, revoked_by", "Quản lý tập quyền động; bị cập nhật active=false khi AI thu hồi"],
            ["patient_records", "id, patient_code, full_name, diagnosis, ward, sensitivity_level", "Dữ liệu nghiệp vụ Y tế chuẩn HIPAA (6 bản ghi mẫu)"],
            ["client_transactions", "id, tx_code, client_name, amount_usd, account_masked, region", "Dữ liệu nghiệp vụ Tài chính chuẩn SOX/PCI-DSS (6 bản ghi mẫu)"],
            ["employee_hr_records", "id, emp_code, full_name, salary_band, department, review_note", "Dữ liệu nghiệp vụ Nhân sự chuẩn GDPR (5 bản ghi mẫu)"],
            ["access_audit_logs", "id, request_id, event_time, user_id, resource, static_decision, ai_decision, risk_score, xai_reasons_json, enforcement_mode", "Lưu vết mọi quyết định kiểm soát truy cập & dữ liệu lịch sử 30 ngày"],
            ["revocation_events", "id, user_id, revoked_permissions_json, reason, triggered_by, compliance_risks, created_at", "Lưu lịch sử các lệnh thu hồi quyền tự động từ AI Service sang Spring Boot"],
        ],
        col_widths_cm=[3.5, 6.2, 5.8],
        font_pt=10,
    )

    _add_sec(doc, "3.2 Kịch bản FinHealth Enterprise và Kết quả Kiểm thử Tự động")
    _add_body(
        doc,
        "Nhóm thiết kế kịch bản doanh nghiệp giả lập FinHealth Enterprise kết hợp hai lĩnh vực Y tế và Tài chính gồm 18 nhân sự thuộc 6 vai trò (Doctor, Nurse, HR_Staff, Financial_Analyst, IT_Admin, Intern), kèm 1.800 bản ghi truy cập bình thường trong 30 ngày. "
        "Trong đó, 3 tài khoản chuyển công tác nội bộ được cài sẵn quyền tồn dư (Privilege Creep) nhưng không hề sử dụng các quyền cũ này trong 30 ngày gồm: u_hr_01 (HR_Staff chuyển từ Finance), u_nurse_02 (Nurse từng tham gia IT Migration) và u_intern_01 (Intern luân chuyển từ HR).",
    )

    _add_styled_table(
        doc,
        caption="Bảng 3.2: Tổng hợp kết quả kiểm thử tự động và tích hợp tính đến Giữa kì",
        headers=["Hạng mục kiểm thử", "Công cụ / Môi trường", "Kết quả xác minh thực tế"],
        rows=[
            ["Core ML & Policy Engine (8 tests)", "pytest (test_ai_rbac.py)", "8/8 PASSED — Kiểm tra Normal, Kịch bản A/B/C, Privilege Creep & Audit Logger"],
            ["FastAPI AI Service API (4 tests)", "pytest + TestClient (test_api.py)", "4/4 PASSED — Kiểm tra /evaluate, /scan, chữ ký HMAC-SHA256 trên /auto-revoke & /benchmark"],
            ["Spring Boot + PostgreSQL 16 (4 tests)", "Maven + JUnit 5 + Flyway (ai_rbac_test)", "4/4 PASSED — Kiểm tra HTTP 200/403/428, OTP MFA, từ chối HMAC sai 401 & vô hiệu JWT cũ"],
            ["Frontend Web Build", "TypeScript + Vite (frontend-web)", "Build sạch 0 lỗi (1.582 modules, 653 ms)"],
            ["Live 2-Way E2E Smoke Test", "FastAPI (:8000) ↔ Spring (:8080) ↔ PG 16", "Pass 100% cả 6 bước: Normal 200, Insider 03:00 AM 403, MFA 428→200, Auto-Revoke & 401"],
        ],
        col_widths_cm=[4.2, 4.3, 7.0],
        font_pt=10.5,
    )

    _add_sec(doc, "3.3 Kết quả Thực nghiệm Privilege Creep và Benchmark Bước đầu")
    _add_body(
        doc,
        "Khi kích hoạt luồng quét từ FastAPI sang Spring Boot trên dữ liệu PostgreSQL, mô-đun PrivilegeCreepAnalyzer phát hiện chính xác 3/18 tài khoản bị tích tụ đặc quyền (Hình 3.1): u_hr_01 (cấp 7, chỉ dùng 4 — dư 42.9%), u_nurse_02 (cấp 5, chỉ dùng 3 — dư 40.0%) và u_intern_01 (cấp 3, chỉ dùng 1 — dư 66.7%). Sau khi AI Service gửi yêu cầu POST /api/internal/permissions/revoke kèm chữ ký HMAC hợp lệ, Spring Boot thu hồi toàn bộ 7 quyền dư thừa trên PostgreSQL và đưa mức độ tuân thủ Least Privilege từ 86.0% lên 100.0%.",
    )
    _add_figure(
        doc,
        creep_png,
        "Hình 3.1: Phát hiện và Thu hồi Tự động Privilege Creep trên 30 ngày Logs.",
        width_cm=13.5,
    )
    _add_body(
        doc,
        "Trên tập kiểm thử định lượng gồm 300 truy vấn mô phỏng (200 truy vấn bình thường giờ hành chính, 40 vi phạm RBAC tĩnh và 60 tấn công nội bộ/chiếm đoạt tài khoản đúng Role vào khung giờ 01:00–04:30 từ thiết bị lạ và IP rủi ro cao), kết quả so sánh giữa Static RBAC và AI-Powered RBAC được tổng hợp tại Hình 3.2 và Bảng 3.3.",
    )
    _add_figure(
        doc,
        bm_png,
        "Hình 3.2: So sánh Hiệu năng Bảo mật Static RBAC vs AI-Powered RBAC (300 Benchmark Requests).",
        width_cm=13.5,
    )
    _add_styled_table(
        doc,
        caption="Bảng 3.3: Số liệu đánh giá định lượng trên tập 300 truy vấn mô phỏng",
        headers=["Chỉ số đánh giá", "Static RBAC", "AI-Powered RBAC", "Nhận xét kỹ thuật"],
        rows=[
            ["Insider Threat Detection", f"{s_m['insider_recall']*100:.1f}% (0/{s_m['insider_total']})", f"{a_m['insider_recall']*100:.1f}% ({a_m['insider_caught']}/{a_m['insider_total']})", "Static RBAC mù ngữ cảnh nên bỏ sót toàn bộ tấn công đúng Role"],
            ["RBAC Violation Detection", f"{s_m['rbac_recall']*100:.1f}% ({s_m['rbac_caught']}/{s_m['rbac_total']})", f"{a_m['rbac_recall']*100:.1f}% ({a_m['rbac_caught']}/{a_m['rbac_total']})", "Lớp luật cứng RBAC chặn ngay tại cổng PEP"],
            ["Overall Recall", f"{s_m['recall']*100:.1f}%", f"{a_m['recall']*100:.1f}%", "Phát hiện đầy đủ cả vi phạm tĩnh và bất thường hành vi"],
            ["Precision / F1-Score", f"{s_m['precision']*100:.1f}% / {s_m['f1']*100:.1f}%", f"{a_m['precision']*100:.1f}% / {a_m['f1']*100:.1f}%", "F1-Score tăng thêm +42.9 điểm phần trăm"],
            ["False Positive Rate (FPR)", f"{s_m['fpr']*100:.1f}%", f"{a_m['fpr']*100:.1f}%", "Đạt 0% trên tập kiểm thử sạch; cần đo thêm với dữ liệu nhiễu"],
        ],
        col_widths_cm=[3.8, 2.8, 3.0, 5.9],
        font_pt=10.5,
    )

    # =========================================================================
    # CHƯƠNG 4
    # =========================================================================
    _add_chapter(doc, "CHƯƠNG 4: PHÂN CÔNG NHÓM, HẠN CHẾ HIỆN TẠI VÀ KẾ HOẠCH HOÀN THIỆN CUỐI KÌ", page_break_before=True)

    _add_sec(doc, "4.1 Phân công công việc và mức độ hoàn thành Giữa kì")
    _add_body(
        doc,
        "Nhóm phân chia khối lượng công việc theo từng cấu phần kiến trúc nhằm phát huy thế mạnh chuyên môn của mỗi học viên và đảm bảo khả năng tích hợp song song (Bảng 4.1).",
    )
    _add_styled_table(
        doc,
        caption="Bảng 4.1: Phân công nhiệm vụ và kết quả hoàn thành Giữa kì của 3 Học viên",
        headers=["Học viên (Mã HV)", "Cấu phần phụ trách", "Công việc đã hoàn thành (Giữa kì)", "Trạng thái"],
        rows=[
            ["Tăng Trí Dũng\n(20261277M)", "backend-spring/\nPostgreSQL 16", "Thiết kế kiến trúc Microservice Zero Trust; cài đặt Spring Boot PEP, JWT token_version, bộ lọc HMAC-SHA256, Flyway V1/V2 và 4 Integration Tests trên PostgreSQL.", "Hoàn thành khung lõi & kiểm thử"],
            ["Nguyễn Khánh Linh\n(20261272M)", "ai-rbac-service/\nML & Benchmark", "Xây dựng FastAPI PDP; huấn luyện IsolationForest UEBA; thiết kế công thức Risk Score + XAI; cài đặt Privilege Creep & HMAC Auto-Revoke; chạy 12 Pytest & Benchmark.", "Hoàn thành khung lõi & kiểm thử"],
            ["Trần Minh Quang\n(20261269M)", "frontend-web/\ncolab-poc/ & Docs", "Phát triển giao diện React Portal + MFA Modal; đóng gói Docker Compose & Colab Notebook; phản biện 3 khoảng trống bài gốc; tổng hợp Báo cáo & Slide Giữa kì.", "Hoàn thành giai đoạn Giữa kì"],
        ],
        col_widths_cm=[3.3, 2.9, 6.9, 2.4],
        font_pt=10.5,
    )

    _add_sec(doc, "4.2 Tự đánh giá các hạn chế hiện tại của giai đoạn Giữa kì")
    _add_body(
        doc,
        "Mặc dù hệ thống Microservice hai chiều đã vận hành thông suốt trên PostgreSQL 16 và vượt qua toàn bộ bài kiểm thử chức năng, nhóm tự nhận diện bốn hạn chế cần tiếp tục giải quyết sau buổi báo cáo giữa kì:",
    )
    _add_bullet(
        doc,
        "Tập dữ liệu benchmark còn lý tưởng (chưa có nhiễu thực tế): ",
        "Bộ 300 truy vấn hiện tại phân tách khá rõ ràng giữa giờ hành chính và khung giờ tấn công 01:00–04:30 nên chưa phản ánh các tình huống hợp pháp có yếu tố bất thường như nhân viên làm thêm giờ (overtime) hoặc đi công tác khác múi giờ.",
    )
    _add_bullet(
        doc,
        "Mới triển khai đơn mô hình học máy: ",
        "Hiện tại PDP mới sử dụng thuật toán Isolation Forest, chưa thực hiện thực nghiệm đối chứng định lượng với các thuật toán phát hiện bất thường khác như One-Class SVM hay Local Outlier Factor (LOF).",
    )
    _add_bullet(
        doc,
        "Chưa kiểm thử tải và độ trễ (Latency/Throughput): ",
        "Việc chèn bước gọi REST đồng bộ từ Spring Boot PEP sang FastAPI PDP làm tăng độ trễ xử lý yêu cầu; nhóm chưa đo đạc thông số p95/p99 latency dưới tải đồng thời cao.",
    )
    _add_bullet(
        doc,
        "Chưa đào sâu phân tích Case Study và đối chiếu sản phẩm thương mại: ",
        "Nội dung giữa kì tập trung vào thiết kế kiến trúc và kiểm chứng kỹ thuật; phần phân tích sâu Case Study Y tế (HIPAA) / Tài chính (SOX, PCI-DSS) và đối chiếu với Entra ID PIM, AWS IAM Access Analyzer, Okta hay OPA sẽ được mở rộng ở giai đoạn cuối kì.",
    )

    _add_sec(doc, "4.3 Kế hoạch hoàn thiện hướng tới Báo cáo Cuối kì")
    _add_styled_table(
        doc,
        caption="Bảng 4.2: Lộ trình công việc hoàn thiện cho Báo cáo Cuối kì",
        headers=["Giai đoạn", "Hạng mục nâng cấp", "Người phụ trách", "Tiêu chí nghiệm thu cuối kì"],
        rows=[
            ["Tuần 1 sau GK", "Mở rộng tập dữ liệu có nhiễu (Noisy Traffic: tăng ca, công tác, break-glass)", "Nguyễn Khánh Linh", "Đo chính xác đánh đổi FPR–Recall và đường cong Precision–Recall"],
            ["Tuần 2 sau GK", "So sánh đa mô hình: Isolation Forest vs One-Class SVM vs LOF", "Nguyễn Khánh Linh", "Bảng so sánh F1, FPR và thời gian suy luận trung bình (ms)"],
            ["Tuần 2 sau GK", "Kiểm thử tải PEP ↔ PDP (k6/Locust) & cơ chế Cache/Circuit Breaker", "Tăng Trí Dũng", "Báo cáo p95 latency và chứng minh Fail-Closed hoạt động dưới tải"],
            ["Tuần 3 sau GK", "Hoàn thiện 2 Case Study, đối chiếu công cụ thương mại & rủi ro triển khai AI (Data Poisoning, Privacy)", "Trần Minh Quang", "Báo cáo cuối kì hoàn chỉnh 20–25 trang & kịch bản bảo vệ Demo full-stack"],
        ],
        col_widths_cm=[2.4, 5.6, 2.9, 4.6],
        font_pt=10.5,
    )

    # =========================================================================
    # TÀI LIỆU THAM KHẢO
    # =========================================================================
    _add_chapter(doc, "TÀI LIỆU THAM KHẢO", page_break_before=True)
    refs = [
        "[1] R. Muppalaneni, A. C. Inaganti, N. Ravichandran, and S. R. K. Nersu, \"AI-Powered Role-Based Access Control (RBAC): Automating Policy Enforcement in Enterprise Environments,\" Journal of Advanced Computing Systems (JACS), vol. 5, no. 2, pp. 1–12, Feb. 2025, doi: 10.69987/JACS.2025.50201.",
        "[2] D. F. Ferraiolo, R. Sandhu, S. Gavrila, D. R. Kuhn, and R. Chandramouli, \"Proposed NIST Standard for Role-Based Access Control,\" ACM Transactions on Information and System Security (TISSEC), vol. 4, no. 3, pp. 224–274, Aug. 2001.",
        "[3] S. Rose, O. Borchert, S. Mitchell, and S. Connelly, \"Zero Trust Architecture,\" National Institute of Standards and Technology (NIST), Special Publication 800-207, Aug. 2020.",
        "[4] F. T. Liu, K. M. Ting, and Z.-H. Zhou, \"Isolation Forest,\" in Proceedings of the 8th IEEE International Conference on Data Mining (ICDM), Pisa, Italy, 2008, pp. 413–422.",
        "[5] I. Molloy et al., \"Mining Roles with Semantic Meanings,\" in Proceedings of the 13th ACM Symposium on Access Control Models and Technologies (SACMAT), 2008, pp. 21–30.",
        "[6] M. Mehmood, R. Amin, M. Muslam, J. Xie, and H. Aldabbas, \"Privilege Escalation Attack Detection and Mitigation in Cloud Using Machine Learning,\" IEEE Access, vol. 11, pp. 46561–46576, 2023.",
        "[7] J. Currey, R. McKinstry, A. Dadgar, and M. Gritter, \"Informed Privilege-Complexity Trade-Offs in RBAC Configuration,\" in Proceedings of the 25th ACM Symposium on Access Control Models and Technologies (SACMAT), 2020.",
        "[8] M. Alomari, H. Khan, S. Khan, et al., \"Systematic Analysis of Artificial Intelligence-Based Platforms for Identifying Governance and Access Control,\" Security and Communication Networks, 2021.",
        "[9] A. Aberkane, G. Poels, and S. Vanden Broucke, \"Exploring Automated GDPR-Compliance in Requirements Engineering: A Systematic Mapping Study,\" IEEE Access, vol. 9, pp. 66542–66559, 2021.",
    ]
    for ref in refs:
        _add_body(doc, ref, indent=False)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))
    print(f"Generated HUST Midterm Report: {output_path} ({output_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_hust_midterm_report(Path(__file__).resolve().parent / "HUST_Bao_Cao_Giua_Ki_AI_RBAC.docx")
