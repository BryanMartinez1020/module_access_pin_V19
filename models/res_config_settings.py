from cryptography.fernet import Fernet

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, ValidationError


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    pin_master_current = fields.Char(string='Contraseña maestra actual')
    pin_master_new = fields.Char(string='Nueva contraseña maestra')
    pin_master_confirm = fields.Char(string='Confirmar contraseña maestra')
    pin_master_registered = fields.Boolean(compute='_compute_pin_master_registered')

    def _compute_pin_master_registered(self):
        registered = bool(self.env['module.access.pin']._get_master_hash())
        for settings in self:
            settings.pin_master_registered = registered

    @api.model
    def get_values(self):
        values = super().get_values()
        values['pin_master_registered'] = bool(self.env['module.access.pin']._get_master_hash())
        return values

    def _save_pin_master(self):
        self.ensure_one()
        if self.pin_master_new:
            if not self.env.user.has_group('base.group_system'):
                raise AccessError(_('Solo los administradores de Ajustes pueden configurar la contraseña maestra.'))
            rules = self.env['module.access.pin']
            current_hash = rules._get_master_hash()
            if current_hash and not rules._verify_master(self.pin_master_current or ''):
                raise AccessError(_('La contraseña maestra actual es incorrecta.'))
            if len(self.pin_master_new) < 8:
                raise ValidationError(_('La contraseña maestra debe tener al menos 8 caracteres.'))
            if self.pin_master_new != self.pin_master_confirm:
                raise ValidationError(_('La confirmación de la contraseña maestra no coincide.'))
            encoded = rules._encode_master(self.pin_master_new)
            params = self.env['ir.config_parameter'].sudo()
            key = params.get_param('module_access_pin.master_key')
            if not key:
                key = Fernet.generate_key().decode()
                params.set_param('module_access_pin.master_key', key)
            encrypted = Fernet(key.encode()).encrypt(self.pin_master_new.encode()).decode()
            params.set_param('module_access_pin.master_encrypted', encrypted)
            params.set_param('module_access_pin.master_hash', encoded)
            self.invalidate_recordset(['pin_master_registered'])
        self.write({'pin_master_current': False, 'pin_master_new': False, 'pin_master_confirm': False})

    def action_save_pin_master(self):
        self.ensure_one()
        if not self.env.user.has_group('base.group_system'):
            raise AccessError(_('Solo los administradores de Ajustes pueden configurar la contraseña maestra.'))
        if not self.pin_master_new:
            raise ValidationError(_('Ingrese la nueva contraseña maestra y su confirmación.'))
        self._save_pin_master()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Contraseña maestra'),
                'message': _('La contraseña maestra se guardó correctamente.'),
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.client', 'tag': 'soft_reload'},
            },
        }

    def set_values(self):
        self.ensure_one()
        self._save_pin_master()
        return super().set_values()
