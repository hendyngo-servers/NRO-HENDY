# NRO-HENDY Unity Cloud Build

The `build.yml` workflow uses GitHub Actions and `game-ci/unity-builder@v4` to build the existing NRO-HENDY Unity project on GitHub-hosted runners.

## Unity project layout

The Unity project must be committed at `Products/NRO-HENDY/`. Its checked-in `ProjectSettings/ProjectVersion.txt` is authoritative; the source inspected for this integration is Unity `2022.3.26f1`.

GameCI calls the project's existing static Editor entry points directly:

- Android: `Hendy.Studio.Editor.HendyBuildEntryPoints.BuildAndroid`
- Windows x64: `Hendy.Studio.Editor.HendyBuildEntryPoints.BuildWindows`

These methods live under `Assets/Editor/HendyStudio/` and use the checked-in Build Settings scenes. The workflow does not replace the original NRO bootstrap, C# gameplay code, or resource pipeline.

## One-time GitHub setup

1. Add the complete extracted Unity project at `Products/NRO-HENDY/` (including `Assets`, `.meta` files, `Packages`, `ProjectSettings`, and the Editor build entry point). Do not commit Unity's generated `Library`, `Temp`, `Obj`, `.vs`, or `Logs` folders.
2. Enable Git LFS for the repository and push the binary game assets. `.gitattributes` tracks PNG/JPEG, OGG, `.bytes`, and TTF assets with LFS. The workflow checks out LFS content.
3. Add a repository Actions secret named `UNITY_LICENSE` containing the Unity personal-license `.ulf` text. For an applicable professional license, configure `UNITY_EMAIL`, `UNITY_PASSWORD`, and `UNITY_SERIAL` as Actions secrets instead. Never commit license data or Android signing keys.
4. Add an Actions repository variable `HENDY_SERVER_HOST` with the real LAN/public DNS name or IPv4 address, and optionally `HENDY_SERVER_PORT` (default `14445`). The CI script rejects loopback and placeholder hosts.

The existing `activation.yml` can request the manual activation file as an artifact; add its contents to the `UNITY_LICENSE` secret using GitHub repository Settings.

## Running a build

- A push to `main` that changes `Products/NRO-HENDY/**` starts the Android and Windows builds.
- Actions → `NRO-HENDY Unity Cloud Build` → Run workflow can build `all`, `Android`, or `StandaloneWindows64` and optionally override the server host/port for that run.
- Android produces an APK plus SHA-256 and release JSON files.
- Windows x64 produces a ZIP containing the player `.exe`, its matching `_Data` directory, a run note, SHA-256, and release JSON.
- Artifacts are retained by GitHub Actions for 30 days.

## Source import status

The source archive `source client.rar` was inspected and the prepared NetBeans source bundle contains the Unity product directory at `Products/NRO-HENDY/`, together with the HENDY-specific Editor build entry points and product configuration. The GitHub repository must contain that full directory before the workflow can pass preflight. The pipeline deliberately fails early with a clear message instead of building an empty or placeholder project.

## Release boundaries

A successful GameCI run proves that Unity generated the requested player artifact. It does not, by itself, prove compatibility with the live Java Game Server, NRO login/resource protocol, real Android devices, or a signed store release. `HendyProductConfig.json` preserves the source protocol setting; the workflow only replaces the server host and port supplied to that run.
