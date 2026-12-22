# -*- coding: utf-8 -*-
{
    'name': 'module_access_pin_V19',
    'version': '19.0.1.0.0',
    'summary': 'Protege módulos de Odoo con PIN o contraseña de acceso',
    'description': """
        Módulo de Restricción de Acceso por PIN
        ========================================
        Permite proteger cualquier módulo/aplicación de Odoo con un PIN.
        - Configura PIN por módulo
        - Usuarios exentos sin PIN
        - Administración desde Configuraciones (debajo de Punto de Venta)
        - El PIN se guarda cifrado (SHA-256)
    """,
    'author': 'Velatek',
    'website': '',
    'category': 'Extra Rights',
    'sequence': 350,
    'depends': ['base', 'web', 'web_enterprise', 'hr'],
    'external_dependencies': {'python': ['cryptography']},
    'data': [
        'security/ir.model.access.csv',
        'views/module_access_pin_views.xml',
        'views/pin_unlock_views.xml',
        'views/res_config_settings_views.xml',
        'views/menu_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'module_access_pin_V19/static/src/css/module_pin.css',
            'module_access_pin_V19/static/src/js/module_pin_dialog.js',
            'module_access_pin_V19/static/src/js/application_access_service.js',
            'module_access_pin_V19/static/src/js/password_visibility_field.js',
            'module_access_pin_V19/static/src/js/settings_access_gate.js',
            'module_access_pin_V19/static/src/xml/module_pin_dialog.xml',
            'module_access_pin_V19/static/src/xml/password_visibility_field.xml',
            'module_access_pin_V19/static/src/xml/settings_access_gate.xml',
        ],
    },
    'images': ['static/description/icon.svg'],
    'pre_init_hook': 'pre_init_hook',
    'uninstall_hook': 'uninstall_hook',
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}

