from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestDanhGia(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.emp = cls.env['hr.employee'].create({'name': 'NV KPI'})

    def _create_evaluation(self):
        record = self.env['nhan_su.danh_gia'].create({
            'nhan_vien_id': self.emp.id,
            'ky': 'thang',
            'nam': 2026,
            'thang': '12',
        })
        record.action_load_criteria()
        return record

    def test_tinh_diem_kpi(self):
        record = self._create_evaluation()
        self.assertEqual(len(record.line_ids), 5)
        record.line_ids.write({'diem_quan_ly': 10})
        self.assertEqual(record.tong_diem, 10)
        self.assertEqual(record.xep_loai, 'a_plus')
        record.line_ids[0].diem_quan_ly = 0
        record.line_ids[0].diem_tu = 0
        self.assertLess(record.tong_diem, 10)

    def test_trang_thai_danh_gia(self):
        record = self._create_evaluation()
        record.action_self_eval()
        self.assertEqual(record.state, 'self_eval')
        record.action_manager_eval()
        self.assertEqual(record.state, 'manager_eval')
        record.action_done()
        self.assertEqual(record.state, 'done')
