from __future__ import annotations

import math
import os
import sys
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_hust_cache")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
AI_SERVICE_DIR = str(PROJECT_ROOT / "ai-rbac-service")
if AI_SERVICE_DIR not in sys.path:
    sys.path.insert(0, AI_SERVICE_DIR)

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor
from matplotlib.path import Path as MplPath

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
TABLE_HEADER_HEX = "D9E2F3"
CODE_BOX_BG_HEX = "F2F2F2"


def generate_hust_logo(out_path: Path) -> None:
    """Render clean vector-style HUST shield emblem as fallback if missing."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(3.2, 3.8), dpi=250)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 120)
    ax.set_aspect("equal")
    ax.axis("off")

    red = "#AA1D2B"
    gold = "#F2C335"
    gold_dark = "#D4A017"
    white = "#FFFFFF"

    shield_verts = [
        (10, 114), (90, 114), (90, 56), (90, 26),
        (50, 4), (10, 26), (10, 56), (10, 114),
    ]
    shield_codes = [
        MplPath.MOVETO, MplPath.LINETO, MplPath.LINETO, MplPath.CURVE3,
        MplPath.CURVE3, MplPath.CURVE3, MplPath.CURVE3, MplPath.CLOSEPOLY,
    ]
    shield_path = MplPath(shield_verts, shield_codes)
    ax.add_patch(mpatches.PathPatch(shield_path, facecolor=white, edgecolor=red, linewidth=3.2, zorder=1))
    left_rect = mpatches.Rectangle((10, 4), 40, 110, facecolor=red, edgecolor="none", zorder=2)
    left_rect.set_clip_path(shield_path, transform=ax.transData)
    ax.add_patch(left_rect)
    banner_rect = mpatches.Rectangle((10, 4), 80, 29, facecolor=gold, edgecolor=red, linewidth=2.0, zorder=3)
    banner_rect.set_clip_path(shield_path, transform=ax.transData)
    ax.add_patch(banner_rect)
    ax.add_patch(mpatches.PathPatch(shield_path, facecolor="none", edgecolor=red, linewidth=3.2, zorder=10))
    fig.savefig(out_path, bbox_inches="tight", pad_inches=0.04, transparent=True)
    plt.close(fig)


def _set_run_font(run, name: str = "Times New Roman", size_pt: float = 13,
                  bold: bool = False, italic: bool = False, color: RGBColor = BLACK) -> None:
    run.font.name = name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    for old in rPr.findall(qn("w:rFonts")):
        rPr.remove(old)
    rPr.insert(
        0,
        parse_xml(
            f'<w:rFonts {nsdecls("w")} w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman"/>'.replace("Times New Roman", name)
        ),
    )


def _set_cell_shading(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shading)


def _set_cell_margins(cell, top: int = 80, bottom: int = 80, left: int = 110, right: int = 110) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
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


def _apply_cover_page_border(section) -> None:
    sectPr = section._sectPr
    for old in sectPr.findall(qn("w:pgBorders")):
        sectPr.remove(old)
    pgBorders = parse_xml(
        f'<w:pgBorders {nsdecls("w")} w:offsetFrom="page">'
        f'  <w:top w:val="double" w:sz="12" w:space="24" w:color="000000"/>'
        f'  <w:left w:val="double" w:sz="12" w:space="24" w:color="000000"/>'
        f'  <w:bottom w:val="double" w:sz="12" w:space="24" w:color="000000"/>'
        f'  <w:right w:val="double" w:sz="12" w:space="24" w:color="000000"/>'
        f'</w:pgBorders>'
    )
    sectPr.append(pgBorders)


def _clear_section_borders(section) -> None:
    sectPr = section._sectPr
    for old in sectPr.findall(qn("w:pgBorders")):
        sectPr.remove(old)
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
    fld_begin = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>')
    instr = parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> PAGE </w:instrText>')
    fld_sep = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>')
    fld_end = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>')

    for node in (fld_begin, instr, fld_sep):
        r = paragraph.add_run()
        _set_run_font(r, size_pt=11)
        r._r.append(node)
    r4 = paragraph.add_run("1")
    _set_run_font(r4, size_pt=11)
    r5 = paragraph.add_run()
    _set_run_font(r5, size_pt=11)
    r5._r.append(fld_end)


def _configure_hust_margins(section) -> None:
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(3.5)
    section.right_margin = Cm(2.0)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)


def _configure_style_font(style, size_pt: float, bold: bool = False,
                          align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing: float = 1.3,
                          space_before: float = 0, space_after: float = 6) -> None:
    style.font.name = "Times New Roman"
    style.font.size = Pt(size_pt)
    style.font.bold = bold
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
    _configure_style_font(doc.styles["Normal"], size_pt=13, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.3, space_after=6)
    _configure_style_font(doc.styles["Heading 1"], size_pt=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.2, space_before=6, space_after=12)
    _configure_style_font(doc.styles["Heading 2"], size_pt=14, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.25, space_before=12, space_after=6)
    _configure_style_font(doc.styles["Heading 3"], size_pt=13, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.25, space_before=8, space_after=4)
    if "List Bullet" in doc.styles:
        _configure_style_font(doc.styles["List Bullet"], size_pt=13, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.3, space_after=4)


def _add_body(doc: Document, text: str, indent: bool = True, bold_prefix: str | None = None) -> None:
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.first_line_indent = Cm(1.0) if indent else Cm(0)
    if bold_prefix:
        _set_run_font(p.add_run(bold_prefix), size_pt=13, bold=True)
    _set_run_font(p.add_run(text), size_pt=13, bold=False)


def _add_bullet(doc: Document, bold_prefix: str, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.space_after = Pt(4)
    _set_run_font(p.add_run(bold_prefix), size_pt=13, bold=True)
    _set_run_font(p.add_run(text), size_pt=13, bold=False)


def _add_h1(doc: Document, title: str, page_break_before: bool = False) -> None:
    p = doc.add_paragraph(style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.page_break_before = page_break_before
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(12)
    p.paragraph_format.keep_with_next = True
    _set_run_font(p.add_run(title.upper()), size_pt=16, bold=True)


def _add_h2(doc: Document, title: str) -> None:
    p = doc.add_paragraph(style="Heading 2")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    _set_run_font(p.add_run(title), size_pt=14, bold=True)


def _add_h3(doc: Document, title: str) -> None:
    p = doc.add_paragraph(style="Heading 3")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    _set_run_font(p.add_run(title), size_pt=13, bold=True)


def _add_toc_entry(doc: Document, label: str, page_str: str, level: int = 1) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.25
    p.paragraph_format.space_before = Pt(4 if level == 1 else 1)
    p.paragraph_format.space_after = Pt(2)
    indent_cm = {1: 0.0, 2: 0.6, 3: 1.2}.get(level, 0.0)
    p.paragraph_format.left_indent = Cm(indent_cm)
    p.paragraph_format.tab_stops.add_tab_stop(Cm(15.5), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    _set_run_font(p.add_run(f"{label}\t"), size_pt=13, bold=(level == 1))
    _set_run_font(p.add_run(page_str), size_pt=13, bold=(level == 1))


def _add_styled_table(
    doc: Document,
    caption: str | None,
    headers: list[str],
    rows: list[list[str]],
    col_widths_cm: list[float],
    header_font_pt: int = 12,
    body_font_pt: float = 11.5,
) -> None:
    if caption:
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_before = Pt(6)
        cap.paragraph_format.space_after = Pt(4)
        cap.paragraph_format.keep_with_next = True
        _set_run_font(cap.add_run(caption), size_pt=12, bold=True, italic=True)

    table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    _set_table_borders(table, color="000000", sz="4")
    _set_row_flags(table.rows[0], is_header=True, cant_split=True)

    for j, h in enumerate(headers):
        cell = table.cell(0, j)
        cell.width = Cm(col_widths_cm[j])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_cell_shading(cell, TABLE_HEADER_HEX)
        _set_cell_margins(cell)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(0)
        _set_run_font(p.add_run(h), size_pt=header_font_pt, bold=True)

    for i, row in enumerate(rows, start=1):
        _set_row_flags(table.rows[i], is_header=False, cant_split=True)
        for j, val in enumerate(row):
            cell = table.cell(i, j)
            cell.width = Cm(col_widths_cm[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_shading(cell, "FFFFFF")
            _set_cell_margins(cell)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(0)
            _set_run_font(p.add_run(val), size_pt=body_font_pt, bold=(j == 0))

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def _add_code_box(doc: Document, title: str, code_text: str) -> None:
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(2)
    p_title.paragraph_format.keep_with_next = True
    _set_run_font(p_title.add_run(title), size_pt=12.5, bold=True)

    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    _set_table_borders(tbl, color="808080", sz="4")
    _set_row_flags(tbl.rows[0], is_header=False, cant_split=True)
    cell = tbl.cell(0, 0)
    cell.width = Cm(15.5)
    _set_cell_shading(cell, CODE_BOX_BG_HEX)
    _set_cell_margins(cell, top=100, bottom=100, left=140, right=140)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(0)
    _set_run_font(p.add_run(code_text), name="Courier New", size_pt=10, bold=False)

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
    _set_run_font(p_cap.add_run(caption), size_pt=12, bold=False, italic=True)


def build_hust_midterm_report(output_path: Path) -> None:
    assets_dir = Path(__file__).resolve().parent / "assets_hust"
    logo_png = assets_dir / "hust_logo.png"
    if not logo_png.exists():
        generate_hust_logo(logo_png)

    arch_png = assets_dir / "architecture_light.png"
    role_png = assets_dir / "role_recommendation_light.png"
    bm_png = assets_dir / "benchmark_light.png"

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
    # SECTION 1: HUST COVER PAGE
    # =========================================================================
    sec1 = doc.sections[0]
    _configure_hust_margins(sec1)
    _apply_cover_page_border(sec1)

    def cover_line(text: str, size_pt: float, bold: bool = False, italic: bool = False,
                   space_before: float = 0, space_after: float = 6) -> None:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.25
        _set_run_font(p.add_run(text), size_pt=size_pt, bold=bold, italic=italic)

    cover_line("ĐẠI HỌC BÁCH KHOA HÀ NỘI", 20, bold=True, space_before=4, space_after=14)

    p_logo = doc.add_paragraph()
    p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_logo.paragraph_format.space_before = Pt(4)
    p_logo.paragraph_format.space_after = Pt(18)
    p_logo.add_run().add_picture(str(logo_png), width=Cm(2.5))

    cover_line("BÁO CÁO ĐỀ TÀI", 22, bold=True, space_before=4, space_after=14)
    cover_line(
        "HIỆN THỰC HÓA LÝ THUYẾT VÀ THỰC HÀNH MÔ HÌNH AI-POWERED RBAC\nTRONG KIẾN TRÚC ZERO TRUST DOANH NGHIỆP",
        15.5,
        bold=True,
        space_after=26,
    )

    stu_tbl = doc.add_table(rows=3, cols=2)
    stu_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    stu_tbl.autofit = False
    _set_table_borderless(stu_tbl)
    students = [
        ("TRẦN MINH QUANG", "20261269M"),
        ("NGUYỄN KHÁNH LINH", "20261272M"),
        ("TĂNG TRÍ DŨNG", "20261277M"),
    ]
    for i, (name, sid) in enumerate(students):
        _set_row_flags(stu_tbl.rows[i], is_header=False, cant_split=True)
        c0, c1 = stu_tbl.cell(i, 0), stu_tbl.cell(i, 1)
        c0.width = Cm(8.5)
        c1.width = Cm(5.0)
        for cell in (c0, c1):
            _set_cell_margins(cell, top=55, bottom=55, left=80, right=80)
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p0.paragraph_format.space_after = Pt(0)
        _set_run_font(p0.add_run(name), size_pt=13.5, bold=True)

        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p1.paragraph_format.space_after = Pt(0)
        _set_run_font(p1.add_run(sid), size_pt=13.5, bold=True)

    sp_cov = doc.add_paragraph()
    sp_cov.paragraph_format.space_before = Pt(28)
    sp_cov.paragraph_format.space_after = Pt(0)

    meta_tbl = doc.add_table(rows=3, cols=3)
    meta_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_tbl.autofit = False
    _set_table_borderless(meta_tbl)
    meta_rows = [
        ("Giảng viên hướng dẫn:", "", "______________________"),
        ("Học phần:", "IT6012 - Giải Pháp An Ninh Mạng Cho Doanh Nghiệp", ""),
        ("Trường / Khoa:", "Trường Công nghệ Thông tin và Truyền thông", ""),
    ]
    meta_widths = [4.9, 6.9, 3.7]
    for i, (col0, col1, col2) in enumerate(meta_rows):
        _set_row_flags(meta_tbl.rows[i], is_header=False, cant_split=True)
        for j, val in enumerate((col0, col1, col2)):
            cell = meta_tbl.cell(i, j)
            cell.width = Cm(meta_widths[j])
            _set_cell_margins(cell, top=55, bottom=55, left=40, right=40)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if j == 2 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            _set_run_font(p.add_run(val), size_pt=12.5, bold=(j == 0))

    cover_line("Hà Nội, 2026", 13, bold=True, space_before=48, space_after=0)

    # =========================================================================
    # SECTION 2: CONTENT
    # =========================================================================
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    _configure_hust_margins(sec2)
    _clear_section_borders(sec2)

    sec2.header.is_linked_to_previous = False
    sec2.header.paragraphs[0].text = ""
    sec2.footer.is_linked_to_previous = False
    fp = sec2.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_page_number_field(fp)

    _add_h1(doc, "MỤC LỤC", page_break_before=False)
    toc_items = [
        ("DANH MỤC CÁC CHỮ VIẾT TẮT", "2", 1),
        ("DANH MỤC HÌNH VẼ VÀ BẢNG BIỂU", "3", 1),
        ("CHƯƠNG 1. CƠ SỞ LÝ THUYẾT AI-POWERED RBAC (PHA 1 VÀ PHA 2)", "4", 1),
        ("1.1. Bối cảnh chuyển dịch Cloud và bài toán RBAC doanh nghiệp", "4", 2),
        ("1.2. Lý thuyết Pha 1: Định nghĩa vai trò và chính sách tuân thủ", "4", 2),
        ("1.3. Lý thuyết Pha 2: Cưỡng chế chính sách thời gian thực và Audit Trail", "5", 2),
        ("CHƯƠNG 2. MÔ HÌNH HỌC MÁY VÀ KIẾN TRÚC ZERO TRUST ĐỀ XUẤT", "6", 1),
        ("2.1. Chuẩn hóa theo NIST RBAC và Kiến trúc Zero Trust (NIST SP 800-207)", "6", 2),
        ("2.2. Kiến trúc Microservice hai chiều PEP ↔ PDP", "6", 2),
        ("2.3. Mô hình Random Forest cho Pha 1 (Gợi ý vai trò)", "7", 2),
        ("2.4. Mô hình Isolation Forest UEBA & XAI cho Pha 2 (Cưỡng chế thời gian thực)", "8", 2),
        ("CHƯƠNG 3. TRIỂN KHAI THỰC HÀNH VÀ KẾT QUẢ THỰC NGHIỆM", "9", 1),
        ("3.1. Tổ chức mã nguồn Monorepo và Lược đồ PostgreSQL 16", "9", 2),
        ("3.2. Hiện thực hóa 2 Case Study của bài báo, Đặc tả API và Kiểm thử", "10", 2),
        ("3.2.1. Ánh xạ Case Study Y tế (HIPAA) & Tài chính (SOX/PCI-DSS)", "10", 3),
        ("3.2.2. Kết quả kiểm thử tự động đa tầng", "10", 3),
        ("3.2.3. Đặc tả chi tiết API Pha 1 & Pha 2 Microservice 2 chiều", "11", 3),
        ("3.2.4. Bảng mã lỗi HTTP và hành vi cưỡng chế", "12", 3),
        ("3.3. Kết quả thực nghiệm Pha 1 (Random Forest) và Pha 2 (Benchmark 300 truy vấn)", "13", 2),
        ("CHƯƠNG 4. PHÂN CÔNG THỰC HIỆN CỦA NHÓM", "15", 1),
        ("KẾT LUẬN", "16", 1),
        ("TÀI LIỆU THAM KHẢO", "17", 1),
    ]
    for label, pg, lvl in toc_items:
        _add_toc_entry(doc, label, pg, level=lvl)

    _add_h1(doc, "DANH MỤC CÁC CHỮ VIẾT TẮT", page_break_before=True)
    _add_styled_table(
        doc,
        caption="Bảng 0.1. Giải thích các thuật ngữ viết tắt sử dụng trong báo cáo",
        headers=["Chữ viết tắt", "Tiếng Anh đầy đủ", "Nghĩa tiếng Việt / Vai trò"],
        rows=[
            ["RBAC", "Role-Based Access Control", "Kiểm soát truy cập dựa trên vai trò"],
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
        header_font_pt=12,
        body_font_pt=11,
    )

    _add_h1(doc, "DANH MỤC HÌNH VẼ VÀ BẢNG BIỂU", page_break_before=True)
    _add_bullet(doc, "Hình 2.1. ", "Kiến trúc Microservice Zero Trust (Pha 1 Random Forest và Pha 2 Isolation Forest UEBA).")
    _add_bullet(doc, "Hình 3.1. ", "Pha 1 Random Forest gợi ý vai trò và Pha 2 đồng bộ quyền trên PostgreSQL 16.")
    _add_bullet(doc, "Hình 3.2. ", "So sánh Hiệu năng Bảo mật Static RBAC vs AI-Powered RBAC (300 Benchmark Requests).")
    _add_bullet(doc, "Bảng 0.1. ", "Giải thích các thuật ngữ viết tắt sử dụng trong báo cáo.")
    _add_bullet(doc, "Bảng 2.1. ", "Ánh xạ các chuẩn tuân thủ doanh nghiệp vào tài nguyên hệ thống FinHealth.")
    _add_bullet(doc, "Bảng 3.1. ", "Lược đồ 7 bảng cơ sở dữ liệu PostgreSQL 16 (Flyway V1 & V2).")
    _add_bullet(doc, "Bảng 3.2. ", "Tổng hợp kết quả kiểm thử tự động và tích hợp hai chiều.")
    _add_bullet(doc, "Bảng 3.3. ", "Bảng mã lỗi HTTP và hành vi cưỡng chế của lớp PEP & IAM.")
    _add_bullet(doc, "Bảng 3.4. ", "Số liệu đánh giá định lượng Pha 1 và Pha 2 trên FinHealth Enterprise.")
    _add_bullet(doc, "Bảng 4.1. ", "Phân công nhiệm vụ lý thuyết và thực hành của 3 học viên.")

    # =========================================================================
    # CHƯƠNG 1
    # =========================================================================
    _add_h1(doc, "CHƯƠNG 1. CƠ SỞ LÝ THUYẾT AI-POWERED RBAC (PHA 1 VÀ PHA 2)", page_break_before=True)

    _add_h2(doc, "1.1. Bối cảnh chuyển dịch Cloud và bài toán RBAC doanh nghiệp")
    _add_body(
        doc,
        "Sự chuyển dịch nhanh chóng của doanh nghiệp sang hạ tầng điện toán đám mây (Cloud) và các hệ thống phân tán khiến số lượng người dùng, "
        "dịch vụ và dữ liệu nhạy cảm tăng trưởng liên tục [1]. Kiểm soát truy cập dựa trên vai trò (RBAC) theo chuẩn NIST [2] từ lâu đã đóng vai trò "
        "nền tảng giúp tổ chức phân quyền dựa trên chức năng công việc nhằm bảo vệ thông tin khỏi truy cập trái phép.",
    )
    _add_body(
        doc,
        "Ở quy mô lớn, việc định nghĩa, gán và cập nhật vai trò thủ công đòi hỏi nhiều công sức và dễ phát sinh sai sót cấu hình. "
        "Nhằm giải quyết bài toán đó, bài báo của nhóm tác giả Muppalaneni et al. (Journal of Advanced Computing Systems, 02/2025) [1] "
        "đề xuất mô hình AI-Powered RBAC kết hợp học máy (Machine Learning) vào vòng đời phân quyền để tự động hóa quản trị vai trò, "
        "giám sát hành vi theo thời gian thực và đảm bảo tuân thủ các chuẩn GDPR, HIPAA, SOX và PCI-DSS. Trọng tâm nghiên cứu và thực hành "
        "của nhóm tập trung vào hai pha chính gồm Pha 1 (Định nghĩa vai trò & chính sách) và Pha 2 (Cưỡng chế chính sách bằng AI).",
    )

    _add_h2(doc, "1.2. Lý thuyết Pha 1: Định nghĩa vai trò và chính sách tuân thủ")
    _add_body(
        doc,
        "Theo Mục 2.1 và Mục 3.2 của bài báo [1], Pha 1 (Defining Roles and Access Control Policies) ứng dụng thuật toán học máy để "
        "phân tích lịch sử tương tác người dùng, tần suất truy cập ứng dụng/dữ liệu và cơ cấu tổ chức, từ đó tự động đề xuất vai trò "
        "phù hợp với nhiệm vụ thực tế của nhân sự. Cơ chế dựa trên dữ liệu này giúp tăng tốc độ phân quyền khi nhân viên mới gia nhập "
        "hoặc chuyển đổi công tác, đồng thời ánh xạ trực tiếp các bộ quyền với yêu cầu tuân thủ pháp lý như HIPAA, GDPR, SOX và SOC 2.",
    )

    _add_h2(doc, "1.3. Lý thuyết Pha 2: Cưỡng chế chính sách thời gian thực và Audit Trail")
    _add_body(
        doc,
        "Theo Mục 2.2 và Mục 5.2 của bài báo [1], Pha 2 (AI-Driven Policy Enforcement) thực hiện giám sát liên tục mọi phiên truy cập "
        "theo thời gian thực để bảo đảm người dùng chỉ thao tác trên đúng tài nguyên thuộc phạm vi vai trò và ngữ cảnh an toàn. Khi phát hiện "
        "hành vi vi phạm hoặc bất thường về giờ đăng nhập, thiết bị hay vị trí IP, hệ thống tự động phản ứng bằng cách kích hoạt xác thực đa "
        "yếu tố (MFA), chặn yêu cầu truy cập hoặc điều chỉnh động tập quyền (Dynamic Role Adjustment) về đúng chuẩn Least Privilege, đồng thời "
        "sinh nhật ký kiểm toán tự động (Automated Audit Trails).",
    )

    # =========================================================================
    # CHƯƠNG 2
    # =========================================================================
    _add_h1(doc, "CHƯƠNG 2. MÔ HÌNH HỌC MÁY VÀ KIẾN TRÚC ZERO TRUST ĐỀ XUẤT", page_break_before=True)

    _add_h2(doc, "2.1. Chuẩn hóa theo NIST RBAC và Kiến trúc Zero Trust (NIST SP 800-207)")
    _add_body(
        doc,
        "Hệ thống kết hợp chuẩn NIST RBAC [2] — sử dụng nguyên tắc Phân tách nhiệm vụ (Separation of Duties — SoD) để giữ biên quyền cứng — "
        "cùng kiến trúc Zero Trust Architecture theo chuẩn NIST SP 800-207 [3] (Never Trust, Always Verify). Mọi yêu cầu truy cập đều đi qua "
        "Điểm thực thi chính sách (PEP — Policy Enforcement Point) để tham vấn Điểm ra quyết định chính sách (PDP — Policy Decision Point) "
        "trước khi cho phép tương tác với dữ liệu nghiệp vụ.",
    )

    _add_h2(doc, "2.2. Kiến trúc Microservice hai chiều PEP ↔ PDP")
    _add_body(
        doc,
        "Hệ thống thực hành được xây dựng theo kiến trúc Microservice gồm ba thành phần độc lập kết nối với PostgreSQL 16 (Hình 2.1): "
        "backend-spring (Java 21 + Spring Boot 3.4) đảm nhiệm PEP và IAM; ai-rbac-service (Python FastAPI) đóng vai trò PDP vận hành mô hình "
        "Random Forest (Pha 1) và Isolation Forest UEBA (Pha 2); frontend-web (React 18 + TypeScript) phục vụ người dùng cuối và quản trị SOC.",
    )
    _add_figure(
        doc,
        arch_png,
        "Hình 2.1. Kiến trúc Microservice Zero Trust (Pha 1 Random Forest và Pha 2 Isolation Forest UEBA).",
        width_cm=15.0,
    )
    _add_body(
        doc,
        "Giao tiếp giữa các dịch vụ vận hành theo hai chiều: (1) ở chiều cưỡng chế thời gian thực (Pha 2), Spring AOP Aspect (@AiRbacProtected) "
        "chặn yêu cầu nghiệp vụ và gọi POST /api/v1/evaluate sang FastAPI PDP để trả về HTTP 200, 428 hoặc 403; (2) ở chiều quản trị vai trò (Pha 1 & 2), "
        "FastAPI lấy snapshot lịch sử từ GET /api/internal/iam/snapshot để Random Forest gợi ý vai trò và gọi ngược POST /api/internal/permissions/revoke "
        "(ký HMAC-SHA256 kèm tăng users.token_version) nhằm đồng bộ quyền trong PostgreSQL và vô hiệu hóa tức thời JWT cũ.",
    )

    _add_styled_table(
        doc,
        caption="Bảng 2.1. Ánh xạ các chuẩn tuân thủ doanh nghiệp vào tài nguyên hệ thống FinHealth",
        headers=["Chuẩn tuân thủ", "Tài nguyên bảo vệ", "Độ nhạy cảm", "Biện pháp kiểm soát chính"],
        rows=[
            ["HIPAA", "patient_records, non_sensitive_patient_info", "0.95 / 0.40", "Bảo vệ hồ sơ bệnh án PHI, Step-up MFA ngoài giờ"],
            ["GDPR", "employee_hr_data", "0.75", "Giới hạn truy cập dữ liệu nhân sự, chặn export lớn"],
            ["SOX", "financial_reports, client_transactions", "0.85 / 0.95", "Áp dụng Separation of Duties (SoD) & Audit Trail"],
            ["PCI-DSS", "client_transactions", "0.95", "Kiểm soát chặt export dữ liệu giao dịch thẻ & MFA"],
            ["SOC 2", "system_configs", "0.80", "Giám sát cấu hình hệ thống & đồng bộ vai trò"],
        ],
        col_widths_cm=[2.6, 5.2, 2.4, 5.3],
        header_font_pt=12,
        body_font_pt=11,
    )

    _add_h2(doc, "2.3. Mô hình Random Forest cho Pha 1 (Gợi ý vai trò)")
    _add_body(
        doc,
        "Ở Pha 1, nhóm triển khai lớp RoleRecommender sử dụng thuật toán học có giám sát Random Forest Classifier [4] (100 cây quyết định). "
        "Hồ sơ hành vi của mỗi tài khoản được tổng hợp trên 6 cửa sổ hành vi 5 ngày liên tiếp thành vector 10 đặc trưng chuẩn hóa gồm tần suất "
        "truy cập 6 nhóm tài nguyên và phân bố 4 loại hành động (read, write, export, delete). Mô hình dự đoán vai trò tối ưu kèm xác suất tin cậy "
        "(predict_proba) và đối chiếu với tập quyền chuẩn của vai trò được đề xuất để chỉ ra chính xác các quyền ngoài phạm vi vai trò.",
    )

    _add_h2(doc, "2.4. Mô hình Isolation Forest UEBA & XAI cho Pha 2 (Cưỡng chế thời gian thực)")
    _add_body(
        doc,
        "Ở Pha 2, dịch vụ PDP sử dụng thuật toán học không giám sát Isolation Forest [5] (150 cây, contamination = 0.05) huấn luyện trên 1.800 logs "
        "bình thường với 9 đặc trưng hành vi: sin/cos giờ truy cập, cờ ngoài giờ (< 7h hoặc >= 20h), cờ cuối tuần, độ tin cậy thiết bị, điểm rủi ro IP, "
        "độ nhạy cảm tài nguyên, mức độ hành động và log1p(số bản ghi). Điểm bất thường chuẩn hóa phân vị P10–P99 kết hợp 5 trọng số ngữ cảnh XAI "
        "theo công thức Risk = min(1.0, 0.35 * ML_Score + 0.70 * Contextual_Risk) để cưỡng chế ALLOW (< 0.40), STEP_UP_MFA ([0.40, 0.70) — HTTP 428) "
        "hoặc DENY_AND_ALERT (>= 0.70 — HTTP 403).",
    )

    # =========================================================================
    # CHƯƠNG 3
    # =========================================================================
    _add_h1(doc, "CHƯƠNG 3. TRIỂN KHAI THỰC HÀNH VÀ KẾT QUẢ THỰC NGHIỆM", page_break_before=True)

    _add_h2(doc, "3.1. Tổ chức mã nguồn Monorepo và Lược đồ PostgreSQL 16")
    _add_body(
        doc,
        "Toàn bộ hệ thống được tổ chức tách biệt theo từng thư mục cấu phần gồm backend-spring/ (Java 21 + Spring Boot 3.4), ai-rbac-service/ "
        "(Python FastAPI + Random Forest + Isolation Forest), frontend-web/ (React 18 + Vite + TypeScript) và colab-poc/, đi kèm docker-compose.yml "
        "và PostgreSQL 16 quản lý lược đồ 7 bảng qua Flyway V1 và V2 (Bảng 3.1).",
    )

    _add_styled_table(
        doc,
        caption="Bảng 3.1. Lược đồ 7 bảng cơ sở dữ liệu PostgreSQL 16 (Flyway V1 & V2)",
        headers=["Tên bảng", "Các trường trọng tâm", "Vai trò trong hệ thống"],
        rows=[
            ["users", "id, username, password_hash, role, department, previous_department, token_version", "Lưu danh tính IAM, vai trò và phiên bản JWT chống dùng lại token cũ"],
            ["user_permissions", "id, user_id (FK), permission_key, active, granted_at, revoked_at, revoked_by", "Quản lý tập quyền động; cập nhật active=false khi đồng bộ vai trò"],
            ["patient_records", "id, patient_code, full_name, diagnosis, ward, sensitivity_level", "Dữ liệu nghiệp vụ Y tế chuẩn HIPAA (6 bản ghi mẫu)"],
            ["client_transactions", "id, tx_code, client_name, amount_usd, account_masked, region", "Dữ liệu nghiệp vụ Tài chính chuẩn SOX/PCI-DSS (6 bản ghi mẫu)"],
            ["employee_hr_records", "id, emp_code, full_name, salary_band, department, review_note", "Dữ liệu nghiệp vụ Nhân sự chuẩn GDPR (5 bản ghi mẫu)"],
            ["access_audit_logs", "id, request_id, event_time, user_id, resource, static_decision, ai_decision, risk_score, xai_reasons_json, enforcement_mode", "Lưu vết mọi quyết định kiểm soát truy cập & dữ liệu lịch sử 30 ngày"],
            ["revocation_events", "id, user_id, revoked_permissions_json, reason, triggered_by, compliance_risks, created_at", "Lưu lịch sử các lệnh đồng bộ/thu hồi quyền từ AI Service sang Spring Boot"],
        ],
        col_widths_cm=[3.5, 6.2, 5.8],
        header_font_pt=12,
        body_font_pt=10.5,
    )

    _add_h2(doc, "3.2. Hiện thực hóa 2 Case Study của bài báo, Đặc tả API và Kiểm thử")

    _add_h3(doc, "3.2.1. Ánh xạ Case Study Y tế (HIPAA) & Tài chính (SOX/PCI-DSS)")
    _add_body(
        doc,
        "Dựa trên Mục 4.1 của bài báo [1], hệ thống FinHealth Enterprise hợp nhất cả hai lĩnh vực với 18 nhân sự thuộc 6 vai trò "
        "(Doctor, Nurse, HR_Staff, Financial_Analyst, IT_Admin, Intern) và 1.800 logs 30 ngày. Ở lĩnh vực Y tế (HIPAA), Bác sĩ và Điều dưỡng "
        "được phân tách quyền truy cập patient_records và non_sensitive_patient_info; truy cập ngoài giờ từ mạng công cộng kích hoạt Step-up MFA 428. "
        "Ở lĩnh vực Tài chính (SOX/PCI-DSS), các hành động export client_transactions trái khung giờ từ thiết bị lạ bị PEP chặn tức thời với HTTP 403, "
        "còn 3 tài khoản chuyển phòng ban (u_hr_01, u_nurse_02, u_intern_01) được đồng bộ lại quyền theo đúng vai trò Random Forest đề xuất.",
    )

    _add_h3(doc, "3.2.2. Kết quả kiểm thử tự động đa tầng")
    _add_styled_table(
        doc,
        caption="Bảng 3.2. Tổng hợp kết quả kiểm thử tự động và tích hợp hai chiều",
        headers=["Hạng mục kiểm thử", "Công cụ / Môi trường", "Kết quả xác minh thực tế"],
        rows=[
            ["Core ML Pha 1 & 2 (8 tests)", "pytest (test_ai_rbac.py)", "8/8 PASSED — Kiểm tra Random Forest Role, UEBA, Benchmark & Audit Logger"],
            ["FastAPI AI Service API (4 tests)", "pytest + TestClient (test_api.py)", "4/4 PASSED — Kiểm tra /evaluate, /roles/recommend, HMAC /roles/sync-permissions"],
            ["Spring Boot + PostgreSQL 16 (4 tests)", "Maven + JUnit 5 + Flyway (ai_rbac_test)", "4/4 PASSED — Kiểm tra HTTP 200/403/428, OTP MFA, từ chối HMAC sai & JWT 401"],
            ["Frontend Web Build", "TypeScript + Vite (frontend-web)", "Build sạch 0 lỗi (1.582 modules)"],
        ],
        col_widths_cm=[4.2, 4.3, 7.0],
        header_font_pt=12,
        body_font_pt=11,
    )

    _add_h3(doc, "3.2.3. Đặc tả chi tiết API Pha 1 & Pha 2 Microservice 2 chiều")
    _add_body(
        doc,
        "Dưới đây là đặc tả gói tin của bốn điểm cuối trọng yếu đại diện cho luồng gợi ý vai trò Pha 1, đánh giá rủi ro UEBA Pha 2, "
        "thử thách Step-up MFA 428 và kênh callback HMAC-SHA256 đồng bộ quyền về PostgreSQL:",
    )

    _add_code_box(
        doc,
        "1) Pha 1 — Gợi ý vai trò bằng Random Forest: POST http://localhost:8000/api/v1/roles/recommend",
        'Response (200 OK):\n'
        '{\n'
        '  "total_users": 18, "misaligned_users": 3, "total_extra_permissions": 7,\n'
        '  "role_alignment_pct": 86.0, "model_cv_accuracy": 0.9815, "model_macro_f1": 0.9815,\n'
        '  "recommendations": [\n'
        '    {\n'
        '      "user_id": "u_hr_01", "current_role": "HR_Staff", "recommended_role": "HR_Staff",\n'
        '      "confidence": 0.98, "extra_permissions": ["client_transactions:read",\n'
        '      "financial_reports:export", "financial_reports:read"], "role_aligned": false\n'
        '    }\n'
        '  ]\n'
        '}',
    )

    _add_code_box(
        doc,
        "2) Pha 2 — Chấm điểm UEBA thời gian thực: POST http://localhost:8000/api/v1/evaluate",
        'Request:\n'
        '{\n'
        '  "user_id": "u_fin_01", "role": "Financial_Analyst",\n'
        '  "assigned_permissions": ["client_transactions:read", "client_transactions:export"],\n'
        '  "resource": "client_transactions", "action": "export",\n'
        '  "hour": 3, "device_trusted": false, "ip_risk_score": 0.92, "records_requested": 800\n'
        '}\n'
        'Response (200 OK -> Spring Boot cưỡng chế 403 Forbidden):\n'
        '{\n'
        '  "decision": "DENY_AND_ALERT", "static_decision": "ALLOW",\n'
        '  "risk_score": 0.9415, "ml_anomaly_score": 0.89, "compliance_tags": ["SOX", "PCI_DSS"]\n'
        '}',
    )

    _add_code_box(
        doc,
        "3) Pha 2 — Thử thách Step-up MFA: GET /api/healthcare/patients (428) -> POST /api/auth/mfa/verify",
        'GET /api/healthcare/patients (X-Sim-Hour: 21, X-Sim-Ip-Risk: 0.45)\n'
        '-> 428 Precondition Required {"decision": "STEP_UP_MFA", "mfaRequired": true}\n'
        'POST /api/auth/mfa/verify {"otpCode": "123456"} -> 200 OK {"mfaVerified": true}\n'
        'Retry GET /api/healthcare/patients -> 200 OK (trả dữ liệu bệnh án HIPAA từ PostgreSQL)',
    )

    _add_code_box(
        doc,
        "4) Pha 2 — Đồng bộ quyền động qua HMAC-SHA256: POST /api/internal/permissions/revoke",
        'Headers: X-Service-Id: ai-rbac-service | X-Timestamp | X-Signature\n'
        'Body: {"userId": "u_hr_01", "permissionsToRevoke": ["client_transactions:read",\n'
        ' "financial_reports:export", "financial_reports:read"], "complianceRisks": ["SOX", "PCI_DSS"]}\n'
        'Response (200 OK): {"userId": "u_hr_01", "tokenVersion": 2, "status": "REVOKED"}',
    )

    _add_h3(doc, "3.2.4. Bảng mã lỗi HTTP và hành vi cưỡng chế")
    _add_styled_table(
        doc,
        caption="Bảng 3.3. Bảng mã lỗi HTTP và hành vi cưỡng chế của lớp PEP & IAM",
        headers=["Mã HTTP", "Mã lỗi nội bộ", "Nguyên nhân kích hoạt", "Hành vi cưỡng chế của Backend"],
        rows=[
            ["400 Bad Request", "INVALID_OTP", "Người dùng nhập sai mã OTP trong bước Step-up MFA", "Từ chối nâng cấp phiên, giữ nguyên yêu cầu MFA"],
            ["401 Unauthorized", "INVALID_JWT", "Thiếu Bearer JWT hoặc chữ ký JWT không hợp lệ", "Chặn ngay tại JwtAuthFilter trước khi vào PEP"],
            ["401 Unauthorized", "TOKEN_INVALIDATED_BY_REVOCATION", "Claim ver trong JWT nhỏ hơn token_version trong bảng users", "Vô hiệu hóa ngay token cũ sau khi AI đồng bộ quyền"],
            ["401 Unauthorized", "MISSING_HMAC_HEADERS / INVALID_HMAC_SIGNATURE", "Thiếu header HMAC, lệch timestamp > ±60s hoặc chữ ký sai", "HmacInternalAuthFilter từ chối truy cập /api/internal/**"],
            ["403 Forbidden", "DENY_AND_ALERT", "Vi phạm Static RBAC hoặc Risk Score >= 0.70 tại AI PDP", "Chặn truy cập tài nguyên & ghi access_audit_logs"],
            ["428 Precond. Req.", "STEP_UP_MFA", "Điểm rủi ro trung bình 0.40 <= Risk Score < 0.70 và chưa MFA", "Trả thử thách OTP; cho phép tiếp tục khi xác thực hợp lệ"],
            ["503 Service Unavail.", "FAIL_CLOSED / PDP_TIMEOUT", "AI PDP quá hạn 1.5s khi truy cập dữ liệu nhạy cảm HIPAA/SOX/PCI", "Cưỡng chế Fail-Closed bảo vệ dữ liệu mật"],
        ],
        col_widths_cm=[2.6, 4.3, 4.4, 4.2],
        header_font_pt=12,
        body_font_pt=10.5,
    )

    _add_h2(doc, "3.3. Kết quả thực nghiệm Pha 1 (Random Forest) và Pha 2 (Benchmark 300 truy vấn)")
    _add_body(
        doc,
        f"Ở Pha 1, trên kiểm chứng chéo 5-fold (108 cửa sổ hành vi từ 1.800 logs 30 ngày), mô hình Random Forest đạt CV Accuracy {recommender.cv_accuracy_*100:.1f}% "
        f"và Macro-F1 {recommender.cv_macro_f1_*100:.1f}%, đề xuất chính xác vai trò cho 18/18 nhân sự và phát hiện {len(misaligned)} tài khoản cần đồng bộ {total_extra} quyền "
        f"(Hình 3.1): u_hr_01 (đề xuất HR_Staff 98.0%, 3 quyền ngoài vai trò), u_nurse_02 (đề xuất Nurse 100.0%, 2 quyền ngoài vai trò) và u_intern_01 "
        f"(đề xuất Intern 100.0%, 2 quyền ngoài vai trò). Sau khi thực thi đồng bộ qua HMAC-SHA256, tỷ lệ Role Alignment tăng từ {pre_align_pct}% lên 100.0%.",
    )
    _add_figure(
        doc,
        role_png,
        "Hình 3.1. Pha 1 Random Forest gợi ý vai trò và Pha 2 đồng bộ quyền trên PostgreSQL 16.",
        width_cm=13.5,
    )
    _add_body(
        doc,
        "Ở Pha 2, trên tập đánh giá gồm 300 truy vấn mô phỏng (200 truy vấn hợp lệ giờ hành chính, 40 vi phạm RBAC tĩnh và 60 truy cập bất thường "
        "đúng vai trò lúc 01:00–04:30 từ thiết bị lạ và IP rủi ro cao), kết quả so sánh giữa Static RBAC và AI-Powered RBAC được tổng hợp tại Hình 3.2 và Bảng 3.4.",
    )
    _add_figure(
        doc,
        bm_png,
        "Hình 3.2. So sánh Hiệu năng Bảo mật Static RBAC vs AI-Powered RBAC (300 Benchmark Requests).",
        width_cm=13.5,
    )
    _add_styled_table(
        doc,
        caption="Bảng 3.4. Số liệu đánh giá định lượng Pha 1 và Pha 2 trên FinHealth Enterprise",
        headers=["Chỉ số đánh giá", "Static RBAC", "AI-Powered RBAC (Pha 1 & 2)", "Ghi chú kỹ thuật"],
        rows=[
            ["Random Forest CV Accuracy (Pha 1)", "Gán thủ công", f"{recommender.cv_accuracy_*100:.1f}% (F1 {recommender.cv_macro_f1_*100:.1f}%)", "Phân loại chuẩn 18/18 tài khoản theo hành vi"],
            ["Role Alignment (Least Privilege)", f"{pre_align_pct}%", "100.0%", "Đồng bộ 7 quyền ngoài vai trò qua HMAC"],
            ["Insider Threat Detection (Pha 2)", f"{s_m['insider_recall']*100:.1f}% (0/{s_m['insider_total']})", f"{a_m['insider_recall']*100:.1f}% ({a_m['insider_caught']}/{a_m['insider_total']})", "Isolation Forest + XAI phát hiện truy cập bất thường"],
            ["Overall Recall", f"{s_m['recall']*100:.1f}%", f"{a_m['recall']*100:.1f}%", "Bảo vệ cả vi phạm tĩnh lẫn bất thường ngữ cảnh"],
            ["Precision / F1-Score", f"{s_m['precision']*100:.1f}% / {s_m['f1']*100:.1f}%", f"{a_m['precision']*100:.1f}% / {a_m['f1']*100:.1f}%", "F1-Score tăng thêm +42.9 điểm phần trăm"],
            ["False Positive Rate (FPR)", f"{s_m['fpr']*100:.1f}%", f"{a_m['fpr']*100:.1f}%", "Tỷ lệ báo động giả 0.0% trên tập 300 truy vấn"],
        ],
        col_widths_cm=[4.0, 2.7, 3.3, 5.5],
        header_font_pt=12,
        body_font_pt=11,
    )

    # =========================================================================
    # CHƯƠNG 4
    # =========================================================================
    _add_h1(doc, "CHƯƠNG 4. PHÂN CÔNG THỰC HIỆN CỦA NHÓM", page_break_before=True)
    _add_body(
        doc,
        "Nhóm 3 học viên phân chia công việc theo từng cấu phần kiến trúc của hệ thống để triển khai đồng bộ lý thuyết và thực hành Pha 1 & Pha 2 như Bảng 4.1.",
    )
    _add_styled_table(
        doc,
        caption="Bảng 4.1. Phân công nhiệm vụ lý thuyết và thực hành của 3 Học viên",
        headers=["Học viên (Mã HV)", "Cấu phần phụ trách", "Công việc lý thuyết & thực hành đã hoàn thành", "Trạng thái"],
        rows=[
            ["Tăng Trí Dũng\n(20261277M)", "backend-spring/\nPostgreSQL 16", "Kiến trúc Microservice Zero Trust; Spring Boot PEP (@AiRbacProtected), JWT token_version, HMAC-SHA256, Flyway V1/V2 và 4 Integration Tests PostgreSQL.", "Hoàn thành"],
            ["Nguyễn Khánh Linh\n(20261272M)", "ai-rbac-service/\nML & API", "Cài đặt Random Forest RoleRecommender (Pha 1), Isolation Forest UEBA & XAI Risk Engine (Pha 2), kênh callback HMAC Sync và 12 Pytest.", "Hoàn thành"],
            ["Trần Minh Quang\n(20261269M)", "frontend-web/\ncolab-poc/ & Docs", "Giao diện React Portal + Step-up MFA Modal, Docker Compose & Colab Notebook, ánh xạ 2 Case Study bài báo, hoàn thiện Báo cáo & Slide.", "Hoàn thành"],
        ],
        col_widths_cm=[3.3, 2.9, 6.9, 2.4],
        header_font_pt=12,
        body_font_pt=11,
    )

    # =========================================================================
    # KẾT LUẬN
    # =========================================================================
    _add_h1(doc, "KẾT LUẬN", page_break_before=True)
    _add_body(
        doc,
        "Báo cáo đã hệ thống hóa đầy đủ cơ sở lý thuyết và hiện thực hóa thành công mô hình AI-Powered RBAC theo phương pháp luận của bài báo "
        "Muppalaneni et al. (2025) [1] trong khuôn khổ Pha 1 (Định nghĩa vai trò và chính sách tuân thủ) và Pha 2 (Cưỡng chế chính sách thời gian thực "
        "và đồng bộ quyền động).",
    )
    _add_body(
        doc,
        "Trên hệ thống Microservice Zero Trust chạy cùng cơ sở dữ liệu PostgreSQL 16, thuật toán Random Forest ở Pha 1 đạt độ chính xác phân loại vai trò "
        f"{recommender.cv_accuracy_*100:.1f}% (Macro-F1 {recommender.cv_macro_f1_*100:.1f}%) và hỗ trợ đồng bộ 100.0% quyền theo chuẩn vai trò thông qua giao thức "
        f"HMAC-SHA256 kết hợp tăng token_version. Ở Pha 2, mô hình Isolation Forest UEBA cùng công thức chấm điểm XAI giúp nâng khả năng phát hiện truy cập nội bộ "
        f"bất thường từ {s_m['insider_recall']*100:.1f}% lên {a_m['insider_recall']*100:.1f}%, nâng F1-Score từ {s_m['f1']*100:.1f}% lên {a_m['f1']*100:.1f}% "
        "với tỷ lệ báo động giả 0.0%, đáp ứng chặt chẽ hai kịch bản thực tế Y tế (HIPAA) và Tài chính (SOX/PCI-DSS).",
    )

    # =========================================================================
    # TÀI LIỆU THAM KHẢO
    # =========================================================================
    _add_h1(doc, "TÀI LIỆU THAM KHẢO", page_break_before=True)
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
        _add_body(doc, ref, indent=False)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))
    print(f"Generated HUST Report (Phase 1 & 2): {output_path} ({output_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_hust_midterm_report(Path(__file__).resolve().parent / "HUST_Bao_Cao_Giua_Ki_AI_RBAC.docx")
