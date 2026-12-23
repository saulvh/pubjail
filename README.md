<p align="center">
  <img src="assets/banner.svg" alt="pubjail: flutter build, with package code locked in. Early experiment." width="100%">
</p>

<p align="center"><b>A Flutter plugin can run code on your Mac while you build. pubjail runs that build inside the macOS sandbox.</b></p>

> [!WARNING]
> **Early experiment. Do not rely on it yet.** It narrows what a bad package can reach. It does not make one safe. Read the [known limits](#known-limits) first.

## Quick start

```sh
git clone https://github.com/saulvh/pubjail.git
cd pubjail
make install
```

This links `pubjail` into `~/.local/bin`. Then, in your Flutter project, put it in front of your usual build command:

```sh
pubjail flutter build apk --release
pubjail flutter build ios --release --no-codesign
```

## See it work

`make example` runs a fake build step that tries to read a dummy key, first without pubjail and then with it. It doesn't need Flutter.

```console
$ flutter build apk
  dummy key:       read
  file outside:    changed
  project folder:  works

$ pubjail flutter build apk
  dummy key:       blocked
  file outside:    blocked
  project folder:  works
```

## What changes

| During a build, package code can… | `flutter build` | `pubjail flutter build` |
|---|:---:|:---:|
| read private files outside the project, such as `~/.ssh` | yes | **blocked** |
| change files in your other projects | yes | **blocked** |
| add a git hook or edit your editor settings in this project | yes | **blocked** |
| connect straight to any server | yes | **blocked** |
| reach the sites in [`allow.txt`](allow.txt) over HTTPS | yes | yes |
| read and change the rest of this project | yes | yes |

## How it works

<p align="center">
  <img src="assets/how-it-works.svg" alt="The build can use your project, its own build folder and a local proxy to listed sites. Private files, other projects and direct internet are blocked." width="100%">
</p>

- **Files:** the build can write to your project and to its own build folder in `~/.pubjail/boxes`. It can also read system files, developer tools, Homebrew and the Android SDK.
- **Network:** the only way out is a local proxy that accepts HTTPS to the sites in `allow.txt`.
- **Separate projects:** each project gets its own copy of Flutter and its own package caches.
- **Temporary files:** Android builds can't use the shared macOS temporary folder. iPhone builds get a private folder inside it. They can list the rest, but can only open files that match a few of Xcode's own naming patterns.
- **Xcode's helper:** Xcode leaves a helper called `ibtoold` running after a normal build, and code in a sandbox could ask it to write files anywhere. pubjail blocks the helper's channels, so builds can't reach it. It also blocks changes to `xcrun_db`, the shared file macOS uses to find developer tools.
- **Your project:** `android/gradlew` is swapped during Android builds and put back afterwards. Flutter's build cache is cleared before each build, because it can point to files the sandbox blocks.

## Commands

| Command | What it does |
|---|---|
| `pubjail flutter build <target> [options]` | builds the project in this folder |
| `pubjail clean` | deletes this project's build folder |
| `pubjail clean --all` | deletes every project's build folder |
| `pubjail --help` | shows help |
| `pubjail --version` | shows the version |

The first build in each project copies Flutter and downloads packages again, so it is slow and can take several GB. Run `pubjail clean` after you upgrade Flutter. The proxy's log of the last run is `~/.pubjail/state/proxy.log`.

**You need:** a Mac with Flutter on your `PATH`. Android builds need Android Studio in `/Applications` and the Android SDK. iPhone builds need Xcode at `/Applications/Xcode.app`.

## What has been tested

Real release builds on one Mac, with Flutter 3.44.0 and Xcode 27.3. Times are single runs from an empty build folder, downloads included.

| App | Android | iPhone, unsigned |
|---|---|---|
| New Flutter app with two plugins | built, 4 min 31 s | built, 32 s* |
| [Zulip](https://github.com/zulip/zulip-flutter), a full open-source app | built, 8 min 21 s | built, 4 min 45 s |

\* Flutter and the packages were already downloaded for this one.

The two Zulip builds ran at the same time, which slowed both. The iPhone builds needed the minimum iOS version raised to 15 in the new app and in some of Zulip's iPhone libraries, which Xcode 27.3 requires. That Flutter copy also had a small local fix in its iPhone build code, so an unmodified Flutter is untested.

`make test` runs 39 checks of the rules and commands in a few seconds, using a stand-in Flutter script.

## Project layout

| Path | What it is |
|---|---|
| [`bin/pubjail`](bin/pubjail) | the command |
| [`lib/sandbox.sb`](lib/sandbox.sb) | the sandbox rules |
| [`lib/proxy.py`](lib/proxy.py) | the download proxy |
| [`lib/gradlew`](lib/gradlew), [`lib/shims`](lib/shims) | stand-ins that make Gradle and Xcode work inside the sandbox |
| [`allow.txt`](allow.txt) | the sites a build can reach |
| [`test`](test), [`example`](example) | the checks and the demo |

Changes are listed in the [changelog](CHANGELOG.md).

## Known limits

**What a bad package can still do**

- Upload anything it can read to an allowed site such as `github.com`. That includes signing keys and `.env` files inside your project.
- Change other files in your project, such as source code and build scripts, that may run later outside the sandbox. It can also add new subfolders with their own `.git` or editor settings.
- During iPhone builds, open or change other programs' temporary files that match those Xcode naming patterns. If a normal Xcode build runs at the same time, that includes its temporary scripts, so don't run both at once.

**What isn't settled or tested**

- Two escapes, through `ibtoold` and `xcrun_db`, were found and closed. Other ways out may exist, and nobody else has reviewed the rules yet.
- A new Xcode version may use new temporary file names, which would make iPhone builds fail until the rules are updated.
- Real signing is untested.
- Apple has deprecated `sandbox-exec`, which pubjail depends on.
- Android builds are slower than normal ones.

## License

[MIT](LICENSE)
