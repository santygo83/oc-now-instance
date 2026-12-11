/**
 * (STORY-007) Compliance check process helpers.
 *   generateChecksForDevice  -> one check per active control (no duplicates)
 *   generateChecksForControl -> one check per medical device (no duplicates)
 *   dateNextReview           -> when result leaves not_checked, set next_review = today + review_months
 *   resetOverdueChecks       -> overdue checks back to not_checked; fires one event when any reset
 *   getScore                 -> compliant / all checks as a percentage
 */
var HcnisComplianceService = Class.create();
HcnisComplianceService.prototype = {
    initialize: function () {},

    _existingControlIds: function (deviceId) {
        var existing = {};
        var check = new GlideRecord('x_2325281_hcnis_check');
        check.addQuery('device', deviceId);
        check.query();
        while (check.next()) {
            existing[check.getValue('control')] = true;
        }
        return existing;
    },

    _existingDeviceIds: function (controlId) {
        var existing = {};
        var check = new GlideRecord('x_2325281_hcnis_check');
        check.addQuery('control', controlId);
        check.query();
        while (check.next()) {
            existing[check.getValue('device')] = true;
        }
        return existing;
    },

    _createCheck: function (deviceId, controlId) {
        var check = new GlideRecord('x_2325281_hcnis_check');
        check.initialize();
        check.setValue('device', deviceId);
        check.setValue('control', controlId);
        check.setValue('result', 'not_checked');
        check.insert();
    },

    generateChecksForDevice: function (device) {
        var deviceId = device.getUniqueValue();
        var existing = this._existingControlIds(deviceId);
        var count = 0;
        var control = new GlideRecord('x_2325281_hcnis_control');
        control.addQuery('active', true);
        control.query();
        while (control.next()) {
            if (!existing[control.getUniqueValue()]) {
                this._createCheck(deviceId, control.getUniqueValue());
                count++;
            }
        }
        return count;
    },

    generateChecksForControl: function (control) {
        var controlId = control.getUniqueValue();
        var existing = this._existingDeviceIds(controlId);
        var count = 0;
        var device = new GlideRecord('cmdb_ci_hardware');
        device.addQuery('category', 'Medical device');
        device.query();
        while (device.next()) {
            if (!existing[device.getUniqueValue()]) {
                this._createCheck(device.getUniqueValue(), controlId);
                count++;
            }
        }
        return count;
    },

    dateNextReview: function (check, previous) {
        var newResult = check.getValue('result');
        var prevResult = previous ? previous.getValue('result') : 'not_checked';
        if (prevResult === 'not_checked' && newResult !== 'not_checked') {
            if (!check.next_review.changes()) {
                var months = parseInt(gs.getProperty('x_2325281_hcnis.check.review_months', '12'), 10);
                if (isNaN(months) || months < 1) {
                    months = 12;
                }
                var gd = new GlideDateTime();
                gd.addMonthsUTC(months);
                check.setValue('next_review', gd.getDate().getValue());
            }
        }
    },

    resetOverdueChecks: function () {
        var today = new GlideDate();
        var count = 0;
        var gr = new GlideRecord('x_2325281_hcnis_check');
        gr.addQuery('next_review', '<', today.getValue());
        gr.addQuery('result', '!=', 'not_checked');
        gr.query();
        while (gr.next()) {
            var check = new GlideRecord('x_2325281_hcnis_check');
            if (check.get(gr.getUniqueValue())) {
                check.setWorkflow(false);
                check.setValue('result', 'not_checked');
                check.setValue('next_review', '');
                check.update();
                count++;
            }
        }
        if (count > 0) {
            gs.eventQueue('x_2325281_hcnis.checks_overdue', null, String(count), null);
        }
        return count;
    },

    getScore: function () {
        var total = 0;
        var compliant = 0;
        var ga = new GlideAggregate('x_2325281_hcnis_check');
        ga.addAggregate('COUNT');
        ga.query();
        if (ga.next()) {
            total = parseInt(ga.getAggregate('COUNT'), 10);
        }
        var gc = new GlideAggregate('x_2325281_hcnis_check');
        gc.addQuery('result', 'compliant');
        gc.addAggregate('COUNT');
        gc.query();
        if (gc.next()) {
            compliant = parseInt(gc.getAggregate('COUNT'), 10);
        }
        if (total <= 0) {
            return 0;
        }
        return Math.round((compliant / total) * 100);
    },

    type: 'HcnisComplianceService'
};
