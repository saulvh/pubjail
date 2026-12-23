# Changelog

## 0.1.0 (unreleased)

First version, an early experiment.

- Runs `flutter build` for Android and iPhone inside the macOS sandbox.
- Sends downloads through a local proxy that only allows the sites in `allow.txt`.
- Protects the project's `.git` folder and editor settings from package code.
- Gives each project its own build folder, Flutter copy and package caches.
- Limits access to the shared macOS temporary folder.
- Blocks an escape where package code could write files outside the sandbox through a leftover Xcode helper.
- Blocks changes to `xcrun_db`, which could make later commands outside the sandbox run the wrong program.
- Adds `clean`, `--help` and `--version`, an install step, checks and an example.
