/** @odoo-module **/
import { Component, useState, useEffect, useSubEnv } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { SettingsPage } from "@web/webclient/settings_form_view/settings/settings_page";
import { SettingsApp } from "@web/webclient/settings_form_view/settings/settings_app";

class SettingsPinGate extends Component {
    static template = "module_access_pin_V19.SettingsPinGate";
    static components = { Dialog };
    static props = { close: Function, done: Function };
    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        this.state = useState({ password: "", visible: false, busy: false });
    }
    async confirm() {
        if (this.state.busy) return;
        this.state.busy = true;
        try {
            const valid = await this.orm.call("module.access.pin", "authenticate_settings", [this.state.password]);
            if (!valid) this.notification.add("Contraseña incorrecta. Acceso denegado.", { type: "danger" });
            this.props.done(valid);
            this.props.close();
        } catch (error) {
            this.notification.add("No se pudo validar la contraseña. Acceso denegado.", { type: "danger" });
            this.props.done(false);
            this.props.close();
        } finally {
            this.state.busy = false;
        }
    }
}

patch(SettingsPage.prototype, {
    setup() {
        super.setup(...arguments);
        useSubEnv({ pinExitSettings: () => {
            const fallback = this.props.modules.find((m) => m.key !== "module_access_pin_V19");
            if (fallback) this.onSettingTabClick(fallback.key);
        } });
    },
});

patch(SettingsApp.prototype, {
    setup() {
        super.setup(...arguments);
        this.pinGate = useState({ allowed: this.props.key !== "module_access_pin_V19" });
        if (this.props.key !== "module_access_pin_V19") return;
        const orm = useService("orm");
        const dialog = useService("dialog");
        const notification = useService("notification");
        let closeDialog;
        let version = 0;
        useEffect(() => {
            const current = ++version;
            this.pinGate.allowed = false;
            if (this.props.selectedTab !== "module_access_pin_V19") return;
            let completed = false;
            const finish = (valid) => {
                if (current !== version) return;
                completed = true;
                this.pinGate.allowed = valid;
                if (!valid) this.env.pinExitSettings?.();
            };
            orm.call("module.access.pin", "settings_requires_password", []).then((required) => {
                if (current !== version) return;
                if (!required) { finish(true); return; }
                closeDialog = dialog.add(SettingsPinGate, { done: finish }, {
                    onClose: () => { if (!completed) finish(false); },
                });
            }).catch(() => {
                notification.add("No se pudo comprobar el acceso.", { type: "danger" });
                finish(false);
            });
            return () => {
                version++;
                if (closeDialog) { closeDialog(); closeDialog = undefined; }
            };
        }, () => [this.props.selectedTab]);
    },
});
