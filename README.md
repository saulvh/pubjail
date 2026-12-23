<p align="center">
  <img src="assets/banner.svg" alt="pubjail: flutter build, with package code locked in. Early experiment." width="100%">
</p>

<p align="center"><b>A Flutter plugin can run code on your Mac while you build. pubjail runs that build inside the macOS sandbox.</b></p>

> [!WARNING]
> **Early experiment. Do not rely on it yet.** It narrows what a bad package can reach. It does not make one safe. Read the [known limits](#known-limits) first.

## Quick start

With Homebrew:

```sh
brew tap saulvh/pubjail https://github.com/saulvh/pubjail
brew install saulvh/pubjail/pubjail
```

Or from a clone:

```sh
git clone https://github.com/saulvh/pubjail.git
cd pubjail
make install
```

The clone links `pubjail` into `~/.local/bin`. Go to your Flutter project and check that your Mac has what a build needs:

```sh
pubjail doctor
```

Then put `pubjail` in front of your usual command:

```sh
pubjail flutter run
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

## Daily use with `flutter run`

`pubjail flutter run` builds the app inside the sandbox, installs it on an Android phone or emulator, and keeps hot reload (`r`) and hot restart (`R`) working. Hot reload stays inside the sandbox too, because Flutter runs packages' build hooks on your Mac when you reload.

- **Android only.** An app in the iPhone simulator can read and change files on your Mac, so running it there would undo the sandbox. Real iPhones need signing, which is untested.
- **Flavors work:** `pubjail flutter run --flavor paid -t lib/main_paid.dart`. `--dart-define` and `--dart-define-from-file` work too.
- **Debug builds only.** DevTools and other options are not supported yet.
- **Your editor can stay open.** Edits reach the app when you hot reload, and builds can't change the files your editor reads.
- **IDE run buttons** still start a normal, unprotected `flutter run`. pubjail builds in a private copy of your project, which VS Code's debugger isn't set up for, so use the terminal.
- If the app is already installed from a normal `flutter run`, Android refuses the new copy, because pubjail signs with its own debug key. pubjail tells you how to remove the old one.

## Tested against an imitation of XCSSET

In September 2026 the pub.dev package `universal_file_viewer` 0.1.5 [shipped the XCSSET malware](https://www.aikido.dev/blog/compromised-flutter-package-on-pub-dev-contains-xcsset-malware) in its example app. It ran from a Gradle hook and an Xcode build rule, then spread to other projects on the Mac.

pubjail was tested with a harmless imitation of those steps, written from public reports. It uses dummy projects and a server on the same Mac. The real package was never downloaded or run.

| The imitation tried to… | `flutter build` | `pubjail flutter build` |
|---|:---:|:---:|
| contact its server | worked | **blocked** |
| drop a file in `/tmp` | worked | **blocked** |
| add hooks to other Gradle, Xcode and git projects | worked | **blocked** |
| add a git hook to this project | worked | **blocked** |
| change this project's own Gradle and Xcode files | worked | **blocked** |

The results were the same in real Android and iPhone builds. To repeat them, run `test/imitation-real.sh`, which needs Flutter, Android Studio and Xcode.

## What changes

| During a build, package code can… | `flutter build` | `pubjail flutter build` |
|---|:---:|:---:|
| read private files outside the project, such as `~/.ssh` | yes | **blocked** |
| change files in your other projects | yes | **blocked** |
| add a git hook or edit your editor settings in this project | yes | **blocked** |
| change this project's source code or build scripts | yes | **blocked** |
| connect straight to any server | yes | **blocked** |
| read what you type in a terminal | yes | **blocked** |
| read the tokens in your other running programs' environment | yes | **blocked** |
| reach the sites in [`allow.txt`](allow.txt) over HTTPS | yes | yes |
| read this project, including keys and `.env` files in it | yes | yes, except files you [hide](#hide-your-secret-files) |

## Hide your secret files

Put a file called `.pubjailhide` in your project, with one name or path per line:

```
android/key.properties
*.jks
.env.production
```

Package code can't read those files, and they aren't copied into the build. Folders work too. Before each build, pubjail names the secret files that package code can still read. If the build itself needs a file, such as an `.env` that your app loads or the key that signs a release, it can't be hidden for that build. Copies in your `.git` folder are not hidden, and pubjail warns you when there are any. pubjail also blocks the whole `build`, `.dart_tool`, `android/.gradle`, `android/app/.cxx` and `ios/Pods` folders of your real project when you hide anything, because they can hold copies. When you hide another file, the next build starts from a new build folder, which removes copies from earlier builds. The one exception: during an iPhone build, a bad package could have left a copy among Xcode's own temporary files, which pubjail doesn't delete. A file you create while `flutter run` is open is only hidden from the next start.

## How it works

<p align="center">
  <img src="assets/how-it-works.svg" alt="The build can use your project, its own build folder and a local proxy to listed sites. Private files, other projects and direct internet are blocked." width="100%">
</p>

- **A private copy:** pubjail copies your project into its own build folder and builds there. The build can read your project but can't write to it.
- **The finished app:** after a successful build, pubjail copies the app back to the usual place, such as `build/app/outputs`. It refuses anything that contains Dart code, editor settings, instruction files for AI assistants, git folders or links that point elsewhere. Folders you name with `--split-debug-info` or `--output` are copied too.
- **Files:** the build can write only to its own build folder in `~/.pubjail/boxes`. It can also read system files, developer tools, the Homebrew programs and the Android SDK.
- **Network:** the only way out is a local proxy that accepts HTTPS to the sites in `allow.txt`. It also checks that each encrypted connection asks for the same site.
- **Your terminal:** package code never gets the terminal itself. pubjail passes the build's text on without control codes, and passes your keys on only during `flutter run`.
- **When a build ends:** pubjail stops every process the build left running before it copies the app or installs it on your phone. `pubjail clean` deletes from inside its own sandbox, so it can only delete build folders.
- **Package downloads:** pub packages are downloaded in a separate step before the build, using your own Flutter's Dart. It runs only when your package lists change.
- **Clean start:** every build starts from your real project files and a Flutter copy that builds can't change.
- **Swift packages:** the prebuilt parts of packages such as Firebase are downloaded through the same proxy, and Swift checks each one against the package's checksum.
- **Rust:** some packages have parts written in Rust. If you have `rustup`, pubjail copies that program into the build folder and downloads Rust there for each project, so packages can't open your own Rust folders.
- **Your own sites:** if a package needs another site, add its name to `~/.pubjail/allow.txt`, one per line. Builds can't edit that file. When a build fails, pubjail names the sites it refused. A bad package can ask for a site too, so only add names you recognise.
- **Separate projects:** each project gets its own copy of Flutter and its own package caches.
- **Shared downloads:** Gradle and Android libraries are downloaded once and reused by your other pubjail projects. Only the proxy, outside the sandbox, can write to that store. It fetches each file itself over HTTPS from the listed site, so a build can ask for a file but can't change what another project gets. Your normal builds don't use the store.
- **Temporary files:** Android builds can't use the shared macOS temporary folder. iPhone builds get a private folder inside it. They can list the rest, but can only open files that match a few of Xcode's own naming patterns.
- **Shared Xcode files:** two ways out of the sandbox through files that Xcode shares between builds were found during testing. pubjail blocks both.
- **Helper programs:** macOS can start a program's helper services outside the sandbox. Package code can't ask for one.
- **Changed files:** after each build, pubjail lists the project files that the build added, changed or deleted in its copy, as a sign of what package code tried. The full list is in `~/.pubjail/state/changes.txt`.
- **Your project stays as it was:** files that Flutter normally updates, such as `pubspec.lock` and `ios/Podfile.lock`, change only in the copy. Run `flutter pub get` yourself when you change dependencies.

## Commands

| Command | What it does |
|---|---|
| `pubjail flutter build <target> [options]` | builds the project in this folder |
| `pubjail flutter run [-d <device>]` | runs it on an Android phone or emulator, with hot reload |
| `pubjail doctor` | checks what builds need and says how to fix what is missing |
| `pubjail clean` | deletes this project's build folder |
| `pubjail clean --all` | deletes every project's build folder and the shared downloads |
| `pubjail --help` | shows help |
| `pubjail --version` | shows the version |

The first build in each project copies Flutter and unpacks its libraries again, so it is slower than later ones and can take several GB. In a test with new Android apps, it took 208 s before downloads were shared, 198 s with an empty store and 108 s once another project had filled it. pub packages and iPhone libraries are still downloaded for each project. After you upgrade Flutter, the next build starts from a new build folder. The first iPhone build after Android builds in the same project, or the other way round, does too. The proxy's log of the last run is `~/.pubjail/state/proxy.log`.

**You need:** a Mac with Flutter on your `PATH`. Android builds need Android Studio in `/Applications` and the Android SDK. iPhone builds need Xcode at `/Applications/Xcode.app`.

## What has been tested

Real release builds on one Mac, with Flutter 3.44.0 and Xcode 27.3. Times are single runs from an empty build folder, downloads included.

| App | Android | iPhone, unsigned |
|---|---|---|
| New Flutter app with two plugins | built, 4 min 31 s | built, 32 s* |
| [Zulip](https://github.com/zulip/zulip-flutter), a full open-source app | built, 8 min 21 s | built, 4 min 45 s |

\* Flutter and the packages were already downloaded for this one.

The two Zulip builds ran at the same time, which slowed both. The iPhone builds needed the minimum iOS version raised to 15 in the new app and in some of Zulip's iPhone libraries, which Xcode 27.3 requires. Those builds used a Flutter copy with a small local fix in its iPhone build code. An unmodified Flutter 3.44.0 was tested separately with a new app: it built for Android and iPhone.

`pubjail flutter run` was tested on one Android emulator with a new app, using unmodified Flutter. Install, app logs, hot reload, hot restart and quit worked, also for an app with two flavors. A dummy build hook that ran during hot reload was blocked from reading or writing outside the project. A physical phone is untested.

`make test` runs 284 checks of the rules and commands in about a minute, using a stand-in Flutter script.

## Project layout

| Path | What it is |
|---|---|
| [`bin/pubjail`](bin/pubjail) | the command |
| [`lib/sandbox.sb`](lib/sandbox.sb) | the sandbox rules |
| [`lib/proxy.py`](lib/proxy.py) | the download proxy |
| [`lib/mirror.py`](lib/mirror.py), [`lib/mirror.gradle`](lib/mirror.gradle) | the shared downloads |
| [`lib/gradlew`](lib/gradlew), [`lib/shims`](lib/shims) | stand-ins that make Gradle and Xcode work inside the sandbox |
| [`allow.txt`](allow.txt) | the sites a build can reach |
| [`lib/run`](lib/run) | installs and starts the app for `flutter run` |
| [`lib/doctor.zsh`](lib/doctor.zsh) | the setup check |
| [`lib/run/sync.py`](lib/run/sync.py) | copies your project into the build folder, also on hot reload |
| [`lib/collect.py`](lib/collect.py) | checks the finished app and copies it back |
| [`lib/changes.py`](lib/changes.py) | lists the files a build changed |
| [`lib/notice.py`](lib/notice.py) | finds secret files and editor plugins, and reads `.pubjailhide` |
| [`lib/cutoff.py`](lib/cutoff.py), [`lib/services.py`](lib/services.py) | cut Android builds off from background services, and watch those services during iPhone builds |
| [`lib/screen.py`](lib/screen.py) | keeps the build away from your terminal |
| [`lib/stop.py`](lib/stop.py), [`lib/clean.sb`](lib/clean.sb) | stop leftover processes and delete build folders safely |
| [`Formula`](Formula) | the Homebrew formula |
| [`test`](test), [`example`](example) | the checks and the demo |

Changes are listed in the [changelog](CHANGELOG.md).

## Known limits

**What a bad package can still do**

- Run through your editor, without any build. The Dart analyzer in VS Code and other editors runs outside pubjail. It loads the plugins named in your `analysis_options.yaml`, so a bad package named there can run code as soon as the project is open. pubjail warns you before each build, and in `pubjail doctor`, when it finds one. In a test, a dependency that wasn't named there was not loaded.
- Upload anything it can read to an allowed site such as `github.com`. That includes signing keys and `.env` files inside your project, unless you hide them.
- Hide code in the finished app. pubjail doesn't check what the app does when you open it.
- During iPhone builds, affect some of your Mac's background services. pubjail warns you when one was switched on or off during the build. Android builds are cut off from them.
- See the names, sizes and dates of files outside your project, but not what is in them. It can also see which programs are running.
- During Android builds, receive local network messages (UDP) meant for another program on your Mac that uses the same port.
- Stay in the build folder's caches after you remove it from your project. Run `pubjail clean` when you remove a package you don't trust.
- During iPhone builds, open or change other programs' temporary files that match those Xcode naming patterns. If a normal Xcode build runs at the same time, that includes its temporary scripts, so don't run both at once.
- With `flutter run`, the app itself runs on your phone or emulator, outside pubjail. In an emulator it can reach services running on your Mac.

**What the changed-file list misses**

- It can't tell package code from Flutter, which changes some of the same files itself.
- With `flutter run`, it also shows your own edits that were copied for a hot reload.
- It skips `build`, `.dart_tool`, `ios/Pods`, `ios/.symlinks` and Android's build caches.
- It shows at most 30 added files and says how many it left out. If the search for added files takes over a minute, it stops and warns you.
- Files over 64 MB are compared by size and time, not content.

**What isn't settled or tested**

- Xcode's check that a prebuilt library is still signed by its maker is off inside pubjail, because that check needs a macOS service that could also contact unlisted servers. Swift packages still check each download against the checksum in the package.
- The open-editor test used the real Dart analyzer that VS Code starts, but not VS Code itself. Android Studio is untested. Opening the `android` folder there runs Gradle, and with it package code, outside pubjail.
- Builds started by pubjail 0.1.0 wrote into your project. pubjail stops once and tells you what to delete if it finds those files.
- A file stays in the shared downloads (up to 10 GB) even if its site later removes it. `pubjail clean --all` empties them. A build can also tell from the speed of a download whether another project already fetched it.
- The XCSSET test copies the steps above, not the whole malware. Its password theft and other parts were not tested.
- Versions 0.1.0 and 0.2.0 let a bad package out of the sandbox completely. 0.2.1 closes that. Each round of attack tests so far has found something serious, so other ways out may exist, and no outside expert has reviewed the rules yet.
- A new Xcode version may use new temporary file names, which would make iPhone builds fail until the rules are updated.
- Real signing is untested.
- Apple has deprecated `sandbox-exec`, which pubjail depends on.
- Android builds are slower than normal ones.

## License

[MIT](LICENSE)
