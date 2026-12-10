---
sidebar_label: Roadmap
sidebar_position: 11
---

# Roadmap

*Last updated: December 2026*

This page describes the work planned for the OSISM framework. It is updated
regularly as plans change and work is completed.

:::note

The roadmap reflects current planning, not a commitment. Scope and dates can
change. Items that are not finished in time for a release move to a later
one.

:::

## 2027

The central milestone in 2027 is the OSISM 12 release, which follows the
[release cadence](./release-cadence.md) and is built on the OpenStack 2027.1
SLURP release.

### OSISM 12

The release of OSISM 12 is planned for **the end of June 2027**. The
following work is planned for it.

#### OpenStack

* **OpenStack 2027.1**

  OSISM 12 is based on OpenStack 2027.1, the next SLURP release after 2026.1.
  Following the [SLURP-only policy](./release-cadence.md), it is the only
  OpenStack release of OSISM 12.

* **Upgrade from OSISM 11**

  Running OSISM 11 environments with OpenStack 2026.1 can be upgraded to
  OSISM 12. Because both OpenStack releases are SLURP releases, the upgrade
  skips the non-SLURP release 2026.2 in between, so operators only need to
  upgrade once a year.

* **Manila in the test pipelines**

  Add [Manila](../guides/configuration-guide/openstack/manila.md), the
  OpenStack Shared File Systems service, to the OSISM test pipelines. OSISM
  can already deploy Manila, but it is not sufficiently tested today. Once it
  is part of the pipelines, it is checked with every release, like the other
  OpenStack services.

#### MetalBox

* **Credential rotation for Ansible Vault secrets**

  Add a way to rotate the credentials that the [MetalBox](./metalbox.md) keeps
  in files encrypted with Ansible Vault. Today, changing them is a manual
  task. With a rotation, they can be changed regularly, or right away after a
  suspected leak.

#### Lifecycle automation

Routine operational tasks that operators carry out by hand today become
automated and repeatable processes. This reduces the effort of running a
cloud pod and the risk of mistakes during maintenance.

* **Automated rollout of minor release upgrades**

  Automate the rollout of OSISM minor releases, which bring bug fixes and
  security updates and are still rolled out in a sequence of manual steps
  today. Operators can then apply minor releases faster and in a consistent
  way.

* **Automated credential rotation for OpenStack services**

  Let operators rotate the credentials that OpenStack services use to access
  RabbitMQ, MariaDB and Valkey in an automated way with the OSISM CLI. This
  makes it easier to follow rotation policies, for example from security
  audits.

* **Coordinated maintenance and reboots of nodes**

  Streamline the maintenance and reboots of compute and controller nodes, for
  example after kernel updates, which is a sequence of manual steps today.
  Before a compute node goes down, its instances are live-migrated to other
  nodes; before a controller node goes down, service requests are rebalanced
  to the remaining controller nodes.

* **Automated evacuation and recovery from failed nodes**

  Detect failed compute nodes and evacuate and recover their instances on
  healthy nodes automatically. Today, the instances on a failed node are
  unavailable until an operator evacuates them by hand.

* **Scheduled Cinder volume backups**

  Create backups of Cinder volumes on a schedule, so regular backups no longer
  depend on users or operators starting them by hand.

* **MariaDB backup and restore automation**

  Extend the existing automation for the MariaDB backup and restore process,
  including the test coverage in the OSISM testing pipelines. The goal is to
  add the option for an automated upload and verification of backups, as
  well as download and restore mechanisms via the OSISM CLI.

#### Metering and monitoring

Extend the metering capabilities of a cloud pod, so operators get better data
on how the cloud is used, both for billing and for operating the cloud.

* **Tally**

  Stabilize a first version of [Tally](https://github.com/B42Labs/tally),
  which is currently under development, and ship it with OSISM 12 as an
  optional component. Tally collects usage data from OpenStack, meters it in
  neutral units such as minutes, counts and sizes, and rates it with a
  versioned pricing model. Billing systems, cost dashboards or chargeback
  workflows can use the resulting statements, so operators no longer need
  their own solution to bill the usage of their cloud.

* **Grafana dashboards for Ceilometer**

  Ship example Grafana dashboards with useful metrics from
  [Ceilometer](../guides/configuration-guide/openstack/ceilometer.md), whose
  metrics Prometheus already collects. They give operators a starting point
  for their own dashboards.

* **Runtime validation**

  Add more checks to the OSISM tooling that verify that an environment is
  fully functional after an upgrade or a change has been applied, so problems
  are found right away and not by the users of the cloud.

#### Operating system and dependencies

* **Ubuntu 26.04**

  Support Ubuntu 26.04 LTS, including the upgrade of existing nodes from
  Ubuntu 24.04. This keeps OSISM on a current LTS release with long security
  support.

* **Debian for evaluation**

  Add Debian support for evaluation, meant for testing and gathering
  experience, not for production use.

* **Updated dependencies**

  Update Docker, Ansible, Python, NetBox and FRR to current versions, to stay
  within the support windows of these projects and to make use of their bug
  fixes and new features.

#### Hardening

* **CIS hardening**

  Support hardening the nodes of a cloud pod according to the benchmarks of
  the Center for Internet Security (CIS). This helps operators meet security
  requirements and pass audits.

* **Signed artifacts**

  Make better use of the signatures of the artifacts that OSISM deploys, and
  build interfaces that make it easier for operators to check these
  signatures.

#### Certification

* **SCS-compatible IaaS certification**

  Automate collecting the data needed for the [SCS-compatible
  IaaS](https://docs.scs.community/standards/) certification of a cloud pod,
  and cleaning up the resources created for it afterwards. This makes it
  easier for operators to get their cloud certified and to keep the
  certification up to date.

### Beyond OSISM 12

The following work is planned for 2027 but not tied to a release.

#### Documentation

* **SBOM and supply chain transparency**

  Document the software bill of materials (SBOM) of the OSISM framework and
  how its artifacts are built, so operators can see what a cloud pod is made
  of and where its parts come from.

* **Hardening concept for cloud pods**

  Write a concept that describes how to harden a cloud pod as a whole,
  building on the hardening work for OSISM 12.

#### AI support

* **OSISM API**

  Build an API that gives access to the functions of OSISM, so they can be
  used by other tools and not only through the OSISM CLI.

* **OSISM MCP server**

  Build a Model Context Protocol (MCP) server on top of the OSISM API. It
  allows AI assistants to work with an OSISM environment, for example to
  answer questions about its state or to help with operational tasks.

#### Testing

* **Virtual MetalBox testbed**

  Extend the OSISM Testbed to include functional testing for the MetalBox
  and its components.

* **Revise hardware testbed**

  Revise the hardware testbed to provide better test coverage for the
  installation and lifecycle management in environments with strict network
  segmentation as well as air-gapped scenarios.
