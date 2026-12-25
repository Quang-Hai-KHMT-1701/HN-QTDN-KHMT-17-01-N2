from odoo import fields, models
from odoo.exceptions import UserError


class VanBanRoutingWizard(models.TransientModel):
    _name = 'van_ban.routing.wizard'
    _description = 'Ý kiến / chuyển tiếp xử lý văn bản'

    routing_id = fields.Many2one('van_ban.routing', required=True, ondelete='cascade')
    action_type = fields.Selection([
        ('opinion', 'Ý kiến xử lý'),
        ('forward', 'Chuyển tiếp'),
        ('return', 'Trả lại'),
    ], string='Hành động', required=True, default='opinion')
    employee_id = fields.Many2one('hr.employee', string='Người nhận xử lý')
    note = fields.Text('Nội dung', required=True)

    def action_confirm(self):
        self.ensure_one()
        routing = self.routing_id
        document = routing.document_id
        user_name = self.env.user.name
        stamp = fields.Datetime.to_string(fields.Datetime.now())

        if self.action_type == 'opinion':
            routing.note = f'{routing.note or ""}\n[{stamp}] {user_name}: {self.note}'.strip()
            if document:
                document.message_post(body=f'Ý kiến xử lý ({user_name}): {self.note}')
        elif self.action_type == 'forward':
            if not self.employee_id:
                raise UserError('Chọn người nhận xử lý để chuyển tiếp.')
            self.env['van_ban.routing'].create({
                'name': f'Chuyển tiếp: {routing.name}',
                'document_id': document.id,
                'assigned_to': self.employee_id.id,
                'stage': 'to_process',
                'date_deadline': routing.date_deadline,
                'note': self.note,
            })
            routing.stage = 'done'
            if document:
                document.message_post(
                    body=f'Chuyển tiếp xử lý tới {self.employee_id.name} ({user_name}): {self.note}'
                )
        elif self.action_type == 'return':
            routing.stage = 'to_process'
            routing.note = f'{routing.note or ""}\n[{stamp}] {user_name} trả lại: {self.note}'.strip()
            if document:
                document.message_post(body=f'Trả lại xử lý ({user_name}): {self.note}')

        return {'type': 'ir.actions.act_window_close'}
