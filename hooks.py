def uninstall_hook(env):
    """Retirar únicamente los parámetros propiedad de este módulo."""
    env['ir.config_parameter'].sudo().search([
        ('key', '=like', 'module_access_pin.%'),
    ]).unlink()
