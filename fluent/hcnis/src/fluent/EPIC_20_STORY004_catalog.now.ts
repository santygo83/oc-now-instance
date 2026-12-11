/**
 * (STORY-004) Service catalog for health machines.
 * A "Health Machines" catalog with a "Medical machines" category, a shared
 * "Machine order details" variable set, and three items (ventilator, infusion
 * pump, patient monitor). Each item carries a hidden machine_type variable for
 * STORY 005. Quantity is a 1-5 select box; price and the standard quantity
 * selector are hidden.
 */
import {
    CatalogItem,
    DateVariable,
    MultiLineTextVariable,
    Record,
    ReferenceVariable,
    SelectBoxVariable,
    SingleLineTextVariable,
    VariableSet,
} from '@servicenow/sdk/core'

export const healthMachinesCatalog = Record({
    $id: Now.ID['catalog-health-machines'],
    table: 'sc_catalog',
    data: {
        title: 'Health Machines',
        sys_class_name: 'sc_catalog',
        active: true,
        description: 'Order health machines for the hospital',
    },
})

export const medicalMachinesCategory = Record({
    $id: Now.ID['category-medical-machines'],
    table: 'sc_category',
    data: {
        title: 'Medical machines',
        sys_class_name: 'sc_category',
        sc_catalog: healthMachinesCatalog,
        active: true,
    },
})

export const machineOrderDetailsSet = VariableSet({
    $id: Now.ID['machine-order-details-set'],
    title: 'Machine order details',
    description: 'Details shared by every health machine order',
    type: 'singleRow',
    layout: 'normal',
    displayTitle: true,
    variables: {
        department: ReferenceVariable({
            question: 'Department',
            referenceTable: 'cmn_department',
            mandatory: true,
            order: 100,
        }),
        location: ReferenceVariable({
            question: 'Location',
            referenceTable: 'cmn_location',
            order: 200,
        }),
        quantity: SelectBoxVariable({
            question: 'Quantity',
            mandatory: true,
            defaultValue: '1',
            order: 300,
            choices: {
                '1': { label: '1', sequence: 1 },
                '2': { label: '2', sequence: 2 },
                '3': { label: '3', sequence: 3 },
                '4': { label: '4', sequence: 4 },
                '5': { label: '5', sequence: 5 },
            },
        }),
        needed_by: DateVariable({
            question: 'Needed by',
            order: 400,
        }),
        justification: MultiLineTextVariable({
            question: 'Justification',
            mandatory: true,
            order: 500,
        }),
    },
})

export const orderVentilator = CatalogItem({
    $id: Now.ID['order-a-ventilator'],
    name: 'Order a ventilator',
    shortDescription: 'Order a ventilator for the hospital',
    catalogs: [healthMachinesCatalog],
    categories: [medicalMachinesCategory],
    active: true,
    hideQuantitySelector: true,
    omitPrice: true,
    flow: Now.ref('sys_hub_flow', 'hcnis-machine-order-flow'),
    variableSets: [{ variableSet: machineOrderDetailsSet, order: 100 }],
    variables: {
        machine_type: SingleLineTextVariable({
            question: 'Machine type',
            hidden: true,
            defaultValue: 'Ventilator',
            order: 100,
        }),
    },
})

export const orderInfusionPump = CatalogItem({
    $id: Now.ID['order-an-infusion-pump'],
    name: 'Order an infusion pump',
    shortDescription: 'Order an infusion pump for the hospital',
    catalogs: [healthMachinesCatalog],
    categories: [medicalMachinesCategory],
    active: true,
    hideQuantitySelector: true,
    omitPrice: true,
    flow: Now.ref('sys_hub_flow', 'hcnis-machine-order-flow'),
    variableSets: [{ variableSet: machineOrderDetailsSet, order: 100 }],
    variables: {
        machine_type: SingleLineTextVariable({
            question: 'Machine type',
            hidden: true,
            defaultValue: 'Infusion pump',
            order: 100,
        }),
    },
})

export const orderPatientMonitor = CatalogItem({
    $id: Now.ID['order-a-patient-monitor'],
    name: 'Order a patient monitor',
    shortDescription: 'Order a patient monitor for the hospital',
    catalogs: [healthMachinesCatalog],
    categories: [medicalMachinesCategory],
    active: true,
    hideQuantitySelector: true,
    omitPrice: true,
    flow: Now.ref('sys_hub_flow', 'hcnis-machine-order-flow'),
    variableSets: [{ variableSet: machineOrderDetailsSet, order: 100 }],
    variables: {
        machine_type: SingleLineTextVariable({
            question: 'Machine type',
            hidden: true,
            defaultValue: 'Patient monitor',
            order: 100,
        }),
    },
})
