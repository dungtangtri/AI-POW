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
    RoleRecommender,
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
    """Render clean 200-DPI light-theme 2-way Zero-Trust Microservice diagram (Phase 1 & Phase 2)."""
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

    box(0.25, 2.35, 2.45, 2.00, "frontend-web (:5173)", [
        "React 18 + Vite + TS",
        "• Login Persona & JWT",
        "• Zero-Trust Context UI",
        "• Modal MFA (HTTP 428)",
        "• Role Recommend & Sync",
    ], "#0284C7", "#F0F9FF")

    box(4.15, 2.35, 2.85, 2.00, "backend-spring (:8080)", [
        "Java 21 + Spring Boot 3.4",
        "• PEP (@AiRbacProtected)",
        "• JWT + token_version",
        "• HMAC-SHA256 Filter",
        "• Fail-Closed / Audit DB",
    ], "#AA1D2B", "#FEF2F2")

    box(8.70, 2.35, 2.65, 2.00, "ai-rbac-service (:8000)", [
        "Python FastAPI (PDP)",
        "• Pha 1: RandomForest Role",
        "• Pha 2: IsolationForest UEBA",
        "• Zero-Trust Risk + XAI",
        "• HMAC Dynamic Role Sync",
    ], "#047857", "#ECFDF5")

    box(4.15, 0.22, 2.85, 1.48, "PostgreSQL 16 (:5432)", [
        "Flyway Migrations (V1, V2)",
        "• 7 Bảng nghiệp vụ & IAM",
        "• users, user_permissions",
        "• audit_logs, revocations",
    ], "#0F3D6E", "#EFF6FF")

    ax.annotate("", xy=(4.05, 3.35), xytext=(2.80, 3.35), arrowprops=dict(arrowstyle="<->", color="#0284C7", lw=2.0))
    ax.text(3.42, 3.72, "JWT + Context\n(HTTPS / REST)", ha="center", va="center", fontsize=7.8, color="#0F3D6E", fontweight="bold")

    ax.annotate("", xy=(5.57, 1.78), xytext=(5.57, 2.27), arrowprops=dict(arrowstyle="<->", color="#0F3D6E", lw=2.0))
    ax.text(5.78, 2.03, "Spring Data JPA (Quyền & Audit Log)", ha="left", va="center", fontsize=7.8, color="#0F3D6E", fontweight="bold")

    ax.annotate("", xy=(8.60, 3.75), xytext=(7.10, 3.75), arrowprops=dict(arrowstyle="->", color="#AA1D2B", lw=2.2))
    ax.text(7.85, 4.10, "1. POST /evaluate\nALLOW / MFA / DENY", ha="center", va="center", fontsize=7.8, color="#AA1D2B", fontweight="bold")

    ax.annotate("", xy=(7.10, 2.95), xytext=(8.60, 2.95), arrowprops=dict(arrowstyle="->", color="#047857", lw=2.2))
    ax.text(7.85, 2.48, "2. GET snapshot &\nPOST /revoke (HMAC)\n(Dynamic Role Sync)", ha="center", va="center", fontsize=7.4, color="#047857", fontweight="bold")

    ax.annotate(
        "", xy=(10.02, 4.44), xytext=(1.47, 4.44),
        arrowprops=dict(arrowstyle="->", color="#475569", lw=1.5, linestyle="--", connectionstyle="arc3,rad=-0.13"),
    )
    ax.text(5.75, 5.05, "3. Kích hoạt Role Recommendation (Pha 1) / Dynamic Sync (Pha 2) & Benchmark", ha="center", va="center", fontsize=7.8, color="#475569", style="italic",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#FFFFFF", edgecolor="#CBD5E1", lw=0.8))

    ax.text(5.80, 5.45, "Kiến trúc Microservice Zero Trust (Pha 1 Random Forest & Pha 2 Isolation Forest)",
            ha="center", va="center", fontsize=12.0, fontweight="bold", color="#0F3D6E")
    plt.tight_layout()
    plt.savefig(out_path, dpi=200, facecolor="#FFFFFF")
    plt.close(fig)


def generate_hust_assets(assets_dir: Path) -> tuple[Path, Path, Path, dict, RoleRecommender, list]:
    assets_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.family"] = "DejaVu Sans"

    # Remove deprecated Phase 3 chart if present
    old_creep = assets_dir / "privilege_creep_light.png"
    if old_creep.exists():
        old_creep.unlink()

    users = generate_users()
    user_map = {u.user_id: u for u in users}
    hist_logs = generate_historical_logs(users, days=30, seed=42)

    recommender = RoleRecommender(n_estimators=100, random_state=42).fit(users, hist_logs)
    recs = recommender.recommend_all(users, hist_logs)

    detector = UEBAAnomalyDetector(contamination=0.05, random_state=42).fit(hist_logs)
    engine = PolicyEngine(detector)

    bm_reqs, bm_labels = generate_benchmark_dataset(users, seed=42)
    bm = evaluate_benchmark(engine, user_map, bm_reqs, bm_labels)

    # 1. Architecture Diagram
    arch_path = assets_dir / "architecture_light.png"
    _draw_architecture_diagram(arch_path)

    # 2. Phase 1 Role Recommendation & Phase 2 Dynamic Sync Chart
    role_chart_path = assets_dir / "role_recommendation_light.png"
    misaligned = [r for r in recs if not r.role_aligned]
    labels = [f"{r.user_id}\n→ {r.recommended_role} ({r.confidence*100:.0f}%)" for r in misaligned]
    assigned = [r.assigned_count for r in misaligned]
    canonical = [r.canonical_count for r in misaligned]
    y = np.arange(len(labels))

    fig, ax = plt.subplots(figsize=(6.8, 4.0), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")
    h1 = ax.barh(y + 0.18, assigned, 0.34, label="Quyền đang cấp (Trước đồng bộ)", color="#AA1D2B")
    h2 = ax.barh(y - 0.18, canonical, 0.34, label="Chuẩn vai trò Random Forest (Sau Sync)", color="#047857")
    ax.set_xlabel("Số lượng quyền (Permissions)", color="#1E293B", fontsize=10)
    ax.set_title("Pha 1 Random Forest & Pha 2 Đồng bộ Quyền Theo Vai trò", color="#0F3D6E", fontsize=11.0, fontweight="bold", pad=10)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, color="#1E293B", fontsize=9.0)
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
    plt.savefig(role_chart_path, dpi=200, facecolor="#FFFFFF")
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

    return arch_path, role_chart_path, bm_path, bm, recommender, recs


def _set_bg(slide, color: RGBColor = WHITE) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_textbox(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str,
    font_size: int = 15,
    color: RGBColor = TEXT_DARK,
    bold: bool = False,
    align=PP_ALIGN.LEFT,
) -> None:
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT_NAME
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color


def _add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    title: str,
    bullets: list[str],
    title_color: RGBColor = NAVY,
    bg_color: RGBColor = SOFT_BG,
    body_size: float = 13.5,
) -> None:
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.adjustments[0] = 0.04
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg_color
    shape.line.color.rgb = BORDER_CLR
    shape.line.width = Pt(1.0)

    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.18)
    tf.margin_right = Inches(0.16)
    tf.margin_top = Inches(0.14)
    tf.margin_bottom = Inches(0.12)

    p0 = tf.paragraphs[0]
    p0.space_after = Pt(6)
    r0 = p0.add_run()
    r0.text = title
    r0.font.name = FONT_NAME
    r0.font.size = Pt(15)
    r0.font.bold = True
    r0.font.color.rgb = title_color

    for b in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(4)
        rb = p.add_run()
        rb.text = f"• {b}"
        rb.font.name = FONT_NAME
        rb.font.size = Pt(body_size)
        rb.font.color.rgb = TEXT_DARK


def _add_header_footer(slide, slide_num: int, total: int, title: str, subtitle: str, speaker: str) -> None:
    _set_bg(slide, WHITE)
    top_band = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.10))
    top_band.fill.solid()
    top_band.fill.fore_color.rgb = HUST_RED
    top_band.line.fill.background()

    _add_textbox(slide, 0.55, 0.22, 10.6, 0.44, title, font_size=22, color=NAVY, bold=True)
    _add_textbox(slide, 0.55, 0.68, 10.6, 0.30, subtitle, font_size=12, color=TEXT_MUTED)
    _add_textbox(slide, 10.7, 0.24, 2.1, 0.35, speaker, font_size=11.5, color=HUST_RED, bold=True, align=PP_ALIGN.RIGHT)

    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(1.04), Inches(12.23), Inches(0.02))
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER_CLR
    line.line.fill.background()

    foot_line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(7.04), Inches(12.23), Inches(0.015))
    foot_line.fill.solid()
    foot_line.fill.fore_color.rgb = BORDER_CLR
    foot_line.line.fill.background()

    _add_textbox(
        slide,
        0.55,
        7.09,
        9.5,
        0.30,
        "ĐHBK Hà Nội — Trường CNTT&TT | IT6012 - Giải Pháp An Ninh Mạng Cho Doanh Nghiệp",
        font_size=10.5,
        color=TEXT_MUTED,
    )
    _add_textbox(
        slide,
        11.2,
        7.09,
        1.58,
        0.30,
        f"Trang {slide_num} / {total}",
        font_size=10.5,
        color=NAVY,
        bold=True,
        align=PP_ALIGN.RIGHT,
    )


def _add_table(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float],
    font_size: float = 12,
) -> None:
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = shape.table
    for idx, cw in enumerate(col_widths):
        tbl.columns[idx].width = Inches(cw)

    for j, h in enumerate(headers):
        cell = tbl.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = h
        r.font.name = FONT_NAME
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = WHITE

    for i, row in enumerate(rows, start=1):
        bg = WHITE if i % 2 == 1 else SOFT_BG
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            r = p.add_run()
            r.text = val
            r.font.name = FONT_NAME
            r.font.size = Pt(font_size)
            r.font.bold = (j == 0)
            r.font.color.rgb = TEXT_DARK


def _set_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


def build_hust_midterm_slides(output_path: Path, assets_dir: Path) -> None:
    arch_path, role_chart_path, bm_path, bm, recommender, recs = generate_hust_assets(assets_dir)
    s_m = bm["static_rbac"]
    a_m = bm["ai_rbac"]
    misaligned = [r for r in recs if not r.role_aligned]

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    total = 12

    # =========================================================================
    # SLIDE 1: COVER SLIDE
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    _set_bg(s1, WHITE)
    top_band = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.18))
    top_band.fill.solid()
    top_band.fill.fore_color.rgb = HUST_RED
    top_band.line.fill.background()

    _add_textbox(s1, 0.75, 0.42, 11.8, 0.35, "ĐẠI HỌC BÁCH KHOA HÀ NỘI — TRƯỜNG CÔNG NGHỆ THÔNG TIN VÀ TRUYỀN THÔNG",
                 font_size=14, color=HUST_RED, bold=True, align=PP_ALIGN.CENTER)
    _add_textbox(s1, 0.75, 0.80, 11.8, 0.35, "BÁO CÁO ĐỀ TÀI NGHIÊN CỨU & TRIỂN KHAI — BẬC SAU ĐẠI HỌC",
                 font_size=13, color=NAVY, bold=True, align=PP_ALIGN.CENTER)

    _add_textbox(s1, 0.75, 1.32, 11.8, 0.38, "Học phần: IT6012 - Giải Pháp An Ninh Mạng Cho Doanh Nghiệp",
                 font_size=15, color=BLUE, bold=True, align=PP_ALIGN.CENTER)
    _add_textbox(s1, 0.75, 1.82, 11.8, 1.15,
                 "Phân tích & Hiện thực hóa Mô hình AI-Powered RBAC\ntrong Kiến trúc Zero Trust Doanh nghiệp",
                 font_size=29, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
    _add_textbox(s1, 0.75, 3.05, 11.8, 0.45,
                 "(Lý thuyết & Thực hành Pha 1 và Pha 2 theo Muppalaneni et al., JACS, 02/2025)",
                 font_size=12.5, color=TEXT_MUTED, align=PP_ALIGN.CENTER)

    _add_table(
        s1, 1.0, 3.72, 11.33, 2.35,
        headers=["Họ và tên Học viên", "Mã học viên", "Email HUST", "Phụ trách chính"],
        rows=[
            ["Trần Minh Quang", "20261269M", "Quang.TM261269M@sis.hust.edu.vn", "Frontend React, Docker/Colab, Case Studies & Báo cáo"],
            ["Nguyễn Khánh Linh", "20261272M", "linh.nk261272M@sis.hust.edu.vn", "Random Forest (Pha 1), Isolation Forest UEBA (Pha 2) & Benchmark"],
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
        "xin trình bày đề tài: Phân tích và hiện thực hóa mô hình AI-Powered RBAC trong kiến trúc Zero Trust doanh nghiệp theo bài báo Muppalaneni et al. (2025), trọng tâm Pha 1 và Pha 2.",
    )

    # =========================================================================
    # SLIDE 2: PROBLEM STATEMENT (PAPER SECTION 1)
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    _add_header_footer(s2, 2, total, "Bối cảnh Bài toán & Động lực AI-Powered RBAC",
                       "Theo Mục 1 bài báo Muppalaneni et al. (2025) — Từ RBAC truyền thống sang AI-Powered RBAC", "[Trần Minh Quang]")
    _add_card(
        s2, 0.55, 1.25, 5.95, 2.65,
        title="1. Thách thức của RBAC Truyền thống ở Quy mô Lớn",
        bullets=[
            "Sự bùng nổ dịch vụ Cloud và số lượng người dùng khiến việc gán và cập nhật vai trò thủ công tốn thời gian, dễ sai cấu hình.",
            "Ma trận quyền tĩnh khó đáp ứng tốc độ thay đổi nhân sự, luân chuyển phòng ban và yêu cầu kiểm soát theo ngữ cảnh.",
        ],
        title_color=HUST_RED, body_size=13.5,
    )
    _add_card(
        s2, 0.55, 4.10, 5.95, 2.65,
        title="2. Yêu cầu về Tuân thủ & Nguyên tắc Least Privilege",
        bullets=[
            "Các doanh nghiệp Y tế và Tài chính phải tuân thủ chặt chẽ GDPR, HIPAA, SOX, PCI-DSS và SOC 2.",
            "Cần cơ chế tự động định nghĩa vai trò và cưỡng chế chính sách thời gian thực để bảo vệ tài nguyên nhạy cảm.",
        ],
        title_color=AMBER, body_size=13.5,
    )
    _add_card(
        s2, 6.75, 1.25, 6.0, 5.5,
        title="Tình huống Minh họa trong Môi trường Thực tế",
        bullets=[
            "Ngữ cảnh: Tài khoản Financial_Analyst có quyền hợp lệ theo RBAC tĩnh nhưng bị sử dụng lúc 03:00 sáng từ thiết bị lạ, IP rủi ro cao và export 800 bản ghi giao dịch.",
            "RBAC truyền thống chỉ đối chiếu vai trò tĩnh trong bảng phân quyền nên trả về ALLOW.",
            "AI-Powered RBAC đánh giá đồng thời vai trò + ngữ cảnh hành vi + mức độ tuân thủ để chặn tức thời và ghi Audit Trail.",
            "Đảm bảo đúng người, đúng tài nguyên, đúng ngữ cảnh và đúng thời điểm.",
        ],
        title_color=NAVY, bg_color=CARD_BG, body_size=13.5,
    )
    _set_notes(
        s2,
        "[Trần Minh Quang - 0:50] Theo Mục 1 bài báo gốc, trong hạ tầng Cloud doanh nghiệp, RBAC truyền thống gặp khó khăn khi quản trị thủ công ở quy mô lớn và thiếu lớp phân tích ngữ cảnh hành vi thời gian thực.",
    )

    # =========================================================================
    # SLIDE 3: THEORY OF PHASE 1 & PHASE 2
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    _add_header_footer(s3, 3, total, "Cơ sở Lý thuyết: Pha 1 & Pha 2 của AI-Powered RBAC",
                       "Hệ thống hóa phương pháp luận trong Mục 2.1, 2.2, Mục 3 và Mục 5.2 của bài báo gốc", "[Trần Minh Quang]")
    _add_card(
        s3, 0.55, 1.25, 5.95, 5.5,
        title="Pha 1: Defining Roles & Access Control Policies (Mục 2.1)",
        bullets=[
            "Phân tích dữ liệu lịch sử truy cập, tần suất sử dụng hệ thống/tài nguyên và cơ cấu phòng ban để tự động gợi ý vai trò phù hợp.",
            "Giảm gánh nặng gán quyền thủ công khi nhân sự mới gia nhập (onboarding) hoặc luân chuyển công tác.",
            "Ánh xạ chính sách phân quyền trực tiếp với các chuẩn tuân thủ doanh nghiệp: HIPAA, GDPR, SOX, PCI-DSS và SOC 2.",
            "Mô hình ML triển khai: Random Forest Classifier trên 10 đặc trưng hành vi tài nguyên và hành động.",
        ],
        title_color=TEAL, body_size=13.5,
    )
    _add_card(
        s3, 6.75, 1.25, 6.0, 5.5,
        title="Pha 2: AI-Driven Policy Enforcement (Mục 2.2 & 5.2)",
        bullets=[
            "Giám sát hoạt động người dùng theo thời gian thực để phát hiện vi phạm hoặc truy cập bất thường ngoài khung giờ/thiết bị/vị trí quen thuộc.",
            "Phản ứng tự động đa mức (Zero Trust): kích hoạt xác thực đa yếu tố (Step-up MFA) hoặc chặn truy cập và cảnh báo SOC.",
            "Điều chỉnh vai trò & đồng bộ quyền động (Dynamic Role Adjustment) khi trách nhiệm công việc thay đổi để giữ Least Privilege.",
            "Tự động tạo nhật ký kiểm toán (Automated Audit Trails) với mô hình Isolation Forest UEBA & XAI.",
        ],
        title_color=NAVY, bg_color=CARD_BG, body_size=13.5,
    )
    _set_notes(
        s3,
        "[Trần Minh Quang - 0:55] Nhóm tập trung triển khai trọn vẹn cả lý thuyết lẫn thực hành cho hai pha trọng tâm của bài báo: Pha 1 định nghĩa vai trò tự động bằng Random Forest và Pha 2 cưỡng chế chính sách thời gian thực bằng Isolation Forest kết hợp đồng bộ quyền động.",
    )

    # =========================================================================
    # SLIDE 4: ZERO-TRUST MICROSERVICE ARCHITECTURE
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    _add_header_footer(s4, 4, total, "Kiến trúc Thực hành Microservice Zero Trust Hai Chiều",
                       "Ánh xạ PEP ↔ PDP chuẩn NIST SP 800-207 chạy trên PostgreSQL 16", "[Tăng Trí Dũng]")
    s4.shapes.add_picture(str(arch_path), Inches(0.55), Inches(1.20), width=Inches(12.2))
    _set_notes(
        s4,
        "[Tăng Trí Dũng - 1:05] Để hiện thực hóa thực hành Pha 1 và Pha 2, nhóm xây dựng hệ thống Microservice gồm Frontend React, Backend Spring Boot đóng vai trò PEP, FastAPI AI-RBAC Service đóng vai trò PDP với mô hình Random Forest và Isolation Forest trên nền PostgreSQL 16.",
    )

    # =========================================================================
    # SLIDE 5: PHASE 1 THEORY & PRACTICE — RANDOM FOREST ROLE DEFINITION
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    _add_header_footer(s5, 5, total, "Pha 1: Lý thuyết & Thực hành Gợi ý Vai trò (Random Forest)",
                       "Automated Role Assignment & Alignment theo Mục 2.1 và Mục 3.2 của bài báo", "[Nguyễn Khánh Linh]")
    s5.shapes.add_picture(str(role_chart_path), Inches(0.55), Inches(1.30), width=Inches(6.85))

    p1_bullets = [
        "Lý thuyết: Tổ hợp 100 cây quyết định dự đoán vai trò tối ưu theo trung bình xác suất hậu nghiệm từ 10 đặc trưng tần suất tài nguyên × hành động.",
        f"Thực nghiệm 5-fold Cross-Validation (108 cửa sổ hành vi từ 1.800 logs 30 ngày): Độ chính xác đạt {recommender.cv_accuracy_*100:.1f}%, Macro-F1 đạt {recommender.cv_macro_f1_*100:.1f}%.",
    ]
    for r in misaligned:
        p1_bullets.append(
            f"{r.user_id} → AI đề xuất {r.recommended_role} ({r.confidence*100:.0f}%): phát hiện {len(r.extra_permissions)} quyền ngoài phạm vi vai trò."
        )
    p1_bullets.append("Sau đồng bộ qua HMAC-SHA256 (Pha 2): Role Alignment tăng từ 86.0% lên 100.0% trên PostgreSQL.")

    _add_card(s5, 7.60, 1.30, 5.15, 5.35, title="Kết quả Huấn luyện & Gợi ý Vai trò", bullets=p1_bullets, title_color=TEAL, body_size=12.8)
    _set_notes(
        s5,
        "[Nguyễn Khánh Linh - 0:55] Trong Pha 1, mô hình Random Forest phân tích vector hành vi 30 ngày của từng nhân sự để gợi ý vai trò chuẩn xác đạt 98.1% trên kiểm chứng chéo 5-fold, đồng thời chỉ ra chính xác 7 quyền ngoài vai trò cần đồng bộ.",
    )

    # =========================================================================
    # SLIDE 6: PHASE 2 THEORY & PRACTICE — ISOLATION FOREST UEBA & XAI
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    _add_header_footer(s6, 6, total, "Pha 2: Cưỡng chế Thời gian thực (Isolation Forest & XAI)",
                       "ai-rbac-service (Python FastAPI + scikit-learn Isolation Forest + Contextual Risk Engine)", "[Nguyễn Khánh Linh]")
    _add_card(
        s6, 0.55, 1.25, 6.15, 3.25,
        title="Lý thuyết Isolation Forest UEBA (9 Đặc trưng Hành vi)",
        bullets=[
            "Thuật toán học không giám sát (150 iTree, contamination = 0.05): cô lập điểm bất thường theo độ dài đường dẫn E(h(x)), phù hợp log doanh nghiệp có độ trễ suy luận vài ms.",
            "9 đặc trưng: hour_sin, hour_cos, is_off_hours, is_weekend, device_trusted, ip_risk_score, resource_sensitivity, action_severity, log1p(records).",
            "Chuẩn hóa điểm ML về [0, 1] theo phân vị P10–P99 trên 1.800 logs 30 ngày.",
        ],
        title_color=TEAL, body_size=12.8,
    )
    _add_card(
        s6, 0.55, 4.70, 6.15, 2.05,
        title="Công thức Điểm rủi ro & Explainable AI (XAI)",
        bullets=[
            "Risk = min(1.0, 0.35 × ML_Score + 0.70 × Contextual_Risk).",
            "Kiểm tra lớp RBAC/SoD trước; xuất từng lý do XAI phục vụ Automated Audit Trail.",
        ],
        title_color=NAVY, body_size=13,
    )
    _add_card(
        s6, 6.95, 1.25, 5.8, 5.5,
        title="3 Ngưỡng Phản ứng Zero Trust (Pha 2)",
        bullets=[
            "🟢 ALLOW (Risk < 0.40): Hành vi phù hợp vai trò và thiết bị tin cậy.",
            "🟡 STEP-UP MFA (0.40 ≤ Risk < 0.70): Rủi ro trung bình (vd: bác sĩ trực tối qua Wi-Fi ngoài chưa MFA) → Trả HTTP 428 mở Modal OTP.",
            "🔴 DENY & ALERT (Risk ≥ 0.70): Rủi ro cao (03:00 sáng, thiết bị lạ, IP rủi ro cao, export hàng loạt) → Trả HTTP 403 & ghi cảnh báo SOC.",
        ],
        title_color=HUST_RED, bg_color=CARD_BG, body_size=13.8,
    )
    _set_notes(
        s6,
        "[Nguyễn Khánh Linh - 1:00] Sang Pha 2, mô hình Isolation Forest chấm điểm bất thường hành vi thời gian thực qua 9 đặc trưng, kết hợp điểm ngữ cảnh Zero Trust để thực thi ba mức phản ứng Allow, Step-up MFA 428 và Deny 403 kèm giải thích XAI.",
    )

    # =========================================================================
    # SLIDE 7: SPRING BOOT PEP & POSTGRESQL SECURITY
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    _add_header_footer(s7, 7, total, "Triển khai Backend Spring Boot PEP & Cơ sở Dữ liệu Thực tế",
                       "backend-spring (Java 21 + Spring Boot 3.4 + Flyway + PostgreSQL 16)", "[Tăng Trí Dũng]")
    _add_card(
        s7, 0.55, 1.25, 6.0, 5.5,
        title="Chiều 1: PEP Cưỡng chế Quyền & Audit Trail PostgreSQL 16",
        bullets=[
            "PostgreSQL 16 + Flyway (V1, V2): 7 bảng (users, user_permissions, patient_records, client_transactions, employee_hr_records, access_audit_logs, revocation_events).",
            "Spring AOP (@AiRbacProtected): Chặn mọi API nghiệp vụ HIPAA / SOX / PCI-DSS / GDPR để hỏi FastAPI PDP (/api/v1/evaluate).",
            "Áp dụng Fail-Closed (HTTP 503) với tài nguyên mật khi PDP timeout 1.5s.",
            "Lưu vết mọi quyết định kiểm soát vào access_audit_logs phục vụ kiểm toán.",
        ],
        title_color=NAVY, body_size=13.5,
    )
    _add_card(
        s7, 6.8, 1.25, 5.95, 5.5,
        title="Chiều 2: Đồng bộ Quyền Động & Bảo mật HMAC-SHA256",
        bullets=[
            "Bảo vệ `/api/internal/**` bằng `HmacInternalAuthFilter`: xác thực `X-Service-Id`, `X-Timestamp` (±60s chống Replay) và `X-Signature` (so sánh hằng thời gian).",
            "Khi nhận `POST /api/internal/permissions/revoke`: tắt các quyền ngoài vai trò (`active = false`) trên PostgreSQL và lưu `revocation_events`.",
            "Vô hiệu hóa JWT tức thời: tăng `users.token_version += 1`; mọi JWT cũ bị chặn ngay với lỗi `401 TOKEN_INVALIDATED_BY_REVOCATION`.",
        ],
        title_color=HUST_RED, bg_color=CARD_BG, body_size=13.5,
    )
    _set_notes(
        s7,
        "[Tăng Trí Dũng - 1:05] Tại tầng Spring Boot Backend, mọi truy cập nghiệp vụ được Aspect @AiRbacProtected chuyển sang PDP kiểm tra, trong khi kênh gọi ngược đồng bộ quyền được bảo vệ nghiêm ngặt bằng chữ ký HMAC-SHA256 và cơ chế tăng token_version vô hiệu hóa JWT cũ.",
    )

    # =========================================================================
    # SLIDE 8: TWO REAL-WORLD CASE STUDIES FROM THE PAPER
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    _add_header_footer(s8, 8, total, "Hiện thực hóa 2 Case Study Thực tế từ Bài báo Gốc",
                       "Ánh xạ Mục 4.1 của bài báo Muppalaneni et al. (2025) vào dữ liệu nghiệp vụ FinHealth Enterprise", "[Trần Minh Quang]")
    _add_card(
        s8, 0.55, 1.28, 5.95, 5.4,
        title="Case Study 1: Tổ chức Y tế Toàn cầu (HIPAA)",
        bullets=[
            "Tài nguyên bảo vệ: patient_records (độ nhạy cảm 0.95) và non_sensitive_patient_info (0.40).",
            "Pha 1: Bác sĩ (Doctor) và Điều dưỡng (Nurse) được phân định rõ quyền đọc/ghi hồ sơ bệnh án; nhân viên hành chính/thực tập chỉ tiếp cận thông tin không nhạy cảm.",
            "Pha 2: Giám sát giờ đăng nhập, vị trí và thiết bị thực tế. Bác sĩ truy cập 21:30 từ Wi-Fi ngoài kích hoạt Step-up MFA (HTTP 428) bảo vệ PHI đúng chuẩn HIPAA.",
            "Đồng bộ quyền động khi điều dưỡng u_nurse_02 kết thúc biệt phái IT Migration.",
        ],
        title_color=TEAL, body_size=13.2,
    )
    _add_card(
        s8, 6.78, 1.28, 6.0, 5.4,
        title="Case Study 2: Định chế Tài chính Đa quốc gia (SOX & PCI-DSS)",
        bullets=[
            "Tài nguyên bảo vệ: client_transactions (0.95 — SOX/PCI-DSS), financial_reports (0.85 — SOX), employee_hr_data (0.75 — GDPR).",
            "Pha 1: Random Forest phân tách rạch ròi quyền Financial_Analyst và HR_Staff theo bộ phận và nhật ký thao tác thực tế.",
            "Pha 2: Khi tài khoản Financial_Analyst có hành vi xuất 800 giao dịch lúc 03:00 sáng từ thiết bị lạ và IP rủi ro 0.92, PEP chặn ngay HTTP 403 DENY_AND_ALERT.",
            "Tự động thu hồi quyền tài chính còn sót lại trên tài khoản u_hr_01 chuyển sang HR.",
        ],
        title_color=NAVY, bg_color=CARD_BG, body_size=13.2,
    )
    _set_notes(
        s8,
        "[Trần Minh Quang - 0:55] Hệ thống FinHealth kết hợp trực tiếp hai kịch bản ứng dụng thực tế ở Mục 4.1 của bài báo: bảo vệ dữ liệu bệnh án HIPAA trong y tế và kiểm soát giao dịch tài chính chuẩn SOX/PCI-DSS.",
    )

    # =========================================================================
    # SLIDE 9: LIVE E2E VERIFICATION SCENARIOS
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    _add_header_footer(s9, 9, total, "Kịch bản Kiểm chứng & Live Demo Tích hợp 2 Chiều",
                       "Kết quả chạy thực tế trên Spring Boot (:8080) ↔ PostgreSQL (:5432) ↔ FastAPI (:8000)", "[Tăng Trí Dũng & Nguyễn Khánh Linh]")
    _add_table(
        s9, 0.55, 1.35, 12.23, 4.35,
        headers=["Kịch bản Kiểm chứng", "Ngữ cảnh đầu vào", "Static RBAC", "Phản ứng Thực tế (Spring PEP + AI)", "Trạng thái DB PostgreSQL"],
        rows=[
            ["1. Truy cập hợp lệ", "analyst1 đọc giao dịch, 10:00, thiết bị tin cậy", "ALLOW", "HTTP 200 OK (Risk ~0.03)", "Trả 6 giao dịch + Lưu Audit Log"],
            ["2. Bất thường 03:00 AM", "analyst1 đúng Role, 03:00, thiết bị lạ, IP 0.92, export 800", "ALLOW", "HTTP 403 DENY_AND_ALERT (Risk 0.94)", "Chặn export + Ghi Audit Log XAI"],
            ["3. Step-up MFA", "doctor1 trực tối 21:30, Wi-Fi ngoài (0.45), chưa MFA", "ALLOW", "HTTP 428 STEP_UP_MFA → OTP 123456 → 200 OK", "Nâng cấp JWT mfa=true + Ghi Log"],
            ["4. Pha 1 & 2 Role Sync", "hr1, nurse2, intern1 còn 7 quyền ngoài vai trò", "Không rà soát", f"RF {recommender.cv_accuracy_*100:.1f}% → HMAC POST /revoke → 200 OK (100%)", "active=false, ver++, JWT cũ → 401"],
        ],
        col_widths=[2.1, 3.2, 1.35, 2.95, 2.63],
        font_size=11.5,
    )
    _add_card(
        s9, 0.55, 5.90, 12.23, 0.95,
        title="Khởi chạy Website Fullstack (Docker Compose hoặc Local)",
        bullets=["docker compose up --build   (FastAPI :8000, Spring Boot :8080, React :5173 + PostgreSQL 16)"],
        title_color=NAVY, bg_color=CARD_BG, body_size=13,
    )
    _set_notes(
        s9,
        "[Tăng Trí Dũng & Nguyễn Khánh Linh - 1:05] Cả 4 kịch bản thực hành chạy thông suốt từ giao diện React Portal qua Spring Boot PEP tới FastAPI PDP và lưu vết đầy đủ trong PostgreSQL 16.",
    )

    # =========================================================================
    # SLIDE 10: AUTOMATED TESTS & BENCHMARK
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    _add_header_footer(s10, 10, total, "Kết quả Kiểm thử Tự động & Thực nghiệm Định lượng",
                       "Kiểm chứng Pha 1 (Random Forest) và Pha 2 (Isolation Forest trên 300 truy vấn)", "[Nguyễn Khánh Linh]")
    s10.shapes.add_picture(str(bm_path), Inches(0.55), Inches(1.28), width=Inches(7.1))
    _add_card(
        s10, 7.85, 1.28, 4.9, 5.4,
        title="Tổng hợp Số liệu Thực nghiệm",
        bullets=[
            f"Pha 1 (Random Forest): 5-fold CV Accuracy = {recommender.cv_accuracy_*100:.1f}%, Macro-F1 = {recommender.cv_macro_f1_*100:.1f}%, đồng bộ 100% quyền vai trò.",
            f"Pha 2 (Benchmark 300 truy vấn): Insider Recall tăng từ {s_m['insider_recall']*100:.1f}% lên {a_m['insider_recall']*100:.1f}% ({a_m['insider_caught']}/{a_m['insider_total']}); F1-Score đạt {a_m['f1']*100:.1f}% (FPR = {a_m['fpr']*100:.1f}%).",
            "Kiểm thử hệ thống: 12/12 Python tests PASS (pytest) + 4/4 Spring Boot Integration Tests PASS trên PostgreSQL 16 + Vite build 0 lỗi.",
        ],
        title_color=NAVY, body_size=13,
    )
    _set_notes(
        s10,
        "[Nguyễn Khánh Linh - 0:55] Trên tập kiểm thử tự động, cả 12/12 Pytest, 4/4 Spring Boot PG16 tests và React build đều vượt qua. Về mặt định lượng, Random Forest đạt 98.1% CV Accuracy và Isolation Forest nâng F1-Score cưỡng chế từ 57.1% lên 100.0%.",
    )

    # =========================================================================
    # SLIDE 11: REPO STRUCTURE & TEAM CONTRIBUTION
    # =========================================================================
    s11 = prs.slides.add_slide(blank)
    _add_header_footer(s11, 11, total, "Tổ chức Mã nguồn & Phân công Thực hiện Nhóm",
                       "Cấu trúc Monorepo theo từng cấu phần trên GitHub & Google Colab", "[Trần Minh Quang]")
    _add_table(
        s11, 0.55, 1.30, 12.23, 3.6,
        headers=["Học viên (Mã HV)", "Cấu phần Phụ trách", "Nhiệm vụ Lý thuyết & Thực hành", "Trạng thái"],
        rows=[
            ["Tăng Trí Dũng (20261277M)", "backend-spring/ + PostgreSQL 16", "Kiến trúc Zero Trust PEP, JWT token_version, HMAC-SHA256, Flyway V1/V2 & Integration Tests", "Hoàn thành"],
            ["Nguyễn Khánh Linh (20261272M)", "ai-rbac-service/ + ML Engine", "Random Forest (Pha 1), Isolation Forest UEBA & XAI (Pha 2), HMAC Sync & Benchmark", "Hoàn thành"],
            ["Trần Minh Quang (20261269M)", "frontend-web/ + colab-poc/ + Docs", "React Portal + MFA Modal, Docker/Colab, 2 Case Study bài báo, Báo cáo & Slide", "Hoàn thành"],
        ],
        col_widths=[2.75, 2.55, 5.48, 1.45],
        font_size=12,
    )
    _add_card(
        s11, 0.55, 5.15, 12.23, 1.60,
        title="Lưu trữ & Triển khai Thực hành cho Nhóm",
        bullets=[
            "GitHub Monorepo (6 thư mục cấu phần: backend-spring/, ai-rbac-service/, frontend-web/, colab-poc/, slides/, slide+ báo cáo/): https://github.com/dungtangtri/AI-POW",
            "Google Colab Online Demo (chạy trực tiếp không cần cài đặt): colab-poc/AI_RBAC_Colab_Demo.ipynb",
        ],
        title_color=TEAL, bg_color=CARD_BG, body_size=13,
    )
    _set_notes(
        s11,
        "[Trần Minh Quang - 0:45] Mã nguồn hệ thống được tách thành các thư mục cấu phần rõ ràng cho 3 thành viên cùng làm việc và tích hợp đồng bộ trên GitHub và Google Colab.",
    )

    # =========================================================================
    # SLIDE 12: CONCLUSION, REFERENCES & THANK YOU
    # =========================================================================
    s12 = prs.slides.add_slide(blank)
    _add_header_footer(s12, 12, total, "Kết luận, Tài liệu Tham khảo & Trao đổi",
                       "Tổng kết quá trình hiện thực hóa Pha 1 và Pha 2 theo bài báo Muppalaneni et al. (2025)", "[Cả nhóm]")
    _add_card(
        s12, 0.55, 1.28, 5.75, 4.1,
        title="Kết luận",
        bullets=[
            "Hệ thống hóa đầy đủ lý thuyết Pha 1 (Định nghĩa vai trò & ánh xạ tuân thủ) và Pha 2 (Cưỡng chế chính sách thời gian thực & Audit Trail).",
            f"Hiện thực hóa thành công trên Website Microservice (Spring Boot + PostgreSQL 16 + FastAPI + React) với Random Forest (CV {recommender.cv_accuracy_*100:.1f}%) và Isolation Forest UEBA (F1 {a_m['f1']*100:.1f}%).",
            "Kiểm chứng thông suốt cơ chế bảo mật hai chiều HMAC-SHA256, Step-up MFA 428 và vô hiệu hóa JWT tức thời qua token_version.",
        ],
        title_color=TEAL, body_size=13.2,
    )
    _add_card(
        s12, 6.55, 1.28, 6.2, 4.1,
        title="Tài liệu Tham khảo (Chuẩn IEEE)",
        bullets=[
            "[1] R. Muppalaneni et al., 'AI-Powered RBAC: Automating Policy Enforcement in Enterprise Environments,' JACS, vol. 5, no. 2, Feb. 2025.",
            "[2] D. F. Ferraiolo et al., 'Proposed NIST Standard for RBAC,' ACM TISSEC, vol. 4, no. 3, 2001.",
            "[3] S. Rose et al., 'Zero Trust Architecture,' NIST SP 800-207, Aug. 2020.",
            "[4] L. Breiman, 'Random Forests,' Machine Learning, vol. 45, no. 1, pp. 5–32, Oct. 2001.",
            "[5] F. T. Liu, K. M. Ting, and Z.-H. Zhou, 'Isolation Forest,' IEEE ICDM, 2008.",
        ],
        title_color=NAVY, bg_color=CARD_BG, body_size=11.5,
    )
    _add_card(
        s12, 0.55, 5.58, 12.2, 1.15,
        title="Trân trọng cảm ơn Thầy/Cô và các Anh/Chị đã lắng nghe!",
        bullets=["Nhóm 3 học viên (Trần Minh Quang, Nguyễn Khánh Linh, Tăng Trí Dũng) xin lắng nghe ý kiến trao đổi và góp ý của Thầy/Cô."],
        title_color=HUST_RED, bg_color=RGBColor(0xFE, 0xF2, 0xF2), body_size=14,
    )
    _set_notes(
        s12,
        "[Cả nhóm - 0:30] Xin trân trọng cảm ơn Thầy/Cô đã lắng nghe phần trình bày của nhóm về hiện thực hóa lý thuyết và thực hành Pha 1 và Pha 2 mô hình AI-Powered RBAC.",
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))
    print(f"Generated HUST Slides (Phase 1 & 2): {output_path} ({output_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    out_pptx = here / "HUST_Slide_Giua_Ki_AI_RBAC.pptx"
    assets = here / "assets_hust"
    build_hust_midterm_slides(out_pptx, assets)
