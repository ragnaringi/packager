"""
packages_exporter.py

Exports Packages.app .pkgproj files from the shared installer YAML config.

Config file paths, such as component source paths and license paths, are treated
as relative to the YAML config file location. Packages.app, however, expects
PATH_TYPE 1 paths inside the .pkgproj to be relative to the .pkgproj file itself.

The exporter converts config-relative paths into .pkgproj-relative paths while
writing the project.
"""

import os
import plistlib
import re
import uuid
from pathlib import Path


PLUGIN_DESTINATION_FOLDER_NAMES = {
    "Plug-Ins",
    "VST3",
    "Components",
}


def export_packages_project(config, out_path, config_dir):
    out_path = Path(out_path)
    config_dir = Path(config_dir)

    product = config["product"]
    output = config["output"]
    license_file = config.get("license", {}).get("file")
    components = config.get("components", [])

    project_dir = out_path.parent

    packages_components = [
        component
        for component in components
        if "packages" in component.get("targets", {})
    ]

    packages = []
    installation_type_items = []

    for component in packages_components:
        package_uuid = new_uuid()
        choice_uuid = new_uuid()
        package_identifier = make_package_identifier(product["identifier"], component["id"])

        packages.append(
            make_package(
                product=product,
                component=component,
                package_uuid=package_uuid,
                package_identifier=package_identifier,
                config_dir=config_dir,
                project_dir=project_dir,
            )
        )

        installation_type_items.append(
            make_installation_type_item(
                package_uuid=package_uuid,
                choice_uuid=choice_uuid,
            )
        )

    project = make_project(
        product=product,
        output=output,
        license_file=relative_asset_path(license_file, config_dir, project_dir) if license_file else None,
        packages=packages,
        installation_type_items=installation_type_items,
    )

    with open(out_path, "wb") as f:
        plistlib.dump(project, f, sort_keys=False)

    print(f"Wrote {out_path}")


def make_package(product, component, package_uuid, package_identifier, config_dir, project_dir):
    packages_target = component["targets"]["packages"]

    return {
        "MUST-CLOSE-APPLICATION-ITEMS": [],
        "MUST-CLOSE-APPLICATIONS": False,
        "PACKAGE_FILES": {
            "DEFAULT_INSTALL_LOCATION": packages_target["destination"],
            "HIERARCHY": make_package_hierarchy(
                component=component,
                config_dir=config_dir,
                project_dir=project_dir,
            ),
            "PAYLOAD_TYPE": 0,
            "PRESERVE_EXTENDED_ATTRIBUTES": False,
            "SHOW_INVISIBLE": True,
            "SPLIT_FORKS": True,
            "TREAT_MISSING_FILES_AS_WARNING": False,
            "VERSION": 5,
        },
        "PACKAGE_SCRIPTS": {
            "POSTINSTALL_PATH": {
                "PATH_TYPE": 0,
            },
            "PREINSTALL_PATH": {
                "PATH_TYPE": 0,
            },
            "RESOURCES": [],
        },
        "PACKAGE_SETTINGS": {
            "AUTHENTICATION": 1,
            "CONCLUSION_ACTION": 0,
            "FOLLOW_SYMBOLIC_LINKS": False,
            "IDENTIFIER": package_identifier,
            "LOCATION": 0,
            "NAME": component.get("name", component["id"]),
            "OVERWRITE_PERMISSIONS": False,
            "PAYLOAD_SIZE": -1,
            "REFERENCE_PATH": "",
            "RELOCATABLE": False,
            "USE_HFS+_COMPRESSION": False,
            "VERSION": str(product["version"]),
        },
        "TYPE": 0,
        "UUID": package_uuid,
    }


def make_installation_type_item(package_uuid, choice_uuid):
    return {
        "CHILDREN": [],
        "DESCRIPTION": [],
        "OPTIONS": {
            "HIDDEN": False,
            "STATE": 1,
        },
        "PACKAGE_UUID": package_uuid,
        "TITLE": [],
        "TYPE": 0,
        "UUID": choice_uuid,
    }


def make_project(product, output, license_file, packages, installation_type_items):
    return {
        "PACKAGES": packages,
        "PROJECT": {
            "PROJECT_COMMENTS": {
                "NOTES": b"",
            },
            "PROJECT_PRESENTATION": {
                "BACKGROUND": {
                    "APPAREANCES": {
                        "DARK_AQUA": {},
                        "LIGHT_AQUA": {},
                    },
                    "SHARED_SETTINGS_FOR_ALL_APPAREANCES": True,
                },
                "INSTALLATION TYPE": {
                    "HIERARCHIES": {
                        "INSTALLER": {
                            "LIST": installation_type_items,
                            "REMOVED": {},
                        },
                    },
                    "MODE": 0,
                },
                "INSTALLATION_STEPS": make_installation_steps(),
                "INTRODUCTION": {
                    "LOCALIZATIONS": [],
                },
                "LICENSE": {
                    "LOCALIZATIONS": make_license_localizations(license_file),
                    "MODE": 0,
                },
                "README": {
                    "LOCALIZATIONS": [],
                },
                "SUMMARY": {
                    "LOCALIZATIONS": [],
                },
                "TITLE": {
                    "LOCALIZATIONS": [
                        {
                            "LANGUAGE": "English",
                            "VALUE": product_name(product),
                        },
                    ],
                },
            },
            "PROJECT_REQUIREMENTS": {
                "LIST": [],
                "RESOURCES": [],
                "ROOT_VOLUME_ONLY": False,
            },
            "PROJECT_SETTINGS": {
                "BUILD_FORMAT": 0,
                "BUILD_PATH": path_ref(output["directory"], path_type=1),
                "EXCLUDED_FILES": excluded_file_rules(),
                "NAME": product["name"],
                "PAYLOAD_ONLY": False,
                "TREAT_MISSING_PRESENTATION_DOCUMENTS_AS_WARNING": False,
            },
        },
        "TYPE": 0,
        "VERSION": 2,
    }


def product_name(product):
    return product.get("productName", product["name"])


def make_installation_steps():
    return [
        {
            "ICPRESENTATION_CHAPTER_VIEW_CONTROLLER_CLASS": "ICPresentationViewIntroductionController",
            "INSTALLER_PLUGIN": "Introduction",
            "LIST_TITLE_KEY": "InstallerSectionTitle",
        },
        {
            "ICPRESENTATION_CHAPTER_VIEW_CONTROLLER_CLASS": "ICPresentationViewReadMeController",
            "INSTALLER_PLUGIN": "ReadMe",
            "LIST_TITLE_KEY": "InstallerSectionTitle",
        },
        {
            "ICPRESENTATION_CHAPTER_VIEW_CONTROLLER_CLASS": "ICPresentationViewLicenseController",
            "INSTALLER_PLUGIN": "License",
            "LIST_TITLE_KEY": "InstallerSectionTitle",
        },
        {
            "ICPRESENTATION_CHAPTER_VIEW_CONTROLLER_CLASS": "ICPresentationViewDestinationSelectController",
            "INSTALLER_PLUGIN": "TargetSelect",
            "LIST_TITLE_KEY": "InstallerSectionTitle",
        },
        {
            "ICPRESENTATION_CHAPTER_VIEW_CONTROLLER_CLASS": "ICPresentationViewInstallationTypeController",
            "INSTALLER_PLUGIN": "PackageSelection",
            "LIST_TITLE_KEY": "InstallerSectionTitle",
        },
        {
            "ICPRESENTATION_CHAPTER_VIEW_CONTROLLER_CLASS": "ICPresentationViewInstallationController",
            "INSTALLER_PLUGIN": "Install",
            "LIST_TITLE_KEY": "InstallerSectionTitle",
        },
        {
            "ICPRESENTATION_CHAPTER_VIEW_CONTROLLER_CLASS": "ICPresentationViewSummaryController",
            "INSTALLER_PLUGIN": "Summary",
            "LIST_TITLE_KEY": "InstallerSectionTitle",
        },
    ]


def make_license_localizations(license_file):
    if not license_file:
        return []

    return [
        {
            "LANGUAGE": "English",
            "VALUE": path_ref(license_file, path_type=1),
        },
    ]


def make_package_hierarchy(component, config_dir, project_dir):
    packages_target = component["targets"]["packages"]
    destination = packages_target["destination"].strip("/")
    destination_parts = destination.split("/") if destination else []

    if not destination_parts:
        raise ValueError(f'Component "{component["id"]}" must have an absolute Packages destination')

    if component_contents_only(component, packages_target):
        payload_children = contents_nodes(
            source=component["source"],
            config_dir=config_dir,
            project_dir=project_dir,
            include_hidden=include_hidden(component, packages_target),
        )
    else:
        payload_children = [
            payload_node(
                source=relative_asset_path(component["source"], config_dir, project_dir),
            )
        ]

    leaf = make_destination_branch(destination_parts, payload_children)

    return tree_node(
        path="/",
        children=[leaf],
        gid=0,
        path_type=0,
        permissions=0o755,
        node_type=1,
        uid=0,
    )


def make_destination_branch(destination_parts, payload_children):
    leaf = None

    for index, part in enumerate(reversed(destination_parts)):
        is_destination_leaf = index == 0
        path_type = 2 if is_destination_leaf or part in PLUGIN_DESTINATION_FOLDER_NAMES else 0
        permissions = 0o775 if path_type == 2 else 0o755

        leaf = tree_node(
            path=part,
            children=payload_children if leaf is None else [leaf],
            gid=0,
            path_type=path_type,
            permissions=permissions,
            node_type=2 if path_type == 2 else 1,
            uid=0,
        )

    return leaf


def contents_nodes(source, config_dir, project_dir, include_hidden=False):
    source_path = Path(source)

    if source_path.is_absolute():
        absolute_source = source_path
    else:
        absolute_source = Path(config_dir) / source_path

    if not absolute_source.is_dir():
        raise ValueError(f'contentsOnly source "{source}" must be a directory')

    return [
        payload_node(
            source=os.path.relpath(
                child.resolve(),
                Path(project_dir).resolve(),
            )
        )
        for child in sorted(absolute_source.iterdir(), key=lambda path: path.name.lower())
        if include_hidden or not child.name.startswith(".")
    ]


def include_hidden(component, target):
    return bool(target.get("includeHidden", component.get("includeHidden", False)))


def payload_node(source):
    return {
        "BUNDLE_CAN_DOWNGRADE": False,
        "BUNDLE_POSTINSTALL_PATH": {
            "PATH_TYPE": 0,
        },
        "BUNDLE_PREINSTALL_PATH": {
            "PATH_TYPE": 0,
        },
        "CHILDREN": [],
        "GID": 0,
        "PATH": source,
        "PATH_TYPE": 1,
        "PERMISSIONS": 0o755,
        "TYPE": 3,
        "UID": 0,
    }


def component_contents_only(component, target):
    return bool(target.get("contentsOnly", component.get("contentsOnly", False)))


def bundle_node(source):
    return payload_node(source)


def tree_node(path, children=None, gid=0, path_type=0, permissions=0o755, node_type=1, uid=0):
    return {
        "CHILDREN": children or [],
        "GID": gid,
        "PATH": path,
        "PATH_TYPE": path_type,
        "PERMISSIONS": permissions,
        "TYPE": node_type,
        "UID": uid,
    }


def path_ref(path, path_type=1):
    return {
        "PATH": path,
        "PATH_TYPE": path_type,
    }


def relative_asset_path(path, config_dir, project_dir):
    path = Path(path)

    if path.is_absolute():
        absolute_path = path
    else:
        absolute_path = Path(config_dir) / path

    return os.path.relpath(
        absolute_path.resolve(),
        Path(project_dir).resolve(),
    )


def excluded_file_rules():
    return [
        {
            "PATTERNS_ARRAY": [
                {
                    "REGULAR_EXPRESSION": False,
                    "STRING": ".DS_Store",
                    "TYPE": 0,
                },
            ],
            "PROTECTED": True,
            "PROXY_NAME": "Remove .DS_Store files",
            "PROXY_TOOLTIP": 'Remove ".DS_Store" files created by the Finder.',
            "STATE": True,
        },
        {
            "PATTERNS_ARRAY": [
                {
                    "REGULAR_EXPRESSION": False,
                    "STRING": ".pbdevelopment",
                    "TYPE": 0,
                },
            ],
            "PROTECTED": True,
            "PROXY_NAME": "Remove .pbdevelopment files",
            "PROXY_TOOLTIP": 'Remove ".pbdevelopment" files created by ProjectBuilder or Xcode.',
            "STATE": True,
        },
        {
            "PATTERNS_ARRAY": [
                {
                    "REGULAR_EXPRESSION": False,
                    "STRING": "CVS",
                    "TYPE": 1,
                },
                {
                    "REGULAR_EXPRESSION": False,
                    "STRING": ".cvsignore",
                    "TYPE": 0,
                },
                {
                    "REGULAR_EXPRESSION": False,
                    "STRING": ".cvspass",
                    "TYPE": 0,
                },
                {
                    "REGULAR_EXPRESSION": False,
                    "STRING": ".svn",
                    "TYPE": 1,
                },
                {
                    "REGULAR_EXPRESSION": False,
                    "STRING": ".git",
                    "TYPE": 1,
                },
                {
                    "REGULAR_EXPRESSION": False,
                    "STRING": ".gitignore",
                    "TYPE": 0,
                },
            ],
            "PROTECTED": True,
            "PROXY_NAME": "Remove SCM metadata",
            "PROXY_TOOLTIP": "Remove helper files and folders used by the CVS, SVN or Git Source Code Management systems.",
            "STATE": True,
        },
        {
            "PATTERNS_ARRAY": [
                {
                    "REGULAR_EXPRESSION": False,
                    "STRING": "classes.nib",
                    "TYPE": 0,
                },
                {
                    "REGULAR_EXPRESSION": False,
                    "STRING": "designable.db",
                    "TYPE": 0,
                },
                {
                    "REGULAR_EXPRESSION": False,
                    "STRING": "info.nib",
                    "TYPE": 0,
                },
            ],
            "PROTECTED": True,
            "PROXY_NAME": "Optimize nib files",
            "PROXY_TOOLTIP": 'Remove "classes.nib", "info.nib" and "designable.nib" files within .nib bundles.',
            "STATE": True,
        },
        {
            "PATTERNS_ARRAY": [
                {
                    "REGULAR_EXPRESSION": False,
                    "STRING": "Resources Disabled",
                    "TYPE": 1,
                },
            ],
            "PROTECTED": True,
            "PROXY_NAME": "Remove Resources Disabled folders",
            "PROXY_TOOLTIP": 'Remove "Resources Disabled" folders.',
            "STATE": True,
        },
        {
            "SEPARATOR": True,
        },
    ]


def make_package_identifier(base_identifier, component_id):
    base_parts = str(base_identifier).split(".")
    component_parts = str(component_id).split(".")

    identifier_parts = [
        sanitize_identifier_part(part)
        for part in base_parts + component_parts
    ]

    identifier = ".".join(identifier_parts)

    if "." not in identifier:
        raise ValueError(f'Package identifier "{identifier}" must contain at least one dot')

    return identifier


def sanitize_identifier_part(value):
    value = str(value).strip().lower()
    value = value.replace("_", "-")
    value = re.sub(r"[^a-z0-9-]+", "-", value)
    value = re.sub(r"-+", "-", value)
    value = value.strip("-")

    if not value:
        raise ValueError("Package identifier contains an empty component")

    return value


def new_uuid():
    return str(uuid.uuid4()).upper()