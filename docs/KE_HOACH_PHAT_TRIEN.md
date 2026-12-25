# Kế hoạch phát triển hệ thống ERP (Odoo 20 Community)

> Tài liệu tổng hợp toàn bộ chức năng mục tiêu cho 3 phân hệ **Quản lý văn bản – Quản lý khách hàng – Quản lý nhân sự**, kèm phân quyền đề xuất và thứ tự thực hiện. Đánh dấu ☑ ở cột "Chọn" cho các mục ưu tiên làm trước.

- **Trạng thái hiện tại**: ✅ đã có · 🟡 có một phần · ⬜ chưa có
- **Cập nhật lần cuối**: 21/12/2026
- **Nền tảng**: Odoo 20 Community, PostgreSQL 16, WSL Ubuntu
- **Tham chiếu**: Nghị định 30/2020/NĐ-CP (công tác văn thư), Bộ luật Lao động 2019, tài liệu Odoo 20 (Documents, Sign, CRM, Employees), bộ chức năng của VNPT eOffice, FPT.eOffice, MISA, Base.vn, HubSpot/Salesforce, SAP SuccessFactors/Workday.

---

## A. QUẢN LÝ VĂN BẢN (VB)

### A1. Tiếp nhận & số hóa

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| VB-01 | Upload/kéo-thả nhiều file, lưu attachment | ✅ |
| VB-02 | OCR PDF & ảnh | ✅ (đồng bộ; cần thêm hàng đợi nền) |
| VB-03 | OCR tiếng Việt chất lượng cao + chạy nền (queue/cron) | ✅ (tiếng Việt + hàng đợi OCR chạy cron) |
| VB-04 | Tách/gộp PDF, xoay trang, xóa trang | ✅ (gộp/tách/xóa/xoay trang PDF) |
| VB-05 | Tự động trích metadata từ OCR (số hiệu, ngày, cơ quan gửi, người ký) | ✅ (trích số/ký hiệu + ngày ban hành từ OCR) |
| VB-06 | Nhận văn bản tự động qua email alias / hộp thư công vụ | ⬜ |
| VB-07 | Import danh mục văn bản từ Excel/CSV | ✅ (dùng Import chuẩn của Odoo) |
| VB-08 | Quét mã vạch/QR trên văn bản giấy để tra cứu | 🟡 (đã sinh mã QR; chưa quét barcode) |
| VB-09 | Kiểm tra virus, giới hạn dung lượng, watermark khi tải | ⬜ |

### A2. Sổ văn bản đi / đến (chuẩn NĐ 30/2020)

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| VB-10 | Sổ văn bản đến (số đến, số hiệu, nơi gửi, ngày đến) | ✅ |
| VB-11 | Sổ văn bản đi (số đi, nơi nhận, ngày đi) | ✅ |
| VB-12 | Đánh số/ký hiệu tự động theo loại văn bản + năm | ✅ (đánh số theo loại + năm) |
| VB-13 | Thể thức đầy đủ: tên cơ quan, số/ký hiệu, địa danh-ngày, tên loại, trích yếu, người ký, nơi nhận, độ mật, độ khẩn | ✅ (thể thức NĐ30 trên form) |
| VB-14 | Đánh dấu bản chính/bản sao, bản nháp, bản phát hành | ✅ (bản chính/bản sao/trích sao) |
| VB-15 | Liên thông gửi/nhận văn bản điện tử giữa các đơn vị (trục liên thông) | 🟡 (demo: endpoint nhận, nút gửi, nhật ký; chờ đối tác thật) |
| VB-16 | Văn bản dự thảo → trình ký → phát hành | ✅ (nháp → gửi duyệt → duyệt → phát hành → lưu trữ) |

### A3. Xử lý & phối hợp

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| VB-17 | Luồng xử lý (routing): chờ xử lý → đang xử lý → hoàn tất/từ chối | ✅ |
| VB-18 | Giao việc, phối hợp nhiều phòng ban, nhiều người cùng xử lý | 🟡 |
| VB-19 | Ý kiến xử lý, trao đổi qua chatter | ✅ (wizard ý kiến xử lý + chatter) |
| VB-20 | Hạn xử lý + nhắc hạn tự động + escalation quá hạn | ✅ (cron nhắc hạn + activity) |
| VB-21 | Chuyển tiếp, trả lại, thu hồi, đính chính văn bản | ✅ (chuyển tiếp/trả lại/thu hồi) |
| VB-22 | Đánh dấu văn bản khẩn/mật, giới hạn người xem theo cấp mật | ✅ (độ mật + rule giới hạn) |

### A4. Phê duyệt & ký

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| VB-23 | Duyệt nhiều cấp tuần tự | ✅ (duyệt tuần tự nhiều cấp) |
| VB-24 | Duyệt song song, ma trận duyệt theo phòng ban/chức vụ/số tiền | ✅ (duyệt song song cùng cấp) |
| VB-25 | Ủy quyền duyệt, ký thay/ký nháy | ✅ (model + màn hình + logic ủy quyền duyệt) |
| VB-26 | Ký điện tử (Odoo Sign) | ⬜ |
| VB-27 | Ký số bằng CA (USB token / HSM / ký từ xa) | ⬜ |
| VB-28 | Lịch sử duyệt đầy đủ (ai, khi nào, ý kiến, trạng thái) | ✅ (lịch sử duyệt đầy đủ) |

### A5. Lưu trữ & vòng đời

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| VB-29 | Cây thư mục nhiều cấp, thư mục theo nhân viên/khách hàng/loại | ✅ |
| VB-30 | Hồ sơ lưu trữ, thời hạn bảo quản (5/10/20 năm, vĩnh viễn) | ✅ (thời hạn bảo quản + ngày hết hạn) |
| VB-31 | Quy trình tiêu hủy (biên bản, duyệt, log) | ✅ (wizard tiêu hủy + audit log) |
| VB-32 | Thùng rác + khôi phục | ✅ (khôi phục từ lưu trữ) |
| VB-33 | Phiên bản tài liệu (versioning) | ✅ |

### A6. Tìm kiếm & báo cáo

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| VB-34 | Full-text search trong nội dung OCR | ✅ (tìm trong nội dung OCR) |
| VB-35 | Filter/group/saved filter nâng cao | ✅ (filter/group nâng cao) |
| VB-36 | Báo cáo PDF: sổ đăng ký văn bản đến, đi, sổ cấp số | ✅ (báo cáo sổ văn bản đến/đi) |
| VB-37 | Thống kê: văn bản theo trạng thái/loại/phòng ban/nhân viên/thời gian | ✅ (dashboard) |
| VB-38 | Pivot/Graph xuất Excel | ✅ (pivot/graph) |

### A7. Bảo mật & tuân thủ

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| VB-39 | Phân quyền theo nhóm + bản ghi + trường | ✅ (áp dụng cho module custom) |
| VB-40 | Audit trail (ai xem/sửa/xóa/tải văn bản) | ✅ (ghi log create/write/unlink) |
| VB-41 | Nhật ký truy cập & báo cáo tuân thủ | 🟡 (có nhật ký CRUD, chưa log lượt xem/tải) |
| VB-42 | Khóa bản ghi sau khi duyệt | ✅ |

### A8. Tích hợp & nâng cao

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| VB-43 | Chatbot AI hỏi đáp trên kho văn bản (RAG) | ⬜ |
| VB-44 | Tóm tắt AI, phân loại tự động | 🟡 (có field, chưa xử lý) |
| VB-45 | Thông báo Telegram/Zalo/SMS/in-app | ⬜ |
| VB-46 | Portal tra cứu văn bản cho khách hàng/nhân viên | ⬜ |
| VB-47 | Mobile/PWA | ⬜ |

---

## B. QUẢN LÝ KHÁCH HÀNG (KH)

### B1. Hồ sơ khách hàng

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| KH-01 | Khách hàng tổ chức/cá nhân: mã, loại, nguồn, ngành, khu vực, nhân viên phụ trách | ✅ |
| KH-02 | Nhiều địa chỉ (trụ sở, xuất hóa đơn, giao hàng) | ⬜ |
| KH-03 | Nhiều người liên hệ + vai trò | ⬜ |
| KH-04 | Tags, phân nhóm, trạng thái chăm sóc | 🟡 |
| KH-05 | Công nợ, hạn mức tín dụng, lịch sử thanh toán | ⬜ |
| KH-06 | Tài liệu đính kèm, chatter, lịch sử thay đổi | 🟡 |
| KH-07 | Gộp trùng khách hàng, import Excel | ⬜ |

### B2. Lead / cơ hội / pipeline

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| KH-08 | Lead từ web/email/facebook, phân chia lead cho sales | ✅ (lead từ web + chia vòng tròn; email/facebook cần tích hợp ngoài) |
| KH-09 | Pipeline kanban theo giai đoạn, xác suất, dự báo doanh thu | ✅ (pipeline kanban, xác suất, doanh thu có trọng số) |
| KH-10 | Lý do thua, đối thủ, đính kèm tài liệu cơ hội | ✅ (lý do thua, đối thủ, đính kèm chatter) |
| KH-11 | Chấm điểm lead, nhắc nhở lead lâu không chăm | ✅ (điểm tiềm năng + cron nhắc lead bỏ quên) |

### B3. Báo giá & hợp đồng

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| KH-12 | Báo giá nhiều dòng sản phẩm, thuế, chiết khấu | ✅ |
| KH-13 | Mẫu báo giá PDF, gửi email, ký nhận | ✅ (báo giá PDF + gửi email) |
| KH-14 | Phiên bản báo giá, lịch sử sửa | ✅ (lần sửa + lịch sử) |
| KH-15 | Duyệt báo giá (giảm giá vượt ngưỡng) | ✅ (duyệt báo giá, ngưỡng chiết khấu 10%) |
| KH-16 | Chuyển báo giá → hợp đồng, phụ lục, thanh lý | 🟡 (tạo hợp đồng từ báo giá + thanh lý; chưa có phụ lục) |
| KH-17 | Điều khoản thanh toán, tiến độ, bảo hành | ✅ (điều khoản, tiến độ thanh toán, bảo hành) |

### B4. Chăm sóc & hỗ trợ

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| KH-18 | Lịch sử tương tác (gọi, email, họp, ghi chú) | ✅ |
| KH-19 | Nhắc việc/activity plan, follow-up tự động | ✅ (follow-up qua cron + activity) |
| KH-20 | Ticket hỗ trợ + SLA + phân tuyến | ✅ (ticket + SLA theo ưu tiên + cảnh báo quá hạn) |
| KH-21 | Khảo sát hài lòng NPS/CSAT, khiếu nại | 🟡 (ghi nhận NPS/CSAT; chưa gửi khảo sát tự động) |
| KH-22 | Chăm sóc định kỳ, sinh nhật, gia hạn hợp đồng | ⬜ |

### B5. Lịch hẹn & sản phẩm

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| KH-23 | Lịch hẹn, nhắc lịch, xác nhận qua portal | ✅ (model appointment) |
| KH-24 | Danh mục sản phẩm, bảng giá, bảo hành, serial thiết bị IoT | 🟡 |

### B6. Hóa đơn, công nợ, báo cáo, marketing

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| KH-25 | Hóa đơn, thanh toán, nhắc nợ | ✅ (hóa đơn, thanh toán, nhắc nợ quá hạn) |
| KH-26 | Báo cáo doanh thu, tỷ lệ chốt, hiệu suất sales, nguồn khách | 🟡 (dashboard cơ bản) |
| KH-27 | Chiến dịch email/SMS, loyalty, referral | ⬜ |
| KH-28 | Portal khách hàng (tra cứu hợp đồng, hóa đơn, ticket) | ⬜ |

---

## C. QUẢN LÝ NHÂN SỰ (NS)

### C1. Hồ sơ & tổ chức

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| NS-01 | Hồ sơ nhân viên đầy đủ (liên hệ, ngày sinh, quê quán, mã định danh…) | ✅ |
| NS-02 | Giấy tờ tùy thân, trình độ, chứng chỉ, kinh nghiệm, thân nhân, ngân hàng, mã số thuế, BHXH | 🟡 |
| NS-03 | Phòng ban, chức vụ, chức danh | ✅ |
| NS-04 | Sơ đồ tổ chức (org chart) | 🟡 (Odoo hierarchy có sẵn) |
| NS-05 | Lịch sử công tác, bổ nhiệm, điều chuyển | ✅ |

### C2. Tuyển dụng & hội nhập

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| NS-06 | Yêu cầu tuyển dụng, tin tuyển, pipeline ứng viên, phỏng vấn, offer | ✅ (dùng Odoo Recruitment đã cài) |
| NS-07 | Onboarding checklist, cấp tài khoản, ký hợp đồng thử việc | ✅ (checklist hội nhập, tạo tài khoản, hợp đồng thử việc) |
| NS-08 | Offboarding: đơn từ chức, bàn giao, quyết toán, thu hồi quyền | ✅ (quy trình rời đi, bàn giao, thu hồi tài sản) |

### C3. Hợp đồng & tuân thủ

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| NS-09 | Hợp đồng thử việc/chính thức/phụ lục/tái ký, cảnh báo hết hạn | ✅ (module Hợp đồng lao động + cron cảnh báo hết hạn) |
| NS-10 | Hồ sơ pháp lý: nội quy lao động, thỏa ước, đăng ký BHXH, báo cáo tai nạn | ✅ (giấy tờ pháp lý: BHXH, nội quy, thỏa ước...) |
| NS-11 | Khám sức khỏe định kỳ, giấy phép lao động | ✅ (khám sức khỏe, giấy phép lao động + cảnh báo hết hạn) |

### C4. Chấm công & nghỉ phép

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| NS-12 | Chấm công (web, máy, GPS/WiFi, khuôn mặt), ca làm, tăng ca, đi trễ | ✅ (Odoo Attendances đã cài) |
| NS-13 | Nghỉ phép: loại nghỉ, quỹ phép, đăng ký, duyệt, lịch nghỉ, nghỉ ốm/thai sản | ✅ (Odoo Time Off đã cài) |
| NS-14 | Bảng công tháng, đối chiếu công lịch | ✅ (bảng công tháng từ chấm công + nghỉ phép) |

### C5. Lương, BHXH, KPI

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| NS-15 | Cấu trúc lương, phụ cấp, thưởng, khấu trừ | ✅ (lương cơ bản, phụ cấp, thưởng, khấu trừ) |
| NS-16 | Tính thuế TNCN, BHXH/BHYT/BHTN, phiếu lương PDF, chuyển khoản lương | ✅ (BHXH 10.5%, thuế TNCN lũy tiến, phiếu lương PDF, xuất chuyển khoản CSV) |
| NS-17 | KPI/OKR, đánh giá chu kỳ, feedback 360, khen thưởng/kỷ luật | ✅ (đánh giá KPI, trọng số, xếp loại, khen thưởng/kỷ luật) |

### C6. Phát triển & tài sản

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| NS-18 | Đào tạo, kỹ năng, chứng chỉ, lộ trình thăng tiến | 🟡 |
| NS-19 | Cấp phát/thu hồi tài sản (laptop, thiết bị IoT), biên bản bàn giao | 🟡 (phân công dự án IoT) |

### C7. Tự phục vụ & báo cáo

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| NS-20 | Self-service: xem phiếu lương, đăng ký nghỉ, cập nhật hồ sơ, đơn từ | ✅ (menu tự phục vụ: phiếu lương, hợp đồng, hồ sơ, giấy tờ, KPI) |
| NS-21 | Dashboard nhân sự (headcount, tuổi, phòng ban, chứng chỉ) | ✅ |
| NS-22 | Báo cáo biến động nhân sự, turnover, chi phí lương, cơ cấu | ✅ (pivot/graph thống kê nhân viên, chi phí lương, hợp đồng, KPI) |
| NS-23 | Thông báo nội bộ, tin tức, ngày lễ | ⬜ |

---

## D. NỀN TẢNG DÙNG CHUNG (P)

| ID | Chức năng | Hiện trạng |
| --- | --- | --- |
| P-01 | Nhóm quyền riêng + record rule + field-level | ✅ (ttdn_security, 14 test pass) |
| P-02 | Audit log, chatter, activity, lịch | ✅ (ttdn.audit.log + mixin) |
| P-03 | Thông báo email/SMS/in-app/Telegram | ⬜ |
| P-04 | Đa công ty, đa ngôn ngữ (vi/en) | ⬜ |
| P-05 | Báo cáo PDF/QWeb, pivot/graph, xuất Excel | ⬜ |
| P-06 | Import/export, dữ liệu mẫu | 🟡 |
| P-07 | Backup/restore tự động | ✅ (auto_backup) |
| P-08 | API/webhook tích hợp | ⬜ |
| P-09 | Unit test + CI/CD | ✅ (18 test + GitHub Actions + scripts/run_tests.sh) |
| P-10 | Docker deploy, HTTPS, giám sát | 🟡 (chỉ có postgres compose) |
| P-11 | Tài liệu hướng dẫn sử dụng/đào tạo | ⬜ |

---

## E. PHÂN QUYỀN ĐỀ XUẤT

### Nhóm người dùng

| Mã | Nhóm | Phạm vi |
| --- | --- | --- |
| G1 | Quản trị hệ thống | Cấu hình, kỹ thuật, không duyệt nghiệp vụ |
| G2 | Ban giám đốc | Xem toàn bộ (trừ lương), duyệt/ký cấp cuối |
| G3 | Trưởng phòng | Xem/duyệt theo phòng ban, quản lý nhân viên của mình |
| G4 | Văn thư | Toàn quyền văn bản đến/đi, sổ văn bản, lưu trữ |
| G5 | Nhân sự (HR) | Hồ sơ nhân sự, tuyển dụng, chấm công, nghỉ phép |
| G6 | Kế toán lương | Lương, BHXH, thuế, phiếu lương |
| G7 | Kinh doanh/CSKH | Khách hàng, báo giá, hợp đồng, ticket |
| G8 | Nhân viên | Self-service + văn bản được giao |
| G9 | Khách hàng (Portal) | Tài liệu được chia sẻ, ticket của mình |
| G10 | Kiểm toán | Chỉ đọc + xuất dữ liệu |

### Ma trận quyền (rút gọn)

| Mảng | G1 | G2 | G3 | G4 | G5 | G6 | G7 | G8 | G9 | G10 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Văn bản thường | Sửa | Duyệt | Duyệt | Sửa | Xem | – | Xem | Xem (được giao) | Xem (được chia sẻ) | Xem |
| Văn bản mật | Xem | Xem | Xem (phòng) | Sửa | – | – | – | – | – | Xem |
| Sổ văn bản đi/đến | Xem | Xem | Xem | Sửa | Xem | – | – | – | – | Xem |
| Khách hàng | Xem | Xem | Xem | – | – | – | Sửa | Xem | Xem (của mình) | Xem |
| Hồ sơ nhân sự | Xem | Xem | Xem (phòng) | – | Sửa | Xem | – | Xem (của mình) | – | Xem |
| Lương, BHXH | – | – | – | – | Xem | Sửa | – | Xem (của mình) | – | Xem |
| Cấu hình | Sửa | – | – | – | – | – | – | – | – | – |

### Quy tắc bản ghi (record rules) chính

- Nhân viên chỉ đọc `hr.employee` của mình + chatter công khai.
- Trưởng phòng đọc theo `department_id`.
- Văn thư toàn quyền `van_ban.document` nhưng không xem `hr.employee.salary`.
- Sales chỉ thấy `qlkh.customer` mình phụ trách (manager thấy tất cả).
- Portal chỉ thấy bản ghi có `partner_id = user.partner_id`.

---

## F. THỨ TỰ THỰC HIỆN ĐỀ XUẤT

| Giai đoạn | Nội dung | Gồm các ID |
| --- | --- | --- |
| **GĐ0 – Nền tảng** ✅ | Upgrade Odoo 20, phụ thuộc, khởi động | đã xong 21/12/2026 |
| **GĐ1 – Bảo mật & chất lượng** ✅ | Nhóm quyền, record rules, audit log, test khung, CI, sửa `_sql_constraints` | Hoàn tất: P-01 ✅, P-02 ✅, P-09 ✅, VB-39 ✅, VB-40 ✅, dọn `_sql_constraints` ✅ |
| **GĐ2 – Văn bản lõi** ✅ | Thể thức NĐ30, số/ký hiệu, duyệt nhiều cấp, routing + cron nhắc hạn, báo cáo sổ văn bản | Hoàn tất VB-12→14, VB-16, VB-19→24, VB-28, VB-34→36, VB-38. VB-15 chờ hệ thống liên thông bên ngoài; VB-25 🟡 |
| **GĐ3 – Lưu trữ & OCR** ✅ | OCR nền tiếng Việt, full-text, vòng đời lưu trữ/tiêu hủy, phiên bản | Hoàn tất VB-03→05, VB-07, VB-29→33; VB-06 (email alias) và VB-08 (quét barcode) còn một phần |
| **GĐ4 – Nhân sự lõi** ✅ | Hợp đồng, chấm công, nghỉ phép, KPI, self-service, báo cáo | Hoàn tất NS-06→17, NS-20→22 (60 test pass) |
| **GĐ5 – Khách hàng lõi** ✅ | Pipeline lead, báo giá→hợp đồng, chăm sóc, ticket, lịch hẹn, công nợ | Hoàn tất KH-08→15, KH-17, KH-19→20, KH-25; KH-16 🟡 (phụ lục), KH-21 🟡 (khảo sát tự động) |
| **GĐ6 – Lương & tài chính nhân sự** ✅ | Bảng lương, thuế, BHXH, phiếu lương, người phụ thuộc | Hoàn tất NS-15, NS-16 + giảm trừ gia cảnh (người phụ thuộc), cấu hình mức giảm trừ |
| **GĐ7 – Tích hợp & nâng cao** | Email gateway, ký số CA, portal, mobile, AI chatbot, đa công ty, thông báo | VB-06, VB-09, VB-26→27, VB-43→47, KH-22→28, P-03→08 |
| **GĐ8 – Vận hành** | Docker/HTTPS, backup, tài liệu, đào tạo | P-10, P-11 |

**Lý do thứ tự**: GĐ1 chặn mọi thứ (không có phân quyền thì dữ liệu lương/nhân sự không an toàn); GĐ2 tạo "xương sống" văn bản vì HR và CRM đều sinh văn bản; lương để sau cùng vì phụ thuộc chấm công + hợp đồng.

---

## G. GỢI Ý 5 MỤC NÊN CHỌN TRƯỚC

| # | ID | Nội dung |
| --- | --- | --- |
| 1 | P-01 | Phân quyền đầy đủ (nền móng, mọi module hưởng lợi) |
| 2 | VB-20 + VB-23 | Hoàn thiện duyệt nhiều cấp + nhắc hạn (nghiệp vụ lõi văn thư) |
| 3 | VB-36 | Báo cáo sổ văn bản đi/đến chuẩn NĐ30 |
| 4 | NS-13 | Nghỉ phép + duyệt (dùng Odoo Time Off có sẵn, nhanh có kết quả) |
| 5 | KH-09 | Pipeline lead/cơ hội cho CRM |

> Cách chọn: đánh dấu ☑ các ID muốn làm trước (ví dụ "P-01, VB-20, VB-23, NS-13") hoặc chọn cả giai đoạn ("GĐ1 + GĐ2") rồi gửi lại.

---

## H. GHI CHÚ TRIỂN KHAI ĐANG CHỜ QUYẾT ĐỊNH (trao đổi 22/12/2026)

### H1. VB-06 – Nhận văn bản qua email alias

**Cần cung cấp để chạy thật:**
- Tên miền + hộp thư nhận làm alias (ví dụ `vanban@ten-don-vi.vn`).
- Thông tin máy chủ mail nhận: IMAP/POP3 host, port, username, password (hoặc quyền admin để cấu hình trong Odoo).
- Nếu chạy trên Internet: bản ghi DNS/MX trỏ về mail server.

**Phương án local (đề xuất nếu chưa có mail thật):**
- Chạy mail catcher cục bộ (Mailpit) qua Docker để nhận thư giả lập, Odoo đọc thư từ đó.

**Quyết định nghiệp vụ cần chốt:**
- Thư tới alias tạo `van_ban.document` đơn thuần hay kèm `van_ban_den`?
- Người phụ trách mặc định / loại văn bản mặc định?
- Loại file đính kèm chấp nhận (PDF/ảnh/Word) và giới hạn dung lượng?

### H2. VB-08 – Quét mã vạch/QR

**Cần chốt:**
- Nguồn quét: ảnh upload (đề xuất làm trước – quét server-side bằng OpenCV, không cần sudo) / camera trình duyệt / đầu đọc mã vạch USB.
- Mục đích: tra cứu văn bản theo QR in trên văn bản giấy (đề xuất) hay gắn mã cho thiết bị/tài sản IoT.
- Ảnh mẫu có QR/barcode để kiểm thử (nếu có).

### H3. Liên thông với "hệ thống cơ quan khác"

**Kế hoạch:** xây thêm một app web nhỏ đóng vai "Cơ quan B" để gửi/nhận thật với hệ thống chính.

**Payload contract đề xuất (JSON, version 1.0):**
```json
{
  "version": "1.0",
  "message_id": "UUID",
  "sender": {"code": "DNU", "name": "Trường Đại học Đại Nam"},
  "receiver_code": "SOKHCN",
  "document": {
    "so_ky_hieu": "123/QĐ-ĐHĐN",
    "ten_van_ban": "...",
    "loai": "...",
    "ngay_ban_hanh": "2026-12-22",
    "trich_yeu": "...",
    "nguoi_ky": "..."
  },
  "attachments": [{"filename": "...", "content_base64": "..."}],
  "sent_at": "..."
}
```

**Yêu cầu kỹ thuật:**
- Xác thực: token/API key dùng chung trong header.
- ACK (phiếu nhận): hệ thống nhận trả `{status, receipt_id, received_at}`.
- Idempotency theo `message_id` (chống gửi trùng) + retry khi lỗi mạng.
- Trạng thái văn bản gửi đi: `đã gửi / đã nhận / lỗi` hiển thị trong menu Liên thông.
- Hệ thống chính chỉ cần đổi endpoint ở tham số `quan_ly_van_ban.lien_thong_url`.

**Trạng thái:** chờ xác nhận 3 câu hỏi (Mailpit hay mail thật; quét ảnh upload trước hay không; có viết app demo "Cơ quan B" không).

---

## I. KẾT QUẢ GĐ5 – KHÁCH HÀNG LÕI (22/12/2026)

**Đã hoàn thành (75 test pass):**
- KH-08→11: model `qlkh.lead` với pipeline kanban 7 giai đoạn, xác suất, doanh thu có trọng số, điểm tiềm năng; endpoint web `POST /khach-hang/lead` (chia lead vòng tròn); chuyển thành khách hàng; thắng/thua; cron nhắc lead 7 ngày không chăm sóc.
- KH-13→15, 17: báo giá PDF, gửi email, lần sửa, duyệt báo giá (chiết khấu > 10% bắt buộc duyệt), hợp đồng có điều khoản thanh toán/tiến độ/bảo hành/thanh lý.
- KH-19: follow-up qua cron + activity.
- KH-20: ticket hỗ trợ + SLA theo ưu tiên + cảnh báo quá hạn + CSAT.
- KH-25: hóa đơn, thanh toán, quá hạn, cron nhắc nợ.

**Mục để lại và lý do:**
| ID | Lý do |
| --- | --- |
| KH-08 (email/facebook) | Cần mail gateway (xem H1) và Meta API/page token – không thể tự làm trong môi trường local |
| KH-16 (phụ lục hợp đồng) | Chưa có model phụ lục; bổ sung khi nghiệp vụ cần |
| KH-21 (khảo sát tự động) | Mới ghi nhận NPS/CSAT thủ công; chưa gửi survey tự động |

**Ghi chú kỹ thuật:** các mở rộng nằm ở `addons/quan_ly_khach_hang/models/crm_extensions.py`; model mới `lead.py`, `ticket.py`, `hoa_don.py`; test tại `tests/test_gd5.py`.
