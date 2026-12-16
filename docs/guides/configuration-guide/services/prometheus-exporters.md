---
sidebar_label: Prometheus Exporters
---

# Prometheus Exporters

OSISM provides two exporters for hardware and network devices, in addition to
the exporters that are deployed together with Prometheus:

| Exporter      | Port | Metrics                                                 |
|:--------------|:-----|:--------------------------------------------------------|
| IPMI exporter | 9290 | Sensors, chassis state and power draw of the node's BMC |
| SNMP exporter | 9116 | Any device that speaks SNMP, such as a switch or a PDU  |

Both are optional. They listen on `127.0.0.1` by default, and Prometheus does
not scrape them until you add a scrape job. Scrape jobs are added as files in
`environments/kolla/files/overlays/prometheus/prometheus.yml.d/` in the
configuration repository. The files are templates, and their jobs are added to
those that Prometheus already has.

## IPMI exporter

The IPMI exporter reads the BMC of the node it runs on, so it has to run on
every node you want to monitor. By default it is deployed on all nodes. On a
node without a BMC, such as a virtual machine, it reports `ipmi_up 0`.

It uses the kernel's IPMI driver. The device `/dev/ipmi0` must exist on the
node, which is normally the case on a server with a BMC.

1. Prometheus has to reach the exporter on every node. Let it listen on the
   address of the management interface:

   ```yaml title="environments/monitoring/configuration.yml"
   ipmi_exporter_host: "{{ ansible_facts[management_interface]['ipv4']['address'] }}"
   ```

   The exporter has no authentication. Everyone who can reach this address can
   read the metrics.

2. Add the scrape job:

   ```yaml title="environments/kolla/files/overlays/prometheus/prometheus.yml.d/ipmi-exporter.yml"
   scrape_configs:
     - job_name: ipmi
       scrape_interval: 2m
       scrape_timeout: 1m
       static_configs:
   {% for host in groups['ipmi_exporter'] %}
         - targets:
             - "{{ hostvars[host]['ansible_facts'][hostvars[host]['management_interface']]['ipv4']['address'] }}:9290"
   {% endfor %}
   ```

   Some BMCs need many seconds to return all sensors. The job therefore has a
   longer timeout than the default of 10 seconds. The metric
   `ipmi_scrape_duration_seconds` shows how long a node really takes.

3. Deploy the exporter and update Prometheus:

   ```bash
   osism apply ipmi-exporter
   osism apply prometheus
   ```

`ipmi_up` shows for each collector whether it works. A collector that the BMC
does not support, often `dcmi`, stays at `0` while the others are at `1`.

To ignore individual sensors, list their record IDs. `sudo ipmi-sensors` prints them
in the first column:

```yaml title="environments/monitoring/configuration.yml"
ipmi_exporter_exclude_sensor_ids:
  - 29
  - 32
```

## SNMP exporter

The SNMP exporter queries other devices on behalf of Prometheus. Prometheus
tells it with every request which device to query. One exporter can therefore
serve all devices, and each Prometheus server can use the one on its own host.
It can keep listening on `127.0.0.1`.

:::warning

Do not make the SNMP exporter listen on another address without restricting
access to it. It has no authentication, and everyone who can reach it can query
devices with the configured credentials.

:::

1. By default the exporter is deployed on all nodes. It is only needed where
   Prometheus runs:

   ```yaml title="environments/monitoring/configuration.yml"
   hosts_snmp_exporter: prometheus
   ```

2. Add the scrape job and list your devices as targets:

   ```yaml title="environments/kolla/files/overlays/prometheus/prometheus.yml.d/snmp-exporter.yml"
   scrape_configs:
     - job_name: snmp
       metrics_path: /snmp
       params:
         module: [if_mib]
         auth: [public_v2]
       static_configs:
         - targets:
             - 192.0.2.10
             - 192.0.2.11
       relabel_configs:
         - source_labels: [__address__]
           target_label: __param_target
         - source_labels: [__param_target]
           target_label: instance
         - target_label: __address__
           replacement: 127.0.0.1:9116
   ```

   `module` selects what is queried and `auth` the credentials. Both refer to
   entries in the exporter's configuration. The `relabel_configs` pass the
   device to the exporter and keep it as the `instance` label.

3. Deploy the exporter and update Prometheus:

   ```bash
   osism apply snmp-exporter
   osism apply prometheus
   ```

### Custom configuration

The exporter comes with modules for many devices and with the credentials
`public_v1` and `public_v2`, which use the community `public`. For other
credentials or modules, provide your own configuration in
`environments/monitoring/files/snmp_exporter/snmp.yaml`.

This file replaces the included configuration completely. It must contain all
modules and credentials that your scrape jobs use. It is usually created with the
[generator](https://github.com/prometheus/snmp_exporter/tree/main/generator) of
the SNMP exporter.

Apply the role again after every change of the file:

```bash
osism apply snmp-exporter
```
