/**
 * (STORY-002) Compliance data model and control catalogue.
 * The app's only two custom tables (5 fields each), their default form and list
 * layouts, two navigator modules, and 4 demo control rows. Legal references are
 * unverified and hypothetical.
 */
import {
    BooleanColumn,
    ChoiceColumn,
    DateColumn,
    Form,
    List,
    Record,
    ReferenceColumn,
    StringColumn,
    Table,
    default_view,
} from '@servicenow/sdk/core'

import { appMenu } from './EPIC_20_STORY001_app-shell.now'

export const x_2325281_hcnis_control = Table({
    name: 'x_2325281_hcnis_control',
    label: 'NIS2 Control',
    display: 'name',
    schema: {
        name: StringColumn({ label: 'Name', maxLength: 100, mandatory: true }),
        nis2_reference: StringColumn({ label: 'NIS2 reference', maxLength: 40, mandatory: true }),
        domain: ChoiceColumn({
            label: 'Domain',
            choices: {
                access: 'Access',
                incident: 'Incident',
                supply_chain: 'Supply chain',
                continuity: 'Continuity',
            },
        }),
        description: StringColumn({ label: 'Description', maxLength: 1000 }),
        active: BooleanColumn({ label: 'Active', default: true }),
    },
})

export const x_2325281_hcnis_check = Table({
    name: 'x_2325281_hcnis_check',
    label: 'Compliance Check',
    display: 'control',
    schema: {
        control: ReferenceColumn({
            label: 'Control',
            referenceTable: 'x_2325281_hcnis_control',
            mandatory: true,
        }),
        device: ReferenceColumn({
            label: 'Device',
            referenceTable: 'cmdb_ci',
            mandatory: true,
            useReferenceQualifier: 'simple',
            referenceQual: 'category=Medical device',
            cascadeRule: 'cascade',
        }),
        result: ChoiceColumn({
            label: 'Result',
            choices: {
                not_checked: 'Not checked',
                compliant: 'Compliant',
                partly: 'Partly',
                non_compliant: 'Non-compliant',
            },
            default: 'not_checked',
        }),
        next_review: DateColumn({ label: 'Next review' }),
        notes: StringColumn({ label: 'Notes', maxLength: 1000 }),
    },
})

Form({
    table: 'x_2325281_hcnis_control',
    view: default_view,
    sections: [
        {
            caption: 'Control',
            content: [
                {
                    layout: 'one-column',
                    elements: [
                        { field: 'name', type: 'table_field' },
                        { field: 'nis2_reference', type: 'table_field' },
                        { field: 'domain', type: 'table_field' },
                        { field: 'description', type: 'table_field' },
                        { field: 'active', type: 'table_field' },
                    ],
                },
            ],
        },
    ],
})

List({
    table: 'x_2325281_hcnis_control',
    view: default_view,
    columns: ['name', 'nis2_reference', 'domain', 'active'],
})

Form({
    table: 'x_2325281_hcnis_check',
    view: default_view,
    sections: [
        {
            caption: 'Compliance Check',
            content: [
                {
                    layout: 'two-column',
                    leftElements: [
                        { field: 'control', type: 'table_field' },
                        { field: 'device', type: 'table_field' },
                    ],
                    rightElements: [
                        { field: 'result', type: 'table_field' },
                        { field: 'next_review', type: 'table_field' },
                    ],
                },
                {
                    layout: 'one-column',
                    elements: [{ field: 'notes', type: 'table_field' }],
                },
            ],
        },
    ],
})

List({
    table: 'x_2325281_hcnis_check',
    view: default_view,
    columns: ['control', 'device', 'result', 'next_review'],
})

Record({
    $id: Now.ID['module-controls'],
    table: 'sys_app_module',
    data: {
        title: 'Controls',
        application: appMenu,
        link_type: 'LIST',
        name: 'x_2325281_hcnis_control',
        order: 100,
        active: true,
    },
})

Record({
    $id: Now.ID['module-compliance-checks'],
    table: 'sys_app_module',
    data: {
        title: 'Compliance checks',
        application: appMenu,
        link_type: 'LIST',
        name: 'x_2325281_hcnis_check',
        order: 200,
        active: true,
    },
})

export const controlAccessControlled = Record({
    $id: Now.ID['control-access-controlled'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_control',
    data: {
        name: 'Access to the device is controlled',
        nis2_reference: 'Art. 21(2)(i)',
        domain: 'access',
        active: true,
    },
})

export const controlIncidentsHandled = Record({
    $id: Now.ID['control-incidents-handled'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_control',
    data: {
        name: 'Device incidents are handled and reported',
        nis2_reference: 'Art. 21(2)(b)',
        domain: 'incident',
        active: true,
    },
})

export const controlSupplierSecurity = Record({
    $id: Now.ID['control-supplier-security'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_control',
    data: {
        name: 'Supplier security is agreed in the contract',
        nis2_reference: 'Art. 21(2)(d)',
        domain: 'supply_chain',
        active: true,
    },
})

export const controlFallbackExists = Record({
    $id: Now.ID['control-fallback-exists'],
    $meta: { installMethod: 'demo' },
    table: 'x_2325281_hcnis_control',
    data: {
        name: 'A fallback exists if the device fails',
        nis2_reference: 'Art. 21(2)(c)',
        domain: 'continuity',
        active: true,
    },
})
