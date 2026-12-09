/**
 * (STORY-003) Helpers for medical devices stored in the CMDB.
 *   isMedical(ci)  -> true when the CI's category is "Medical device"
 *   isCritical(ci) -> true when medical AND its subcategory is listed in the
 *                     system property x_2325281_hcnis.kritis.device_types
 *                     (comma-separated, matched case-insensitively).
 * No GlideRecord queries: only the passed CI record and the system property are read.
 */
var HcnisDeviceService = Class.create();
HcnisDeviceService.prototype = {
    initialize: function () {},

    isMedical: function (ci) {
        if (!ci) {
            return false;
        }
        return ci.getValue('category') === 'Medical device';
    },

    isCritical: function (ci) {
        if (!this.isMedical(ci)) {
            return false;
        }
        var subcategory = ci.getValue('subcategory');
        if (!subcategory) {
            return false;
        }
        var deviceTypes = gs.getProperty('x_2325281_hcnis.kritis.device_types', '');
        if (!deviceTypes) {
            return false;
        }
        var target = subcategory.trim().toLowerCase();
        var types = deviceTypes.split(',');
        for (var i = 0; i < types.length; i++) {
            if (types[i].trim().toLowerCase() === target) {
                return true;
            }
        }
        return false;
    },

    type: 'HcnisDeviceService'
};
