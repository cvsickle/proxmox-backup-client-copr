# AGENTS.md

## Purpose

This repo holds the RPM packaging for `proxmox-backup-client`. It is built by Fedora COPR for a Fedora bootc image (`quay.io/fedora/fedora-bootc:latest`).

- **Targets:** Fedora chroots, `x86_64` and `aarch64` (current Fedora, plus rawhide if enabled).
- **Upstream:** <https://git.proxmox.com/?p=proxmox-backup.git> (Rust, Cargo workspace). Tags look like `v4.2.15`.
- **Scope:** packaging only. This repo contains the spec file and the SRPM build glue. Don't add upstream source code, vendored crates, or built artifacts.

## Layout

- `proxmox-backup-client.spec`: the RPM spec file.
- `.copr/Makefile`: `srpm` (COPR calls this: clone the upstream tag, apply the patches and lockfile, `cargo vendor`, tar, `rpmbuild -bs`) and `lockfile` (regenerate `.copr/Cargo.lock`).
- `.copr/cargo-patches.toml`: `[patch.crates-io]` entries for the ~54 Proxmox crates that aren't on crates.io, pinned to commits in `git.proxmox.com` repos (`proxmox`, `pxar`, `proxmox-fuse`, `pathpatterns`). It's passed with `cargo --config` and copied into the tarball's `.cargo/config.toml`. Upstream's `Cargo.toml` is never edited.
- `.copr/Cargo.lock`: the committed lockfile. Upstream doesn't ship one.
- `.devcontainer/`: a Fedora dev container with `rpmbuild`, `mock`, `rpmlint`, `copr-cli`, and Rust tooling.
- `.vscode/tasks.json`: tasks for linting and building (`rpmlint spec`, `build SRPM`, `mock build (x86_64)`). The mock task depends on `build SRPM`.
- `.gitignore`: excludes build outputs and RPMs.

## Rules

- COPR builds have **no network access**. All Cargo dependencies must be vendored by the SRPM step, and `%build` must use `--offline --locked`.
- A version bump is automatic. Renovate watches `upstream_version` in the spec (git tags of `proxmox-backup`) and opens a PR. Its post-upgrade step runs `python3 .copr/update-pins.py`, which sets `upstream_commit`, the `cargo-patches.toml` revs, and regenerates `.copr/Cargo.lock`. Don't edit those by hand. The Makefile reads the version from the spec, and `%autochangelog` generates the changelog from commits, so the script touches neither.
- Pin revs are the newest commit no newer than the upstream tag whose crate versions satisfy every requirement in upstream's manifests. Don't just use "last commit before the tag date": Proxmox often bumps a crate's major version before `proxmox-backup` catches up (v4.2.10 broke that way).
- `update-pins.py` needs only `python3`, `git`, and `cargo`, because Renovate's slim image installs only `python` and `rust` (`installTools`). Don't add `make` or other tools to it.
- `.github/workflows/build-pr.yml` builds the SRPM and RPM on PRs when package-relevant files change. `main` is protected, so every change arrives through a PR. Use its `Build Status` job as the required check, because it passes when the build is skipped. A Renovate PR is good only if that check passes.
- `docs/` and `.github/workflows/sync_codeberg.yaml` are excluded from the build filter. When you add other files that don't affect the package, add them to the filter's exclusion list too.
- To update manually, change `upstream_version` in the spec and run `python3 .copr/update-pins.py`.
- Renovate's post-upgrade command must be listed in `RENOVATE_ALLOWED_COMMANDS` in `.github/workflows/renovate.yml`.
- Upstream ships a Debian-only `.cargo/config.toml`. The Makefile deletes it.
- `pbs-buildcfg` calls `git rev-parse` unless `REPOID` is set. The spec sets it from `upstream_commit`.
- Use Fedora packaging conventions: `%{?dist}` in `Release`, SPDX license identifiers, and no hardcoded paths (use `%{_bindir}` and similar macros).
- Never commit secrets, including `~/.config/copr` tokens, or generated files (`out/`, `build/`, `vendor/`, `*.rpm`). `.gitignore` covers these.
- Spec tags must not have trailing `#` comments. RPM treats them as part of the value, so `BuildRequires: foo  # note` fails to parse. Put notes on their own `#` lines above the tag.
- The dev container does not mount `~/.config/copr`. Submitting builds needs credentials supplied by the owner outside the repo.
- Don't claim a build works unless you ran it. State what you verified and what you didn't.
- Never run git commit, git push, git add, git stash, git reset, git checkout, git rebase, or git merge. Edit files in the working tree only. I review, commit, and push myself.
- If a change to the dev container is required, make sure you ask me if it's okay to make that change. Be sure to explain why it's necessary.

## Build and verify

Run these inside the dev container, or on any Fedora host with the same tools:

```sh
# 1. Lint the spec
rpmlint proxmox-backup-client.spec

# 2. Build the SRPM into out/ (needs network, for cargo vendor)
make -f .copr/Makefile srpm

# 3. Build the binary RPM in a clean chroot, as COPR does
mock -r fedora-$(rpm -E %fedora)-x86_64 --rebuild out/*.src.rpm
#   (use fedora-rawhide-x86_64 if mock has no config for your release)

# 4. Check the result
rpmlint /var/lib/mock/*/result/*.rpm
rpm -qpl /var/lib/mock/*/result/proxmox-backup-client-*.x86_64.rpm   # expect /usr/bin/proxmox-backup-client
```

A change is verified when steps 1–3 pass with no new rpmlint errors and the RPM installs `/usr/bin/proxmox-backup-client`. aarch64 is built natively by COPR, so don't try to build it locally.

At times you will need to review recent build logs from the GitHub actions. You can use `gh` to get this information, but I will need to login for you before that tool will work. If you try to get information and find that it's not authorized, let me know that I need to run `gh auth login` for you to have the information you need.

## Publishing

Builds run on COPR from the Git source using the **make_srpm** method. The make_srpm chroot is minimal and runs as root, so the Makefile's `tools` target installs `git cargo rpm-build tar gzip` with `dnf` when they are missing. The COPR web UI has no build-deps field for make_srpm. The project setting "Enable internet access during builds" is on. Submitting a build or changing COPR project settings needs the owner's credentials, so don't attempt it unless the user asks.

## Status

Verified on Fedora 45 x86_64: the SRPM builds, `mock` builds offline, and the RPM installs `/usr/bin/proxmox-backup-client` (`version` reports 4.2.15). rpmlint reports 0 errors. aarch64 has not been tested.
