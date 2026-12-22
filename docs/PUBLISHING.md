# Publish the plugins and apps

Where each LabConstrictor plugin and app is released today. For maintainers of the plugins and for app authors.

If you only want to install something, use [Install an app](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/install/) or the guide of your plugin: [napari](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/napari/), [Fiji](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/fiji/) or [QuPath](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/qupath/).

## Where things stand

| What | How people install it today |
|---|---|
| Fiji plugin | Fiji's Updater, from the LabConstrictor update site; the Updater also installs new versions ([Fiji guide](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/fiji/)) |
| napari plugin | `pip install napari-labconstrictor` from PyPI, or by name in napari's plugin manager ([napari guide](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/napari/)) |
| QuPath extension | QuPath's extension manager, from the LabConstrictor catalog; QuPath announces updates ([QuPath guide](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/qupath/)) |
| Apps | The installer from the app's GitHub release, found through its page in the LabConstrictor App Centre |

Every release is a GitHub release made by a maintainer. The Fiji plugin is also on a Fiji update site, the QuPath extension is also in a QuPath extension catalog, and the napari plugin and Tools are also on PyPI.

## Fiji

Each release of [LabConstrictor-Fiji](https://github.com/CellMigrationLab/LabConstrictor-Fiji/releases) carries `labconstrictor-fiji-<tag>.jar`, a script zip and `SHA256SUMS`.

People install and update the plugin with Fiji's **Help > Update...**, from the update site <https://sites.imagej.net/LabConstrictor/>, as the [Fiji guide](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/fiji/) says. After a release's jar is built, tested and attached, the `update-site` workflow uploads it to the site. The site has no channel for test versions, so everybody who follows it gets every upload: only the release that GitHub marks as "Latest" is uploaded, and a prerelease stays off the site. The rules and the setup are in [The Fiji update site](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/fiji-reference/#the-fiji-update-site) of the Fiji reference.

## napari

The plugin is a Python package, `napari-labconstrictor`, in the repository [LabConstrictor-napari](https://github.com/CellMigrationLab/LabConstrictor-napari). It is on [PyPI](https://pypi.org/project/napari-labconstrictor/), and pip installs Tools ([labconstrictor-tools on PyPI](https://pypi.org/project/labconstrictor-tools/)) with it; the command is in the [napari guide](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/napari/).

Each published release of either repository is uploaded to PyPI by its `publish-pypi` workflow, after its checks: [Releases and tags](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/tools-operations/#releases-and-tags) for Tools, "Releasing" in the [napari plugin reference](https://github.com/CellMigrationLab/LabConstrictor-napari/blob/main/docs/REFERENCE.md#releasing) for the plugin. Release Tools first when the plugin needs a newer Tools: the plugin's workflow stops until pip can find that version on PyPI.

The releases so far are alphas. napari's plugin manager and the napari hub list only final versions, so the plugin appears in them from its first final release, `v0.1.0`; until then, people type its name in the plugin manager or use `pip`.

## QuPath

Each release of [LabConstrictor-QuPath](https://github.com/CellMigrationLab/LabConstrictor-QuPath/releases) carries `labconstrictor-qupath-<tag>.jar`, a single-file script and `SHA256SUMS`.

People install and update the extension with QuPath's **Extensions > Manage extensions**, from the catalog [qupath-catalog-labconstrictor](https://github.com/CellMigrationLab/qupath-catalog-labconstrictor), as the [QuPath guide](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/qupath/) says. The release workflow adds each release to the catalog's `catalog.json` after the jar is built, smoke-tested and attached, and keeps every earlier release. It adds only releases that are not marked as prereleases and whose tag QuPath can handle: `vMAJOR.MINOR.PATCH` or `vMAJOR.MINOR.PATCH-rcN` (QuPath 0.7 reads `v0.1.0-alpha.7` as `v0.1.0`). The rules and the setup are in [QuPath extension catalogue](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/qupath-reference/#qupath-extension-catalogue) of the QuPath reference.

## Apps

App authors do not publish to any store. To make an app available through the App Centre:

1. **Release.** A GitHub release of the app's repository builds the installers and attaches them ([Create executable installers](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/executable-creation/)).
2. **Describe.** The repository holds a small file, `labconstrictor-app.yaml`, that says what the app is ([Describe your app](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/app-manifest/)).
3. **List.** The author sends the repository address through the [submission form](https://cellmigrationlab.github.io/LabConstrictor-Site/submit/). A check runs on the file and the release; a maintainer then adds the app to the App Centre.

After that, the app's page always shows the latest release. The installers stay on the app's own GitHub release; the App Centre hosts no files.

The apps' tools need no publishing of their own. The installer registers them on the user's computer, and the plugins find them there.
