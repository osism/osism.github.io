---
sidebar_label: Security
sidebar_position: 50
---

# Security

This section contains security advisories and notes for OSISM and related components such as OpenStack.

We follow a need-to-know principle when handling security issues. Details about
vulnerabilities are not disclosed publicly until a fix or workaround is available.
This also applies to security information we receive from upstream projects through
their dedicated channels, such as embargoed vulnerability reports or pre-disclosure
notifications.

When a security issue becomes known, affected partners are informed in a timely manner
through direct communication channels. They receive a description of the issue that is
as detailed as necessary, an assessment of its severity and impact, and specific
instructions for action such as applying patches, updating configurations, or
implementing workarounds. When necessary, prepared container images with the relevant
fixes are provided to enable a swift rollout.

All partners are bound by a non-disclosure agreement (NDA) to ensure the confidential
handling of security-related information.

## OpenStack Security Advisories (OSSA)

| Advisory                          | Description                                           | Component                    |
|:----------------------------------|:------------------------------------------------------|:-----------------------------|
| [OSSA-2026-001](ossa-2026-001.md) | Privilege Escalation via Identity Headers in OAuth2   | OpenStack keystonemiddleware |
| [OSSA-2026-002](ossa-2026-002.md) | Nova calls qemu-img without format restrictions       | OpenStack Nova               |
| [OSSA-2026-005](ossa-2026-005.md) | Restricted app credentials can create EC2 credentials | OpenStack Keystone           |
| [OSSA-2026-015](ossa-2026-015.md) | Credential delegation and authorization bypass issues | OpenStack Keystone           |
| [OSSA-2026-022](ossa-2026-022.md) | Scheduler hint injection bypasses Placement claims    | OpenStack Nova               |
| [OSSA-2026-032](ossa-2026-032.md) | Cross-project subnet mutation via subnetpool onboard  | OpenStack Neutron            |
| [OSSA-2026-034](ossa-2026-034.md) | Cross-tenant DNS zone overlap and mDNS DoS            | OpenStack Designate          |
| [OSSA-2026-037](ossa-2026-037.md) | Inconsistent scope enforcement for delegated tokens   | OpenStack Keystone           |
| [OSSA-2026-038](ossa-2026-038.md) | Multiple SSRF vulnerabilities in Glance               | OpenStack Glance             |
| [OSSA-2026-039](ossa-2026-039.md) | HAProxy configuration injection leading to RCE        | OpenStack Octavia            |
| [OSSA-2026-045](ossa-2026-045.md) | Cross-project information disclosure in Messages API  | OpenStack Cinder             |
| [OSSA-2026-050](ossa-2026-050.md) | Access rules bypass via X-Service-Token               | OpenStack keystonemiddleware |
| [OSSA-2026-052](ossa-2026-052.md) | ReDoS in access rules processing                      | OpenStack keystonemiddleware |
| [OSSA-2026-061](ossa-2026-061.md) | Image owner can be changed by non-admin users         | OpenStack Glance             |
