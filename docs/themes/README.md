# Themes

## devlab-theme

A copy of [DevLab] v1.4 (commit `6e9b53741a2e7c6a66b07146bca3203a38ee6258`),
released under the MIT license. Its license and the notices of what it bundles
are in the folder.

It is committed so that building the site needs no other repository. The
author's README asks people not to upload the theme to GitHub; the license
allows it, and the team chose to do so.

Only what the site needs is here: `theme.toml`, `sass/`, `templates/`,
`static/js/`, `static/vendor/`, `static/favicon.svg`, `third_party/` and the
license files. The theme's own site, starter, tests and demo images are left
out.

Do not edit these files: override them in `docs/templates/` or `docs/static/`
instead. To update, replace the folder with the same files from a newer tag,
update the version above, then run `just build-docs`.

[devlab]: https://codeberg.org/RiPetitor/devlab-theme
