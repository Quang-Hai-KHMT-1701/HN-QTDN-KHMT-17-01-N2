from odoo import models, fields, api


class VanBanRouting(models.Model):
    _name = 'van_ban.routing'
    _description = 'Quy trình/luồng xử lý văn bản'

    name = fields.Char('Tiêu đề', required=True)
    document_id = fields.Many2one('van_ban.document', string='Văn bản', required=True, ondelete='cascade')
    assigned_to = fields.Many2one('hr.employee', string='Người xử lý', ondelete='set null')
    stage = fields.Selection([
        ('to_process', 'Chờ xử lý'),
        ('in_progress', 'Đang xử lý'),
        ('done', 'Hoàn tất'),
        ('rejected', 'Từ chối')
    ], string='Trạng thái', default='to_process')
    date_deadline = fields.Date('Hạn xử lý')
    note = fields.Text('Ghi chú')

    def action_set_in_progress(self):
        for rec in self:
            rec.stage = 'in_progress'

    def action_set_done(self):
        for rec in self:

            rec.stage = 'done'

            if rec.document_id:

                employee = rec.assigned_to

                rec.document_id.write({
                    'status': 'approved',
                    'approved_date': fields.Datetime.now(),
                    'approved_by': employee.id if employee else False,
                    'is_locked': True
                })

                self.env['van_ban.approval'].create({
                    'document_id': rec.document_id.id,
                    'approver_id': employee.id if employee else False,
                    'approver_user_id': self.env.uid,
                    'status': 'approved',
                    'comment': f'Approved via routing stage {rec.stage}',
                    'level': 1
                })

    def action_reject(self):
        for rec in self:
            rec.stage = 'rejected'
            if rec.document_id:
                rec.document_id.write({
                    'status': 'draft'
                })

    @api.model
    def _cron_check_overdue_routing(self):
        """Nhắc việc các luồng xử lý quá hạn (chạy hằng ngày)."""
        today = fields.Date.today()
        overdue = self.search([
            ('stage', 'in', ['to_process', 'in_progress']),
            ('date_deadline', '!=', False),
            ('date_deadline', '<', today),
        ])
        for routing in overdue:
            routing._notify_overdue()

    def _notify_overdue(self):
        self.ensure_one()
        user = self.assigned_to.user_id
        if not user or not self.document_id:
            return
        Activity = self.env['mail.activity']
        existing = Activity.search([
            ('res_model', '=', 'van_ban.document'),
            ('res_id', '=', self.document_id.id),
            ('user_id', '=', user.id),
            ('summary', '=', 'Văn bản quá hạn xử lý'),
        ], limit=1)
        if existing:
            return
        activity_type = self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)
        if activity_type:
            self.document_id.activity_schedule(
                act_type_xmlid='mail.mail_activity_data_todo',
                user_id=user.id,
                summary='Văn bản quá hạn xử lý',
                note=f'Luồng xử lý "{self.name}" quá hạn từ {self.date_deadline}.',
            )
