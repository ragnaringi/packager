# Packager

Packager generates installer project files from a single YAML configuration.

It currently creates:

- Inno Setup `.iss` files for Windows
- Packages.app `.pkgproj` files for macOS

Packager does **not** build the final installers itself. It generates project files that can then be opened/built with Inno Setup or Packages.app.

## Installation

Recommended, using `pipx`:

```bash
pipx install git+https://github.com/ragnaringi/packager.git
```

To install a specific release/tag:

```bash
pipx install git+https://github.com/ragnaringi/packager.git@v0.1.0
```

Alternatively, install with `pip`:

```bash
python -m pip install git+https://github.com/ragnaringi/packager.git
```

From a local checkout of this repository:

```bash
python -m pip install -e .
```

Check the install:

```bash
packager --help
```

## Usage

Generate installer project files:

```bash
packager examples/test_plugin.yml --project-dir generated
```

This writes generated `.iss` and `.pkgproj` files to `generated/`.

The `output.directory` field in the YAML is used by the generated installer projects as their build artifact output directory.

## Example config

```yaml
schemaVersion: 1

product:
  # Installer/project display name.
  # For Packages.app this becomes PROJECT_SETTINGS.NAME and affects the built .pkg name.
  name: Install Test Plugin

  # Actual product/plugin name.
  # Used for installer UI product text, source paths, destination paths, and filenames.
  productName: Test Plugin

  publisher: Test Company
  version: 1.0.0

  # Stable reverse-DNS-style product identifier.
  # Used for package identifiers and for deriving the default Inno AppId.
  identifier: com.test-company.test-plugin

  # Optional explicit Inno Setup AppId.
  # Use this if preserving compatibility with an existing Windows installer identity.
  # If omitted, Packager derives a stable UUID from product.identifier.
  # windowsAppId: CE1983A9-EE16-487B-B4CE-8FEC702863A3

  url: https://test_company.com

  # Custom product fields are allowed.
  # Any scalar product field can be used as a placeholder in string values.
  presetVendor: Test Company

output:
  # Build output directory used by the generated installer projects.
  # This is not where Packager writes the generated .iss/.pkgproj files;
  # use the CLI --project-dir option for that.
  directory: dist

  # Base name for generated project files and installer output names.
  baseName: "{productName}_Installer-{version}"

license:
  # Paths are relative to the YAML file.
  file: "../test-assets/Test_Plugin_EULA.rtf"

components:
  - id: vst3
    name: VST3
    description: "64-bit VST3 Plugins (.vst3)"
    source: "../test-assets/{productName}.vst3"
    targets:
      packages:
        # Packages destinations are folders.
        destination: "/Library/Audio/Plug-Ins/VST3"
      inno:
        # Inno destinations are also folders.
        # For bundle-like directory sources such as .vst3/.aaxplugin,
        # Packager appends the source folder name automatically.
        destination: "{commoncf64}\\VST3"

  - id: component
    name: Component
    description: "AU Plugin"
    source: "../test-assets/{productName}.component"
    targets:
      packages:
        destination: "/Library/Audio/Plug-Ins/Components"

  - id: aax
    name: AAX
    description: "AAX Plugins (Pro Tools)"
    source: "../test-assets/{productName}.aaxplugin"
    targets:
      packages:
        destination: "/Library/Application Support/Avid/Audio/Plug-Ins"
      inno:
        destination: "{commoncf64}\\Avid\\Audio\\Plug-Ins"

  - id: resources
    name: Resources
    description: "Resources"
    source: "../test-assets/BundledResources"

    # Copy the contents of BundledResources into the destination folder,
    # rather than copying the BundledResources folder itself.
    contentsOnly: true

    # Hidden files/folders such as .git, .gitignore, and .DS_Store are excluded by default.
    # Set includeHidden: true if a component really needs hidden files.
    # includeHidden: true

    targets:
      packages:
        destination: "/Library/Audio/Presets/{presetVendor}/{productName}"
      inno:
        destination: "{userappdata}\\{presetVendor}\\{productName}"
        flags:
          - recursesubdirs
          - createallsubdirs
          - comparetimestamp
```

## Placeholders

String values in the config can use placeholders from scalar fields under `product`.

For example:

```yaml
product:
  productName: Test Plugin
  version: 1.4.0
  presetVendor: Test Company

output:
  baseName: "{productName}_Installer-{version}"

components:
  - id: resources
    targets:
      packages:
        destination: "/Library/Audio/Presets/{presetVendor}/{productName}"
```

Common built-in product fields:

- `{name}`
- `{productName}`
- `{publisher}`
- `{version}`
- `{identifier}`

You may also define project-specific scalar fields under `product` and use them as placeholders.

Inno constants such as `{commoncf64}` and `{userappdata}` are preserved unless there is a matching product field.

## Notes

- `product.name` is the installer/project name, for example `Install Test Plugin`.
- `product.productName` is the actual product/plugin name, for example `Test Plugin`.
- `targets.packages.destination` and `targets.inno.destination` are destination folders.
- `contentsOnly: true` copies the contents of a directory into the destination.
- Hidden files are excluded by default.
- Components without a `packages` target are skipped for Packages.app.
- Components without an `inno` target are skipped for Inno Setup.