# Bộ 10 Câu hỏi Phản biện & Gợi ý Trả lời Chuẩn An toàn Thông tin

> **Phân công trả lời khi thuyết trình**:
> - **TV1**: Câu 1, 2, 7, 10 (Kiến trúc RBAC, Zero Trust, Compliance, Privacy).
> - **TV2**: Câu 3, 4, 5, 6 (Thuật toán ML, Risk Threshold, Benchmark, Privilege Creep).
> - **TV3**: Câu 8, 9 (So sánh công cụ thực tế, Phản biện bài báo gốc & Vận hành doanh nghiệp).

---

### Câu 1 [TV1]: AI-Powered RBAC có thay thế hoàn toàn RBAC truyền thống không, hay khác gì với ABAC (Attribute-Based Access Control)?
**Trả lời gợi ý**:
Không thay thế mà là **bổ sung và nâng cấp**. RBAC truyền thống vẫn đóng vai trò nền tảng xác định quyền hạn theo chức danh (*Role-Permission*) và đảm bảo tuân thủ các quy định cứng như **Separation of Duties (SoD)**. AI-Powered RBAC bổ sung thêm lớp phân tích hành vi (*UEBA*) và đánh giá ngữ cảnh theo tinh thần **ABAC / Zero Trust** (thời gian, thiết bị, IP, khối lượng dữ liệu) để ra quyết định động thay vì chỉ dựa vào quyền tĩnh.

### Câu 2 [TV1]: Tại sao nhóm lại gắn thêm Zero Trust (NIST SP 800-207) vào bài báo gốc?
**Trả lời gợi ý**:
Bài báo gốc nhắc tới Zero Trust ở phần Xu hướng tương lai (Mục 5.2) nhưng chưa ánh xạ vào kiến trúc kỹ thuật. Khi đưa vào **NIST SP 800-207**, nhóm làm rõ được vai trò của **PEP (Policy Enforcement Point)** và **PDP (Policy Decision Point)**: mọi truy cập (kể cả đã có role hợp lệ) đều phải qua PDP chấm điểm rủi ro theo ngữ cảnh trước khi mở cổng dữ liệu.

### Câu 3 [TV2]: Tại sao PoC chọn `Isolation Forest` thay vì Deep Learning (LSTM / Autoencoder)?
**Trả lời gợi ý**:
Có 3 lý do thực tế: (1) Trong doanh nghiệp thường chỉ có sẵn dữ liệu log bình thường và **rất ít nhãn tấn công**, `IsolationForest` là thuật toán học không giám sát (*unsupervised*) xử lý cực tốt dữ liệu dạng bảng; (2) Độ trễ suy luận rất thấp (vài mili-giây), phù hợp kiểm tra truy cập **thời gian thực**; (3) Kết hợp với ngữ cảnh tường minh giúp giải thích được lý do (XAI) dễ hơn so với mạng nơ-ron sâu.

### Câu 4 [TV2]: Trong Benchmark, vì sao AI-RBAC đạt 100% Recall và 0% FPR? Liệu mô hình có bị overfitting hay quá lý tưởng?
**Trả lời gợi ý**:
Nhóm hoàn toàn minh bạch: bộ 300 truy vấn là **dữ liệu mô phỏng tổng hợp (synthetic benchmark)** trong đó các kịch bản Insider Anomaly được thiết kế tách biệt rõ ở khung 01:00–04:30 sáng, thiết bị lạ, IP rủi ro cao và export hàng loạt. Trong môi trường doanh nghiệp thực tế có nhiều nhiễu (nhân viên làm thêm giờ hoặc đi công tác), tỷ lệ False Positive thường rơi vào **2–5%**. Để không gây gián đoạn nghiệp vụ, hệ thống dùng ngưỡng **Step-up MFA (`0.40–0.69`)** thay vì khóa cứng ngay lập tức.

### Câu 5 [TV2]: Nếu bác sĩ cần truy cập hồ sơ bệnh nhân lúc 02:00 sáng trong ca cấp cứu từ thiết bị di động thì hệ thống có chặn nhầm không?
**Trả lời gợi ý**:
Nếu bác sĩ dùng thiết bị quản lý tin cậy (`device_trusted=True`) trong mạng nội bộ bệnh viện, điểm rủi ro chỉ tăng ở yếu tố ngoài giờ (`+0.20` + ML score), nằm dưới ngưỡng `0.70`, nên hệ thống chỉ yêu cầu **Step-up MFA** (xác thực vân tay/OTP) chứ không chặn cứng. Ngoài ra, trong y tế thực tế còn kết hợp cơ chế **"Break-Glass" (Truy cập khẩn cấp)** cho phép vượt qua rào cản tạm thời kèm cảnh báo tức thời và kiểm toán hậu kiểm bắt buộc.

### Câu 6 [TV2]: Thuật toán phát hiện Privilege Creep hoạt động thế nào nếu một quyền rất ít khi dùng (ví dụ kiểm toán cuối năm) nhưng vẫn hợp pháp?
**Trả lời gợi ý**:
Đây là hạn chế nếu chỉ nhìn vào cửa sổ 30 ngày. Trong PoC, nhóm kết hợp 2 tín hiệu: (1) quyền **không sử dụng** trong 30 ngày VÀ (2) đối chiếu với **Peer-Group Baseline** (nhóm đồng cấp cùng Role). Với các quyền hợp pháp theo mùa vụ (năm/quý), giải pháp thực tế là áp dụng **Just-In-Time (JIT) Access** như trong Microsoft Entra ID PIM — thu hồi quyền thường trực và chỉ cấp tạm thời trong vài giờ khi cần thực hiện tác vụ.

### Câu 7 [TV1]: Làm sao phòng chống tấn công vào chính hệ thống AI (Adversarial ML / Data Poisoning)?
**Trả lời gợi ý**:
Kẻ tấn công nội bộ có thể cố ý truy cập trái giờ từ từ để "đầu độc" dữ liệu huấn luyện khiến AI coi đó là bình thường. Biện pháp phòng thủ gồm 3 lớp: (1) **Luật cứng RBAC & SoD luôn đứng trước AI** (AI không bao giờ được cấp quyền vượt quá danh sách RBAC/SoD cho phép); (2) Bảo vệ tính toàn vẹn của kho log huấn luyện (*immutable / append-only audit logs*); (3) Rà soát thủ công các mẫu dữ liệu mới trước khi retrain mô hình.

### Câu 8 [TV3]: So với các công cụ thương mại như AWS IAM Access Analyzer hay Microsoft Entra ID PIM thì hướng tiếp cận này đứng ở đâu?
**Trả lời gợi ý**:
Các công cụ thương mại lớn thực chất chính là hiện thực hóa ở quy mô sản phẩm của các ý tưởng trong bài báo: **AWS IAM Access Analyzer** giải quyết bài toán gợi ý Least Privilege từ lịch sử log (Pha 1 & Pha 3); **Entra ID PIM** giải quyết Privilege Creep bằng Just-In-Time; **Okta Identity Threat Protection** thực hiện đánh giá rủi ro liên tục trong phiên (Pha 2). PoC của nhóm mô phỏng thu nhỏ trọn vẹn chuỗi khép kín này trên một nền tảng thống nhất để dễ kiểm chứng.

### Câu 9 [TV3]: Điểm yếu lớn nhất của bài báo gốc là gì và nhóm đã cải thiện thế nào?
**Trả lời gợi ý**:
Bài báo gốc là *conceptual survey* nên có 3 điểm yếu: (1) chỉ nói chung chung "AI/ML" mà không chỉ rõ thuật toán và công thức; (2) hoàn toàn không có thực nghiệm hay số liệu kiểm chứng; (3) có một số trích dẫn chưa chuẩn xác về mặt chủ đề (như ref [7] về CNN giao thông, ref [14–15] về AI tuyển dụng). Nhóm đã khắc phục cả 3 điểm này bằng PoC cụ thể, số liệu benchmark 300 requests, phần phản biện rủi ro triển khai và chuẩn hóa danh mục tham khảo theo NIST/IEEE/ACM.

### Câu 10 [TV1]: Giám sát hành vi người dùng (UEBA) liên tục có vi phạm quyền riêng tư nhân viên theo GDPR không?
**Trả lời gợi ý**:
Có nguy cơ nếu thu thập quá mức dữ liệu cá nhân. Để tuân thủ GDPR khi triển khai UEBA, doanh nghiệp chỉ nên thu thập **metadata kỹ thuật liên quan trực tiếp đến bảo mật phiên truy cập** (thời gian, mã tài nguyên, loại hành động, trạng thái thiết bị, điểm rủi ro IP), không giám sát nội dung giao tiếp cá nhân, ẩn danh hóa ID người dùng khi phân tích tổng hợp và công khai minh bạch chính sách giám sát an ninh trong nội quy lao động.
