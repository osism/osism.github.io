# Style and content rules for OSISM security advisories

Distilled from the advisories in `docs/appendix/security/`. When in doubt, imitate the two
exemplar advisories named in dossier section 10; they are the canonical examples.

## File and page

- File: `docs/appendix/security/ossa-YYYY-NNN.md` (lower case). Front matter only contains
  `sidebar_label: OSSA-YYYY-NNN`.
- H1: `# OSSA-YYYY-NNN: <Title>`. Use the OSSA title; reword only to make it more specific
  (for example add the mechanism: "… via pool scheduling").
- Write statements that stay true without maintenance. Published advisories are rarely updated, so
  do not write that something is "not available", "not merged", "not released" or "not shipped"
  **yet**, and do not announce upcoming versions or images. State what happened (fix merged on a
  branch, fixed in a released version, patch carried by OSISM with the PR) and link the review or
  the release notes, which show the current state.
- Wrap prose at about 100 characters. Tables are formatted with `markdown-table-formatter`
  (left-aligned columns, `|:---|`). Admonitions use Docusaurus syntax (`:::warning`, `:::info`).
- Links to other docs are relative (`../../release-notes/`). External links are absolute.
- Language: English, precise, no marketing. Write for an operator who runs OSISM and needs to
  decide within minutes whether to act.

## Property table (first table under the H1)

| Property         | Rule                                                                                                                                                                                                                                                                        |
|:-----------------|:----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Date             | The `date` of the OSSA document (not the day the page is written). With errata: `2026-01-15 (Errata: 2026-01-16)` — `date` stays the original publication date, the errata date is the leading date of the newest `errata_history` entry (dossier section 2, newest first). |
| CVE              | Linked ids `[CVE-…](https://www.cve.org/CVERecord?id=CVE-…)`, comma separated. Four or more ids: plain ids in the cell, links only in References. Not assigned yet: `CVE pending (requested from MITRE)`.                                                                   |
| Severity         | CVSS base severity from the CVE record when it contains one (`High`, `Medium`, …). Otherwise OSISM's assessment; then the Summary must contain the sentence below. A qualifier is allowed: `High (multi-pool deployments only)`.                                            |
| Affected Project | Project name without "OpenStack": `Keystone`, `Nova`, `Neutron`, `Designate`, `keystonemiddleware`. Several projects: comma separated, in the order of the OSSA (see "Advisories covering several projects").                                                               |
| Reporter         | `Name (Affiliation)`, comma separated, in the order of the OSSA.                                                                                                                                                                                                            |

Standard sentence when no CVSS exists (put it in the Summary):

> Upstream has not published a CVSS score for this issue. The severity rating above is OSISM's
> assessment: …

## Section order (mandatory, same headings)

1. `## Summary`
2. `## Affected Versions`
3. `## Impact on OSISM` with `### How to Check if You Are Affected` and `####` sub-steps
4. `## Vulnerability Details` (`### CVE-… — Title` subsections when there are several CVEs;
   `### Prerequisite Changes` when the fix consists of several dependent patches)
5. `## Remediation` with `### For OSISM Releases` and `### Mitigation`
6. `## References`

## Summary

- One to three paragraphs: what is wrong, where (API/endpoint/service), who can exploit it
  (role, prerequisites), what the attacker gains.
- Name the reporters in prose when several independent reports exist ("X of Y reported that …").
- Always end with one bold sentence about scope, one of:
  - `**Every OSISM deployment running an unpatched <Project> version is affected.**`
  - `**Only deployments using <feature> are affected.**`
  - `**This vulnerability only affects OSISM deployments that <condition>.** Standard OSISM
    deployments … are **not affected**.`

## Affected Versions

- Quote the upstream ranges verbatim in a sentence: ``The upstream advisory states the affected
  ranges as `>=14.0.0 <26.0.6`, `>=27.0.0 <27.0.4` and `>=28.0.0 <28.0.2` …``. Name a fixed
  version only when it is released and contains the fix (dossier section 6). The upper bound of a
  range is a prediction, not a release: for OSSA-2026-037 the range `<27.0.3` suggested Keystone
  27.0.3, but the fix was released in 27.1.0. Without a released fixed version, quote the ranges and
  state the branches on which the fix is merged. `==X.Y.Z` and `<=X.Y.Z` name the last vulnerable
  version, not the fixed one.
- Choose one table variant:
  - **A — OSISM fix exists** (preferred): `OpenStack Release | Upstream Status | Fix in OSISM Images`
  - **B — simple upstream-only case**: `<Project> Version | Status` with `Vulnerable`/`Fixed` rows
- Release naming in tables: `<Codename> (<release id>)`, for example `Epoxy (2025.1)`; the
  development series gets `, dev` appended inside the parentheses. In prose: `2025.1 (Epoxy)`.
  Take release id, codename and status of every release from dossier section 5 — this file
  deliberately contains no list of releases, it would be stale within one cycle.
- Status phrases (reuse verbatim):
  - `Unmaintained, no upstream fix`
  - `End of life since YYYY-MM-DD, no fix`
  - `Fixed in <Project> X.Y.Z` (only when X.Y.Z is released)
  - ``Fix merged on `stable/2025.1` `` / `Fix merged on master`
  - `[Fix proposed](https://review.opendev.org/<number>)` — the review shows whether it has merged
  - `Vulnerable — end of maintenance, no upstream fix`
  - `Community-curated backport ([PR #N](https://github.com/osism/container-images-kolla/pull/N))`
  - ``Upstream fix via `stable/2025.1` branch``
  - `—` when the OSISM change does not cover the release
- After the table: one paragraph on unmaintained/EOL releases ("neither will receive an official
  fixed release"), one on how OSISM covers them ("community-curated backports, shipped as downstream
  patches in the <Project> container images"), one on releases built from the upstream stable branch
  ("Rebuilt images include the fix without additional downstream patches"), and a closing sentence
  such as `Patched container images are available for all supported OpenStack releases.` when true.

### Which OpenStack releases to list

- List **every OpenStack release OSISM builds images for** (dossier section 8, "Built OpenStack
  releases", from the oldest release the newest existing advisory still lists upward), plus the
  newest upstream release and the development series with their upstream status
  (`—` in the OSISM column when OSISM has no images for them).
- OSISM officially supports only the SLURP releases of its Maintained/Extended Maintenance releases
  (`docs/concepts/release-cadence.md`, `docs/release-notes/index.md`), but ships security fixes for
  the intermediate `YYYY.2` releases as well. Treat 2024.2, 2025.2, … exactly like the supported
  releases: list them and state their fix status.
- **A release without a confirmed fix is never guessed.** When the dossier shows no OSISM patch and
  no merged upstream fix for a listed release (coverage column "Covered = no"), or only hints it
  could not tie to the fix ("Covered = unverified"), ask the author about the
  status before writing (typical answers: backport in preparation, will be shipped with the next
  image rebuild, will not be fixed). Put `—` in the table and state in the Remediation section
  which releases the OSISM change covers. Do not announce a backport on the page; list it as an open
  point in the report to the author, so the page is extended once the fix ships.
- Say "community-curated backport" only for patches OSISM carries for series that get no official
  upstream release (unmaintained/EOL). For a still unmerged upstream fix that OSISM ships early, say
  "the images carry the upstream patch proposed in [review N](https://review.opendev.org/N)".

## Impact on OSISM

- First state whether a default OSISM deployment is affected and why (default configuration,
  optional service via `enable_<service>` in `environments/kolla/configuration.yml`, default policy,
  default backend). The upstream advisory scopes the issue; OSISM-specific conclusions must be
  marked as such ("… is OSISM's own assessment of the affected code path").
- `### How to Check if You Are Affected` contains one `####` step per check, each with a bash block
  and a one-sentence interpretation ("No output means … not affected"). Typical checks:
  - service deployed: `docker ps --format '{{.Names}}' | grep ^<service>`
  - running version: `docker exec <container> pip show <project> | grep ^Version`
  - configuration: `docker exec <container> grep <option> /etc/<service>/<service>.conf`
  - configuration repository: `grep -r "<option>" environments/kolla/ inventory/`
  - API/extension/resources: `openstack --os-cloud admin … -f value -c …`
- Use the kolla container names (`keystone`, `nova_api`, `neutron_server`, `designate_central`,
  `glance_api`, `cinder_api`, `horizon`, …) and the paths inside the containers.
- When the running version check cannot distinguish a patched OSISM image from an unpatched one,
  say so and give a check that recognizes the fix in the code itself, for example a function, class
  or default that the fix introduces. It works for patched images and for later fixed releases. Do
  not tell operators that they are affected because no fixed release exists.

## Vulnerability Details

- Explain root cause → exploitation → what the fix does, naming functions and files from the
  upstream patch (`NeutronDbPluginV2.onboard_network_subnets()` in `neutron/db/db_base_plugin_v2.py`).
  Read the actual diff; do not paraphrase the OSSA description only.
- Quote a short, decisive code fragment of the fix when it makes the change clearer.
- Several CVEs → one `### CVE-… — Title` subsection each, in the order of the OSSA.
- Several dependent patches → `### Prerequisite Changes` with a numbered list
  (`**Subject** ([Bug #N](https://bugs.launchpad.net/<project>/+bug/N)) — what it does`).
- Behavior changes for operators (new config options, stricter defaults) go into a `:::warning`
  admonition. Quote new options with their section: `` `[auth] additional_primary_auth_methods` ``.

## Remediation

`### For OSISM Releases`:

- OSISM fix reference (when patch files exist):
  ```markdown
  - [container-images-kolla commit abc1234](https://github.com/osism/container-images-kolla/commit/<full sha>)
    ([PR #N](https://github.com/osism/container-images-kolla/pull/N))
  ```
  Use the PR's merge commit (`merge_commit_sha`), 7 characters in the link text, the full sha in
  the URL. State which releases the change covers.
- Releases built from the upstream stable branch: "the container images build <Project> from the
  upstream stable branches, which contain the fix as of <Project> X.Y.Z. Rebuilt images include the
  fix automatically."
- Standard sentence: `No OSISM release up to and including X.Y.Z ships the patched <Project>
  container images. The [OSISM Release Notes](../../release-notes/) show which later release includes
  them.` Take X.Y.Z from the newest release of every maintained OSISM line.
- Name the service(s) whose images contain the affected code and give the rolling-image override
  in `environments/kolla/images.yml`. A stable OSISM release pulls the Kolla images from the
  `kolla/release/<openstack_version>` namespace with pinned version tags (`docker_namespace` in
  `environments/kolla/configuration.yml`); the rolling images live in the `kolla` namespace. The
  snippet therefore always overrides the `*_tag` **and every `<service>*_image` parameter** of the
  affected images with the rolling namespace — a tag override alone points at an image that does
  not exist. **Copy the parameter names and image names from the generated snippet in dossier
  section 9** — they come from
  [osism/defaults all/002-images-kolla.yml](https://github.com/osism/defaults/blob/main/all/002-images-kolla.yml),
  the only authority for them — and delete the lines that are not needed. Never derive a name by
  analogy with another service: there is `keystone_image`, but no `glance_image` (it is
  `glance_api_image` with the image `kolla/glance-api`). `scripts/check_images.py` verifies the
  finished page against that file. List only images that exist in the rolling registry (also
  shown in section 9):
  ```yaml title="environments/kolla/images.yml"
  neutron_server_tag: "<release id>"  # or "<id>", "<id>", … depending on your OpenStack release
  neutron_server_image: "registry.osism.tech/kolla/neutron-server"
  ```
  Put one covered release id into the tag and the other covered ones into the comment (dossier
  section 11: the releases with a fix in the OSISM images). An image whose registry lookup failed
  in section 9 is unknown, not missing — verify it before leaving it out.
  Add the sentence "Replace `registry.osism.tech` if you pull the images from a mirror." Prefer the
  most specific variables when only one service is affected and say which images do not need an
  update; use the umbrella tag (`designate_tag`) plus all `designate_*_image` parameters when
  several services are affected. Sidecar images whose tag follows the umbrella tag but that contain
  no project code (for example `keystone_httpd_*`) must keep their deployed tag — say so.
  Libraries (keystonemiddleware, oslo.*) land in every image that installs them — say which images
  matter for OSISM.
- After the override, give the rollout commands: `osism apply configuration`, then
  `osism apply -a pull <play>` and `osism apply <play>` for each affected kolla play, followed by
  the link to
  [Security Updates](../../guides/operations-guide/openstack/security-updates.md), which covers
  verification and removing the override. Use the default action (deploy), never `-a upgrade`:
  upgrade is the OpenStack release-to-release path and does more than needed (for instance, it
  restarts all Cinder containers).

`### Mitigation`:

- Start with whether default deployments need to act at all ("Deployments with a single pool — the
  OSISM default — are not exploitable; updating the images at the next regular maintenance is
  sufficient.").
- Then a numbered list of interim measures: policy overrides in
  `/etc/kolla/config/<service>/policy.yaml`, configuration changes, audits with concrete commands,
  monitoring of specific log lines/API calls, restricting API access.
- When there is no mitigation: "applying the patched container image is the only effective
  remediation" followed by the list of what to monitor/audit meanwhile.

## References (fixed order, one bullet each)

1. `[OSSA-YYYY-NNN Advisory](https://security.openstack.org/ossa/OSSA-YYYY-NNN.html)` — while the
   page is not published yet use `[OpenDev Review (OSSA-YYYY-NNN Advisory)](https://review.opendev.org/c/openstack/ossa/+/<number>)`
2. `[OSISM Fix (container-images-kolla commit abc1234)](…/commit/<full sha>)`
3. `[OSISM Fix (container-images-kolla PR #N)](…/pull/N)`
4. `[OpenDev Review (Fix - <Series>)](https://review.opendev.org/<number>)` per series, newest
   series first (order of dossier section 5). Use the same text for unmerged
   reviews; the review shows its status. Several patches per series: `(Fix 1/2 - <Series>)`.
5. `[Launchpad Bug #N](https://bugs.launchpad.net/<project>/+bug/N)` per bug
6. `[CVE-…](https://www.cve.org/CVERecord?id=CVE-…)` per CVE
7. Optional: oss-security announcement, upstream documentation

## Index entry (`docs/appendix/security/index.md`)

Add one row to the OSSA table, sorted by advisory id:

```markdown
| [OSSA-2026-037](ossa-2026-037.md) | Inconsistent scope enforcement for delegated tokens | OpenStack Keystone |
```

The description is a short noun phrase (aim for ≤ 55 characters, no trailing period); the
component is `OpenStack <Project>` (several projects: `OpenStack Cinder, Glance, Nova`). Re-run `markdown-table-formatter` on the index afterwards.

## Advisories covering several projects

An OSSA can name several deliverables (`aodh, watcher`; `Cinder, Glance, Nova`). The dossier
handles each of them separately; the advisory stays one page:

- Property table: `Affected Project` lists all projects, comma separated, in the order of the OSSA.
- Affected Versions: quote the ranges per project, then one table per project under a
  `### <Project>` heading — fixed versions, upstream status and the OSISM fix differ per project.
  The paragraphs after the tables are written once.
- How to Check if You Are Affected: one running-version step per project
  (`#### Check the Running <Project> Version`).
- Remediation: one fix reference per container-images-kolla change, stating the projects and
  releases it covers; the override snippet lists the tag and image parameters of all affected
  services.
- Index: one row, component `OpenStack <Project 1>, <Project 2>`.

## Need-to-know principle

This is the only statement of the rule; `SKILL.md`, `sources.md` and the collector refer to it.

**Only write about an issue when every Launchpad bug referenced by the OSSA is positively
established as `Public Security`. A merged OSSA change is not sufficient on its own.**

- "Positively established" means you have seen `information_type: Public Security` — from the
  Launchpad API (dossier section 3) or, when the API is unavailable, on the bug page. A bug that
  cannot be read (HTTP 404 is what a private or embargoed bug looks like to an anonymous client),
  a failed lookup and every other information type (`Private Security`, `Private`, `Embargoed`,
  `Proprietary`, plain `Public`) are all *not established*.
- The collector raises each such bug as a `STOP` point in dossier section 12. Stop and tell the
  author; continue only after the author has confirmed the public status.
- An OSSA without any Launchpad bug is public once its change is merged.
- Never include exploit payloads beyond what the upstream advisory and the public fix already
  disclose.

## Commit message

Follow the existing history (`git log -- docs/appendix/security`):

```text
Add OSSA-2026-037 security advisory for Keystone

Document <one-paragraph summary of the issue, CVE ids, who is affected>.

<One paragraph on the OSISM side: default deployments affected or not,
which releases got which fix (upstream stable branch vs. community-curated
backport, container-images-kolla PR #N), which image tag to override.>

Assisted-by: Claude:<model id, e.g. claude-fable-5>
Signed-off-by: <git user.name> <<git user.email>>
```

Never use `Co-Authored-By:`. Do not commit unless the author asked for it.
