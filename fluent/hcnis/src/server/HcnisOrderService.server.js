/**
 * (STORY-005) Order processing helpers for the "HCNIS machine order" flow.
 *   getQuantity(item)     -> quantity variable as integer (0 if missing)
 *   isValidQuantity(item) -> quantity is 1..5
 *   getApprover(item)     -> sys_id of the department head of the department variable
 *   getMachineType(item)  -> the hidden machine_type variable
 *   registerDevices(item) -> one cmdb_ci_hardware per unit (Medical device, operational)
 * The item may arrive as a GlideRecord or a sys_id string.
 */
var HcnisOrderService = Class.create();
HcnisOrderService.prototype = {
    initialize: function () {},

    _toSysId: function (record) {
        if (!record) {
            return '';
        }
        if (typeof record === 'string') {
            return record;
        }
        return record.getUniqueValue() || '';
    },

    _freshItem: function (item) {
        var id = this._toSysId(item);
        if (!id) {
            return null;
        }
        var gr = new GlideRecord('sc_req_item');
        if (gr.get(id)) {
            return gr;
        }
        return null;
    },

    _variable: function (item, name) {
        var it = this._freshItem(item);
        if (!it) {
            return '';
        }
        var v = it.variables[name];
        return (v === null || v === undefined) ? '' : String(v);
    },

    getQuantity: function (item) {
        var v = this._variable(item, 'quantity');
        if (!v) {
            return 0;
        }
        var n = parseInt(v, 10);
        return isNaN(n) ? 0 : n;
    },

    isValidQuantity: function (item) {
        var n = this.getQuantity(item);
        return n >= 1 && n <= 5;
    },

    getMachineType: function (item) {
        return this._variable(item, 'machine_type') || 'Medical device';
    },

    getApprover: function (item) {
        var deptId = this._variable(item, 'department');
        if (!deptId) {
            return '';
        }
        var d = new GlideRecord('cmn_department');
        if (d.get(deptId)) {
            return d.getValue('dept_head') || '';
        }
        return '';
    },

    registerDevices: function (item) {
        var qty = this.getQuantity(item);
        if (qty < 1) {
            return 0;
        }
        var it = this._freshItem(item);
        if (!it) {
            return 0;
        }
        var machineType = this.getMachineType(it);
        var deptId = this._variable(it, 'department');
        var locationId = this._variable(it, 'location');
        var number = it.getValue('number') || it.getUniqueValue();
        var created = 0;
        for (var i = 1; i <= qty; i++) {
            var serial = 'HC-' + number + '-' + i;
            var ci = new GlideRecord('cmdb_ci_hardware');
            ci.initialize();
            ci.setValue('name', machineType + ' ' + serial);
            ci.setValue('category', 'Medical device');
            ci.setValue('subcategory', machineType);
            ci.setValue('serial_number', serial);
            ci.setValue('install_status', '1');
            ci.setValue('operational_status', '1');
            if (deptId) {
                ci.setValue('department', deptId);
            }
            if (locationId) {
                ci.setValue('location', locationId);
            }
            if (ci.insert()) {
                created++;
            }
        }
        return created;
    },

    type: 'HcnisOrderService'
};
