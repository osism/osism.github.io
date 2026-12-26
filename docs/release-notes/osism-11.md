---
sidebar_label: OSISM 11
sidebar_position: 5
---

# OSISM 11

:::tip[Upgrading from OSISM 10]

From OSISM 11.1.0 on, running OSISM 10 environments can be upgraded to OSISM 11.
The supported upgrade path is from OSISM 10.3.0 to OSISM 11.1.0 or a later
OSISM 11 release.

Before you start, read
[Upgrading to OSISM 11](../guides/upgrade-guide/index.md#upgrading-to-osism-11)
in the upgrade guide. It lists the changes the configuration repository needs
before the upgrade, what to expect during the upgrade, the changed defaults,
and the steps to take after the upgrade.

:::

:::info

OSISM 11 supports only OpenStack 2026.1 Gazpacho. Following the
[SLURP-only policy](../concepts/release-cadence.md), OSISM tracks exactly one
OpenStack release per major version — the spring SLURP release (`YYYY.1`) — so
the non-SLURP OpenStack 2026.2 Hibiscus is not added to OSISM 11.

Kubernetes (managed with Gardener), Docker, and Ceph (managed with cephadm) are
not tied to a single version within an OSISM major release and can be updated
independently of it.

:::

| Release | Release Date      |
|:--------|:------------------|
| 11.2.0  | 20. December 2026 |
| 11.1.0  | 4. December 2026  |
| 11.0.3  | 12. November 2026 |
| 11.0.2  | 20. October 2026  |
| 11.0.1  | 11. October 2026  |
| 11.0.0  | 8. October 2026   |

## 11.2.0

### Security fixes

This release includes all security fixes that were known and patched up to 20 December 2026. Compared to OSISM 11.1.0, the container images additionally contain the fixes for the following advisories:

- [OSSA-2026-052](../appendix/security/ossa-2026-052.md) (keystonemiddleware, CVE-2026-131922): closes a regular-expression denial-of-service in how keystonemiddleware evaluates application credential access rules. A crafted rule path, including adjacent wildcards such as `**`, could tie up an API worker process for minutes or longer.
- [OSSA-2026-061](../appendix/security/ossa-2026-061.md) (Glance, CVE-2026-145740): stops a project member from reassigning or clearing the owner of a Glance image through the JSON-PATCH `add` operation on `/v2/images/{image_id}`. That path bypassed the admin-only restriction already enforced for the equivalent `replace` operation.

The fixes for the advisories already covered by OSISM 11.1.0 remain included. If you obtained one of the fixes above ahead of this release through the rolling tags, remove the corresponding image overrides from `environments/kolla/images.yml` when upgrading, so that the images pinned by the release are used again. All advisories are listed in the [Security](../appendix/security/index.md) section.

### Glance can read images stored as Cinder-backed Ceph volumes

When Cinder's `image_upload_use_cinder_backend` stores an uploaded image as a Ceph-backed volume registered in Glance's cinder store, `glance-api` needs Cinder's Ceph keyring to read it. kolla-ansible never copied that keyring there, so such images got no hash and failed to download. Set the new parameter to copy the keyring and cluster configuration to the Glance API hosts:

```yaml title="environments/kolla/configuration.yml"
glance_cinder_store_ceph_keyrings: true
```

It stays off by default, since turning it on puts Cinder's Ceph key on `glance-api`. `osism validate ceph-keys` gained a `glance-copies` check that compares each Glance API host's keyring copy against the current key. If you worked around the missing keyring by adding a `client.cinder` entry to `glance_ceph_backends` directly, that check now fails; switch to the new parameter instead. With the parameter set, also run `osism apply glance` between `osism apply cinder` and `osism apply nova` in your Ceph key rotation procedure, so Glance's copy gets rotated too.

### Neutron worker containers now follow `neutron_server_tag`

`neutron-rpc-server`, `neutron-periodic-worker` and `neutron-ovn-maintenance-worker` run the `neutron-server` image, but only their image parameter followed `neutron_server_image`; their tag still followed `neutron_tag`. Pinning `neutron_server_image` and `neutron_server_tag` together to move just the API server could leave these workers on a stale tag, or move them to one that does not exist in the new namespace. All three worker tags now follow `neutron_server_tag`. Deployments that only override `neutron_tag` are unaffected, because `neutron_server_tag` defaults to `neutron_tag`. If you already override `neutron_server_tag` on its own, for example to apply a security advisory to the API server only, override the three worker tags explicitly too, to keep them in sync.

### osism CLI

OSISM 11.1 moved cloud passwords into `os_password_<cloud>` in the vault-encrypted `environments/openstack/secrets.yml` and dropped the plaintext `environments/openstack/secure.yml`. The manager's `openstack` command and `osism validate ceph-rgws` still assumed the old file and failed with "No password entered", or quietly ran without credentials. Both are fixed:

- `/usr/local/bin/openstack` on the manager now runs `osism openstack` in the `osismclient` container, which does read `secrets.yml`. File arguments must be paths inside that container, for example `/opt/configuration/environments/openstack/...` rather than a path relative to `environments/openstack`. A cloud without a configured password, such as an application-credential profile, now logs a warning instead of failing outright. If the vault password is not yet available in Redis, for instance right after a manager container recreate, a call aborts with a hint to run `osism set vault password`. The old wrapper stays available through `openstackclient_wrapper_backend`, for hosts outside the `manager` group and as an opt-out for sites that still pin an older image or keep a plaintext `secure.yml`.
- A command that brings its own authentication, such as a Keystone federation CLI login with `--os-auth-type v3oidcpassword`, now selects no cloud profile at all. Previously the `admin` profile was merged in underneath it, which made the OIDC auth plugin reject the call.
- `osism validate ceph-rgws` creates and deletes its Keystone EC2 credentials and reads the object-store endpoint the same way, and now reports the Keystone error directly when the endpoint lookup fails, instead of claiming no object-store endpoint is registered.
- Concurrent calls no longer overwrite each other's generated credentials or leave them in predictable `/tmp` paths. Every `osism openstack`, SCS validation and stress-test call gets a private directory under `/dev/shm`, removed again once the call finishes. `osism validate scs` and the project manager's subprocesses, which previously ran without credentials at all, now receive them too.
- `osism manage amphora rotate` no longer crashes with a timezone-comparison error when an amphora's `created_at` timestamp has no UTC offset, which is how Octavia returns it. `--force` no longer needs to read the amphora's age at all.

A regular manager update followed by `osism apply openstackclient` brings all of this in. Scripts on the manager that pass files to `openstack` need the new paths described above.

### Ceph key rotation

- `osism apply cephadm-rotate-keys` now refuses to rotate keys while a Ceph upgrade is in progress or paused, since cephadm restarts daemons and rotates keys on its own during an upgrade.
- Crash and RGW daemons are now redeployed only once all placement groups are `active+clean`, like the lockbox keys already were. A scrubbing or snapshot-trimming PG now counts as clean too, so rotation no longer times out on a busy but otherwise healthy cluster.
- Rotating into the AES-256 key type no longer silently skips an AES key that is younger than the minimum rotation age; it now warns instead.
- `osism validate ceph-keys` no longer reports `client.admin`'s key as pending when its own first use already committed it, and its note about old key types now describes what it actually lists.

### IPMI and SNMP Prometheus exporters

Two new exporter roles collect hardware metrics from nodes and network devices for Prometheus:

- `ipmi_exporter` collects IPMI metrics from a node's BMC, deployed through the new `ipmi-exporter` play and `ipmi_exporter` inventory group. Contributed by Freerk-Ole Zakfeld ([@fzakfeld](https://github.com/fzakfeld)).
- `snmp_exporter` collects SNMP metrics from devices such as switches or PDUs, deployed through the new `snmp-exporter` play and `snmp_exporter` inventory group, and ships its own container image (v0.31.0 in this release). Contributed by Freerk-Ole Zakfeld ([@fzakfeld](https://github.com/fzakfeld)).

### Inventory reconciler

The periodic inventory reconciler run (`INVENTORY_RECONCILER_SCHEDULE`, 600 s by default) and the periodic fact-gathering run (`GATHER_FACTS_SCHEDULE`, 12 h by default) registered themselves with celery beat through a Redis lock, taken by any process that touches the task, not only beat. If beat started while another process, such as an `osism apply` or `osism reconciler sync` run shortly before a restart, still held that lock, the periodic task never registered and nothing retried it. NetBox changes then stopped reaching the inventory and cached facts stopped refreshing until beat was restarted again. The lock is removed: both periodic tasks now register whenever their schedule is enabled, and `osism apply <role>` no longer waits out the lock's acquire timeout before dispatching its first task.

### Secrets no longer leak into logs

- rsyslog no longer forwards Ansible module invocation lines, which can contain secrets, to fluentd or the additional log server. They stay in the log files of the host.
- rsyslog no longer forwards auth and authpriv logs, such as those of sshd and sudo, to fluentd, so they no longer end up in OpenSearch. The additional log server still receives them. To keep sending them to OpenSearch, set `rsyslog_fluentd_forward_auth: true` in `environments/configuration.yml`; to stop sending them to the additional log server, set `rsyslog_additional_forward_auth: false`.
- kolla_toolbox no longer logs service passwords and the Keystone admin password in its "Invoked with" module-invocation lines. A follow-up fix in the same patch restores masking of auth details (domain, project and user names) in `openstack.cloud` module results, which the first fix had broken for Keystone, Octavia, Magnum and Nova tasks.

### OpenStack services

These changes affect the OpenStack 2026.1 service images and the kolla-ansible container image:

- OpenSearch deployments with `enable_opensearch_dashboards` set to `false` no longer hang during post-config: the tasks no longer wait for the Dashboards API or try to create its index pattern when Dashboards is disabled.
- Cinder's encrypted-volume transfer no longer fails with HTTP 500 when Keystone domains are configured by ID.
- OVN now keeps a virtual port's parent hostname up to date, fixing an Octavia VIP that stayed unreachable after a VRRP failover.
- The Octavia health manager is restarted when one of its own child processes dies, instead of staying up in a degraded state.

### Notable changes

- The cleanup role's `apt-daily.timer`, `apt-daily-upgrade.timer` and `dnf-makecache.timer` tasks are fixed: their condition never matched, so these timers were never actually disabled despite the role claiming to do so. A fresh node's `apt-daily-upgrade.timer` firing during a deployment could hold the dpkg lock or restart the container runtime underneath running containers.

### MetalBox

The following changes are only relevant for the [MetalBox](../concepts/metalbox.md) and the OSISM Manager running on it. They add no new functionality to an OSISM Manager that is used to deploy an OpenStack environment.

#### netbox-manager

- `netbox-manager autoconf` now derives the Loopback0 address of a device installed in a chassis device bay from the chassis's rack position plus a per-bay offset, instead of leaving such devices without a generated address. Rack-mounted devices are unaffected.

### Contributors

* Contributed by Freerk-Ole Zakfeld ([@fzakfeld](https://github.com/fzakfeld)): [osism/ansible-collection-services#2220](https://github.com/osism/ansible-collection-services/pull/2220)
* Contributed by Freerk-Ole Zakfeld ([@fzakfeld](https://github.com/fzakfeld)): [osism/ansible-collection-services#2219](https://github.com/osism/ansible-collection-services/pull/2219)
* Contributed by Freerk-Ole Zakfeld ([@fzakfeld](https://github.com/fzakfeld)): [osism/ansible-playbooks#609](https://github.com/osism/ansible-playbooks/pull/609)
* Contributed by Freerk-Ole Zakfeld ([@fzakfeld](https://github.com/fzakfeld)): [osism/ansible-playbooks#610](https://github.com/osism/ansible-playbooks/pull/610)
* Contributed by Freerk-Ole Zakfeld ([@fzakfeld](https://github.com/fzakfeld)): [osism/generics#643](https://github.com/osism/generics/pull/643), [osism/generics#644](https://github.com/osism/generics/pull/644)

## 11.1.0

### Ceph key rotation

OSISM can now rotate cephx keys without an outage. `osism apply cephadm-rotate-keys` rotates the keys you select with `-e ceph_rotate_keys=<list>`, using any of `openstack`, `client.admin`, `crash`, `rgw`, `bootstrap`, or `lockbox`. OpenStack service keys and `client.admin` are staged (the old key keeps working until you commit), written to the monitors and to the manager's configuration checkout; crash, RGW, bootstrap, and lockbox keys are rotated in place with rolling restarts. The play refuses monitor, manager, OSD, and MDS keys, since cephadm itself manages those, and it is safe to rerun: a staged key younger than `ceph_rotate_keys_min_age` (default 24h) is left alone.

After staging an OpenStack or admin key, commit it, run `osism apply configuration`, then apply or restart the affected service as usual to pick up the new key; Cinder and Nova keys rotate together, followed by live-migrating any guests still running against the old key.

`osism apply validate-ceph-keys` (also callable as `osism validate ceph-keys`) checks for pending keys, keys still using the old `aes` type (only flagged when `ceph_validate_strict` is set), keyring mismatches between the monitors and the manager's configuration checkout, and guests still running against a since-rotated key. It writes a JSON report under `/opt/reports/validator/`. As part of this work, `ceph_validate_strict` is now read with an explicit default of `false` in `validate-ceph-mons` too; previously setting it to `false` explicitly was still treated as strict.

### OpenStack services (2026.1)

- **Cinder and Glance image upload**: a service-to-service authentication fix between Cinder and Glance removes `HTTP 403` errors from `fetch_image_location` and restores fast copy-on-write volume cloning for backends such as RBD that were silently falling back to slow image downloads.
- **Pure Storage FlashArray**: Cinder now checks the FlashArray SDK's own response instead of assuming success, so array limits or other failures on volume and snapshot create, clone, extend, revert, and consistency-group operations are reported instead of silently appearing to succeed. This also fixes `revert_to_snapshot`, which previously sent its arguments in the wrong order and left the volume unchanged.
- **NVMe-oF host locking**: a backported fix stops cinder-volume and nova-compute from locking each other out of the shared NVMe host NQN when glance-api runs on the same host.
- **Octavia on tenant networks**: a backported fix starts Open vSwitch on octavia-health-manager hosts when `octavia_network_type` is set to `tenant` (OSISM's own default is `provider`, so this only applies if you have overridden it).
- **ProxySQL and Galera reads**: the backup writer node in a Galera cluster now also serves read queries instead of sitting idle, spreading reads across one more node wherever ProxySQL is in use.
- **Prometheus vault-encrypted passwords**: the Prometheus precheck no longer fails when `prometheus_bcrypt_salt`, `prometheus_password`, `prometheus_grafana_password`, or `prometheus_skyline_password` are Ansible Vault encrypted.
- **RabbitMQ TLS precheck**: the RabbitMQ precheck no longer fails with "No TLS certificate/key provided" when a deployment relies on the shared `kolla_tls_backend_cert`/`kolla_tls_backend_key` fallback.
- **uWSGI workers fail fast**: services running under uWSGI now set `need-app`, so a worker that fails to load its application exits instead of answering every request with an HTTP 500.
- **Container health checks**: a container health check regression that caused unhealthy containers to be skipped during checks has been fixed.
- **ProxySQL internal TLS documentation correction**: if you created `proxysql-ca.pem` to work around the ProxySQL database internal TLS issue, place it under `kolla_certificates_dir`, not `certificates_internal_dir`.
- **CloudKitty HAProxy timeouts**: two new variables, `haproxy_cloudkitty_api_client_timeout` and `haproxy_cloudkitty_api_server_timeout` (default one minute), help with CloudKitty's v1 API, which has no pagination and can need longer timeouts for large requests.

### Unified OpenStack credentials for the osism CLI and Ansible plays

Ansible plays that run locally against the OpenStack API (network-external, flavors, tempest, and similar site plays) now authenticate the same way the osism CLI already does. osism-ansible generates a short-lived openstacksdk secure file from the `os_password_<cloud>` secret in `environments/openstack/secrets.yml` and points `OS_CLIENT_SECURE_FILE` at it, instead of relying on a separately maintained `environments/openstack/secure.yml`.

Both the CLI and these plays now also skip a vault-encrypted `secure.yml`/`secure.yaml` fallback, since openstacksdk cannot read an Ansible Vault file anyway, and report the missing `os_password_<cloud>` setting clearly instead of failing with an SDK parse error. A plain-text `secure.yml` keeps working unchanged, and no migration is needed if `os_password_<cloud>` is already set.

### FRR reliability improvements

`frr_check_loopback_interface` is enabled by default again. It now also accepts an interface that netplan has declared but not yet brought up, which fixes the failure on Ironic-deployed nodes that had it temporarily turned off. During the first-boot play a missing interface only produces a warning, since a hard failure there would leave a freshly provisioned node without any network. Set `frr_check_loopback_interface: false` to skip the check.

FRR is now also restarted after netplan apply and after systemd-networkd starts, since both remove FRR's kernel nexthop objects and FRR does not reinstall its BGP ECMP routes, including the default route, on its own. This fixes ECMP and default routes disappearing after a link reconfiguration.

### Docker Compose systemd unit fixes

The Docker Compose systemd unit no longer reports as failed after a normal stop, and it now waits for its containers to actually start before the unit is considered active, closing a restart race that could leave containers in a naming conflict. A redundant `docker compose up -d` handler that could race with container creation after a compose unit restart has also been removed.

### osism CLI and apply reliability

- Fire-and-forget jobs for `osism apply reboot` and `osism apply halt` now outlive their own sleep, so they actually reboot or halt the node; previously the background job could be killed before the reboot ran.
- Cached Ansible facts are now read under both the legacy and the ansible-core 2.19+ facts-cache key schema, fixing stale or missing data in `osism get facts`, `osism dump facts`, `osism get states`, the inventory facts API, the RabbitMQ node-address lookup, `osism reset facts`, and the `osism apply` freshness check.
- `osism openstack` now forwards global options (`--debug`, `--help`, `--version`, `--log-file`) to the wrapped OpenStack CLI when placed after a `--`; before, the wrapper's own argument parser consumed them first.

ansible-core has moved from 2.18.18 to 2.20.10 in this release; the reboot/halt and facts-cache fixes above specifically restore behavior that changed starting with ansible-core 2.19.

### Validation improvements

- `network_connectivity` pings are now sized using the configured route MTU instead of a cached path MTU, avoiding false passes after a hop reports a smaller MTU.
- Tempest runs now discover the compute, volume, and placement max microversions from the cloud's own APIs instead of assuming the latest known one, preventing failures on deployments that don't support every microversion the validations collection knows about.

### openstack-image-manager

The image meta schema now accepts `hw_rescue_device` and `hw_rescue_bus`, letting an image definition pin the device and bus Nova attaches a rescue image as, so device rescue stays stable regardless of the original image's own device properties. Contributed by Trygve Vea ([@kvisle](https://github.com/kvisle)).

### openstack-flavor-manager

Flavor creation no longer fails on clouds that support compute API microversion 2.102, since `rxtx_factor` is no longer sent on those clouds.

### MetalBox

The following changes are only relevant for the [MetalBox](../concepts/metalbox.md) and the OSISM Manager running on it. They add no new functionality to an OSISM Manager that is used to deploy an OpenStack environment.

#### Baremetal node management

- **Per-device first-boot overrides**: a NetBox device's config context can now include a `first_boot` mapping that overrides first-boot play variables for that device only, layered on top of its `local_context_data` (minus `frr_parameters` and `netplan_parameters`) without touching any other play. `first_boot` must be a mapping; anything else fails the deploy instead of being silently ignored. The inventory reconciler does not export `first_boot` as a host variable, so its values reach only the first-boot play.
- **Credential safety during sync**: baremetal node sync now aborts instead of continuing when Ansible Vault secrets fail to decrypt, so BMC credentials are never silently replaced with defaults. Secret values are masked in the update output, and a `KeyError` for drivers without mapped credentials, such as `fake-hardware`, is fixed.
- **`osism baremetal list --details`**: shows state-since, target state, automated-clean flag, maintenance reason, and last error for each node.
- **No SSH key warning**: the first-boot play now warns when it installs no operator SSH key, since the node is then reachable after deployment only through credentials built into the image.

#### Hardware and cabling reports

- **Cabling check**: `osism report lldp` now compares live LLDP neighbours against the cabling documented in NetBox and reports missing, mismatched, or swapped cables, with filtering, a strict mode, and table/CSV/JSON output.
- **`osism report transceiver`**: reports transceiver and NIC hardware of nodes and SONiC switches, selected via NetBox filters or name patterns, with table/CSV/JSON output.

#### Redfish management

- **`osism manage redfish clock`**: compares a node's Redfish manager clock against the conductor's own clock.
- **`osism manage redfish firmware`**: lists the firmware inventory of a system.
- **`osism manage redfish validate`**: validates a node's Redfish service against Ironic's `OpenStackIronicProfile` interoperability profile, with a `--full` scope and `--format json` output.

#### SONiC configuration

- **`SONIC_BGP_MAX_PATHS`**: a new conductor environment variable (default `2`) sets the default `max_ebgp_paths`/`max_ibgp_paths` used in SONiC BGP configuration; a device's own `sonic_parameters` or a segment's config context can still override it per device.
- **Management gateway override**: a segment's NetBox config context can now set `_segment_mgmt_gateway_ipv4` to override a SONiC switch's management gateway.

## 11.0.3

### Security fixes

This release includes all security fixes that were known and patched up to 12 November 2026. Compared to OSISM 11.0.2, the container images additionally contain the fixes for the following advisories:

- [OSSA-2026-045](../appendix/security/ossa-2026-045.md) (Cinder, CVE-2026-93856): closes a flaw that let any project member or reader list the Block Storage Messages API of every other project, exposing the UUIDs, types, timestamps and generic status text of resources belonging to projects they don't own.
- [OSSA-2026-050](../appendix/security/ossa-2026-050.md) (keystonemiddleware, CVE-2026-115642): closes a bypass where adding an `X-Service-Token` header to a request let an access-restricted application credential skip its access rules and act with the full permissions of the user who created it.

The fixes for the advisories already covered by OSISM 11.0.2 remain included. If you obtained one of the fixes above ahead of this release through the rolling tags, remove the corresponding image overrides from `environments/kolla/images.yml` when upgrading, so that the images pinned by the release are used again. All advisories are listed in the [Security](../appendix/security/index.md) section.

### FRR now announces `loopback0` by default

The `frr` role (osism.services) now defaults `frr_loopback_interface`, the interface whose addresses FRR announces as the host's own, to `loopback0`. Until now the role default `frr_dummy_interface: dummy0` decided the interface for every host that set neither variable. `frr_loopback_interface` was introduced earlier as a preparation for this switch; `frr_dummy_interface` is now dropped from the role defaults, still works if you set it, and is deprecated. `loopback0` matches the rest of OSISM: NetBox-generated netplan and the network configuration guide already use it. The FRR configuration that `osism baremetal` applies sets the interface itself and is not affected.

The role now also checks, before writing `frr.conf`, that the configured interface actually exists on the host, and fails that host with a clear message if it doesn't, instead of silently announcing no addresses and dropping it off the fabric.

The update itself does not touch FRR; the change takes effect on the next `osism apply frr`, for example when adding a node. If a host carries its FRR-announced addresses on `dummy0` (as in earlier versions of the [network configuration guide](../guides/configuration-guide/network.md)) and neither `frr_loopback_interface` nor `frr_dummy_interface` is set, set `frr_loopback_interface` before that run, or rename the interface to `loopback0`. Otherwise the play fails on that host with "frr_loopback_interface is loopback0, but this host has no interface loopback0" before it changes anything, and FRR keeps running with its previous configuration.

```yaml title="environments/configuration.yml"
frr_loopback_interface: dummy0
```

### Ceph RGW daemons now bind to their own address

On a routed fabric, `cephadm-rgw` applied the RGW service with `--networks=<public_network>`. Because the API VIPs are anycast `/32` addresses on the control nodes' `loopback0`, inside that same network, cephadm could bind an RGW daemon to a VIP instead of the host's own `radosgw_address`. The play now lists every RGW host's `radosgw_address` as an explicit `/32` (or `/128`) ahead of `public_network`, so each host matches its own address on both routed and flat networks.

The play now also fails before making any `ceph orch` call if two RGW hosts share the same `radosgw_address`. Give each RGW host its own address. If a previous run already bound a daemon to a shared VIP, re-applying the play does not move it: after the new spec is applied, remove the misplaced daemon with `ceph orch daemon rm <daemon-name>`, one RGW host at a time, so cephadm recreates it on that host's own address.

### Ceph OSD and LVM play improvements

- Works around a cephadm bug (Ceph 20.2.x) that could create a cluster's first OSD unencrypted even with `dmcrypt: true`, by registering the `osd.default` service as unmanaged before any OSD is added. If you deployed Ceph with `dmcrypt` enabled before this release, run `osism validate ceph-osds`, whose `osds-dmcrypt` test checks for exactly this, and recreate the affected OSD if it reports unencrypted.
- The Ceph LVM plays now fail early with a clear message, instead of silently skipping, when a configured device key matches no disk or would get no volume group.
- The Ceph LVM plays refresh device facts at the start of the run instead of relying on previously cached ones.

### Opt out of network and FRR management on externally managed hosts

New `network_managed_externally` (default `false`) leaves a host's network entirely untouched: no netplan or `/etc/network/interfaces` file is written or cleaned up, and no dummy or vxlan interfaces or the network-extra-init service are touched. `osism.services.frr` gets a matching `frr_managed_externally`, defaulting to the same value, so a single host variable covers both roles. Set this on hosts whose networking is already managed outside OSISM.

### FRR router template for numbered BGP neighbors

The default leaf template can only express interface-based unnumbered uplinks and can only ever re-export connected routes, which makes one case unreachable: a peer that isn't on a directly connected link and announces prefixes the fabric needs to carry, such as a route injector or a neutron-dynamic-routing agent. A new `frr_type: router` template covers this. Configure numbered neighbors with `frr_bgp_neighbors` (`address` and `remote_as` required; `description`, `password`, `passive`, `ebgp_multihop`, `update_source`, `bfd` and per-address-family activation optional), and re-export the prefixes learned from them into the fabric with `frr_bgp_out_prefixes`. The default leaf template is unaffected and needs no changes. Contributed by Timon Schnell ([@kingspeedy95](https://github.com/kingspeedy95)).

### Restrict SSH access with AllowUsers and DenyUsers

New `sshd_allow_users` and `sshd_deny_users` variables manage `AllowUsers` and `DenyUsers` in `/etc/ssh/sshd_config.d/99-osism.conf`. The generated configuration is validated with `sshd -t` before it is applied.

### Bootstrap now checks host clocks against the manager

Bootstrap now compares a host's clock against the manager before any package operations and applies chrony to correct the drift. If the offset remains too large after that, bootstrap fails on that host with a clear message instead of continuing with a clock that is still wrong.

### OpenStack services (2026.1)

- **Grafana proxy support**: new `grafana_container_proxy` (defaults to `container_proxy`) lets the Grafana container use its own proxy environment instead of the one shared by all containers. Contributed by Freerk-Ole Zakfeld ([@fzakfeld](https://github.com/fzakfeld)).
- **Ceilometer Prometheus export**: if you enable Ceilometer together with Prometheus, the polling agents now serve their samples directly to Prometheus (`enable_ceilometer_prometheus_exporter`, on by default whenever both are enabled; `ceilometer_prometheus_exporter_port` defaults to `9181`), and a new `ceilometer` scrape job picks them up. A host that runs both the central and the compute agent needs them on different ports; set `ceilometer_central_prometheus_exporter_port` or `ceilometer_compute_prometheus_exporter_port` for that host, since the deploy otherwise fails on it and names the clash.
- **Ceilometer default polling meters widened**: the default polled meters grew from 15 to 22 compute meters, adding the ones billing needs (`vcpus`, `memory`, `disk.root.size` and others), plus up to 12 central meters depending on which services are enabled (Cinder, Glance, Neutron, Manila, Designate, Octavia). Adjust the lists with the new `ceilometer_polling_meters_compute`, `ceilometer_polling_meters_central` and `ceilometer_polling_meters_extra`, and the interval with `ceilometer_polling_interval` (still 300 seconds by default).
- The Octavia precheck no longer rejects `octavia_network_type: tenant` together with the OVN Neutron plugin agent. Only the `osism apply -a precheck octavia` check was affected; a deployment with that combination already worked.
- Trove now uses a unique oslo.messaging queue manager process name for `trove-api`, avoiding shared-memory file collisions under uWSGI. Relevant only if Trove is enabled.

### New validation checks

- New `docker_ready` role validates that Docker on a host is ready for the Docker Compose based services from `osism.services` and kolla-ansible.
- `network_connectivity` gets a `network_connectivity_network` variable that resolves host addresses by network name, the same way kolla-ansible resolves `api`, `tunnel` and other network addresses.
- The `chrony` role now compares the system clocks of the cluster's nodes against a common NTP reference.
- New `name_resolution` role validates systemd-resolved configuration, upstream nameservers, inventory host and reverse DNS resolution, additional hosts entries, external registry and repository resolution, and API endpoint resolution.
- `network_connectivity` now fails instead of silently passing when no address can be pinged, sizes its pings by the route MTU instead of the source interface MTU, and picks the correct IPv6 address and MTU.

### Inventory reconciler improvements

- Host_vars and group_vars files for deleted hosts are now dropped from the fast inventory, and rsync errors during that step are no longer hidden.
- Keys already present in a host's host_vars file are no longer overwritten by NetBox-sourced values, so manual overrides survive a reconciler run.

### osism CLI

- Fixed task output streaming hitting premature timeouts or being thrown off by clock steps, by keeping reads below the Redis socket timeout and measuring the inactivity deadline with a monotonic clock.
- Stopped a false "backup was not created properly" warning when creating an SSH known_hosts backup on a host with an empty known_hosts file.

### openstack-image-manager

- A deactivated image is now reactivated before it is deleted, so its data is no longer left behind in the image store, and waiting for an existing image version now only happens while it is actively being imported, not for the whole time it stays retained and deactivated. Contributed by Tore Anderson ([@toreanderson](https://github.com/toreanderson)).
- Boolean image properties are now compared against their current value instead of always being rewritten, avoiding spurious updates on every run now that openstacksdk reads them correctly. Contributed by Tore Anderson ([@toreanderson](https://github.com/toreanderson)).
- A multi-image's single version is now rotated whenever it changes, with or without `--latest`, instead of being left unimported.

### Notable changes

- Removing `unattended-upgrades` during cleanup is now optional via `cleanup_unattended_upgrades` (default `true`, matching the previous behavior).
- Kolla's connectivity validation now checks each network by its kolla network name instead of a derived CIDR, fixing checks that could silently pass on routed fabrics.
- The `community.general` Ansible collection was updated to 14.0.0, a new major version.

### MetalBox

The following changes are only relevant for the [MetalBox](../concepts/metalbox.md) and the OSISM Manager running on it. They add no new functionality to an OSISM Manager that is used to deploy an OpenStack environment.

#### netbox-manager

- `uri` tasks can now set an optional `device` key to explicitly associate them with a device for `--filter-device` matching.
- `--filter-task` and `--filter-device` are now applied to `uri` and `debug` tasks as well, so filtered runs no longer execute `uri` tasks whose register dependencies were filtered out. Contributed by Timon Schnell ([@kingspeedy95](https://github.com/kingspeedy95)).

## 11.0.2

### DNS resolution on hosts with an outdated systemd

* On 11 October 2026 the DNS root zone switched to a new key signing key (KSK-2024, key tag 38696). systemd-resolved versions that only carry the old key (KSK-2017) in their built-in trust anchor fail every lookup with `missing-key` as long as DNSSEC validation is enabled. The `osism.commons.resolvconf` role enables validation by default (`resolvconf_dnssec: allow-downgrade`), unlike the Ubuntu default. `allow-downgrade` does not help here: it falls back only when the upstream server offers no DNSSEC at all, not when validation fails.
* **Action required:** install the fixed systemd packages on all hosts. They are 255.4-1ubuntu8.18 for Ubuntu 24.04 and 249.11-0ubuntu3.23 for Ubuntu 22.04, published in the security archives on 14 October 2026. Hosts that have them installed are not affected.
* This matters most for new hosts. The bootstrap configures resolvconf before it upgrades packages, so a host installed with an older systemd loses name resolution during the bootstrap and cannot fetch the fix itself. Examples are offline installations from the node image ISOs, or hosts installed from a package mirror that does not yet carry the fixed packages. Install the fixed packages on such hosts before the bootstrap.
* Only if the fixed packages cannot be installed, set `resolvconf_dnssec: false` in `environments/configuration.yml` as a workaround, and remove it again once they are. A host that has already lost name resolution recovers after either of the two, followed by `osism apply resolvconf`.

### Horizon now asks for a Keystone domain at login

`horizon_keystone_multidomain` is now set to `"yes"` by default. Horizon's login form gets a required Domain field (pre-filled from the browser's `login_domain` cookie after a first login), and identity administration (the Users, Groups, Roles and Credentials panels) now needs a domain-scoped admin token; the Domains panel gains a "Set Domain Context" action and a domain filter. This lets users of a non-default Keystone domain, such as an LDAP-backed domain or one run by a domain manager, log in with a password. OSISM already keeps Horizon sessions in the database, which domain-scoped tokens require. To keep the previous single-domain login, set:

```yaml title="environments/kolla/configuration.yml"
horizon_keystone_multidomain: "no"
```

### Cinder now clusters Ceph-backed cinder-volume for active/active HA

When `cinder-volume` runs on more than one host, `cinder_backend_ceph` is enabled, and no other Cinder backend is enabled, `cinder_cluster_name` is now derived automatically. Previously it stayed empty, so kolla-ansible ran one independent `cinder-volume` service per host: a volume belonged to whichever host created it, and while that host's service was down the volume could not be extended, snapshotted, attached or deleted. With clustering, every `cinder-volume` instance joins the same cluster and these operations continue if one host is down.

Existing volumes are adopted into the cluster the next time `cinder-volume` starts with a cluster name set, on `osism apply cinder` or `osism apply -a upgrade cinder`; each host adopts only its own volumes. A backend configured only through an overlay is invisible to this check. If such a backend does not support active/active, opt out:

```yaml title="environments/kolla/configuration.yml"
cinder_cluster_name: ""
```

### Ceph monitoring and defaults

* **Ceph mgr metrics are scraped automatically.** When OSISM deploys Ceph (the `ceph-mgr` group is non-empty) and Prometheus is enabled, Prometheus now scrapes the Ceph mgr's Prometheus module on every mgr host. If you already added a `prometheus.yml.d` overlay for this, remove it, or every Ceph metric series is scraped twice under two job names.
* **Gnocchi now points at OSISM's own Ceph pool.** `ceph_gnocchi_pool_name` is derived from the pool OSISM actually creates for Gnocchi (`metrics`) when it deploys Ceph, instead of upstream's `gnocchi`, a pool OSISM never creates and whose key Gnocchi could not access. If your configuration repository already sets `ceph_gnocchi_pool_name: "metrics"` by hand, nothing changes and the override can be dropped. External Ceph clusters are unaffected and keep the upstream default.

### Manager now trusts the host's CA bundle automatically

The manager's Ansible containers (osism-ansible and the other `ansible_services`) and `osismclient` already mount the host's CA bundle, so they trust a private CA installed via `certificates_ca`. Until now, Python's `requests` library ignored that mount and used its own bundled CAs, so a site with a private CA and internal TLS had to add `REQUESTS_CA_BUNDLE` to `manager_environment_extra` by hand. A new `manager_requests_ca_bundle` variable, defaulting to the mounted bundle path, is now rendered automatically. An existing `REQUESTS_CA_BUNDLE` set via `manager_environment_extra` still wins. To opt out:

```yaml title="environments/manager/configuration.yml"
manager_requests_ca_bundle: ""
```

### osism CLI

`osism openstack stress` no longer duplicates and restricts the options of the underlying `openstack-simple-stress` tool; it now passes arguments through unchanged, so options the wrapper did not know about (`--profile`, `--burnin`, `--burnin-duration`, `--no-network`, and future ones) work automatically. The wrapper also no longer forces `--interval 10`; the tool's own default of 2 seconds now applies, avoiding request failures caused by HAProxy closing idle keep-alive connections at the 10 second mark. Options the `osism` CLI consumes itself (`--debug`, `-h`/`--help`, `-v`, `-q`, `--version`, `--log-file`) must now follow a `--` separator, for example `osism openstack stress -- --help`.

### OpenStack services (2026.1)

* **Octavia:** the rendered `octavia.conf` no longer sets `bind_ip` in the `[health_manager]` section for every Octavia service, only for `octavia-health-manager`, the one service that reads it. Inventories where `octavia-api` runs on a host without the `o-hm0` interface used to fail configuration with `Interface 'o-hm0' not present on host`; a custom inventory placement added as a workaround for this is no longer needed. The change takes effect the next time Octavia is deployed, upgraded or reconfigured; services other than the health manager restart once.
* **MariaDB:** upstream's post-deploy check for unhealthy containers, which previously never matched anything, now works correctly. That surfaced a race on fresh deployments, where a node joining after bootstrap runs its healthcheck before the monitor user that check needs has been created, so it was reported unhealthy. MariaDB's healthcheck `start_period` is now 120 seconds, long enough to cover this on most deployments, though an unusually slow bootstrap can still trip it. The next `osism apply mariadb` or reconfigure restarts the Galera nodes one at a time to pick this up.
* **CloudKitty:** two new HAProxy timeout variables are available, `haproxy_cloudkitty_api_client_timeout` and `haproxy_cloudkitty_api_server_timeout`, both defaulting to one minute. They matter if you run CloudKitty, since its v1 API has no pagination and large requests can need longer than the default timeout.

### Notable changes

* NetBox's initial admin user and token are created reliably again on managers using ansible-core 2.19 (the current seed image). Before this fix, the user/token setup could silently render as a string instead of a mapping, so the operator user, its token, and the groups and permissions created after it were skipped, and `osism manage netbox` then failed with `403 Invalid token`. Contributed by Timon Schnell ([@kingspeedy95](https://github.com/kingspeedy95)).
* Homer, the manager's dashboard application, now runs the version the release actually pins (v26.4.2) instead of its role's own older default (v25.11.1); the release's pin had never been wired through before, so every manager ran an outdated Homer regardless of release. No breaking or configuration changes are flagged between these versions upstream.
* Nexus has been removed from OSISM: its role, playbook, inventory group and defaults are gone, and `osism apply nexus` no longer exists.
* The `loopback0` fallback for `console_interface`, `hosts_interface`, `management_interface` and `k3s_interface` is quoted correctly again. Leaving `internal_interface` unset used to fail with an undefined-variable error instead of falling back to `loopback0`.

## 11.0.1

OSISM 11.0.1 supersedes 11.0.0. OSISM 11.0.0 fails to deploy because of the image
tag problems fixed in this release, so use 11.0.1 for new installations.

### OpenStack services (2026.1)

* **Nova scheduler no longer drops consumers on every `osism apply nova`**: kolla-ansible's cell-cache refresh sends SIGHUP to `nova-scheduler` on every nova deploy or reconfigure, and nova's shutdown handler used to sleep for `manager_shutdown_timeout` (160s by default) before respawning. Every `scheduler` queue in the cloud was left without consumers for close to three minutes, during which `select_destinations` calls could time out. A carried patch now renders `manager_shutdown_timeout = 0` for `nova-scheduler` only; `nova-compute` and `nova-conductor` keep the default, so live migrations and other in-progress operations still wait for it. Override the value in the custom config file `nova/nova-scheduler.conf` if you need a different shutdown behavior for the scheduler.
* **RabbitMQ consumers now respect the configured prefetch count**: with `om_enable_rabbitmq_stream_fanout` set to `false` in OSISM's 2026.1 overlay, kolla-ansible only rendered `rabbit_qos_prefetch_count` inside the stream-fanout block, so `om_rpc_qos_prefetch_count` (50 by default) never reached any service configuration. Consumers ran with unlimited prefetch, letting a single consumer claim every ready message of a quorum queue instead of spreading load across workers. The prefetch count is now rendered unconditionally in every affected service template.
* **Several kolla images no longer request nonexistent tags**: on 11.0.0, ten images requested a tag that was never populated because the image's own release version never reached the variable the tag is read from. This is fixed for keystone's httpd frontend (and ironic's and the Let's Encrypt webserver's, if enabled), for `hacluster` and `hacluster-corosync`, for `ovsdpdk`, and for the Prometheus valkey and openstack-network exporters, both enabled by default in this release. No configuration change is required.
* **ProxySQL's Galera reader hostgroup now includes the backup writers**: `writer_is_also_reader` changed from `0` to `2`, so the standby Galera nodes are also members of the reader hostgroup; the active writer stays out of it. This does not change where queries go on a standard deployment: kolla's ProxySQL query rules send every service's traffic to the writer hostgroup, so all reads and writes still reach the single active writer. It only affects query routing if you add your own query rules that send reads to the reader hostgroup.

### osism-ansible now pins infrastructure service versions

`osism apply` stopped loading `group_vars/all/images.yml` in 2022, so adminer, dnsmasq, opentelemetry-collector, phpmyadmin, scaphandre and step-ca have been running at each role's own default tag since then. `versions.yml` now carries pinned tags for all of them, reaching the inventory through the osism-ansible image and the inventory reconciler:

* adminer 4.7 → 5.5.1 (fixes CVE-2026-25892, CVE-2021-29625 and GHSA-r4x9-5m63-3vxw, among others)
* dnsmasq 2.90 → 2.91 (memory-safety fixes)
* opentelemetry-collector 0.136.0 → 0.162.0
* phpmyadmin 5.2 → 5.2.3
* scaphandre 1.0.0 → 1.0.3
* step-ca 0.28.4 → 0.30.2 (fixes CVE-2025-44005, affecting ACME and SCEP provisioners, plus CVE-2025-66406, CVE-2026-30836 and CVE-2026-40097)

An operator override in the service's own `images.yml` (for example `environments/kolla/images.yml` for step-ca, `environments/monitoring/images.yml` for scaphandre) still takes precedence over these pins. The opentelemetry-collector role also now renders the OTLP gRPC exporter as `otlp_grpc` for collector versions 0.144.0 and later, matching the bumped tag and avoiding a deprecation warning.

## 11.0.0

### OpenStack services (2026.1)

OSISM 11.0.0 deploys OpenStack 2026.1.

- OpenStack 2026.1 renamed the `mariadb_backup` and `mariadb_recovery` playbooks to `mariadb-backup` and `mariadb-recovery`. `osism apply` still accepts the old names, but they are deprecated and will be removed in a later release; use `osism apply mariadb-backup` and `osism apply mariadb-recovery` in cron jobs and scripts.
- The node exporter and cAdvisor, which run on every host, are deployed by their own `prometheus-node-exporters` role from 2026.1 on, and `osism apply prometheus` no longer deploys them. Run `osism apply -a pull prometheus-node-exporters` and `osism apply prometheus-node-exporters` after the Prometheus step. See [Logging & Monitoring](../guides/deploy-guide/services/logging-monitoring.md).
- Keystone federation is served from its own httpd container (`keystone_httpd`) in 2026.1. OIDC federation with Horizon web SSO and the OpenStack CLI has been validated with OSISM 11.0.2, using Keycloak as the identity provider.
- MariaDB is reached through ProxySQL, which is the default MariaDB load balancer since 2025.2. With internal TLS enabled, as in a configuration generated by cfg-cookiecutter, `database_enable_tls_internal` resolves to `yes` and ProxySQL needs its own certificate and key, `environments/kolla/certificates/proxysql-cert.pem` and `proxysql-key.pem`, and the CA that issued them as `environments/kolla/certificates/proxysql-ca.pem`. Without `proxysql-ca.pem`, ProxySQL falls back to `environments/kolla/certificates/ca/root.crt`, which only reaches the container with `kolla_copy_ca_into_containers: "yes"`. Without them `osism apply loadbalancer` fails at `Copying over proxysql-cert.pem`. To keep the database connections unencrypted instead, set `database_enable_tls_internal: "no"` in `environments/kolla/configuration.yml`. See the [loadbalancer configuration](../guides/configuration-guide/loadbalancer.md).

### Ceph deployment with cephadm

The nutshell collection, used to set up a new Ceph cluster, now deploys it with cephadm instead of ceph-ansible from OSISM 11 onward. `osism apply` gained `--osism-version` and `--ceph-backend` options to control the selection explicitly.

New plays cover the full bootstrap: installing cephadm, bootstrapping the cluster on the monitor hosts, registering the remaining Ceph hosts, moving configuration overrides into the monitor config store, enabling the configured mgr modules, deploying MON, MGR and crash, creating OSDs from prepared LVM volumes, and deploying RGW and CephFS with their pools when enabled. The dashboard is configured on plain HTTP with standby handling. The OSD device preparation plays `configure-lvm-volumes` and `create-lvm-devices`, previously shipped only in the ceph-ansible image, now also live in osism-ansible, so they work regardless of backend; run them as `osism apply configure-lvm-volumes` and `osism apply create-lvm-devices` (no `ceph-` prefix, to avoid colliding with the existing ceph-ansible roles).

cephadm reaches the Ceph hosts with its own SSH key, `ceph_ssh_private_key` in `secrets.yml`, instead of the shared operator key. cfg-cookiecutter generates it for new configurations, together with `ceph_public_key` and `inventory/group_vars/ceph.yml`. It is authorized only on the Ceph hosts through a new group-scoped mechanism, `operator_additional_authorized_keys` (with an `operator_additional_authorized_keys_delete` counterpart), which can also authorize other keys on a specific host group without touching the deployment-wide `operator_authorized_keys` list.

The ceph-ansible image now refuses to run any `ceph-*` play, including the LVM preparation plays, against a cluster already managed by cephadm. It also refuses to run when the deployment's `ceph_version` does not match the Ceph release series the image was built for. Without this guard, ceph-ansible's legacy container names made these plays fail only after they had already changed things on the hosts. Override either check with `-e ceph_cephadm_guard=false`, or durably with `ceph_cephadm_guard: false` in `environments/ceph/configuration.yml`.

The kolla images now install the Ceph client from download.ceph.com (20.2.4) instead of the Ubuntu archives, so OpenStack services can connect to a Ceph cluster that mints `aes256k` cephx keys (Squid 19.2.6+ or Tentacle 20.2.4+); the Ubuntu and UCA client packages cannot read those keys yet, which broke the connection for every Ceph-consuming service.

Kernel Ceph clients need `aes256k` support as well, which according to the upstream Ceph advisory is available from Linux 7.0. This affects tenants mounting CephFS shares with the kernel client through Manila's native CephFS backend, and kernel RBD mappings. Manila's CephFS-via-NFS backend and all librbd/librados consumers (Nova, Cinder, Glance) are not affected.

`osism validate ceph-rgws` now tests S3 at the address the gateway actually listens on instead of the inventory hostname, which is what cephadm's routed topology requires, since there the gateway binds only to the Ceph public network address. The `ceph-mons`, `-mgrs`, `-osds` and `-rgws` validators now fail the play when a validation fails, so `osism validate` reports the failure instead of exiting successfully regardless of the result.

### Configuration repository from an earlier deployment

A new OSISM 11 deployment can start from a configuration repository taken over from an OSISM 10 or older deployment instead of one generated by cfg-cookiecutter. Such a repository lacks settings that OSISM 11 requires. They are listed under [Configuration repository](../guides/upgrade-guide/index.md#configuration-repository) in the upgrade guide, together with the differences for a new deployment.

### Image tags of OSISM services follow the release

The services that osism-ansible deploys itself are now deployed at the tags the
release pins. In OSISM 10, `osism apply` deployed them at the tag of the role's
default. Compared with OSISM 10, seven tags change:

| Service                                  | OSISM 10     | OSISM 11      |
|:-----------------------------------------|:-------------|:--------------|
| Adminer                                  | 4.7          | 5.5.1         |
| dnsmasq                                  | 2.90         | 2.91          |
| OpenTelemetry Collector                  | 0.136.0      | 0.161.0       |
| phpMyAdmin                               | 5.2          | 5.2.3         |
| Scaphandre                               | 1.0.0        | 1.0.3         |
| step-ca                                  | 0.28.4       | 0.30.2        |
| NetBox Redis (`osism apply netbox` only) | 7.4.6-alpine | 7.4.10-alpine |

cgit, dnsdist, gNMIc, NetBox, pgautoupgrade, PostgreSQL, Squid, Substation,
Tempest and wazuh-proxy keep their tags. Homer and Nexus keep their role
defaults. To deploy another tag, set it as described in
[Image tags of OSISM services](../guides/configuration-guide/openstack/index.md#image-tags-of-osism-services).

On the `latest` track the change arrives with the next `osism/osism-ansible:latest`
image. An air-gapped registry needs the new tags before the services are applied
again. step-ca holds the PKI of the internal TLS in `/opt/stepca`, so back up that
directory before applying it.

The unused `/ansible/group_vars/all/images.yml` file and the
`/interface/osism-ansible/` directory are no longer part of the
`osism/osism-ansible` image.

### openstack-image-manager

- `--verify-checksum` checks a downloaded image's bytes against its published checksum before anything is created in Glance, including for rolling `latest` versions and `file:` imports, which were previously imported unchecked. It recognizes bare MD5/SHA1/SHA512 digests as well as `algo:hex` ones. Without the flag, an import that cannot be checked is only logged as a warning, as before.
- `min_disk` is now optional in image definitions. The manager raises it to the image's virtual disk size, rounded up to whole GiB, after import, instead of only the size of the downloaded file; an undersized value in a definition is corrected the same way. Previously an undersized `min_disk` advertised a disk size Nova then refused to boot a volume of.
- Image definitions are now re-applied to every existing image on each sync, not only at import. A manual change to a managed image's tags, status or visibility is reverted on the next run; `--dry-run` still only reports what would change.
- New opt-in `--retire-expired` option stops importing or updating, and retires, images whose definition's `provided_until` date has passed, following the existing `uuid_validity`, `--hide` and `--use-os-hidden` retention settings. Without the flag, an expired definition is still imported, with a warning that `--retire-expired` would retire it.
- New Ubuntu Core 26 image definition, booting via UEFI.
- AlmaLinux image definitions now set `os_distro` to `almalinux` instead of `centos`, to satisfy the SCS-0102-V2 uniqueness requirement. Update any filter or script that still matches AlmaLinux images on `os_distro: centos`.
- A superseded multi-version generic image is now demoted to `oldgeneric` in a single Glance update, instead of up to three separate requests that could leave it half-retired if one failed in between.
- The manager tolerates a managed image missing `image_description` or `internal_version` properties instead of failing with a `KeyError`, and aborts image sharing with an error message when the target domain does not exist instead of raising an `AttributeError`.

### Notable changes

- **Image registries**: ten registry defaults for OSISM-built images (Ceph, cephclient, the Ansible images run by the manager such as osism-ansible and kolla-ansible, dnsmasq, netbox, cgit, dnsdist, homer, nexus, openstackclient) now point at `registry.osism.tech` instead of `quay.io`, which OSISM stopped publishing to in February 2025. A deployment that never overrode these registries could not pull Tentacle's Ceph images at all, and got stale images of everything else.
- **SSH reliability**: `ssh_args` now includes server-alive probes, so a session whose transport died silently, for example when a host's own package upgrade restarts `systemd-networkd` mid-play, is dropped after five minutes instead of waiting on the kernel's two-hour TCP keepalive and wedging the play.
- **HAProxy log rotation**: the kolla `cron` container is now deployed to every host that runs fluentd, not only to hosts in the `compute`, `control`, `monitoring`, `network` and `storage` groups. Dedicated loadbalancer nodes and managers outside the `monitoring` group received HAProxy's syslog output but had nothing to rotate it, so the log grew until the disk filled. HAProxy's logs are also rotated by renaming them instead of copying and truncating them: `copytruncate` needs free space equal to the size of the log, so a log that had outgrown its rotation interval filled the disk on every rotation attempt.
- **step-ca**: a deployment with a separate manager failed to bring up stepca at all, because its health check resolved the CA's own DNS name to the unreachable internal VIP instead of to itself; it now resolves to itself while still verifying TLS against the CA's real certificate. Separately, the SSH CA was never actually initialized by this role, on any deployment, because the init flag was rendered as a Python boolean instead of the string the entrypoint checks for. This is now fixed.
