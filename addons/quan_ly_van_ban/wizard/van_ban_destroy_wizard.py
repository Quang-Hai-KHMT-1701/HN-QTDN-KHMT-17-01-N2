from odoo import fields, models
from odoo.exceptions import UserError


class VanBanDestroyWizard(models.TransientModel):
    _name = 'van_ban.destroy.wizard'
    _description = 'Xác nhận tiêu hủy văn bản'

    document_ids = fields.Many2many('van_ban.document', string='Văn bản', required=True)
    reason = fields.Text('Lý do tiêu hủy', required=True)
    confirm = fields.Boolean('Tôi xác nhận tiêu hủy vĩnh viễn nội dung văn bản')

    def action_confirm(self):
        self.ensure_one()
        if not self.confirm:
            raise UserError('Vui lòng đánh dấu xác nhận trước khi tiêu hủy.')
        for document in self.document_ids:
            document._destroy(self.reason)
        return {'type': 'ir.actions.act_window_close'}
