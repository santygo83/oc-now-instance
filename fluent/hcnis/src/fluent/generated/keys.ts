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
                    'catalog-health-machines': {
                        table: 'sc_catalog'
                        id: 'b5f03fcbebb34b9c9de7c6b765e79456'
                    }
                    'category-medical-machines': {
                        table: 'sc_category'
                        id: '7c171c2d78fd426291966e89e5e4ecd7'
                    }
                    'check-review-months': {
                        table: 'sys_properties'
                        id: 'c9eebd4cce424c4c9683d6b7c7d248c9'
                    }
                    'control-access-controlled': {
                        table: 'x_2325281_hcnis_control'
                        id: '436e506570424fb1b7f04cba3a75075a'
                    }
                    'control-fallback-exists': {
                        table: 'x_2325281_hcnis_control'
                        id: 'c9469c4a061c43e88311c1220cef9617'
                    }
                    'control-incidents-handled': {
                        table: 'x_2325281_hcnis_control'
                        id: 'a0e30de9c76a4349867ad150cfda0e42'
                    }
                    'control-supplier-security': {
                        table: 'x_2325281_hcnis_control'
                        id: '522c5c4bb8364359a3797e164f83b64d'
                    }
                    'device-icu-infusion-pump-01': {
                        table: 'cmdb_ci_hardware'
                        id: 'e7c3bf77f5fa4f1a9f4cd0f830742a57'
                    }
                    'device-icu-ventilator-01': {
                        table: 'cmdb_ci_hardware'
                        id: '7583ace0fcdf4aeba9d94495d9c0e040'
                    }
                    'device-lab-analyzer-01': {
                        table: 'cmdb_ci_hardware'
                        id: '4076144dd7684cd4a14e22a99281b549'
                    }
                    'device-radiology-ultrasound-01': {
                        table: 'cmdb_ci_hardware'
                        id: '3aa8232716004c14b78eea85b87c0561'
                    }
                    'hcnis-critical-devices-step': {
                        table: 'sys_atf_step'
                        id: '455bf810d0c54dbf8f82611e11a3c29e'
                    }
                    'hcnis-critical-devices-test': {
                        table: 'sys_atf_test'
                        id: 'fbb6ebbd6be34f5a9c77cadd2aef20ba'
                    }
                    'hcnis-device-service': {
                        table: 'sys_script_include'
                        id: 'bdbdc242db9143e284a73c357bb717b5'
                    }
                    'hcnis-test-suite': {
                        table: 'sys_atf_test_suite'
                        id: '056af6ebecf9483f80dc0a7fe7ca236e'
                    }
                    'health-device-nis2-menu': {
                        table: 'sys_app_application'
                        id: 'a0c050a3aec640b5a98aa390bd812a14'
                    }
                    'kritis-device-types': {
                        table: 'sys_properties'
                        id: '6ffb7b1ca5564f56a4625bd4cf7c0c3a'
                    }
                    'machine-order-details-set': {
                        table: 'item_option_new_set'
                        id: '873ef5c66ad84893b081f03cdad25963'
                    }
                    'module-compliance-checks': {
                        table: 'sys_app_module'
                        id: '5f53528518fe4aac8ff875c1ecd1acdc'
                    }
                    'module-controls': {
                        table: 'sys_app_module'
                        id: 'd10792dab97e436ab589ab7e76baf3ed'
                    }
                    'module-medical-devices': {
                        table: 'sys_app_module'
                        id: 'd825a4a67c494b83840ea82e03fe0c0a'
                    }
                    'notify-security-group': {
                        table: 'sys_properties'
                        id: 'beb6050a1d224a1ead93844b345420a7'
                    }
                    'order-a-patient-monitor': {
                        table: 'sc_cat_item'
                        id: 'cbf056bc017b41bbbefd1d0fe6f6b9cb'
                    }
                    'order-a-ventilator': {
                        table: 'sc_cat_item'
                        id: '1ff5477d9b4848fb98bdf9de5881d862'
                    }
                    'order-an-infusion-pump': {
                        table: 'sc_cat_item'
                        id: '798848d1aa5f4f70904e92c7bdcb3998'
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
                    src_server_HcnisDeviceService_server_js: {
                        table: 'sys_module'
                        id: 'bcfb1cb1d5334809aba3a3ce865a3766'
                    }
                }
                composite: [
                    {
                        table: 'sys_variable_value'
                        id: '06b07ff39a6f4303b36c13b03aa6e37e'
                        key: {
                            document_key: '455bf810d0c54dbf8f82611e11a3c29e'
                            variable: '42f2564b73031300440211d8faf6a777'
                        }
                    },
                    {
                        table: 'sys_ui_element'
                        id: '0946fb65aedf492bad71acc0795dfe4d'
                        key: {
                            sys_ui_section: {
                                id: 'ac5de77d7f9543adac835350adf4c09f'
                                key: {
                                    name: 'x_2325281_hcnis_control'
                                    caption: 'Control'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                }
                            }
                            element: 'nis2_reference'
                            position: '1'
                        }
                    },
                    {
                        table: 'item_option_new'
                        id: '1441991cbcd446c8b7279c3d68bddeba'
                        key: {
                            cat_item: 'NULL'
                            variable_set: '873ef5c66ad84893b081f03cdad25963'
                            name: 'quantity'
                        }
                    },
                    {
                        table: 'sys_ui_element'
                        id: '161aa001d42344fa82fcf2a5958c29db'
                        key: {
                            sys_ui_section: {
                                id: '99347f0a4be24c1bb74f16defa113b2a'
                                key: {
                                    name: 'x_2325281_hcnis_check'
                                    caption: 'Compliance Check'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                }
                            }
                            element: 'notes'
                            position: '7'
                        }
                    },
                    {
                        table: 'item_option_new'
                        id: '169e30a462464cbab4c73fd817ce98ec'
                        key: {
                            cat_item: 'NULL'
                            variable_set: '873ef5c66ad84893b081f03cdad25963'
                            name: 'location'
                        }
                    },
                    {
                        table: 'item_option_new'
                        id: '1ce503281a874c4aa04ec45ab2cbc339'
                        key: {
                            cat_item: '798848d1aa5f4f70904e92c7bdcb3998'
                            variable_set: 'NULL'
                            name: 'machine_type'
                        }
                    },
                    {
                        table: 'sys_ui_list'
                        id: '1e27092422ca41ac889bdd9869537ef7'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            view: {
                                id: 'Default view'
                                key: {
                                    name: 'NULL'
                                }
                            }
                            sys_domain: 'global'
                            element: 'NULL'
                            relationship: 'NULL'
                            parent: 'NULL'
                        }
                    },
                    {
                        table: 'sys_dictionary'
                        id: '20d80de2072d4f17be21ec39fe9fa63a'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            element: 'nis2_reference'
                        }
                    },
                    {
                        table: 'sc_cat_item_catalog'
                        id: '21ac24e62e94423dbb8c110803f69d11'
                        key: {
                            sc_cat_item: '1ff5477d9b4848fb98bdf9de5881d862'
                            sc_catalog: 'b5f03fcbebb34b9c9de7c6b765e79456'
                        }
                    },
                    {
                        table: 'item_option_new'
                        id: '236ae1473990481b8a2460e195bb0c2b'
                        key: {
                            cat_item: 'NULL'
                            variable_set: '873ef5c66ad84893b081f03cdad25963'
                            name: 'department'
                        }
                    },
                    {
                        table: 'sc_cat_item_catalog'
                        id: '238f540b30a64640be554e3c6553d49b'
                        key: {
                            sc_cat_item: 'cbf056bc017b41bbbefd1d0fe6f6b9cb'
                            sc_catalog: 'b5f03fcbebb34b9c9de7c6b765e79456'
                        }
                    },
                    {
                        table: 'sys_ui_list_element'
                        id: '2e0852c07fb0440e89e0b367746b9519'
                        key: {
                            list_id: {
                                id: '2e4bf05090704e158f5fb6dbfab74960'
                                key: {
                                    name: 'x_2325281_hcnis_control'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                    element: 'NULL'
                                    relationship: 'NULL'
                                    parent: 'NULL'
                                }
                            }
                            element: 'domain'
                        }
                    },
                    {
                        table: 'sys_ui_list'
                        id: '2e4bf05090704e158f5fb6dbfab74960'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            view: {
                                id: 'Default view'
                                key: {
                                    name: 'NULL'
                                }
                            }
                            sys_domain: 'global'
                            element: 'NULL'
                            relationship: 'NULL'
                            parent: 'NULL'
                        }
                    },
                    {
                        table: 'sys_choice'
                        id: '2ff6201408c54f57ae6d8280dfe3fadc'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            element: 'result'
                            value: 'compliant'
                            language: 'en'
                            dependent_value: 'NULL'
                        }
                    },
                    {
                        table: 'sys_dictionary'
                        id: '329eb680e1c5491ebbc593baf14c8a25'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            element: 'device'
                        }
                    },
                    {
                        table: 'sys_ui_element'
                        id: '33771d92d7c24211835a251954806743'
                        key: {
                            sys_ui_section: {
                                id: 'ac5de77d7f9543adac835350adf4c09f'
                                key: {
                                    name: 'x_2325281_hcnis_control'
                                    caption: 'Control'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                }
                            }
                            element: 'name'
                            position: '0'
                        }
                    },
                    {
                        table: 'sys_dictionary'
                        id: '346c33ad20d343728c5d21cd7beba766'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            element: 'next_review'
                        }
                    },
                    {
                        table: 'sys_ui_list_element'
                        id: '3512c8be65fa4e84b669dd8d6c4cba52'
                        key: {
                            list_id: {
                                id: '1e27092422ca41ac889bdd9869537ef7'
                                key: {
                                    name: 'x_2325281_hcnis_check'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                    element: 'NULL'
                                    relationship: 'NULL'
                                    parent: 'NULL'
                                }
                            }
                            element: 'device'
                        }
                    },
                    {
                        table: 'sys_dictionary'
                        id: '3705538c573948309458864ea8ebe911'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            element: 'name'
                        }
                    },
                    {
                        table: 'sys_documentation'
                        id: '3afa626bbc3348f4ba3e0f84693bbb92'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            element: 'NULL'
                            language: 'en'
                        }
                    },
                    {
                        table: 'sys_ui_element'
                        id: '3c67ff1c7f03456dba274cd8ce0c5301'
                        key: {
                            sys_ui_section: {
                                id: '99347f0a4be24c1bb74f16defa113b2a'
                                key: {
                                    name: 'x_2325281_hcnis_check'
                                    caption: 'Compliance Check'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                }
                            }
                            element: 'control'
                            position: '1'
                        }
                    },
                    {
                        table: 'io_set_item'
                        id: '3ec397aaac92459a9509d68d806c5115'
                        key: {
                            sc_cat_item: '1ff5477d9b4848fb98bdf9de5881d862'
                            variable_set: '873ef5c66ad84893b081f03cdad25963'
                        }
                    },
                    {
                        table: 'sc_cat_item_category'
                        id: '4136182cb8914eda9562ac56699c3775'
                        key: {
                            sc_cat_item: '798848d1aa5f4f70904e92c7bdcb3998'
                            sc_category: '7c171c2d78fd426291966e89e5e4ecd7'
                        }
                    },
                    {
                        table: 'question_choice'
                        id: '49d71c3c54254da58f92e1b84f990edc'
                        key: {
                            question: {
                                id: '1441991cbcd446c8b7279c3d68bddeba'
                                key: {
                                    cat_item: 'NULL'
                                    variable_set: '873ef5c66ad84893b081f03cdad25963'
                                    name: 'quantity'
                                }
                            }
                            value: '1'
                        }
                    },
                    {
                        table: 'sys_ui_element'
                        id: '4a972238ea444c6b8dd90720aa7011db'
                        key: {
                            sys_ui_section: {
                                id: 'ac5de77d7f9543adac835350adf4c09f'
                                key: {
                                    name: 'x_2325281_hcnis_control'
                                    caption: 'Control'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                }
                            }
                            element: 'description'
                            position: '3'
                        }
                    },
                    {
                        table: 'sc_cat_item_category'
                        id: '4dadcb5c01c64d8d8389ac5d09fc6493'
                        key: {
                            sc_cat_item: 'cbf056bc017b41bbbefd1d0fe6f6b9cb'
                            sc_category: '7c171c2d78fd426291966e89e5e4ecd7'
                        }
                    },
                    {
                        table: 'sys_ui_element'
                        id: '504b06256ab046cc99bda506efcdfd55'
                        key: {
                            sys_ui_section: {
                                id: 'ac5de77d7f9543adac835350adf4c09f'
                                key: {
                                    name: 'x_2325281_hcnis_control'
                                    caption: 'Control'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                }
                            }
                            element: 'active'
                            position: '4'
                        }
                    },
                    {
                        table: 'sys_dictionary'
                        id: '504b35147e4441afa9d749c3c347f379'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            element: 'domain'
                        }
                    },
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
                        table: 'sys_ui_list_element'
                        id: '5d61c3d8d7d44d24b1cf0caeb89beff2'
                        key: {
                            list_id: {
                                id: '2e4bf05090704e158f5fb6dbfab74960'
                                key: {
                                    name: 'x_2325281_hcnis_control'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                    element: 'NULL'
                                    relationship: 'NULL'
                                    parent: 'NULL'
                                }
                            }
                            element: 'nis2_reference'
                        }
                    },
                    {
                        table: 'sys_documentation'
                        id: '62a11ac5799e47e28f48e98c660e090e'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            element: 'description'
                            language: 'en'
                        }
                    },
                    {
                        table: 'question_choice'
                        id: '68aca2320db644dc8296b1b519601ccb'
                        key: {
                            question: {
                                id: '1441991cbcd446c8b7279c3d68bddeba'
                                key: {
                                    cat_item: 'NULL'
                                    variable_set: '873ef5c66ad84893b081f03cdad25963'
                                    name: 'quantity'
                                }
                            }
                            value: '3'
                        }
                    },
                    {
                        table: 'sys_dictionary'
                        id: '6e412130a95d40208224fb3dd7508c27'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            element: 'NULL'
                        }
                    },
                    {
                        table: 'sys_ui_element'
                        id: '6ee37e204d194abb84977c043a3b91be'
                        key: {
                            sys_ui_section: {
                                id: 'ac5de77d7f9543adac835350adf4c09f'
                                key: {
                                    name: 'x_2325281_hcnis_control'
                                    caption: 'Control'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                }
                            }
                            element: 'domain'
                            position: '2'
                        }
                    },
                    {
                        table: 'sys_documentation'
                        id: '703ee440a89e42f6aec60697f4c19c98'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            element: 'name'
                            language: 'en'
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
                        table: 'sys_choice_set'
                        id: '7581137d426749d380438d2cef9cf1fe'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            element: 'domain'
                        }
                    },
                    {
                        table: 'sys_documentation'
                        id: '76a4cd42c69b4db5bc0b98fb34e3e301'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            element: 'device'
                            language: 'en'
                        }
                    },
                    {
                        table: 'ua_table_licensing_config'
                        id: '76f2e870a3e5414d83b4e21ca3346231'
                        key: {
                            name: 'x_2325281_hcnis_control'
                        }
                    },
                    {
                        table: 'sys_dictionary'
                        id: '78ee75f2e2384c6d92c22789076731d1'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            element: 'NULL'
                        }
                    },
                    {
                        table: 'sys_ui_list_element'
                        id: '798bc62d3ad64f23ab3145dc2bbef769'
                        key: {
                            list_id: {
                                id: '1e27092422ca41ac889bdd9869537ef7'
                                key: {
                                    name: 'x_2325281_hcnis_check'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                    element: 'NULL'
                                    relationship: 'NULL'
                                    parent: 'NULL'
                                }
                            }
                            element: 'next_review'
                        }
                    },
                    {
                        table: 'sys_dictionary'
                        id: '7b0181cfc2734863a1b605d0ad6035ff'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            element: 'control'
                        }
                    },
                    {
                        table: 'question_choice'
                        id: '7b37e2d1a09d40db8eabdf386b3aa4f8'
                        key: {
                            question: {
                                id: '1441991cbcd446c8b7279c3d68bddeba'
                                key: {
                                    cat_item: 'NULL'
                                    variable_set: '873ef5c66ad84893b081f03cdad25963'
                                    name: 'quantity'
                                }
                            }
                            value: '5'
                        }
                    },
                    {
                        table: 'sys_documentation'
                        id: '7c2ed147b4f54369b121ba4212c48e7b'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            element: 'result'
                            language: 'en'
                        }
                    },
                    {
                        table: 'sys_choice'
                        id: '7e5d5975befd42fbb21ba133aef6c6f1'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            element: 'domain'
                            value: 'continuity'
                            language: 'en'
                            dependent_value: 'NULL'
                        }
                    },
                    {
                        table: 'sys_choice'
                        id: '7e7ac157cdb14df294b8b6bb19d04287'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            element: 'result'
                            value: 'partly'
                            language: 'en'
                            dependent_value: 'NULL'
                        }
                    },
                    {
                        table: 'io_set_item'
                        id: '80e429eeb96d4befb82fc3a203254c63'
                        key: {
                            sc_cat_item: 'cbf056bc017b41bbbefd1d0fe6f6b9cb'
                            variable_set: '873ef5c66ad84893b081f03cdad25963'
                        }
                    },
                    {
                        table: 'sys_ui_list_element'
                        id: '82f86172f9754389b081217069ef477e'
                        key: {
                            list_id: {
                                id: '2e4bf05090704e158f5fb6dbfab74960'
                                key: {
                                    name: 'x_2325281_hcnis_control'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                    element: 'NULL'
                                    relationship: 'NULL'
                                    parent: 'NULL'
                                }
                            }
                            element: 'active'
                        }
                    },
                    {
                        table: 'sys_element_mapping'
                        id: '868980fc98a94ebd99051712155eaa5d'
                        key: {
                            id: '455bf810d0c54dbf8f82611e11a3c29e'
                            table: 'var__m_atf_input_variable_41de4a935332120028bc29cac2dc349a'
                            field: 'script'
                        }
                    },
                    {
                        table: 'sys_choice'
                        id: '8d64bdc113ed491dbf64c331b438e0e4'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            element: 'domain'
                            value: 'supply_chain'
                            language: 'en'
                            dependent_value: 'NULL'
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
                        table: 'item_option_new'
                        id: '8fb840c0220b4468832e6c36871c6766'
                        key: {
                            cat_item: 'NULL'
                            variable_set: '873ef5c66ad84893b081f03cdad25963'
                            name: 'justification'
                        }
                    },
                    {
                        table: 'sys_dictionary'
                        id: '983e558161fa4dd3bb27903d40a7a0de'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            element: 'active'
                        }
                    },
                    {
                        table: 'sys_ui_section'
                        id: '99347f0a4be24c1bb74f16defa113b2a'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            caption: 'Compliance Check'
                            view: {
                                id: 'Default view'
                                key: {
                                    name: 'NULL'
                                }
                            }
                            sys_domain: 'global'
                        }
                    },
                    {
                        table: 'sys_atf_test_suite_test'
                        id: '9c89afc55f6b40499c64a63c4657bf4b'
                        key: {
                            test_suite: '056af6ebecf9483f80dc0a7fe7ca236e'
                            test: 'fbb6ebbd6be34f5a9c77cadd2aef20ba'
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
                        table: 'sys_choice'
                        id: '9f1cc412d89e4592b8cc8d6ec16e2f31'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            element: 'domain'
                            value: 'access'
                            language: 'en'
                            dependent_value: 'NULL'
                        }
                    },
                    {
                        table: 'item_option_new'
                        id: '9f45481bc8e3416b9684da9de9454804'
                        key: {
                            cat_item: 'cbf056bc017b41bbbefd1d0fe6f6b9cb'
                            variable_set: 'NULL'
                            name: 'machine_type'
                        }
                    },
                    {
                        table: 'sys_ui_element'
                        id: 'a0fdd2d8968540338ab47a547c3298e3'
                        key: {
                            sys_ui_section: {
                                id: '99347f0a4be24c1bb74f16defa113b2a'
                                key: {
                                    name: 'x_2325281_hcnis_check'
                                    caption: 'Compliance Check'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                }
                            }
                            element: 'next_review'
                            position: '5'
                        }
                    },
                    {
                        table: 'sys_choice_set'
                        id: 'a19416b2e83f4e69bcb45c6a13936d67'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            element: 'result'
                        }
                    },
                    {
                        table: 'sys_ui_element'
                        id: 'a3abb3664df5419791feba7f133d4d2b'
                        key: {
                            sys_ui_section: {
                                id: '99347f0a4be24c1bb74f16defa113b2a'
                                key: {
                                    name: 'x_2325281_hcnis_check'
                                    caption: 'Compliance Check'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                }
                            }
                            element: 'result'
                            position: '4'
                        }
                    },
                    {
                        table: 'sys_ui_element'
                        id: 'a6a99ea2dd0f48b6918716e6d38e738d'
                        key: {
                            sys_ui_section: {
                                id: '99347f0a4be24c1bb74f16defa113b2a'
                                key: {
                                    name: 'x_2325281_hcnis_check'
                                    caption: 'Compliance Check'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                }
                            }
                            element: '.split'
                            position: '3'
                        }
                    },
                    {
                        table: 'sys_ui_form'
                        id: 'a976684d2b2c4676b031071c5eaea4c9'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            view: {
                                id: 'Default view'
                                key: {
                                    name: 'NULL'
                                }
                            }
                            sys_domain: 'global'
                        }
                    },
                    {
                        table: 'sys_ui_section'
                        id: 'ac5de77d7f9543adac835350adf4c09f'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            caption: 'Control'
                            view: {
                                id: 'Default view'
                                key: {
                                    name: 'NULL'
                                }
                            }
                            sys_domain: 'global'
                        }
                    },
                    {
                        table: 'sys_db_object'
                        id: 'acadb6b38f8c4bc794d56164f976c32e'
                        key: {
                            name: 'x_2325281_hcnis_control'
                        }
                    },
                    {
                        table: 'sys_ui_element'
                        id: 'aeb7969db84f475389aee83540e23f61'
                        key: {
                            sys_ui_section: {
                                id: '99347f0a4be24c1bb74f16defa113b2a'
                                key: {
                                    name: 'x_2325281_hcnis_check'
                                    caption: 'Compliance Check'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                }
                            }
                            element: '.end_split'
                            position: '6'
                        }
                    },
                    {
                        table: 'sys_documentation'
                        id: 'b5324ef1f70d4feaaa1ff2907e83531e'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            element: 'control'
                            language: 'en'
                        }
                    },
                    {
                        table: 'sys_db_object'
                        id: 'b664d376e0e14e45a1782c5d89f3eaf7'
                        key: {
                            name: 'x_2325281_hcnis_check'
                        }
                    },
                    {
                        table: 'sys_documentation'
                        id: 'b7392eca15c54a60991c3713c32eb815'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            element: 'next_review'
                            language: 'en'
                        }
                    },
                    {
                        table: 'sys_choice'
                        id: 'b9e7726bbec4407da94976dd08bc54c1'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            element: 'result'
                            value: 'not_checked'
                            language: 'en'
                            dependent_value: 'NULL'
                        }
                    },
                    {
                        table: 'sys_variable_value'
                        id: 'bbe3de5eeb194f7a90ff352e25c2d06e'
                        key: {
                            document_key: '455bf810d0c54dbf8f82611e11a3c29e'
                            variable: '989d9e235324220002c6435723dc3484'
                        }
                    },
                    {
                        table: 'ua_table_licensing_config'
                        id: 'c38f13850244422c8465e5509a70815f'
                        key: {
                            name: 'x_2325281_hcnis_check'
                        }
                    },
                    {
                        table: 'sys_ui_form'
                        id: 'c6711aa4462d44d2bcffa894dc509b3f'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            view: {
                                id: 'Default view'
                                key: {
                                    name: 'NULL'
                                }
                            }
                            sys_domain: 'global'
                        }
                    },
                    {
                        table: 'sys_documentation'
                        id: 'c7b085d023f04a619307af73d9b356ce'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            element: 'active'
                            language: 'en'
                        }
                    },
                    {
                        table: 'sys_documentation'
                        id: 'c87c6fa5ce7f4d80b71342449621abbf'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            element: 'notes'
                            language: 'en'
                        }
                    },
                    {
                        table: 'sys_ui_element'
                        id: 'c8d22864aedd4e9eace5a4f3896f77d6'
                        key: {
                            sys_ui_section: {
                                id: '99347f0a4be24c1bb74f16defa113b2a'
                                key: {
                                    name: 'x_2325281_hcnis_check'
                                    caption: 'Compliance Check'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                }
                            }
                            element: '.begin_split'
                            position: '0'
                        }
                    },
                    {
                        table: 'sys_ui_list_element'
                        id: 'ca389114784b4967bbf33dbb8fc4a258'
                        key: {
                            list_id: {
                                id: '1e27092422ca41ac889bdd9869537ef7'
                                key: {
                                    name: 'x_2325281_hcnis_check'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                    element: 'NULL'
                                    relationship: 'NULL'
                                    parent: 'NULL'
                                }
                            }
                            element: 'result'
                        }
                    },
                    {
                        table: 'sc_cat_item_category'
                        id: 'cc1a40ee392c420596cee4273fcdc43d'
                        key: {
                            sc_cat_item: '1ff5477d9b4848fb98bdf9de5881d862'
                            sc_category: '7c171c2d78fd426291966e89e5e4ecd7'
                        }
                    },
                    {
                        table: 'sys_choice'
                        id: 'cda0f8699c194d45b3870f7f992a3f56'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            element: 'domain'
                            value: 'incident'
                            language: 'en'
                            dependent_value: 'NULL'
                        }
                    },
                    {
                        table: 'sys_ui_element'
                        id: 'db24381e600d47a28e617684edc9e2c0'
                        key: {
                            sys_ui_section: {
                                id: '99347f0a4be24c1bb74f16defa113b2a'
                                key: {
                                    name: 'x_2325281_hcnis_check'
                                    caption: 'Compliance Check'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                }
                            }
                            element: 'device'
                            position: '2'
                        }
                    },
                    {
                        table: 'sys_ui_list_element'
                        id: 'dba8cf0200a149d5ad1bdd25661105d0'
                        key: {
                            list_id: {
                                id: '2e4bf05090704e158f5fb6dbfab74960'
                                key: {
                                    name: 'x_2325281_hcnis_control'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                    element: 'NULL'
                                    relationship: 'NULL'
                                    parent: 'NULL'
                                }
                            }
                            element: 'name'
                        }
                    },
                    {
                        table: 'sys_dictionary'
                        id: 'dcfb88d2b4ee4a08bffc82afa33a6d28'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            element: 'notes'
                        }
                    },
                    {
                        table: 'question_choice'
                        id: 'dd910d262a994edcaf42a9af3e05880b'
                        key: {
                            question: {
                                id: '1441991cbcd446c8b7279c3d68bddeba'
                                key: {
                                    cat_item: 'NULL'
                                    variable_set: '873ef5c66ad84893b081f03cdad25963'
                                    name: 'quantity'
                                }
                            }
                            value: '4'
                        }
                    },
                    {
                        table: 'sys_documentation'
                        id: 'e3bef20ab6734df5bc63fdda8bfbddde'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            element: 'nis2_reference'
                            language: 'en'
                        }
                    },
                    {
                        table: 'sys_ui_form_section'
                        id: 'e87076b5367f4327af149fc01e77506a'
                        key: {
                            sys_ui_form: {
                                id: 'a976684d2b2c4676b031071c5eaea4c9'
                                key: {
                                    name: 'x_2325281_hcnis_control'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                }
                            }
                            sys_ui_section: {
                                id: 'ac5de77d7f9543adac835350adf4c09f'
                                key: {
                                    name: 'x_2325281_hcnis_control'
                                    caption: 'Control'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                }
                            }
                        }
                    },
                    {
                        table: 'sys_ui_list_element'
                        id: 'e90e01a27661493aa3d2a5b142d1d69f'
                        key: {
                            list_id: {
                                id: '1e27092422ca41ac889bdd9869537ef7'
                                key: {
                                    name: 'x_2325281_hcnis_check'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                    element: 'NULL'
                                    relationship: 'NULL'
                                    parent: 'NULL'
                                }
                            }
                            element: 'control'
                        }
                    },
                    {
                        table: 'io_set_item'
                        id: 'ea2f50f9043342da93a3ad6d0fb7ca0f'
                        key: {
                            sc_cat_item: '798848d1aa5f4f70904e92c7bdcb3998'
                            variable_set: '873ef5c66ad84893b081f03cdad25963'
                        }
                    },
                    {
                        table: 'sys_dictionary'
                        id: 'ec09d2acf653413baac57fda34f2c623'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            element: 'description'
                        }
                    },
                    {
                        table: 'sc_cat_item_catalog'
                        id: 'ef72ed73fe1e4834b03eea1bd101eed4'
                        key: {
                            sc_cat_item: '798848d1aa5f4f70904e92c7bdcb3998'
                            sc_catalog: 'b5f03fcbebb34b9c9de7c6b765e79456'
                        }
                    },
                    {
                        table: 'item_option_new'
                        id: 'f3d96fcc2d92449da8aa77ef7d712da6'
                        key: {
                            cat_item: '1ff5477d9b4848fb98bdf9de5881d862'
                            variable_set: 'NULL'
                            name: 'machine_type'
                        }
                    },
                    {
                        table: 'sys_choice'
                        id: 'f4effc6c1f3246ca87dc25a5a762401e'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            element: 'result'
                            value: 'non_compliant'
                            language: 'en'
                            dependent_value: 'NULL'
                        }
                    },
                    {
                        table: 'sys_documentation'
                        id: 'f5200b433aa947c6a8e5a7503f52852d'
                        key: {
                            name: 'x_2325281_hcnis_control'
                            element: 'domain'
                            language: 'en'
                        }
                    },
                    {
                        table: 'sys_documentation'
                        id: 'f9f2f9f1d0844134b50809cdfbde69a7'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            element: 'NULL'
                            language: 'en'
                        }
                    },
                    {
                        table: 'sys_dictionary'
                        id: 'fa6010584afe4b1aa125f371dbbf5522'
                        key: {
                            name: 'x_2325281_hcnis_check'
                            element: 'result'
                        }
                    },
                    {
                        table: 'question_choice'
                        id: 'fb00dd256b96438c9cf52fce17c49410'
                        key: {
                            question: {
                                id: '1441991cbcd446c8b7279c3d68bddeba'
                                key: {
                                    cat_item: 'NULL'
                                    variable_set: '873ef5c66ad84893b081f03cdad25963'
                                    name: 'quantity'
                                }
                            }
                            value: '2'
                        }
                    },
                    {
                        table: 'sys_user_role'
                        id: 'fbcf5e807f78443e8ef626caeca715c7'
                        key: {
                            name: 'x_2325281_hcnis.user'
                        }
                    },
                    {
                        table: 'sys_ui_form_section'
                        id: 'fd68172c3a9c465bb7460ae23455d811'
                        key: {
                            sys_ui_form: {
                                id: 'c6711aa4462d44d2bcffa894dc509b3f'
                                key: {
                                    name: 'x_2325281_hcnis_check'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                }
                            }
                            sys_ui_section: {
                                id: '99347f0a4be24c1bb74f16defa113b2a'
                                key: {
                                    name: 'x_2325281_hcnis_check'
                                    caption: 'Compliance Check'
                                    view: {
                                        id: 'Default view'
                                        key: {
                                            name: 'NULL'
                                        }
                                    }
                                    sys_domain: 'global'
                                }
                            }
                        }
                    },
                    {
                        table: 'item_option_new'
                        id: 'ff30db4a069049fb893a6cdbe528b00b'
                        key: {
                            cat_item: 'NULL'
                            variable_set: '873ef5c66ad84893b081f03cdad25963'
                            name: 'needed_by'
                        }
                    },
                ]
            }
        }
    }
}
