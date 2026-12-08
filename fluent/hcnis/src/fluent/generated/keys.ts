import '@servicenow/sdk/global'

declare global {
    namespace Now {
        namespace Internal {
            interface Keys extends KeysRegistry {
                explicit: {
                    bom_json: {
                        table: 'sys_module'
                        id: '3f54235deff349f1bb9f3d70a0615f53'
                    }
                    'check-review-months': {
                        table: 'sys_properties'
                        id: 'c9eebd4cce424c4c9683d6b7c7d248c9'
                    }
                    'health-device-nis2-menu': {
                        table: 'sys_app_application'
                        id: 'a0c050a3aec640b5a98aa390bd812a14'
                    }
                    'kritis-device-types': {
                        table: 'sys_properties'
                        id: '6ffb7b1ca5564f56a4625bd4cf7c0c3a'
                    }
                    'notify-security-group': {
                        table: 'sys_properties'
                        id: 'beb6050a1d224a1ead93844b345420a7'
                    }
                    package_json: {
                        table: 'sys_module'
                        id: '5c92eae579294ef18468c39fd4342518'
                    }
                    'reporting-early-warning-hours': {
                        table: 'sys_properties'
                        id: '98bc4e8be5534e358d5e02205cb3277e'
                    }
                    'reporting-notification-hours': {
                        table: 'sys_properties'
                        id: 'aea52731841e43ff8208c79ccef69d88'
                    }
                }
                composite: [
                    {
                        table: 'sys_user_role_contains'
                        id: '5b2309e96c324d2484817d0767c26147'
                        key: {
                            role: {
                                id: '8e9247ba82b14c6588430c51f6a36668'
                                key: {
                                    name: 'x_2325281_hcnis.admin'
                                }
                            }
                            contains: {
                                id: '9d5317143c2a4e56a5c79385bf1432f8'
                                key: {
                                    name: 'x_2325281_hcnis.manager'
                                }
                            }
                        }
                    },
                    {
                        table: 'sys_user_role_contains'
                        id: '710eee2736e345af879860b6650dc161'
                        key: {
                            role: {
                                id: '8e9247ba82b14c6588430c51f6a36668'
                                key: {
                                    name: 'x_2325281_hcnis.admin'
                                }
                            }
                            contains: {
                                id: 'fbcf5e807f78443e8ef626caeca715c7'
                                key: {
                                    name: 'x_2325281_hcnis.user'
                                }
                            }
                        }
                    },
                    {
                        table: 'sys_user_role'
                        id: '8e9247ba82b14c6588430c51f6a36668'
                        key: {
                            name: 'x_2325281_hcnis.admin'
                        }
                    },
                    {
                        table: 'sys_user_role'
                        id: '9d5317143c2a4e56a5c79385bf1432f8'
                        key: {
                            name: 'x_2325281_hcnis.manager'
                        }
                    },
                    {
                        table: 'sys_user_role'
                        id: 'fbcf5e807f78443e8ef626caeca715c7'
                        key: {
                            name: 'x_2325281_hcnis.user'
                        }
                    },
                ]
            }
        }
    }
}
