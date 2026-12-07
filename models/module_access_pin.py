# -*- coding: utf-8 -*-
import hashlib
import time
from passlib.hash import pbkdf2_sha512
from odoo.http import request
from odoo import models, fields, api, _
from odoo.exceptions import AccessError, ValidationError


PIN_EXEMPT_MENU_XMLIDS = (
    'contacts.menu_contacts',
    'point_of_sale.menu_point_root',
)


class ModuleAccessPin(models.Model):
    """
    Modelo principal para gestionar restricciones de acceso por PIN a módulos de Odoo.
    Cada registro representa una regla de acceso para un menú/módulo específico.
    """
    _name = 'module.access.pin'
    _description = 'Restricción de Acceso por PIN'
    _rec_name = 'menu_id'

    name = fields.Char(
        string='Nombre',
        compute='_compute_name',
        store=True,
    )
    menu_id = fields.Many2one(
        'ir.ui.menu',
        string='Módulo / Menú',
        required=True,
        ondelete='cascade',
        help='Seleccione el menú principal (aplicación) que desea proteger con PIN.',
        domain=[('parent_id', '=', False)],
    )
    active = fields.Boolean(
        string='Activo',
        default=True,
    )
    pin_hash = fields.Char(
        string='PIN (hash)',
        copy=False,
        help='El PIN se almacena de forma segura como hash SHA-256.',
    )
    # PIN de entrada (no almacenado en BD)
    pin = fields.Char(
        string='PIN / Contraseña',
        store=False,
        copy=False,
        help='Ingrese el PIN de 4 a 8 dígitos para proteger este módulo. No se almacena en texto plano.',
    )
    pin_confirm = fields.Char(
        string='Confirmar PIN',
        store=False,
        copy=False,
    )
    user_ids = fields.Many2many(
        'res.users',
        'module_access_pin_user_rel',
        'pin_id',
        'user_id',
        string='Usuarios Exentos',
        help='Usuarios que pueden acceder sin PIN. Si está vacío, todos requieren PIN.',
    )
    employee_ids = fields.Many2many(
        'hr.employee',
        'module_access_pin_employee_rel',
        'pin_id',
        'employee_id',
        string='Empleados exentos',
        help='Los usuarios vinculados a estos empleados podrán entrar sin PIN. El empleado debe tener un usuario activo de Odoo.',
    )

    employee_id = fields.Many2one(
        'hr.employee', string='Empleado', ondelete='restrict',
        help='Empleado que se identificará con su PIN, aunque se comparta la cuenta de Odoo.',
    )
    employee_has_user = fields.Boolean(compute='_compute_employee_has_user')

    @api.depends('employee_id', 'employee_id.user_id')
    def _compute_employee_has_user(self):
        for rule in self:
            rule.employee_has_user = bool(rule.employee_id.sudo().user_id)

    def _is_pin_exempt(self):
        self.ensure_one()
        return not self.employee_id and self.env.user in self.user_ids

    description = fields.Text(
        string='Descripción',
    )
    access_count = fields.Integer(
        string='Intentos de Acceso',
        default=0,
        readonly=True,
    )

    @api.depends('menu_id')
    def _compute_name(self):
        for rec in self:
            rec.name = rec.menu_id.name if rec.menu_id else ''

    _sql_constraints = [
        ('menu_employee_unique', 'UNIQUE(menu_id, employee_id)', 'Ya existe un PIN para este empleado y aplicación.'),
    ]

    def init(self):
        # Las instalaciones anteriores solo permitían una regla por aplicación.
        self.env.cr.execute('ALTER TABLE module_access_pin DROP CONSTRAINT IF EXISTS module_access_pin_menu_id_unique')

    def _hash_pin(self, pin):
        """Genera hash SHA-256 del PIN."""
        return hashlib.sha256(pin.encode('utf-8')).hexdigest()

    def _validate_pin_values(self, vals):
        pin = vals.get('pin')
        if pin:
            if not 4 <= len(pin) <= 20:
                raise ValidationError(_('El PIN debe tener entre 4 y 20 caracteres.'))
            if vals.get('pin_confirm') and vals['pin_confirm'] != pin:
                raise ValidationError(_('El PIN y la confirmación no coinciden.'))

    @api.model
    def _get_master_hash(self):
        return self.env['ir.config_parameter'].sudo().get_param('module_access_pin.master_hash', '')

    @api.model
    def _encode_master(self, password):
        return pbkdf2_sha512.hash(password)

    @api.model
    def _verify_master(self, password):
        encoded = self._get_master_hash()
        return bool(encoded and pbkdf2_sha512.verify(password, encoded))

    def _check_pin_management(self):
        if self.env.su:
            return
        if self.env.user.has_group('base.group_system') and not self._get_master_hash():
            return
        grant = request.session.get('module_pin_management', {}) if request and request.session else {}
        if (not self.env.user.has_group('base.group_system')
                or grant.get('uid') != self.env.uid
                or grant.get('expires', 0) <= time.time()
                or not self._get_master_hash()
                or grant.get('hash') != self._get_master_hash()):
            raise AccessError(_('Ingrese la contraseña maestra desde Ajustes → Restricción PIN → Administrar restricciones.'))

    @api.model
    def action_open_management(self):
        if not self.env.user.has_group('base.group_system'):
            raise AccessError(_('Se requiere acceso a Ajustes.'))
        action = ('module_access_pin_V18.action_module_pin_unlock' if self._get_master_hash()
                  else 'module_access_pin_V18.action_module_access_pin')
        return self.env['ir.actions.actions']._for_xml_id(action)

    @api.model
    def settings_requires_password(self):
        if not self.env.user.has_group('base.group_system'):
            raise AccessError(_('Se requiere acceso a Ajustes.'))
        return bool(self._get_master_hash())

    @api.model
    def authenticate_settings(self, password):
        if not self.env.user.has_group('base.group_system'):
            raise AccessError(_('Se requiere acceso a Ajustes.'))
        if not request or not request.session:
            raise AccessError(_('Se requiere una sesión de Odoo.'))
        request.session.pop('module_pin_management', None)
        if not self._verify_master(password or ''):
            return False
        request.session['module_pin_management'] = {
            'uid': self.env.uid,
            'hash': self._get_master_hash(),
            'expires': time.time() + 900,
        }
        return True

    @api.model_create_multi
    def create(self, vals_list):
        self._check_pin_management()
        for vals in vals_list:
            self._validate_pin_values(vals)
            if vals.get('pin'):
                vals['pin_hash'] = self._hash_pin(vals['pin'])
                vals.pop('pin', None)
                vals.pop('pin_confirm', None)
        return super().create(vals_list)

    def write(self, vals):
        self._check_pin_management()
        self._validate_pin_values(vals)
        if vals.get('pin'):
            vals['pin_hash'] = self._hash_pin(vals['pin'])
            vals.pop('pin', None)
            vals.pop('pin_confirm', None)
        return super().write(vals)

    def unlink(self):
        self._check_pin_management()
        return super().unlink()

    def action_verify_pin(self, pin_input, user_id=None):
        """
        Verifica el PIN ingresado.
        Retorna True si el acceso es permitido, False si es denegado.
        """
        self.ensure_one()
        if self.employee_id:
            employee = self.employee_id.sudo()
            if not employee.active or employee.user_id != self.env.user:
                return False
        # Verificar si el usuario está exento
        if self._is_pin_exempt():
            return True
        # Verificar el PIN
        if not self.pin_hash:
            return True  # Sin PIN configurado, acceso libre
        hashed = self._hash_pin(pin_input)
        result = (hashed == self.pin_hash)
        # Incrementar contador de intentos
        self.sudo().write({'access_count': self.access_count + 1})
        return result

    @api.model
    def _pin_root_menu(self, menu_id):
        menu = self.env['ir.ui.menu'].sudo().browse(int(menu_id or 0)).exists()
        while menu.parent_id:
            menu = menu.parent_id
        return menu

    @api.model
    def check_menu_access(self, menu_id):
        menu = self._pin_root_menu(menu_id)
        if menu and any(
            menu == self.env.ref(xmlid, raise_if_not_found=False)
            for xmlid in PIN_EXEMPT_MENU_XMLIDS
        ):
            return {'requires_pin': False}
        settings_menu = self.env.ref('base.menu_administration')
        bootstrap = (not self._get_master_hash() and menu == settings_menu
                     and self.env.user.has_group('base.group_system'))
        if bootstrap:
            return {'requires_pin': False, 'setup_required': True}
        rules = self.sudo().search([
            ('menu_id', '=', menu.id), ('active', '=', True),
            ('employee_id.active', '=', True), ('pin_hash', '!=', False),
        ]) if menu else self.browse()
        employees = rules.mapped('employee_id').sorted('name')
        # Ajustes y Aplicaciones se reservan para la contraseña maestra.
        admin_menus = self.env.ref('base.menu_apps', raise_if_not_found=False)
        if menu == settings_menu or menu == admin_menus:
            employees = self.env['hr.employee']
        return {
            'requires_pin': True,
            'menu_name': menu.name if menu else _('Acceso al sistema'),
            'employees': [{'id': e.id, 'name': e.name} for e in employees],
            'master_configured': bool(self._get_master_hash()),
            'master_only': menu == settings_menu or menu == admin_menus,
        }

    @api.model
    def validate_pin_for_menu(self, menu_id, pin_input, employee_id=None):
        # La cuenta de Odoo puede ser compartida; el PIN identifica al empleado.
        if not isinstance(pin_input, str) or not pin_input:
            return False
        if self._verify_master(pin_input):
            if request and request.session:
                request.session['module_pin_management'] = {
                    'uid': self.env.uid, 'hash': self._get_master_hash(),
                    'expires': time.time() + 900,
                }
            return True
        menu = self._pin_root_menu(menu_id)
        if not menu or not employee_id:
            return False
        admin_menus = [self.env.ref('base.menu_administration').id]
        apps = self.env.ref('base.menu_apps', raise_if_not_found=False)
        if apps:
            admin_menus.append(apps.id)
        if menu.id in admin_menus:
            return False
        rule = self.sudo().search([
            ('menu_id', '=', menu.id), ('employee_id', '=', int(employee_id)),
            ('employee_id.active', '=', True), ('active', '=', True),
            ('pin_hash', '!=', False),
        ], limit=1)
        if not rule:
            return False
        valid = rule._hash_pin(pin_input) == rule.pin_hash
        rule.write({'access_count': rule.access_count + 1})
        return valid
