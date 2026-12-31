#!/usr/bin/env python3
"""Validate, checksum and package the native NRO-HENDY Unity player output."""
from __future__ import annotations
import argparse, hashlib, json, os, shutil, sys, zipfile
from datetime import datetime, timezone
from pathlib import Path

def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

def find_player(project: Path, extension: str, platform_folder: str) -> Path:
    repository = project.parent.parent
    roots = [project / "Builds" / platform_folder, repository / "Builds" / platform_folder,
             project / "build" / platform_folder, repository / "build" / platform_folder]
    candidates = [p for root in roots if root.is_dir() for p in root.rglob(f"*{extension}") if p.is_file() and p.stat().st_size > 0]
    if len(candidates) != 1:
        raise RuntimeError(f"Expected exactly one {extension} player under {roots}; found {len(candidates)}: {candidates}")
    return candidates[0]

def write_manifest(output: Path, platform: str, version: str, unity_version: str, commit: str, artifact: Path) -> None:
    manifest = {"product":"NRO-HENDY", "displayName":"NRO HENDY", "version":version,
                "platform":platform, "unityVersion":unity_version, "sourceCommit":commit,
                "artifact":artifact.name, "sizeBytes":artifact.stat().st_size,
                "sha256":sha256(artifact), "builtAtUtc":datetime.now(timezone.utc).isoformat()}
    (output / f"{artifact.name}.release.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / f"{artifact.name}.sha256").write_text(f"{manifest['sha256']}  {artifact.name}\n", encoding="utf-8")

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    platform = os.environ.get("TARGET_PLATFORM", "").strip()
    unity_version, commit = os.environ.get("UNITY_VERSION", "unknown"), os.environ.get("SOURCE_COMMIT", "unknown")
    if platform not in {"Android", "StandaloneWindows64"}:
        parser.error("TARGET_PLATFORM must be Android or StandaloneWindows64.")
    project = args.project.resolve()
    output = (args.output / platform).resolve()
    output.mkdir(parents=True, exist_ok=True)
    try:
        config = json.loads((project / "Assets/Resources/HendyProductConfig.json").read_text(encoding="utf-8"))
        version = str(config.get("version") or "1.0.0")
        if platform == "Android":
            player = find_player(project, ".apk", "Android")
            artifact = output / "NRO-HENDY-Android.apk"
            shutil.copy2(player, artifact)
        else:
            player = find_player(project, ".exe", "Windows")
            data_dir = player.with_name(player.stem + "_Data")
            if not data_dir.is_dir():
                raise RuntimeError(f"Unity Windows data folder is missing beside the EXE: {data_dir}")
            artifact = output / "NRO-HENDY-Windows-x64.zip"
            with zipfile.ZipFile(artifact, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
                archive.write(player, player.name)
                for item in sorted(data_dir.rglob("*")):
                    if item.is_file():
                        archive.write(item, item.relative_to(player.parent).as_posix())
                archive.writestr("README-PLAY.txt", "NRO-HENDY Windows x64 client. Extract the full ZIP and run the EXE.\n")
        write_manifest(output, platform, version, unity_version, commit, artifact)
        print(f"Verified release artifact: {artifact} ({artifact.stat().st_size} bytes)")
        return 0
    except Exception as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
