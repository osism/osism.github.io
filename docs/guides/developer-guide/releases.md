---
sidebar_label: Releases
sidebar_position: 10
---

# Releases

## How we handle releases

We do one major release per year, anchored on the SLURP (`YYYY.1`) OpenStack
release and cut about one month after the matching Kolla release. Minor releases
we do when needed and about every 6 to 8 weeks. See the
[Release Cadence](../../concepts/release-cadence.md) concept for the full
cadence and support lifecycle.

In a minor release, only updates, bug fixes, and security fixes take place. The
OpenStack version is not upgraded in a minor release; it is tied to the major
release. Kubernetes (managed with Gardener) and Ceph (managed with cephadm) are
exceptions — they are not bound to the OSISM major release and can be updated
independently of it.

It is possible to jump from any minor version within a major version to higher
minor versions without any intervention.

Deprecations, removals, etc. take place in a major release. New mandatory
features are also added in a major release. The upgrade of the OpenStack release
also happens during a major release (e.g. OpenStack 2025.1 -> OpenStack 2026.1).

It is possible to jump from the previous major version to the next major version.
It may be that manual intervention is necessary. For example, configuration
parameters may need to be added or services that no longer exist may need to be
removed.

## How to make a release

All component versions of a release are pinned in the
[osism/release](https://github.com/osism/release) repository. The mechanics
inside that repository — continuous version updates via Renovate, tagging the
core container image projects with `scripts/create-tags.sh`, freezing a
release with `src/create-version.py`, and changelog generation — are
documented in the
[README of the osism/release repository](https://github.com/osism/release#release-process).

The checklist below covers the overall release flow, including the steps that
happen outside the osism/release repository.

:::note Major releases: sync the inventory first

If the release moves to a new OpenStack series, bump `KOLLA_BRANCH` in
[osism/generics](https://github.com/osism/generics)
`src/check-kolla-inventory.py` to the matching `stable/<series>` branch and
resolve the drift the `generics-tox-check-kolla` job then reports — add the
new kolla-ansible service groups to the inventory (or, for services OSISM does
not deploy, to the IGNORE lists) and merge. The inventory is baked into the
`osism-ansible` and `inventory-reconciler` images, so it must match the new
series before the release candidate is built and tested; otherwise the testing
in the steps below validates an inventory that aborts on the new release.

Also point `latest/openstack.yml` in the osism/release repository to the new
series before the component images are built, as described in
[Tag creation](https://github.com/osism/release#2-tag-creation) in its README.
The kolla and kolla-ansible images are built for whichever series this
symlink points to at the release tag.

Then re-read the reasons in `src/drift-allowlist.yml` in the osism/release
repository against the new series. The drift checks fail on an entry that no
longer matches anything, but not on one whose reason has become false while it
still matches. Fix or remove every entry whose reason no longer holds, as
described under
[Allowlist](https://github.com/osism/release/blob/main/docs/check-drift-kolla.md#allowlist)
in its drift documentation.

:::

:::note Major releases: carry the patches forward

A new OpenStack series gets its own build in
[osism/container-image-kolla-ansible](https://github.com/osism/container-image-kolla-ansible)
and [osism/container-images-kolla](https://github.com/osism/container-images-kolla),
with its own set of carried patches (`patches/<series>/`, and
`kolla-patches/<series>/` in container-images-kolla). The new set usually
starts as a copy of an older one, made when the pull request that adds the
build is opened. Patches merged into the older sets while that pull request is
open are not in the copy, and nobody adds them to a set that does not exist on
the default branch yet. Once the new set is merged, new patches are added to
it as usual.

So check the new set right before the pull request is merged, not when it is
opened. Compare it with the current default branch's set of the series being
upgraded from (e.g. `2025.1` for a `2026.1` build, even if the copy was made
from `2025.2`):

- Compare by the `Subject:` of the patch, not by its filename; patches are
  often renamed between series.
- A patch that is not carried forward needs a reason in the commit message:
  merged upstream in the new series (with the review URL), or retired on
  purpose (with the reason).

:::

1. Tag the components. A release only contains what is tagged: a change
   merged on the default branch of a component is not part of it until that
   repository is tagged. Every component that the release pins directly is
   tagged with the version of the release round (e.g. `v0.20261111.0`),
   whether it changed since its previous tag or not: defaults, generics, the
   playbooks (ansible-playbooks, ansible-playbooks-manager), the `osism.*`
   collections and python-osism. The tools pinned by python-osism
   (netbox-manager, openstack-image-manager, openstack-flavor-manager) are
   tagged when they changed; python-osism then needs the new pins and a new
   tag of its own.

   Run `./scripts/check-versions.sh --release-tag v0.20261111.0` in the
   osism/release repository as described in
   [Continuous dependency updates](https://github.com/osism/release#1-continuous-dependency-updates)
   in its README. It lists the components that lack the release tag, every
   component repository with untagged changes, and the pins that Renovate
   has not updated yet. Tag the components, merge the Renovate pull requests
   in osism/release that follow, and continue once the check passes. A tag
   without changes gets a short "rebuild without changes" changelog entry
   in step 3.

   Changes of the tools pinned by python-osism can be left out of a release
   with `--allow` (e.g. `--allow osism/netbox-manager`). The same option
   accepts a pin or symlink that is intentionally not current, such as a
   newer Ceph release that is not adopted in a minor release
   (`--allow latest/ceph.yml`). `create-tags.sh` in step 2 runs the same
   check with the version it tags as the release tag.

2. Build the component images by following
   [Tag creation](https://github.com/osism/release#2-tag-creation)
   in the osism/release README. Continue once all `tag` builds have succeeded,
   the image checks of the README pass, the kolla images have been replicated
   to `registry.osism.tech` (see below) and the Renovate PRs for the new
   images are merged.

   The `tag` builds push the images to `osism.harbor.regio.digital`, and the
   image checks of the README run against that registry. Deployments,
   including the testbed jobs of step 5, pull from public registries such as
   `registry.osism.tech` instead. The kolla release images are not copied
   there automatically: this is deliberate, so that images from a wrongly
   built tag never reach users. As soon as the kolla image check passes, ask
   a Harbor administrator to replicate the kolla images of the build, naming
   the tag and its OpenStack series. Unless you are a Harbor administrator
   yourself, this waits for someone else, so do not hold the request back
   until the images are needed.

   Before you continue, check that the images arrived under the namespace of
   the right series. The SBOM image of the build is a quick indicator; its
   tag is the tag of the build without the leading `v`:

   ```bash
   docker manifest inspect \
     registry.osism.tech/kolla/release/2026.1/sbom:0.20261008.0
   ```

3. Generate the changelogs of the component repositories by following
   [Changelog generation](https://github.com/osism/release#4-changelog-generation-per-component)
   in the osism/release README, and merge the changelog pull requests. If
   testing leads to new component tags, run the generation again; it picks
   up every tag not yet documented.

4. Create a release candidate (e.g. `10.1.0-rc.1`) in the osism/release
   repository as described in its README. It pins the images built in
   step 2.

5. Add temporary release candidate jobs to `.zuul.yaml` in the
   [osism/testbed](https://github.com/osism/testbed) repository that deploy
   the release candidate and upgrade from the current stable release to the
   release candidate (e.g. `abstract-testbed-deploy-rc` with
   `manager_version: 10.1.0-rc.1` and `abstract-testbed-upgrade-rc`).
   Before they run, add the candidate to the seed image as described in
   step 8; otherwise they stop at `run.sh`.

6. Test. Test. Test.

   If testing turns up bugs, fix them in the affected components and tag
   them (step 1), then build new component images with a new version
   (step 2), generate their changelogs (step 3) and create the next release
   candidate from them (e.g. `10.1.0-rc.2`). Repeat steps 5 and 6 for it.

7. Create the final release version (e.g. `10.1.0`) in the osism/release
   repository as described in its README. It must pin the same versions as
   the last tested release candidate. Do not build new component images in
   between, and do not take over updates that were merged into `latest/` in
   the osism/release repository after the release candidate was created:
   anything that changes after the last release candidate has not been
   tested.

   The final release reuses the component tags, images and changelogs of the
   release candidate, so steps 1 to 3 are not repeated. Changes merged into
   a component after its release tag are left for the next release.

   Promote the last release candidate with `create-version.sh --from`, as
   described in
   [Promoting a release candidate](https://github.com/osism/release#promoting-a-release-candidate)
   in the osism/release README:

   ```bash
   ./scripts/create-version.sh --from 10.1.0-rc.2 10.1.0
   ```

   It copies the release candidate's `base.yml` and changes only
   `manager_version`. Without `--from`, the script freezes `latest/`, which
   Renovate keeps updating after the release candidate is created, so it
   refuses to run for a version that has release candidates.

8. Add the release to `seed/files/releases.txt` in the
   [osism/container-images](https://github.com/osism/container-images)
   repository and wait until the seed image built from it is published. The
   seed image carries one collection set per listed release, and `run.sh`
   refuses a `manager_version` it has no set for: a manager pinned to an
   unlisted release stops with `no collection set for manager_version`. The
   testbed jobs switched in the next step deploy exactly such a manager.
   Remove the release candidates listed in step 5 at the same time.

   The seed image build reads `<version>/base.yml` of every listed release
   from the `main` branch of the osism/release repository, so merge the pull
   request of step 7 first. For the same reason, move the release candidate
   directories to `archive/` in the osism/release repository only after a
   seed image without them is published: while `releases.txt` still lists a
   release candidate, archiving its directory breaks the seed image build.

9. Switch the pinned stable jobs in the
   [osism/testbed](https://github.com/osism/testbed) repository to the new
   release and remove the temporary release candidate jobs added in step 5.
   Do this before the documentation steps that follow: the stable jobs are
   what validate the release, so they must pass before it is announced. For
   the `10.1.0` example the version variables change as follows.

   - Deploy jobs (`abstract-testbed-deploy-stable` and
     `abstract-testbed-deploy-stable-in-a-nutshell`): set `manager_version`
     to the new release — `10.1.0`.

   - Upgrade job (`testbed-upgrade-stable-*`): a major upgrade across the
     series boundary, from the last release of the previous major series to
     the new release — `manager_version: 9.5.0`,
     `manager_version_next: 10.1.0`.

   - Update job (`testbed-update-stable-*`): a minor update within the same
     major series, from the preceding release in the series to the new
     release — `manager_version: 10.0.0`, `manager_version_next: 10.1.0`.
     The first release of a new major series has no in-series predecessor,
     so this job only becomes meaningful from the second release of a series
     onwards.

   The jobs that track the development head instead of a pinned release —
   `testbed-update-stable-current-*` (update to `latest`) and
   `testbed-upgrade-stable-next-*` (upgrade to `latest`) — are not touched
   here. All stable jobs must pass successfully.

10. Add the release notes to the
   [osism/osism.github.io](https://github.com/osism/osism.github.io)
   repository by following
   [Release notes generation](https://github.com/osism/release#5-release-notes-generation-per-release)
   in the osism/release README. The release notes are generated from the
   changelogs of step 3, so all changelog pull requests must be merged
   first. The release is compared with the previous final release, not with
   its release candidates, so the notes cover every change since that
   release. For a major release, first create the new page
   `docs/release-notes/osism-N.md` with a release table: the release notes
   generation only adds to an existing page.

11. Recheck the section of the major release in the
    [Upgrade Guide](../upgrade-guide/index.md), such as
    [Upgrading to OSISM 11](../upgrade-guide/index.md#upgrading-to-osism-11), in
    the pull request of step 10. It has to list everything an operator needs for
    the upgrade from the previous major release, so that nobody has to collect
    it from the release notes.

    Work from the input file of the release notes, `release-notes-input-N.md`,
    which the script of step 10 leaves in the osism/release checkout. It
    collects the changelog entries of all changed components, the upstream
    changes of kolla-ansible and the changed patches. The release notes are only
    a selection from it.

    - Go through the entries, skipping dependency updates and rebuilds without
      changes. Ask of each one whether somebody who upgrades from the previous
      major release has to change, run or know something.
    - Where the answer may be yes, read the pull request and confirm the details
      in the change itself. A changelog entry is a short summary; it can be
      wrong or leave out what matters to the operator.

    Correct or remove items that no longer apply. Then set the release in
    "This section was last checked against", also when nothing else changed. The
    `upgrade-guide` job of the pull request fails as long as the section does not
    name the newest release in the release table
    (`scripts/check-upgrade-guide.py`).

    A new major release has no such section until upgrades to it are supported.
    Add it with the first release that supports them; the check covers it from
    then on.

12. Update the version examples in the documentation that reference a concrete
   release, e.g. `docs/guides/configuration-guide/manager.mdx`,
   `docs/guides/upgrade-guide/manager.mdx` and
   `docs/guides/configuration-guide/configuration-repository.md`.

13. As the last step, bump the `manager_version` default in the
   [osism/cfg-cookiecutter](https://github.com/osism/cfg-cookiecutter)
   repository so that newly created configuration repositories use the new
   release. The documentation promises that this default is always the latest
   stable release.

   For a release on a new OpenStack series, `openstack_version` moves with
   `manager_version`: a numbered release does not write it into the manager
   configuration, but the secret generation still uses it to select
   `environments/kolla/secrets.yml.<version>`, so both must name the same
   release. `ceph_version` moves as well when the release changes the default
   Ceph release.

## How we write release notes

Release notes for OSISM releases are maintained as Markdown pages in the
[osism/osism.github.io](https://github.com/osism/osism.github.io) repository
(`docs/release-notes/`) and published at
[osism.tech/docs/release-notes](https://osism.tech/docs/release-notes/).

Per-component changelogs are generated from the git history of the component
repositories, with a script of the osism/release repository. This is
documented in
[Changelog generation](https://github.com/osism/release#4-changelog-generation-per-component)
in the osism/release README.
