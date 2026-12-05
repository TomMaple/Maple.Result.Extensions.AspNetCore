#!/usr/bin/env python3
"""Decides what the `publish` job of *Publish* still has to do, so that re-running it is idempotent.

Usage:
  release_state.py <tag> <version> <packages-dir> <build-attempt> <run-attempt>

Reads the versions on nuget.org and the assets of the GitHub release (`gh api`; needs GH_TOKEN and GH_REPO), compares
them with the packages in <packages-dir>, and prints step outputs for "$GITHUB_OUTPUT":
  action=noop|publish   noop: the version of every package is on NuGet, and every package and the attestation bundle
                        are attached to the release.
  push=true|false       push to NuGet (the version of a package is not there yet; the push skips a duplicate).
  upload=<names>        the packages missing from the release, space-separated.
  bundle=<name>         the name to attach the attestation bundle as (`<package>.sigstore.json`), when the release does
                        not have it yet; empty otherwise. An attached bundle is never replaced, and its digest is not
                        compared: each attestation of the same package is valid.
Exits with an error instead of attaching a package that differs from what is already published:
- an asset on the release has a different SHA-256 than the package built here;
- the version of a package is already on NuGet, but the package was built in this run attempt (attempt 1 of a
  version published elsewhere, or *Re-run all jobs*), so it cannot be the package that was pushed. *Re-run failed
  jobs* reuses the first build and passes.
"""

import hashlib
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

NUGET_INDEX = "https://api.nuget.org/v3-flatcontainer/{id}/index.json"
# The repository holds two packages that share one version and are released together.
PACKAGE_IDS = ("maple.result.extensions.aspnetcore", "maple.result.extensions.functions.worker.aspnetcore")


def bundle_name(local):
    """The asset name of the attestation bundle: the name of the .nupkg with `.sigstore.json` instead of `.nupkg`.

    Scorecard (Signed-Releases) counts a release asset with this extension as a signature. One bundle covers both
    packages; it is named after the first .nupkg in name order (Maple.Result.Extensions.AspNetCore).
    """
    nupkg = next(name for name in sorted(local) if name.endswith(".nupkg"))
    return nupkg.removesuffix(".nupkg") + ".sigstore.json"


def decide(on_nuget, local, assets, rebuilt, bundle, any_on_nuget=None):
    """Returns (action, push, upload, bundle to attach or "") or raises ValueError.

    on_nuget:     the version of every package is on NuGet.
    any_on_nuget: the version of at least one package is on NuGet (defaults to on_nuget).

    local:  {file name: sha256} of the packages built for this release.
    assets: {file name: sha256 or None} already attached to the release (None: digest unknown).
    bundle: the asset name of the attestation bundle (bundle_name).
    """
    missing = sorted(name for name in local if name not in assets)
    attach = "" if bundle in assets else bundle
    if on_nuget and not missing and not attach:
        return "noop", False, [], ""

    mismatched = sorted(
        name for name in local if name in assets and assets[name] is not None and assets[name] != local[name])
    if mismatched:
        raise ValueError(
            f"The release already has {', '.join(mismatched)} with a different SHA-256 than the package built in "
            "this run. Use 'Re-run failed jobs' (it reuses the first build), or delete those assets from the "
            "release if they are wrong.")

    if (on_nuget if any_on_nuget is None else any_on_nuget) and rebuilt:
        raise ValueError(
            "The version of a package is already on NuGet, but it was built in this run attempt, so it is not the "
            "package that was pushed. Use 'Re-run failed jobs' (it reuses the first build), or attach the original "
            "package to the release by hand.")

    return "publish", not on_nuget, missing, attach


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def nuget_versions(package_id):
    try:
        with urllib.request.urlopen(NUGET_INDEX.format(id=package_id), timeout=30) as response:
            return json.load(response)["versions"]
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return []
        raise


def release_assets(tag):
    output = subprocess.run(
        ["gh", "api", f"repos/{{owner}}/{{repo}}/releases/tags/{tag}", "--jq", ".assets"],
        check=True, capture_output=True, text=True).stdout
    assets = {}
    for asset in json.loads(output or "[]"):
        digest = asset.get("digest") or ""
        assets[asset["name"]] = digest.removeprefix("sha256:") if digest.startswith("sha256:") else None
    return assets


def main(args):
    if len(args) != 5:
        sys.exit(__doc__)
    tag, version, packages_dir, build_attempt, run_attempt = args

    local = {name: sha256(os.path.join(packages_dir, name))
             for name in sorted(os.listdir(packages_dir)) if name.endswith((".nupkg", ".snupkg"))}
    if not any(name.endswith(".nupkg") for name in local):
        sys.exit(f"::error::No .nupkg in {packages_dir}.")

    published = {package_id: version.lower() in nuget_versions(package_id) for package_id in PACKAGE_IDS}
    on_nuget = all(published.values())
    any_on_nuget = any(published.values())
    assets = release_assets(tag)
    rebuilt = build_attempt == run_attempt
    print(f"NuGet has {version}: {published}; release assets: {sorted(assets) or 'none'}; "
          f"package built in this attempt: {rebuilt} (build {build_attempt}, run {run_attempt})", file=sys.stderr)

    try:
        action, push, upload, bundle = decide(on_nuget, local, assets, rebuilt, bundle_name(local), any_on_nuget)
    except ValueError as error:
        sys.exit(f"::error::{error}")

    if action == "noop":
        print(f"::notice::{tag} is already published (NuGet, the packages and the attestation bundle on the release); "
              "nothing to do.", file=sys.stderr)
    print(f"action={action}")
    print(f"push={str(push).lower()}")
    print(f"upload={' '.join(upload)}")
    print(f"bundle={bundle}")


if __name__ == "__main__":
    main(sys.argv[1:])
