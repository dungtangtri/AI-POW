from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_hust_cache")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
AI_SERVICE_DIR = str(PROJECT_ROOT / "ai-rbac-service")
if AI_SERVICE_DIR not in sys.path:
    sys.path.insert(0, AI_SERVICE_DIR)

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

from src.data_generator import (
    generate_benchmark_dataset,
    generate_historical_logs,
    generate_users,
)
from src.ml_engine import (
    RoleRecommender,
    UEBAAnomalyDetector,
    evaluate_benchmark,
)
from src.policy_engine import PolicyEngine

BLACK = RGBColor(0x00, 0x00, 0x00)
CODE_BOX_BG_HEX = "F5F5F5"
COL_WIDTH_CM = 8.6


def _set_run_font(
    run,
    name: str = "Times New Roman",
    size_pt: float = 10,
    bold: bool = False,
    italic: bool = False,
    small_caps: bool = False,
    subscript: bool = False,
    color: RGBColor = BLACK,
) -> None:
    run.font.name = name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    if small_caps:
        run.font.small_caps = True
    if subscript:
        run.font.subscript = True
    run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    for old in rPr.findall(qn("w:rFonts")):
        rPr.remove(old)
    rPr.insert(
        0,
        parse_xml(
            f'<w:rFonts {nsdecls("w")} w:ascii="{name}" w:hAnsi="{name}" w:cs="{name}" w:eastAsia="{name}"/>'
        ),
    )


def _configure_ieee_page(section, num_cols: int = 1, col_space_twips: int = 240) -> None:
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(1.9)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(1.43)
    section.right_margin = Cm(1.43)

    sectPr = section._sectPr
    for old in sectPr.findall(qn("w:cols")):
        sectPr.remove(old)
    if num_cols > 1:
        cols_xml = f'<w:cols {nsdecls("w")} w:num="{num_cols}" w:space="{col_space_twips}"/>'
    else:
        cols_xml = f'<w:cols {nsdecls("w")} w:num="1"/>'
    sectPr.append(parse_xml(cols_xml))


def _clear_header_footer(section) -> None:
    section.header.is_linked_to_previous = False
    section.header.paragraphs[0].text = ""
    section.footer.is_linked_to_previous = False
    section.footer.paragraphs[0].text = ""


def _set_cell_shading(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))


def _set_cell_margins(cell, top: int = 35, bottom: int = 35, left: int = 55, right: int = 55) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:tcMar")):
        tcPr.remove(old)
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _set_table_borders(table, color: str = "000000", sz: str = "4") -> None:
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def _set_table_borderless(table) -> None:
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:bottom w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'  <w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def _set_row_flags(row, is_header: bool = False, cant_split: bool = True) -> None:
    trPr = row._tr.get_or_add_trPr()
    if is_header and trPr.find(qn("w:tblHeader")) is None:
        trPr.append(OxmlElement("w:tblHeader"))
    if cant_split and trPr.find(qn("w:cantSplit")) is None:
        trPr.append(OxmlElement("w:cantSplit"))


def _configure_style_font(
    style,
    size_pt: float,
    bold: bool = False,
    italic: bool = False,
    small_caps: bool = False,
    align=WD_ALIGN_PARAGRAPH.LEFT,
    line_spacing: float = 1.08,
    space_before: float = 0,
    space_after: float = 3,
) -> None:
    style.font.name = "Times New Roman"
    style.font.size = Pt(size_pt)
    style.font.bold = bold
    style.font.italic = italic
    if small_caps:
        style.font.small_caps = True
    style.font.color.rgb = BLACK
    rPr = style._element.get_or_add_rPr()
    for old in rPr.findall(qn("w:rFonts")):
        rPr.remove(old)
    rPr.insert(
        0,
        parse_xml(
            f'<w:rFonts {nsdecls("w")} w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman"/>'
        ),
    )
    style.paragraph_format.alignment = align
    style.paragraph_format.line_spacing = line_spacing
    style.paragraph_format.space_before = Pt(space_before)
    style.paragraph_format.space_after = Pt(space_after)


def _configure_styles(doc: Document) -> None:
    _configure_style_font(
        doc.styles["Normal"],
        size_pt=10,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.08,
        space_after=3,
    )
    _configure_style_font(
        doc.styles["Heading 1"],
        size_pt=10,
        bold=False,
        small_caps=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        line_spacing=1.08,
        space_before=10,
        space_after=4,
    )
    _configure_style_font(
        doc.styles["Heading 2"],
        size_pt=10,
        bold=False,
        italic=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        line_spacing=1.08,
        space_before=6,
        space_after=3,
    )
    _configure_style_font(
        doc.styles["Heading 3"],
        size_pt=10,
        bold=False,
        italic=True,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.08,
        space_before=3,
        space_after=2,
    )


def _add_ieee_h1(doc: Document, title: str) -> None:
    p = doc.add_paragraph(style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(title)
    _set_run_font(r, size_pt=10, bold=False, small_caps=True)


def _add_ieee_h2(doc: Document, title: str) -> None:
    p = doc.add_paragraph(style="Heading 2")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(title)
    _set_run_font(r, size_pt=10, bold=False, italic=True)


def _add_ieee_h3_inline(doc: Document, heading_prefix: str, text: str) -> None:
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(0.35)
    p.paragraph_format.line_spacing = 1.08
    p.paragraph_format.space_after = Pt(3)
    r_h = p.add_run(heading_prefix)
    _set_run_font(r_h, size_pt=10, italic=True)
    r_t = p.add_run(text)
    _set_run_font(r_t, size_pt=10)


def _add_body(doc: Document, text: str, indent: bool = True) -> None:
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(0.35) if indent else Cm(0)
    p.paragraph_format.line_spacing = 1.08
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(text)
    _set_run_font(r, size_pt=10)


def _add_bullet(doc: Document, lead_in: str, text: str) -> None:
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Cm(0.45)
    p.paragraph_format.first_line_indent = Cm(-0.22)
    p.paragraph_format.line_spacing = 1.08
    p.paragraph_format.space_after = Pt(2)
    r_b = p.add_run("•  ")
    _set_run_font(r_b, size_pt=10)
    if lead_in:
        r_l = p.add_run(lead_in)
        _set_run_font(r_l, size_pt=10, bold=True)
    r_t = p.add_run(text)
    _set_run_font(r_t, size_pt=10)


def _add_equation(doc: Document, parts: list[tuple[str, bool, bool]], eq_num: int) -> None:
    """Render IEEE centered equation with flush-right (n) number in 8.86 cm column."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.tab_stops.add_tab_stop(Cm(4.43), WD_TAB_ALIGNMENT.CENTER)
    p.paragraph_format.tab_stops.add_tab_stop(Cm(8.86), WD_TAB_ALIGNMENT.RIGHT)

    r_tab1 = p.add_run("\t")
    _set_run_font(r_tab1, size_pt=10)
    for txt, is_italic, is_sub in parts:
        r = p.add_run(txt)
        _set_run_font(r, size_pt=10, italic=is_italic, subscript=is_sub)
    r_num = p.add_run(f"\t({eq_num})")
    _set_run_font(r_num, size_pt=10)


def _add_ieee_table(
    doc: Document,
    table_label: str,
    table_title: str,
    headers: list[str],
    rows: list[list[str]],
    col_widths_cm: list[float],
    font_pt: float = 8.0,
) -> None:
    p_lbl = doc.add_paragraph()
    p_lbl.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_lbl.paragraph_format.space_before = Pt(6)
    p_lbl.paragraph_format.space_after = Pt(1)
    p_lbl.paragraph_format.keep_with_next = True
    _set_run_font(p_lbl.add_run(table_label), size_pt=8, small_caps=True)

    p_tit = doc.add_paragraph()
    p_tit.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tit.paragraph_format.space_before = Pt(0)
    p_tit.paragraph_format.space_after = Pt(3)
    p_tit.paragraph_format.keep_with_next = True
    _set_run_font(p_tit.add_run(table_title), size_pt=8, small_caps=True)

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    _set_table_borders(tbl, color="000000", sz="4")
    _set_row_flags(tbl.rows[0], is_header=True, cant_split=True)

    for j, h in enumerate(headers):
        cell = tbl.cell(0, j)
        cell.width = Cm(col_widths_cm[j])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_cell_shading(cell, "FFFFFF")
        _set_cell_margins(cell, top=35, bottom=35, left=45, right=45)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.05
        p.paragraph_format.space_after = Pt(0)
        _set_run_font(p.add_run(h), size_pt=font_pt, bold=True)

    for i, row in enumerate(rows, start=1):
        _set_row_flags(tbl.rows[i], is_header=False, cant_split=True)
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.width = Cm(col_widths_cm[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_shading(cell, "FFFFFF")
            _set_cell_margins(cell, top=30, bottom=30, left=45, right=45)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.05
            p.paragraph_format.space_after = Pt(0)
            _set_run_font(p.add_run(val), size_pt=font_pt, bold=(j == 0))

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(3)


def _add_ieee_figure(doc: Document, img_path: Path, caption: str, width_cm: float) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(5)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Cm(width_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(5)
    _set_run_font(p_cap.add_run(caption), size_pt=8)


def _add_compact_code_box(doc: Document, title: str, code_text: str) -> None:
    p_t = doc.add_paragraph()
    p_t.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_t.paragraph_format.space_before = Pt(4)
    p_t.paragraph_format.space_after = Pt(1)
    p_t.paragraph_format.keep_with_next = True
    _set_run_font(p_t.add_run(title), size_pt=8.5, bold=True)

    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    _set_table_borders(tbl, color="808080", sz="4")
    _set_row_flags(tbl.rows[0], is_header=False, cant_split=True)
    cell = tbl.cell(0, 0)
    cell.width = Cm(COL_WIDTH_CM)
    _set_cell_shading(cell, CODE_BOX_BG_HEX)
    _set_cell_margins(cell, top=45, bottom=45, left=70, right=70)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.05
    p.paragraph_format.space_after = Pt(0)
    _set_run_font(p.add_run(code_text), name="Courier New", size_pt=7.5)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(2)


def build_ieee_report(output_path: Path) -> None:
    assets_dir = Path(__file__).resolve().parent / "assets_hust"
    arch_png = assets_dir / "architecture_light.png"
    role_png = assets_dir / "role_recommendation_light.png"
    bm_png = assets_dir / "benchmark_light.png"
    for img in (arch_png, role_png, bm_png):
        if not img.exists():
            raise FileNotFoundError(f"Missing figure asset: {img}")

    # Live metrics from ai-rbac-service (Phase 1 Random Forest + Phase 2 Isolation Forest)
    users = generate_users()
    user_map = {u.user_id: u for u in users}
    hist_logs = generate_historical_logs(users, days=30, seed=42)
    recommender = RoleRecommender(n_estimators=100, random_state=42).fit(users, hist_logs)
    recs = recommender.recommend_all(users, hist_logs)
    misaligned = [r for r in recs if not r.role_aligned]
    total_assigned = sum(len(u.assigned_permissions) for u in users)
    total_extra = sum(len(r.extra_permissions) for r in recs)
    pre_align_pct = round(100.0 * (1.0 - total_extra / max(1, total_assigned)), 1)

    detector = UEBAAnomalyDetector(contamination=0.05, random_state=42).fit(hist_logs)
    engine = PolicyEngine(detector)
    bm_reqs, bm_labels = generate_benchmark_dataset(users, seed=42)
    bm = evaluate_benchmark(engine, user_map, bm_reqs, bm_labels)
    s_m = bm["static_rbac"]
    a_m = bm["ai_rbac"]

    doc = Document()
    _configure_styles(doc)

    # =========================================================================
    # SECTION 1: SINGLE-COLUMN TITLE & 3-COLUMN AUTHOR BLOCK
    # =========================================================================
    sec1 = doc.sections[0]
    _configure_ieee_page(sec1, num_cols=1)
    sec1.different_first_page_header_footer = True
    sec1.header.paragraphs[0].text = ""
    sec1.footer.paragraphs[0].text = ""
    fp = sec1.first_page_footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    _set_run_font(
        fp.add_run(
            "Báo cáo bài tập lớn học phần IT6012 - Giải Pháp An Ninh Mạng Cho Doanh Nghiệp, "
            "Trường CNTT&TT, Đại học Bách khoa Hà Nội, 2026."
        ),
        size_pt=8,
    )

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.line_spacing = 1.08
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(12)
    _set_run_font(
        p_title.add_run(
            "Hiện thực hóa Lý thuyết và Thực hành Mô hình AI-Powered RBAC "
            "trong Kiến trúc Zero Trust Doanh nghiệp"
        ),
        size_pt=24,
        bold=False,
    )

    auth_tbl = doc.add_table(rows=1, cols=3)
    auth_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    auth_tbl.autofit = False
    _set_table_borderless(auth_tbl)
    _set_row_flags(auth_tbl.rows[0], is_header=False, cant_split=True)

    authors = [
        ("Trần Minh Quang", "Trường CNTT&TT", "Đại học Bách khoa Hà Nội", "Hà Nội, Việt Nam — MSHV: 20261269M", "Quang.TM261269M@sis.hust.edu.vn"),
        ("Nguyễn Khánh Linh", "Trường CNTT&TT", "Đại học Bách khoa Hà Nội", "Hà Nội, Việt Nam — MSHV: 20261272M", "linh.nk261272M@sis.hust.edu.vn"),
        ("Tăng Trí Dũng", "Trường CNTT&TT", "Đại học Bách khoa Hà Nội", "Hà Nội, Việt Nam — MSHV: 20261277M", "Dung.TT261277M@sis.hust.edu.vn"),
    ]
    auth_widths = [6.05, 6.05, 6.04]
    for j, (name, dept, org, city, email) in enumerate(authors):
        cell = auth_tbl.cell(0, j)
        cell.width = Cm(auth_widths[j])
        _set_cell_margins(cell, top=20, bottom=80, left=30, right=30)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.1
        p.paragraph_format.space_after = Pt(0)
        _set_run_font(p.add_run(f"{name}\n"), size_pt=11)
        _set_run_font(p.add_run(f"{dept}\n"), size_pt=10, italic=True)
        _set_run_font(p.add_run(f"{org}\n"), size_pt=10, italic=True)
        _set_run_font(p.add_run(f"{city}\n"), size_pt=9.5)
        _set_run_font(p.add_run(email), size_pt=8.5)

    # =========================================================================
    # SECTION 2: CONTINUOUS 2-COLUMN BODY (ABSTRACT THROUGH SECTION III)
    # =========================================================================
    sec2 = doc.add_section(WD_SECTION.CONTINUOUS)
    _configure_ieee_page(sec2, num_cols=2, col_space_twips=240)
    _clear_header_footer(sec2)

    p_abs = doc.add_paragraph()
    p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs.paragraph_format.first_line_indent = Cm(0.35)
    p_abs.paragraph_format.line_spacing = 1.08
    p_abs.paragraph_format.space_before = Pt(4)
    p_abs.paragraph_format.space_after = Pt(5)
    _set_run_font(p_abs.add_run("Tóm tắt—"), size_pt=9, bold=True, italic=True)
    _set_run_font(
        p_abs.add_run(
            "Sự phát triển nhanh của hạ tầng điện toán đám mây và các ứng dụng doanh nghiệp đòi hỏi cơ chế kiểm soát "
            "truy cập linh hoạt, tuân thủ chặt chẽ các tiêu chuẩn như GDPR, HIPAA, SOX và PCI-DSS. Báo cáo này hệ thống hóa "
            "cơ sở lý thuyết và hiện thực hóa thực hành mô hình AI-Powered RBAC theo phương pháp luận của Muppalaneni và cộng sự "
            "năm 2025, tập trung trọn vẹn vào hai giai đoạn trọng tâm gồm Pha 1 định nghĩa vai trò và ánh xạ chính sách tuân thủ, "
            "cùng Pha 2 cưỡng chế chính sách theo thời gian thực và điều chỉnh quyền động. Trên nền kiến trúc Microservice Zero Trust "
            "với Spring Boot 3.4, PostgreSQL 16 và FastAPI, nhóm tích hợp thuật toán Random Forest cho bài toán tự động gợi ý vai trò "
            "ở Pha 1 và thuật toán học không giám sát Isolation Forest kết hợp điểm ngữ cảnh XAI ở Pha 2. Hệ thống thực thi thử thách "
            "Step-up MFA qua HTTP 428, bảo vệ kênh đồng bộ quyền bằng chữ ký HMAC-SHA256 và vô hiệu hóa JWT qua token_version. "
            f"Thực nghiệm trên kịch bản y tế và tài chính FinHealth đạt độ chính xác phân loại vai trò {recommender.cv_accuracy_*100:.1f}%, "
            f"đồng bộ quyền đạt 100.0% Least Privilege, nâng tỷ lệ phát hiện truy cập nội bộ bất thường từ 0.0% lên {a_m['insider_recall']*100:.1f}% "
            f"và F1-Score lên {a_m['f1']*100:.1f}%."
        ),
        size_pt=9,
        bold=True,
    )

    p_kw = doc.add_paragraph()
    p_kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_kw.paragraph_format.first_line_indent = Cm(0.35)
    p_kw.paragraph_format.line_spacing = 1.08
    p_kw.paragraph_format.space_after = Pt(8)
    _set_run_font(p_kw.add_run("Từ khóa—"), size_pt=9, bold=True, italic=True)
    _set_run_font(
        p_kw.add_run(
            "AI-Powered RBAC, Zero Trust Architecture, Random Forest, Isolation Forest, UEBA, XAI, "
            "Dynamic Role Adjustment, HMAC-SHA256, PostgreSQL"
        ),
        size_pt=9,
        bold=True,
        italic=True,
    )

    # --- SECTION I ---
    _add_ieee_h1(doc, "I. Giới thiệu")
    _add_body(
        doc,
        "Quá trình chuyển đổi số mạnh mẽ thúc đẩy doanh nghiệp đưa dữ liệu, ứng dụng và dịch vụ lên nền tảng điện toán đám mây, "
        "kéo theo sự gia tăng phức tạp của hạ tầng công nghệ thông tin và yêu cầu nghiêm ngặt về bảo vệ dữ liệu nhạy cảm [1]. "
        "Kiểm soát truy cập dựa trên vai trò (RBAC) chuẩn NIST [2] giúp tổ chức định nghĩa các vai trò gắn với chức năng công việc "
        "và phân bổ quyền tương ứng nhằm giới hạn phơi nhiễm thông tin. Tuy nhiên, khi quy mô nhân sự và hệ thống phân tán mở rộng, "
        "việc quản trị vai trò thủ công trở nên cồng kềnh, dễ phát sinh sai sót cấu hình và khó thích ứng theo ngữ cảnh truy cập thực tế [1].",
    )
    _add_body(
        doc,
        "Theo bài báo nền tảng của Muppalaneni et al. (02/2025) [1], AI-Powered RBAC tích hợp học máy và phân tích dữ liệu hành vi "
        "vào quản trị truy cập nhằm tự động hóa quy trình gán vai trò, giám sát hoạt động thời gian thực, điều chỉnh quyền linh hoạt "
        "và đáp ứng các khung tuân thủ như HIPAA, GDPR, SOX và PCI-DSS. Báo cáo này tập trung trình bày đầy đủ cơ sở lý thuyết và kết quả "
        "hiện thực hóa thực hành cho Pha 1 (Định nghĩa vai trò và chính sách) và Pha 2 (Cưỡng chế chính sách bằng AI) trong kiến trúc "
        "Microservice Zero Trust (NIST SP 800-207) [3] chạy trên cơ sở dữ liệu PostgreSQL 16.",
    )

    # --- SECTION II ---
    _add_ieee_h1(doc, "II. Cơ sở lý thuyết Pha 1 và Pha 2 theo bài báo")
    _add_ieee_h2(doc, "A. Pha 1: Định nghĩa vai trò và đồng bộ chính sách tuân thủ")
    _add_body(
        doc,
        "Ở Pha 1 (Defining Roles and Access Control Policies) trong Mục 2.1 của bài báo [1], hệ thống sử dụng học máy để phân tích dữ liệu "
        "lịch sử hành vi người dùng, tần suất tương tác với các ứng dụng, dữ liệu và cơ cấu phòng ban nhằm tự động gợi ý vai trò phù hợp. "
        "Khi nhân sự mới gia nhập (onboarding) hoặc luân chuyển bộ phận, mô hình dựa trên dữ liệu thực tế đề xuất bộ vai trò chính xác, "
        "giảm tải thao tác thủ công và bảo đảm chính sách phân quyền bám sát các tiêu chuẩn HIPAA, GDPR, SOX, PCI-DSS và SOC 2.",
    )

    _add_ieee_h2(doc, "B. Pha 2: Cưỡng chế chính sách thời gian thực và điều chỉnh quyền động")
    _add_body(
        doc,
        "Ở Pha 2 (AI-Driven Policy Enforcement) trong Mục 2.2 và Mục 5.2 của bài báo [1], hệ thống giám sát liên tục hoạt động người dùng "
        "theo thời gian thực để đảm bảo mọi truy cập luôn nằm trong phạm vi vai trò được phép. Khi phát hiện truy cập vượt thẩm quyền hoặc "
        "bất thường về thời gian, vị trí và thiết bị, cơ chế cưỡng chế ngay lập tức phát cảnh báo, kích hoạt xác thực đa yếu tố (MFA) hoặc "
        "chặn truy cập. Đồng thời, Pha 2 hỗ trợ điều chỉnh quyền động (Dynamic Role Adjustment) khi trách nhiệm công việc thay đổi nhằm "
        "duy trì nguyên tắc đặc quyền tối thiểu (Least Privilege) và tự động tạo nhật ký kiểm toán phục vụ thanh tra tuân thủ (Automated Audit Trails).",
    )

    # --- SECTION III ---
    _add_ieee_h1(doc, "III. Mô hình Học máy và cơ sở toán học")
    _add_ieee_h2(doc, "A. Pha 1: Random Forest Classifier cho bài toán gợi ý vai trò")
    _add_body(
        doc,
        "Để hiện thực hóa Pha 1 trên dữ liệu truy cập dạng bảng, nhóm sử dụng mô hình Random Forest Classifier [4] gồm T = 100 cây quyết định. "
        "Mỗi hồ sơ hành vi người dùng được biểu diễn qua vector 10 chiều gồm tần suất chuẩn hóa truy cập 6 nhóm tài nguyên và phân bố 4 loại "
        "hành động (read, write, export, delete). Xác suất hậu nghiệm chọn vai trò tối ưu y_hat được xác định theo phương trình (1):",
    )
    _add_equation(
        doc,
        [
            ("y_hat = argmax(c) (1/", False, False),
            ("T", True, False),
            (") Σ ", False, False),
            ("P", True, False),
            ("t", False, True),
            ("(", False, False),
            ("y", True, False),
            (" = ", False, False),
            ("c", True, False),
            (" | ", False, False),
            ("x", True, False),
            ("u", False, True),
            (")", False, False),
        ],
        eq_num=1,
    )

    _add_ieee_h2(doc, "B. Pha 2: Isolation Forest UEBA và chấm điểm rủi ro XAI")
    _add_body(
        doc,
        "Để hiện thực hóa giám sát hành vi thời gian thực ở Pha 2, mỗi yêu cầu truy cập được trích xuất 9 đặc trưng ngữ cảnh gồm sin/cos giờ "
        "truy cập, cờ ngoài giờ hành chính (< 7h hoặc >= 20h), cờ cuối tuần, độ tin cậy thiết bị, điểm rủi ro IP, độ nhạy cảm tài nguyên, mức độ "
        "hành động (read = 0.20, write = 0.50, export = 0.85, delete = 1.00) và log1p(số bản ghi). Mô hình học không giám sát Isolation Forest [5] "
        "(150 cây iTree, contamination = 0.05) tính điểm bất thường dựa trên độ dài đường dẫn trung bình E(h(x)) theo (2), sau đó chuẩn hóa phân vị "
        "P10–P99 và kết hợp điểm ngữ cảnh Zero Trust theo (3):",
    )
    _add_equation(
        doc,
        [
            ("S", True, False),
            ("ML", False, True),
            (" = clip((2", False, False),
            ("^(-E(h(x))/c(n))", False, False),
            (" − ", False, False),
            ("P", True, False),
            ("10", False, True),
            (")/(", False, False),
            ("P", True, False),
            ("99", False, True),
            ("−", False, False),
            ("P", True, False),
            ("10", False, True),
            ("), 0, 1)", False, False),
        ],
        eq_num=2,
    )
    _add_equation(
        doc,
        [
            ("Risk(r) = min(1.0, 0.35·", True, False),
            ("S", True, False),
            ("ML", False, True),
            (" + 0.70·", True, False),
            ("S", True, False),
            ("ctx", False, True),
            (")", True, False),
        ],
        eq_num=3,
    )
    _add_body(
        doc,
        "Điểm ngữ cảnh XAI cộng dồn 5 yếu tố minh bạch: ngoài giờ (+0.20), thiết bị lạ (+0.25), IP rủi ro cao (+0.25) hoặc trung bình (+0.12), "
        "xuất/xóa >= 100 bản ghi (+0.20) và thiếu MFA trên tài nguyên nhạy cảm (+0.10). Khi Risk < 0.40 hệ thống cho phép (ALLOW); 0.40 <= Risk < 0.70 "
        "kích hoạt Step-up MFA (HTTP 428); Risk >= 0.70 sẽ chặn và cảnh báo SOC (HTTP 403). Kênh đồng bộ quyền từ PDP sang PEP ký HMAC-SHA256 theo (4):",
        indent=False,
    )
    _add_equation(
        doc,
        [
            ("σ = HMAC(", True, False),
            ("K", True, False),
            ("sec", False, True),
            (", ", False, False),
            ("t", True, False),
            (" || \".\" || ", False, False),
            ("M", True, False),
            (" || \".\" || ", False, False),
            ("P", True, False),
            (" || \".\" || ", False, False),
            ("B", True, False),
            (")", False, False),
        ],
        eq_num=4,
    )

    # =========================================================================
    # SECTION 3: CONTINUOUS 1-COLUMN FOR WIDE FIGURE 1 (ARCHITECTURE)
    # =========================================================================
    sec3 = doc.add_section(WD_SECTION.CONTINUOUS)
    _configure_ieee_page(sec3, num_cols=1)
    _clear_header_footer(sec3)

    _add_ieee_figure(
        doc,
        arch_png,
        "Hình 1. Kiến trúc Microservice Zero Trust hai chiều (Pha 1 Random Forest và Pha 2 Isolation Forest UEBA).",
        width_cm=17.5,
    )

    # =========================================================================
    # SECTION 4: CONTINUOUS 2-COLUMN BODY (SECTIONS IV, V, VI, ACK, REFS)
    # =========================================================================
    sec4 = doc.add_section(WD_SECTION.CONTINUOUS)
    _configure_ieee_page(sec4, num_cols=2, col_space_twips=240)
    _clear_header_footer(sec4)

    # --- SECTION IV ---
    _add_ieee_h1(doc, "IV. Triển khai Microservice và đặc tả API")
    _add_ieee_h2(doc, "A. Cơ sở dữ liệu PostgreSQL 16 và ánh xạ tuân thủ")
    _add_body(
        doc,
        "Hệ thống triển khai ba dịch vụ tách biệt (Hình 1): backend-spring (Java 21 + Spring Boot 3.4) đóng vai trò PEP và IAM; "
        "ai-rbac-service (Python FastAPI) vận hành Random Forest (Pha 1) và Isolation Forest (Pha 2); frontend-web (React 18 + TypeScript) "
        "cung cấp giao diện cổng tài nguyên và bảng điều khiển SOC. Toàn bộ tài nguyên nghiệp vụ được ánh xạ vào 5 chuẩn tuân thủ (Bảng I) "
        "và lưu trữ bền vững trong 7 bảng PostgreSQL 16 quản lý bởi Flyway V1/V2 (Bảng II). Tại lớp PEP, @AiRbacProtected kiểm soát truy cập "
        "với ngưỡng timeout PDP 1.5s và chính sách Fail-Closed cho tài nguyên mật; mỗi lần đồng bộ quyền sẽ tăng token_version để vô hiệu hóa JWT cũ.",
    )

    _add_ieee_table(
        doc,
        table_label="Bảng I",
        table_title="Ánh Xạ Chuẩn Tuân Thủ Vào Tài Nguyên Hệ Thống",
        headers=["Chuẩn", "Tài nguyên bảo vệ", "Nhạy cảm", "Kiểm soát chính"],
        rows=[
            ["HIPAA", "patient_records, non_sens.", "0.95 / 0.40", "Bảo vệ PHI, Step-up MFA ngoài giờ"],
            ["GDPR", "employee_hr_data", "0.75", "Giới hạn nhân sự, chặn export lớn"],
            ["SOX", "financial_reports, tx", "0.85 / 0.95", "Áp dụng SoD & Audit Trail tự động"],
            ["PCI-DSS", "client_transactions", "0.95", "Kiểm soát export thẻ & bắt buộc MFA"],
            ["SOC 2", "system_configs", "0.80", "Giám sát cấu hình & đồng bộ vai trò"],
        ],
        col_widths_cm=[1.35, 2.75, 1.45, 3.05],
        font_pt=7.5,
    )

    _add_ieee_table(
        doc,
        table_label="Bảng II",
        table_title="Lược Đồ 7 Bảng Cơ Sở Dữ Liệu PostgreSQL 16 (Flyway V1 & V2)",
        headers=["Tên bảng", "Trường trọng tâm", "Vai trò hệ thống"],
        rows=[
            ["users", "id, role, token_version", "Danh tính IAM & phiên bản JWT"],
            ["user_permissions", "user_id, permission_key, active", "Quyền động đồng bộ theo vai trò"],
            ["patient_records", "patient_code, diagnosis, ward", "Dữ liệu Y tế HIPAA (6 dòng)"],
            ["client_transactions", "tx_code, amount_usd, region", "Dữ liệu Tài chính SOX/PCI (6)"],
            ["employee_hr_records", "emp_code, salary_band, dept", "Dữ liệu Nhân sự GDPR (5 dòng)"],
            ["access_audit_logs", "request_id, ai_decision, risk", "Nhật ký kiểm toán XAI & logs 30d"],
            ["revocation_events", "user_id, revoked_perms, reason", "Lịch sử đồng bộ quyền tự động"],
        ],
        col_widths_cm=[2.55, 2.95, 3.10],
        font_pt=7.5,
    )

    _add_ieee_h2(doc, "B. Đặc tả gói tin giao tiếp hai chiều và mã lỗi HTTP")
    _add_ieee_h3_inline(
        doc,
        "1) Pha 1 Gợi ý vai trò & Pha 2 Đồng bộ quyền qua HMAC-SHA256: ",
        "FastAPI kéo snapshot IAM từ Spring Boot để phân loại vai trò bằng Random Forest và gọi ngược POST /api/internal/permissions/revoke.",
    )
    _add_compact_code_box(
        doc,
        "API 1 — POST /api/v1/roles/recommend & /api/v1/roles/sync-permissions",
        'POST /api/v1/roles/recommend -> 200 OK:\n'
        '{"misaligned_users":3,"total_extra_permissions":7,"role_alignment_pct":86.0,\n'
        ' "model_cv_accuracy":0.9815,"recommendations":[...]}\n'
        'Callback HMAC -> POST /api/internal/permissions/revoke:\n'
        '{"userId":"u_hr_01","permissionsToRevoke":["client_transactions:read",\n'
        ' "financial_reports:export","financial_reports:read"]}\n'
        '-> 200 OK {"userId":"u_hr_01","tokenVersion":2,"status":"REVOKED"}',
    )
    _add_ieee_h3_inline(
        doc,
        "2) Pha 2 Chấm điểm UEBA thời gian thực & Step-up MFA: ",
        "Spring Boot PEP chuyển ngữ cảnh sang /api/v1/evaluate và cưỡng chế HTTP 403/428/200 cùng bảng mã lỗi tại Bảng III.",
    )
    _add_compact_code_box(
        doc,
        "API 2 — POST /api/v1/evaluate & Step-up MFA (HTTP 428 -> 200)",
        'Req: {"user_id":"u_fin_01","resource":"client_transactions","action":"export",\n'
        ' "hour":3,"device_trusted":false,"ip_risk_score":0.92,"records_requested":800}\n'
        'Res: {"decision":"DENY_AND_ALERT","risk_score":0.9415,"ml_anomaly_score":0.89}\n'
        'Step-up MFA: GET /api/healthcare/patients (21:30, ip_risk=0.45) -> 428\n'
        'POST /api/auth/mfa/verify {"otpCode":"123456"} -> Retry -> 200 OK',
    )

    _add_ieee_table(
        doc,
        table_label="Bảng III",
        table_title="Bảng Mã Lỗi HTTP Và Hành Vi Cưỡng Chế PEP / IAM",
        headers=["Mã HTTP", "Mã lỗi nội bộ", "Hành vi cưỡng chế"],
        rows=[
            ["400", "INVALID_OTP", "Sai mã OTP; giữ yêu cầu MFA"],
            ["401", "INVALID_JWT", "Thiếu/sai chữ ký JWT tại filter"],
            ["401", "TOKEN_INVALIDATED_BY_REVOCATION", "JWT cũ hơn token_version DB"],
            ["401", "INVALID_HMAC_SIGNATURE", "Chữ ký HMAC sai hoặc lệch >60s"],
            ["403", "DENY_AND_ALERT", "Risk >= 0.70 hoặc vi phạm RBAC"],
            ["428", "STEP_UP_MFA", "0.40 <= Risk < 0.70; đòi OTP"],
            ["503", "FAIL_CLOSED / PDP_TIMEOUT", "PDP quá 1.5s trên dữ liệu mật"],
        ],
        col_widths_cm=[1.15, 3.75, 3.70],
        font_pt=7.5,
    )

    # --- SECTION V ---
    _add_ieee_h1(doc, "V. Case Study thực hành và kết quả thực nghiệm")
    _add_ieee_h2(doc, "A. Hiện thực hóa 2 Case Study của bài báo trên FinHealth")
    _add_body(
        doc,
        "Hệ thống mô phỏng doanh nghiệp FinHealth Enterprise kết hợp trực tiếp hai kịch bản ứng dụng thực tế tại Mục 4.1 của bài báo [1]: "
        "(1) Tổ chức Y tế toàn cầu bảo vệ hồ sơ bệnh án PHI theo chuẩn HIPAA cho Bác sĩ, Điều dưỡng và nhân sự hỗ trợ; (2) Định chế Tài chính "
        "đa quốc gia kiểm soát giao dịch khách hàng và báo cáo tài chính theo SOX/PCI-DSS. Tập dữ liệu gồm 18 nhân sự thuộc 6 vai trò và 1.800 logs "
        "30 ngày, trong đó 3 tài khoản chuyển phòng ban (u_hr_01, u_nurse_02, u_intern_01) còn mang 7 quyền thuộc bộ phận cũ. Toàn bộ kiểm thử tự động "
        "đa tầng đều đạt 100% (Bảng IV).",
    )

    _add_ieee_table(
        doc,
        table_label="Bảng IV",
        table_title="Tổng Hợp Kết Quả Kiểm Thử Tự Động Và Tích Hợp Hai Chiều",
        headers=["Hạng mục", "Môi trường", "Kết quả xác minh"],
        rows=[
            ["Core ML Pha 1 & 2 (8)", "pytest (test_ai_rbac.py)", "8/8 PASSED (RF Role, UEBA, Benchmark)"],
            ["FastAPI PDP API (4)", "pytest + TestClient", "4/4 PASSED (/evaluate, /roles/recommend)"],
            ["Spring Boot + PG 16", "JUnit 5 + Flyway", "4/4 PASSED (200/403/428/HMAC/401)"],
            ["Frontend Portal", "React 18 + Vite", "Build sạch 0 lỗi (1.582 modules)"],
            ["Live 2-Way E2E", ":8000 ↔ :8080 ↔ PG16", "Pass đầy đủ Sync & Enforcement"],
        ],
        col_widths_cm=[2.50, 2.55, 3.55],
        font_pt=7.5,
    )

    _add_ieee_h2(doc, "B. Kết quả Pha 1 (Random Forest) và Pha 2 (Benchmark 300 truy vấn)")
    _add_body(
        doc,
        f"Ở Pha 1, mô hình Random Forest đạt 5-fold CV Accuracy {recommender.cv_accuracy_*100:.1f}% (Macro-F1 {recommender.cv_macro_f1_*100:.1f}%), "
        f"phân loại đúng vai trò cho cả 18/18 nhân sự và phát hiện chính xác {len(misaligned)} tài khoản có {total_extra} quyền ngoài vai trò. "
        f"Sau khi gọi đồng bộ quyền qua HMAC-SHA256, tỷ lệ Role Alignment tăng từ {pre_align_pct}% lên 100.0% (Hình 2).",
    )
    _add_ieee_figure(
        doc,
        role_png,
        "Hình 2. Pha 1 Random Forest gợi ý vai trò và Pha 2 đồng bộ quyền trên PostgreSQL 16.",
        width_cm=COL_WIDTH_CM,
    )
    _add_body(
        doc,
        "Ở Pha 2, trên tập đánh giá định lượng gồm 300 truy vấn (200 hợp lệ, 40 vi phạm RBAC tĩnh và 60 truy cập bất thường đúng vai trò vào khung giờ "
        "01:00–04:30 từ thiết bị lạ và IP rủi ro cao), mô hình Isolation Forest UEBA đạt các chỉ số như Hình 3 và Bảng V.",
    )
    _add_ieee_figure(
        doc,
        bm_png,
        "Hình 3. So sánh hiệu năng Static RBAC vs AI-Powered RBAC (300 Benchmark Requests).",
        width_cm=COL_WIDTH_CM,
    )

    _add_ieee_table(
        doc,
        table_label="Bảng V",
        table_title="Kết Quả Định Lượng Pha 1 Và Pha 2 Trên FinHealth Enterprise",
        headers=["Chỉ số đánh giá", "Static RBAC", "AI-RBAC (Pha 1 & 2)", "Ghi chú thực hành"],
        rows=[
            ["RF Role CV Accuracy", "Thủ công", f"{recommender.cv_accuracy_*100:.1f}%", "Phân loại 18/18 tài khoản"],
            ["Insider Threat Recall", f"{s_m['insider_recall']*100:.1f}% (0/{s_m['insider_total']})", f"{a_m['insider_recall']*100:.1f}% ({a_m['insider_caught']}/{a_m['insider_total']})", "Chặn truy cập bất thường"],
            ["Overall Recall", f"{s_m['recall']*100:.1f}%", f"{a_m['recall']*100:.1f}%", "Bảo vệ cả tĩnh & ngữ cảnh"],
            ["Precision / F1-Score", f"{s_m['precision']*100:.0f}% / {s_m['f1']*100:.1f}%", f"{a_m['precision']*100:.0f}% / {a_m['f1']*100:.1f}%", "F1 tăng +42.9 điểm %"],
            ["FPR / Role Alignment", f"{s_m['fpr']*100:.1f}% / {pre_align_pct}%", f"{a_m['fpr']*100:.1f}% / 100.0%", "Tuân thủ Least Privilege"],
        ],
        col_widths_cm=[2.25, 1.75, 2.00, 2.60],
        font_pt=7.5,
    )

    # --- SECTION VI ---
    _add_ieee_h1(doc, "VI. Phân công nhóm và kết luận")
    _add_ieee_table(
        doc,
        table_label="Bảng VI",
        table_title="Phân Công Thực Hiện Của Nhóm 3 Học Viên",
        headers=["Học viên (MSHV)", "Cấu phần", "Nhiệm vụ lý thuyết & thực hành"],
        rows=[
            ["Tăng Trí Dũng\n(20261277M)", "backend-spring/\nPostgreSQL 16", "Kiến trúc Zero Trust PEP, JWT token_version, HMAC-SHA256, Flyway V1/V2 & 4 Integration Tests."],
            ["Nguyễn Khánh Linh\n(20261272M)", "ai-rbac-service/\nML & API", "Random Forest (Pha 1), Isolation Forest UEBA & XAI (Pha 2), HMAC Sync & 12 Pytest."],
            ["Trần Minh Quang\n(20261269M)", "frontend-web/\ncolab-poc & Docs", "React Portal + MFA Modal, Docker/Colab, triển khai 2 Case Study bài báo, Báo cáo & Slide."],
        ],
        col_widths_cm=[2.25, 2.15, 4.20],
        font_pt=7.5,
    )
    _add_body(
        doc,
        "Báo cáo đã trình bày trọn vẹn cơ sở lý thuyết và kết quả hiện thực hóa thực hành Pha 1 và Pha 2 của mô hình AI-Powered RBAC "
        "theo bài báo Muppalaneni et al. (2025) [1]. Việc kết hợp Random Forest cho định nghĩa vai trò tự động, Isolation Forest UEBA "
        "cùng công thức XAI cho cưỡng chế thời gian thực, xác thực HMAC-SHA256 và cơ chế token_version trên PostgreSQL 16 đã giúp "
        f"đạt độ chính xác gợi ý vai trò {recommender.cv_accuracy_*100:.1f}%, đồng bộ 100.0% quyền Least Privilege, phát hiện {a_m['insider_recall']*100:.1f}% "
        f"truy cập nội bộ bất thường và đạt F1-Score {a_m['f1']*100:.1f}% cho cả hai kịch bản Y tế HIPAA và Tài chính SOX/PCI-DSS.",
    )

    # --- ACKNOWLEDGMENT & REFERENCES ---
    _add_ieee_h1(doc, "Lời cảm ơn")
    _add_body(
        doc,
        "Nhóm học viên xin trân trọng cảm ơn giảng viên phụ trách học phần IT6012 - Giải Pháp An Ninh Mạng Cho Doanh Nghiệp, Trường Công nghệ "
        "Thông tin và Truyền thông, Đại học Bách khoa Hà Nội đã hướng dẫn định hướng nghiên cứu lý thuyết và triển khai hệ thống thực hành.",
    )

    _add_ieee_h1(doc, "Tài liệu tham khảo")
    refs = [
        "[1] R. Muppalaneni, A. C. Inaganti, N. Ravichandran, and S. R. K. Nersu, \"AI-Powered Role-Based Access Control (RBAC): Automating Policy Enforcement in Enterprise Environments,\" Journal of Advanced Computing Systems (JACS), vol. 5, no. 2, pp. 1–12, Feb. 2025, doi: 10.69987/JACS.2025.50201.",
        "[2] D. F. Ferraiolo, R. Sandhu, S. Gavrila, D. R. Kuhn, and R. Chandramouli, \"Proposed NIST Standard for Role-Based Access Control,\" ACM Transactions on Information and System Security (TISSEC), vol. 4, no. 3, pp. 224–274, Aug. 2001.",
        "[3] S. Rose, O. Borchert, S. Mitchell, and S. Connelly, \"Zero Trust Architecture,\" National Institute of Standards and Technology (NIST), Special Publication 800-207, Aug. 2020.",
        "[4] L. Breiman, \"Random Forests,\" Machine Learning, vol. 45, no. 1, pp. 5–32, Oct. 2001.",
        "[5] F. T. Liu, K. M. Ting, and Z.-H. Zhou, \"Isolation Forest,\" in Proceedings of the 8th IEEE International Conference on Data Mining (ICDM), Pisa, Italy, 2008, pp. 413–422.",
        "[6] I. Molloy et al., \"Mining Roles with Semantic Meanings,\" in Proceedings of the 13th ACM Symposium on Access Control Models and Technologies (SACMAT), 2008, pp. 21–30.",
        "[7] S. Arora, P. Khare, and S. Gupta, \"A Machine Learning for Role Based Access Control: Optimizing Role Management and Permission Management,\" in Proc. IC2SDT, 2024, pp. 158–163.",
        "[8] A. Martínez, M. Pérez, and A. Ruiz-Martínez, \"A Comprehensive Model for Securing Sensitive Patient Data in a Clinical Scenario,\" IEEE Access, vol. 11, pp. 137083–137098, 2023.",
        "[9] A. Aberkane, G. Poels, and S. Vanden Broucke, \"Exploring Automated GDPR-Compliance in Requirements Engineering: A Systematic Mapping Study,\" IEEE Access, vol. 9, pp. 66542–66559, 2021.",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Cm(0.55)
        p.paragraph_format.first_line_indent = Cm(-0.55)
        p.paragraph_format.line_spacing = 1.05
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2)
        _set_run_font(p.add_run(ref), size_pt=8)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))
    print(f"Generated IEEE Report (Phase 1 & 2): {output_path} ({output_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_ieee_report(Path(__file__).resolve().parent / "IEEE_Bao_Cao_AI_RBAC.docx")
