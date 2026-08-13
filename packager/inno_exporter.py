"""
inno_exporter.py

Exports Inno Setup .iss scripts from the shared installer YAML config.

Config file paths, such as component source paths and license paths, are treated
as relative to the YAML config file location. Inno Setup source paths in the .iss
file are written relative to the generated .iss file location.
"""

import os
import uuid
from pathlib import Path


BUNDLE_LIKE_SUFFIXES = (
    ".vst3",
    ".aaxplugin",
)


def export_inno_setup(config, out_path, config_dir, output_base_name):
    out_path = Path(out_path)
    config_dir = Path(config_dir)

    product = config["product"]
    license_file = config.get("license", {}).get("file")
    components = config.get("components", [])

    script_dir = out_path.parent

    inno_components = [
        component
        for component in components
        if "inno" in component.get("targets", {})
    ]

    lines = []
    lines.extend(make_setup_section(product, license_file, config_dir, script_dir, output_base_name))
    lines.append("")
    lines.extend(make_languages_section())
    lines.append("")
    lines.extend(make_types_section())
    lines.append("")

    if inno_components:
        lines.extend(make_components_section(inno_components))
        lines.append("")
        lines.extend(make_files_section(inno_components, config_dir, script_dir))
        lines.append("")

    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out_path}")


def make_setup_section(product, license_file, config_dir, script_dir, output_base_name):
    lines = [
        "[Setup]",
        f"AppId={{{{{make_app_id(product)}}}}}",
        f'AppName={escape_setup_value(product_name(product))}',
        f'AppVersion={escape_setup_value(str(product["version"]))}',
        f'AppPublisher={escape_setup_value(product["publisher"])}',
    ]

    if product.get("url"):
        url = escape_setup_value(product["url"])
        lines.extend([
            f"AppPublisherURL={url}",
            f"AppSupportURL={url}",
            f"AppUpdatesURL={url}",
        ])

    lines.extend([
        "",
        "UsePreviousAppDir=no",
        "DisableDirPage=yes",
        "",
        "; Default install location (not actually used for plugins, but required)",
        "DefaultDirName={commonpf64}",
        "",
        f"OutputBaseFilename={escape_setup_value(output_base_name)}",
        "Compression=lzma",
        "SolidCompression=yes",
        "ArchitecturesInstallIn64BitMode=x64",
    ])

    if license_file:
        lines.extend([
            "",
            "; =========================",
            "; EULA",
            "; =========================",
            f'LicenseFile={quote_iss_path(relative_asset_path(license_file, config_dir, script_dir))}',
        ])

    return lines


def make_languages_section():
    return [
        "[Languages]",
        'Name: "english"; MessagesFile: "compiler:Default.isl"',
    ]


def make_types_section():
    return [
        "[Types]",
        'Name: "full"; Description: "Full installation"',
    ]


def make_components_section(components):
    lines = ["[Components]"]

    for component in components:
        component_id = iss_component_id(component)
        description = component.get("description") or component.get("name") or component["id"]
        lines.append(
            f'Name: "{escape_iss_string(component_id)}"; '
            f'Description: "{escape_iss_string(description)}"; '
            "Types: full"
        )

    return lines


def make_files_section(components, config_dir, script_dir):
    lines = ["[Files]"]

    for component in components:
        inno_target = component["targets"]["inno"]
        destination = inno_target.get("destination", "")
        if not destination:
            continue

        lines.extend([
            "",
            "; =========================",
            f"; {component.get('name', component['id'])}",
            "; =========================",
            make_file_entry(component, config_dir, script_dir),
        ])

    return lines


def make_file_entry(component, config_dir, script_dir):
    inno_target = component["targets"]["inno"]

    source = relative_asset_path(component["source"], config_dir, script_dir)
    destination = inno_target["destination"]

    if is_directory_like(component["source"]):
        source = join_windows_path(source, "*")

        if not component_contents_only(component, inno_target):
            destination = join_windows_path(
                destination,
                Path(component["source"]).name,
            )

    flags = inno_target.get("flags", default_flags_for_component(component))

    parts = [
        f'Source: "{escape_iss_string(to_windows_path(source))}"',
        f'DestDir: "{escape_iss_string(destination)}"',
    ]

    if flags:
        parts.append(f'Flags: {" ".join(flags)}')

    if is_directory_like(component["source"]) and not include_hidden(component, inno_target):
        parts.append('Excludes: ".git,.gitignore,.DS_Store,*/.git,*/.gitignore,*/.DS_Store"')

    parts.append(f"Components: {iss_component_id(component)}")

    return "; ".join(parts) + ";"


def include_hidden(component, target):
    return bool(target.get("includeHidden", component.get("includeHidden", False)))


def component_contents_only(component, target):
    return bool(target.get("contentsOnly", component.get("contentsOnly", False)))


def default_flags_for_component(component):
    if is_directory_like(component["source"]):
        return [
            "recursesubdirs",
            "createallsubdirs",
            "ignoreversion",
        ]

    return [
        "ignoreversion",
    ]


def is_directory_like(source):
    path = Path(source)

    if path.suffix.lower() in BUNDLE_LIKE_SUFFIXES:
        return True

    return "." not in path.name


def iss_component_id(component):
    inno_target = component.get("targets", {}).get("inno", {})
    return inno_target.get("id", component["id"])


def output_base_filename(output):
    base_name = output["baseName"]
    return base_name


def product_name(product):
    return product.get("productName", product["name"])


def make_app_id(product):
    configured_app_id = product.get("windowsAppId")
    if configured_app_id:
        return str(configured_app_id).strip("{}")

    identifier = str(product.get("identifier", "")).strip()
    if not identifier:
        raise ValueError(
            'Product must define "identifier" or explicitly define "windowsAppId"'
        )

    return str(uuid.uuid5(uuid.NAMESPACE_DNS, identifier)).upper()


def relative_asset_path(path, config_dir, script_dir):
    path = Path(path)

    if path.is_absolute():
        absolute_path = path
    else:
        absolute_path = Path(config_dir) / path

    return os.path.relpath(
        absolute_path.resolve(),
        Path(script_dir).resolve(),
    )


def to_windows_path(path):
    return str(path).replace("/", "\\")


def join_windows_path(*parts):
    return "\\".join(str(part).strip("\\/") for part in parts if str(part))


def quote_iss_path(path):
    return to_windows_path(path)


def escape_setup_value(value):
    return str(value)


def escape_iss_string(value):
    return str(value).replace('"', '""')
