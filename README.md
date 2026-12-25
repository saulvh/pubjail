<p align="center">
  <img src="assets/banner.svg" alt="pubjail: flutter build, with package code locked in. Beta." width="100%">
</p>

<p align="center"><b>A Flutter plugin can run code on your computer while you build. pubjail runs that build inside a sandbox, on Mac and on Linux.</b></p>

> [!WARNING]
> **Beta: not reviewed by outside experts yet.** Don't make it your only protection. It narrows what a bad package can reach. It does not make one safe. Read the [known limits](#known-limits) first.

[Quick start](#quick-start) · [What changes](#what-changes) · [Hide secret files](#hide-your-secret-files) · [Packages outside your project](#packages-outside-your-project) · [Linux](#linux) · [Fix a failed build](#when-a-build-fails) · [What has been tested](#what-has-been-tested) · [Known limits](#known-limits)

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

The finished app lands in the usual place, such as `build/app/outputs`. The first build of a project is slow and can take several GB, because it gets its own copy of Flutter.

**You need:** a Mac with Flutter on your `PATH`, or [a Linux machine](#linux). Android builds need Android Studio in `/Applications` and the Android SDK. iPhone builds need Xcode 27 or newer.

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
| change this project's source code or build scripts | yes | **blocked** |
| connect straight to any server | yes | **blocked** |
| read what you type in a terminal | yes | **blocked** |
| read the tokens in your other running programs' environment | yes | **blocked** |
| read what your other programs write to the system log | yes | **blocked** |
| start a helper program that runs outside the sandbox | yes | **blocked** |
| switch your Mac's background services on or off | yes | Android: **blocked**. iPhone: you get a warning |
| reach the sites in [`allow.txt`](allow.txt) over HTTPS | yes | yes |
| read this project, including keys and `.env` files in it | yes | yes, except files you [hide](#hide-your-secret-files) |

## Daily use with `flutter run`

`pubjail flutter run` builds the app inside the sandbox, installs it on an Android device, an iPhone or an iPhone simulator, and keeps hot reload (`r`) and hot restart (`R`) working. Hot reload stays inside the sandbox too, because Flutter runs packages' build hooks on your Mac when you reload.

- **iPhone, over Wi-Fi too:** the app is built unsigned inside the sandbox. pubjail then checks, signs, installs and starts it from outside, so package code can't use your signing keys. The signing tool itself can write only to the app. It only installs an app whose id is in your Xcode project, so a bad package can't replace another of your apps. On Android, pubjail warns you when it doesn't find the app's id in your Gradle file.
- **Before the first iPhone run,** run the app once from Xcode, so that Xcode makes a signing profile for it. Features that need extra permissions from Apple, such as push notifications, and app extensions are left out of the test app.
- **iPhone speed:** without the system files that Xcode saves for your iPhone's iOS version, the app runs slower than usual. pubjail tells you when they are missing.
- **iPhone simulator:** when no phone is connected, or with `-d simulator` or a name such as `-d "iPhone 18 Pro"`, pubjail makes a new simulator, puts all of it in a sandbox, runs your app there and deletes it when you quit. A normal simulator can read and change files on your Mac; this one can't.
- **What the simulator can't do:** the app can use the internet over TCP, but not over UDP, which some calls and games use. It can't reach servers on your own Mac, such as `localhost`, or addresses that only have IPv6. It can see the hardware addresses of your Mac's network. It can still change some of your Mac's power settings, such as when the display sleeps, and talk to the Mac programs that draw its graphics and look up addresses. It can also read and change shared memory of other running simulators if it guesses the name. Sound, the microphone and the clipboard shared with your Mac are off. When your app crashes, your Mac shows no crash window and saves no report. If a line from your app or a package starts with `pubjail:`, pubjail puts `build:` or `flutter:` before it. A long line that wraps in your window can still look like one. If your Mac shuts down or pubjail is killed while the simulator runs, run `pubjail clean` before you open the simulator yourself: without pubjail, nothing locks it. The app starts without saved data on every run, and app extensions are untested.
- **Flavors work:** `pubjail flutter run --flavor paid -t lib/main_paid.dart`. `--dart-define` and `--dart-define-from-file` work too.
- **Debug builds only.** DevTools and other options are not supported yet.
- **Your editor can stay open.** Edits reach the app when you hot reload, and builds can't change the files your editor reads.
- **IDE run buttons** still start a normal, unprotected `flutter run`. pubjail builds in a private copy of your project, which VS Code's debugger isn't set up for, so use the terminal.
- If the app is already installed from a normal `flutter run`, Android refuses the new copy, because pubjail signs with its own debug key. pubjail tells you how to remove the old one.

## Protect VS Code (Mac only)

VS Code starts Dart's analysis server as soon as you open a project. That server runs the plugins named in `analysis_options.yaml`, without any build. pubjail can run the server and its plugins in a sandbox:

1. Run `pubjail editor`. It prints three lines: `dart.analyzerPath`, `dart.flutterSdkPath` and `dart.flutterWidgetPreview`.
2. Add them to your VS Code **user** settings.
3. Restart VS Code.

If you move Flutter to another folder, do this again.

Problems, completion, hover, go to definition, rename, quick fixes, organize imports and format on save keep working, with the limits below.

| A plugin in the sandbox can… | |
|---|---|
| read this project, Flutter, your downloaded packages and packages in folders you [allowed](#packages-outside-your-project) | yes, except `.git`, `.env` files, keys and files you [hide](#hide-your-secret-files) |
| read other files | **blocked**, but it sees the names of files that change. By trying file numbers, a program can also list the names of other files and folders. For each of them it sees the size and date, where a symbolic link points and the names of extended attributes |
| see which programs are running | yes |
| send and receive macOS notifications between programs (Darwin notifications) and write to the system log | yes |
| write files itself | only in its own folder in `~/.pubjail` |
| connect to the internet | **blocked**. pubjail downloads packages from `pub.dev` for it, up to 5,000 requests per window, so `pub.dev` sees the names it asks for |
| open web pages by itself, or read your VS Code user settings | **blocked**, except a few Dart settings, such as the line length, which it needs. It can show links to `https` pages |
| show false problems, or suggest bad code | yes, so read a fix before you accept it |
| change the file you have open | yes, when you complete code, fix, format, rename or organize imports, also on save. Formatting can change only spaces, line breaks and last commas |

- **Only the analysis server that VS Code starts is protected.** Your other VS Code extensions, tasks, the run, debug and test buttons, and `flutter pub get` still run normally.
- **These start another analysis server, which runs the plugins outside pubjail:** `dart analyze`, `flutter analyze` and `flutter widget-preview`, in a terminal or a task, and the Dart MCP server, which AI assistants in VS Code can start. To keep VS Code from offering that one, set `dart.mcpServer` to `false`. `dart fix` runs no plugins.
- **Flutter Widget Preview must be off,** because it starts such a server too. While `dart.flutterWidgetPreview` isn't `disabled`, pubjail doesn't start the analysis, and VS Code shows a message that says so. The preview itself can still run then.
- **A project can turn this off, or start programs outside pubjail,** once you trust its folder. Check these before you do:
  - `.vscode/settings.json`, or the `.code-workspace` file you open. They can replace any of the three settings, and add others that change which program starts, such as `dart.sdkPath`, `dart.getFlutterSdkCommand`, `dart.analyzerVmAdditionalArgs` or `dart.env`.
  - `WORKSPACE` together with `dart/config/ide/flutter.json`, or a folder `.jiri_root`, in the project or any folder above it. They can choose another Flutter or Dart, also when `dart.flutterSdkPath` is set.
  - `.flutter`, `vendor/flutter` or `bin/flutter` in the project. VS Code can use them as Flutter if `dart.flutterSdkPath` isn't set. The same goes for the folder that `flutterRoot` names in `.dart_tool/package_config.json`.
  - `.dart_code/autolaunch.json` in the project or any folder in it. VS Code starts the programs it lists by itself, without you pressing Run.

  `pubjail doctor`, run in the project, names the files of the last three kinds, but not a `flutterRoot`, and each `.vscode/settings.json` that names one of these settings or `editor.rename.enablePreview`. It doesn't read `.code-workspace` files. It searches the first 20,000 folders and says so if there are more.
- **VS Code asks you first** when a change touches another file, `pubspec.yaml`, `analysis_options.yaml` or a build hook, or creates or renames a file. It shows the changes, and only those you tick are made. A rename in the file you have open is done without asking when every change replaces the whole old name, not a part of a longer one. Such a rename in more files also asks, unless `editor.rename.enablePreview` is off. A project can turn that off in its own `.vscode/settings.json`.
- **Packages outside your project** stay closed until you allow them with [`pubjail allow-folder`](#packages-outside-your-project), as for builds. Until then VS Code can show wrong problems, and it shows a message with the exact command. Restart the analysis server after you allow one. Of an allowed folder, only the packages that your project uses are opened, without their hidden files, and package code can't change them. For a pub workspace that you allowed with `../pubspec.yaml`, its list of packages in `.dart_tool` can be read too. Each line counts for the project you ran the command in, but all projects open in one VS Code window share one sandbox.
- **After you remove a bad package,** close VS Code and run `pubjail clean` in the project. The package could have changed the copies of other packages that pubjail keeps for VS Code. Those would run again, still in the sandbox.
- **After you change a `.pubjailhide` file, or make a folder that it names,** restart the analysis server. VS Code uses the new list only from then on. The same goes for the `build` folder of a package you add while VS Code runs. If the lists together are too long for the Mac sandbox, from about 2,600 lines, or if one line or folder name is, the analysis doesn't start and VS Code shows a message.
- **Completion** changes only the word at your cursor or the address of an `import`. At the top of the open file it can add `import` lines for Dart's own libraries and for files that exist in your project or its packages. A plugin can choose which suggestion comes first, so look at it before you press Enter or Tab. Typing other keys never accepts one.
- **What you lose:** `editor.formatOnType` does nothing for Dart files. The color picker shows colors but can't change them. A completion doesn't add a name to the `show` list of an `import`. Hover text shows no images and only `https` links, text without formatting appears as a code block, and some signs get an extra space, such as `List< int>`. Organize imports and fix all change only the open file. A fix can't delete or replace files, and one with fields to fill in works only in the open file. Go to definition leads only to files of this project, Flutter, your packages, also those in folders you allowed. Dart files that you haven't saved yet, hidden files and files of other projects get no analysis. Neither does a file behind a symbolic link inside your project, or one that VS Code opens with other capital letters, or another way of storing accents, than its name on disk. If you open one file under two addresses, fixes, formatting and completion stop for it, and its tests lose their Run links, until you close one. In `pubspec.yaml` and build hooks, completion inserts only the name you pick. Files in `hook` and `analyzer_plugin` folders and `flutter_test_config.dart` aren't formatted, because other tools run them.
- **The warning about editor plugins** before a build and in `pubjail doctor` still appears, because pubjail doesn't read your VS Code settings.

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

## Hide your secret files

Put a file called `.pubjailhide` in your project, with one name or path per line:

```
android/key.properties
*.jks
.env.production
```

Package code can't read those files, and they aren't copied into the build. Folders work too. Before each build, pubjail names the secret files that package code can still read.

- **Files the build needs can't be hidden**, such as an `.env` that your app loads or the key that signs a release.
- **Old copies in your project:** when you hide anything, pubjail also blocks your real project's `build`, `.dart_tool`, `android/.gradle`, `android/app/.cxx` and `ios/Pods` folders, because they can hold copies. The same goes for those folders in every package inside your project.
- **Old copies in the build folder:** when you hide another file, the next build starts from a new build folder. During an earlier iPhone build, a bad package could still have left a copy among Xcode's own temporary files, which pubjail doesn't delete.
- **Copies in `.git` are not hidden.** pubjail warns you when there are any. To block that whole folder, add a line `.git`. A second name (a hard link) elsewhere in your project is hidden too.
- **While a build or `flutter run` is open:** a file that appears then, for example after a `git checkout`, is only hidden from the next start.
- **In folders too:** a `.pubjailhide` in a folder of your project hides files in that folder. It must be a normal file, not a link.

## Packages outside your project

Some apps use packages from folders next to them, with `path: ../../packages/ui` or a pub workspace. pubjail opens such a folder only after you allow it. Until then the build stops, names the folders and gives you the command, such as:

```sh
pubjail allow-folder ../../packages/ui
```

- **Only what you allow:** nothing in the project can allow a folder. Your choice is saved for each project in `~/.pubjail/folders`, where builds can't write. If one of those packages uses another package, pubjail asks for that folder too.
- **Pub workspaces:** `pubjail allow-folder ../pubspec.yaml` opens only the root's `pubspec.yaml`, `pubspec.lock` and `pubspec_overrides.yaml`. The packages in the workspace are allowed one by one, and the rest of the repository stays closed.
- **Treated like your project:** the folders are copied, and changes stay in the copy. Your project's `.pubjailhide` works there too, also with paths such as `../ui/.env`, and so does every `.pubjailhide` inside the folder. Hot reload picks up your edits. In the list of changed files they are marked `(other folder)`.
- **In VS Code too:** if you use [the sandbox for VS Code](#protect-vs-code-mac-only), the same list opens the packages there.
- **Never allowed:** your home folder and the folders above it, the whole disk, and pubjail's own folder.
- **Look before you allow.** A bad pull request can name any package folder on your computer, and package code can read everything in a folder you allow. Its `.git` folders stay closed, and build folders such as `build`, `.dart_tool` and `ios/Pods` are not copied.
- **To undo it,** remove the line from the file in `~/.pubjail/folders` that pubjail names, and run `pubjail clean`.

A path in `pubspec.yaml` that is written in full or goes through a link is refused. Other files outside the project that a package needs, such as a folder with Rust code, are not found for you: allow that folder yourself.

## Linux

On Linux, pubjail builds Android apps and runs them on an Android device or emulator. It uses [bubblewrap](https://github.com/containers/bubblewrap), the sandbox tool that Flatpak uses.

1. Install it. On Ubuntu and Debian: `sudo apt install bubblewrap`.
2. Clone pubjail and run `make install`, as in the [quick start](#quick-start). Then run `pubjail doctor` in your project.
3. If it says that Linux did not allow a sandbox, which happens on Ubuntu 24.04, turn on Ubuntu's own rule for bubblewrap and run `pubjail doctor` again:

   ```sh
   sudo apt install apparmor-profiles
   sudo cp /usr/share/apparmor/extra-profiles/bwrap-userns-restrict /etc/apparmor.d/
   sudo apparmor_parser -r /etc/apparmor.d/bwrap-userns-restrict
   ```

4. Build with `pubjail flutter build apk`, `appbundle` or `aar`, or start the app with `pubjail flutter run`. On hot reload, a separate helper copies your changed files in, so package code still never sees your real project.

You also need Flutter from its own folder (not snap), the Android SDK and Java, on a 64-bit Intel or AMD machine.

| | Mac | Linux |
|---|---|---|
| Your private files and other projects | blocked | not there at all: the build only sees system files, the Android SDK, Java and its own folder |
| Your project and folders you allowed | can be read, except hidden files | only the private copy and your project's `.git` folder |
| Hidden files | blocked, also under a second name (a hard link). Copies in `.git` can still be read | never copied in, also not under a second name. Copies in `.git` can still be read |
| Network | only the download proxy | only the download proxy, and nothing on your own computer |
| Your other programs | blocked, but their names can be seen | can't be seen |
| Background services | Android: blocked. iPhone: warning | can't be reached |
| Processes left after a build | stopped by pubjail | stopped by Linux itself |
| iPhone builds | yes | no: they need a Mac |

On both, a build can upload anything it can read to an allowed site, and pubjail doesn't check what the finished app does. On Linux, a flaw in the Linux kernel could let a package out. pubjail turns off the kernel features that such attacks often use.

## GitHub Actions

Build machines often hold release keys and passwords. The action installs pubjail on GitHub's Ubuntu machines (Android) and Mac machines (Android and iPhone). For iPhone, use `runs-on: xcode-27`: `macos-latest` still has Xcode 26, which doesn't work in pubjail. Build without any keys first, then sign in a later step that runs no package code:

```yaml
jobs:
  build:
    runs-on: ubuntu-24.04
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@v7
        with:
          persist-credentials: false
      - uses: saulvh/pubjail@v0.10.0
      # Install Flutter here, the way you do now.
      - run: pubjail flutter build appbundle
      - name: Sign
        env:
          KEYSTORE: ${{ secrets.KEYSTORE_BASE64 }}
          PASSWORD: ${{ secrets.KEYSTORE_PASSWORD }}
        run: |
          echo "$KEYSTORE" | base64 -d > "$RUNNER_TEMP/release.jks"
          jarsigner -keystore "$RUNNER_TEMP/release.jks" -storepass:env PASSWORD build/app/outputs/bundle/release/app-release.aab upload
```

`upload` is the name of the key inside the keystore. In `android/app/build.gradle.kts`, delete the `signingConfig` line of the release build, so that the build leaves the app unsigned. For more safety, write the full commit id of a release instead of the version name, because a tag can be moved.

**What it protects during the build**
- Keys and passwords in the environment, in the home folder and in the runner's temporary folder can't be read.
- A build can't become administrator, or add variables and programs to later steps. Text that it prints can't give GitHub commands.
- If pubjail finds an access token in a `.git` folder in the project, or a sign-in file from Google's `auth` action, it stops before the build.

**What it doesn't protect**
- **Other steps.** `flutter pub get`, `flutter test`, `dart run` or Gradle without pubjail run package code with everything that step can reach. After a build, treat the project folder as changed by packages, and don't run its code in the step that has your keys.
- **Files in the project folder.** A build can read them, so don't keep keys there. On GitHub, use secrets. Some sign-in actions also write a key file there, so run them after the build.
- **A second build in the same job, on Linux.** It uses the Flutter copy that the first build could change. Run `pubjail clean` in between if the two builds use different packages.
- **iPhone builds have one gap.** As on your own Mac, they can affect some background services. pubjail warns you when one was switched on or off.
- **The app itself.** A bad package can still put bad code in your app, and you would sign it.

## When a build fails

1. Look for `pubjail: the build asked for sites that are not allowed`. If you know the site and trust it, add its name to `~/.pubjail/allow.txt`, one per line, and build again. A bad package can ask for a site too, so only add names you recognise. Builds can't edit that file.
2. Run `pubjail doctor`. It checks what builds need and says how to fix what is missing.
3. Run `pubjail clean` to start again from an empty build folder.
4. Try the same build without pubjail only if you trust every package in it. If it fails there too, pubjail isn't the cause.

The proxy's log of the last run is `~/.pubjail/state/proxy.log`.

## How it works

<p align="center">
  <img src="assets/how-it-works.svg" alt="The build can read your project, write to its own build folder and use a local proxy to listed sites. Private files, other projects and direct internet are blocked." width="100%">
</p>

**Your project**

- **A private copy:** pubjail copies your project into its own build folder and builds there. The build can read your project but can't write to it.
- **Clean start:** every build starts from your real project files. On a Mac, builds also can't change their Flutter copy.
- **The finished app:** after a successful build, pubjail copies the app back to the usual place, such as `build/app/outputs`. It refuses anything that contains Dart code, editor settings, instruction files for AI assistants, git folders or links that point elsewhere. Folders you name with `--split-debug-info` or `--output` are copied too.
- **Your project stays as it was:** files that Flutter normally updates, such as `pubspec.lock` and `ios/Podfile.lock`, change only in the copy. Run `flutter pub get` yourself when you change dependencies.
- **Changed files:** after each build, pubjail lists the project files that the build added, changed or deleted in its copy, as a sign of what package code tried. The full list is in `~/.pubjail/state/changes.txt`.

**Your Mac**

- **Files:** the build can write only to its own build folder in `~/.pubjail/boxes`. It can also read system files, developer tools, the Homebrew programs and the Android SDK.
- **Your terminal:** package code never gets the terminal itself. pubjail passes the build's text on without control codes, and passes your keys on only during `flutter run`.
- **Helper programs:** macOS can start a program's helper services outside the sandbox. Package code can't ask for one.
- **Background services:** Android builds are cut off from them. iPhone builds aren't yet, so pubjail warns you when one was switched on or off during the build.
- **Temporary files:** Android builds can't use the shared macOS temporary folder. iPhone builds get a private folder inside it. They can list the rest, but can only open files that match a few of Xcode's own naming patterns.
- **Shared Xcode files:** two ways out of the sandbox through files that Xcode shares between builds were found during testing. pubjail blocks both.
- **When a build ends:** pubjail stops every process the build left running before it copies the app or installs it on your phone. `pubjail clean` deletes from inside its own sandbox, so it can only delete build folders.

**Downloads**

- **Network:** the only way out is a local proxy that accepts HTTPS to the sites in `allow.txt`. It also checks that each encrypted connection asks for the same site. During `pubjail flutter run` there is one more way: the debug connection to your app, see [Known limits](#known-limits).
- **Package downloads:** on a Mac, pub packages are downloaded in a separate step before the build, using your own Flutter's Dart. It runs only when your package lists change. On Linux, the build downloads them itself, inside the sandbox.
- **Separate projects:** each project gets its own copy of Flutter and its own package caches. On Linux, a package can change that project's copy, and the change stays until you run `pubjail clean`.
- **Shared downloads:** Gradle and Android libraries are downloaded once and reused by your other pubjail projects. Only the proxy, outside the sandbox, can write to that store. It fetches each file itself over HTTPS from the listed site, so a build can ask for a file but can't change what another project gets. Your normal builds don't use the store.
- **Swift packages:** the prebuilt parts of packages such as Firebase are downloaded through the same proxy, and Swift checks each one against the package's checksum.
- **Rust:** some packages have parts written in Rust. If you have `rustup`, pubjail copies that program into the build folder and downloads Rust there for each project, stable unless the package asks for another version, so packages can't open your own Rust folders.

## Commands

| Command | What it does |
|---|---|
| `pubjail flutter build <target> [options]` | builds the project in this folder |
| `pubjail flutter run [-d <device>]` | runs it on an Android device, an iPhone or an iPhone simulator, with hot reload |
| `pubjail allow-folder <path>` | lets this project use a [package folder outside it](#packages-outside-your-project) |
| `pubjail doctor` | checks what builds need and says how to fix what is missing |
| `pubjail editor` | shows how to protect VS Code |
| `pubjail clean` | deletes this project's build and editor folders |
| `pubjail clean --all` | deletes every project's build and editor folders and the shared downloads |
| `pubjail --help` | shows help |
| `pubjail --version` | shows the version |

The first build in each project copies Flutter and unpacks its libraries again, so it is slower than later ones. pub packages and iPhone libraries are downloaded for each project. The next build also starts from a new build folder after you upgrade Flutter, and when you switch the same project between Android and iPhone builds.

## What has been tested

Real builds on one Apple silicon Mac with Xcode 27.3. The iPhone builds in this table are unsigned.

| App | What it covers | Android | iPhone |
|---|---|:---:|:---:|
| New Flutter app, Flutter 3.44.0 and 3.50.4 | the basics | built | built |
| New app with `integration_test` | Flutter's own test package | built | built |
| New app with Firebase, Firestore and Sentry | large prebuilt Swift packages | not tested | built |
| New app with a Rust package | code compiled with `rustup` | built, also on Linux | not tested |
| New app with a package next to it, and the same app as a pub workspace | folders you allow | built | built |
| [Wonderous](https://github.com/gskinnerTeam/flutter-wonderous-app) | a full open-source app | built | built |
| [Zulip](https://github.com/zulip/zulip-flutter) | a full open-source app | built* | built* |
| [Saber](https://github.com/saber-notes/saber) | Rust and a layered app icon | fails | built |

\* With pubjail 0.1.0, not repeated since.

- **Saber on Android** needs libraries from `jitpack.io` and from a site without HTTPS. pubjail doesn't allow either.
- **Packages outside the project** were not tested with `flutter run` on a real device, or on Linux. [LocalSend](https://github.com/localsend/localsend), a pub workspace, finds all its packages, but one of them needs `jcenter.bintray.com`, which pubjail doesn't allow, so its Android build fails.
- **Minimum iOS version:** Xcode 27.3 needs iOS 15 or later, so it was raised in most of the new apps and in some libraries of Wonderous and Zulip.
- **Time:** in a test with new Android apps, the first build took 208 s before downloads were shared, and 108 s once another project had fetched the same files. Repeat builds of a small app took 16 s for Android and 25 s for iPhone, on the Mac in the table.
- **`pubjail flutter run`** was tested on one Android emulator with new apps. On it, the app couldn't reach a dummy server on the Mac or `adb`; without the block, it could. Install, logs, hot reload, hot restart and quit worked, also with two flavors. A dummy build hook that ran during hot reload couldn't read or write outside the project.
- **`pubjail flutter run` on an iPhone** was tested on one iPhone 15 Pro with iOS 27.2.1, over Wi-Fi, with one new app. Install, logs, an edit with hot reload, hot restart and quit worked. The start took about 80 s.
- **VS Code:** a test drove real windows of VS Code 1.145.2 with the Dart extension 3.150.0 and Flutter 3.44.0, on one small dummy app. Problems, completion, hover, go to definition, rename, a quick fix, a refactoring, organize imports and format on save worked. The first four also worked after a window reload or with two windows open. A dummy plugin tried 12 ways to read, write, run or connect outside the sandbox. All were refused, and all worked without pubjail. Closing the windows stopped everything, including a program that the plugin had left running. To repeat it, see `test/editor/window.py`. In another window, a hostile program took the place of the analysis server. It couldn't load a picture from hover text, read other settings or change another open file without asking. All three worked without pubjail. Other features, such as the call hierarchy, were only tested with made-up messages. No published plugin was tested.
- **GitHub Actions:** before every release, the action builds an app with planted code that looks for a dummy key, on Ubuntu (Android) and Mac (Android and iPhone). The signing example above is tested on Ubuntu.
- **Linux:** GitHub's Ubuntu 24.04 machines run 198 checks and build a new Flutter 3.44.0 app before every release. They also start it on an Android emulator, with an edit, hot reload, hot restart and quit, and build it with a Rust package. No other Linux version was tested.
- **The iPhone simulator** was tested with Xcode 27.3 and iOS 27.0: one new app with an edit, hot reload, hot restart and quit, and one app with seven common plugins. `make simulator` tries 42 ways out of the simulator with harmless files. It first checks that 38 of them work without the sandbox; the other four only exist inside a simulator.
- **`make test`** on a Mac runs 553 checks of the rules and commands in one to two minutes, using a stand-in Flutter script.
- **`make editor`** runs 1,796 checks of the protection for VS Code in about two and a half minutes, with a stand-in analysis server and without VS Code.

## Known limits

**What a bad package can still do**

- Run through your editor, without any build. The Dart analyzer runs outside pubjail, unless you [protect VS Code](#protect-vs-code-mac-only). In other editors it always does. It loads the plugins named in your `analysis_options.yaml`, so a bad package named there can run code as soon as the project is open. pubjail warns you before each build, and in `pubjail doctor`, when it finds one or can't read the file. In a test, a dependency that wasn't named there was not loaded.
- Upload anything it can read to an allowed site such as `github.com`. That includes signing keys and `.env` files inside your project, unless you hide them.
- Hide code in the finished app. pubjail doesn't check what the app does when you open it.
- During iPhone builds, affect some of your Mac's background services. pubjail warns you when one was switched on or off during the build. Android builds are cut off from them.
- See the names, sizes and dates of files outside your project, but not what is in them. It can also see which programs are running.
- During Android builds, receive local network messages (UDP) meant for another program on your Mac that uses the same port.
- Stay in the build folder's caches after you remove it from your project. Run `pubjail clean` when you remove a package you don't trust.
- During iPhone builds, open or change other programs' temporary files that match those Xcode naming patterns. If a normal Xcode build runs at the same time, that includes its temporary scripts, so don't run both at once.
- With `flutter run`, the app itself runs on your phone or emulator, outside pubjail. On an emulator, pubjail blocks every app from reaching your computer, also through `10.0.2.2` and your computer's own network addresses, until the emulator restarts. When you quit, it removes your app there and keeps its data for the next `pubjail flutter run`. If the emulator restarts while your app is running, the block is gone and your app is still there: delete it, or run it with pubjail again. Emulators with a "Google Play" image are refused, so use one with a "Google APIs" image. Ports that you open with `adb reverse` can be used by the app.
- During `flutter run`, package code is connected to your app on the phone, and that app has its own network. A bad package can use it to send your project files to any server.
- With `flutter run` on an iPhone, Apple's tools for signing, installing and debugging read the built app outside the sandbox. The signing tool has a strict sandbox of its own, the other two don't yet. The debugger may also open other files on your Mac that the app names. A bad app that attacks a flaw in those tools could get out.
- In a [protected VS Code](#protect-vs-code-mac-only), fill your disk, or use up memory and processor time until you close the window. pubjail sets no limit on these. `pubjail clean` frees the disk space.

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
- Many rounds of attack tests were run, and most of them found something serious. Those problems are fixed, but other ways out may exist. The rounds were run by AI agents. No outside expert has reviewed the rules yet. Use the newest version: a bad package could get out of 0.1.0 and 0.2.0 completely, and out of 0.4.0 during `flutter run` on an iPhone. In 0.4.1 and 0.5.0, an app started on an iPhone could still make pubjail damage other programs on your Mac. Before 0.7.0, an app that `flutter run` started on an Android emulator could control `adb` on your Mac, and through it some of your Mac's programs.
- Xcode 26 and older don't work for iPhone builds. They ask a simulator service that pubjail blocks.
- A new Xcode version may use new temporary file names, which would make iPhone builds fail until the rules are updated.
- On a Mac, apps with the `sqlite3` package from version 3 fail, because it downloads its library with a program that ignores pubjail's download settings. For iPhone apps, this in `pubspec.yaml` helps, and the app then uses the SQLite that comes with the iPhone: `hooks: {user_defines: {sqlite3: {source: system}}}`. With it, Android apps build too, but whether they run was not tested.
- Signing for the App Store, a physical Android phone and Intel Macs are untested. On an iPhone, flavors and apps with extensions are untested, and so is the faster start with Xcode's saved system files.
- Apple has deprecated `sandbox-exec`, which pubjail depends on.
- Android builds are slower than normal ones.

## Project layout

<details>
<summary>What each file does</summary>

| Path | What it is |
|---|---|
| [`bin/pubjail`](bin/pubjail) | the command |
| [`lib/sandbox.sb`](lib/sandbox.sb) | the sandbox rules |
| [`lib/proxy.py`](lib/proxy.py) | the download proxy |
| [`lib/mirror.py`](lib/mirror.py), [`lib/mirror.gradle`](lib/mirror.gradle) | the shared downloads |
| [`lib/gradlew`](lib/gradlew), [`lib/shims`](lib/shims) | stand-ins that make Gradle and Xcode work inside the sandbox |
| [`allow.txt`](allow.txt) | the sites a build can reach |
| [`bin/pubjail-linux`](bin/pubjail-linux), [`lib/linux`](lib/linux) | the command and the sandbox rules on Linux |
| [`lib/run`](lib/run) | installs and starts the app for `flutter run` |
| [`lib/doctor.zsh`](lib/doctor.zsh) | the setup check |
| [`lib/run/sync.py`](lib/run/sync.py) | copies your project into the build folder, also on hot reload |
| [`lib/collect.py`](lib/collect.py) | checks the finished app and copies it back |
| [`lib/changes.py`](lib/changes.py) | lists the files a build changed |
| [`lib/notice.py`](lib/notice.py) | finds secret files and editor plugins, and reads `.pubjailhide` |
| [`lib/folders.py`](lib/folders.py) | finds packages outside your project and keeps the list of folders you allowed |
| [`lib/editor`](lib/editor) | the sandbox for VS Code's analysis server, and the filter for its messages |
| [`lib/cutoff.py`](lib/cutoff.py), [`lib/services.py`](lib/services.py) | cut Android builds off from background services, and watch those services during iPhone builds |
| [`lib/screen.py`](lib/screen.py) | keeps the build away from your terminal |
| [`lib/stop.py`](lib/stop.py), [`lib/clean.sb`](lib/clean.sb) | stop leftover processes and delete build folders safely |
| [`action.yml`](action.yml) | installs pubjail in GitHub Actions |
| [`Formula`](Formula) | the Homebrew formula |
| [`test`](test), [`example`](example) | the checks and the demo |

</details>

Changes are listed in the [changelog](CHANGELOG.md).

## License

[MIT](LICENSE)
