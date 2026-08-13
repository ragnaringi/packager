import argparse
import sys
from pathlib import Path

import yaml

from packager.inno_exporter import export_inno_setup
from packager.packages_exporter import export_packages_project


def load_config(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def template_values(config):
    product = config["product"]

    values = {}
    for key, value in product.items():
        if isinstance(value, (str, int, float, bool)):
            values[key] = str(value)

    return values


def render_template(template, config):
    result = str(template)

    for key, value in template_values(config).items():
        result = result.replace("{" + key + "}", value)

    return result


def render_templates(value, config):
    if isinstance(value, dict):
        return {
            key: render_templates(child_value, config)
            for key, child_value in value.items()
        }

    if isinstance(value, list):
        return [
            render_templates(item, config)
            for item in value
        ]

    if isinstance(value, str):
        return render_template(value, config)

    return value


def generate(config_path, project_dir):
    config_path = Path(config_path).resolve()
    config = load_config(config_path)
    config = render_templates(config, config)

    project_dir = Path(project_dir)
    if not project_dir.is_absolute():
        project_dir = Path.cwd() / project_dir

    project_dir.mkdir(parents=True, exist_ok=True)

    base = config["output"]["baseName"]

    export_packages_project(
        config=config,
        out_path=project_dir / f"{base}.pkgproj",
        config_dir=config_path.parent,
    )

    export_inno_setup(
        config=config,
        out_path=project_dir / f"{base}.iss",
        config_dir=config_path.parent,
        output_base_name=base,
    )


def build_parser():
    parser = argparse.ArgumentParser(
        prog="packager",
        description="Generate installer project files from a shared YAML config.",
    )
    parser.add_argument(
        "config",
        help="Path to the installer YAML config.",
    )
    parser.add_argument(
        "-o",
        "--project-dir",
        default=".",
        help="Directory where generated .iss and .pkgproj files are written. Defaults to the current directory.",
    )
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        generate(args.config, args.project_dir)
    except Exception as exc:
        print(f"packager: error: {exc}", file=sys.stderr)
        return 1

    return 0