# Proxmox Backup Client (COPR)

[![Copr build status](https://copr.fedorainfracloud.org/coprs/cvsickle/proxmox-backup-client/package/proxmox-backup-client/status_image/last_build.png)](https://copr.fedorainfracloud.org/coprs/cvsickle/proxmox-backup-client/package/proxmox-backup-client/) &nbsp; [![renovate](https://github.com/cvsickle/proxmox-backup-client-copr/actions/workflows/renovate.yml/badge.svg)](https://github.com/cvsickle/proxmox-backup-client-copr/actions/workflows/renovate.yml)

---

This is a [COPR](https://copr.fedorainfracloud.org/coprs/cvsickle/proxmox-backup-client/) for the `proxmox-backup-client` package, built for `x86_64` and `aarch64`.

See [git.proxmox.com](https://git.proxmox.com/?p=proxmox-backup.git;a=summary) for more information about the package.

## Installation

Builds are available for Fedora on `x86_64` and `aarch64`.

### Fedora (dnf)

Enable the COPR and install the package:

```sh
sudo dnf copr enable cvsickle/proxmox-backup-client
sudo dnf install proxmox-backup-client
```

On an rpm-ostree or bootc system, download the repo file and layer the package with `rpm-ostree`:

```sh
sudo curl -o /etc/yum.repos.d/_copr_cvsickle-proxmox-backup-client.repo \
  https://copr.fedorainfracloud.org/coprs/cvsickle/proxmox-backup-client/repo/fedora-$(rpm -E %fedora)/cvsickle-proxmox-backup-client-fedora-$(rpm -E %fedora).repo
sudo rpm-ostree install proxmox-backup-client
systemctl reboot
```

### BlueBuild

Add the COPR and the package to the `dnf` module in your recipe (`recipe.yml`):

```yaml
modules:
  - type: dnf
    repos:
      copr:
        - cvsickle/proxmox-backup-client
      cleanup: true
    install:
      packages:
        - proxmox-backup-client
```

Rebuild your image after changing the recipe.

## Mirrors

- GitHub - [https://github.com/cvsickle/proxmox-backup-client-copr](https://github.com/cvsickle/proxmox-backup-client-copr)
- Codeberg - [https://codeberg.org/cvsickle/proxmox-backup-client-copr](https://codeberg.org/cvsickle/proxmox-backup-client-copr)
- Forgejo - [https://git.cvsickle.dev/cvsickle/proxmox-backup-client-copr](https://git.cvsickle.dev/cvsickle/proxmox-backup-client-copr)

## License

This repository contains two kinds of files under different licenses:

- **Packaging** (`proxmox-backup-client.spec`, `.copr/`, `.devcontainer/`, `.vscode/`, `.github/`, and other files in this repo that are not upstream source): MIT License. See [`LICENSE`](LICENSE).
- **Packaged software** (`proxmox-backup-client`, built from upstream `proxmox-backup` at the tag in `upstream_version`): GNU Affero General Public License v3.0 or later (`AGPL-3.0-or-later`). Upstream's license terms apply to the built RPMs and to the source they contain. See [git.proxmox.com](https://git.proxmox.com/?p=proxmox-backup.git;a=blob;f=debian/copyright) and `debian/copyright` in the upstream tree. Bundled crates may carry their own licenses.
