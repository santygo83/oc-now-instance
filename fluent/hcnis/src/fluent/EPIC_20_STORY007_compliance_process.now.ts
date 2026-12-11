/**
 * (STORY-007) Compliance check process.
 * One check per active control on device insert, one check per device on control insert/
 * activation, review dating, a daily overdue-reset job, and an e-mail to the compliance group.
 */
import {
    BusinessRule,
    EmailNotification,
    Property,
    Record,
    ScheduledScript,
    ScriptInclude,
} from '@servicenow/sdk/core'

ScriptInclude({
    $id: Now.ID['hcnis-compliance-service'],
    name: 'HcnisComplianceService',
    script: Now.include('../server/HcnisComplianceService.server.js'),
    description: 'Compliance checks: generation, review dating, overdue reset, score',
    active: true,
})

Property({
    $id: Now.ID['notify-compliance-group'],
    name: 'x_2325281_hcnis.notify.compliance_group',
    type: 'string',
    value: 'HCNIS Compliance',
    description: 'Name of the group notified about overdue compliance checks',
})

export const complianceGroup = Record({
    $id: Now.ID['group-hcnis-compliance'],
    $meta: { installMethod: 'demo' },
    table: 'sys_user_group',
    data: {
        name: 'HCNIS Compliance',
        email: 'hcnis-compliance@example.com',
        active: true,
        description: 'Compliance managers (demo, no members)',
    },
})

BusinessRule({
    $id: Now.ID['br-create-checks-for-device'],
    name: 'Create compliance checks for a medical device',
    table: 'cmdb_ci_hardware',
    when: 'after',
    action: ['insert'],
    filterCondition: 'category=Medical device',
    order: 100,
    script: Now.include('../server/compliance/generate_for_device.server.js'),
})

BusinessRule({
    $id: Now.ID['br-create-checks-for-control'],
    name: 'Create compliance checks for an active control',
    table: 'x_2325281_hcnis_control',
    when: 'after',
    action: ['insert', 'update'],
    filterCondition: 'active=true',
    order: 100,
    script: Now.include('../server/compliance/generate_for_control.server.js'),
})

BusinessRule({
    $id: Now.ID['br-date-next-review'],
    name: 'Date the next review of a compliance check',
    table: 'x_2325281_hcnis_check',
    when: 'before',
    action: ['update'],
    order: 100,
    script: Now.include('../server/compliance/date_next_review.server.js'),
})

ScheduledScript({
    $id: Now.ID['job-reset-overdue-checks'],
    name: 'HCNIS: reset overdue compliance checks',
    active: true,
    frequency: 'daily',
    executionTime: { hours: 2, minutes: 0, seconds: 0 },
    timeZone: 'UTC',
    script: Now.include('../server/compliance/reset_overdue.server.js'),
})

EmailNotification({
    $id: Now.ID['notification-overdue-checks'],
    table: 'x_2325281_hcnis_check',
    name: 'HCNIS overdue compliance checks',
    description: 'Notifies the compliance group when overdue checks are reset',
    active: true,
    triggerConditions: {
        generationType: 'event',
        eventName: 'x_2325281_hcnis.checks_overdue',
    },
    recipientDetails: {
        recipientGroups: [complianceGroup],
        sendToCreator: false,
    },
    emailContent: {
        subject: 'Overdue compliance checks were reset',
        messageHtml: '<p>Compliance checks whose next review date has passed were reset to not checked. Please review them.</p>',
    },
})
