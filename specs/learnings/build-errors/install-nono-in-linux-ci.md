---
title: Install nono in Linux CI from the pinned release tarball, not the .deb
date: 2026-12-10
updated: 2026-12-10
category: build-errors
status: active
tags: [nono, ci, github-actions, linux, apt]
modules: [.github/workflows/ci.yaml]
related: []
superseded_by:
---

# Install nono in Linux CI from the pinned release tarball, not the .deb

## Context

CI moved from macOS to `ubuntu-latest` runners (#14), because macOS runners are
scarce and jobs were cancelled before getting one. None of the CI tasks needs
macOS: `nono profile validate` checks a profile on any platform. The job still
needs the `nono` binary on Linux.

## Symptom

The first attempt installed nono's `.deb` release with `apt`. The step failed
with `404 Not Found` errors while fetching packages: apt was installing 39 extra
packages, desktop libraries pulled in through the package's recommended
dependency `1password-cli | gnome-keyring`.

## What Did Not Work

- `apt install ./nono_<version>_amd64.deb`: apt installs Recommends by default,
  and the keyring's desktop dependencies failed to download from the runner's
  mirror. Even when they download, they are slow and useless in CI, which only
  validates profiles and never stores a credential.

## Root Cause

The `.deb` is packaged for desktops, where nono uses a keyring for credentials,
so it recommends one. CI does not need it: the tarball's binary runs
`nono --version`, `nono pull` and `nono profile validate` without a keyring (not
checked for other commands).

## Solution

Download the release tarball, which holds only the binary, check it against its
published SHA-256, and put it on the `PATH` (`.github/workflows/ci.yaml:26-43`):

```yaml
env:
  GH_TOKEN: ${{ github.token }}
  NONO_VERSION: 0.83.0
  NONO_SHA256: e3e659589a8cfc7676d228c7e0657288f86c8cee83dce3947c7debeccce45aab
run: |
  tarball="nono-v${NONO_VERSION}-x86_64-unknown-linux-gnu.tar.gz"
  gh release download "v${NONO_VERSION}" --repo nolabs-ai/nono \
      --pattern "${tarball}" --dir "${RUNNER_TEMP}"
  echo "${NONO_SHA256}  ${RUNNER_TEMP}/${tarball}" | sha256sum --check
  mkdir -p "${RUNNER_TEMP}/nono"
  tar -xzf "${RUNNER_TEMP}/${tarball}" -C "${RUNNER_TEMP}/nono"
  echo "${RUNNER_TEMP}/nono" >> "${GITHUB_PATH}"
```

The step then started in seconds and the whole job ran in about 25 seconds.
`gh release download` uses the job's token, so it needs no extra permission
beyond `contents: read`.

## Prevention

- To update nono, change `NONO_VERSION` and `NONO_SHA256` together, taking the
  hash from the release's `SHA256SUMS.txt`; `sha256sum --check` fails the job if
  they disagree.
- If a `.deb` is ever needed elsewhere, install it with
  `apt-get install --no-install-recommends`.
- CI validates the profile on Linux but does not exercise the sandbox, which is
  only verified on macOS (see `SECURITY.md`).
