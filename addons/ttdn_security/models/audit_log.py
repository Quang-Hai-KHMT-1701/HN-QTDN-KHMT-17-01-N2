import logging

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

# Trường kỹ thuật không cần ghi nhật ký
SKIPPED_FIELDS = {
    'write_date', 'write_uid', 'create_date', 'create_uid',
    'message_main_attachment_id', '__last_update',
}


def _format_value(value):
    """Chuyển giá trị field về chuỗi ngắn gọn, an toàn."""
    if value is False or value is None:
        return ''
    if isinstance(value, (bytes, bytearray, memoryview)):
        return f'<binary {len(value)} bytes>'
    text = str(value)
    if len(text) > 500:
        text = text[:500] + '...'
    return text


class TtdnAuditLog(models.Model):
    _name = 'ttdn.audit.log'
    _description = 'Nhật ký hoạt động người dùng'
    _order = 'timestamp desc, id desc'
    _log_access = False   # chỉ ghi những trường có ý nghĩa nghiệp vụ

    timestamp = fields.Datetime(string='Thời điểm', default=fields.Datetime.now, required=True, index=True)
    user_id = fields.Many2one('res.users', string='Người dùng', required=True, index=True, ondelete='restrict')
    action = fields.Selection([
        ('create', 'Tạo mới'),
        ('write', 'Cập nhật'),
        ('unlink', 'Xóa'),
        ('read', 'Xem'),
        ('download', 'Tải xuống'),
        ('approve', 'Phê duyệt'),
        ('login', 'Đăng nhập'),
        ('export', 'Xuất dữ liệu'),
    ], string='Hành động', required=True, index=True)
    model_name = fields.Char(string='Model', index=True)
    res_id = fields.Integer(string='ID bản ghi', index=True)
    res_name = fields.Char(string='Tên bản ghi')
    field_name = fields.Char(string='Trường')
    old_value = fields.Text(string='Giá trị cũ')
    new_value = fields.Text(string='Giá trị mới')
    ip_address = fields.Char(string='Địa chỉ IP')
    note = fields.Text(string='Ghi chú')


class TtdnAuditMixin(models.AbstractModel):
    """Mixin ghi nhật ký tự động cho create/write/unlink.

    Mọi lỗi ghi log đều bị nuốt để không làm hỏng nghiệp vụ.
    """
    _name = 'ttdn.audit.mixin'
    _description = 'Audit mixin: ghi nhật ký thao tác dữ liệu'

    def _audit_get_ip(self):
        try:
            from odoo.http import request
            if request:
                return request.httprequest.remote_addr
        except Exception:
            pass
        return False

    def _audit_get_name(self, rec):
        try:
            return (rec.name or rec.display_name or '')[:255]
        except Exception:
            return ''

    def _audit_log(self, action, entries=None):
        """Ghi nhật ký. entries: list các dict (record, field_name, old_value, new_value)."""
        try:
            Log = self.env['ttdn.audit.log'].sudo()
            ip = self._audit_get_ip()
            user_id = self.env.user.id
            vals_list = []
            if entries:
                for rec, entry in entries:
                    vals_list.append({
                        'user_id': user_id,
                        'action': action,
                        'model_name': rec._name,
                        'res_id': rec.id,
                        'res_name': self._audit_get_name(rec),
                        'field_name': entry.get('field_name'),
                        'old_value': entry.get('old_value'),
                        'new_value': entry.get('new_value'),
                        'ip_address': ip,
                    })
            else:
                for rec in self:
                    vals_list.append({
                        'user_id': user_id,
                        'action': action,
                        'model_name': rec._name,
                        'res_id': rec.id,
                        'res_name': self._audit_get_name(rec),
                        'ip_address': ip,
                    })
            if vals_list:
                Log.create(vals_list)
        except Exception:
            _logger.exception('Không ghi được nhật ký %s cho %s', action, self._name)

    def _audit_field_entries(self, vals, old_values):
        entries = []
        for fname in vals:
            if fname in SKIPPED_FIELDS or fname.startswith(('message_', 'activity_')):
                continue
            field = self._fields.get(fname)
            if not field or field.type in ('binary', 'one2many', 'many2many'):
                continue
            entries.append({
                'field_name': fname,
                'old_value': _format_value(old_values.get(fname)),
                'new_value': _format_value(vals.get(fname)),
            })
        return entries

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._audit_log('create')
        return records

    def write(self, vals):
        old_values = {}
        for rec in self:
            if not rec.id:
                continue
            snapshot = {}
            for fname in vals:
                if fname in SKIPPED_FIELDS:
                    continue
                try:
                    snapshot[fname] = rec[fname]
                except Exception:
                    snapshot[fname] = False
            old_values[rec.id] = snapshot
        result = super().write(vals)
        entries = []
        for rec in self:
            for entry in rec._audit_field_entries(vals, old_values.get(rec.id, {})):
                entries.append((rec, entry))
        if entries:
            self._audit_log('write', entries)
        return result

    def unlink(self):
        self._audit_log('unlink')
        return super().unlink()
