%global upstream_version 4.2.15
# Upstream commit for tag v%%{upstream_version}; pbs-buildcfg embeds it.
%global upstream_commit bce28e9fd61111e422ce8c78da06405db5b387b1

Name:           proxmox-backup-client
Version:        %{upstream_version}
Release:        1%{?dist}
Summary:        Command-line client for Proxmox Backup Server
# Upstream debian/copyright: AGPL-3+. Bundled crates are not yet audited.
License:        AGPL-3.0-or-later
URL:            https://git.proxmox.com/?p=proxmox-backup.git
Source0:        %{name}-%{version}-vendored.tar.gz

BuildRequires:  cargo
BuildRequires:  rust
BuildRequires:  gcc
BuildRequires:  pkgconf
# Native libraries linked by crates in the client's dependency tree.
BuildRequires:  openssl-devel
BuildRequires:  libacl-devel
BuildRequires:  libxcrypt-devel
BuildRequires:  systemd-devel
BuildRequires:  libuuid-devel
BuildRequires:  fuse3-devel
BuildRequires:  libzstd-devel

%description
Command-line client for Proxmox Backup Server.

%prep
%autosetup -n proxmox-backup-%{version}

%build
# .cargo/config.toml (written by .copr/Makefile) holds the git patches
# and points cargo at vendor/. REPOID avoids a `git rev-parse` call.
REPOID=%{upstream_commit} cargo build --release --offline --locked -p proxmox-backup-client

%install
install -Dpm0755 target/release/proxmox-backup-client %{buildroot}%{_bindir}/proxmox-backup-client

%files
%license debian/copyright
%{_bindir}/proxmox-backup-client

%changelog
* Wed Dec 16 2026 cvsickle mail@cvsickle.com - 4.2.15-1
- Initial package