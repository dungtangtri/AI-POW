# Đề cương Báo cáo Nghiên cứu (15–20 Trang)

**Tên đề tài**: *AI-Powered Role-Based Access Control (RBAC): Tự động hóa Thực thi Chính sách và Tăng cường Zero Trust trong Môi trường Doanh nghiệp*  
**Dựa trên bài báo gốc**: Rajendra Muppalaneni, Anil Chowdary Inaganti, Nischal Ravichandran, Sai Rama Krishna Nersu (2025). *"AI-Powered Role-Based Access Control (RBAC): Automating Policy Enforcement in Enterprise Environments"*. Journal of Advanced Computing Systems (JACS), Vol. 5(2), pp. 1–12. DOI: `10.69987/JACS.2025.50201`.

---

## Cấu trúc Chi tiết & Phân công Viết Bài

### Chương 1: Giới thiệu & Bài toán Quản trị Truy cập Doanh nghiệp (~3 trang) — **[Phụ trách: TV1]**
- **1.1 Bối cảnh chuyển dịch Cloud & IAM hiện đại**: Sự gia tăng dịch vụ đám mây, người dùng phân tán, dữ liệu nhạy cảm.
- **1.2 Cơ sở lý thuyết RBAC (NIST RBAC Model)**: User–Role Assignment (UA), Permission–Role Assignment (PA), nguyên tắc **Least Privilege** và **Separation of Duties (SoD)**.
- **1.3 Hạn chế của RBAC truyền thống ở quy mô doanh nghiệp**:
  - Bùng nổ vai trò (*Role Explosion*) & sai cấu hình thủ công (*misconfiguration*).
  - Thiếu nhận thức ngữ cảnh (*Context-blindness*: không xét thời gian, thiết bị, IP, khối lượng truy xuất).
  - Hiện tượng **Privilege Creep** (tích tụ đặc quyền dư thừa khi chuyển phòng ban/dự án).
- **1.4 Mục tiêu & Đóng góp của bài tập nhóm**.

### Chương 2: Phương pháp luận AI-Powered RBAC & Tích hợp Zero Trust (~4.5 trang) — **[Phụ trách: TV1]**
- **2.1 Tổng quan vòng đời 3 pha từ bài báo gốc**:
  - *Pha 1 — Role Definition & Policy Alignment*: Role Mining từ lịch sử truy cập & ánh xạ tuân thủ.
  - *Pha 2 — AI-Driven Policy Enforcement*: Giám sát thời gian thực, chặn/cảnh báo, Automated Audit Trails.
  - *Pha 3 — ML for Continuous Improvement*: Chu trình 6 bước (*Gather Data → Analyze → Detect Anomalies → Respond → Identify Privilege Creep → Adjust Roles & Optimize Policies*).
- **2.2 Cụ thể hóa kỹ thuật học máy cho từng bài toán**:
  - *Role Mining & Peer-Group Baseline* (Clustering / tần suất sử dụng nhóm đồng cấp).
  - *UEBA Anomaly Detection* (`Isolation Forest` trên chuỗi đặc trưng hành vi truy cập).
- **2.3 Tích hợp Kiến trúc Zero Trust (NIST SP 800-207)**:
  - Ánh xạ **Policy Enforcement Point (PEP)** & **Policy Decision Point (PDP)**.
  - Phản ứng phân tầng theo Risk Score: `ALLOW` / `STEP_UP_MFA` / `DENY_AND_ALERT`.
- **2.4 Đáp ứng chuẩn Tuân thủ (Compliance Mapping)**: Bảng ánh xạ kiểm soát cho **HIPAA, GDPR, SOX, PCI-DSS, SOC 2**.

### Chương 3: Thiết kế & Xây dựng Hệ thống Mô phỏng Demo PoC (~4 trang) — **[Phụ trách: TV2]**
- **3.1 Kịch bản doanh nghiệp giả lập *FinHealth Enterprise***: 18 nhân sự, 6 vai trò (`Doctor`, `Nurse`, `HR_Staff`, `Financial_Analyst`, `IT_Admin`, `Intern`), 6 nhóm tài nguyên gắn thẻ tuân thủ, 1.800 logs bình thường (30 ngày) và 3 trường hợp Privilege Creep.
- **3.2 Kiến trúc hệ thống & Luồng xử lý**: Chèn sơ đồ kiến trúc PEP/PDP + AI Risk Engine + Audit Logger.
- **3.3 Thiết kế mô hình `IsolationForest` & Risk Scoring có giải thích (XAI)**:
  - 9 đặc trưng đầu vào (thời gian `sin/cos`, ngoài giờ, cuối tuần, `device_trusted`, `ip_risk_score`, độ nhạy cảm tài nguyên, mức độ hành động, `log1p(records_requested)`).
  - Công thức kết hợp `Risk = min(1.0, 0.35 * ML_Score + 0.70 * Contextual_Risk)` và cơ chế xuất lý do XAI.
- **3.4 Bộ phát hiện Privilege Creep & Automated Audit Trail**: Thuật toán đối chiếu lịch sử sử dụng vs Peer Baseline và nút Auto-Revoke 1-click.

### Chương 4: Thực nghiệm, Case Study & Đánh giá Phản biện (~4.5 trang) — **[Phụ trách: TV3 + TV1]**
- **4.1 Kết quả thực nghiệm trên Demo PoC** *(TV2 cung cấp số liệu, TV3 phân tích)*:
  - Phân tích 3 kịch bản demo: A (Vi phạm RBAC), B (Insider Threat 03:00 AM đúng role), C (Step-up MFA).
  - Bảng & biểu đồ Benchmark trên 300 truy vấn: Static RBAC (`Insider Detection = 0%`, `F1 = 57.1%`) vs AI-Powered RBAC (`Insider Detection = 100%`, `F1 = 100%`, `FPR = 0%`).
  - Kết quả thu hồi Privilege Creep trên `u_hr_01`, `u_nurse_02`, `u_intern_01` (đưa quyền dư thừa về 0%).
- **4.2 Phân tích Case Study thực tế từ bài báo** *(TV3)*:
  - Case Study 1: Tổ chức Y tế toàn cầu (*HIPAA*, bảo vệ PHI).
  - Case Study 2: Định chế Tài chính đa quốc gia (*SOX, PCI-DSS*, phân quyền theo vùng & chức năng).
- **4.3 Đối chiếu với các giải pháp IAM doanh nghiệp thực tế** *(TV3)*: Microsoft Entra ID PIM/Access Reviews, AWS IAM Access Analyzer, Okta Identity Threat Protection, Open Policy Agent (OPA).
- **4.4 Đánh giá Phản biện khoa học & Thách thức triển khai** *(TV1)*:
  - Khoảng trống của bài báo gốc (thiếu thuật toán cụ thể, thiếu thực nghiệm, chất lượng trích dẫn không đồng đều — ví dụ ref [7] về CNN giao thông, ref [14–15] về tuyển dụng HR).
  - 5 rủi ro thực tế của AI-RBAC và giải pháp giảm thiểu: *False Positive (Break-Glass/Step-up MFA), Black-box AI (XAI), Cold-Start (Peer-Group Baseline), Adversarial ML/Data Poisoning (bảo vệ log & luật cứng SoD), Employee Privacy (ẩn danh hóa)*.

### Chương 5: Kết luận & Hướng phát triển (~1 trang) — **[Phụ trách: TV3]**
- Tổng kết kết quả đạt được và xu hướng tương lai (RBAC + ABAC + Graph Role Mining + LLM Policy Copilot + OPA).

---

## Tài liệu Tham khảo Chuẩn hóa (Thay thế/Bổ sung cho bài báo gốc)

> [!IMPORTANT]
> Khi viết báo cáo, nhóm giữ bài báo gốc làm tài liệu trung tâm [1] nhưng **bổ sung các nguồn chuẩn mực của NIST, IEEE, ACM** dưới đây để tăng tính học thuật và tránh dùng lại các trích dẫn lạc chủ đề trong bài gốc:

1. Muppalaneni, R., Inaganti, A. C., Ravichandran, N., & Nersu, S. R. K. (2025). *AI-Powered Role-Based Access Control (RBAC): Automating Policy Enforcement in Enterprise Environments*. Journal of Advanced Computing Systems (JACS), 5(2), 1–12. DOI: `10.69987/JACS.2025.50201`.
2. Ferraiolo, D. F., Sandhu, R., Gavrila, S., Kuhn, D. R., & Chandramouli, R. (2001). *Proposed NIST Standard for Role-Based Access Control*. ACM Transactions on Information and System Security (TISSEC), 4(3), 224–274.
3. Rose, S., Borchert, O., Mitchell, S., & Connelly, S. (2020). *Zero Trust Architecture (NIST Special Publication 800-207)*. National Institute of Standards and Technology.
4. Molloy, I., Chen, H., Li, T., Wang, Q., Li, N., Bertino, E., Calo, S., & Lobo, J. (2008). *Mining Roles with Semantic Meanings*. Proceedings of the 13th ACM Symposium on Access Control Models and Technologies (SACMAT), 21–30.
5. Liu, F. T., Ting, K. M., & Zhou, Z.-H. (2008). *Isolation Forest*. Proceedings of the 8th IEEE International Conference on Data Mining (ICDM), 413–422.
6. Mehmood, M., Amin, R., Muslam, M., Xie, J., & Aldabbas, H. (2023). *Privilege Escalation Attack Detection and Mitigation in Cloud Using Machine Learning*. IEEE Access, 11, 46561–46576.
7. Currey, J., McKinstry, R., Dadgar, A., & Gritter, M. (2020). *Informed Privilege-Complexity Trade-Offs in RBAC Configuration*. Proceedings of the 25th ACM SACMAT.
8. Alomari, M., Khan, H., Khan, S., et al. (2021). *Systematic Analysis of Artificial Intelligence-Based Platforms for Identifying Governance and Access Control*. Security and Communication Networks.
