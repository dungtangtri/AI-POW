# Ôn tập & Chuẩn bị Báo cáo Giữa kì — AI-Powered RBAC

Tài liệu tổng hợp toàn bộ nội dung cần trình bày, checklist chuẩn bị trước buổi báo cáo giữa kì, các khối kiến thức An toàn thông tin và kỹ thuật cốt lõi cần nắm vững, kịch bản demo trực tiếp và bộ câu hỏi phản biện cho nhóm 3 thành viên. Dự án dựa trên bài báo *AI-Powered Role-Based Access Control (RBAC): Automating Policy Enforcement in Enterprise Environments* (Muppalaneni et al., *JACS*, 02/2025) và được nâng cấp theo chuẩn Zero Trust **NIST SP 800-207**.

---

## 1. Báo cáo Tiến độ Giữa kì: Nhóm đã làm được gì & Kế hoạch Cuối kì

Trong buổi báo cáo giữa kì, giảng viên đánh giá hai yếu tố chính: nhóm đã tiến hành công việc đến đâu (có sản phẩm thực tế thay vì chỉ dịch tài liệu) và các thành viên có hiểu bản chất An toàn thông tin đằng sau hệ thống hay không. Nhóm chúng ta hiện đã hoàn thành **4 cột mốc quan trọng** vượt mức yêu cầu tóm tắt lý thuyết thông thường.

* **Phân tích và phản biện xong bài báo gốc**: Hệ thống hóa khung phương pháp luận 3 pha của AI-Powered RBAC, đồng thời chỉ ra 3 khoảng trống lớn của bài báo gốc (thiếu thuật toán cụ thể, không có thực nghiệm định lượng và một số trích dẫn lệch chủ đề) để chuẩn hóa lại theo **NIST RBAC** và **NIST SP 800-207 (Zero Trust)**.
* **Hoàn thành Demo PoC chạy thực tế (`FinHealth Enterprise`)**: Xây dựng mô phỏng doanh nghiệp Y tế và Tài chính (`app.py`) gồm 18 nhân sự, 6 vai trò, 1.800 logs truy cập trong 30 ngày, 5 chuẩn tuân thủ (`HIPAA`, `GDPR`, `SOX`, `PCI-DSS`, `SOC 2`). Hệ thống tích hợp đủ 4 module: `IsolationForest` UEBA, Zero-Trust Risk Scoring kèm Explainable AI (XAI), phát hiện/thu hồi **Privilege Creep** bằng một cú nhấp chuột, và **Audit Trail** tự động.
* **Kiểm thử tự động và có số liệu định lượng bước đầu**: Toàn bộ **8/8 unit tests** trong `tests/test_ai_rbac.py` đạt 100%. Trên bộ benchmark 300 truy vấn, Static RBAC bỏ sót 60/60 (**0%**) cuộc tấn công nội bộ đúng vai trò, trong khi AI-RBAC phát hiện **60/60 (100%)** với `FPR = 0%` trên tập kiểm thử sạch.
* **Hoàn thiện khung slide thuyết trình 16 trang**: File `slides/AI_RBAC_Presentation.pptx` đã tích hợp sẵn biểu đồ sinh từ dữ liệu PoC thực và lời dẫn chi tiết cho cả 3 thành viên.

Sau buổi giữa kì, lộ trình hoàn thiện cho **Cuối kì** của nhóm tập trung vào ba đầu việc chính để nâng chất lượng học thuật và tính thực tế của sản phẩm:

1. **Hoàn thiện Báo cáo nghiên cứu 15–20 trang** theo `docs/report_outline.md`, đi sâu phân tích 2 Case Study (Y tế – HIPAA và Tài chính – SOX/PCI-DSS) và đối chiếu các giải pháp IAM thương mại (Microsoft Entra ID PIM, AWS IAM Access Analyzer, Okta Identity Threat Protection, Open Policy Agent).
2. **Bổ sung kịch bản benchmark có nhiễu thực tế** (nhân viên làm thêm giờ đột xuất hoặc đi công tác) để đo lường rõ sự đánh đổi giữa tỷ lệ báo động giả (`FPR`) và độ nhạy phát hiện (`Recall`).
3. **Quay video demo dự phòng** (2–3 phút) và chạy tổng duyệt Q&A toàn nhóm trước buổi bảo vệ cuối kì.

---

## 2. Checklist Chuẩn bị Trước Buổi Giữa kì (Nhóm 3 Thành viên)

Đối với buổi báo cáo giữa kì có thời lượng ngắn (khoảng 5–7 phút trình bày + 2 phút demo + hỏi đáp), nhóm nên chọn lọc **9 slide trọng tâm** trong bộ 16 slide (`Slide 1, 3, 5, 6, 7, 8, 10, 11, 14`) để đảm bảo đi thẳng vào vấn đề, nêu bật phần đã làm được và dành thời gian chạy Demo trực tiếp.

Bảng dưới đây phân chia rõ nhiệm vụ chuẩn bị và phần trình bày cho từng thành viên trong buổi giữa kì:

| Thành viên | Vai trò | Slide phụ trách | Nội dung cần chuẩn bị & nắm chắc |
| :--- | :--- | :--- | :--- |
| **TV1** | Security Architect & Report Lead | Slide 1, 3, 5, 6 | Đặt vấn đề, 3 hạn chế RBAC tĩnh, 3 pha AI-RBAC, tích hợp Zero Trust (PEP/PDP) & 5 chuẩn tuân thủ. |
| **TV2** | AI/ML & PoC Developer | Slide 7, 8, 10, 11 | Kiến trúc `FinHealth`, `IsolationForest`, công thức Risk Score/XAI, chạy Live Demo 3 kịch bản & giải thích Benchmark. |
| **TV3** | Case Study, Evaluation & Slide Lead | Slide 14 (+ hỗ trợ Q&A) | Phản biện 3 khoảng trống của bài gốc, thách thức triển khai thực tế, đối chiếu Entra ID PIM/AWS IAM/Okta/OPA, điều phối slide. |

Trước khi bước vào phòng báo cáo hoặc chia sẻ màn hình, cả nhóm cần rà soát kỹ danh sách kiểm tra kỹ thuật sau để tránh sự cố mất thời gian:

* **Kiểm tra môi trường chạy Demo PoC**: Chạy thử trước `.venv/bin/pytest -v tests/test_ai_rbac.py` và mở sẵn `.venv/bin/streamlit run app.py` trên trình duyệt (để sẵn Tab 1 ở chế độ toàn màn hình, phông chữ dễ nhìn).
* **Kiểm tra bộ Slide**: Mở sẵn `slides/AI_RBAC_Presentation.pptx` ở chế độ Presenter View (nếu trình chiếu 2 màn hình) để xem được Speaker Notes tiếng Việt; kiểm tra lại hai biểu đồ ở Slide 9 và Slide 11 hiển thị sắc nét.
* **Chuẩn bị phương án dự phòng**: Nếu mạng trường yếu hoặc máy chiếu gặp sự cố, TV2 mở sẵn terminal và ảnh biểu đồ trong `slides/assets/` để minh họa kết quả benchmark và privilege creep mà không bị gián đoạn.

---

## 3. Kiến thức Nền tảng An toàn Thông tin Bắt buộc Phải Nắm

Giảng viên môn An toàn thông tin sẽ kiểm tra xem bạn có hiểu đúng các khái niệm cốt lõi thay vì nói chung chung về AI hay không. Phần này hệ thống lại những định nghĩa và cơ chế nền tảng bắt buộc phải thuộc lòng.

### 3.1 Hạn chế của RBAC Truyền thống & Nguyên tắc Bảo mật Cốt lõi

Role-Based Access Control (RBAC) truyền thống gán quyền cho vai trò (*Role*) rồi gán vai trò cho người dùng (*User*). Mô hình này vận hành tốt ở quy mô nhỏ nhưng bộc lộ **3 lỗ hổng nghiêm trọng** khi doanh nghiệp mở rộng lên Cloud:

* **Role Explosion & Misconfiguration**: Số lượng dịch vụ và nhân sự tăng nhanh khiến quản trị viên phải tạo hàng trăm vai trò chi li và cập nhật thủ công, dẫn tới sai cấu hình hoặc cấp thừa quyền.
* **Mù ngữ cảnh (Context-blindness)**: RBAC tĩnh chỉ trả lời câu hỏi "Ai có quyền làm gì?" tại thời điểm cấu hình, hoàn toàn bỏ qua ngữ cảnh lúc truy cập (thời điểm 03:00 sáng, thiết bị lạ chưa quản lý, địa chỉ IP rủi ro cao, hoặc tải xuống hàng loạt dữ liệu).
* **Privilege Creep (Tích tụ đặc quyền)**: Khi nhân viên luân chuyển phòng ban, tham gia dự án mới hoặc thăng chức, quyền mới được cấp thêm nhưng quyền cũ thường bị quên thu hồi. Điều này làm phình bề mặt tấn công (*Attack Surface*) cho mối đe dọa nội bộ.

Để khắc phục các lỗ hổng trên, toàn bộ thiết kế AI-RBAC phải bám sát hai nguyên tắc vàng của bảo mật hệ thống: **Least Privilege** (chỉ cấp đúng lượng quyền tối thiểu cần thiết cho công việc hiện tại) và **Separation of Duties — SoD** (tách biệt các quyền xung đột cho nhiều cá nhân khác nhau nhằm chống gian lận, ví dụ một người có quyền sửa hồ sơ nhân sự/lương không được đồng thời giữ quyền xuất dữ liệu giao dịch tài chính).

### 3.2 Vòng đời 3 Pha của AI-Powered RBAC & Tích hợp Zero Trust (NIST SP 800-207)

Bài báo gốc chia giải pháp AI-Powered RBAC thành một chu trình 3 pha liên hoàn: **Pha 1 (Role Definition & Policy Alignment)** khai phá vai trò từ dữ liệu lịch sử và đồng bộ chính sách tuân thủ; **Pha 2 (AI-Driven Policy Enforcement)** giám sát phiên làm việc theo thời gian thực để chặn vi phạm và sinh nhật ký kiểm toán; **Pha 3 (ML Continuous Improvement)** học liên tục từ hành vi người dùng để phát hiện bất thường và dọn dẹp Privilege Creep.

Nhóm đã nâng cấp khung lý thuyết này bằng cách ánh xạ trực tiếp vào kiến trúc **Zero Trust (NIST SP 800-207)** với nguyên tắc *"Never Trust, Always Verify"*: không tin cậy mặc định bất kỳ người dùng hay thiết bị nào kể cả khi đã ở trong mạng nội bộ. Trong kiến trúc này, mọi truy vấn đều đi qua **PEP (Policy Enforcement Point)** đóng vai trò cổng kiểm soát thực thi, hỏi ý kiến **PDP (Policy Decision Point)** — bộ não kết hợp giữa luật RBAC/SoD tĩnh và điểm rủi ro từ mô hình AI — trước khi mở quyền truy cập dữ liệu.

Bên cạnh kiểm soát truy cập, hệ thống gắn thẻ trực tiếp các chuẩn tuân thủ lên từng nhóm tài nguyên để phục vụ kiểm toán tự động, như tổng hợp trong bảng sau:

| Chuẩn tuân thủ | Lĩnh vực áp dụng | Tài nguyên bảo vệ trong PoC | Yêu cầu kiểm soát chính |
| :--- | :--- | :--- | :--- |
| **HIPAA** | Y tế & Chăm sóc sức khỏe | `patient_records`, `non_sensitive_patient_info` | Bảo vệ hồ sơ bệnh án điện tử (PHI), chống xem trộm trái ca trực |
| **GDPR** | Dữ liệu cá nhân / Nhân sự | `employee_hr_data` | Giới hạn truy cập dữ liệu định danh nhân viên, phát hiện xuất dữ liệu hàng loạt |
| **SOX** | Quản trị & Báo cáo tài chính | `financial_reports`, `client_transactions` | Áp dụng Separation of Duties (SoD) và lưu vết kiểm toán toàn vẹn |
| **PCI-DSS** | Thanh toán & Dữ liệu thẻ | `client_transactions` | Kiểm soát chặt quyền xuất giao dịch nhạy cảm và xác thực MFA |
| **SOC 2** | Vận hành & Hạ tầng Cloud | `system_configs` | Giám sát mọi thay đổi cấu hình hệ thống và lưu vết không thể chối bỏ |

---

## 4. Kiến thức Kỹ thuật Demo PoC (`FinHealth Enterprise`)

Phần này giúp bạn (đặc biệt là TV2 và người trả lời phản biện kỹ thuật) giải thích mạch lạc cách mã nguồn hoạt động khi giảng viên mở xem code hoặc hỏi sâu về mô hình Machine Learning.

### 4.1 Mô hình `IsolationForest` UEBA & 9 Đặc trưng Đầu vào

Trong `src/ml_engine.py`, nhóm lựa chọn thuật toán **Isolation Forest** (150 cây, `contamination = 0.05`, `random_state = 42`) thay vì các mô hình học sâu có giám sát vì ba lý do thực tế: (1) doanh nghiệp thực tế có rất nhiều log truy cập bình thường nhưng cực kỳ khan hiếm nhãn tấn công, nên mô hình học không giám sát (*unsupervised*) phù hợp hơn cả; (2) tốc độ suy luận tính bằng mili-giây, đáp ứng kiểm soát truy cập **thời gian thực**; (3) dễ kết hợp với trọng số ngữ cảnh tường minh để giải thích quyết định.

Mô hình trích xuất **9 đặc trưng hành vi** cho mỗi yêu cầu truy cập: `hour_sin` và `hour_cos` (mã hóa chu kỳ 24 giờ), `is_off_hours` (trước 7h hoặc từ 20h trở đi), `is_weekend`, `device_trusted` (thiết bị có được quản lý tin cậy hay không), `ip_risk_score`, `resource_sensitivity`, `action_severity` (`read = 0.20`, `write = 0.50`, `export = 0.85`, `delete = 1.00`), và `log1p(records_requested)`. Điểm bất thường thô từ hàm quyết định được chuẩn hóa về đoạn `[0.0, 1.0]` dựa trên phân vị P10–P99 của tập huấn luyện 1.800 logs bình thường.

### 4.2 Công thức Chấm điểm Rủi ro, 3 Ngưỡng Quyết định & Explainable AI (XAI)

Trong `src/policy_engine.py`, lớp kiểm tra quyền RBAC tĩnh và xung đột SoD luôn chạy trước; nếu người dùng không có quyền hợp lệ, hệ thống chặn ngay lập tức. Nếu hợp lệ về mặt Role tĩnh, hệ thống mới tính **Contextual Risk** từ 5 tín hiệu Zero Trust (ngoài giờ `+0.20`, thiết bị lạ `+0.25`, IP rủi ro cao `>= 0.60` cộng `+0.25` hoặc trung bình `0.35–0.59` cộng `+0.12`, xuất/xóa hàng loạt `>= 100` bản ghi cộng `+0.20`, thiếu MFA trên tài nguyên nhạy cảm `>= 0.80` cộng `+0.10`) và tính điểm tổng hợp theo công thức:

`Risk = min(1.0, 0.35 × ML_Score + 0.70 × Contextual_Risk)`

Dựa trên giá trị `Risk`, cổng thực thi PEP áp dụng 3 mức phản ứng phân tầng kèm danh sách lý do **Explainable AI (XAI)** giải thích từng yếu tố đóng góp để kiểm toán viên có thể kiểm tra lại:

* **`ALLOW` (`Risk < 0.40`)**: Hành vi khớp hồ sơ bình thường và bối cảnh an toàn.
* **`STEP_UP_MFA` (`0.40 <= Risk < 0.70`)**: Rủi ro trung bình (ví dụ bác sĩ trực tối qua Wi-Fi ngoài chưa MFA) — yêu cầu xác thực đa yếu tố bổ sung thay vì khóa cứng gây gián đoạn nghiệp vụ.
* **`DENY_AND_ALERT` (`Risk >= 0.70`)**: Rủi ro nghiêm trọng — chặn ngay lập tức và phát cảnh báo tới đội ngũ SOC.

### 4.3 Phát hiện Privilege Creep & Kết quả Thực nghiệm Benchmark

Module `PrivilegeCreepAnalyzer` đối chiếu tập quyền đang được gán trên từng tài khoản với hai nguồn: **(1) tập quyền thực sự được sử dụng trong 30 ngày logs** và **(2) chuẩn nhóm đồng cấp (*Peer-Group Baseline*)** gồm những quyền được ít nhất 50% đồng nghiệp cùng vai trò sử dụng. Hệ thống phát hiện chính xác **3 tài khoản dư thừa quyền** do lịch sử luân chuyển nội bộ (`u_hr_01` từ Finance sang HR còn giữ quyền `financial_reports` và `client_transactions`; `u_nurse_02` từng hỗ trợ IT còn giữ `system_configs`; `u_intern_01` chuyển từ HR còn giữ `employee_hr_data`) và cho phép thu hồi về 0% bằng một nút bấm.

Biểu đồ 1: Phát hiện và Thu hồi Privilege Creep

Khi đánh giá trên **300 truy vấn kiểm thử** (200 truy vấn hợp lệ, 40 vi phạm RBAC tĩnh, 60 tấn công nội bộ/chiếm đoạt tài khoản có Role hợp lệ), **Static RBAC** chỉ đạt Overall Recall `40.0%`, F1-Score `57.1%` và bỏ sót hoàn toàn **0/60 (0.0%)** tấn công nội bộ đúng vai trò. Ngược lại, **AI-Powered RBAC** bắt được **60/60 (100.0%)** Insider Threat và **40/40 (100.0%)** vi phạm RBAC, nâng Overall Recall và F1-Score lên **100.0%** với `FPR = 0.0%` trên tập mô phỏng sạch. Khi trình bày số liệu này, nhóm cần lưu ý thẳng thắn rằng trong môi trường doanh nghiệp thật có nhiễu (tăng ca, công tác đột xuất), `FPR` thường nằm ở mức **2–5%** và được xử lý mềm qua cơ chế `STEP_UP_MFA`.

Biểu đồ 2: So sánh Hiệu năng Static RBAC vs AI-Powered RBAC

---

## 5. Kịch bản Demo Trực tiếp 2–3 Phút (Thứ tự Bấm Chi tiết)

Khi đến phần Demo (Slide 10), TV2 khởi chạy lệnh `.venv/bin/streamlit run app.py` (tất cả chạy offline, tự động huấn luyện lại mô hình trong chưa tới 2 giây) và thực hiện lần lượt đúng 5 thao tác sau:

1. **Tab 1 — Bấm nút `Kịch bản A: Vi phạm RBAC`**: `Intern` (`u_intern_02`) cố tình xuất dữ liệu `client_transactions` (`SOX/PCI-DSS`). Cả Static RBAC và AI-RBAC đều báo đỏ **`DENY_AND_ALERT`** ngay tại lớp RBAC.
2. **Tab 1 — Bấm nút `Kịch bản B: Insider 03:00` (Điểm nhấn ăn tiền nhất)**: `Financial_Analyst` (`u_fin_01`) — người *có đầy đủ quyền hợp lệ* — truy cập lúc 03:00 sáng từ thiết bị chưa xác thực, IP nước ngoài rủi ro `0.92`, yêu cầu xuất 800 bản ghi giao dịch khách hàng. Chỉ rõ cho giảng viên thấy **Static RBAC báo xanh `ALLOW` (bỏ sót hoàn toàn)**, trong khi **AI-RBAC báo đỏ `DENY_AND_ALERT`** với Risk Score trên 90% và danh sách lý do XAI tường minh.
3. **Tab 1 — Bấm nút `Kịch bản C: Step-up MFA`**: `Doctor` (`u_doc_01`) trực tối lúc 21:30 trên laptop tin cậy nhưng qua Wi-Fi quán cà phê (`ip_risk_score = 0.45`), chưa xác thực MFA. Hệ thống trả về màu vàng **`STEP_UP_MFA`**, minh họa khả năng cân bằng giữa bảo mật và tính sẵn sàng trong y tế.
4. **Tab 2 — `Privilege Creep & Role Mining`**: Chỉ vào biểu đồ so sánh quyền được cấp và quyền thực tế sử dụng của 3 tài khoản `u_hr_01`, `u_nurse_02`, `u_intern_01`, sau đó bấm **"Auto-Revoke tất cả quyền dư thừa"** để đưa chỉ số tuân thủ Least Privilege lên **100%**.
5. **Tab 3 — `Compliance & Audit Trails`**: Lọc theo chuẩn `SOX` hoặc `HIPAA` để chứng minh mọi quyết định truy cập và sự kiện thu hồi quyền đều tự động ghi vết kiểm toán và có thể tải xuống CSV.

---

## 6. Phản biện Khoa học & Thách thức Triển khai Thực tế

Đây là phần giúp bài báo cáo của nhóm vượt trội về tư duy nghiên cứu. Thay vì tiếp nhận thụ động bài báo gốc (*Muppalaneni et al., 2025*), nhóm chỉ ra **3 khoảng trống khoa học** của bài báo: (1) chỉ gọi tên chung chung "AI/ML" mà thiếu kiến trúc thuật toán hay công thức cụ thể; (2) là bài tổng quan khái niệm (*conceptual survey*) nên hoàn toàn thiếu tập dữ liệu và số liệu thực nghiệm; (3) chất lượng tài liệu tham khảo chưa đồng đều, có nguồn bị lệch chủ đề (như ref [7] về phát hiện vi phạm tốc độ bằng CNN+IoT, hay ref [14–15] về AI trong tuyển dụng nhân sự).

Đồng thời, khi đưa AI-Powered RBAC vào vận hành doanh nghiệp thực tế, bản thân công nghệ AI cũng mang lại **5 rủi ro an toàn thông tin** cần có biện pháp phòng ngừa tương ứng:

| Rủi ro triển khai thực tế | Hệ quả đối với doanh nghiệp | Giải pháp giảm thiểu đề xuất |
| :--- | :--- | :--- |
| **False Positive (Chặn nhầm)** | Gây gián đoạn nghiệp vụ khẩn cấp (vd: bác sĩ cấp cứu ban đêm) | Dùng vùng đệm `STEP_UP_MFA` và cơ chế khẩn cấp **Break-Glass** có hậu kiểm |
| **Black-box AI (Thiếu giải thích)** | Không giải trình được lý do từ chối quyền khi thanh tra HIPAA/SOX | Bắt buộc xuất lý do **Explainable AI (XAI)** gắn với từng trọng số ngữ cảnh |
| **Cold-Start (Nhân viên mới)** | Chưa có lịch sử hành vi nên mô hình UEBA dễ đánh giá sai | Khởi tạo hồ sơ ban đầu bằng **Peer-Group Baseline** theo phòng ban/vai trò |
| **Adversarial ML / Data Poisoning** | Kẻ nội bộ cố ý tạo thói quen bất thường dần dần để đánh lừa mô hình | Đặt **luật cứng RBAC & SoD đứng trước AI**, bảo vệ log huấn luyện chỉ ghi thêm (*append-only*) |
| **Employee Privacy (Quyền riêng tư)** | Giám sát hành vi quá mức có thể vi phạm quy định bảo vệ dữ liệu GDPR | Chỉ thu thập metadata phiên truy cập kỹ thuật, ẩn danh hóa ID và minh bạch chính sách |

---

## 7. Top 8 Câu hỏi Phản biện Giữa kì & Lộ trình Ôn tập Nhanh 30 Phút

Dưới đây là 8 câu hỏi giảng viên thường hỏi nhất ở buổi giữa kì kèm hướng trả lời ngắn gọn, súc tích và phân công người phụ trách trả lời:

1. **[TV1] AI-RBAC có thay thế hoàn toàn RBAC truyền thống không?** Không; RBAC và SoD vẫn là lớp luật cứng nền tảng đứng trước để giới hạn quyền tối đa theo chức danh, còn AI bổ sung lớp kiểm soát động theo ngữ cảnh Zero Trust và dọn dẹp Privilege Creep.
2. **[TV1] Tại sao nhóm gắn thêm NIST SP 800-207 (Zero Trust) vào bài báo gốc?** Vì bài báo gốc chỉ nhắc Zero Trust ở phần xu hướng tương lai; việc ánh xạ thành kiến trúc **PEP / PDP** giúp cụ thể hóa luồng kiểm tra rủi ro mọi lúc mọi nơi ngay cả với tài khoản đúng Role.
3. **[TV2] Vì sao PoC chọn `IsolationForest` thay vì Deep Learning (LSTM/Autoencoder)?** Doanh nghiệp có nhiều log bình thường nhưng rất ít nhãn tấn công nên học không giám sát phù hợp hơn; độ trễ suy luận tính bằng mili-giây đáp ứng kiểm tra thời gian thực và dễ kết hợp XAI.
4. **[TV2] Tại sao Benchmark đạt 100% Recall và 0% FPR? Có bị quá lý tưởng không?** Nhóm minh bạch đây là tập kiểm thử mô phỏng sạch (*synthetic benchmark*) tách biệt rõ tấn công nửa đêm với giờ hành chính; trong thực tế có nhiễu tăng ca/công tác nên FPR thường 2–5% và sẽ được nhóm bổ sung thử nghiệm có nhiễu ở giai đoạn cuối kì.
5. **[TV2] Nếu bác sĩ cấp cứu lúc 02:00 sáng thì hệ thống có chặn nhầm không?** Nếu bác sĩ dùng thiết bị quản lý tin cậy trong mạng bệnh viện, điểm rủi ro nằm ở ngưỡng trung bình nên hệ thống chỉ đòi **Step-up MFA** (vân tay/OTP) chứ không khóa cứng, kết hợp cơ chế **Break-Glass** trong tình huống sinh tử.
6. **[TV2] Quyền ít dùng theo mùa vụ (vd kiểm toán cuối năm) có bị xóa nhầm là Privilege Creep không?** PoC kết hợp hai tín hiệu (không dùng 30 ngày và lệch Peer-Group Baseline); trong doanh nghiệp thực tế các quyền mùa vụ sẽ được chuyển sang cơ chế cấp phát tạm thời **Just-In-Time (JIT)** như Microsoft Entra ID PIM.
7. **[TV1] Làm sao chống tấn công đầu độc mô hình AI (Data Poisoning)?** Kết hợp 3 lớp phòng thủ: luật cứng RBAC & SoD luôn đứng trước (AI không bao giờ cấp vượt quyền Role), lưu log huấn luyện ở dạng chỉ ghi thêm (*immutable/append-only*) và kiểm duyệt mẫu trước khi retrain.
8. **[TV3] So với công cụ thương mại như AWS IAM Access Analyzer hay Entra ID PIM thì PoC này liên hệ thế nào?** Các sản phẩm thương mại hiện thực hóa từng mảnh của vòng đời này (AWS IAM Access Analyzer gợi ý Least Privilege, Entra ID PIM cấp JIT chống Privilege Creep, Okta ITP chấm điểm rủi ro phiên); PoC của nhóm mô phỏng khép kín cả 3 pha trên cùng một nền tảng thống nhất.

### Lộ trình Ôn tập Nhanh 30 Phút Trước Giờ Báo cáo

* **10 phút đầu**: Mỗi thành viên đọc kỹ Mục 1 (thành quả nhóm đã làm), Mục 3 (định nghĩa RBAC, Least Privilege, SoD, 3 pha AI-RBAC, PEP/PDP, 5 chuẩn tuân thủ) và Mục 6 (3 điểm yếu bài báo gốc).
* **10 phút giữa**: Mở `.venv/bin/streamlit run app.py` bấm thử một lượt Kịch bản A → B → C → Auto-Revoke → Audit Trail để quen tay và chắc chắn không vấp khi chia sẻ màn hình.
* **10 phút cuối**: Ba thành viên hỏi đáp chéo 8 câu phản biện ở Mục 7 và khớp thời gian chuyển giao giữa TV1 → TV2 → TV3 đúng 7–8 phút.
