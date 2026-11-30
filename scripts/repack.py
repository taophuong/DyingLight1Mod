"""Build, check, and deploy the Dying Light Data6.pak mod."""

import argparse
from contextlib import contextmanager
from copy import copy
from datetime import datetime
from filecmp import cmp
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
from tempfile import mkstemp
from xml.etree import ElementTree
from xml.parsers import expat
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile

if os.name == "nt":
    import msvcrt
else:
    import fcntl


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "Custom Dataa"
LIVE = Path(r"H:\SteamLibrary\steamapps\common\Dying Light\DW\Data6.pak")
BUILD = ROOT / "pak-mods" / "build" / "Data6.pak"
BACKUPS = ROOT / "backups" / "game-files"


def source_files(targets):
    root = SOURCE.resolve()
    if not targets:
        targets = sorted(
            path.relative_to(root).as_posix()
            for path in (root / "data").rglob("*")
            if path.is_file()
        )
        if not targets:
            raise ValueError(f"No mod files in {root / 'data'}")

    files = {}
    for target in targets:
        name = PurePosixPath(target.replace("\\", "/"))
        if len(name.parts) < 2 or name.parts[0] != "data" or ".." in name.parts or ":" in target:
            raise ValueError(f"Expected a path under Custom Dataa/data: {target}")
        path = (root / name).resolve()
        if not path.is_relative_to(root / "data"):
            raise ValueError(f"Source file points outside Custom Dataa/data: {target}")
        files[name.as_posix()] = path.read_bytes()
    return files


def validate_xml(name, data):
    path = PurePosixPath(name)
    extension = path.suffix.lower()
    if extension not in {".xml", ".xui"}:
        return

    offset = 0
    try:
        ElementTree.fromstring(data)
        return
    except ElementTree.ParseError as error:
        failure = error

    trailing_element = expat.errors.codes[expat.errors.XML_ERROR_JUNK_AFTER_DOC_ELEMENT]
    if extension == ".xml" and path.parts[:2] == ("data", "skills") and failure.code == trailing_element:
        # The game reads these files as fragments with sibling elements.
        try:
            ElementTree.fromstring(b"<mod_fragment>\n" + data + b"\n</mod_fragment>")
            return
        except ElementTree.ParseError as error:
            failure = error
            offset = 1

    line, column = failure.position
    raise ValueError(f"{name}:{line - offset}:{column + 1}: {expat.ErrorString(failure.code)}")


def inspect_archive(path, expected=None):
    remaining = dict(expected or {})
    seen = set()
    mismatches = []
    with ZipFile(path) as archive:
        for entry in archive.infolist():
            name = entry.filename
            normalized = name.replace("\\", "/").casefold().rstrip("/")
            if normalized in seen:
                raise ValueError(f"{path}: repeated archive path: {name}")
            seen.add(normalized)
            data = archive.read(entry)
            if entry.is_dir():
                continue
            validate_xml(name, data)
            if name in remaining and data != remaining.pop(name):
                mismatches.append(name)
    if remaining or mismatches:
        details = [f"Missing: {name}" for name in sorted(remaining)]
        details.extend(f"Different from source: {name}" for name in mismatches)
        raise ValueError(f"{path}\n" + "\n".join(details))


@contextmanager
def staged_file(destination):
    fd, name = mkstemp(prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent)
    os.close(fd)
    temp = Path(name)
    try:
        yield temp
    finally:
        temp.unlink(missing_ok=True)


@contextmanager
def repack_lock():
    BUILD.parent.mkdir(parents=True, exist_ok=True)
    with (BUILD.parent / ".repack.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            if os.name == "nt":
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise ValueError("Could not lock the workspace. Check for another build or deployment.") from None
        yield


def build_archive(base, output, files):
    remaining = files.copy()
    replaced = []
    output.parent.mkdir(parents=True, exist_ok=True)
    with staged_file(output) as temp:
        with ZipFile(base) as old, ZipFile(temp, "w") as new:
            new.comment = old.comment
            for entry in old.infolist():
                data = old.read(entry)
                if entry.filename in remaining:
                    replacement = remaining.pop(entry.filename)
                    if replacement != data:
                        replaced.append(entry.filename)
                    data = replacement
                new.writestr(copy(entry), data)
            for name, data in remaining.items():
                new.writestr(name, data, compress_type=ZIP_DEFLATED)
        inspect_archive(temp, files)
        os.replace(temp, output)

    print(f"Build: {output}")
    for name in replaced:
        print(f"  Replaced: {name}")
    for name in remaining:
        print(f"  Added: {name}")
    if not replaced and not remaining:
        print("  All selected files already match the base archive.")


def check_game_closed():
    if os.name != "nt":
        raise ValueError("Deployment requires Windows.")

    result = subprocess.run(
        [
            "powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
            "if ([System.Diagnostics.Process]::GetProcessesByName('DyingLightGame').Length) "
            "{ exit 10 } else { exit 0 }",
        ],
        capture_output=True, text=True, errors="replace", timeout=15,
    )
    if result.returncode == 10:
        raise ValueError("Dying Light is running. Close it before deploying.")
    if result.returncode != 0 or result.stderr.strip():
        reason = result.stderr.strip() or result.returncode
        raise ValueError(f"Could not verify that Dying Light is closed: {reason}")


def deploy_archive(build, live):
    check_game_closed()
    if not live.is_file():
        raise ValueError(f"Installed Data6.pak not found: {live}")

    with staged_file(live) as temp:
        shutil.copy2(build, temp)
        inspect_archive(temp)
        if cmp(temp, live, shallow=False):
            print(f"Installed archive already matches: {live}")
            return
        BACKUPS.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        fd, name = mkstemp(prefix=f"{live.name}.{stamp}.", suffix=".bak", dir=BACKUPS)
        os.close(fd)
        backup = Path(name)
        try:
            shutil.copy2(live, backup)
        except OSError:
            backup.unlink(missing_ok=True)
            raise
        print(f"Backup: {backup}")
        os.replace(temp, live)
    print(f"Deployed: {live}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", help="paths under Custom Dataa, for example data/skills/default_levels.xml")
    parser.add_argument("--all", action="store_true", help="overlay every file in Custom Dataa/data")
    parser.add_argument("--check", action="store_true", help="check source syntax and optionally compare with --base")
    parser.add_argument("--deploy", action="store_true", help="back up and replace the installed archive")
    parser.add_argument("--base", type=Path, help="archive to build from or compare against")
    parser.add_argument("--output", type=Path, default=BUILD, help="path to the built archive")
    parser.add_argument("--live", type=Path, default=LIVE, help="path to the installed archive")
    args = parser.parse_intermixed_args(argv)
    if args.check and (args.files or args.all or args.deploy):
        parser.error("--check can be combined with --base to compare archives.")
    if args.all and args.files:
        parser.error("Use --all or list individual files.")
    building = args.all or bool(args.files)
    if not (args.check or building or args.deploy):
        parser.error("Select --check, --all, FILES, or --deploy.")
    if args.base and not (args.check or building):
        parser.error("--base applies to a build or check.")

    try:
        if args.check:
            files = source_files([])
            for name, data in files.items():
                validate_xml(name, data)
            if args.base:
                inspect_archive(args.base, files)
                print(f"Source matches {args.base}")
            print(f"Checked {len(files)} source files (XML/XUI syntax).")
            return 0

        output, live = args.output.resolve(), args.live.resolve()
        if output == live or (live.exists() and output.exists() and output.samefile(live)):
            raise ValueError("The build path must differ from the installed archive.")
        with repack_lock():
            if building:
                base = args.base or live
                if not args.base and output.is_file() and (
                    not live.exists() or output.stat().st_mtime_ns > live.stat().st_mtime_ns
                ):
                    base = output
                    print(f"Continuing from pending build: {base}")
                build_archive(base, output, source_files(args.files))
            if args.deploy:
                deploy_archive(output, live)
    except (OSError, ValueError, RuntimeError, BadZipFile, subprocess.SubprocessError) as error:
        parser.exit(1, f"Error: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
