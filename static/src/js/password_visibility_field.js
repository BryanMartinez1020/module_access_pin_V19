/** @odoo-module **/

import { useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { CharField, charField } from "@web/views/fields/char/char_field";

export class PinPasswordField extends CharField {
    static template = "module_access_pin_V18.PasswordField";

    setup() {
        super.setup();
        this.visibility = useState({ shown: false });
    }

    toggleVisibility() {
        const input = this.input.el;
        const start = input?.selectionStart;
        const end = input?.selectionEnd;
        this.visibility.shown = !this.visibility.shown;
        if (input) {
            input.type = this.visibility.shown ? "text" : "password";
            input.focus();
            if (start !== null && start !== undefined) {
                input.setSelectionRange(start, end);
            }
        }
    }
}

registry.category("fields").add("pin_password", {
    ...charField,
    component: PinPasswordField,
    extractProps: (params) => ({ ...charField.extractProps(params), isPassword: true }),
});
