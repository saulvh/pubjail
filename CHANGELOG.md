# Changelog

## 0.10.0 (2026-12-25)

**VS Code**

- On a Mac, pubjail can run the Dart analysis server that VS Code starts, with its plugins, in a sandbox. Before, a bad package named in `analysis_options.yaml` could run code outside pubjail as soon as you opened the project. `pubjail editor` prints the settings to add. The README says what this doesn't protect.
- `pubjail doctor` names files in a project, or in the folders above it, that can make VS Code use another Flutter or Dart, so that nothing runs in pubjail, or start programs by itself. It searches the folders of the project too. It also names each `.vscode/settings.json` that changes which Dart or analysis server starts, such as `dart.analyzerPath` or `dart.sdkPath`, or `editor.rename.enablePreview`.
- Packages outside the project stay closed in VS Code until you allow them with `pubjail allow-folder`, the same list as for builds. VS Code shows the exact command.
- `pubjail clean` also deletes the folders that this uses.
- Folder names with line breaks or control characters can no longer fake lines in what `pubjail doctor` prints.

**Secret files**

- The warning about secret files also finds names such as `prod.env` and `.envrc`.

## 0.9.0 (2026-12-25)

**Packages outside the project folder**

- Projects that use packages next to them, such as `path: ../../packages/ui`, and pub workspaces now build, once you allow each folder with `pubjail allow-folder <path>`. The build stops and gives you the exact command. pubjail copies those folders like the project itself: hidden files stay hidden, hot reload picks up your edits, and your real files are never changed. On Linux it was only tested with a stand-in Flutter.

**Also**

- A `.pubjailhide` in a folder of your project now counts for that folder. A `.pubjailhide` that is a link, or can't be read, now stops the build.
- When pubjail is killed, its download proxy stops too.
- **Mac:** a build can no longer lock files outside its own folder, which could make other programs wait, or change how much disk space is reserved for them.
- Projects with thousands of hidden files now build on Linux too.
- The README says how to build iPhone apps that use the `sqlite3` package.

## 0.8.2 (2026-12-25)

**Security fixes, mostly for Macs.**

- **Mac:** package code could read any file that is marked as executable and that you can run, such as a deploy script or a compiled program. That included hidden files and files outside your project, also from an app in the iPhone simulator. Files that aren't marked as executable, such as a normal `.env` or SSH key, were not affected.
- When you hide files, the build folders of packages inside your project are now blocked or left out too. They can hold old copies.
- `a/**/name` and `**/name` in `.pubjailhide` now also hide `a/name` and `name`.

## 0.8.1 (2026-12-24)

**Security fixes for hidden files.**

- **Mac:** package code could read files that you had hidden with `.pubjailhide`, by cloning the folder they are in. Folder clones outside pubjail's own folders are now blocked.
- **Mac:** in two rare setups, hidden files could also be read directly: with an accent in the name and Latin-1 language settings, or in a `build` folder that can't be listed. The build now blocks them, or stops.
- **Linux:** a line `.git` in `.pubjailhide` had no effect, so package code could still read that folder. It is now hidden.

## 0.8.0 (2026-12-24)

**iPhone simulator**

- `pubjail flutter run` works on an iPhone simulator, with hot reload and hot restart. pubjail makes a new simulator for each run, puts all of it in a sandbox, and deletes it afterwards. Your Mac shows no crash window for anything in it, your app included.

**Also**

- pubjail is now a beta. The newest round of attack tests found nothing serious, but no outside expert has reviewed it yet.
- Lines from your app or packages that start with `pubjail:` now get a label in front, so they don't look like messages from pubjail.
- `pubjail clean` now also works after pubjail was killed. Before, you had to delete a lock folder first.
- Fixed: `pubjail clean` could say that it deleted a build folder that macOS had refused to delete, and a package could lock files so that they couldn't be deleted.
- Fixed: iPhone apps with Swift macros, such as `@Observable` or the ones in RevenueCat, didn't build.

## 0.7.1 (2026-12-24)

**Security fix for Macs.**

- A program that a package started could keep running after you stopped a build with Ctrl-C, and `pubjail clean` didn't stop it either. It stayed inside the sandbox, without internet access, until the next build of that project or a restart. pubjail now finds and stops it. Linux was not affected.

## 0.7.0 (2026-12-24)

**Security fixes.** Upgrade before you use `flutter run` on an Android emulator again.

- With `flutter run` on a Mac, an app on an Android emulator could control `adb` on your computer, and through it your other Android devices and some programs on your Mac. pubjail now closes every app on the emulator off from your computer before it starts yours, and removes yours when you quit, but keeps its data. If it can't, it doesn't start the app. Emulators with a "Google Play" image are refused.
- The editor-plugin warning could miss a plugin that was written in an unusual way.
- A file name made by a build could send control codes to your terminal on the next build.
- After a long first message, a connection to an allowed site could name another site. pubjail now checks this in more cases.
- On Linux, builds could reach sockets in folders inside `.git`.
- A build can no longer start so many programs that pubjail can't clean up after it.
- Copying a finished app now also refuses more files that editors, assistants and build tools load on their own.

**Linux**

- `pubjail flutter run` works on an Android device or emulator, with hot reload and hot restart.
- Packages with parts written in Rust now build.

**Faster**

- On a Mac, `git` starts directly instead of through Apple's launcher. Repeat builds of a small app went from 21 s to 16 s for Android, and from 30 s to 25 s for iPhone.

**Also**

- Fixed: a build could freeze and never finish on a Mac where macOS was slow to report what the sandbox refused. pubjail now turns those reports off. What is refused has not changed.
- Messages that an app on an iPhone prints as it starts, or while the system writes, are no longer lost.
- Packages that look for `cargo` before they choose a Rust version now find stable Rust.
- On an iPhone, pubjail now chooses the port of the app's debug connection, and checks that a Dart app answers there.
- Apple's signing tool now runs in its own strict sandbox: it can read only the app, your keychain and system files, and has no network.
- Damaged notes from an earlier build no longer stop the next one.
- An app id in a comment of your Gradle file no longer counts as yours.
- The editor-plugin warning says when a file includes one from a package that is missing.

## 0.6.0 (2026-12-23)

**Security fixes.** Upgrade before you use `flutter run` on an iPhone again.

- An app started on an iPhone could make Apple's signing tool change and sign other programs on your Mac. The signing tool can now write only to the app, and an app that points to programs elsewhere is refused.
- If your `PATH` contains a relative folder such as `./node_modules/.bin`, a build could leave programs that pubjail then ran outside the sandbox. pubjail now uses only the system's own programs.
- `pubjail clean` deletes files that a build locked in unusual ways.

**GitHub Actions**

- New action: `uses: saulvh/pubjail@v0.6.0` installs pubjail on GitHub's Ubuntu and Mac machines. The README shows how to build without keys and sign afterwards.
- Text printed by a build, and file names chosen by a package, can't give commands to GitHub.
- pubjail stops on GitHub when it finds an access token in a `.git` folder in the project, or a saved Google sign-in in the project.

**Also**

- iPhone builds need Xcode 27 or newer. `pubjail doctor` and iPhone builds now say so.
- Hot reload swaps a changed file in one step. Before, the file was missing for a moment.
- On a Mac without Android Studio, pubjail uses the Java in `JAVA_HOME`.
- Downloads are tried again when a site says that it is busy.
- A Homebrew git with its own settings file no longer breaks builds.
- A hidden file can't be read under a second name (a hard link) in your project.
- The editor-plugin warning understands more ways to write `analysis_options.yaml`, and says when it can't check a file.
- Android `flutter run` warns you when it doesn't find the app's id in your Gradle file.

## 0.5.0 (2026-12-23)

**Linux**

- pubjail now builds Android apps on Linux: `pubjail flutter build apk`, `appbundle` and `aar`. It uses bubblewrap, the sandbox tool that Flatpak uses.
- The build doesn't see your home folder, your other programs or your network. It gets a private copy of the project, your `.git` folder, the Android SDK, Java and the download proxy.
- GitHub's Ubuntu 24.04 machines test it on every push, with attack checks and a real app build.
- `flutter run`, iPhone builds and packages with Rust parts don't work on Linux yet.
- Two attack reviews were done before this release. The first found serious holes, which are fixed. The second found none.

**Mac**

- A hidden file that has a second name (a hard link) is no longer copied into the build folder under that name. Builds can still read it in your project, so pubjail still warns you.

## 0.4.1 (2026-12-23)

Security update for `flutter run` on an iPhone. **Upgrade from 0.4.0 before you use it again.** Builds, and `flutter run` on Android, are not affected.

- In 0.4.0, a bad package could run code outside the sandbox when `flutter run` started the app on an iPhone. The helper that starts the app could load a file that the build had left behind. An attack test found this a few hours after the release. It no longer does.
- The app id must now match your Xcode project exactly. Before, a project with a variable in its id accepted other ids too.
- Refuses an app that contains programs for other systems, such as a Mac program that would get your signature.
- File names chosen by a package can't put control codes in pubjail's error messages.

## 0.4.0 (2026-12-23)

**`flutter run` on a real iPhone**

- `pubjail flutter run` now works on an iPhone, also over Wi-Fi, with logs, hot reload and hot restart.
- The app is built unsigned inside the sandbox. Signing and installing happen outside it, so package code never gets near your signing keys.
- pubjail refuses an app whose id isn't in your Xcode project, and an app that contains links.
- iPhone simulators are still not supported, because an app there can change files on your Mac.

**Fixes**

- Closing the terminal window during `flutter run` now stops everything. Before, it kept running.

## 0.3.0 (2026-12-23)

Security update. Upgrade from every earlier version.

**Security**

- Package code can't read what your other programs write to the system log. The 0.2.1 notes said this was already blocked. It wasn't.
- Android builds are cut off from your Mac's background services. iPhone builds aren't yet: pubjail warns you when a background service was switched on or off during one.
- Hidden files can no longer be read from copies in your project's own `build`, `.dart_tool`, `android/.gradle`, `android/app/.cxx` and `ios/Pods` folders.
- Warns when a hidden file has a second name (a hard link).
- Builds can't change a small text settings file of macOS outside the build folder.
- The proxy checks every plain request to start encryption, not only the first one in a connection.
- Copies nothing when a build replaced its private copy of your project.
- `clean` can delete folders that a build locked.

**Building**

- Fixes Android builds of apps that use `integration_test`, which 0.2.0 and 0.2.1 could not build.
- Android projects that ask Gradle for their own Java version now build with Android Studio's Java.
- Packages with parts written in Rust now build, if you have `rustup`.
- iPhone apps with a layered `AppIcon.icon` now build.
- When a build fails, pubjail names the sites it refused.
- `pubjail doctor` names the packages that your editor runs outside pubjail.

## 0.2.1 (2026-12-23)

Security update. Upgrade from 0.1.0 and 0.2.0: in both, a bad package could run code outside the sandbox.

- Package code can no longer start helper services, which macOS runs outside the sandbox.
- `flutter run` stops leftover build processes before it installs the app.
- Package code can't read your Mac's global settings, such as text replacements, or saved system log files.
- iPhone builds can't open local network ports.
- Hiding another file starts a new build folder, without the copies that earlier builds kept there.
- Warns when a hidden file is only staged in git.
- Removes files that a build planted in fake cache folders.
- Refuses finished apps that contain instruction files for AI assistants.
- The download proxy survives a flood of connections.

## 0.2.0 (2026-12-23)

- Builds now run in a private copy of the project and can't write to the project itself. This closes the way out through an open editor's Dart analyzer that 0.1.0 had.
- Checks the finished app before copying it back.
- `pubspec.lock` and `ios/Podfile.lock` no longer update in your project during a build. Run `flutter pub get` yourself.
- Hot reload copies your latest edits first.
- Package code no longer gets your terminal, so it can't read what you type or send control codes.
- Stops every process a build leaves running, and `clean` can only delete build folders.
- Downloads pub packages in a separate step, only when your package lists change.
- The proxy checks that each encrypted connection asks for the site it named.
- Refuses finished apps that contain a git folder.
- Blocks shared memory, local servers, disk tools, and Homebrew's data and settings.
- Starts from a new build folder after a Flutter upgrade.
- Swift packages with prebuilt parts, such as Firebase and Sentry, now build for iPhone.
- Package code can't read the environment or arguments of your other running programs.
- Every build starts from your real project files and a Flutter copy that builds can't change.
- `flutter run` checks that the debug connection belongs to the app.
- `.pubjailhide` hides files in your project from package code, and pubjail names the secret files that are still readable.
- Warns about packages that your editor runs outside pubjail.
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
