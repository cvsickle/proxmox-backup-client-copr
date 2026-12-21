PKG     := proxmox-backup-client

# Repo root, independent of the directory make is run from.
TOP     := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..)
outdir  ?= $(TOP)/out
spec    ?= $(TOP)/$(PKG).spec

# Pull version from spec file.
VERSION := $(shell awk '/^%global[ \t]+upstream_version/ {print $$3; exit}' $(spec))
ifeq ($(VERSION),)
$(error could not read upstream_version from $(spec))
endif

TAG     := v$(VERSION)
SRC     := https://git.proxmox.com/git/proxmox-backup.git
SRCDIR  := $(TOP)/build/proxmox-backup-$(VERSION)
# Many Proxmox crates are not on crates.io; this pins them to git commits.
PATCHES := $(TOP)/.copr/cargo-patches.toml
LOCK    := $(TOP)/.copr/Cargo.lock

# COPR's make_srpm chroot is minimal and runs as root; install missing tools.
# No-op where they already exist (dev container, CI).
tools:
	@missing=""; for t in git cargo rpmbuild tar gzip rpmautospec; do \
		command -v $$t >/dev/null 2>&1 || missing="$$missing $$t"; \
	done; \
	if [ -n "$$missing" ]; then \
		echo "installing:$$missing"; \
		dnf -y install git cargo rpm-build tar gzip rpmautospec; \
	fi

# Fresh upstream checkout. Upstream's .cargo/config.toml points cargo at
# Debian system crates, so it is removed.
checkout: tools
	rm -rf $(TOP)/build && mkdir -p $(TOP)/build
	git clone --depth 1 --branch $(TAG) $(SRC) $(SRCDIR)
	rm -f $(SRCDIR)/.cargo/config.toml

# Regenerate .copr/Cargo.lock (run after a version bump or patch rev change).
lockfile: checkout
	cd $(SRCDIR) && cargo --config $(PATCHES) generate-lockfile
	cp $(SRCDIR)/Cargo.lock $(LOCK)

# Build the SRPM with all dependencies vendored (COPR builds are offline).
srpm: checkout
	test -f $(LOCK) || { echo "missing .copr/Cargo.lock: run 'make -f .copr/Makefile lockfile'"; exit 1; }
	cp $(LOCK) $(SRCDIR)/Cargo.lock
	mkdir -p $(SRCDIR)/.cargo
	cd $(SRCDIR) && cargo --config $(PATCHES) vendor --locked vendor > vendor-config.toml
	cat $(PATCHES) $(SRCDIR)/vendor-config.toml > $(SRCDIR)/.cargo/config.toml
	rm $(SRCDIR)/vendor-config.toml
	tar -C $(TOP)/build -czf $(TOP)/build/$(PKG)-$(VERSION)-vendored.tar.gz proxmox-backup-$(VERSION)
	git config --global --add safe.directory $(TOP)
	@echo "packaging repo shallow: $$(git -C $(TOP) rev-parse --is-shallow-repository)"
	if [ "$$(git -C $(TOP) rev-parse --is-shallow-repository)" = true ]; then \
		git -C $(TOP) fetch --unshallow; \
	fi
	rpmautospec process-distgit $(spec) $(TOP)/build/$(PKG).spec
	mkdir -p $(outdir)
	rpmbuild -bs \
		--define "_sourcedir $(TOP)/build" \
		--define "_srcrpmdir $(outdir)" \
		$(TOP)/build/$(PKG).spec

.PHONY: tools checkout lockfile srpm