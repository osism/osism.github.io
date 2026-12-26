---
sidebar_label: Upgrade Guide
sidebar_position: 20
---

# Upgrade Guide

This guide describes how to upgrade a cluster deployed with OSISM to a newer OSISM
release. It covers updates within a major release, for example from 11.0.2 to 11.0.3,
as well as upgrades to a new major release, for example from OSISM 10 to OSISM 11.

The guide is meant to be read sequentially. Its chapters build on each other and are
worked through in the order of the sidebar, starting with the [Manager](./manager.mdx)
and ending with [OpenStack](./openstack.md). Skip the chapters of services that are not
deployed in the cluster. The [MetalBox](./metalbox/index.md) chapter is independent of
this order and only applies to environments with a MetalBox.

Before you start, read the [release notes](../../release-notes/index.md) of the target
release. For an upgrade to a new major release, also read the section for that release
below, such as [Upgrading to OSISM 11](#upgrading-to-osism-11), before the Manager
chapter.

Where a role supports it, the examples pull the new images first and run the upgrade
second. The pull is optional, but it shortens the upgrade action and with it the time a
service is restarted.

## Upgrading to OSISM 11

This section collects what is specific to an upgrade from OSISM 10.3.0 to OSISM 11. The
upgrade itself follows the chapters of this guide, starting with the [Manager](./manager.mdx).
It moves OpenStack from 2025.1 to 2026.1, skipping 2025.2, and it does not move Ceph to
another release.

<!-- Check this section with every OSISM 11 release and update the release named below. -->
This section was last checked against OSISM 11.2.0.

### Before you start

#### Configuration repository

The upgrade keeps the configuration repository of the OSISM 10 deployment. Make these
changes in it before, or together with, the change of the OSISM version in step 1 of the
[Manager](./manager.mdx) chapter:

1. Set `ceph_version` in `environments/configuration.yml` to the Ceph release the cluster
   runs, `reef` for a cluster deployed with OSISM 10. Remove it from
   `environments/manager/configuration.yml` if it is set there. The osism-ansible image
   carries the Ceph image versions of every Ceph release it supports and selects them with
   `ceph_version`; until OSISM 10 the ceph-ansible image defined it. Without it,
   `osism apply cephclient` fails on an undefined variable. The ceph-ansible image of OSISM 11
   deploys Reef only and refuses to run with any other `ceph_version`.

2. Add `valkey_master_password` to `environments/kolla/secrets.yml`, set to the value of
   `redis_master_password`. Valkey replaces Redis from OpenStack 2025.2 on; the
   [Infrastructure](./infrastructure.md) chapter explains why the value must be the same.

3. If internal TLS is enabled, add the ProxySQL certificate and key as
   `environments/kolla/certificates/proxysql-cert.pem` and `proxysql-key.pem`, and the CA that
   issued them as `proxysql-ca.pem` next to them. From OpenStack 2025.2 on, MariaDB is reached
   through ProxySQL instead of HAProxy, and without these files `osism apply loadbalancer` fails
   at `Copying over proxysql-cert.pem`. To keep the database connections unencrypted instead,
   set `database_enable_tls_internal: "no"` in `environments/kolla/configuration.yml`.

4. If `environments/kolla/configuration.yml` sets the Kolla namespace literally, as in
   `docker_namespace: kolla/release/2025.1` from the OSISM 10 release notes, change it to follow
   the OpenStack release. A namespace that names another OpenStack release fails every Kolla
   image pull.

    ```yaml title="environments/kolla/configuration.yml"
    docker_namespace: "kolla/release/{{ openstack_version }}"
    ```

5. Remove overrides from `environments/kolla/images.yml` that pin images of OSISM 10, for
   example a fix taken early from the rolling tags. They would deploy the old images on
   OpenStack 2026.1.

6. FRR announces the addresses of `loopback0` as the host's own by default; OSISM 10 used
   `dummy0`. If a host carries these addresses on `dummy0` and neither `frr_loopback_interface`
   nor `frr_dummy_interface` is set, set `frr_loopback_interface` or rename the interface to
   `loopback0`. Otherwise the next `osism apply frr`, for example when a node is added, fails on
   that host before it changes anything.

    ```yaml title="environments/configuration.yml"
    frr_loopback_interface: dummy0
    ```

7. Remove custom Apache configuration for the OpenStack API services, such as
   `environments/kolla/files/overlays/keystone/wsgi-keystone.conf`. From OpenStack 2026.1 on,
   all API services run under uWSGI instead of Apache, and these files are no longer used.

8. For every cloud profile in `environments/openstack/clouds.yml` that logs in with a password,
   set the password as `os_password_<cloud>` in `environments/openstack/secrets.yml` (encrypted
   with Ansible Vault), with hyphens in the profile name replaced by underscores. Configuration
   repositories generated before June 2026 lack these entries. The `osism` CLI and the `openstack`
   command on the manager take the passwords from there. A plain-text `secure.yml` is still read
   for profiles without such an entry, but a vault-encrypted one is ignored.

    ```yaml title="environments/openstack/secrets.yml"
    os_password_admin: VALUE_OF_keystone_admin_password
    os_password_admin_system: VALUE_OF_keystone_admin_password
    os_password_octavia: VALUE_OF_octavia_keystone_password
    ```

9. If the cluster has RGW and will be
   [migrated to cephadm](../migration-guide/cephadm/index.md) after the upgrade, set
   `radosgw_address` in the host vars of every RGW node. cephadm does not support
   `radosgw_interface`, which OSISM sets by default for ceph-ansible. See
   [The RGW addresses](../migration-guide/cephadm/index.md#the-rgw-addresses) in the migration
   guide.

A new OSISM 11 deployment can also start from a configuration repository of OSISM 10 instead
of one generated by cfg-cookiecutter. It needs the same changes, with these differences:

* `ceph_version: tentacle`, because a new cluster is deployed with cephadm.
* `valkey_master_password` can be any new random value.
* The cephadm SSH key: `ceph_ssh_private_key` in `environments/secrets.yml` (encrypted with
  Ansible Vault), `ceph_public_key` in `environments/configuration.yml`, and
  `inventory/group_vars/ceph.yml`, which authorizes the public key on the Ceph hosts through
  `operator_additional_authorized_keys`.
* `enable_ceph_rgw: true` in `environments/ceph/configuration.yml` when RGW is wanted, in
  addition to `environments/kolla/configuration.yml`. The cephadm RGW and pool plays read it
  from the ceph environment, and without it RGW is not deployed while Keystone still gets the
  object-store endpoints. Every RGW host also needs `radosgw_address` in its host vars;
  `radosgw_interface` is not supported with cephadm.
* No `rgw keystone api version` in `ceph_conf_overrides` in
  `environments/ceph/configuration.yml`. Tentacle removed the option together with Keystone
  v2.0 support, and setting it fails the cephadm configuration step.

#### Scripts and playbooks

* Replace `osism apply mariadb_backup` and `osism apply mariadb_recovery` in cron jobs and
  scripts with `osism apply mariadb-backup` and `osism apply mariadb-recovery`. The old names
  still work, but they are deprecated and will be removed in a later release.
* Adjust the file arguments of `openstack` calls in scripts that run on the manager. The command
  now runs in the `osismclient` container, where relative paths and `/configuration` no longer
  lead to `environments/openstack`. Use the full path instead, for instance
  `--file /opt/configuration/environments/openstack/image.raw`.
* Custom playbooks in the configuration repository run with ansible-core 2.20 and
  `community.general` 14 after the upgrade, coming from ansible-core 2.18.

### During the upgrade

* **MariaDB moves behind ProxySQL.** The upgrade of the loadbalancer replaces the MariaDB
  frontend of HAProxy with ProxySQL and creates the `monitor` user that ProxySQL needs in the
  database. No step of its own is needed beyond the certificate in
  [Configuration repository](#configuration-repository).

* **Horizon is unavailable for a few minutes**, from the upgrade of the loadbalancer until
  Horizon's own upgrade right after the key-value store
  ([Infrastructure](./infrastructure.md), step 5). OpenStack 2026.1 serves Horizon through
  uWSGI on port 8080, and the upgraded loadbalancer already sends requests there.

* **Cinder volumes are adopted into a cluster.** If `cinder-volume` runs on more than one host
  and Ceph is the only Cinder backend, `osism apply -a upgrade cinder` joins all of them to one
  cluster, so that volume operations continue while one host is down, and each host moves its
  existing volumes into it. A backend configured only through an overlay is not seen by this
  check. If such a backend does not support active/active, opt out:

    ```yaml title="environments/kolla/configuration.yml"
    cinder_cluster_name: ""
    ```

### Changed defaults

Review these before the upgrade, and opt out where the previous behaviour is needed:

* Horizon asks for a Keystone domain at login, so that users of a domain other than the
  default one can log in with a password. Identity administration in Horizon then needs a
  domain-scoped token. To keep the single-domain login:

    ```yaml title="environments/kolla/configuration.yml"
    horizon_keystone_multidomain: "no"
    ```

* When OSISM deploys Ceph and Prometheus is enabled, Prometheus scrapes the Prometheus module
  of the Ceph mgr on every mgr host. Remove a `prometheus.yml.d` overlay you added for this, or
  every Ceph series is scraped twice.

* When Ceilometer and Prometheus are both enabled, the Ceilometer polling agents serve their
  samples to Prometheus on port 9181 (`enable_ceilometer_prometheus_exporter`,
  `ceilometer_prometheus_exporter_port`). A host that runs both the central and the compute
  agent needs different ports for them: set `ceilometer_central_prometheus_exporter_port` or
  `ceilometer_compute_prometheus_exporter_port` for that host, or the deploy fails on it. The
  agents also poll more meters by default, including those billing needs; adjust them with
  `ceilometer_polling_meters_compute`, `ceilometer_polling_meters_central` and
  `ceilometer_polling_meters_extra`.

* The images built by OSISM outside Kolla, such as Ceph, cephclient and the manager's Ansible
  images, are pulled from `registry.osism.tech`. Remove registry overrides that still point to
  `quay.io`, where OSISM no longer publishes them.

* The release pins the image versions of adminer, dnsmasq, opentelemetry-collector,
  phpmyadmin, scaphandre and step-ca; OSISM 10 ran the default version of each role, so these
  services move to newer versions. An override in the service's `images.yml`, for example
  `environments/kolla/images.yml` for step-ca, still takes precedence. Remove those you no
  longer need.

* The manager's Ansible containers make Python's `requests` library trust the host's CA bundle
  (`manager_requests_ca_bundle`). A `REQUESTS_CA_BUNDLE` added to `manager_environment_extra`
  for a private CA is no longer needed.

* rsyslog no longer forwards the auth and authpriv logs, such as those of sshd and sudo, to
  OpenSearch, because they can contain secrets. They stay in the log files of the host, and an
  additional log server (`rsyslog_additional_host`) still receives them. To keep sending them to
  OpenSearch:

    ```yaml title="environments/configuration.yml"
    rsyslog_fluentd_forward_auth: true
    ```

* Nexus has been removed from OSISM; `osism apply nexus` no longer exists.

### After the upgrade

1. Clear the OpenSearch settings that OpenSearch 3 archived on its first start. The upgrade
   from OSISM 10 moves OpenSearch from 2 to 3, and the archived settings make every later
   change of the cluster settings fail with HTTP 400, including `Disable shard allocation`
   in every later `osism apply -a upgrade opensearch`:

    ```bash
    curl -X PUT https://api-int.testbed.osism.xyz:9200/_cluster/settings \
      -H 'Content-Type: application/json' \
      -d '{"persistent": {"archived.*": null}}'
    ```

2. Ceph stays on its release. A cluster managed by ceph-ansible stays on Reef: the ceph-ansible
   image of OSISM 11 deploys Reef only, and `ceph-rolling_update` updates within Reef. To move to
   Tentacle, [migrate the cluster to cephadm](../migration-guide/cephadm/index.md), which also
   adds the cephadm SSH key, then follow
   [Ceph managed by cephadm](./ceph/index.md#ceph-managed-by-cephadm), and rotate the cephx keys
   ([Ceph key rotation](../../release-notes/osism-11.md#ceph-key-rotation)). Kernel Ceph clients,
   such as CephFS shares mounted with the kernel client and kernel RBD mappings, need Linux 7.0
   or later for the new key type.
