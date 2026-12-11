/**
 * (STORY-006) Incident helpers for failed medical devices.
 *   isMedicalDevice / isCriticalDevice -> based on the incident's cmdb_ci
 *   prioritize      -> impact/urgency for critical devices (never lowers priority)
 *   trackDeviceStatus -> device Non-Operational while an incident is open, Operational on close
 *   addNis2Note     -> work note with the NIS2 reporting dates (critical only)
 *   handleAfter     -> after-rule entry point (status + note + critical-incident event)
 */
var HcnisIncidentService = Class.create();
HcnisIncidentService.prototype = {
    initialize: function () {},

    _device: function (incident) {
        var ciId = incident.getValue('cmdb_ci');
        if (!ciId) {
            return null;
        }
        var ci = new GlideRecord('cmdb_ci');
        if (ci.get(ciId)) {
            return ci;
        }
        return null;
    },

    isMedicalDevice: function (incident) {
        var ci = this._device(incident);
        return ci ? ci.getValue('category') === 'Medical device' : false;
    },

    isCriticalDevice: function (incident) {
        var ci = this._device(incident);
        if (!ci || ci.getValue('category') !== 'Medical device') {
            return false;
        }
        var sub = ci.getValue('subcategory');
        if (!sub) {
            return false;
        }
        var types = gs.getProperty('x_2325281_hcnis.kritis.device_types', '');
        if (!types) {
            return false;
        }
        var target = sub.trim().toLowerCase();
        var list = types.split(',');
        for (var i = 0; i < list.length; i++) {
            if (list[i].trim().toLowerCase() === target) {
                return true;
            }
        }
        return false;
    },

    prioritize: function (incident, patientAffected) {
        if (!this.isCriticalDevice(incident)) {
            return;
        }
        var impact = parseInt(incident.getValue('impact'), 10);
        var urgency = parseInt(incident.getValue('urgency'), 10);
        if (isNaN(impact)) {
            impact = 3;
        }
        if (isNaN(urgency)) {
            urgency = 3;
        }
        var targetImpact = patientAffected ? 1 : 2;
        if (impact > targetImpact) {
            incident.setValue('impact', String(targetImpact));
        }
        if (urgency > 1) {
            incident.setValue('urgency', '1');
        }
    },

    _isOpenState: function (state) {
        return state === '1' || state === '2' || state === '3';
    },

    _isClosedState: function (state) {
        return state === '6' || state === '7' || state === '8';
    },

    _setOperational: function (ci, operational) {
        var target = operational ? '1' : '2';
        if (ci.getValue('operational_status') !== target) {
            ci.setValue('operational_status', target);
            ci.update();
        }
    },

    _hasOtherOpenIncident: function (incident) {
        var ciId = incident.getValue('cmdb_ci');
        if (!ciId) {
            return false;
        }
        var gr = new GlideRecord('incident');
        gr.addQuery('cmdb_ci', ciId);
        gr.addQuery('state', '!=', '6');
        gr.addQuery('state', '!=', '7');
        gr.addQuery('state', '!=', '8');
        gr.addQuery('sys_id', '!=', incident.getUniqueValue());
        gr.setLimit(1);
        gr.query();
        return gr.hasNext();
    },

    trackDeviceStatus: function (incident) {
        var ci = this._device(incident);
        if (!ci) {
            return;
        }
        var state = incident.getValue('state');
        if (this._isOpenState(state)) {
            this._setOperational(ci, false);
        } else if (this._isClosedState(state)) {
            if (!this._hasOtherOpenIncident(incident)) {
                this._setOperational(ci, true);
            }
        }
    },

    addNis2Note: function (incident) {
        if (!this.isCriticalDevice(incident)) {
            return;
        }
        var opened = new GlideDateTime(incident.getValue('sys_created_on'));
        var early = new GlideDateTime(opened.getValue());
        early.addSeconds(24 * 3600);
        var notify = new GlideDateTime(opened.getValue());
        notify.addSeconds(72 * 3600);
        var finalReport = new GlideDateTime(notify.getValue());
        finalReport.addMonthsUTC(1);
        var note = 'NIS2 reporting dates (UTC): early warning ' + early.getDisplayValue() +
            '; incident notification ' + notify.getDisplayValue() +
            '; final report ' + finalReport.getDisplayValue() + '.';
        var gr = new GlideRecord('incident');
        if (gr.get(incident.getUniqueValue())) {
            gr.work_notes = note;
            gr.update();
        }
    },

    handleAfter: function (incident) {
        this.trackDeviceStatus(incident);
        if (incident.operation() === 'insert' && this.isCriticalDevice(incident)) {
            this.addNis2Note(incident);
            gs.eventQueue('x_2325281_hcnis.critical_incident', incident, null, null);
        }
    },

    type: 'HcnisIncidentService'
};
