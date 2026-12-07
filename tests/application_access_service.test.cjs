// Run with node; tests the service without an Odoo browser or production database.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
(async () => {
    let definition;
    const router = { current: {} };
    const source = fs.readFileSync(path.join(__dirname, '../static/src/js/application_access_service.js'), 'utf8')
        .replace(/^import .*;\n/gm, '');
    vm.runInNewContext(source, {
        registry: { category: () => ({ add: (_name, value) => { definition = value; } }) },
        router, browser: { sessionStorage: { getItem: () => null } }, ModulePinDialog: class {},
    });
    const items = [
        { id: 1, appID: 1, actionID: 101 }, { id: 2, appID: 2, actionID: 102 },
        { id: 3, appID: 1, actionID: 103 },
    ];
    const opened = [];
    let prompts = 0;
    let allow = true;
    let unavailable = false;
    let loaded = 0;
    const action = { doAction: async (id) => opened.push(id), loadState: async () => { loaded++; return true; } };
    const menu = {
        getAll: () => items, getMenu: (id) => items.find((m) => m.id === id),
        selectMenu: async (item) => action.doAction(item.actionID),
    };
    definition.start({}, {
        menu, action, notification: { add: () => {} },
        orm: { call: async () => {
            if (unavailable) throw Error('offline');
            return { requires_pin: true, menu_name: 'App', employees: [], master_configured: true };
        } },
        dialog: { add: (_component, props, options) => {
            prompts++;
            if (allow) props.done(true);
            options.onClose();
        } },
    });
    await menu.selectMenu(1);
    assert.equal(prompts, 1);
    assert.equal(opened.at(-1), 101);
    await menu.selectMenu(3);
    assert.equal(prompts, 1, 'Submenu in the authenticated app should not ask twice');
    await menu.selectMenu(1);
    assert.equal(prompts, 2, 'Entering the root app again must ask again');
    allow = false;
    const before = opened.length;
    await menu.selectMenu(2);
    assert.equal(opened.length, before, 'Cancel must not open the other app');
    allow = true;
    await action.doAction(102);
    assert.equal(opened.at(-1), 102);
    router.current = { actionStack: [{ action: 101 }] };
    allow = false;
    await action.loadState();
    assert.equal(loaded, 0, 'Rejected direct route must not load its view');
    assert.equal(opened.at(-1), 'menu');
    unavailable = true;
    const previous = opened.length;
    await menu.selectMenu(1);
    assert.equal(opened.length, previous, 'RPC failure must not open an application');
    console.log('PASS: application entry, submenu, repeated entry, cancel, direct action, direct route, RPC failure');
})().catch((error) => { console.error(error); process.exitCode = 1; });
