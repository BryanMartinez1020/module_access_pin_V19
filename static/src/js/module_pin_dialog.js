/** @odoo-module **/
import { Component, useState, useRef, onMounted } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { useService } from "@web/core/utils/hooks";

export class ModulePinDialog extends Component {
    static template = "module_access_pin_V19.ModulePinDialog";
    static components = { Dialog };
    static props = { menuId: Number, moduleName: String, employees: Array,
        masterConfigured: Boolean, masterOnly: Boolean, done: Function, close: Function };
    setup() {
        this.orm = useService("orm");
        this.state = useState({ employeeId: "", pin: "", visible: false, loading: false, error: "" });
        this.input = useRef("pin");
        onMounted(() => this.input.el?.focus());
    }
    async confirm() {
        if (this.state.loading) return;
        if (!this.state.pin) { this.state.error = "Ingrese su PIN o la contraseña maestra."; return; }
        this.state.loading = true;
        try {
            const valid = await this.orm.call("module.access.pin", "validate_pin_for_menu", [
                this.props.menuId, this.state.pin, Number(this.state.employeeId) || false,
            ]);
            if (valid) { this.props.done(true); this.props.close(); }
            else { this.state.error = "PIN o contraseña incorrectos. No se permite el acceso."; this.state.pin = ""; }
        } catch (error) {
            this.state.error = "No se pudo comprobar el acceso. Intente nuevamente.";
        } finally { this.state.loading = false; }
    }
}
