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

The first attempt (#14, run 48597971282) installed nono's `.deb` release with
`sudo apt-get install --yes ./nono-cli_0.83.0_amd64.deb`. apt planned 40 new
packages (nono plus GTK, GStreamer, Mesa and `gnome-keyring`), then failed with
exit code 100 (paths shortened):

```text
E: Failed to fetch https://security.ubuntu.com/…/libegl-mesa0_….deb  404  Not Found
E: Unable to fetch some archives, maybe run apt update or try with --fix-missing?
```

## What Did Not Work

- Installing the `.deb` as is: see the root cause. Running `apt-get update`
  first would likely have fixed the 404s, but CI would still have downloaded and
  installed 93 MB of desktop packages it never uses.

## Root Cause

Two problems combined:

- **A stale package index.** The step never ran `apt-get update`, so apt asked
  the mirrors for package versions the runner image's index listed but the
  mirrors no longer served.
- **Recommends.** The `.deb`'s control file has `Depends: libc6 (>= 2.34)` and
  `Recommends: 1password-cli | gnome-keyring`, checked on the 0.83.0 `.deb`.
  `apt-get install` installs Recommends by default, and `gnome-keyring` brought
  the desktop stack, which is what had to be downloaded. nono recommends a
  keyring for storing credentials on a desktop. CI does not need it: the
  tarball's binary runs `nono --version`, `nono pull` and
  `nono profile validate` without a keyring (not checked for other commands).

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
- If a `.deb` is ever needed on a runner, run `sudo apt-get update` before any
  `apt-get install`, and pass `--no-install-recommends` when the recommended
  packages are not needed.
- CI validates the profile on Linux but does not exercise the sandbox, which is
  only verified on macOS (see `docs/content/nono/security.md`).
