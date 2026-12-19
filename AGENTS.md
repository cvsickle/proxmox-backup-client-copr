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
- A version bump means updating `upstream_version` and `upstream_commit` in the spec, `VERSION` in `.copr/Makefile`, adding a `%changelog` entry, and pinning the revs in `.copr/cargo-patches.toml` to the last commit before the new upstream tag date. Then run `make -f .copr/Makefile lockfile` and commit the new `.copr/Cargo.lock`.
- Upstream ships a Debian-only `.cargo/config.toml`. The Makefile deletes it.
- `pbs-buildcfg` calls `git rev-parse` unless `REPOID` is set. The spec sets it from `upstream_commit`.
- Use Fedora packaging conventions: `%{?dist}` in `Release`, SPDX license identifiers, and no hardcoded paths (use `%{_bindir}` and similar macros).
- Never commit secrets, including `~/.config/copr` tokens, or generated files (`out/`, `build/`, `vendor/`, `*.rpm`). `.gitignore` covers these.
- Spec tags must not have trailing `#` comments. RPM treats them as part of the value, so `BuildRequires: foo  # note` fails to parse. Put notes on their own `#` lines above the tag.
- The dev container does not mount `~/.config/copr`. Submitting builds needs credentials supplied by the owner outside the repo.
- Don't claim a build works unless you ran it. State what you verified and what you didn't.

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

## Publishing

Builds run on COPR from the Git source using the **make_srpm** method. The project must allow network access during SRPM generation and list `srpm_build_deps`: `git make cargo rpm-build tar gzip`. Submitting a build or changing COPR project settings needs the owner's credentials, so don't attempt it unless the user asks.

## Status

Verified on Fedora 45 x86_64: the SRPM builds, `mock` builds offline, and the RPM installs `/usr/bin/proxmox-backup-client` (`version` reports 4.2.15). rpmlint reports 0 errors. aarch64 has not been tested.
