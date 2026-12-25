# smart_biz_services (stub)

Gói dịch vụ AI/thông báo thật không có trong deployment này. Stub này cung cấp
`AIHelper`, `NotifHelper`, `AgentHelper`, `GoogleHelper` dưới dạng no-op để các
module nghiệp vụ không sinh lỗi `ModuleNotFoundError` trong log.

- Không gửi email/Telegram, không gọi Gemini, không tạo lịch Google.
- Nếu có gói thật, đặt nó trước stub trong `sys.path` là gói thật được dùng.
