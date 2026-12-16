#!/usr/bin/env python3
"""Check the image override snippets of security advisories against osism/defaults.

  python3 check_images.py docs/appendix/security/ossa-*.md
  python3 check_images.py --release 10.3.0 --release 11.0.2 docs/appendix/security/ossa-2026-050.md

Every ``*_image`` / ``*_tag`` line in the YAML code blocks of an advisory is compared with
all/002-images-kolla.yml of osism/defaults, the file that defines the image parameters. That
file is read from ``main`` and, for every ``--release``, from the osism/defaults tag that the
release pins (``defaults_version`` in osism/release ``<release>/base.yml``): a deployment on an
older release resolves the snippet against its own defaults, which may wire the parameters
differently from ``main``.

  * every ``*_image`` / ``*_tag`` parameter must exist there — ``glance_image`` does not, the
    parameter is ``glance_api_image``; names are never derived by analogy with another service
  * the image name must be the one the parameter has there (``kolla/glance-api``, not
    ``kolla/glance``) and must use the rolling ``kolla`` namespace
  * in a block titled ``environments/kolla/images.yml`` (the form of the template) a tag override
    needs every image parameter it governs, and an image parameter needs its tag: the rolling tags
    only exist in the rolling namespace and the pinned tags only in ``kolla/release/<version>``.
    A tag governs an image when the image's own tag follows it and no tag in between is
    overridden. ``glance_tag`` with only ``glance_api_image`` is rejected, because
    ``glance_tls_proxy_tag`` follows ``glance_tag`` too; ``glance_api_tag`` is the tag to override.
    Untitled blocks are exempt, older advisories show the tag-only form first and explain it.
  * in such a block, an image parameter that follows an overridden one
    (``neutron_rpc_server_image: "{{ neutron_server_image }}"``) moves to the rolling namespace
    with it, so its tag must be overridden as well, unless its tag already follows an overridden
    tag. ``neutron_rpc_server_tag`` follows ``neutron_tag``, not ``neutron_server_tag``, so
    overriding only ``neutron_server_image`` and ``neutron_server_tag`` pulls
    ``kolla/neutron-server:<release tag>``, which does not exist (osism/issues#1518).

A parameter is reported as unknown only if none of the checked defaults versions defines it:
an override for a container that only newer releases run does no harm on older ones.

Exit status: 0 all snippets are valid, 1 at least one error, 2 the defaults file could not be
loaded — then nothing was verified, which is not the same as valid.

Only the Python standard library is required.
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

DEFAULTS_URL = "https://raw.githubusercontent.com/osism/defaults/{ref}/all/002-images-kolla.yml"
RELEASE_URL = "https://raw.githubusercontent.com/osism/release/main/{release}/base.yml"
DEFAULTS_PAGE = "https://github.com/osism/defaults/blob/main/all/002-images-kolla.yml"
SNIPPET_TITLE = "environments/kolla/images.yml"

# Images whose tag parameter is not named after them. kolla-ansible stable/2025.1 to stable/2026.1:
# keystone_image_full: "{{ keystone_image }}:{{ keystone_service_tag }}"; keystone_tag is the
# service tag that keystone_service_tag, keystone_fernet_tag and keystone_ssh_tag follow.
IMAGE_TAG = {"keystone_image": "keystone_service_tag"}

RE_PARAMETER = re.compile(r"^([a-z0-9_]+_(?:image|tag)):\s*(.*?)\s*$")
RE_BLOCK = re.compile(r"^(?P<indent>[ \t]*)```ya?ml(?P<info>[^\n]*)\n(?P<body>.*?)^(?P=indent)```", re.MULTILINE | re.DOTALL)


def scalar(value: str) -> str:
    """The value of a 'key: value' line without its comment and quotes."""
    value = value.strip()
    if value[:1] in ("'", '"'):
        end = value.find(value[0], 1)
        return value[1:end] if end != -1 else value[1:]
    return re.sub(r"\s+#.*$", "", value)


def load_image_parameters(text: str) -> dict:
    """{'images': {parameter: image name}, 'tags': {parameter: governing tag parameter or None},
    'follows': {image parameter: the image parameter it is set to, if any}}."""
    raw = {m.group(1): scalar(m.group(2)) for line in text.splitlines() if (m := RE_PARAMETER.match(line))}

    def reference(value: str) -> str | None:
        m = re.fullmatch(r"\{\{\s*([a-z0-9_]+)\s*\}\}", value)
        return m.group(1) if m else None

    images: dict[str, str] = {}
    for name, value in raw.items():
        if not name.endswith("_image"):
            continue
        seen = {name}
        while (ref := reference(value)) and ref in raw and ref not in seen:  # "{{ neutron_server_image }}"
            seen.add(ref)
            value = raw[ref]
        if m := re.search(r"docker_image_url\s*\}\}([A-Za-z0-9._-]+)$", value):
            images[name] = m.group(1)
    tags = {name: (reference(value) if reference(value) in raw else None)
            for name, value in raw.items() if name.endswith("_tag")}
    follows = {name: reference(value) for name, value in raw.items()
               if name.endswith("_image") and reference(value) in images}
    return {"images": images, "tags": tags, "follows": follows}


def image_chain(parameter: str, follows: dict) -> list[str]:
    """An image parameter and the image parameters it follows: neutron_rpc_server_image → neutron_server_image."""
    chain = []
    while parameter and parameter not in chain:
        chain.append(parameter)
        parameter = follows.get(parameter)
    return chain


def own_tag(image: str, tags: dict) -> str:
    """The tag parameter an image parameter is pulled with: keystone_image → keystone_service_tag."""
    mapped = IMAGE_TAG.get(image)
    return mapped if mapped in tags else image[:-len("_image")] + "_tag"


def tag_chain(parameter: str, tags: dict) -> list[str]:
    """A tag parameter and the tag parameters it inherits from: glance_api_tag → glance_tag."""
    chain = []
    while parameter and parameter not in chain:
        chain.append(parameter)
        parameter = tags.get(parameter)
    return chain


def snippets(markdown: str) -> list[tuple[int, dict[str, str], bool]]:
    """(line number, {parameter: value}, titled images.yml) of every YAML block with image parameters."""
    found = []
    for block in RE_BLOCK.finditer(markdown):
        values = {}
        for line in block.group("body").splitlines():
            if m := RE_PARAMETER.match(line.strip()):
                values[m.group(1)] = scalar(m.group(2))
        if values:
            found.append((markdown.count("\n", 0, block.start()) + 1, values,
                          f'title="{SNIPPET_TITLE}"' in block.group("info")))
    return found


def suggestions(parameter: str, known: list[str]) -> str:
    prefix = parameter.split("_")[0] + "_"
    suffix = "_" + parameter.rsplit("_", 1)[1]
    same_service = sorted(k for k in known if k.startswith(prefix) and k.endswith(suffix))
    close = same_service or difflib.get_close_matches(parameter, known, n=5, cutoff=0.6)
    return f" — defined there: {', '.join(close)}" if close else ""


def check_snippet(values: dict[str, str], parameters: dict, pairing: bool = True,
                  known_elsewhere: frozenset = frozenset()) -> list[str]:
    """Errors of one snippet against one defaults version.

    `known_elsewhere`: parameters another checked defaults version defines. Such a parameter
    is not reported as unknown here, and not checked further against this version.
    """
    images, tags = parameters["images"], parameters["tags"]
    follows = parameters.get("follows", {})
    values = {name: value for name, value in values.items()
              if name in images or name in tags or name not in known_elsewhere}
    errors = []
    for name, value in values.items():
        if name.endswith("_image"):
            if name not in images:
                errors.append(f"`{name}` is not an image parameter of osism/defaults{suggestions(name, list(images))}")
                continue
            if not re.fullmatch(rf"[^/\s]+/kolla/{re.escape(images[name])}", value):
                errors.append(f"`{name}` must point at the rolling image `<registry>/kolla/{images[name]}`, not `{value}`")
            if pairing and not any(tag in values for tag in tag_chain(own_tag(name, tags), tags)):
                errors.append(f"`{name}` is set without its tag (`{own_tag(name, tags)}` or the tag it inherits "
                              "from): the pinned release tag does not exist in the rolling namespace")
        elif name not in tags:
            errors.append(f"`{name}` is not a tag parameter of osism/defaults{suggestions(name, list(tags))}")
    for name in values if pairing else ():
        if name not in tags:
            continue
        # the images this override sets the tag of: the first overridden tag in their chain
        governed = [image for image in images
                    if next((t for t in tag_chain(own_tag(image, tags), tags) if t in values), None) == name]
        staying = sorted(image for image in governed if not any(p in values for p in image_chain(image, follows)))
        if not staying:
            continue
        if len(staying) == len(governed):
            errors.append(f"`{name}` is overridden without any of the image parameters it governs "
                          f"({', '.join(staying)}): the tag alone points at an image that does not exist")
        else:
            errors.append(f"`{name}` also sets the tag of {', '.join(f'`{i}`' for i in staying)}, whose image stays "
                          "in the release namespace, where the rolling tag does not exist: override the tag of each "
                          f"moved image instead of `{name}` "
                          f"({', '.join(sorted(own_tag(i, tags) for i in governed if i not in staying))}), "
                          "or override those images as well")
    for follower in sorted(follows) if pairing else ():
        if follower in values:
            continue
        source = next((p for p in image_chain(follower, follows)[1:] if p in values), None)
        if source is None:
            continue
        tag = own_tag(follower, tags)
        chain = tag_chain(tag, tags)
        if any(t in values for t in chain):
            continue
        errors.append(f"`{source}` also moves `{follower}` to the rolling namespace (it is set to "
                      f"`{{{{ {follows[follower]} }}}}`), but its tag follows "
                      f"{' → '.join(f'`{t}`' for t in chain[1:]) or 'no overridden tag'}, the release tag, "
                      f"which does not exist there: set `{tag}` as well")
    return errors


def check_advisory(markdown: str, parameters: dict | list[tuple[str, dict]]) -> list[str]:
    """Errors of every snippet; `parameters` is one defaults version or a list of (label, version).

    With several versions an error is labelled with the version it comes from, and an error that
    every version reports is reported once, unlabelled.
    """
    versions = parameters if isinstance(parameters, list) else [("", parameters)]
    defined = [set(p["images"]) | set(p["tags"]) for _, p in versions]
    errors = []
    for line, values, titled in snippets(markdown):
        found: dict[str, list[str]] = {}
        for (label, params), own in zip(versions, defined):
            elsewhere = frozenset(set().union(*defined) - own)
            for error in check_snippet(values, params, pairing=titled, known_elsewhere=elsewhere):
                found.setdefault(error, []).append(label)
        for error, labels in found.items():
            scope = "" if len(labels) == len(versions) else f" [{', '.join(labels)}]"
            errors.append(f"line {line}: {error}{scope}")
    return errors


def fetch(url: str) -> str:
    with urllib.request.urlopen(urllib.request.Request(url), timeout=30) as resp:
        return resp.read().decode("utf-8")


def defaults_ref(release: str) -> str:
    """The osism/defaults tag an OSISM release pins (`defaults_version` in its base.yml)."""
    for line in fetch(RELEASE_URL.format(release=release)).splitlines():
        if m := re.match(r"^defaults_version:\s*(.+?)\s*$", line):
            return scalar(m.group(1))
    raise OSError(f"no defaults_version in {RELEASE_URL.format(release=release)}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("advisories", nargs="+", type=Path, help="advisory Markdown files")
    parser.add_argument("--defaults-file", type=Path, action="append", default=[],
                        help="local copy of all/002-images-kolla.yml, repeatable; replaces the fetched "
                             "main and --release versions")
    parser.add_argument("--release", action="append", default=[],
                        help="OSISM release the advisory covers (e.g. 11.0.2), repeatable: also check "
                             "against the osism/defaults tag it pins")
    args = parser.parse_args()

    versions: list[tuple[str, dict]] = []
    try:
        if args.defaults_file:
            sources = [(str(path), path.read_text) for path in args.defaults_file]
        else:
            sources = [("main", lambda: fetch(DEFAULTS_URL.format(ref="main")))]
            for release in args.release:
                ref = defaults_ref(release)
                sources.append((f"{release}: {ref}", lambda ref=ref: fetch(DEFAULTS_URL.format(ref=ref))))
        for label, read in sources:
            parameters = load_image_parameters(read())
            if not parameters["images"]:
                print(f"error: no image parameters found in the defaults file {label} — NOTHING was verified "
                      f"({DEFAULTS_PAGE})", file=sys.stderr)
                return 2
            versions.append((label, parameters))
    except (OSError, urllib.error.URLError) as err:
        print(f"error: cannot load the image parameters ({err}) — NOTHING was verified", file=sys.stderr)
        return 2
    print(f"defaults: {', '.join(label for label, _ in versions)}")

    failed = False
    for path in args.advisories:
        markdown = path.read_text()
        errors = check_advisory(markdown, versions if len(versions) > 1 else versions[0][1])
        failed = failed or bool(errors)
        for error in errors:
            print(f"{path}: {error}")
        if not errors:
            print(f"{path}: ok ({len(snippets(markdown))} block(s) with image parameters)")
    if failed:
        print(f"\nThe image parameters are defined in {DEFAULTS_PAGE}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
