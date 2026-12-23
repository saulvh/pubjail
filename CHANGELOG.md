# Changelog

## Unreleased

- Reuses Gradle and Android downloads between projects, through a store that builds can't write to.
- `flutter run` supports `--flavor`, `-t`, `--dart-define` and `--dart-define-from-file`.
- Explains why VS Code's run button can't be protected yet.

## 0.1.0 (2026-12-23)

First version, an early experiment.

- Runs `flutter build` for Android and iPhone inside the macOS sandbox.
- Sends downloads through a local proxy that only allows the sites in `allow.txt`.
- Protects the project's `.git` folder and editor settings from package code.
- Gives each project its own build folder, Flutter copy and package caches.
- Limits access to the shared macOS temporary folder.
- Closes two escapes through shared Xcode files.
- Lists the project files that changed during each build.
- Adds a harmless imitation of the XCSSET build hooks to the tests.
- Adds `flutter run` for Android, with hot reload inside the sandbox.
- Adds `doctor` and a personal list of allowed sites.
- Adds a Homebrew formula.
- Adds `clean`, `--help` and `--version`, an install step, checks and an example.
