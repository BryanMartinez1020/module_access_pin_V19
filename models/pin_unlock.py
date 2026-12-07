import time
from cryptography.fernet import Fernet

from odoo import fields, models, _
from odoo.exceptions import AccessError, UserError
from odoo.http import request


class ModulePinUnlock(models.TransientModel):
    _name = 'module.pin.unlock'
    _description = 'Desbloquear administración de PIN'

    password = fields.Char(string='Contraseña maestra', copy=False)

    registered_password = fields.Char(string='Contraseña registrada', readonly=True, copy=False)

    def action_unlock(self):
        self.ensure_one()
        if not self.env.user.has_group('base.group_system'):
            raise AccessError(_('Se requiere acceso a Ajustes.'))
        if not self.password:
            raise UserError(_('Ingrese la contraseña maestra para continuar.'))
        rules = self.env['module.access.pin']
        if not rules._get_master_hash():
            raise UserError(_('Configure y guarde primero una contraseña maestra en Ajustes → Restricción PIN.'))
        if not rules._verify_master(self.password or ''):
            raise AccessError(_('Contraseña maestra incorrecta.'))
        if not request or not request.session:
            raise AccessError(_('Abra esta opción desde su sesión de Odoo.'))
        if self.env.context.get('pin_reveal_master'):
            params = self.env['ir.config_parameter'].sudo()
            key = params.get_param('module_access_pin.master_key')
            encrypted = params.get_param('module_access_pin.master_encrypted')
            if not key or not encrypted:
                raise UserError(_('La contraseña anterior solo tiene hash. Cámbiela una vez para poder consultarla.'))
            self.registered_password = Fernet(key.encode()).decrypt(encrypted.encode()).decode()
            self.password = False
            return {
                'type': 'ir.actions.act_window', 'res_model': self._name,
                'res_id': self.id, 'view_mode': 'form',
                'view_id': self.env.ref('module_access_pin_V18.view_module_pin_reveal_form').id,
                'target': 'new',
            }
        self.password = False
        request.session['module_pin_management'] = {
            'uid': self.env.uid,
            'hash': rules._get_master_hash(),
            'expires': time.time() + 900,
        }
        return self.env['ir.actions.actions']._for_xml_id('module_access_pin_V18.action_module_access_pin')
