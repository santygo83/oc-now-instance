/**
 * (STORY-001) Application shell for Health Device NIS2.
 * Three scoped roles (admin contains user and manager), five system properties,
 * and the navigator application menu. No demo data at this story.
 */
import { ApplicationMenu, Property, Role } from '@servicenow/sdk/core'

export const userRole = Role({
    name: 'x_2325281_hcnis.user',
    description: 'Basic user of the Health Device NIS2 application',
})

export const managerRole = Role({
    name: 'x_2325281_hcnis.manager',
    description: 'Manager of the Health Device NIS2 application',
})

export const adminRole = Role({
    name: 'x_2325281_hcnis.admin',
    description: 'Administrator of the Health Device NIS2 application',
    containsRoles: [userRole, managerRole],
})

Property({
    $id: Now.ID['kritis-device-types'],
    name: 'x_2325281_hcnis.kritis.device_types',
    type: 'string',
    value: 'Ventilator,Infusion pump,Patient monitor',
    description: 'Comma-separated list of KRITIS-critical health machine types',
})

Property({
    $id: Now.ID['reporting-early-warning-hours'],
    name: 'x_2325281_hcnis.reporting.early_warning_hours',
    type: 'integer',
    value: 24,
    description: 'Hours within which a critical failed device must be reported (early warning)',
})

Property({
    $id: Now.ID['reporting-notification-hours'],
    name: 'x_2325281_hcnis.reporting.notification_hours',
    type: 'integer',
    value: 72,
    description: 'Hours within which a critical failed device must be notified (NIS2)',
})

Property({
    $id: Now.ID['check-review-months'],
    name: 'x_2325281_hcnis.check.review_months',
    type: 'integer',
    value: 12,
    description: 'Months between compliance reviews of a medical device',
})

Property({
    $id: Now.ID['notify-security-group'],
    name: 'x_2325281_hcnis.notify.security_group',
    type: 'string',
    value: 'HCNIS Security',
    description: 'Name of the group to notify on security events (group is created in a later story)',
})

export const appMenu = ApplicationMenu({
    $id: Now.ID['health-device-nis2-menu'],
    title: 'Health Device NIS2',
    description: 'Order, run and check medical machines under NIS2 / KRITIS',
    roles: [adminRole],
    active: true,
})
