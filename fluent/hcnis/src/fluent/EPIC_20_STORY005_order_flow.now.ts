/**
 * (STORY-005) Order approval and fulfilment flow.
 * Catalog order -> quantity check + department head -> approval -> fulfilment task
 * "Deliver and test the machine" -> device CIs created -> item closed complete.
 * Rejected (or bad quantity): item closed incomplete, no CI, e-mail to the requester.
 */
import { Action, Flow, action, actionStep, trigger, wfa } from '@servicenow/sdk/automation'
import {
    BooleanColumn,
    IntegerColumn,
    Record,
    ReferenceColumn,
    ScriptInclude,
    StringColumn,
} from '@servicenow/sdk/core'

ScriptInclude({
    $id: Now.ID['hcnis-order-service'],
    name: 'HcnisOrderService',
    script: Now.include('../server/HcnisOrderService.server.js'),
    description: 'Order processing: quantity, approver, and device registration',
    active: true,
})

Record({
    $id: Now.ID['group-hcnis-medical-technology'],
    $meta: { installMethod: 'demo' },
    table: 'sys_user_group',
    data: {
        name: 'HCNIS Medical Technology',
        active: true,
        description: 'Fulfilment group for health machine orders (demo)',
    },
})

export const checkMachineOrder = Action(
    {
        $id: Now.ID['hcnis-check-machine-order'],
        name: 'HCNIS check machine order',
        description: 'Validates the quantity (1-5) and resolves the department head',
        inputs: {
            item: ReferenceColumn({ label: 'Request item', referenceTable: 'sc_req_item', mandatory: true }),
        },
        outputs: {
            valid: BooleanColumn({ label: 'Valid' }),
            quantity: IntegerColumn({ label: 'Quantity' }),
            approver: ReferenceColumn({ label: 'Approver', referenceTable: 'sys_user' }),
            reason: StringColumn({ label: 'Reason', maxLength: 200 }),
        },
    },
    (params) => {
        const step = wfa.actionStep(
            actionStep.script,
            { $id: Now.ID['hcnis-check-order-step'], label: 'Check quantity and approver' },
            {
                required_run_time: 'instance',
                script: `(function (inputs, outputs) {
    var svc = new HcnisOrderService();
    var item = inputs.item;
    var qty = svc.getQuantity(item);
    var valid = svc.isValidQuantity(item);
    outputs.quantity = qty;
    outputs.valid = valid;
    outputs.approver = svc.getApprover(item);
    outputs.reason = valid ? '' : 'Quantity ' + qty + ' is outside 1-5';
})(inputs, outputs);`,
                inputVariables: {
                    item: { label: 'Request item', value: wfa.dataPill(params.inputs.item, 'reference') },
                },
                outputVariables: {
                    valid: BooleanColumn({ label: 'Valid' }),
                    quantity: IntegerColumn({ label: 'Quantity' }),
                    approver: ReferenceColumn({ label: 'Approver', referenceTable: 'sys_user' }),
                    reason: StringColumn({ label: 'Reason', maxLength: 200 }),
                },
            }
        )
        wfa.assignActionOutputs(params.outputs, {
            valid: wfa.dataPill(step.valid, 'boolean'),
            quantity: wfa.dataPill(step.quantity, 'integer'),
            approver: wfa.dataPill(step.approver, 'reference'),
            reason: wfa.dataPill(step.reason, 'string'),
        })
    }
)

export const registerOrderedDevices = Action(
    {
        $id: Now.ID['hcnis-register-ordered-devices'],
        name: 'HCNIS register ordered devices',
        description: 'Creates one cmdb_ci_hardware per ordered unit',
        inputs: {
            item: ReferenceColumn({ label: 'Request item', referenceTable: 'sc_req_item', mandatory: true }),
        },
        outputs: {
            devices: IntegerColumn({ label: 'Devices created' }),
        },
    },
    (params) => {
        const step = wfa.actionStep(
            actionStep.script,
            { $id: Now.ID['hcnis-register-devices-step'], label: 'Create device CIs' },
            {
                required_run_time: 'instance',
                script: `(function (inputs, outputs) {
    var svc = new HcnisOrderService();
    outputs.devices = svc.registerDevices(inputs.item);
})(inputs, outputs);`,
                inputVariables: {
                    item: { label: 'Request item', value: wfa.dataPill(params.inputs.item, 'reference') },
                },
                outputVariables: {
                    devices: IntegerColumn({ label: 'Devices created' }),
                },
            }
        )
        wfa.assignActionOutputs(params.outputs, {
            devices: wfa.dataPill(step.devices, 'integer'),
        })
    }
)

export const hcnisMachineOrderFlow = Flow(
    {
        $id: Now.ID['hcnis-machine-order-flow'],
        name: 'HCNIS machine order',
        description: 'Approves a health machine order and registers the delivered devices in the CMDB',
        runAs: 'system',
    },
    wfa.trigger(
        trigger.application.serviceCatalog,
        { $id: Now.ID['hcnis-machine-order-trigger'] },
        { run_flow_in: 'background' }
    ),
    (params) => {
        const group = wfa.action(
            action.core.lookUpRecord,
            { $id: Now.ID['lookup-fulfilment-group'] },
            {
                table: 'sys_user_group',
                conditions: 'name=HCNIS Medical Technology',
                if_multiple_records_are_found_action: 'use_first_record',
            }
        )

        const check = wfa.action(
            checkMachineOrder,
            { $id: Now.ID['check-machine-order'] },
            { item: wfa.dataPill(params.trigger.request_item, 'reference') }
        )

        wfa.flowLogic.if(
            { $id: Now.ID['invalid-quantity'], condition: `${wfa.dataPill(check.valid, 'boolean')}=false` },
            () => {
                wfa.action(
                    action.core.updateRecord,
                    { $id: Now.ID['reject-bad-quantity'] },
                    {
                        table_name: 'sc_req_item',
                        record: wfa.dataPill(params.trigger.request_item, 'reference'),
                        values: TemplateValue({
                            state: '4',
                            comments: wfa.dataPill(check.reason, 'string'),
                        }),
                    }
                )
                wfa.action(
                    action.core.sendEmail,
                    { $id: Now.ID['email-bad-quantity'] },
                    {
                        ah_to: wfa.dataPill(params.trigger.request_item.opened_by.email, 'string'),
                        ah_subject: 'Machine order rejected',
                        ah_body: 'Your health machine order was rejected because the quantity is outside the allowed range.',
                        record: wfa.dataPill(params.trigger.request_item, 'reference'),
                        table_name: 'sc_req_item',
                    }
                )
                wfa.flowLogic.endFlow({ $id: Now.ID['end-invalid-quantity'] })
            }
        )

        const approval = wfa.action(
            action.core.askForApproval,
            { $id: Now.ID['approve-order'] },
            {
                record: wfa.dataPill(params.trigger.request_item, 'reference'),
                table: 'sc_req_item',
                approval_reason: 'Department head approval required for this health machine order',
                approval_conditions: wfa.approvalRules({
                    conditionType: 'OR',
                    ruleSets: [
                        {
                            action: 'ApprovesRejects',
                            conditionType: 'AND',
                            rules: [[{ ruleType: 'Any', users: [wfa.dataPill(check.approver, 'reference')], groups: [], manual: false }]],
                        },
                    ],
                }),
            }
        )

        wfa.flowLogic.if(
            { $id: Now.ID['order-approved'], condition: `${wfa.dataPill(approval.approval_state, 'choice')}=approved` },
            () => {
                wfa.action(
                    action.core.createCatalogTask,
                    { $id: Now.ID['deliver-and-test'] },
                    {
                        ah_requested_item: wfa.dataPill(params.trigger.request_item, 'reference'),
                        ah_short_description: 'Deliver and test the machine',
                        ah_fields: TemplateValue({
                            assignment_group: wfa.dataPill(group.Record, 'reference'),
                        }),
                        ah_wait: true,
                    }
                )

                wfa.action(
                    registerOrderedDevices,
                    { $id: Now.ID['register-devices'] },
                    { item: wfa.dataPill(params.trigger.request_item, 'reference') }
                )

                wfa.action(
                    action.core.updateRecord,
                    { $id: Now.ID['close-complete'] },
                    {
                        table_name: 'sc_req_item',
                        record: wfa.dataPill(params.trigger.request_item, 'reference'),
                        values: TemplateValue({ state: '3' }),
                    }
                )

                wfa.action(
                    action.core.sendEmail,
                    { $id: Now.ID['email-ready'] },
                    {
                        ah_to: wfa.dataPill(params.trigger.request_item.opened_by.email, 'string'),
                        ah_subject: 'Your machine is ready',
                        ah_body: 'Your ordered health machine has been delivered and registered.',
                        record: wfa.dataPill(params.trigger.request_item, 'reference'),
                        table_name: 'sc_req_item',
                    }
                )
            }
        )

        wfa.flowLogic.else(
            { $id: Now.ID['order-rejected'] },
            () => {
                wfa.action(
                    action.core.updateRecord,
                    { $id: Now.ID['close-rejected'] },
                    {
                        table_name: 'sc_req_item',
                        record: wfa.dataPill(params.trigger.request_item, 'reference'),
                        values: TemplateValue({ state: '4', comments: 'Order rejected by the department head' }),
                    }
                )
                wfa.action(
                    action.core.sendEmail,
                    { $id: Now.ID['email-rejected'] },
                    {
                        ah_to: wfa.dataPill(params.trigger.request_item.opened_by.email, 'string'),
                        ah_subject: 'Machine order rejected',
                        ah_body: 'Your health machine order was rejected.',
                        record: wfa.dataPill(params.trigger.request_item, 'reference'),
                        table_name: 'sc_req_item',
                    }
                )
            }
        )
    }
)
