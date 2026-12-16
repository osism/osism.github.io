#!/usr/bin/env python3
"""Tests for check_images.py. Standard library only, no network.

The reference case is PR #1086: an advisory shipped `glance_image: "registry.osism.tech/kolla/glance"`,
a parameter and an image that do not exist (`glance_api_image`, `kolla/glance-api`).

The second one is osism/issues#1518: OSSA-2026-050 overrode `neutron_server_image` and
`neutron_server_tag`, which also moved the neutron workers, whose image follows
`neutron_server_image` while their tag follows `neutron_tag`, to `kolla/neutron-server:<release tag>`.
"""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_images  # noqa: E402

# excerpt of osism/defaults all/002-images-kolla.yml
DEFAULTS = """\
---
docker_namespace: osism

##############################
# role: glance

glance_tag: "{{ kolla_glance_version|default(kolla_image_version) }}"
glance_api_image: "{{ docker_image_url }}glance-api"
glance_api_tag: "{{ glance_tag }}"
glance_tls_proxy_image: "{{ docker_image_url }}glance-tls-proxy"
glance_tls_proxy_tag: "{{ glance_tag }}"

##############################
# role: keystone

keystone_tag: "{{ kolla_keystone_version|default(kolla_image_version) }}"
keystone_image: "{{ docker_image_url }}keystone"
keystone_service_tag: "{{ keystone_tag }}"
keystone_fernet_image: "{{ docker_image_url }}keystone-fernet"
keystone_fernet_tag: "{{ keystone_tag }}"
keystone_ssh_image: "{{ docker_image_url }}keystone-ssh"
keystone_ssh_tag: "{{ keystone_tag }}"
keystone_httpd_image: "{{ docker_image_url }}httpd"
keystone_httpd_tag: "{{ kolla_httpd_version|default(kolla_image_version) }}"

##############################
# role: neutron

neutron_tag: "{{ kolla_neutron_version|default(kolla_image_version) }}"
neutron_openvswitch_agent_image: "{{ docker_image_url }}neutron-openvswitch-agent"
neutron_openvswitch_agent_tag: "{{ neutron_tag }}"
neutron_server_image: "{{ docker_image_url }}neutron-server"
neutron_server_tag: "{{ neutron_tag }}"
neutron_rpc_server_image: "{{ neutron_server_image }}"
neutron_rpc_server_tag: "{{ neutron_tag }}"
neutron_periodic_worker_image: "{{ neutron_server_image }}"
neutron_periodic_worker_tag: "{{ neutron_tag }}"
"""

# the same excerpt as a defaults version would look if the workers' tags followed the server's
DEFAULTS_WORKERS_FOLLOW_SERVER = DEFAULTS.replace(
    'neutron_rpc_server_tag: "{{ neutron_tag }}"', 'neutron_rpc_server_tag: "{{ neutron_server_tag }}"').replace(
    'neutron_periodic_worker_tag: "{{ neutron_tag }}"', 'neutron_periodic_worker_tag: "{{ neutron_server_tag }}"')

# an older defaults version without the workers
DEFAULTS_NO_WORKERS = "\n".join(line for line in DEFAULTS.splitlines()
                                 if not line.startswith(("neutron_rpc_server", "neutron_periodic_worker"))) + "\n"

SNIPPET_1518 = ('neutron_server_tag: "2026.1"', 'neutron_server_image: "registry.osism.tech/kolla/neutron-server"')
SNIPPET_1518_FIXED = SNIPPET_1518 + ('neutron_rpc_server_tag: "2026.1"', 'neutron_periodic_worker_tag: "2026.1"')

PARAMETERS = check_images.load_image_parameters(DEFAULTS)


def advisory(*lines: str, title: bool = True) -> str:
    fence = '```yaml title="environments/kolla/images.yml"' if title else "```yaml"
    return "# OSSA\n\nText.\n\n" + fence + "\n" + "\n".join(lines) + "\n```\n\nMore text.\n"


class DefaultsFile(unittest.TestCase):
    def test_images_and_aliases(self):
        self.assertEqual(PARAMETERS["images"]["glance_api_image"], "glance-api")
        self.assertEqual(PARAMETERS["images"]["keystone_httpd_image"], "httpd")
        self.assertEqual(PARAMETERS["images"]["neutron_rpc_server_image"], "neutron-server")
        self.assertNotIn("glance_image", PARAMETERS["images"])

    def test_image_following(self):
        self.assertEqual(PARAMETERS["follows"], {"neutron_rpc_server_image": "neutron_server_image",
                                                 "neutron_periodic_worker_image": "neutron_server_image"})
        self.assertEqual(check_images.image_chain("neutron_rpc_server_image", PARAMETERS["follows"]),
                         ["neutron_rpc_server_image", "neutron_server_image"])

    def test_own_tag(self):
        self.assertEqual(check_images.own_tag("keystone_image", PARAMETERS["tags"]), "keystone_service_tag")
        self.assertEqual(check_images.own_tag("glance_api_image", PARAMETERS["tags"]), "glance_api_tag")

    def test_tag_inheritance(self):
        self.assertEqual(check_images.tag_chain("glance_api_tag", PARAMETERS["tags"]), ["glance_api_tag", "glance_tag"])
        self.assertEqual(check_images.tag_chain("neutron_rpc_server_tag", PARAMETERS["tags"]),
                         ["neutron_rpc_server_tag", "neutron_tag"])
        self.assertEqual(check_images.tag_chain("glance_tag", PARAMETERS["tags"]), ["glance_tag"])


class Snippets(unittest.TestCase):
    def errors(self, *lines: str, title: bool = True) -> list[str]:
        return check_images.check_advisory(advisory(*lines, title=title), PARAMETERS)

    def test_the_snippet_of_pr_1086_is_rejected(self):
        errors = self.errors('glance_tag: "2025.1"  # or "2025.2", depending on your OpenStack release',
                             'glance_image: "registry.osism.tech/kolla/glance"')
        self.assertEqual(len(errors), 2)
        self.assertIn("`glance_image` is not an image parameter", errors[0])
        self.assertIn("glance_api_image", errors[0], "the error names the parameters that do exist")
        self.assertIn("line 5", errors[0])
        self.assertIn("`glance_tag` is overridden without any of the image parameters it governs", errors[1])

    def test_the_corrected_snippet_passes(self):
        self.assertEqual(self.errors('glance_api_tag: "2025.1"  # or "2025.2"',
                                     'glance_api_image: "registry.osism.tech/kolla/glance-api"'), [])

    def test_wrong_image_name_for_an_existing_parameter(self):
        errors = self.errors('glance_api_tag: "2025.1"', 'glance_api_image: "registry.osism.tech/kolla/glance"')
        self.assertEqual(len(errors), 1)
        self.assertIn("`<registry>/kolla/glance-api`", errors[0])

    def test_release_namespace_is_rejected(self):
        errors = self.errors('glance_tag: "2025.1"', 'glance_api_image: "registry.osism.tech/kolla/release/2025.1/glance-api"')
        self.assertIn("rolling image", errors[0])

    def test_mirror_registry_and_aliased_image_pass(self):
        self.assertEqual(self.errors('neutron_server_tag: "2025.1"',
                                     'neutron_server_image: "mirror.example.org/kolla/neutron-server"',
                                     'neutron_rpc_server_image: "mirror.example.org/kolla/neutron-server"',
                                     'neutron_rpc_server_tag: "2025.1"',
                                     'neutron_periodic_worker_tag: "2025.1"'), [])

    def test_the_snippet_of_issue_1518_is_rejected(self):
        errors = self.errors(*SNIPPET_1518)
        self.assertEqual(len(errors), 2, errors)
        self.assertIn("`neutron_server_image` also moves `neutron_periodic_worker_image`", errors[0])
        self.assertIn("set `neutron_periodic_worker_tag` as well", errors[0])
        self.assertIn("`neutron_rpc_server_image`", errors[1])
        self.assertIn("`neutron_tag`", errors[1], "the error names the tag the follower really uses")

    def test_the_corrected_snippet_of_issue_1518_passes(self):
        self.assertEqual(self.errors(*SNIPPET_1518_FIXED), [])

    def test_a_follower_whose_tag_follows_an_overridden_tag_passes(self):
        params = check_images.load_image_parameters(DEFAULTS_WORKERS_FOLLOW_SERVER)
        self.assertEqual(check_images.check_advisory(advisory(*SNIPPET_1518), params), [])

    def test_untitled_blocks_are_not_checked_for_followers(self):
        self.assertEqual(self.errors(*SNIPPET_1518, title=False), [])

    def test_unknown_tag_parameter(self):
        errors = self.errors('glance_registry_tag: "2025.1"')
        self.assertIn("`glance_registry_tag` is not a tag parameter", errors[0])

    def test_tag_alone_is_rejected_in_a_titled_snippet(self):
        self.assertEqual(len(self.errors('keystone_tag: "2025.1"')), 1)

    def test_image_without_its_tag_is_rejected(self):
        errors = self.errors('glance_api_image: "registry.osism.tech/kolla/glance-api"')
        self.assertIn("set without its tag", errors[0])

    def test_a_service_tag_needs_every_image_it_governs(self):
        # OSSA-2026-038 as published: glance_tag also sets the tag of glance-tls-proxy
        errors = self.errors('glance_tag: "2025.1"', 'glance_api_image: "registry.osism.tech/kolla/glance-api"')
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("`glance_tag` also sets the tag of `glance_tls_proxy_image`", errors[0])
        self.assertIn("(glance_api_tag)", errors[0], "the error names the narrower tag to override")
        # the review's case: neutron_tag also sets the tag of every other Neutron image
        errors = self.errors('neutron_server_image: "registry.osism.tech/kolla/neutron-server"', 'neutron_tag: "2026.1"')
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("`neutron_openvswitch_agent_image`", errors[0])
        self.assertNotIn("neutron_rpc_server_image", errors[0], "followers move with neutron_server_image")

    def test_a_complete_service_override_passes(self):
        self.assertEqual(self.errors('keystone_tag: "2025.1"', 'keystone_image: "registry.osism.tech/kolla/keystone"',
                                     'keystone_fernet_image: "registry.osism.tech/kolla/keystone-fernet"',
                                     'keystone_ssh_image: "registry.osism.tech/kolla/keystone-ssh"'), [])

    def test_keystone_image_is_pulled_with_keystone_service_tag(self):
        self.assertEqual(self.errors('keystone_service_tag: "2025.1"',
                                     'keystone_image: "registry.osism.tech/kolla/keystone"'), [])
        errors = self.errors('keystone_tag: "2025.1"', 'keystone_image: "registry.osism.tech/kolla/keystone"')
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("`keystone_fernet_image`, `keystone_ssh_image`", errors[0])
        self.assertIn("(keystone_service_tag)", errors[0])

    def test_an_overridden_tag_in_between_takes_the_image(self):
        # neutron_server_tag, not neutron_tag, sets the server's tag; neutron_tag still governs the agent
        self.assertEqual(self.errors(*SNIPPET_1518_FIXED,
                                     'neutron_tag: "2026.1"',
                                     'neutron_openvswitch_agent_image: "registry.osism.tech/kolla/neutron-openvswitch-agent"'),
                         [])

    def test_untitled_blocks_are_checked_for_names_but_not_for_pairing(self):
        self.assertEqual(self.errors('keystone_tag: "2024.2"', title=False), [])
        self.assertEqual(len(self.errors('glance_image: "registry.osism.tech/kolla/glance"', title=False)), 1)

    def test_other_yaml_blocks_are_ignored(self):
        text = "```yaml\n\"onboard_network_subnets\": \"rule:context_is_admin\"\nenable_glance: \"yes\"\n```\n"
        self.assertEqual(check_images.snippets(text), [])


class SeveralDefaultsVersions(unittest.TestCase):
    """The snippet must work against the defaults of every release it covers, not only main."""

    def test_an_older_version_still_needs_the_worker_tags(self):
        versions = [("main", check_images.load_image_parameters(DEFAULTS_WORKERS_FOLLOW_SERVER)),
                    ("11.0.2: v0.20261019.0", PARAMETERS)]
        errors = check_images.check_advisory(advisory(*SNIPPET_1518), versions)
        self.assertEqual(len(errors), 2, errors)
        self.assertTrue(all(e.endswith("[11.0.2: v0.20261019.0]") for e in errors), errors)
        self.assertEqual(check_images.check_advisory(advisory(*SNIPPET_1518_FIXED), versions), [])

    def test_a_parameter_only_newer_versions_define_is_not_unknown(self):
        versions = [("main", PARAMETERS), ("10.3.0: v0.20260712.0", check_images.load_image_parameters(DEFAULTS_NO_WORKERS))]
        self.assertEqual(check_images.check_advisory(advisory(*SNIPPET_1518_FIXED), versions), [])
        errors = check_images.check_advisory(advisory('neutron_rpc_server_tag: "2026.1"', 'glance_registry_tag: "x"',
                                                      title=False), versions)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("`glance_registry_tag` is not a tag parameter", errors[0])
        self.assertNotIn("[", errors[0], "an error of every version carries no version label")

    def test_release_resolves_its_defaults_tag(self):
        base = "---\nmanager_version: 11.0.2\ndefaults_version: v0.20261019.0\ngenerics_version: v0.20261019.0\n"
        with mock.patch.object(check_images, "fetch", return_value=base) as fetch:
            self.assertEqual(check_images.defaults_ref("11.0.2"), "v0.20261019.0")
        fetch.assert_called_once_with("https://raw.githubusercontent.com/osism/release/main/11.0.2/base.yml")
        with mock.patch.object(check_images, "fetch", return_value="---\nmanager_version: x\n"):
            with self.assertRaises(OSError):
                check_images.defaults_ref("x")


class CommandLine(unittest.TestCase):
    def run_main(self, *argv: str) -> tuple[int, str]:
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["check_images.py", *argv]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            return check_images.main(), out.getvalue()

    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            defaults = Path(tmp) / "defaults.yml"
            defaults.write_text(DEFAULTS)
            good, bad = Path(tmp) / "good.md", Path(tmp) / "bad.md"
            good.write_text(advisory('glance_api_tag: "2025.1"', 'glance_api_image: "registry.osism.tech/kolla/glance-api"'))
            bad.write_text(advisory('glance_tag: "2025.1"', 'glance_image: "registry.osism.tech/kolla/glance"'))
            self.assertEqual(self.run_main("--defaults-file", str(defaults), str(good))[0], 0)
            status, output = self.run_main("--defaults-file", str(defaults), str(good), str(bad))
            self.assertEqual(status, 1)
            self.assertIn("glance_image", output)
            old = Path(tmp) / "old.yml"
            old.write_text(DEFAULTS_NO_WORKERS)
            fixed = Path(tmp) / "fixed.md"
            fixed.write_text(advisory(*SNIPPET_1518_FIXED))
            status, output = self.run_main("--defaults-file", str(defaults), "--defaults-file", str(old), str(fixed))
            self.assertEqual(status, 0, output)

    def test_unverified_is_not_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "page.md"
            page.write_text(advisory('glance_tag: "2025.1"'))
            status, output = self.run_main("--defaults-file", str(Path(tmp) / "missing.yml"), str(page))
            self.assertEqual(status, 2)
            self.assertIn("NOTHING was verified", output)
            empty = Path(tmp) / "empty.yml"
            empty.write_text("---\n")
            self.assertEqual(self.run_main("--defaults-file", str(empty), str(page))[0], 2)
            with mock.patch.object(check_images.urllib.request, "urlopen", side_effect=OSError("offline")):
                self.assertEqual(self.run_main(str(page))[0], 2)
                self.assertEqual(self.run_main("--release", "11.0.2", str(page))[0], 2)


if __name__ == "__main__":
    unittest.main()
