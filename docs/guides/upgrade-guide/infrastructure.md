---
sidebar_label: Infrastructure
sidebar_position: 30
---

# Infrastructure

1. Kubernetes

   This is only necessary if the internal Kubernetes cluster has also been deployed.
   This can be checked by executing `kubectl get nodes` on the manager node.

   ```bash
   osism apply k3s-upgrade
   ```

2. Cron, Fluentd & Kolla Toolbox

   The common role of Kolla is used to manage the services `cron`, `fluentd`
   and `kolla-toolbox`.

   It is important to do this upgrade before any other upgrades in the Kolla
   environment, as parts of the other upgrades depend on the `kolla-toolbox`
   service.

   ```bash
   osism apply -a pull common
   osism apply -a upgrade common
   ```

3. Loadbalancer

   ```bash
   osism apply -a pull loadbalancer
   osism apply -a upgrade loadbalancer
   ```

4. Key-value store: Valkey or Redis

   Which service to upgrade depends on the OSISM release you are upgrading **to**,
   not the one you are coming from. OSISM 11 and later run Valkey; OSISM 10 and
   earlier run Redis. OSISM enables the matching service automatically, so only
   the role name in the command differs.

   :::warning Add the Valkey secret before upgrading to OSISM 11

   The Valkey role requires `valkey_master_password`, which a configuration
   repository created before the switch does not have:
   `environments/kolla/secrets.yml` is generated once, when the repository is
   created, and no later upgrade adds keys to an existing one. Without it the
   upgrade below fails part-way through with
   `AnsibleUndefinedVariable: 'valkey_master_password' is undefined`.

   Add `valkey_master_password` to `environments/kolla/secrets.yml` in the
   configuration repository, set to the same value as `redis_master_password`.
   Copy the value, do not reference the variable. Commit the change
   and sync the configuration on the manager node with `osism apply
   configuration`. Then run the Valkey upgrade below.

   :::

   :::warning Check that Redis runs on every node before upgrading to OSISM 11

   The Valkey upgrade decides on each node by itself whether to migrate: it
   migrates only where the `redis` container is running. On a node where
   `redis` is stopped but `redis_sentinel` still runs, it skips the migration
   and starts Valkey on the default ports, where `redis_sentinel` still holds
   port 26379. The upgrade then fails with
   `The following valkey containers are missing or not running: valkey_sentinel`.

   Before the upgrade, check on every control node that both containers are up:

   ```bash
   docker ps -a --filter name=redis --format '{{.Names}} {{.Status}}'
   ```

   If `redis` is not running, find the cause in
   `/var/log/kolla/redis/redis.log`, fix it (for a broken append-only file, see
   [Redis/Valkey: "Bad file format reading the append only file..."](../troubleshooting-guide/openstack.mdx#redisvalkey-bad-file-format-reading-the-append-only-file)),
   and start it with
   `sudo systemctl start kolla-redis-container.service`. Run the check again
   and continue only when both containers are up on every node. If the upgrade has
   already failed this way, see
   [Valkey upgrade: `valkey_sentinel` does not start](../troubleshooting-guide/openstack.mdx#valkey-upgrade-valkey_sentinel-does-not-start).

   :::

   When upgrading to OSISM 11 or later:

   ```bash
   osism apply -a pull valkey
   osism apply -a upgrade valkey
   ```

   Coming from a Redis deployment, these are the only commands to run for this
   step — do not upgrade `redis` first. The Valkey upgrade detects the running
   Redis instance, starts Valkey alongside it, replicates the data across, fails
   over to Valkey, and then removes the Redis containers and their data volume.

   :::note

   While Valkey takes over from Redis, the key-value store is unreachable for a
   short time. Services that take locks there, such as Cinder, fail requests that
   need a lock in that moment. A volume deleted then can stay in status
   `deleting`. After the upgrade, remove such a volume as described in
   [Cinder volume stuck in `deleting`](../troubleshooting-guide/openstack.mdx#cinder-volume-stuck-in-deleting).

   :::

   When upgrading to OSISM 10 or earlier, both releases run Redis and nothing
   migrates:

   ```bash
   osism apply -a pull redis
   osism apply -a upgrade redis
   ```

5. Horizon

   ```bash
   osism apply -a pull horizon
   osism apply -a upgrade horizon
   ```

   Horizon is upgraded right after the key-value store, which holds its sessions, and not
   with the other OpenStack services. From OpenStack 2026.1 on, Horizon runs under uWSGI on
   port 8080 instead of Apache on port 80, and the upgraded loadbalancer already sends
   requests to the new port. Until Horizon itself is upgraded, it answers with
   `503 Service Unavailable`. The upgraded Horizon works with the OpenStack services that
   are not upgraded yet.

   If Horizon answers with `Something went wrong!` afterwards, check its log for an `OfflineGenerationError`.
   That error and its solution are documented in the
   [OpenStack Troubleshooting Guide](../troubleshooting-guide/openstack.mdx).

6. Memcached

   ```bash
   osism apply -a pull memcached
   osism apply -a upgrade memcached
   ```

7. RabbitMQ

   ```bash
   osism apply -a pull rabbitmq
   osism apply -a upgrade rabbitmq
   ```

8. MariaDB

   ```bash
   osism apply -a pull mariadb
   osism apply -a upgrade mariadb
   ```
