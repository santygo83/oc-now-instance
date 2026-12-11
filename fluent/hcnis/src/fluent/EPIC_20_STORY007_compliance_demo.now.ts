/**
 * (STORY-007) Demo compliance checks: 16 (4 devices x 4 controls).
 * 9 compliant, 3 partly, 2 non-compliant, 2 not checked (score 56%).
 */
import { Record } from '@servicenow/sdk/core'

import {
    controlAccessControlled,
    controlIncidentsHandled,
    controlSupplierSecurity,
    controlFallbackExists,
} from './EPIC_20_STORY002_compliance.now'
import {
    deviceVentilator,
    deviceInfusionPump,
    deviceUltrasound,
    deviceLabAnalyzer,
} from './EPIC_20_STORY003_devices.now'

// Ventilator (3 compliant, 1 partly)
Record({
    $id: Now.ID['check-vent-access'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_check',
    data: { device: deviceVentilator as any, control: controlAccessControlled, result: 'compliant' },
})
Record({
    $id: Now.ID['check-vent-incidents'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_check',
    data: { device: deviceVentilator as any, control: controlIncidentsHandled, result: 'compliant' },
})
Record({
    $id: Now.ID['check-vent-supplier'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_check',
    data: { device: deviceVentilator as any, control: controlSupplierSecurity, result: 'compliant' },
})
Record({
    $id: Now.ID['check-vent-fallback'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_check',
    data: { device: deviceVentilator as any, control: controlFallbackExists, result: 'partly' },
})

// Infusion pump (4 compliant)
Record({
    $id: Now.ID['check-pump-access'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_check',
    data: { device: deviceInfusionPump as any, control: controlAccessControlled, result: 'compliant' },
})
Record({
    $id: Now.ID['check-pump-incidents'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_check',
    data: { device: deviceInfusionPump as any, control: controlIncidentsHandled, result: 'compliant' },
})
Record({
    $id: Now.ID['check-pump-supplier'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_check',
    data: { device: deviceInfusionPump as any, control: controlSupplierSecurity, result: 'compliant' },
})
Record({
    $id: Now.ID['check-pump-fallback'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_check',
    data: { device: deviceInfusionPump as any, control: controlFallbackExists, result: 'compliant' },
})

// Ultrasound (2 compliant, 1 partly, 1 non-compliant)
Record({
    $id: Now.ID['check-us-access'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_check',
    data: { device: deviceUltrasound as any, control: controlAccessControlled, result: 'compliant' },
})
Record({
    $id: Now.ID['check-us-incidents'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_check',
    data: { device: deviceUltrasound as any, control: controlIncidentsHandled, result: 'compliant' },
})
Record({
    $id: Now.ID['check-us-supplier'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_check',
    data: { device: deviceUltrasound as any, control: controlSupplierSecurity, result: 'partly' },
})
Record({
    $id: Now.ID['check-us-fallback'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_check',
    data: { device: deviceUltrasound as any, control: controlFallbackExists, result: 'non_compliant' },
})

// Lab analyzer (1 partly, 1 non-compliant, 2 not checked)
Record({
    $id: Now.ID['check-lab-access'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_check',
    data: { device: deviceLabAnalyzer as any, control: controlAccessControlled, result: 'partly' },
})
Record({
    $id: Now.ID['check-lab-incidents'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_check',
    data: { device: deviceLabAnalyzer as any, control: controlIncidentsHandled, result: 'non_compliant' },
})
Record({
    $id: Now.ID['check-lab-supplier'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_check',
    data: { device: deviceLabAnalyzer as any, control: controlSupplierSecurity, result: 'not_checked' },
})
Record({
    $id: Now.ID['check-lab-fallback'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_check',
    data: { device: deviceLabAnalyzer as any, control: controlFallbackExists, result: 'not_checked' },
})
