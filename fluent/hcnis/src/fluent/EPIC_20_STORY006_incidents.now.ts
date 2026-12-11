/**
 * (STORY-006) Failed device incidents with NIS2 reporting dates.
 * A record producer creates standard incidents linked to a medical device; two business
 * rules prioritise critical devices, track the device status, and record the NIS2 dates.
 * Critical-device incidents fire an event that notifies the security group.
 */
import {
    BusinessRule,
    CatalogItemRecordProducer,
    EmailNotification,
    Record,
    ReferenceVariable,
    ScriptInclude,
    SingleLineTextVariable,
    YesNoVariable,
} from '@servicenow/sdk/core'

import { healthMachinesCatalog, medicalMachinesCategory } from './EPIC_20_STORY004_catalog.now'

ScriptInclude({
    $id: Now.ID['hcnis-incident-service'],
    name: 'HcnisIncidentService',
    script: Now.include('../server/HcnisIncidentService.server.js'),
    description: 'Failed device incidents: priority, device status and NIS2 dates',
    active: true,
})

export const securityGroup = Record({
    $id: Now.ID['group-hcnis-security'],
    $meta: { installMethod: 'demo' },
    table: 'sys_user_group',
    data: {
        name: 'HCNIS Security',
        email: 'hcnis-security@example.com',
        active: true,
        description: 'Security group for critical device incidents (demo)',
    },
})

CatalogItemRecordProducer({
    $id: Now.ID['report-failed-medical-device'],
    name: 'Report a failed medical device',
    shortDescription: 'Report a failed health machine so it can be fixed',
    table: 'incident',
    catalogs: [healthMachinesCatalog],
    categories: [medicalMachinesCategory],
    variables: {
        device: ReferenceVariable({
            question: 'Device',
            referenceTable: 'cmdb_ci_hardware',
            referenceQualCondition: 'category=Medical device',
            mandatory: true,
            mapToField: true,
            field: 'cmdb_ci',
            order: 100,
        }),
        what_happened: SingleLineTextVariable({
            question: 'What happened',
            mandatory: true,
            mapToField: true,
            field: 'short_description',
            order: 200,
        }),
        patient_affected: YesNoVariable({
            question: 'Patient affected',
            defaultValue: 'no',
            order: 300,
        }),
        cyber_suspected: YesNoVariable({
            question: 'Cyber attack suspected',
            defaultValue: 'no',
            order: 400,
        }),
    },
    script: Now.include('../server/incidents/producer_pre_insert.server.js'),
    redirectUrl: 'generatedRecord',
})

BusinessRule({
    $id: Now.ID['br-prioritise-critical-device'],
    name: 'Prioritise critical device incidents',
    table: 'incident',
    when: 'before',
    action: ['insert', 'update'],
    filterCondition: 'cmdb_ci.category=Medical device',
    order: 100,
    script: Now.include('../server/incidents/prioritize.server.js'),
})

BusinessRule({
    $id: Now.ID['br-track-device-status'],
    name: 'Track device status and report critical incidents',
    table: 'incident',
    when: 'after',
    action: ['insert', 'update'],
    filterCondition: 'cmdb_ci.category=Medical device',
    order: 100,
    script: Now.include('../server/incidents/handle_after.server.js'),
})

EmailNotification({
    $id: Now.ID['notification-critical-device-incident'],
    table: 'incident',
    name: 'HCNIS critical device incident',
    description: 'Notifies the security group when a critical medical device fails',
    active: true,
    triggerConditions: {
        generationType: 'event',
        eventName: 'x_2325281_hcnis.critical_incident',
        affectedFieldOnEvent: 'parm1',
    },
    recipientDetails: {
        recipientGroups: [securityGroup],
        sendToCreator: false,
    },
    emailContent: {
        subject: 'Critical device incident ${number}: ${short_description}',
        messageHtml: '<p>A critical medical device incident has been reported.</p><p>Number: ${number}</p><p>Device: ${cmdb_ci}</p>',
        importance: 'high',
    },
})
