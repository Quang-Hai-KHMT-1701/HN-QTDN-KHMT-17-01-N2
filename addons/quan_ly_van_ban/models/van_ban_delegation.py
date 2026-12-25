from odoo import api, fields, models
from odoo.exceptions import ValidationError


class VanBanDelegation(models.Model):
    _name = 'van_ban.delegation'
    _description = 'Ủy quyền duyệt văn bản'
    _order = 'date_from desc, id desc'

    from_user_id = fields.Many2one(
        'res.users', string='Người ủy quyền', required=True,
        default=lambda self: self.env.user, ondelete='cascade',
    )
    to_user_id = fields.Many2one(
        'res.users', string='Người được ủy quyền', required=True,
        ondelete='cascade',
    )
    date_from = fields.Date(
        'Từ ngày', required=True, default=fields.Date.context_today,
    )
    date_to = fields.Date('Đến ngày', required=True)
    reason = fields.Text('Lý do')
    active = fields.Boolean(default=True)
    state = fields.Selection([
        ('pending', 'Chưa hiệu lực'),
        ('running', 'Đang hiệu lực'),
        ('expired', 'Hết hạn'),
        ('cancelled', 'Đã hủy'),
    ], string='Trạng thái', compute='_compute_state', store=True)

    @api.depends('date_from', 'date_to', 'active')
    def _compute_state(self):
        today = fields.Date.context_today(self)
        for rec in self:
            if not rec.active:
                rec.state = 'cancelled'
            elif rec.date_to and rec.date_to < today:
                rec.state = 'expired'
            elif rec.date_from and rec.date_from > today:
                rec.state = 'pending'
            else:
                rec.state = 'running'

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for rec in self:
            if rec.date_from and rec.date_to and rec.date_to < rec.date_from:
                raise ValidationError('Đến ngày phải sau hoặc bằng Từ ngày.')

    @api.constrains('from_user_id', 'to_user_id')
    def _check_users(self):
        for rec in self:
            if rec.from_user_id and rec.from_user_id == rec.to_user_id:
                raise ValidationError('Không thể ủy quyền cho chính mình.')

    @api.model
    def _get_delegators(self, user=None):
        """Danh sách user đang ủy quyền hiệu lực cho ``user``."""
        user = user or self.env.user
        today = fields.Date.context_today(self)
        delegations = self.sudo().search([
            ('to_user_id', '=', user.id),
            ('active', '=', True),
            ('date_from', '<=', today),
            ('date_to', '>=', today),
        ])
        return delegations.mapped('from_user_id')
