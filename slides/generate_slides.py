from __future__ import annotations

import os
import sys
from pathlib import Path

_AI_SERVICE_DIR = str(Path(__file__).resolve().parent.parent / "ai-rbac-service")
if _AI_SERVICE_DIR not in sys.path:
    sys.path.insert(0, _AI_SERVICE_DIR)

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_ai_rbac_cache")

import matplotlib

matplotlib.use("Agg")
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

# Color Palette (Cybersecurity Dark Navy Theme)
NAVY_BG = RGBColor(0x0B, 0x13, 0x2B)
CARD_BG = RGBColor(0x1C, 0x25, 0x41)
CARD_ALT = RGBColor(0x16, 0x20, 0x38)
BORDER_CLR = RGBColor(0x2E, 0x3F, 0x6E)
CYAN = RGBColor(0x00, 0xD4, 0xFF)
EMERALD = RGBColor(0x10, 0xB9, 0x81)
AMBER = RGBColor(0xF5, 0x9E, 0x0B)
CORAL = RGBColor(0xEF, 0x44, 0x44)
WHITE = RGBColor(0xF8, 0xFA, 0xFC)
MUTED = RGBColor(0xCB, 0xD5, 0xE1)
DIM = RGBColor(0x94, 0xA3, 0xB8)

FONT_NAME = "Arial"


def _generate_charts(assets_dir: Path) -> tuple[Path, Path, dict, list]:
    """Run real PoC evaluation and export high-DPI matplotlib charts."""
    assets_dir.mkdir(parents=True, exist_ok=True)

    users = generate_users()
    user_map = {u.user_id: u for u in users}
    hist_logs = generate_historical_logs(users, days=30, seed=42)
    detector = UEBAAnomalyDetector(contamination=0.05, random_state=42).fit(hist_logs)
    engine = PolicyEngine(detector)

    bm_reqs, bm_labels = generate_benchmark_dataset(users, seed=42)
    bm = evaluate_benchmark(engine, user_map, bm_reqs, bm_labels)
    findings = PrivilegeCreepAnalyzer().analyze(users, hist_logs)

    plt.rcParams["font.family"] = "DejaVu Sans"

    # Chart 1: Benchmark Comparison
    bm_path = assets_dir / "benchmark_chart.png"
    s_m = bm["static_rbac"]
    a_m = bm["ai_rbac"]

    metrics = [
        "Insider Threat\nDetection",
        "Overall\nRecall",
        "Precision",
        "F1-Score",
        "False Positive\nRate (FPR)",
    ]
    static_vals = [
        s_m["insider_recall"] * 100,
        s_m["recall"] * 100,
        s_m["precision"] * 100,
        s_m["f1"] * 100,
        s_m["fpr"] * 100,
    ]
    ai_vals = [
        a_m["insider_recall"] * 100,
        a_m["recall"] * 100,
        a_m["precision"] * 100,
        a_m["f1"] * 100,
        a_m["fpr"] * 100,
    ]

    x = np.arange(len(metrics))
    width = 0.36
    fig, ax = plt.subplots(figsize=(7.4, 4.4), dpi=200)
    fig.patch.set_facecolor("#0B132B")
    ax.set_facecolor("#1C2541")

    bars1 = ax.bar(x - width / 2, static_vals, width, label="Static RBAC", color="#64748B")
    bars2 = ax.bar(x + width / 2, ai_vals, width, label="AI-Powered RBAC", color="#00D4FF")

    ax.set_ylabel("Phần trăm (%)", color="#F8FAFC", fontsize=10)
    ax.set_title(
        "So sánh Hiệu năng Bảo mật (300 Benchmark Requests)",
        color="#F8FAFC",
        fontsize=12,
        fontweight="bold",
        pad=12,
    )
    ax.set_xticks(x)
    ax.set_xticklabels(metrics, color="#F8FAFC", fontsize=9)
    ax.tick_params(axis="y", colors="#CBD5E1")
    ax.set_ylim(0, 118)
    ax.grid(axis="y", color="#2E3F6E", linestyle="--", alpha=0.6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#2E3F6E")
    ax.spines["bottom"].set_color("#2E3F6E")
    ax.legend(facecolor="#0B132B", edgecolor="#2E3F6E", labelcolor="#F8FAFC", fontsize=9)

    for bars in (bars1, bars2):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(
                f"{h:.1f}%",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                color="#F8FAFC",
                fontsize=8,
                fontweight="bold",
            )

    plt.tight_layout()
    plt.savefig(bm_path, dpi=200, facecolor=fig.get_facecolor())
    plt.close(fig)

    # Chart 2: Privilege Creep Before vs After
    creep_path = assets_dir / "privilege_creep_chart.png"
    labels = [f"{f.user_id}\n({f.role})" for f in findings]
    assigned = [f.assigned_count for f in findings]
    used = [f.used_count for f in findings]

    y = np.arange(len(labels))
    fig2, ax2 = plt.subplots(figsize=(6.8, 4.1), dpi=200)
    fig2.patch.set_facecolor("#0B132B")
    ax2.set_facecolor("#1C2541")

    h1 = ax2.barh(y + 0.18, assigned, 0.34, label="Quyền được cấp (Trước thu hồi)", color="#EF4444")
    h2 = ax2.barh(y - 0.18, used, 0.34, label="Quyền thực tế dùng / Sau Auto-Revoke", color="#10B981")

    ax2.set_xlabel("Số lượng quyền (Permissions)", color="#F8FAFC", fontsize=10)
    ax2.set_title(
        "Phát hiện & Thu hồi Privilege Creep (30 ngày Logs)",
        color="#F8FAFC",
        fontsize=11.5,
        fontweight="bold",
        pad=12,
    )
    ax2.set_yticks(y)
    ax2.set_yticklabels(labels, color="#F8FAFC", fontsize=9.5)
    ax2.tick_params(axis="x", colors="#CBD5E1")
    ax2.set_xlim(0, max(assigned) + 2)
    ax2.grid(axis="x", color="#2E3F6E", linestyle="--", alpha=0.6)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.spines["left"].set_color("#2E3F6E")
    ax2.spines["bottom"].set_color("#2E3F6E")
    ax2.legend(facecolor="#0B132B", edgecolor="#2E3F6E", labelcolor="#F8FAFC", fontsize=8.5, loc="lower right")

    for bars in (h1, h2):
        for bar in bars:
            w = bar.get_width()
            ax2.annotate(
                f"{int(w)}",
                xy=(w, bar.get_y() + bar.get_height() / 2),
                xytext=(4, 0),
                textcoords="offset points",
                ha="left",
                va="center",
                color="#F8FAFC",
                fontsize=9,
                fontweight="bold",
            )

    plt.tight_layout()
    plt.savefig(creep_path, dpi=200, facecolor=fig2.get_facecolor())
    plt.close(fig2)

    return bm_path, creep_path, bm, findings


def _set_bg(slide, color: RGBColor = NAVY_BG) -> None:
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
    font_size: int = 16,
    color: RGBColor = WHITE,
    bold: bool = False,
    align: PP_ALIGN = PP_ALIGN.LEFT,
) -> None:
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT_NAME
    run.font.size = Pt(font_size)
    run.font.color.rgb = color
    run.font.bold = bold


def _add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    title: str = "",
    bullets: list[str] | None = None,
    title_color: RGBColor = CYAN,
    bg_color: RGBColor = CARD_BG,
    border_color: RGBColor = BORDER_CLR,
    body_size: int = 14,
) -> None:
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height),
    )
    shape.adjustments[0] = 0.04
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg_color
    shape.line.color.rgb = border_color
    shape.line.width = Pt(1.2)

    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = Inches(0.18)
    tf.margin_right = Inches(0.18)
    tf.margin_top = Inches(0.14)
    tf.margin_bottom = Inches(0.12)

    first = True
    if title:
        p = tf.paragraphs[0]
        p.space_after = Pt(6)
        r = p.add_run()
        r.text = title
        r.font.name = FONT_NAME
        r.font.size = Pt(16)
        r.font.bold = True
        r.font.color.rgb = title_color
        first = False

    if bullets:
        for item in bullets:
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            p.space_after = Pt(5)
            r = p.add_run()
            r.text = f"• {item}" if not item.startswith(("→", "1.", "2.", "3.", "4.", "⚠️", "✅", "🔴", "🟡", "🟢")) else item
            r.font.name = FONT_NAME
            r.font.size = Pt(body_size)
            r.font.color.rgb = MUTED


def _add_header_footer(
    slide,
    slide_num: int,
    total_slides: int,
    title: str,
    subtitle: str,
    owner_tag: str,
) -> None:
    _set_bg(slide)
    # Top accent line
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(0.32), Inches(0.08), Inches(0.62))
    bar.fill.solid()
    bar.fill.fore_color.rgb = CYAN
    bar.line.fill.background()

    _add_textbox(slide, 0.78, 0.28, 9.8, 0.42, title, font_size=24, color=WHITE, bold=True)
    _add_textbox(slide, 0.78, 0.70, 9.8, 0.28, subtitle, font_size=12, color=DIM)

    # Owner badge top right
    badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(11.35), Inches(0.34), Inches(1.4), Inches(0.38))
    badge.adjustments[0] = 0.25
    badge.fill.solid()
    badge.fill.fore_color.rgb = CARD_BG
    badge.line.color.rgb = CYAN
    badge.line.width = Pt(1.0)
    tf = badge.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = owner_tag
    r.font.name = FONT_NAME
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = CYAN

    # Footer
    _add_textbox(
        slide,
        0.6,
        7.10,
        9.0,
        0.28,
        "AI-Powered RBAC: Automating Policy Enforcement in Enterprise Environments | Nhóm 3 TV",
        font_size=10,
        color=DIM,
    )
    _add_textbox(
        slide,
        11.5,
        7.10,
        1.25,
        0.28,
        f"{slide_num} / {total_slides}",
        font_size=10,
        color=DIM,
        align=PP_ALIGN.RIGHT,
    )


def _set_notes(slide, notes_text: str) -> None:
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = notes_text


def _add_styled_table(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float] | None = None,
) -> None:
    table_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    table = table_shape.table
    if col_widths:
        for i, w in enumerate(col_widths):
            table.columns[i].width = Inches(w)

    for j, h in enumerate(headers):
        cell = table.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor(0x0E, 0x3A, 0x5C)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = h
        r.font.name = FONT_NAME
        r.font.size = Pt(13)
        r.font.bold = True
        r.font.color.rgb = CYAN

    for i, row in enumerate(rows, start=1):
        bg = CARD_BG if i % 2 == 1 else CARD_ALT
        for j, val in enumerate(row):
            cell = table.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = val
            r.font.name = FONT_NAME
            r.font.size = Pt(12.5)
            r.font.color.rgb = WHITE if j == 0 else MUTED
            r.font.bold = (j == 0)


def build_presentation(output_path: Path, assets_dir: Path) -> None:
    bm_path, creep_path, bm, findings = _generate_charts(assets_dir)
    s_m = bm["static_rbac"]
    a_m = bm["ai_rbac"]

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    total = 16

    # =========================================================================
    # SLIDE 1: TITLE SLIDE
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    _set_bg(s1)
    accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.4), Inches(1.3), Inches(0.08))
    accent.fill.solid()
    accent.fill.fore_color.rgb = CYAN
    accent.line.fill.background()

    _add_textbox(
        s1, 0.8, 1.65, 11.7, 0.35,
        "BÀI TẬP NHÓM — AN TOÀN THÔNG TIN & QUẢN TRỊ TRUY CẬP DOANH NGHIỆP",
        font_size=14, color=CYAN, bold=True,
    )
    _add_textbox(
        s1, 0.8, 2.15, 11.7, 1.4,
        "AI-Powered Role-Based Access Control (RBAC):\nAutomating Policy Enforcement in Enterprise Environments",
        font_size=33, color=WHITE, bold=True,
    )
    _add_textbox(
        s1, 0.8, 3.65, 11.5, 0.65,
        "Nghiên cứu bài báo khoa học (Muppalaneni et al., JACS 02/2025), chuẩn hóa theo Zero Trust (NIST SP 800-207)\nvà xây dựng Demo PoC phát hiện Insider Threat & Privilege Creep.",
        font_size=16, color=MUTED,
    )
    _add_card(
        s1, 0.8, 4.75, 11.7, 1.85,
        title="Nhóm Thực Hiện (3 Thành Viên)",
        bullets=[
            "Thành viên 1 (TV1) — Security Architect & Report Lead: Lý thuyết RBAC, Zero Trust, Compliance & Phản biện",
            "Thành viên 2 (TV2) — AI/ML & PoC Developer: Xây dựng hệ thống mô phỏng AI-RBAC, Isolation Forest UEBA & Live Demo",
            "Thành viên 3 (TV3) — Case Study & Slide Lead: Phân tích Healthcare/Finance, đối chiếu thị trường, Slide & Q&A",
        ],
        title_color=CYAN, body_size=13.5,
    )
    _set_notes(
        s1,
        "[TV1 - 0:45] Xin chào Thầy/Cô và các bạn. Hôm nay nhóm 3 thành viên xin trình bày đề tài "
        "'AI-Powered Role-Based Access Control (RBAC): Tự động hóa thực thi chính sách trong môi trường doanh nghiệp', "
        "dựa trên bài báo JACS 02/2025, kết hợp mở rộng theo chuẩn Zero Trust NIST SP 800-207 và bản Demo PoC thực tế.",
    )

    # =========================================================================
    # SLIDE 2: AGENDA & TEAM SPLIT
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    _add_header_footer(s2, 2, total, "Nội dung Trình bày & Phân công Nhóm", "Lộ trình thuyết trình ~13 phút (bao gồm 3 phút Live Demo)", "[TV1]")
    _add_card(
        s2, 0.6, 1.3, 3.85, 5.4,
        title="Phần 1: Nền tảng & Kiến trúc [TV1]",
        bullets=[
            "Bài toán quản trị truy cập & lỗ hổng của RBAC truyền thống",
            "Hiện tượng Privilege Creep (tích tụ đặc quyền)",
            "Phương pháp luận 3 giai đoạn của AI-Powered RBAC",
            "Tích hợp Zero Trust (NIST SP 800-207) & Chuẩn tuân thủ (HIPAA, GDPR, SOX, PCI-DSS)",
        ],
        title_color=CYAN, body_size=14,
    )
    _add_card(
        s2, 4.73, 1.3, 3.85, 5.4,
        title="Phần 2: Demo PoC & Thực nghiệm [TV2]",
        bullets=[
            "Kiến trúc mô phỏng doanh nghiệp FinHealth Enterprise",
            "Chấm điểm rủi ro kết hợp Isolation Forest UEBA + Contextual Zero Trust",
            "Explainable AI (XAI) & Auto-Revoke Privilege Creep",
            "LIVE DEMO 3 kịch bản & Benchmark định lượng",
        ],
        title_color=EMERALD, body_size=14,
    )
    _add_card(
        s2, 8.86, 1.3, 3.87, 5.4,
        title="Phần 3: Thực tiễn & Phản biện [TV3]",
        bullets=[
            "Case Study Y tế toàn cầu (HIPAA) & Tài chính đa quốc gia (SOX/PCI-DSS)",
            "Đối chiếu công cụ thực tế (Entra ID PIM, Okta, AWS IAM, OPA)",
            "Đánh giá phản biện khoảng trống của bài báo gốc",
            "Thách thức triển khai thực tế & Hướng giải quyết",
        ],
        title_color=AMBER, body_size=14,
    )
    _set_notes(
        s2,
        "[TV1 - 0:30] Bài thuyết trình gồm 3 phần tương ứng với 3 thành viên: Tôi (TV1) trình bày nền tảng ATTT & kiến trúc; "
        "TV2 sẽ trình bày thuật toán và chạy Live Demo 3 phút; TV3 phân tích Case Study thực tế và phản biện khoa học.",
    )

    # =========================================================================
    # SLIDE 3: PROBLEM STATEMENT
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    _add_header_footer(s3, 3, total, "Đặt vấn đề: Hạn chế của RBAC Truyền thống", "Vì sao phân quyền tĩnh không còn đủ trong hạ tầng Cloud hiện đại?", "[TV1]")
    _add_card(
        s3, 0.6, 1.3, 5.9, 2.55,
        title="1. Bùng nổ vai trò & Lỗi cấu hình thủ công",
        bullets=[
            "Doanh nghiệp chuyển dịch lên Cloud với hàng nghìn nhân sự và dịch vụ phân tán.",
            "Quản trị viên gán/sửa quyền thủ công dễ gây sai cấu hình (misconfiguration).",
            "RBAC tĩnh chỉ trả lời 'Ai có quyền gì?', mù thông tin ngữ cảnh (thời gian, thiết bị, IP).",
        ],
        title_color=CORAL, body_size=13.5,
    )
    _add_card(
        s3, 0.6, 4.1, 5.9, 2.65,
        title="2. Hiểm họa Privilege Creep (Tích tụ đặc quyền)",
        bullets=[
            "Nhân viên chuyển phòng ban, tham gia dự án mới hoặc thăng chức nhưng quyền cũ không được thu hồi.",
            "Vi phạm nghiêm trọng nguyên tắc Least Privilege (Đặc quyền tối thiểu).",
            "Mở rộng bề mặt tấn công (Attack Surface) cho Insider Threat và tài khoản bị chiếm đoạt.",
        ],
        title_color=AMBER, body_size=13.5,
    )
    _add_card(
        s3, 6.8, 1.3, 5.9, 5.45,
        title="Khoảng trống Chết người của Static RBAC",
        bullets=[
            "Kịch bản thực tế: Một chuyên viên tài chính ĐÚNG ROLE bị lộ tài khoản hoặc cố ý đánh cắp dữ liệu lúc 03:00 sáng từ IP lạ.",
            "Static RBAC kiểm tra bảng phân quyền → Hợp lệ → CHO PHÉP (ALLOW) xuất 800 hồ sơ nhạy cảm!",
            "Không tự động phát hiện bất thường hành vi (UEBA).",
            "Thiếu nhật ký kiểm toán gắn ngữ cảnh cho các đợt thanh tra HIPAA, GDPR, SOX, PCI-DSS.",
            "→ Cần một cơ chế RBAC động, tự động hóa bằng AI/ML và Zero Trust.",
        ],
        title_color=CYAN, bg_color=CARD_ALT, body_size=14,
    )
    _set_notes(
        s3,
        "[TV1 - 1:00] RBAC truyền thống hoạt động tốt ở quy mô nhỏ, nhưng khi mở rộng lên Cloud sẽ gặp hai nút thắt lớn: "
        "thứ nhất là quản trị thủ công dễ sai sót; thứ hai là Privilege Creep — nhân viên đổi bộ phận nhưng vẫn giữ quyền cũ. "
        "Đặc biệt, Static RBAC chỉ kiểm tra quyền tĩnh nên hoàn toàn bất lực nếu tài khoản hợp lệ bị chiếm đoạt lúc nửa đêm.",
    )

    # =========================================================================
    # SLIDE 4: STATIC VS AI-POWERED RBAC TABLE
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    _add_header_footer(s4, 4, total, "So sánh Static RBAC vs AI-Powered RBAC", "Chuyển dịch từ phân quyền tĩnh sang kiểm soát thích ứng theo ngữ cảnh", "[TV1]")
    _add_styled_table(
        s4, 0.6, 1.35, 12.1, 5.3,
        headers=["Tiêu chí", "Traditional Static RBAC", "AI-Powered Dynamic RBAC"],
        rows=[
            ["Gán & cập nhật quyền", "Thủ công bởi quản trị viên IT", "Tự động gợi ý/điều chỉnh dựa trên hành vi & Role Mining"],
            ["Cơ sở ra quyết định", "Chỉ kiểm tra Role → Permission tĩnh", "Role + Ngữ cảnh Zero Trust (Giờ, IP, Thiết bị) + ML Score"],
            ["Xử lý bất thường", "Không phát hiện nếu đúng Role", "Phát hiện thời gian thực → Step-up MFA hoặc Auto-Block"],
            ["Quản lý Privilege Creep", "Chờ rà soát định kỳ (6–12 tháng)", "Giám sát liên tục, tự động đề xuất/thu hồi quyền không dùng"],
            ["Tuân thủ & Kiểm toán", "Thu thập log rời rạc, tốn công tổng hợp", "Automated Audit Trails gắn thẻ HIPAA, GDPR, SOX, PCI-DSS"],
            ["Khả năng mở rộng", "Dễ bùng nổ Role khi quy mô tăng", "Co giãn linh hoạt theo biến động nhân sự và dịch vụ Cloud"],
        ],
        col_widths=[2.6, 4.3, 5.2],
    )
    _set_notes(
        s4,
        "[TV1 - 0:45] Bảng này tóm tắt sự khác biệt cốt lõi: thay vì gán quyền tĩnh và kiểm tra một lần lúc đăng nhập, "
        "AI-Powered RBAC kết hợp ngữ cảnh Zero Trust, phát hiện bất thường theo thời gian thực và chủ động dọn dẹp đặc quyền dư thừa.",
    )

    # =========================================================================
    # SLIDE 5: 3-PHASE METHODOLOGY
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    _add_header_footer(s5, 5, total, "Phương pháp luận 3 Giai đoạn của AI-Powered RBAC", "Tổng hợp từ bài báo Muppalaneni et al. (2025) & cụ thể hóa kỹ thuật", "[TV1]")
    _add_card(
        s5, 0.6, 1.45, 3.8, 5.15,
        title="Pha 1: Role Definition & Policy Alignment",
        bullets=[
            "Phân tích dữ liệu truy cập lịch sử & cơ cấu tổ chức để khai phá vai trò (Role Mining).",
            "Gợi ý gán quyền tự động theo nhóm đồng cấp (Peer-Group Baseline).",
            "Ánh xạ chính sách tuân thủ ngay từ đầu (HIPAA, GDPR, SOX, SOC 2).",
            "Kỹ thuật: Clustering / Peer-Baseline Analysis.",
        ],
        title_color=CYAN, body_size=13.5,
    )
    _add_card(
        s5, 4.75, 1.45, 3.8, 5.15,
        title="Pha 2: AI-Driven Policy Enforcement",
        bullets=[
            "Giám sát hoạt động phiên truy cập theo thời gian thực (PEP/PDP).",
            "Chặn ngay vi phạm RBAC và xung đột phân tách nhiệm vụ (SoD).",
            "Áp dụng phản ứng phân tầng: Allow / Step-up MFA / Auto-Block.",
            "Sinh nhật ký kiểm toán tự động (Automated Audit Trails).",
        ],
        title_color=EMERALD, body_size=13.5,
    )
    _add_card(
        s5, 8.9, 1.45, 3.8, 5.15,
        title="Pha 3: ML Continuous Improvement",
        bullets=[
            "Chu trình 6 bước: Thu thập → Phân tích → Phát hiện bất thường → Phản ứng → Tìm Privilege Creep → Tối ưu chính sách.",
            "Học liên tục từ hành vi mới để thích ứng thay đổi nghiệp vụ.",
            "Thu hồi quyền dư thừa định kỳ để giữ vững Least Privilege.",
            "Kỹ thuật: Isolation Forest UEBA & Feedback Loop.",
        ],
        title_color=AMBER, body_size=13.5,
    )
    _set_notes(
        s5,
        "[TV1 - 1:00] Phương pháp luận của bài báo chia làm 3 pha khép kín: Pha 1 định nghĩa vai trò và đồng bộ chuẩn tuân thủ; "
        "Pha 2 thực thi chính sách thời gian thực; Pha 3 dùng học máy để phát hiện bất thường và dọn dẹp Privilege Creep liên tục.",
    )

    # =========================================================================
    # SLIDE 6: ZERO TRUST & COMPLIANCE
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    _add_header_footer(s6, 6, total, "Tích hợp Zero Trust (NIST SP 800-207) & Tuân thủ", "Nâng cấp chiều sâu An toàn thông tin từ khung lý thuyết bài báo", "[TV1]")
    _add_card(
        s6, 0.6, 1.35, 6.0, 5.35,
        title="Ánh xạ vào Kiến trúc Zero Trust (NIST SP 800-207)",
        bullets=[
            "Never Trust, Always Verify: Không tin cậy mặc định dù user đã đăng nhập mạng nội bộ.",
            "Policy Enforcement Point (PEP): Chặn/mở cổng truy cập trước mọi tài nguyên nhạy cảm.",
            "Policy Decision Point (PDP) + AI Risk Engine: Kết hợp quyền RBAC tĩnh với Risk Score động (Thời gian, Device Posture, IP Geo Risk, Khối lượng bản ghi).",
            "Continuous Diagnostics & Mitigation: Nếu rủi ro tăng giữa phiên → hạ quyền hoặc yêu cầu Step-up MFA.",
        ],
        title_color=CYAN, body_size=14,
    )
    _add_card(
        s6, 6.85, 1.35, 5.85, 5.35,
        title="Kiểm soát Tuân thủ & Kiểm toán Tự động",
        bullets=[
            "HIPAA (Y tế): Bảo vệ hồ sơ bệnh án (PHI), chỉ cho phép Doctor/Nurse theo đúng ngữ cảnh.",
            "GDPR (Nhân sự/Dữ liệu cá nhân): Giới hạn truy cập dữ liệu HR và phát hiện xuất dữ liệu hàng loạt.",
            "SOX & PCI-DSS (Tài chính): Áp dụng Separation of Duties (SoD) và bảo vệ giao dịch thẻ/khách hàng.",
            "SOC 2 (Hạ tầng): Giám sát thay đổi cấu hình hệ thống & lưu vết kiểm toán không thể chối bỏ.",
        ],
        title_color=EMERALD, body_size=14,
    )
    _set_notes(
        s6,
        "[TV1 - 0:50] Để bài làm bám sát trọng tâm ATTT, nhóm tích hợp mô hình 3 pha với kiến trúc Zero Trust NIST SP 800-207 (PEP/PDP) "
        "và gắn trực tiếp thẻ tuân thủ HIPAA, GDPR, SOX, PCI-DSS, SOC 2 lên từng tài nguyên. Phần tiếp theo TV2 sẽ trình bày hệ thống Demo PoC.",
    )

    # =========================================================================
    # SLIDE 7: POC ARCHITECTURE
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    _add_header_footer(s7, 7, total, "Kiến trúc Hệ thống Demo PoC — FinHealth Enterprise", "Mô phỏng doanh nghiệp Y tế & Tài chính (18 Users, 6 Roles, 1,800 Logs)", "[TV2]")

    # Flow boxes (native PowerPoint shapes)
    _add_card(
        s7, 0.6, 1.45, 2.7, 2.3,
        title="1. Access Request",
        bullets=["User, Role, Resource", "Action (read/export)", "Time, Device, IP, MFA"],
        title_color=CYAN, body_size=12.5,
    )
    _add_card(
        s7, 3.65, 1.45, 2.8, 2.3,
        title="2. Static RBAC & SoD",
        bullets=["Kiểm tra Role-Permission", "Phát hiện xung đột SoD", "Sai Role → DENY ngay"],
        title_color=AMBER, body_size=12.5,
    )
    _add_card(
        s7, 6.8, 1.45, 2.95, 2.3,
        title="3. AI Risk Engine",
        bullets=["Isolation Forest UEBA", "Zero-Trust Context Risk", "XAI Reason Generator"],
        title_color=EMERALD, body_size=12.5,
    )
    _add_card(
        s7, 10.1, 1.45, 2.65, 2.3,
        title="4. PEP Enforcement",
        bullets=["ALLOW (< 0.40)", "STEP-UP MFA (0.40–0.69)", "AUTO-BLOCK (>= 0.70)"],
        title_color=CORAL, body_size=12.5,
    )

    # Bottom layer: Audit & Privilege Creep
    _add_card(
        s7, 0.6, 4.15, 5.85, 2.5,
        title="Automated Compliance Audit Logger (audit_logger.py)",
        bullets=[
            "Ghi nhận mọi quyết định Static vs AI-RBAC và sự kiện thu hồi quyền.",
            "Gắn thẻ tuân thủ (HIPAA, GDPR, SOX, PCI-DSS, SOC 2) & xuất CSV/JSONL.",
        ],
        title_color=CYAN, bg_color=CARD_ALT, body_size=13.5,
    )
    _add_card(
        s7, 6.8, 4.15, 5.95, 2.5,
        title="Privilege Creep & Role Mining Analyzer (ml_engine.py)",
        bullets=[
            "Đối chiếu 30 ngày lịch sử sử dụng + chuẩn nhóm đồng cấp (Peer-Group Baseline).",
            "Phát hiện 3 nhân sự chuyển bộ phận còn quyền dư thừa & cho phép Auto-Revoke 1-click.",
        ],
        title_color=EMERALD, bg_color=CARD_ALT, body_size=13.5,
    )
    _set_notes(
        s7,
        "[TV2 - 0:55] Tôi là TV2. Nhóm đã xây dựng PoC hoàn chỉnh bằng Python, scikit-learn và Streamlit với kịch bản doanh nghiệp FinHealth "
        "(18 nhân sự thuộc 6 vai trò Y tế & Tài chính, 1.800 logs lịch sử 30 ngày). Mỗi yêu cầu đi qua 4 bước: RBAC/SoD tĩnh → AI Risk Engine → "
        "PEP ra quyết định 3 mức → ghi Audit Trail và phân tích Privilege Creep.",
    )

    # =========================================================================
    # SLIDE 8: RISK SCORING & XAI
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    _add_header_footer(s8, 8, total, "Chấm điểm Rủi ro & Explainable AI (XAI)", "Kết hợp Isolation Forest UEBA với ngữ cảnh Zero Trust minh bạch", "[TV2]")
    _add_card(
        s8, 0.6, 1.35, 6.2, 3.25,
        title="Công thức Kết hợp & Trọng số Ngữ cảnh",
        bullets=[
            "ML Score (0–1): Isolation Forest (150 cây) học trên 9 đặc trưng (giờ sin/cos, off-hours, cuối tuần, device, IP risk, độ nhạy cảm, hành động, log(records)).",
            "Contextual Risk: Off-hours (+0.20), Untrusted Device (+0.25), High IP Risk (+0.25), Bulk Export >=100 (+0.20), Missing MFA (+0.10).",
            "Combined Risk = min(1.0, 0.35 × ML_Score + 0.70 × Contextual_Risk).",
        ],
        title_color=CYAN, body_size=13,
    )
    _add_card(
        s8, 0.6, 4.8, 6.2, 1.9,
        title="Tại sao phải có Explainable AI (XAI)?",
        bullets=[
            "Kiểm toán viên & SOC Analyst cần biết TẠI SAO hệ thống chặn truy cập.",
            "PoC xuất từng lý do cụ thể kèm mức đóng góp điểm rủi ro (tránh 'hộp đen' AI).",
        ],
        title_color=AMBER, body_size=13,
    )
    _add_card(
        s8, 7.1, 1.35, 5.6, 5.35,
        title="3 Ngưỡng Phản ứng Phân tầng",
        bullets=[
            "🟢 ALLOW (Risk < 0.40): Hành vi khớp hồ sơ bình thường và thiết bị tin cậy.",
            "🟡 STEP-UP MFA (0.40 <= Risk < 0.70): Rủi ro trung bình (vd: bác sĩ trực tối 21:30 qua Wi-Fi ngoài chưa MFA) → Bắt buộc xác thực đa yếu tố.",
            "🔴 AUTO-BLOCK & ALERT (Risk >= 0.70): Rủi ro nghiêm trọng (vd: 03:00 sáng, thiết bị lạ, IP nước ngoài, export 800 bản ghi) → Chặn ngay & cảnh báo SOC.",
        ],
        title_color=EMERALD, bg_color=CARD_ALT, body_size=14,
    )
    _set_notes(
        s8,
        "[TV2 - 0:55] Điểm nổi bật của PoC là không dùng mô hình hộp đen thuần túy mà kết hợp Isolation Forest với các yếu tố ngữ cảnh Zero Trust. "
        "Mọi quyết định Allow, Step-up MFA hay Auto-Block đều kèm danh sách lý do XAI rõ ràng phục vụ kiểm toán.",
    )

    # =========================================================================
    # SLIDE 9: PRIVILEGE CREEP DETECTION
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    _add_header_footer(s9, 9, total, "Phát hiện & Thu hồi Tự động Privilege Creep", "Thu hẹp bề mặt tấn công bằng phân tích lịch sử & Peer-Group Baseline", "[TV2]")
    s9.shapes.add_picture(str(creep_path), Inches(0.55), Inches(1.35), width=Inches(6.9))

    creep_bullets = [
        f"Phát hiện {len(findings)}/18 tài khoản bị tích tụ đặc quyền khi luân chuyển bộ phận:",
    ]
    for f in findings:
        creep_bullets.append(
            f"{f.user_id} ({f.role}): Cấp {f.assigned_count}, chỉ dùng {f.used_count} → Dư {f.excess_ratio*100:.0f}% ({', '.join(f.compliance_risks)})"
        )
    creep_bullets.append("Cơ chế Auto-Revoke giảm quyền dư thừa về 0 và tự động ghi vết vào Compliance Audit Trail.")

    _add_card(
        s9, 7.65, 1.35, 5.1, 5.35,
        title="Kết quả Phân tích trên FinHealth",
        bullets=creep_bullets,
        title_color=EMERALD, body_size=13.5,
    )
    _set_notes(
        s9,
        "[TV2 - 0:45] Biểu đồ bên trái từ PoC cho thấy 3 trường hợp Privilege Creep điển hình: nhân sự HR từng ở phòng Tài chính, "
        "y tá từng tham gia dự án IT và thực tập sinh luân chuyển từ HR. Sau khi bấm Auto-Revoke, tỷ lệ dư thừa quyền giảm về 0%.",
    )

    # =========================================================================
    # SLIDE 10: LIVE DEMO
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    _add_header_footer(s10, 10, total, "LIVE DEMO (3 Phút): AI-RBAC & Zero-Trust Dashboard", "Trình diễn trực tiếp 3 kịch bản an ninh trên Streamlit", "[TV2]")
    _add_card(
        s10, 0.6, 1.45, 3.85, 3.7,
        title="Kịch bản A: Vi phạm RBAC",
        bullets=[
            "Actor: Intern (u_intern_02)",
            "Action: Export client_transactions (SOX/PCI-DSS)",
            "Static RBAC: 🔴 DENY",
            "AI-RBAC: 🔴 DENY ngay tại lớp RBAC",
        ],
        title_color=CORAL, body_size=13.5,
    )
    _add_card(
        s10, 4.73, 1.45, 3.85, 3.7,
        title="Kịch bản B: Insider / Account Takeover",
        bullets=[
            "Actor: Financial_Analyst (ĐÚNG ROLE!)",
            "Context: 03:00 AM, thiết bị lạ, IP Nga (0.92), export 800 bản ghi",
            "Static RBAC: 🟢 ALLOW (BỎ SÓT!)",
            "AI-RBAC: 🔴 AUTO-BLOCK (Risk >= 0.90) + XAI",
        ],
        title_color=CYAN, body_size=13.5,
    )
    _add_card(
        s10, 8.86, 1.45, 3.87, 3.7,
        title="Kịch bản C: Step-up MFA & Creep",
        bullets=[
            "Actor: Doctor trực tối 21:30 qua Wi-Fi ngoài, chưa MFA",
            "AI-RBAC: 🟡 STEP-UP MFA (Risk ~0.50)",
            "Tab 2: Auto-Revoke 3 tài khoản Privilege Creep",
            "Tab 3: Kiểm tra Compliance Audit Log",
        ],
        title_color=AMBER, body_size=13.5,
    )
    _add_card(
        s10, 0.6, 5.4, 12.13, 1.3,
        title="Lệnh khởi chạy Live Demo",
        bullets=[".venv/bin/streamlit run app.py   (Toàn bộ chạy offline, dữ liệu & model Isolation Forest tự động khởi tạo trong < 2 giây)"],
        title_color=EMERALD, bg_color=CARD_ALT, body_size=14,
    )
    _set_notes(
        s10,
        "[TV2 - 3:00 LIVE DEMO] Bây giờ em xin phép chuyển sang màn hình Streamlit để demo trực tiếp: "
        "(1) Bấm Kịch bản A thấy cả hai cùng chặn; (2) Bấm Kịch bản B thấy Static RBAC cho ALLOW nhưng AI-RBAC chặn đỏ kèm lý do XAI; "
        "(3) Bấm Kịch bản C thấy Step-up MFA; (4) Chuyển Tab 2 bấm Auto-Revoke Privilege Creep và kiểm tra Tab 3 Audit Trail.",
    )

    # =========================================================================
    # SLIDE 11: BENCHMARK RESULTS
    # =========================================================================
    s11 = prs.slides.add_slide(blank)
    _add_header_footer(s11, 11, total, "Kết quả Thực nghiệm Định lượng (Benchmark)", "Đo lường trên 300 truy vấn (200 Normal, 40 RBAC Violation, 60 Insider Anomaly)", "[TV2]")
    s11.shapes.add_picture(str(bm_path), Inches(0.55), Inches(1.35), width=Inches(7.3))

    _add_card(
        s11, 8.05, 1.35, 4.7, 5.35,
        title="Phân tích Kết quả Thực nghiệm",
        bullets=[
            f"Insider Threat Detection: Static RBAC = {s_m['insider_recall']*100:.1f}% (0/{s_m['insider_total']}) vs AI-RBAC = {a_m['insider_recall']*100:.1f}% ({a_m['insider_caught']}/{a_m['insider_total']}).",
            f"Overall Recall tăng từ {s_m['recall']*100:.1f}% lên {a_m['recall']*100:.1f}%; F1-Score tăng từ {s_m['f1']*100:.1f}% lên {a_m['f1']*100:.1f}%.",
            f"False Positive Rate (FPR): {a_m['fpr']*100:.1f}% trên tập kiểm thử sạch (giảm thiểu gián đoạn nghiệp vụ).",
            "Lưu ý học thuật: Trong thực tế nhiều nhiễu (overtime đột xuất), FPR thường ở mức 2–5% và được xử lý mềm qua Step-up MFA thay vì khóa cứng.",
        ],
        title_color=CYAN, body_size=13,
    )
    _set_notes(
        s11,
        "[TV2 - 0:50] Trên 300 truy vấn kiểm thử, Static RBAC bỏ sót hoàn toàn 60/60 tấn công nội bộ đúng role (0% Insider Detection), "
        "trong khi AI-RBAC phát hiện 100% và nâng F1-Score từ 57.1% lên 100% với FPR = 0% trên tập giả lập. Em xin mời TV3 tiếp tục phần Case Study và Phản biện.",
    )

    # =========================================================================
    # SLIDE 12: CASE STUDY 1 - HEALTHCARE
    # =========================================================================
    s12 = prs.slides.add_slide(blank)
    _add_header_footer(s12, 12, total, "Case Study 1: Tổ chức Y tế Toàn cầu (Healthcare)", "Bảo vệ hồ sơ bệnh án điện tử (PHI) & Đáp ứng chuẩn HIPAA", "[TV3]")
    _add_card(
        s12, 0.6, 1.4, 3.85, 5.2,
        title="Bài toán & Thách thức",
        bullets=[
            "Hàng nghìn bác sĩ, y tá, nhân viên hành chính làm việc xoay ca liên tục.",
            "Quy định HIPAA yêu cầu bảo vệ nghiêm ngặt dữ liệu bệnh nhân nhạy cảm (PHI).",
            "Quản trị RBAC thủ công gây chậm trễ cấp quyền và rủi ro nhân sự hành chính xem nhầm hồ sơ bệnh án.",
        ],
        title_color=CORAL, body_size=13.5,
    )
    _add_card(
        s12, 4.73, 1.4, 3.85, 5.2,
        title="Giải pháp AI-Powered RBAC",
        bullets=[
            "Tự động gán quyền theo chức năng thực tế: Bác sĩ/Y tá truy cập PHI; Hành chính chỉ xem thông tin phi nhạy cảm.",
            "Giám sát thời gian đăng nhập, tần suất mở hồ sơ và hành vi xuất dữ liệu theo thời gian thực.",
            "Tự động cập nhật quyền khi điều dưỡng/bác sĩ luân chuyển khoa.",
        ],
        title_color=CYAN, body_size=13.5,
    )
    _add_card(
        s12, 8.86, 1.4, 3.87, 5.2,
        title="Giá trị Mang lại",
        bullets=[
            "Chặn sớm các hành vi tò mò xem lén hồ sơ (Insider Snooping).",
            "Duy trì tuân thủ HIPAA liên tục kèm nhật ký kiểm toán tự động.",
            "Giảm tải đáng kể công việc vận hành cho đội ngũ IT Helpdesk bệnh viện.",
        ],
        title_color=EMERALD, body_size=13.5,
    )
    _set_notes(
        s12,
        "[TV3 - 0:50] Tôi là TV3. Trong bài báo, Case Study đầu tiên là tổ chức Y tế toàn cầu: AI-RBAC tự động phân tách quyền giữa đội ngũ lâm sàng "
        "và hành chính, phát hiện hành vi xem trộm hồ sơ bệnh nhân trái ca trực và đảm bảo tuân thủ HIPAA.",
    )

    # =========================================================================
    # SLIDE 13: CASE STUDY 2 - FINANCE & INDUSTRY TOOLS
    # =========================================================================
    s13 = prs.slides.add_slide(blank)
    _add_header_footer(s13, 13, total, "Case Study 2: Tài chính Đa quốc gia & Công cụ Thực tế", "Tuân thủ SOX / PCI-DSS và đối chiếu các nền tảng IAM doanh nghiệp", "[TV3]")
    _add_card(
        s13, 0.6, 1.35, 5.6, 5.35,
        title="Tài chính Đa quốc gia (SOX & PCI-DSS)",
        bullets=[
            "Kiểm soát truy cập hệ thống giao dịch, báo cáo tài chính và dữ liệu thẻ khách hàng theo khu vực địa lý.",
            "Chuyên viên phân tích tài chính chỉ được xem báo cáo tổng hợp, bị hạn chế truy cập dữ liệu định danh khách hàng nếu không cần thiết.",
            "Ngăn chặn Privilege Escalation & Privilege Creep khi nhân sự thăng chức hoặc chuyển chi nhánh.",
            "Tích hợp cảnh báo thời gian thực cho SOC khi phát hiện xuất dữ liệu bất thường.",
        ],
        title_color=CYAN, body_size=13.5,
    )
    _add_card(
        s13, 6.45, 1.35, 6.28, 5.35,
        title="Đối chiếu Công cụ Doanh nghiệp Thực tế (Industry Mapping)",
        bullets=[
            "Microsoft Entra ID PIM & Access Reviews: Cấp quyền Just-In-Time (JIT) và tự động rà soát/thu hồi Privilege Creep.",
            "AWS IAM Access Analyzer: Phân tích lịch sử log (CloudTrail) để gợi ý chính sách Least Privilege.",
            "Okta Identity Threat Protection: Đánh giá Risk Score liên tục trong phiên (tương đồng Phase 2 & 3).",
            "Open Policy Agent (OPA): Tách lớp quyết định chính sách (PDP) cho hạ tầng Cloud-Native.",
        ],
        title_color=EMERALD, bg_color=CARD_ALT, body_size=13.5,
    )
    _set_notes(
        s13,
        "[TV3 - 0:55] Case Study thứ 2 về Tài chính đa quốc gia nhấn mạnh tuân thủ SOX, PCI-DSS và Separation of Duties. "
        "Ngoài bài báo, nhóm đối chiếu thêm 4 công cụ thực tế đang dùng rộng rãi: Entra ID PIM, AWS IAM Access Analyzer, Okta và OPA.",
    )

    # =========================================================================
    # SLIDE 14: CRITICAL REVIEW OF THE PAPER
    # =========================================================================
    s14 = prs.slides.add_slide(blank)
    _add_header_footer(s14, 14, total, "Đánh giá Phản biện Bài báo Gốc (Critical Review)", "Góc nhìn học thuật về đóng góp và khoảng trống cần bổ sung", "[TV3]")
    _add_card(
        s14, 0.6, 1.35, 5.9, 5.35,
        title="Điểm mạnh của Bài báo (Muppalaneni et al., 2025)",
        bullets=[
            "Tổng hợp mạch lạc vòng đời 3 pha của AI-Powered RBAC.",
            "Nhấn mạnh đúng các bài toán thực tiễn của doanh nghiệp: Privilege Creep, Least Privilege và Compliance Automation.",
            "Định hướng đúng xu thế hội tụ giữa AI-RBAC, IAM và Zero-Trust Architecture.",
        ],
        title_color=EMERALD, body_size=14,
    )
    _add_card(
        s14, 6.8, 1.35, 5.9, 5.35,
        title="3 Khoảng trống Lớn Nhóm đã Chỉ ra & Khắc phục",
        bullets=[
            "1. Thiếu kiến trúc & thuật toán cụ thể: Chỉ nêu chung 'ML/AI' → Nhóm đã cụ thể hóa bằng Isolation Forest + Risk Engine + Peer-Baseline.",
            "2. Không có thực nghiệm định lượng: Không có dataset hay chỉ số FPR/Recall → Nhóm đã tự xây PoC 300 benchmark requests để kiểm chứng.",
            "3. Trích dẫn chưa đồng đều: Một số nguồn trích dẫn lạc chủ đề (vd: ref [7] về CNN giao thông, ref [14–15] về HR tuyển dụng) → Báo cáo nhóm chuẩn hóa lại theo NIST RBAC & NIST SP 800-207.",
        ],
        title_color=CORAL, bg_color=CARD_ALT, body_size=13.5,
    )
    _set_notes(
        s14,
        "[TV3 - 0:55] Đây là phần phản biện quan trọng: bài báo gốc là conceptual paper nên thiếu thuật toán, thiếu số liệu thực nghiệm "
        "và có một số trích dẫn không sát chủ đề bảo mật. Nhóm đã chủ động khắc phục toàn bộ 3 khoảng trống này bằng PoC và chuẩn NIST.",
    )

    # =========================================================================
    # SLIDE 15: DEPLOYMENT CHALLENGES & MITIGATION
    # =========================================================================
    s15 = prs.slides.add_slide(blank)
    _add_header_footer(s15, 15, total, "Thách thức Triển khai Thực tế & Giải pháp Giảm thiểu", "Những rủi ro an toàn thông tin của chính hệ thống AI-RBAC", "[TV3]")
    _add_styled_table(
        s15, 0.6, 1.35, 12.1, 5.3,
        headers=["Thách thức / Rủi ro", "Tác động lên Doanh nghiệp", "Giải pháp Giảm thiểu Đề xuất"],
        rows=[
            ["False Positive (Chặn nhầm)", "Gián đoạn công việc khẩn cấp (vd: bác sĩ cấp cứu)", "Dùng ngưỡng phân tầng (Step-up MFA / Break-Glass) thay vì khóa cứng"],
            ["Thiếu giải thích (Black-box AI)", "Khó giải trình khi thanh tra tuân thủ HIPAA/SOX", "Tích hợp Explainable AI (XAI) xuất rõ lý do tăng điểm rủi ro"],
            ["Cold-Start (Nhân viên mới)", "Chưa có lịch sử hành vi để mô hình UEBA học", "Khởi tạo bằng Peer-Group Baseline theo phòng ban/chức danh"],
            ["Adversarial ML / Data Poisoning", "Kẻ tấn công 'tập huấn' hành vi độc hại thành bình thường", "Bảo vệ pipeline log toàn vẹn & kết hợp luật cứng SoD/RBAC"],
            ["Quyền riêng tư (Employee Privacy)", "Giám sát hành vi quá mức vi phạm luật lao động/GDPR", "Ẩn danh hóa đặc trưng hành vi & minh bạch chính sách giám sát"],
        ],
        col_widths=[3.1, 4.0, 5.0],
    )
    _set_notes(
        s15,
        "[TV3 - 0:55] Khi đưa AI vào kiểm soát truy cập, bản thân AI cũng tạo ra rủi ro: chặn nhầm bác sĩ đang cấp cứu, bài toán Cold-Start với nhân viên mới, "
        "hay nguy cơ Data Poisoning. Do đó cần kết hợp Step-up MFA, Break-Glass khẩn cấp, XAI và luật cứng SoD.",
    )

    # =========================================================================
    # SLIDE 16: CONCLUSION & Q&A
    # =========================================================================
    s16 = prs.slides.add_slide(blank)
    _add_header_footer(s16, 16, total, "Kết luận, Xu hướng Tương lai & Q&A", "Tổng kết đóng góp của nhóm và định hướng phát triển", "[All]")
    _add_card(
        s16, 0.6, 1.4, 5.9, 3.6,
        title="Tổng kết Đóng góp của Nhóm",
        bullets=[
            "Hệ thống hóa mô hình 3 pha AI-Powered RBAC gắn với chuẩn Zero Trust NIST SP 800-207 và Compliance.",
            "Xây dựng Demo PoC FinHealth hoàn chỉnh (Isolation Forest UEBA + XAI + Privilege Creep Auto-Revoke + Audit Trail).",
            "Chứng minh thực nghiệm: Phát hiện 100% Insider Threat mà Static RBAC bỏ sót.",
        ],
        title_color=EMERALD, body_size=13.5,
    )
    _add_card(
        s16, 6.8, 1.4, 5.9, 3.6,
        title="Xu hướng Phát triển Tương lai",
        bullets=[
            "Kết hợp RBAC + ABAC + Graph ML (Graph Role Mining) cho doanh nghiệp đa đám mây.",
            "Ứng dụng LLM/Copilot hỗ trợ SOC tổng hợp báo cáo kiểm toán & gợi ý chính sách ngôn ngữ tự nhiên.",
            "Tích hợp trực tiếp chuẩn Open Policy Agent (OPA) / Zanzibar trong hệ thống Microservices.",
        ],
        title_color=CYAN, body_size=13.5,
    )
    _add_card(
        s16, 0.6, 5.25, 12.1, 1.45,
        title="Cảm ơn Thầy/Cô và Các Bạn đã Lắng Nghe!",
        bullets=["Nhóm sẵn sàng trao đổi & giải đáp các câu hỏi phản biện (Q&A)."],
        title_color=AMBER, bg_color=CARD_ALT, body_size=16,
    )
    _set_notes(
        s16,
        "[All - 0:30] Tóm lại, AI-Powered RBAC không thay thế hoàn toàn RBAC mà nâng cấp RBAC từ tĩnh sang động theo nguyên tắc Zero Trust. "
        "Cảm ơn Thầy/Cô và các bạn đã lắng nghe, nhóm xin mời phần đặt câu hỏi Q&A.",
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent.parent
    out_pptx = project_root / "slides" / "AI_RBAC_Presentation.pptx"
    assets = project_root / "slides" / "assets"
    build_presentation(out_pptx, assets)
    print(f"Generated presentation: {out_pptx} ({out_pptx.stat().st_size:,} bytes)")
