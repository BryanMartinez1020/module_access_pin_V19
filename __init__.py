# -*- coding: utf-8 -*-
from . import models

from .hooks import uninstall_hook


def pre_init_hook(env):
    """Adopt V18 external IDs so the V19 install reuses existing records."""
    env.cr.execute(
        """
        UPDATE ir_model_data AS legacy
           SET module = %s
         WHERE legacy.module = %s
           AND NOT EXISTS (
               SELECT 1
                 FROM ir_model_data AS current
                WHERE current.module = %s
                  AND current.name = legacy.name
           )
        """,
        ("module_access_pin_V19", "module_access_pin_V18", "module_access_pin_V19"),
    )
