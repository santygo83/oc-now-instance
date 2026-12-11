/**
 * (STORY-003) Medical devices in the CMDB.
 * HcnisDeviceService script include, a filtered navigator module, 4 demo CIs,
 * and an ATF test (server-side) covering isMedical/isCritical.
 */
import '@servicenow/sdk/global'
import { Record, ScriptInclude, Test, TestSuite } from '@servicenow/sdk/core'

import { appMenu } from './EPIC_20_STORY001_app-shell.now'

ScriptInclude({
    $id: Now.ID['hcnis-device-service'],
    name: 'HcnisDeviceService',
    script: Now.include('../server/HcnisDeviceService.server.js'),
    description: 'Medical device helpers: isMedical(ci), isCritical(ci)',
    active: true,
})

Record({
    $id: Now.ID['module-medical-devices'],
    table: 'sys_app_module',
    data: {
        title: 'Medical devices',
        application: appMenu,
        link_type: 'FILTER',
        name: 'cmdb_ci_hardware',
        filter: 'category=Medical device',
        order: 300,
        active: true,
    },
})

export const deviceVentilator = Record({
    $id: Now.ID['device-icu-ventilator-01'],
    $meta: { installMethod: 'demo' },
    table: 'cmdb_ci_hardware',
    data: {
        name: 'ICU Ventilator 01',
        category: 'Medical device',
        subcategory: 'Ventilator',
        serial_number: 'HC-VEN-0001',
        model_number: 'VEN-2000',
        install_status: '1',
        operational_status: '1',
    },
})

export const deviceInfusionPump = Record({
    $id: Now.ID['device-icu-infusion-pump-01'],
    $meta: { installMethod: 'demo' },
    table: 'cmdb_ci_hardware',
    data: {
        name: 'ICU Infusion Pump 01',
        category: 'Medical device',
        subcategory: 'Infusion pump',
        serial_number: 'HC-INF-0001',
        model_number: 'INF-550',
        install_status: '1',
        operational_status: '1',
    },
})

export const deviceUltrasound = Record({
    $id: Now.ID['device-radiology-ultrasound-01'],
    $meta: { installMethod: 'demo' },
    table: 'cmdb_ci_hardware',
    data: {
        name: 'Radiology Ultrasound 01',
        category: 'Medical device',
        subcategory: 'Ultrasound',
        serial_number: 'HC-US-0001',
        model_number: 'US-900',
        install_status: '1',
        operational_status: '1',
    },
})

export const deviceLabAnalyzer = Record({
    $id: Now.ID['device-lab-analyzer-01'],
    $meta: { installMethod: 'demo' },
    table: 'cmdb_ci_hardware',
    data: {
        name: 'Lab Analyzer 01',
        category: 'Medical device',
        subcategory: 'Lab analyzer',
        serial_number: 'HC-LAB-0001',
        model_number: 'LAB-1200',
        install_status: '1',
        operational_status: '1',
    },
})

const criticalDevicesTest = Test(
    {
        $id: Now.ID['hcnis-critical-devices-test'],
        name: 'HCNIS: critical medical devices',
        description:
            'Instantiates HcnisDeviceService and asserts that the ventilator and infusion pump are critical, the ultrasound and lab analyzer are not, non-medical devices are never critical, and that changing x_2325281_hcnis.kritis.device_types changes the answer (then restores it).',
        active: true,
        failOnServerError: true,
    },
    (atf) => {
        atf.server.runServerSideScript({
            $id: Now.ID['hcnis-critical-devices-step'],
            script: `
(function (outputs, steps, params, stepResult, assertEqual) {
    var propName = 'x_2325281_hcnis.kritis.device_types';
    var svc = new HcnisDeviceService();

    function findCiBySerial(serial) {
        var gr = new GlideRecord('cmdb_ci_hardware');
        gr.addQuery('serial_number', serial);
        gr.setLimit(1);
        gr.query();
        if (gr.next()) { return gr; }
        return null;
    }

    var ventilator = findCiBySerial('HC-VEN-0001');
    var pump = findCiBySerial('HC-INF-0001');
    var ultrasound = findCiBySerial('HC-US-0001');
    var analyzer = findCiBySerial('HC-LAB-0001');

    assertEqual({ name: 'ventilator is medical', shouldbe: true, value: svc.isMedical(ventilator) });
    assertEqual({ name: 'ventilator is critical', shouldbe: true, value: svc.isCritical(ventilator) });
    assertEqual({ name: 'infusion pump is critical', shouldbe: true, value: svc.isCritical(pump) });
    assertEqual({ name: 'ultrasound is not critical', shouldbe: false, value: svc.isCritical(ultrasound) });
    assertEqual({ name: 'lab analyzer is not critical', shouldbe: false, value: svc.isCritical(analyzer) });

    var nonMedical = new GlideRecord('cmdb_ci_hardware');
    nonMedical.addQuery('category', '!=', 'Medical device');
    nonMedical.setLimit(1);
    nonMedical.query();
    if (nonMedical.next()) {
        assertEqual({ name: 'non-medical is not medical', shouldbe: false, value: svc.isMedical(nonMedical) });
        assertEqual({ name: 'non-medical is not critical', shouldbe: false, value: svc.isCritical(nonMedical) });
    }

    var original = gs.getProperty(propName, '');
    try {
        gs.setProperty(propName, 'Ultrasound');
        assertEqual({ name: 'ultrasound critical after property change', shouldbe: true, value: svc.isCritical(ultrasound) });
        assertEqual({ name: 'ventilator not critical after property change', shouldbe: false, value: svc.isCritical(ventilator) });
    } finally {
        gs.setProperty(propName, original);
    }

    stepResult.setOutputMessage('HcnisDeviceService verified');
})(outputs, steps, params, stepResult, assertEqual);
`,
        })
    }
)

TestSuite({
    $id: Now.ID['hcnis-test-suite'],
    name: 'Health Device NIS2',
    description: 'Server-side logic for Health Device NIS2',
    tests: [criticalDevicesTest],
})
