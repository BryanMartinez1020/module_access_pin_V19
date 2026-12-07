/** @odoo-module **/
import { registry } from "@web/core/registry";
import { router } from "@web/core/browser/router";
import { browser } from "@web/core/browser/browser";
import { ModulePinDialog } from "./module_pin_dialog";

registry.category("services").add("module_pin_access", {
    dependencies: ["menu", "action", "dialog", "orm", "notification"],
    start(env, { menu, action, dialog, orm, notification }) {
        let activeApp = null;
        let insideMenu = false;
        let pending;
        const originalSelect = menu.selectMenu.bind(menu);
        const originalAction = action.doAction.bind(action);
        const originalLoad = action.loadState.bind(action);
        const appFor = (item) => item && (item.appID || item.id);
        async function ask(appId, force = false) {
            if (!force && activeApp === appId) return true;
            if (pending) return false;
            pending = (async () => {
                try {
                    const info = await orm.call("module.access.pin", "check_menu_access", [appId || 0]);
                    if (!info.requires_pin) { activeApp = appId; return true; }
                    const valid = await new Promise((resolve) => {
                        let answered = false;
                        dialog.add(ModulePinDialog, {
                            menuId: appId || 0, moduleName: info.menu_name,
                            employees: info.employees || [], masterConfigured: info.master_configured,
                            masterOnly: Boolean(info.master_only),
                            done: (ok) => { answered = true; resolve(ok); },
                        }, { onClose: () => { if (!answered) resolve(false); } });
                    });
                    if (valid) activeApp = appId;
                    return valid;
                } catch (error) {
                    notification.add("No se pudo verificar el acceso. La aplicación permanece bloqueada.", { type: "danger" });
                    return false;
                }
            })();
            try { return await pending; } finally { pending = undefined; }
        }
        menu.selectMenu = async (item) => {
            item = typeof item === "number" ? menu.getMenu(item) : item;
            if (!item) return;
            const app = appFor(item);
            // Seleccionar una aplicación desde su raíz siempre vuelve a pedir el PIN.
            if (!await ask(app, item.id === app)) return;
            insideMenu = true;
            try { return await originalSelect(item); } finally { insideMenu = false; }
        };
        action.doAction = async (request, options = {}) => {
            if (!insideMenu && request !== "menu") {
                const key = typeof request === "object" ? request?.id : request;
                const item = menu.getAll().find((m) => String(m.actionID) === String(key) || m.actionPath === key);
                if (item && !await ask(appFor(item))) return;
            }
            return originalAction(request, options);
        };
        action.loadState = async (...args) => {
            const stack = router.current.actionStack || [];
            const first = stack[0]?.action;
            if (first === "menu") { activeApp = null; return originalLoad(...args); }
            if (stack.length || router.current.menu_id) {
                const item = menu.getAll().find((m) => m.actionID === first || m.actionPath === first);
                const app = appFor(item) || Number(router.current.menu_id || browser.sessionStorage.getItem("menu_id")) || 0;
                if (!await ask(app)) { await originalAction("menu"); return true; }
            }
            return originalLoad(...args);
        };
        return { ask };
    },
});
