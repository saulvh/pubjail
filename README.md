# pubjail

**Early experiment. Do not rely on it yet.**

pubjail runs `flutter build` inside the macOS sandbox, so code from third-party packages that runs during the build can't read your private files or connect freely to the internet.

## What it does

- The build can write to your project, to pubjail's own folder (`~/.pubjail/box`) and to your macOS temporary folder.
- It can read those, plus system files, developer tools, Homebrew and the Android SDK. Reading the contents of other files, such as `~/.ssh`, is blocked.
- Its only way online is a local proxy that allows HTTPS to the sites in `allow.txt`. Everything else is refused.
- For Android builds, `android/gradlew` is replaced during the build and put back afterwards.

## How to run it

You need a Mac with Flutter on your `PATH`. iPhone builds need Xcode at `/Applications/Xcode.app`. Android builds need Android Studio in `/Applications` and the Android SDK.

From your Flutter project folder:

```sh
/path/to/pubjail/pubjail flutter build apk --release
/path/to/pubjail/pubjail flutter build ios --release --no-codesign
```

To type just `pubjail`, add this folder to your `PATH`.

The first run copies your Flutter into `~/.pubjail/box`. After you upgrade Flutter, delete `~/.pubjail/box` to get a fresh copy. The proxy's log of the last run is `~/.pubjail/state/proxy.log`.

## Known limits

- iPhone builds can fail when sandboxed and normal builds run close together, because they share an Xcode helper.
- Whether that shared helper weakens the sandbox is not settled.
- Android builds are slower than normal ones.
- Apple has deprecated `sandbox-exec`, which pubjail depends on.
- Real signing is untested.

## Open

- License: none chosen yet.
