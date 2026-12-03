from __future__ import annotations

import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
AI_SERVICE_DIR = str(PROJECT_ROOT / "ai-rbac-service")
if AI_SERVICE_DIR not in sys.path:
    sys.path.insert(0, AI_SERVICE_DIR)

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_hust_cache")

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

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

# HUST Academic Light-Theme Color Palette
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SOFT_BG = RGBColor(0xF8, 0xFA, 0xFC)
CARD_BG = RGBColor(0xF1, 0xF5, 0xF9)
BORDER_CLR = RGBColor(0xCB, 0xD5, 0xE1)
HUST_RED = RGBColor(0xAA, 0x1D, 0x2B)
NAVY = RGBColor(0x0F, 0x3D, 0x6E)
BLUE = RGBColor(0x02, 0x84, 0xC7)
TEAL = RGBColor(0x04, 0x78, 0x57)
AMBER = RGBColor(0xB4, 0x53, 0x09)
CRIMSON = RGBColor(0xB9, 0x1C, 0x1C)
TEXT_DARK = RGBColor(0x1E, 0x29, 0x3B)
TEXT_MUTED = RGBColor(0x47, 0x55, 0x69)

FONT_NAME = "Arial"


def _draw_architecture_diagram(out_path: Path) -> None:
    """Render clean 200-DPI light-theme 2-way Zero-Trust Microservice diagram."""
    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, ax = plt.subplots(figsize=(11.6, 5.6), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0, 11.6)
    ax.set_ylim(0, 5.6)
    ax.axis("off")

    def box(x: float, y: float, w: float, h: float, title: str, lines: list[str], edge: str, fill: str) -> None:
        rect = mpatches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.06,rounding_size=0.14",
            linewidth=2.0, edgecolor=edge, facecolor=fill,
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 0.28, title, ha="center", va="center", fontsize=10.5, fontweight="bold", color=edge)
        body = "\n".join(lines)
        ax.text(x + w / 2, y + h / 2 - 0.16, body, ha="center", va="center", fontsize=8.3, color="#1E293B", linespacing=1.35)

    # 4 Component Boxes with generous gaps
    box(0.25, 2.35, 2.45, 2.00, "frontend-web (:5173)", [
        "React 18 + Vite + TS",
        "• Login Persona & JWT",
        "• Zero-Trust Context UI",
        "• Modal MFA (HTTP 428)",
        "• SOC Auto-Revoke Portal",
    ], "#0284C7", "#F0F9FF")

    box(4.15, 2.35, 2.85, 2.00, "backend-spring (:8080)", [
        "Java 21 + Spring Boot 3.4",
        "• PEP (@AiRbacProtected)",
        "• JWT + token_version",
        "• HMAC-SHA256 Filter",
        "• Fail-Closed / Fallback",
    ], "#AA1D2B", "#FEF2F2")

    box(8.70, 2.35, 2.65, 2.00, "ai-rbac-service (:8000)", [
        "Python FastAPI (PDP)",
        "• IsolationForest UEBA",
        "• Zero-Trust Risk + XAI",
        "• Privilege Creep Scan",
        "• Signed HMAC Revoker",
    ], "#047857", "#ECFDF5")

    box(4.15, 0.22, 2.85, 1.48, "PostgreSQL 16 (:5432)", [
        "Flyway Migrations (V1, V2)",
        "• 7 Bảng nghiệp vụ & IAM",
        "• users, user_permissions",
        "• audit_logs, revocations",
    ], "#0F3D6E", "#EFF6FF")

    # Frontend <-> Spring Boot
    ax.annotate("", xy=(4.05, 3.35), xytext=(2.80, 3.35), arrowprops=dict(arrowstyle="<->", color="#0284C7", lw=2.0))
    ax.text(3.42, 3.72, "JWT + Context\n(HTTPS / REST)", ha="center", va="center", fontsize=7.8, color="#0F3D6E", fontweight="bold")

    # Spring Boot <-> PostgreSQL
    ax.annotate("", xy=(5.57, 1.78), xytext=(5.57, 2.27), arrowprops=dict(arrowstyle="<->", color="#0F3D6E", lw=2.0))
    ax.text(5.78, 2.03, "Spring Data JPA (Quyền & Audit Log)", ha="left", va="center", fontsize=7.8, color="#0F3D6E", fontweight="bold")

    # Flow 1: Spring Boot -> AI Service (Evaluate)
    ax.annotate("", xy=(8.60, 3.75), xytext=(7.10, 3.75), arrowprops=dict(arrowstyle="->", color="#AA1D2B", lw=2.2))
    ax.text(7.85, 4.10, "1. POST /evaluate\nALLOW / MFA / DENY", ha="center", va="center", fontsize=7.8, color="#AA1D2B", fontweight="bold")

    # Flow 2: AI Service -> Spring Boot (HMAC Snapshot & Revoke)
    ax.annotate("", xy=(7.10, 2.95), xytext=(8.60, 2.95), arrowprops=dict(arrowstyle="->", color="#047857", lw=2.2))
    ax.text(7.85, 2.48, "2. GET snapshot &\nPOST /revoke\n(HMAC-SHA256)", ha="center", va="center", fontsize=7.5, color="#047857", fontweight="bold")

    # Flow 3: Frontend -> AI Service (clean top arch above boxes)
    ax.annotate(
        "", xy=(10.02, 4.44), xytext=(1.47, 4.44),
        arrowprops=dict(arrowstyle="->", color="#475569", lw=1.5, linestyle="--", connectionstyle="arc3,rad=-0.13"),
    )
    ax.text(5.75, 5.05, "3. Kích hoạt AI Scan / Auto-Revoke & Lấy Benchmark", ha="center", va="center", fontsize=8.0, color="#475569", style="italic",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#FFFFFF", edgecolor="#CBD5E1", lw=0.8))

    ax.text(5.80, 5.45, "Kiến trúc Hệ thống Microservice Zero Trust 2 Chiều (NIST SP 800-207)",
            ha="center", va="center", fontsize=12.5, fontweight="bold", color="#0F3D6E")
    plt.tight_layout()
    plt.savefig(out_path, dpi=200, facecolor="#FFFFFF")
    plt.close(fig)


def generate_hust_assets(assets_dir: Path) -> tuple[Path, Path, Path, dict, list]:
    assets_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.family"] = "DejaVu Sans"

    users = generate_users()
    user_map = {u.user_id: u for u in users}
    hist_logs = generate_historical_logs(users, days=30, seed=42)
    detector = UEBAAnomalyDetector(contamination=0.05, random_state=42).fit(hist_logs)
    engine = PolicyEngine(detector)

    bm_reqs, bm_labels = generate_benchmark_dataset(users, seed=42)
    bm = evaluate_benchmark(engine, user_map, bm_reqs, bm_labels)
    findings = PrivilegeCreepAnalyzer().analyze(users, hist_logs)

    # 1. Architecture Diagram
    arch_path = assets_dir / "architecture_light.png"
    _draw_architecture_diagram(arch_path)

    # 2. Privilege Creep Chart (Light Theme)
    creep_path = assets_dir / "privilege_creep_light.png"
    labels = [f"{f.user_id}\n({f.role})" for f in findings]
    assigned = [f.assigned_count for f in findings]
    used = [f.used_count for f in findings]
    y = np.arange(len(labels))

    fig, ax = plt.subplots(figsize=(6.8, 4.0), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")
    h1 = ax.barh(y + 0.18, assigned, 0.34, label="Quyền được cấp (Trước thu hồi)", color="#AA1D2B")
    h2 = ax.barh(y - 0.18, used, 0.34, label="Quyền thực tế dùng / Sau Auto-Revoke", color="#047857")
    ax.set_xlabel("Số lượng quyền (Permissions)", color="#1E293B", fontsize=10)
    ax.set_title("Phát hiện & Thu hồi Privilege Creep (30 ngày Logs)", color="#0F3D6E", fontsize=11.5, fontweight="bold", pad=10)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, color="#1E293B", fontsize=9.5)
    ax.tick_params(axis="x", colors="#334155")
    ax.set_xlim(0, max(assigned) + 2)
    ax.grid(axis="x", color="#CBD5E1", linestyle="--", alpha=0.7)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(facecolor="#FFFFFF", edgecolor="#CBD5E1", labelcolor="#1E293B", fontsize=8.5, loc="lower right")
    for bars in (h1, h2):
        for bar in bars:
            w = bar.get_width()
            ax.annotate(f"{int(w)}", xy=(w, bar.get_y() + bar.get_height() / 2), xytext=(4, 0),
                        textcoords="offset points", ha="left", va="center", color="#1E293B", fontsize=9, fontweight="bold")
    plt.tight_layout()
    plt.savefig(creep_path, dpi=200, facecolor="#FFFFFF")
    plt.close(fig)

    # 3. Benchmark Chart (Light Theme)
    bm_path = assets_dir / "benchmark_light.png"
    s_m = bm["static_rbac"]
    a_m = bm["ai_rbac"]
    metrics = ["Insider Threat\nDetection", "Overall\nRecall", "Precision", "F1-Score", "False Positive\nRate (FPR)"]
    static_vals = [s_m["insider_recall"] * 100, s_m["recall"] * 100, s_m["precision"] * 100, s_m["f1"] * 100, s_m["fpr"] * 100]
    ai_vals = [a_m["insider_recall"] * 100, a_m["recall"] * 100, a_m["precision"] * 100, a_m["f1"] * 100, a_m["fpr"] * 100]

    x = np.arange(len(metrics))
    width = 0.36
    fig2, ax2 = plt.subplots(figsize=(7.2, 4.2), dpi=200)
    fig2.patch.set_facecolor("#FFFFFF")
    ax2.set_facecolor("#F8FAFC")
    b1 = ax2.bar(x - width / 2, static_vals, width, label="Static RBAC", color="#64748B")
    b2 = ax2.bar(x + width / 2, ai_vals, width, label="AI-Powered RBAC", color="#0F3D6E")
    ax2.set_ylabel("Phần trăm (%)", color="#1E293B", fontsize=10)
    ax2.set_title("So sánh Hiệu năng Bảo mật (300 Benchmark Requests)", color="#0F3D6E", fontsize=11.5, fontweight="bold", pad=10)
    ax2.set_xticks(x)
    ax2.set_xticklabels(metrics, color="#1E293B", fontsize=9)
    ax2.tick_params(axis="y", colors="#334155")
    ax2.set_ylim(0, 118)
    ax2.grid(axis="y", color="#CBD5E1", linestyle="--", alpha=0.7)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(facecolor="#FFFFFF", edgecolor="#CBD5E1", labelcolor="#1E293B", fontsize=9)
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax2.annotate(f"{h:.1f}%", xy=(bar.get_x() + bar.get_width() / 2, h), xytext=(0, 3),
                         textcoords="offset points", ha="center", va="bottom", color="#1E293B", fontsize=8, fontweight="bold")
    plt.tight_layout()
    plt.savefig(bm_path, dpi=200, facecolor="#FFFFFF")
    plt.close(fig2)

    return arch_path, creep_path, bm_path, bm, findings


def _set_bg(slide, color: RGBColor = WHITE) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_textbox(
    slide, left: float, top: float, width: float, height: float, text: str,
    font_size: int = 14, color: RGBColor = TEXT_DARK, bold: bool = False, align: PP_ALIGN = PP_ALIGN.LEFT,
) -> None:
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = FONT_NAME
    r.font.size = Pt(font_size)
    r.font.color.rgb = color
    r.font.bold = bold


def _add_card(
    slide, left: float, top: float, width: float, height: float,
    title: str = "", bullets: list[str] | None = None,
    title_color: RGBColor = NAVY, bg_color: RGBColor = SOFT_BG,
    border_color: RGBColor = BORDER_CLR, body_size: int = 13.5,
) -> None:
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.adjustments[0] = 0.04
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg_color
    shape.line.color.rgb = border_color
    shape.line.width = Pt(1.2)

    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = Inches(0.16)
    tf.margin_right = Inches(0.16)
    tf.margin_top = Inches(0.13)
    tf.margin_bottom = Inches(0.10)

    first = True
    if title:
        p = tf.paragraphs[0]
        p.space_after = Pt(6)
        r = p.add_run()
        r.text = title
        r.font.name = FONT_NAME
        r.font.size = Pt(15.5)
        r.font.bold = True
        r.font.color.rgb = title_color
        first = False

    if bullets:
        for item in bullets:
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            p.space_after = Pt(5)
            r = p.add_run()
            r.text = f"• {item}" if not item.startswith(("1.", "2.", "3.", "4.", "5.", "🟢", "🟡", "🔴", "→")) else item
            r.font.name = FONT_NAME
            r.font.size = Pt(body_size)
            r.font.color.rgb = TEXT_DARK


def _add_header_footer(slide, slide_num: int, total: int, title: str, subtitle: str, speaker: str) -> None:
    _set_bg(slide, WHITE)
    # Top HUST Crimson bar
    top_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = HUST_RED
    top_bar.line.fill.background()

    # Left vertical crimson accent
    accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(0.28), Inches(0.08), Inches(0.62))
    accent.fill.solid()
    accent.fill.fore_color.rgb = HUST_RED
    accent.line.fill.background()

    _add_textbox(slide, 0.72, 0.24, 9.1, 0.40, title, font_size=22, color=NAVY, bold=True)
    _add_textbox(slide, 0.72, 0.64, 9.1, 0.28, subtitle, font_size=12, color=TEXT_MUTED)

    # Speaker badge
    badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(9.95), Inches(0.30), Inches(2.85), Inches(0.42))
    badge.adjustments[0] = 0.25
    badge.fill.solid()
    badge.fill.fore_color.rgb = RGBColor(0xFE, 0xF2, 0xF2)
    badge.line.color.rgb = HUST_RED
    badge.line.width = Pt(1.0)
    tf = badge.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = speaker
    r.font.name = FONT_NAME
    r.font.size = Pt(11.5)
    r.font.bold = True
    r.font.color.rgb = HUST_RED

    # Footer separator line
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(7.02), Inches(12.23), Inches(0.015))
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER_CLR
    line.line.fill.background()

    _add_textbox(
        slide, 0.55, 7.08, 9.8, 0.28,
        "ĐẠI HỌC BÁCH KHOA HÀ NỘI — Trường CNTT&TT | IT6012 - Giải Pháp An Ninh Mạng Cho Doanh Nghiệp (Giữa kì)",
        font_size=10, color=TEXT_MUTED,
    )
    _add_textbox(slide, 11.4, 7.08, 1.38, 0.28, f"Trang {slide_num} / {total}", font_size=10, color=NAVY, bold=True, align=PP_ALIGN.RIGHT)


def _add_table(
    slide, left: float, top: float, width: float, height: float,
    headers: list[str], rows: list[list[str]], col_widths: list[float] | None = None, font_size: int = 12,
) -> None:
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    table = shape.table
    if col_widths:
        for i, w in enumerate(col_widths):
            table.columns[i].width = Inches(w)

    for j, h in enumerate(headers):
        cell = table.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = h
        r.font.name = FONT_NAME
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = WHITE

    for i, row in enumerate(rows, start=1):
        bg = WHITE if i % 2 == 1 else SOFT_BG
        for j, val in enumerate(row):
            cell = table.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = val
            r.font.name = FONT_NAME
            r.font.size = Pt(font_size)
            r.font.color.rgb = TEXT_DARK
            r.font.bold = (j == 0)


def _set_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


def build_hust_midterm_slides(output_path: Path, assets_dir: Path) -> None:
    arch_path, creep_path, bm_path, bm, findings = generate_hust_assets(assets_dir)
    s_m = bm["static_rbac"]
    a_m = bm["ai_rbac"]

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    total = 12

    # =========================================================================
    # SLIDE 1: HUST POSTGRADUATE COVER SLIDE
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    _set_bg(s1, WHITE)
    top_band = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.18))
    top_band.fill.solid()
    top_band.fill.fore_color.rgb = HUST_RED
    top_band.line.fill.background()

    _add_textbox(s1, 0.75, 0.42, 11.8, 0.35, "ĐẠI HỌC BÁCH KHOA HÀ NỘI — TRƯỜNG CÔNG NGHỆ THÔNG TIN VÀ TRUYỀN THÔNG",
                 font_size=14, color=HUST_RED, bold=True, align=PP_ALIGN.CENTER)
    _add_textbox(s1, 0.75, 0.80, 11.8, 0.35, "BÁO CÁO TIẾN ĐỘ GIỮA KÌ — BẬC SAU ĐẠI HỌC",
                 font_size=13, color=NAVY, bold=True, align=PP_ALIGN.CENTER)

    _add_textbox(s1, 0.75, 1.32, 11.8, 0.38, "Học phần: IT6012 - Giải Pháp An Ninh Mạng Cho Doanh Nghiệp",
                 font_size=15, color=BLUE, bold=True, align=PP_ALIGN.CENTER)
    _add_textbox(s1, 0.75, 1.82, 11.8, 1.15,
                 "Phân tích & Hiện thực hóa Mô hình AI-Powered RBAC\ntrong Kiến trúc Zero Trust Doanh nghiệp",
                 font_size=29, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
    _add_textbox(s1, 0.75, 3.05, 11.8, 0.45,
                 "(Dựa trên bài báo: AI-Powered RBAC: Automating Policy Enforcement in Enterprise Environments — JACS, 02/2025)",
                 font_size=12.5, color=TEXT_MUTED, align=PP_ALIGN.CENTER)

    _add_table(
        s1, 1.0, 3.72, 11.33, 2.35,
        headers=["Họ và tên Học viên", "Mã học viên", "Email HUST", "Phụ trách chính (Giữa kì)"],
        rows=[
            ["Trần Minh Quang", "20261269M", "Quang.TM261269M@sis.hust.edu.vn", "Frontend React, Docker/Colab, Phản biện & Báo cáo"],
            ["Nguyễn Khánh Linh", "20261272M", "linh.nk261272M@sis.hust.edu.vn", "AI-RBAC FastAPI PDP, IsolationForest UEBA & Benchmark"],
            ["Tăng Trí Dũng", "20261277M", "Dung.TT261277M@sis.hust.edu.vn", "Kiến trúc Zero Trust, Spring Boot PEP, HMAC & PostgreSQL 16"],
        ],
        col_widths=[2.45, 1.45, 3.15, 4.28],
        font_size=12,
    )

    _add_textbox(s1, 1.0, 6.28, 11.33, 0.35,
                 "Giảng viên hướng dẫn: ....................................................................................          Hà Nội, tháng 12 năm 2026",
                 font_size=13, color=TEXT_DARK, align=PP_ALIGN.CENTER)
    _set_notes(
        s1,
        "[Trần Minh Quang - 0:40] Kính chào Thầy/Cô và các anh chị học viên lớp IT6012. Nhóm 3 học viên (Trần Minh Quang, Nguyễn Khánh Linh, Tăng Trí Dũng) "
        "xin trình bày báo cáo tiến độ giữa kì đề tài: Phân tích và hiện thực hóa mô hình AI-Powered RBAC trong kiến trúc Zero Trust doanh nghiệp.",
    )

    # =========================================================================
    # SLIDE 2: PROBLEM STATEMENT
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    _add_header_footer(s2, 2, total, "Đặt vấn đề: Hạn chế của RBAC Tĩnh trong Doanh nghiệp",
                       "Lý do cần chuyển dịch từ phân quyền tĩnh sang kiểm soát thích ứng", "[Trần Minh Quang]")
    _add_card(
        s2, 0.55, 1.25, 5.95, 2.65,
        title="1. Bùng nổ Vai trò & Sai cấu hình Thủ công",
        bullets=[
            "Hạ tầng Cloud với hàng nghìn nhân sự, ứng dụng phân tán khiến quản trị RBAC thủ công dễ sai sót.",
            "RBAC tĩnh mù ngữ cảnh (Context-blind): chỉ kiểm tra 'Ai có quyền gì?', bỏ qua thời gian, thiết bị, IP.",
        ],
        title_color=HUST_RED, body_size=13.5,
    )
    _add_card(
        s2, 0.55, 4.10, 5.95, 2.65,
        title="2. Hiểm họa Privilege Creep (Tích tụ Đặc quyền)",
        bullets=[
            "Nhân sự luân chuyển phòng ban/dự án nhưng quyền cũ không được thu hồi kịp thời.",
            "Vi phạm nguyên tắc Least Privilege và làm phình bề mặt tấn công (Attack Surface).",
        ],
        title_color=AMBER, body_size=13.5,
    )
    _add_card(
        s2, 6.75, 1.25, 6.0, 5.5,
        title="Lỗ hổng Điển hình của Static RBAC",
        bullets=[
            "Tình huống tấn công: Tài khoản Financial_Analyst hợp lệ bị chiếm đoạt, truy cập lúc 03:00 sáng từ thiết bị lạ, IP rủi ro cao và export 800 bản ghi giao dịch khách hàng.",
            "Static RBAC kiểm tra bảng phân quyền → Đúng Role → Trả về ALLOW!",
            "Thiếu lớp giám sát hành vi (UEBA) và thiếu cơ chế tự động thu hồi quyền dư thừa.",
            "Khó đáp ứng yêu cầu kiểm toán liên tục của HIPAA, GDPR, SOX, PCI-DSS, SOC 2.",
        ],
        title_color=NAVY, bg_color=CARD_BG, body_size=14,
    )
    _set_notes(
        s2,
        "[Trần Minh Quang - 0:50] RBAC truyền thống không đủ để đối phó với môi trường Cloud hiện đại do hai vấn đề lớn: quản trị thủ công gây Privilege Creep, "
        "và sự mù ngữ cảnh khiến hệ thống cho phép tài khoản bị chiếm đoạt xuất dữ liệu nhạy cảm nếu đúng Role.",
    )

    # =========================================================================
    # SLIDE 3: PAPER REVIEW & CRITICAL ANALYSIS
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    _add_header_footer(s3, 3, total, "Tổng quan Bài báo Gốc & Phản biện Khoa học",
                       "Muppalaneni et al. (JACS, 02/2025) — Đóng góp và khoảng trống nghiên cứu", "[Trần Minh Quang]")
    _add_card(
        s3, 0.55, 1.25, 5.95, 5.5,
        title="Khung 3 Pha từ Bài báo Gốc",
        bullets=[
            "Pha 1 — Role Definition & Policy Alignment: Phân tích lịch sử để gợi ý vai trò và đồng bộ chuẩn tuân thủ (GDPR, HIPAA, SOX, PCI-DSS).",
            "Pha 2 — AI-Driven Policy Enforcement: Giám sát thời gian thực, chặn vi phạm và sinh Automated Audit Trails.",
            "Pha 3 — ML Continuous Improvement: Chu trình 6 bước phát hiện bất thường, nhận diện Privilege Creep và tối ưu chính sách.",
            "Đóng góp: Định hướng đúng sự hội tụ giữa AI-RBAC, IAM và Zero Trust.",
        ],
        title_color=TEAL, body_size=13.5,
    )
    _add_card(
        s3, 6.75, 1.25, 6.0, 5.5,
        title="3 Khoảng trống Nhóm Phản biện & Khắc phục",
        bullets=[
            "1. Thiếu thuật toán & kiến trúc cụ thể: Bài gốc chỉ nêu chung 'AI/ML' → Nhóm cụ thể hóa bằng Isolation Forest UEBA + Peer-Group Baseline + PEP/PDP.",
            "2. Không có thực nghiệm & dữ liệu: Là survey paper, chưa có chỉ số FPR/Recall → Nhóm tự xây dựng hệ thống thật + Benchmark 300 truy vấn.",
            "3. Chất lượng trích dẫn chưa đồng đều: Một số nguồn lạc chủ đề (ref [7] về CNN giao thông, ref [14–15] về tuyển dụng HR) → Nhóm chuẩn hóa lại theo NIST RBAC & NIST SP 800-207.",
        ],
        title_color=HUST_RED, bg_color=CARD_BG, body_size=13.5,
    )
    _set_notes(
        s3,
        "[Trần Minh Quang - 0:55] Ở bậc Sau đại học, nhóm không chỉ tóm tắt bài báo 3 pha mà đã phản biện 3 khoảng trống cốt lõi: "
        "thiếu thuật toán, thiếu thực nghiệm và có trích dẫn lệch chủ đề. Từ đó nhóm đề xuất kiến trúc kỹ thuật hoàn chỉnh như anh Dũng sẽ trình bày.",
    )

    # =========================================================================
    # SLIDE 4: PROPOSED ZERO-TRUST MICROSERVICE ARCHITECTURE
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    _add_header_footer(s4, 4, total, "Kiến trúc Microservice Zero Trust Đề xuất",
                       "Ánh xạ chuẩn NIST SP 800-207 (PEP ↔ PDP) với PostgreSQL 16 thực tế", "[Tăng Trí Dũng]")
    s4.shapes.add_picture(str(arch_path), Inches(0.55), Inches(1.20), width=Inches(12.2))
    _set_notes(
        s4,
        "[Tăng Trí Dũng - 1:05] Tôi là Tăng Trí Dũng. Thay vì chạy mô phỏng đơn lẻ, nhóm đã hiện thực hóa thành kiến trúc Microservice 3 thành phần dùng PostgreSQL 16 thật: "
        "Frontend React gọi Spring Boot Backend (đóng vai trò PEP); Spring Boot gọi FastAPI AI-RBAC (PDP) qua REST để kiểm tra từng hành động. "
        "Ngược lại, khi AI phát hiện Privilege Creep, AI Service gọi ngược API nội bộ của Spring Boot để thu hồi quyền trực tiếp trong PostgreSQL.",
    )

    # =========================================================================
    # SLIDE 5: BACKEND SPRING PEP & SECURITY DESIGN
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    _add_header_footer(s5, 5, total, "Thiết kế Backend Spring Boot PEP & Cơ chế Bảo mật",
                       "backend-spring (Java 21 + Spring Boot 3.4 + Flyway + PostgreSQL 16)", "[Tăng Trí Dũng]")
    _add_card(
        s5, 0.55, 1.25, 6.0, 5.5,
        title="Chiều 1: PEP Cưỡng chế Quyền & Database Thực tế",
        bullets=[
            "PostgreSQL 16 + Flyway (V1, V2): Quản lý 7 bảng thật (users, user_permissions, patient_records, client_transactions, employee_hr_records, access_audit_logs, revocation_events).",
            "Spring AOP PEP (@AiRbacProtected): Chặn mọi API nghiệp vụ HIPAA / SOX / PCI-DSS / GDPR trước khi thực thi.",
            "Áp dụng Fail-Closed cho tài nguyên nhạy cảm cao khi AI Service timeout (1.5s) và Static Fallback cho tài nguyên ít nhạy cảm.",
            "Cưỡng chế trả về HTTP 200 (ALLOW), HTTP 428 (STEP-UP MFA) hoặc HTTP 403 (DENY) kèm lưu vết kiểm toán.",
        ],
        title_color=NAVY, body_size=13.5,
    )
    _add_card(
        s5, 6.8, 1.25, 5.95, 5.5,
        title="Chiều 2: Bảo mật API Thu hồi Quyền (AI → Backend)",
        bullets=[
            "Xác thực Service-to-Service bằng HMAC-SHA256 trên `/api/internal/**`: kiểm tra `X-Service-Id`, `X-Timestamp` (cửa sổ ±60s chống Replay) và `X-Signature` (so sánh hằng thời gian chống Timing Attack).",
            "Khi nhận `POST /api/internal/permissions/revoke`: đặt `active = false` trên PostgreSQL, lưu bảng `revocation_events`.",
            "Vô hiệu hóa JWT ngay lập tức: tăng `users.token_version += 1`; mọi JWT cũ có `ver` lỗi thời bị chặn `401 TOKEN_INVALIDATED_BY_REVOCATION`.",
        ],
        title_color=HUST_RED, bg_color=CARD_BG, body_size=13.5,
    )
    _set_notes(
        s5,
        "[Tăng Trí Dũng - 1:05] Về mặt bảo mật hệ thống phân tán, điểm quan trọng nhất là bảo vệ API thu hồi quyền nội bộ bằng HMAC-SHA256 kèm cửa sổ chống Replay ±60 giây. "
        "Đồng thời, khi AI thu hồi quyền trong PostgreSQL, `token_version` được tăng lên để vô hiệu hóa ngay các JWT cũ còn hạn.",
    )

    # =========================================================================
    # SLIDE 6: AI-RBAC PDP ENGINE DESIGN
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    _add_header_footer(s6, 6, total, "Thiết kế Dịch vụ AI-RBAC PDP (UEBA & Risk Scoring)",
                       "ai-rbac-service (Python FastAPI + scikit-learn Isolation Forest + XAI)", "[Nguyễn Khánh Linh]")
    _add_card(
        s6, 0.55, 1.25, 6.15, 3.25,
        title="Isolation Forest UEBA (9 Đặc trưng Hành vi)",
        bullets=[
            "Chọn Isolation Forest (150 cây, unsupervised) vì log thực tế doanh nghiệp rất ít nhãn tấn công và cần độ trễ suy luận vài ms.",
            "9 đặc trưng: hour_sin, hour_cos, is_off_hours, is_weekend, device_trusted, ip_risk_score, resource_sensitivity, action_severity, log1p(records).",
            "Chuẩn hóa điểm bất thường về [0, 1] theo phân vị P10–P99 trên 1.800 logs 30 ngày.",
        ],
        title_color=TEAL, body_size=13,
    )
    _add_card(
        s6, 0.55, 4.70, 6.15, 2.05,
        title="Công thức Kết hợp & Explainable AI (XAI)",
        bullets=[
            "Risk = min(1.0, 0.35 × ML_Score + 0.70 × Contextual_Risk).",
            "Kiểm tra RBAC/SoD cứng trước; xuất từng lý do XAI phục vụ kiểm toán.",
        ],
        title_color=NAVY, body_size=13,
    )
    _add_card(
        s6, 6.95, 1.25, 5.8, 5.5,
        title="3 Ngưỡng Phản ứng Phân tầng",
        bullets=[
            "🟢 ALLOW (Risk < 0.40): Khớp hồ sơ bình thường và thiết bị tin cậy.",
            "🟡 STEP-UP MFA (0.40 ≤ Risk < 0.70): Rủi ro trung bình (vd: bác sĩ trực tối qua Wi-Fi ngoài chưa MFA) → Mở Modal OTP 428 thay vì khóa cứng.",
            "🔴 AUTO-BLOCK & ALERT (Risk ≥ 0.70): Rủi ro cao (03:00 sáng, thiết bị lạ, IP rủi ro cao, export hàng loạt) → Trả 403 & cảnh báo SOC.",
        ],
        title_color=HUST_RED, bg_color=CARD_BG, body_size=14,
    )
    _set_notes(
        s6,
        "[Nguyễn Khánh Linh - 1:00] Tôi là Nguyễn Khánh Linh. Dịch vụ PDP dùng Isolation Forest huấn luyện trên 1.800 logs bình thường với 9 đặc trưng, "
        "kết hợp trọng số ngữ cảnh Zero Trust để phân loại thành 3 mức phản ứng Allow, Step-up MFA và Auto-Block kèm giải thích XAI.",
    )

    # =========================================================================
    # SLIDE 7: PRIVILEGE CREEP & HMAC AUTO-REVOKE
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    _add_header_footer(s7, 7, total, "Phát hiện & Tự động Thu hồi Privilege Creep",
                       "Đối chiếu lịch sử sử dụng 30 ngày với Peer-Group Baseline trên PostgreSQL", "[Nguyễn Khánh Linh]")
    s7.shapes.add_picture(str(creep_path), Inches(0.55), Inches(1.30), width=Inches(6.9))

    creep_bullets = [
        f"AI Service kéo snapshot PostgreSQL qua HMAC và phát hiện {len(findings)}/18 ca dư thừa quyền:",
    ]
    for f in findings:
        creep_bullets.append(f"{f.user_id} ({f.role}): Cấp {f.assigned_count}, dùng {f.used_count} → Dư {f.excess_ratio*100:.0f}%")
    creep_bullets.append("Sau khi AI gọi POST /api/internal/permissions/revoke → Tuân thủ Least Privilege đạt 100%, lưu vết revocation_events.")

    _add_card(s7, 7.65, 1.30, 5.1, 5.35, title="Kết quả Trên Dữ liệu PostgreSQL", bullets=creep_bullets, title_color=TEAL, body_size=13.5)
    _set_notes(
        s7,
        "[Nguyễn Khánh Linh - 0:50] Mô-đun PrivilegeCreepAnalyzer đối chiếu quyền đang cấp trong PostgreSQL với log thực tế 30 ngày và chuẩn nhóm đồng cấp. "
        "Hệ thống phát hiện 3 tài khoản chuyển bộ phận còn quyền dư thừa và tự động gọi API thu hồi về 0%.",
    )

    # =========================================================================
    # SLIDE 8: LIVE DEMO / E2E VERIFICATION FLOW
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    _add_header_footer(s8, 8, total, "Kịch bản Kiểm chứng & Live Demo Tích hợp 2 Chiều",
                       "Kết quả chạy thực tế trên Spring Boot (:8080) ↔ PostgreSQL (:5432) ↔ FastAPI (:8000)", "[Tăng Trí Dũng & Nguyễn Khánh Linh]")
    _add_table(
        s8, 0.55, 1.35, 12.23, 4.35,
        headers=["Kịch bản Demo / Kiểm thử", "Ngữ cảnh đầu vào", "Static RBAC", "Phản ứng Thực tế (Spring PEP + AI)", "Trạng thái DB PostgreSQL"],
        rows=[
            ["1. Truy cập hợp lệ", "analyst1 đọc giao dịch, 10:00, thiết bị tin cậy", "ALLOW", "HTTP 200 OK (Risk ~0.03)", "Trả 6 giao dịch + Lưu Audit Log"],
            ["2. Insider Threat 03:00 AM", "analyst1 (đúng Role!), 03:00, thiết bị lạ, IP Nga 0.92, export 800", "ALLOW (Bỏ sót!)", "HTTP 403 DENY_AND_ALERT (Risk 0.94)", "Chặn export + Ghi Audit Log"],
            ["3. Step-up MFA", "doctor1 trực tối 21:30, Cafe Wi-Fi (0.45), chưa MFA", "ALLOW", "HTTP 428 STEP_UP_MFA → OTP 123456 → 200 OK", "Nâng cấp JWT mfa=true + Ghi Log"],
            ["4. AI Auto-Revoke Callback", "hr1, nurse2, intern1 còn quyền cũ không dùng 30 ngày", "Không phát hiện", "AI ký HMAC → POST /revoke → HTTP 200 (100% LP)", "active=false, ver++, JWT cũ → 401"],
        ],
        col_widths=[2.1, 3.2, 1.35, 2.95, 2.63],
        font_size=11.5,
    )
    _add_card(
        s8, 0.55, 5.90, 12.23, 0.95,
        title="Khởi chạy Website Fullstack (Docker Compose hoặc Local)",
        bullets=["docker compose up --build   (hoặc chạy 3 terminal: FastAPI :8000, Spring Boot :8080, React :5173 + PostgreSQL 16)"],
        title_color=NAVY, bg_color=CARD_BG, body_size=13,
    )
    _set_notes(
        s8,
        "[Tăng Trí Dũng & Nguyễn Khánh Linh - 1:15] Bảng này tóm tắt 4 luồng kiểm chứng đã chạy thông suốt giữa React, Spring Boot, PostgreSQL 16 và FastAPI. "
        "(Nếu giảng viên cho phép demo trực tiếp, nhóm sẽ bấm chạy nhanh Kịch bản 2, 3 và nút Auto-Revoke trên http://localhost:5173).",
    )

    # =========================================================================
    # SLIDE 9: AUTOMATED TESTS & BENCHMARK
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    _add_header_footer(s9, 9, total, "Kết quả Kiểm thử Tự động & Benchmark Bước đầu",
                       "Tổng hợp kết quả kiểm thử đơn vị, tích hợp và đánh giá trên 300 truy vấn", "[Nguyễn Khánh Linh]")
    s9.shapes.add_picture(str(bm_path), Inches(0.55), Inches(1.28), width=Inches(7.1))
    _add_card(
        s9, 7.85, 1.28, 4.9, 5.4,
        title="Số liệu Thực nghiệm Đạt được",
        bullets=[
            "Kiểm thử phần mềm: 12/12 Python tests PASS (pytest) + 4/4 Spring Boot Integration Tests PASS trên PostgreSQL 16 + Frontend Vite build 0 lỗi.",
            f"Benchmark 300 truy vấn: Static RBAC bỏ sót 100% Insider Threat (0/{s_m['insider_total']}), AI-RBAC phát hiện {a_m['insider_caught']}/{a_m['insider_total']} (F1 = {a_m['f1']*100:.1f}%).",
            "Đánh giá trung thực (Giữa kì): Kết quả FPR = 0% đạt được trên tập mô phỏng sạch có khoảng cách rõ; giai đoạn Cuối kì sẽ bổ sung nhiễu tăng ca để đo đánh đổi FPR–Recall thực tế.",
        ],
        title_color=NAVY, body_size=13,
    )
    _set_notes(
        s9,
        "[Nguyễn Khánh Linh - 0:55] Toàn bộ mã nguồn đã vượt qua 12/12 bài test Python và 4/4 bài test tích hợp Spring Boot với PostgreSQL 16. "
        "Trên benchmark 300 truy vấn, AI-RBAC khắc phục hoàn toàn điểm mù tấn công nội bộ của Static RBAC; nhóm cũng thẳng thắn nhìn nhận cần thử nghiệm thêm dữ liệu có nhiễu ở cuối kì.",
    )

    # =========================================================================
    # SLIDE 10: REPO STRUCTURE & TEAM PROGRESS
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    _add_header_footer(s10, 10, total, "Hiện trạng Sản phẩm & Phân công Đóng góp Giữa kì",
                       "Tổ chức Monorepo theo từng cấu phần trên GitHub & Google Colab", "[Trần Minh Quang]")
    _add_table(
        s10, 0.55, 1.30, 12.23, 3.6,
        headers=["Học viên (Mã HV)", "Cấu phần Phụ trách", "Sản phẩm Đã hoàn thành (Giữa kì)", "Tiến độ"],
        rows=[
            ["Tăng Trí Dũng (20261277M)", "backend-spring/ + PostgreSQL 16", "Kiến trúc Zero Trust PEP, JWT token_version, HMAC-SHA256, Flyway V1/V2, 4 Integration Tests", "100% Khung lõi"],
            ["Nguyễn Khánh Linh (20261272M)", "ai-rbac-service/ + ML Engine", "FastAPI PDP, IsolationForest UEBA, XAI, Privilege Creep & HMAC Callback, 12 Pytest", "100% Khung lõi"],
            ["Trần Minh Quang (20261269M)", "frontend-web/ + colab-poc/ + Docs", "React Portal + MFA Modal, Docker Compose, Phản biện bài gốc, Báo cáo & Slide HUST", "100% Giai đoạn GK"],
        ],
        col_widths=[2.75, 2.55, 5.48, 1.45],
        font_size=12,
    )
    _add_card(
        s10, 0.55, 5.15, 12.23, 1.60,
        title="Lưu trữ & Triển khai Công khai cho Nhóm",
        bullets=[
            "GitHub Monorepo (6 thư mục cấu phần: backend-spring/, ai-rbac-service/, frontend-web/, colab-poc/, slides/, docs/): https://github.com/dungtangtri/AI-POW",
            "Google Colab Online Demo (1-click cho thành viên không cần cài đặt): colab-poc/AI_RBAC_Colab_Demo.ipynb",
        ],
        title_color=TEAL, bg_color=CARD_BG, body_size=13,
    )
    _set_notes(
        s10,
        "[Trần Minh Quang - 0:50] Tính đến buổi giữa kì, cả 3 học viên đã hoàn thành 100% khung lõi của 6 cấu phần và đồng bộ sạch trên GitHub lẫn Google Colab.",
    )

    # =========================================================================
    # SLIDE 11: LIMITATIONS & FINAL-TERM ROADMAP
    # =========================================================================
    s11 = prs.slides.add_slide(blank)
    _add_header_footer(s11, 11, total, "Hạn chế Hiện tại & Kế hoạch Hoàn thiện Cuối kì",
                       "Tự đánh giá khách quan và lộ trình nâng cấp học thuật cho giai đoạn 2", "[Trần Minh Quang]")
    _add_card(
        s11, 0.55, 1.28, 5.8, 5.4,
        title="4 Hạn chế Cần Khắc phục sau Giữa kì",
        bullets=[
            "1. Dữ liệu đánh giá còn sạch: Chưa có trường hợp nhân viên tăng ca/công tác hợp pháp để đo tỷ lệ FPR thực tế.",
            "2. Mới dùng 1 thuật toán ML: Chỉ đánh giá Isolation Forest, chưa có bảng so sánh định lượng với One-Class SVM hay LOF.",
            "3. Chưa đo tải hiệu năng (Latency/Throughput): Chưa kiểm thử độ trễ cuộc gọi PEP → PDP khi đồng thời nhiều người dùng.",
            "4. Chưa hoàn thiện sâu phần đối chiếu 2 Case Study thực tế & sản phẩm IAM thương mại.",
        ],
        title_color=HUST_RED, body_size=13.5,
    )
    _add_card(
        s11, 6.60, 1.28, 6.15, 5.4,
        title="Kế hoạch Hoàn thiện Cuối kì (Tuần sau Giữa kì → Bảo vệ)",
        bullets=[
            "Mở rộng Benchmark có nhiễu (Noisy Enterprise Traffic): Đo ROC/AUC, Precision–Recall và tinh chỉnh ngưỡng Step-up MFA.",
            "Thử nghiệm & so sánh đa mô hình: Isolation Forest vs One-Class SVM vs Local Outlier Factor (LOF).",
            "Kiểm thử tải (Locust/k6) đo độ trễ PEP ↔ PDP và khả năng chịu lỗi Fail-Closed.",
            "Hoàn thiện Báo cáo Cuối kì phân tích sâu Case Study Y tế (HIPAA) / Tài chính (SOX/PCI-DSS) và đối chiếu Entra ID PIM, AWS IAM Access Analyzer, Okta, OPA.",
        ],
        title_color=NAVY, bg_color=CARD_BG, body_size=13.5,
    )
    _set_notes(
        s11,
        "[Trần Minh Quang - 0:50] Nhóm tự nhận diện 4 hạn chế của bản giữa kì và lên kế hoạch 4 hạng mục nâng cấp rõ ràng cho cuối kì, "
        "trọng tâm là benchmark có nhiễu, so sánh đa mô hình UEBA và kiểm thử tải độ trễ.",
    )

    # =========================================================================
    # SLIDE 12: CONCLUSION, REFERENCES & Q&A
    # =========================================================================
    s12 = prs.slides.add_slide(blank)
    _add_header_footer(s12, 12, total, "Kết luận Giữa kì, Tài liệu Tham khảo & Q&A",
                       "Tổng kết đóng góp và sẵn sàng tiếp thu ý kiến góp ý của Giảng viên", "[Cả nhóm]")
    _add_card(
        s12, 0.55, 1.28, 5.75, 4.1,
        title="Kết luận Giữa kì",
        bullets=[
            "Đã phản biện có cơ sở khoa học bài báo Muppalaneni et al. (2025) và chuẩn hóa theo NIST RBAC + NIST SP 800-207.",
            "Đã xây dựng và kiểm chứng thông suốt hệ thống Website Microservice thực tế (Spring Boot + PostgreSQL 16 + FastAPI + React) với cơ chế bảo mật 2 chiều HMAC-SHA256 & JWT token_version.",
            "Đảm bảo đúng tiến độ cho mục tiêu hoàn thiện nghiên cứu cuối kì.",
        ],
        title_color=TEAL, body_size=13.5,
    )
    _add_card(
        s12, 6.55, 1.28, 6.2, 4.1,
        title="Tài liệu Tham khảo Chính (Chuẩn IEEE)",
        bullets=[
            "[1] R. Muppalaneni et al., 'AI-Powered RBAC: Automating Policy Enforcement in Enterprise Environments,' JACS, vol. 5, no. 2, Feb. 2025.",
            "[2] D. F. Ferraiolo et al., 'Proposed NIST Standard for RBAC,' ACM TISSEC, vol. 4, no. 3, 2001.",
            "[3] S. Rose et al., 'Zero Trust Architecture,' NIST SP 800-207, Aug. 2020.",
            "[4] F. T. Liu, K. M. Ting, and Z.-H. Zhou, 'Isolation Forest,' IEEE ICDM, 2008.",
            "[5] M. Mehmood et al., 'Privilege Escalation Attack Detection and Mitigation in Cloud Using ML,' IEEE Access, 2023.",
        ],
        title_color=NAVY, bg_color=CARD_BG, body_size=11.5,
    )
    _add_card(
        s12, 0.55, 5.58, 12.2, 1.15,
        title="Trân trọng cảm ơn Thầy/Cô và các Anh/Chị đã lắng nghe!",
        bullets=["Nhóm 3 học viên (Trần Minh Quang, Nguyễn Khánh Linh, Tăng Trí Dũng) xin lắng nghe nhận xét và câu hỏi phản biện (Q&A)."],
        title_color=HUST_RED, bg_color=RGBColor(0xFE, 0xF2, 0xF2), body_size=14,
    )
    _set_notes(
        s12,
        "[Cả nhóm - 0:30] Xin trân trọng cảm ơn Thầy/Cô đã lắng nghe phần báo cáo giữa kì của nhóm. Nhóm rất mong nhận được nhận xét và góp ý của Thầy/Cô để hoàn thiện tốt cho buổi bảo vệ cuối kì.",
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))
    print(f"Generated HUST Midterm Slides: {output_path} ({output_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    out_pptx = here / "HUST_Slide_Giua_Ki_AI_RBAC.pptx"
    assets = here / "assets_hust"
    build_hust_midterm_slides(out_pptx, assets)
