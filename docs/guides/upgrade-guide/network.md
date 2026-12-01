---
sidebar_label: Network
sidebar_position: 35
---

# Network

The upgrade of the Kolla `common` role in the
[Infrastructure](./infrastructure.md) chapter must be completed before the
upgrades in this chapter. The Open vSwitch upgrade depends on the upgraded
`kolla-toolbox` service and on the facts gathered by that step.

1. Open vSwitch (OVS)

   ```bash
   osism apply -a pull openvswitch
   osism apply -a upgrade openvswitch
   ```

2. Open Virtual Network (OVN)

   In `environments/kolla/configuration.yml` the parameter `neutron_plugin_agent` is set to
   `ovn`. The parameter is set to `ovn` by default in the Cookiecutter and is the OSISM default.

   ```yaml title="environments/kolla/configuration.yml"
   # neutron
   neutron_plugin_agent: "ovn"
   ```

   Before the upgrade of OVN, the upgrade of Open vSwitch must already have been done.

   ```bash
   osism apply -a pull ovn
   osism apply -a upgrade ovn
   ```
