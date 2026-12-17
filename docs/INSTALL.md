# Install LabConstrictor Tools

You do not install `labconstrictor-tools` to use an app: the app's installer brings it. To install an app or a plugin, follow [Install an app](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/install/) and the [napari](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/napari/), [Fiji](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/fiji/) or [QuPath](https://cellmigrationlab.github.io/LabConstrictor-Site/guides/qupath/) guide.

Shared and network installs are in [Operations](OPERATIONS.md#many-apps-many-users-network-shares).

## What the plugins need from an app

* **labconstrictor-tools 0.3.0a1 or newer in the app** (tag `v0.3.0-alpha.1` or later). Fiji and QuPath leave out an app with an older or unknown Tools, or one without the features they need, and say why in their Log, for example: `this app's labconstrictor-tools 0.2.0rc1 is older than the 0.3.0a1 this host needs: update it`. The napari plugin itself requires `labconstrictor-tools>=0.3.0a1`. An app whose installer pins an older Tools works in the plugins only after a new release of the app ([Pinning Tools in app installers](OPERATIONS.md#pinning-tools-in-app-installers)).
* **At least one registered app.** A plugin with no app says so. Install an app, then rescan or restart the host.
* **The host named in the app's `hosts:` line** ([PROTOCOL.md](PROTOCOL.md#app-hosts-which-host-lists-an-app)). Installing a plugin does not install any app.

## Check an installed app

Run these with the app's own Python. On macOS and Linux:

    <install folder>/bin/python -m labconstrictor_tools list
    <install folder>/bin/python -m labconstrictor_tools doctor

On Windows:

    <install folder>\python.exe -m labconstrictor_tools list
    <install folder>\python.exe -m labconstrictor_tools doctor

`list` shows the app and its tools; `doctor` should show no cross. If a plugin's list is empty or an app is missing, these commands say why (an interpreter that is gone, a Tools that is too old). The log is `~/.labconstrictor/logs/labconstrictor.log` ([Operations](OPERATIONS.md#when-something-goes-wrong-logs)).

## Install labconstrictor-tools by hand

For development, or to add Tools to an environment yourself. The package is on [PyPI](https://pypi.org/project/labconstrictor-tools/):

    python -m pip install labconstrictor-tools

Every release is on PyPI, pre-releases included ([Releases and tags](OPERATIONS.md#releases-and-tags)). While there is no final version, this installs the newest pre-release. Once there is one, pip takes the newest final version, and a pre-release needs `--pre` or its exact version. To install a given release, name its version, for example `python -m pip install "labconstrictor-tools==0.3.0a6"` for the tag `v0.3.0-alpha.6`. To update, add `-U`.

Without access to PyPI, install the source archive of a release tag instead, never `main`. Take the tag from the [Releases page](https://github.com/CellMigrationLab/LabConstrictor-Tools/releases):

    python -m pip install https://github.com/CellMigrationLab/LabConstrictor-Tools/archive/refs/tags/<tag>.zip

The address is a source archive, so no `git` is needed. For an editable install of a checkout, see the [README](https://github.com/CellMigrationLab/LabConstrictor-Tools#development).
