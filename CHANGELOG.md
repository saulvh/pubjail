# Changelog

## 0.2.0 (2026-12-23)

- Builds now run in a private copy of the project and can't write to the project itself. This closes the way out through an open editor's Dart analyzer that 0.1.0 had.
- Checks the finished app before copying it back.
- `pubspec.lock` and `ios/Podfile.lock` no longer update in your project during a build. Run `flutter pub get` yourself.
- Hot reload copies your latest edits first.
- Reuses Gradle and Android downloads between projects, through a store that builds can't write to.
- `flutter run` supports `--flavor`, `-t`, `--dart-define` and `--dart-define-from-file`.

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
