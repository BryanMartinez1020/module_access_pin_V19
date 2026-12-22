import time
from types import SimpleNamespace
from unittest.mock import patch

from odoo.tests.common import TransactionCase, new_test_user
from odoo.exceptions import AccessError, ValidationError
from odoo.addons.module_access_pin_V19.hooks import uninstall_hook


class TestPinManagement(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.manager = new_test_user(cls.env, login='pin_shared', groups='base.group_system')
        cls.rules = cls.env['module.access.pin'].with_user(cls.manager)
        cls.menu = cls.env['ir.ui.menu'].sudo().create({'name': 'Protected test application'})
        cls.other_menu = cls.env['ir.ui.menu'].sudo().create({'name': 'Unconfigured application'})
        cls.employees = cls.env['hr.employee'].sudo().create([{'name': 'Ana PIN'}, {'name': 'Luis PIN'}])
        cls.first_rule = cls.rules.sudo().create({
            'menu_id': cls.menu.id, 'employee_id': cls.employees[0].id, 'pin': '1234',
        })
        cls.rules.sudo().create({
            'menu_id': cls.menu.id, 'employee_id': cls.employees[1].id, 'pin': '5678',
        })
        cls.params = cls.env['ir.config_parameter'].sudo()
        cls.master_hash = cls.rules._encode_master('master-password')
        cls.params.set_param('module_access_pin.master_hash', cls.master_hash)

    def test_all_applications_require_pin_even_for_odoo_admin(self):
        for menu in (self.menu, self.other_menu):
            self.assertTrue(self.rules.check_menu_access(menu.id)['requires_pin'])
        self.assertEqual(len(self.rules.check_menu_access(self.menu.id)['employees']), 2)
        self.assertFalse(self.rules.check_menu_access(self.other_menu.id)['employees'])

    def test_shared_user_and_employees_without_odoo_users(self):
        self.assertFalse(any(self.employees.mapped('user_id')))
        self.assertTrue(self.rules.validate_pin_for_menu(self.menu.id, '1234', self.employees[0].id))
        self.assertTrue(self.rules.validate_pin_for_menu(self.menu.id, '5678', self.employees[1].id))
        self.assertFalse(self.rules.validate_pin_for_menu(self.menu.id, '5678', self.employees[0].id))
        self.assertFalse(self.rules.validate_pin_for_menu(self.menu.id, '1234'))
        self.assertFalse(self.rules.validate_pin_for_menu(self.other_menu.id, '1234', self.employees[0].id))

    def test_master_opens_every_app(self):
        for menu in (self.menu, self.other_menu, self.env.ref('base.menu_administration')):
            self.assertTrue(self.rules.validate_pin_for_menu(menu.id, 'master-password'))
        self.assertFalse(self.rules.validate_pin_for_menu(self.menu.id, 'incorrect'))

    def test_admin_applications_accept_only_master(self):
        menu = self.env.ref('base.menu_administration')
        self.rules.sudo().create({'menu_id': menu.id, 'employee_id': self.employees[0].id, 'pin': '1234'})
        self.assertFalse(self.rules.check_menu_access(menu.id)['employees'])
        self.assertFalse(self.rules.validate_pin_for_menu(menu.id, '1234', self.employees[0].id))

    def test_archived_employee_or_rule_is_denied(self):
        self.employees[0].active = False
        self.assertFalse(self.rules.validate_pin_for_menu(self.menu.id, '1234', self.employees[0].id))
        self.employees[0].active = True
        self.first_rule.sudo().active = False
        self.assertFalse(self.rules.validate_pin_for_menu(self.menu.id, '1234', self.employees[0].id))

    def test_initial_setup_is_only_available_in_settings(self):
        self.params.set_param('module_access_pin.master_hash', '')
        self.assertFalse(self.rules.check_menu_access(self.env.ref('base.menu_administration').id)['requires_pin'])
        self.assertTrue(self.rules.check_menu_access(self.other_menu.id)['requires_pin'])

    def test_master_protects_rule_management(self):
        with patch('odoo.addons.module_access_pin_V19.models.module_access_pin.request', None):
            with self.assertRaises(AccessError):
                self.first_rule.with_user(self.manager).write({'pin': '9999'})
        session = {'uid': self.manager.id, 'module_pin_management': {
            'uid': self.manager.id, 'hash': self.master_hash, 'expires': time.time() + 900,
        }}
        with patch('odoo.addons.module_access_pin_V19.models.module_access_pin.request', SimpleNamespace(session=session)):
            self.first_rule.with_user(self.manager).write({'pin': '9999'})
            session['module_pin_management']['expires'] = 0
            with self.assertRaises(AccessError):
                self.first_rule.with_user(self.manager).unlink()

    def test_save_master_does_not_execute_general_settings(self):
        settings = self.env['res.config.settings'].with_user(self.manager).create({
            'pin_master_current': 'master-password', 'pin_master_new': 'replacement-password',
            'pin_master_confirm': 'replacement-password',
        })
        with patch.object(type(settings), 'set_values', side_effect=AssertionError('General settings executed')):
            result = settings.action_save_pin_master()
        self.assertEqual(result['params']['type'], 'success')
        self.assertTrue(self.rules._verify_master('replacement-password'))
        self.assertFalse(settings.pin_master_new)
        self.assertTrue(settings.get_values()['pin_master_registered'])

    def test_master_change_requires_current_password(self):
        settings = self.env['res.config.settings'].with_user(self.manager).create({
            'pin_master_current': 'incorrect', 'pin_master_new': 'replacement-password',
            'pin_master_confirm': 'replacement-password',
        })
        with self.assertRaises(AccessError):
            settings.action_save_pin_master()
        self.assertEqual(self.rules._get_master_hash(), self.master_hash)

    def test_pin_confirmation_is_checked_before_hashing(self):
        with self.assertRaises(ValidationError):
            self.first_rule.sudo().write({'pin': '9876', 'pin_confirm': '0000'})

    def test_uninstall_cleans_only_module_parameters(self):
        self.params.set_param('test_module_pin_unrelated', 'keep')
        uninstall_hook(self.env)
        self.assertFalse(self.rules._get_master_hash())
        self.assertEqual(self.params.get_param('test_module_pin_unrelated'), 'keep')
