# AGENTS.md

Notes for people and coding agents who change this repository.

## Documentation

Each topic of the LabConstrictor documentation has one owner page; every other page links to it instead of copying it. The table of owners is in LabConstrictor-Site's `AGENTS.md`, section "Sources of truth" (<https://github.com/CellMigrationLab/LabConstrictor-Site/blob/main/AGENTS.md#sources-of-truth>).

This repository owns these pages. LabConstrictor-Site fetches them and publishes them. Their first heading is the menu title on the site. Relative links are fine: the site resolves them (a link to another published page becomes that page, a link to any other file becomes the file on GitHub).

| Page | Track | On the LabConstrictor website |
|---|---|---|
| `docs/user-guide.md`, "Use apps inside napari, Fiji and QuPath" | Use an app | <https://cellmigrationlab.github.io/LabConstrictor-Site/guides/image-software/> |
| `docs/CAPABILITIES.md`, "What works where" | Use an app | <https://cellmigrationlab.github.io/LabConstrictor-Site/guides/capabilities/> |
| `docs/AUTHORING.md`, "Writing tools" | Connect an app | <https://cellmigrationlab.github.io/LabConstrictor-Site/guides/writing-tools/> |
| `docs/MANIFEST.md`, "Tool markers" | Connect an app | <https://cellmigrationlab.github.io/LabConstrictor-Site/guides/tool-markers/> |
| `docs/HOST_FEATURES.md`, "What each host does with each feature" | Connect an app | <https://cellmigrationlab.github.io/LabConstrictor-Site/guides/host-features/> |
| `docs/INSTALL.md`, "Install LabConstrictor Tools" | Connect an app | <https://cellmigrationlab.github.io/LabConstrictor-Site/guides/tools-install/> |
| `docs/OPERATIONS.md`, "Operations: shared installs, security, troubleshooting" | Connect an app | <https://cellmigrationlab.github.io/LabConstrictor-Site/guides/tools-operations/> |
| `docs/PUBLISHING.md`, "Publish the plugins and apps" | Connect an app | <https://cellmigrationlab.github.io/LabConstrictor-Site/guides/publishing/> |
| `docs/REPOSITORIES.md`, "Where the LabConstrictor tools live" | Connect an app | <https://cellmigrationlab.github.io/LabConstrictor-Site/guides/repositories/> |
| `docs/LABCONSTRICTOR_INTEGRATION.md`, "How the template registers an app's tools" | Connect an app | <https://cellmigrationlab.github.io/LabConstrictor-Site/guides/template-registration/> |
| `docs/PROTOCOL.md`, "Protocol reference" | Connect an app | <https://cellmigrationlab.github.io/LabConstrictor-Site/guides/protocol/> |

It also owns the developer topics: the protocol, the manifest, what each host does with each feature, testing, releases and tags, shared and network installs, security, and the install of `labconstrictor-tools` itself.

Pages owned elsewhere, which pages here link to and never copy:

- Install an app (installer steps, the Windows and macOS warnings, updating): the template, <https://cellmigrationlab.github.io/LabConstrictor-Site/guides/install/>.
- Install and open each plugin (commands, menu paths, current release): `docs/user-guide.md` of LabConstrictor-napari, LabConstrictor-Fiji and LabConstrictor-QuPath, at <https://cellmigrationlab.github.io/LabConstrictor-Site/guides/napari/>, `/guides/fiji/` and `/guides/qupath/`.
- The Tools tag that app installers pin: `LC_TOOLS_PIN` in the template's `app/bash_bat_scripts/post_install.sh` and `post_install.bat`.

Every page a user or a tool author needs is on LabConstrictor-Site; maintainers' material (TESTING.md, REGRESSION_LEDGER.md, SPEC_WRONG_SCIENCE.md, CONFORMANCE.md) stays on GitHub. This repository's GitHub Pages site (<https://cellmigrationlab.github.io/LabConstrictor-Tools/>) is only redirects: `scripts/build_redirect_site.py` sends each address of the old docs site to the page's new home (keeping a `#section`). A new page in docs/ needs a line there (its website address, or `NOT_PUBLISHED` for a maintainers' page), or that build fails.

## Before you say it is done

- `black --check .`, `ruff check .`, `python scripts/check_annotations.py`, `mypy` and `vulture labconstrictor_tools tests/vulture_whitelist.py --min-confidence 80`.
- In `tests/`: `python -m unittest discover -v -p "test_*.py"`.
- New tests follow the rule in [docs/TESTING.md](docs/TESTING.md): they call the production code, and work out the expected value without it.
- Do not loosen a check or a test to make it pass. Say what you ran, and what you could not.

## Independent review

Before a change to code, checks, Actions, schemas, licences or what becomes public is merged, an agent
that did not write it reviews it. Start one without this conversation, or ask the owner to. Give it the
number of the pull request, and say what is unfinished on purpose. A corrected typo or an ordinary new
record does not need this.

If you are the reviewer:

- Follow this section as it is on `main`. Change nothing on GitHub; work in your own new copy.
- Read the change before you run it. If it comes from a stranger, run it only where there are no
  passwords or private files. Use invented data, and keep private details out of the report.
- Check that each claim in the description is true, and that the pull request points at `main`.
- Run the checks and builds on `main` and on the change, without steps that publish or write issues.
  Compare the results: the description must explain every difference.
- Try to break it: files that passed before, things people really do, mistakes, and tests that cannot fail.
- Look for private information that becomes public, permissions that are too wide, owners or licences
  that nothing confirms, and other places that need the same change.
- Report first in two plain sentences: is it safe, and what must the owner decide? Then the verdict
  (merge, merge after corrections, or do not merge) and the commit, and the problems, the most serious
  first: where, how you showed it, what happens because of it, and the smallest correction. Say what you
  only suspect and what you could not check. No remarks about style.

If you wrote the change, check each finding before you correct it; a reviewer can be wrong. Tell the owner
which ones you did not follow and why. Do not merge unless the owner asked you to.
