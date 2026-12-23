# pubjail

**Early experiment. Do not rely on it yet.**

pubjail runs `flutter build` inside the macOS sandbox, so code from third-party packages that runs during the build can't read your private files or connect freely to the internet.

## What it does

- The build can write to your project, to that project's own build folder in `~/.pubjail/boxes` and to your macOS temporary folder.
- It can't change the `.git` folder or the VS Code, Cursor, Zed and JetBrains settings at the top of your project. Other project files, including Xcode and Gradle ones, stay writable, and it can still add new subfolders that contain their own `.git` or editor settings.
- Each project gets its own copy of Flutter and its own package caches. The macOS temporary folder and the Xcode helper are still shared.
- It can read those, plus system files, developer tools, Homebrew and the Android SDK. Reading the contents of other files, such as `~/.ssh`, is blocked.
- Its only way online is a local proxy that allows HTTPS to the sites in `allow.txt`. Everything else is refused.
- For Android builds, `android/gradlew` is replaced during the build and put back afterwards.
- Before each build, it clears Flutter's build cache in your project, because the cache points to files the sandbox blocks. Flutter recreates it.

## How to run it

You need a Mac with Flutter on your `PATH`. iPhone builds need Xcode at `/Applications/Xcode.app`. Android builds need Android Studio in `/Applications` and the Android SDK.

From your Flutter project folder:

```sh
/path/to/pubjail/pubjail flutter build apk --release
/path/to/pubjail/pubjail flutter build ios --release --no-codesign
```

To type just `pubjail`, add this folder to your `PATH`.

The first run in each project copies your Flutter and downloads packages again. After you upgrade Flutter, or to free disk space, delete `~/.pubjail/boxes`. The proxy's log of the last run is `~/.pubjail/state/proxy.log`.

## Known limits

- An earlier prototype built real iPhone and Android apps. This packaged version has built one small Android test app. It hasn't built an iPhone app yet.
- Package code can upload anything it can read to an allowed site such as `github.com`. That includes keys or `.env` files inside your project.
- Package code can change other project files, such as build scripts, that may run later outside the sandbox.
- iPhone builds can fail when sandboxed and normal builds run close together, because they share an Xcode helper.
- Whether that shared helper weakens the sandbox is not settled.
- Android builds are slower than normal ones.
- Apple has deprecated `sandbox-exec`, which pubjail depends on.
- Real signing is untested.

## Open

- License: none chosen yet.
