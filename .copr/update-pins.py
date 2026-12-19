#!/usr/bin/env python3
"""Sync every version-dependent pin to the upstream version in the spec.

Reads `upstream_version` from proxmox-backup-client.spec, then:
- sets `upstream_commit` in the spec and `VERSION` in .copr/Makefile
- regenerates .copr/cargo-patches.toml: each Proxmox crate that upstream
  needs is pinned to the newest commit of its repo that is (a) no newer than
  the upstream tag and (b) has crate versions matching every version
  requirement upstream declares. (b) matters: Proxmox often bumps a crate's
  major version shortly before proxmox-backup catches up.
- adds a %changelog entry if this version is not already listed
- regenerates .copr/Cargo.lock

Run by Renovate (postUpgradeTasks) or by hand. Safe to re-run.
Needs only python3 (3.11+), git and cargo, so it works in Renovate's
slim image with installTools {python, rust}.
"""

import datetime
import glob
import os
import re
import subprocess
import tempfile
import tomllib

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = os.path.join(TOP, "proxmox-backup-client.spec")
MAKEFILE = os.path.join(TOP, ".copr", "Makefile")
PATCHES = os.path.join(TOP, ".copr", "cargo-patches.toml")
LOCK = os.path.join(TOP, ".copr", "Cargo.lock")

GIT = "https://git.proxmox.com/git"
UPSTREAM = f"{GIT}/proxmox-backup.git"
PATCH_REPOS = ["proxmox", "pxar", "proxmox-fuse", "pathpatterns"]
# How far back from the tag date to look for a commit matching all requirements.
MAX_COMMITS = 1000


def run(*args, cwd=None):
    """Run a command and return its stdout. Stderr goes to the console."""
    result = subprocess.run(
        args, cwd=cwd, check=True, text=True, stdout=subprocess.PIPE
    )
    return result.stdout.strip()


def manifests(root):
    for path in glob.glob(os.path.join(root, "**", "Cargo.toml"), recursive=True):
        with open(path, "rb") as f:
            yield tomllib.load(f)


def dependency_requirements(root):
    """Map each dependency name in the tree to its list of version requirements."""
    reqs = {}
    for data in manifests(root):
        tables = [data.get("workspace", {}).get("dependencies", {})]
        for key in ("dependencies", "dev-dependencies", "build-dependencies"):
            tables.append(data.get(key, {}))
        for target in data.get("target", {}).values():
            for key in ("dependencies", "build-dependencies"):
                tables.append(target.get(key, {}))
        for table in tables:
            for name, spec in table.items():
                req = spec if isinstance(spec, str) else spec.get("version")
                reqs.setdefault(name, [])
                if req:
                    reqs[name].append(req)
    return reqs


def package_names(root):
    return {d["package"]["name"] for d in manifests(root) if "package" in d}


def parse_version(text):
    nums = [int(n) for n in re.findall(r"\d+", text.split("-")[0].split("+")[0])]
    return nums[:3]


def matches(req, version):
    """True if `version` satisfies the Cargo version requirement `req`."""
    ver = parse_version(version)
    ver += [0] * (3 - len(ver))
    for part in req.split(","):
        part = part.strip()
        if part in ("", "*"):
            continue
        op = re.match(r"^(\^|~|=|>=|<=|>|<)?\s*", part).group(1) or "^"
        want = parse_version(part)
        n = len(want)
        full = want + [0] * (3 - n)
        if op == "=":
            ok = ver[:n] == want
        elif op == ">":
            ok = ver > full if n == 3 else ver[:n] > want
        elif op == ">=":
            ok = ver >= full
        elif op == "<":
            ok = ver < full
        elif op == "<=":
            ok = ver <= full if n == 3 else ver[:n] <= want
        elif op == "~":
            ok = ver >= full and ver[: max(1, min(n, 2))] == full[: max(1, min(n, 2))]
        else:  # caret: compatible within the first non-zero component
            keep = next((i + 1 for i, x in enumerate(full[:n]) if x), n)
            ok = ver >= full and ver[:keep] == full[:keep]
        if not ok:
            return False
    return True


def crate_versions(repo, rev, cache):
    """Map crate name -> version for every Cargo.toml package at `rev`."""
    out = run("git", "-C", repo, "ls-tree", "-r", rev)
    found = {}
    for line in out.splitlines():
        meta, path = line.split("\t", 1)
        if not path.endswith("Cargo.toml") or path.count("/") > 2:
            continue
        blob = meta.split()[2]
        if blob not in cache:
            try:
                pkg = tomllib.loads(run("git", "-C", repo, "cat-file", "-p", blob))
                pkg = pkg.get("package", {})
            except tomllib.TOMLDecodeError:
                pkg = {}
            cache[blob] = (pkg.get("name"), pkg.get("version"))
        name, version = cache[blob]
        if name and isinstance(version, str):
            found[name] = version
    return found


def pick_rev(repo, tag_date, reqs):
    """Newest commit no newer than tag_date whose crates satisfy `reqs`."""
    revs = run("git", "-C", repo, "rev-list", f"--max-count={MAX_COMMITS}",
               f"--before={tag_date}", "HEAD").split()
    cache = {}
    bad = []
    for rev in revs:
        versions = crate_versions(repo, rev, cache)
        bad = [
            f"{name} {versions[name]} does not match {req}"
            for name in reqs.keys() & versions.keys()
            for req in reqs[name]
            if not matches(req, versions[name])
        ]
        if not bad:
            return rev, versions
    raise SystemExit(
        f"No commit in {repo} within {MAX_COMMITS} commits before {tag_date} "
        f"satisfies upstream's requirements. Last mismatch: {bad[:3]}"
    )


def read(path):
    with open(path) as f:
        return f.read()


def write(path, text):
    with open(path, "w") as f:
        f.write(text)


def add_changelog(spec, version, maintainer_source):
    if re.search(rf"^\* .* - {re.escape(version)}-\d+", spec, re.M):
        return spec
    maintainer = re.search(
        r"^\* \w+ \w+ \d+ \d+ (.+?) - \S+$", maintainer_source, re.M
    ).group(1)
    today = datetime.date.today().strftime("%a %b %d %Y")
    entry = f"* {today} {maintainer} - {version}-1\n- Update to upstream {version}\n"
    return spec.replace("%changelog\n", "%changelog\n" + entry, 1)


def main():
    spec = read(SPEC)
    version = re.search(r"^%global upstream_version (\S+)$", spec, re.M).group(1)
    tag = f"v{version}"

    with tempfile.TemporaryDirectory() as work:
        upstream = os.path.join(work, "upstream")
        run("git", "clone", "-q", "--depth", "1", "--branch", tag, UPSTREAM, upstream)
        commit = run("git", "-C", upstream, "rev-parse", "HEAD")
        tag_date = run("git", "-C", upstream, "log", "-1", "--format=%cI", "HEAD")

        reqs = dependency_requirements(upstream)
        wanted = set(reqs) - package_names(upstream)

        crate_repo = {}
        for repo in PATCH_REPOS:
            path = os.path.join(work, repo)
            run("git", "clone", "-q", "--bare", f"{GIT}/{repo}.git", path)
            rev, versions = pick_rev(path, tag_date, {n: reqs[n] for n in wanted})
            for name in versions:
                crate_repo[name] = (repo, rev)

        lines = [
            f"# Generated by .copr/update-pins.py from upstream {tag} (tag date {tag_date}).",
            "# Do not edit by hand.",
            "[patch.crates-io]",
        ]
        for name in sorted(wanted & set(crate_repo)):
            repo, rev = crate_repo[name]
            lines.append(f'{name} = {{ git = "{GIT}/{repo}.git", rev = "{rev}" }}')
        write(PATCHES, "\n".join(lines) + "\n")

        # Same steps as `make -f .copr/Makefile lockfile`, without needing make.
        debian_cfg = os.path.join(upstream, ".cargo", "config.toml")
        if os.path.exists(debian_cfg):
            os.remove(debian_cfg)
        run("cargo", "--config", PATCHES, "generate-lockfile", cwd=upstream)
        write(LOCK, read(os.path.join(upstream, "Cargo.lock")))

    spec = re.sub(r"(?m)^(%global upstream_commit ).*$", rf"\g<1>{commit}", spec)
    spec = add_changelog(spec, version, spec)
    write(SPEC, spec)

    makefile = read(MAKEFILE)
    makefile = re.sub(
        r"(?m)^VERSION(\s+):=\s*\S+",
        lambda m: f"VERSION{m.group(1)}:= {version}",
        makefile,
        count=1,
    )
    write(MAKEFILE, makefile)

    print(f"Updated pins for {tag} ({commit[:12]}).")


if __name__ == "__main__":
    main()
