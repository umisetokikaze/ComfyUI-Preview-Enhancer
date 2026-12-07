"""Build the installable custom-node ZIP and its SHA256 checksum."""

import argparse
import hashlib
import re
import stat
import tempfile
import tomllib
from pathlib import Path
from zipfile import ZipFile, ZipInfo


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_NAME = "ComfyUI-Preview-Enhancer"
PACKAGE_FILES = (
    "CHANGELOG.md",
    "INSTALL.md",
    "LICENSE",
    "__init__.py",
    "pyproject.toml",
    "web/extension.js",
    "web/preview.js",
    "web/viewer.js",
)


def build_release(output_dir: Path, version: str) -> tuple[Path, Path]:
    archive_path = output_dir / f"{PACKAGE_NAME}-v{version}.zip"
    checksum_path = archive_path.with_suffix(".zip.sha256")
    output_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(dir=output_dir) as temporary_dir:
        temporary_archive = Path(temporary_dir) / archive_path.name
        temporary_checksum = Path(temporary_dir) / checksum_path.name
        with ZipFile(temporary_archive, "w") as archive:
            for name in sorted(PACKAGE_FILES):
                entry = ZipInfo(f"{PACKAGE_NAME}/{name}", (1980, 1, 1, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = (stat.S_IFREG | 0o644) << 16
                # Store files directly so different zlib versions produce identical bytes.
                archive.writestr(entry, (PROJECT_ROOT / name).read_bytes())

        digest = hashlib.sha256(temporary_archive.read_bytes()).hexdigest()
        temporary_checksum.write_text(f"{digest}  {archive_path.name}\n", encoding="ascii", newline="\n")
        temporary_archive.replace(archive_path)
        temporary_checksum.replace(checksum_path)

    return archive_path, checksum_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("dist"))
    parser.add_argument("--tag", help="Require a release tag matching the project version")
    args = parser.parse_args()

    with (PROJECT_ROOT / "pyproject.toml").open("rb") as metadata:
        version = tomllib.load(metadata)["project"]["version"]
    if not isinstance(version, str) or not re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", version):
        parser.error("[project].version must have the Registry version format X.Y.Z")
    if args.tag is not None and args.tag != f"v{version}":
        parser.error(f"tag must be v{version}, matching [project].version")

    for path in build_release(args.output_dir, version):
        print(path)


if __name__ == "__main__":
    main()
