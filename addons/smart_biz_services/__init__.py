"""Stub tối thiểu cho gói tích hợp ``smart_biz_services``.

Các module nghiệp vụ (nhan_su, quan_ly_khach_hang, quan_ly_van_ban) gọi
AIHelper / NotifHelper / AgentHelper / GoogleHelper để tóm tắt văn bản, gửi
Telegram/Email, tạo lịch Google... Gói thật cùng cấu hình API key không nằm
trong deployment này, nên stub giúp các tích hợp đó được bỏ qua êm ái thay vì
làm log đầy lỗi ``ModuleNotFoundError``.

Nếu triển khai gói thật (đặt trước trong ``sys.path``), nó sẽ được ưu tiên dùng.
"""
import logging

_logger = logging.getLogger(__name__)
_logger.info('smart_biz_services: dùng stub tích hợp (không có dịch vụ AI/thông báo thật)')

from .ai_helper import AIHelper
from .notif_helper import NotifHelper
from .google_helper import GoogleHelper
from .agent_helper import AgentHelper

__all__ = ['AIHelper', 'NotifHelper', 'GoogleHelper', 'AgentHelper']
