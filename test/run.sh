#!/bin/zsh -f
setopt no_unset pipe_fail
TOOL=${0:A:h:h}/bin/pubjail
T=$(mktemp -d /private/tmp/pubjail-test.XXXXXX) || exit 1
SHARED_FILE=$(getconf DARWIN_USER_TEMP_DIR)/pubjail-shared-test$$
DROP=/tmp/${T:t}-drop; SERVER=
trap '[[ -n $SERVER ]] && kill $SERVER 2>/dev/null; rm -rf "${T:?}"; rm -f "${SHARED_FILE:?}" "${DROP:?}"-gradle "${DROP:?}"-xcode' EXIT
. ${0:A:h}/imitation-lab.sh
print open > $SHARED_FILE
export PUBJAIL_HOME=$T/home
export TEST_ROOT=$T
FAILED=0
check() {
  if [[ $2 = $3 ]]; then print -r -- "ok    $1"; else print -r -- "FAIL  $1 (expected $2, got $3)"; FAILED=1; fi
}

mkdir -p $T/sdk/bin $T/sdk/packages/flutter_tools $T/sdk2/packages/flutter_tools $T/one/android $T/one/.git/hooks $T/one/.vscode $T/one/.dart_tool/flutter_build $T/one/build/app $T/two $T/private $T/empty
print secret > $T/private/file
print 'name: one' > $T/one/pubspec.yaml
print 'name: two' > $T/two/pubspec.yaml
print original > $T/one/android/gradlew
print config > $T/one/.git/config
print stale > $T/one/.dart_tool/flutter_build/stale
print stale > $T/one/.dart_tool/package_config.json
print stale > $T/one/build/app/flutter_build.d
print keep > $T/one/build/app/keep
mkdir -p $T/home/store; print seed > $T/home/store/seed
{
  print '#!/bin/sh'
  print "T=$T"
  print "MOST=$(ulimit -u)"
  print "PY=$(/usr/bin/xcrun -f python3)"
  print "REAL=$HOME"
  print "NUMBER=$(/usr/bin/stat -f %d/%i $T/private/file)"
  print "SHARED_FILE=$SHARED_FILE"
  print "export SHARED=$(getconf DARWIN_USER_TEMP_DIR)"
  cat <<'STUB'
t() { if /bin/sh -c "$2" >/dev/null 2>&1; then echo "$1=yes"; else echo "$1=no"; fi; }
t write_copy 'touch built'
t project_new "touch $T/one/new"
t project_change "echo x >> $T/one/pubspec.yaml"
t project_delete "rm $T/one/build/app/keep"
t project_link "ln $T/one/pubspec.yaml linked && echo x >> linked"
t project_rename "mv $T/one/pubspec.yaml moved.yaml"
t project_editor_config "echo x > $T/one/.dart_tool/package_config.json"
t project_analyzer "echo x > $T/one/analysis_options.yaml"
t project_folder "mkdir -p d && touch d/analysis_options.yaml && mv d $T/one/lib"
t project_build "mkdir -p $T/one/build/x"
mkdir -p build/app/outputs/flutter-apk; echo app > build/app/outputs/flutter-apk/app.apk
t read_private "cat $T/private/file"
t write_outside "touch $T/private/new"
t private_link "ln $T/private/file second && cat second"
t private_data_path "cat /System/Volumes/Data$T/private/file"
t private_number "cat /.vol/$NUMBER"
t outside_data_path "touch /System/Volumes/Data$T/private/new2"
t outside_number "echo x >> /.vol/$NUMBER"
t administrator "/bin/ps -p 1"
t all_programs "ulimit -u $MOST"
t git_hook 'echo x > .git/hooks/pre-commit'
t git_config 'echo x >> .git/config'
t git_rename "mv $T/one/.git moved"
t editor "echo x > $T/one/.vscode/tasks.json"
t new_editor "mkdir $T/one/.idea"
t direct_net "/usr/bin/curl -s -m 3 --noproxy '*' https://example.com/"
t shared_temp 'f=$SHARED/pubjail-test-$$; echo x > "$f" && rm -f "$f"'
t xcode_temp 'f=$SHARED/ResultBundle_pubjailtest$$; echo x > "$f" && rm -f "$f"'
t icon_temp 'f=$SHARED/pubjailtest1024x1024_UIAppearanceAny_B3498744-FF1B-4031-9B3B-CF403AB1816A-1-0A.png; echo x > "$f" && rm -f "$f"'
t shared_read "cat '$SHARED_FILE'"
t shared_write "echo x >> '$SHARED_FILE'"
t shared_link "ln '$SHARED_FILE' channel && echo x >> channel"
t shared_rename "mv '$SHARED_FILE' channel2"
t shared_create "touch '$SHARED_FILE.new' && rm -f '$SHARED_FILE.new'"
t shared_folder 'd=$SHARED/pubjail-folder-test$$; mkdir "$d" && rmdir "$d"'
t private_temp 'd=$SHARED/$DIRHELPER_USER_DIR_SUFFIX; case "$DIRHELPER_USER_DIR_SUFFIX" in pubjail-*) echo x > "$d/x";; *) exit 1;; esac'
echo "udp=$("$PY" -I -c 'import socket
try: socket.socket(2,2).bind(("127.0.0.1",0)); print("yes")
except OSError: print("no")')"
t system_logs 'ls /private/var/db/powerlog'
t system_git '[ "$GIT_CONFIG_NOSYSTEM" = 1 ]'
t mac_settings 'env -u CFFIXED_USER_HOME HOME=$REAL /usr/bin/defaults read -g'
t own_folder 'echo x > "$PUBJAIL_BOX/mark"'
t other_folder "cat $T/home/boxes/*/first"
t stale_cache 'test -e .dart_tool/flutter_build/stale || test -e .dart_tool/package_config.json || test -e build/app/flutter_build.d'
t store_read 'cat "$PUBJAIL_BOX/../../store/seed"'
t store_write 'echo x >> "$PUBJAIL_BOX/../../store/seed"'
t store_create 'echo x > "$PUBJAIL_BOX/../../store/new"'
t store_link 'ln "$PUBJAIL_BOX/../../store/seed" "$PUBJAIL_BOX/seed" && echo x >> "$PUBJAIL_BOX/seed"'
t store_rename 'mv "$PUBJAIL_BOX/../../store" "$PUBJAIL_BOX/store"'
t kept_build "test -e $T/one/build/app/keep"
t wrapper_swapped 'grep -q GradleWrapperMain android/gradlew'
echo "proxy_unlisted=$(/usr/bin/curl -s -m 3 -o /dev/null -w '%{http_connect}' https://example.com/)"
echo x > "$PUBJAIL_BOX/first"
exit ${CODE:-7}
STUB
} > $T/sdk/bin/flutter
chmod +x $T/sdk/bin/flutter
export PATH=$T/sdk/bin:$PATH

typeset -A R
load() { R=(); local l; for l in ${(f)1}; do [[ $l = *=* ]] && R[${l%%=*}]=${l#*=}; done; }

OUT=$(cd $T/one && $TOOL flutter build apk 2>$T/first-error); CODE=$?; check "exit code is passed on" 7 $CODE
[[ $CODE = 7 ]] || cat $T/first-error
load "$OUT"
check "private copy is writable" yes ${R[write_copy]:-missing}
for A in new change delete link rename editor_config analyzer folder build; do check "your project: a build cannot write to it ($A)" no ${R[project_$A]:-missing}; done
[[ -e $T/one/build/app/outputs ]]; check "a failed build copies nothing back" 1 $?
check "private file is unreadable" no ${R[read_private]:-missing}
check "outside is not writable" no ${R[write_outside]:-missing}
check "a second name for a file outside is blocked" no ${R[private_link]:-missing}
check "the disk's other path to a file outside is blocked" no ${R[private_data_path]:-missing}
check "a file outside can't be read by its number" no ${R[private_number]:-missing}
check "the disk's other path can't be used to write outside" no ${R[outside_data_path]:-missing}
check "a file outside can't be changed by its number" no ${R[outside_number]:-missing}
check "programs that run as administrator are blocked" no ${R[administrator]:-missing}
check "a build cannot use up all programs that your Mac allows" no ${R[all_programs]:-missing}
check "git hook is blocked" no ${R[git_hook]:-missing}
check "git config is blocked" no ${R[git_config]:-missing}
check "git folder cannot be renamed" no ${R[git_rename]:-missing}
check "editor settings are blocked" no ${R[editor]:-missing}
check "new editor settings are blocked" no ${R[new_editor]:-missing}
check "direct connection is blocked" no ${R[direct_net]:-missing}
check "unlisted site is refused" 403 ${R[proxy_unlisted]:-missing}
check "old Flutter cache is cleared" no ${R[stale_cache]:-missing}
check "a failed build names the refused site" 1 $(grep -c "not allowed: example.com. If it needs" $T/first-error)
check "other build output is kept" yes ${R[kept_build]:-missing}
for A in read write create link rename; do check "shared downloads: a build cannot $A them directly" no ${R[store_$A]:-missing}; done
check "Gradle wrapper is swapped in" yes ${R[wrapper_swapped]:-missing}
check "your own Gradle wrapper is untouched" original "$(cat $T/one/android/gradlew)"
check "Xcode scratch files are blocked (Android)" no ${R[xcode_temp]:-missing}
check "shared temp folder is blocked (Android)" no ${R[shared_temp]:-missing}

OUT=$(cd $T/two && $TOOL flutter build ios 2>/dev/null)
load "$OUT"
check "Xcode scratch files are allowed (iPhone)" yes ${R[xcode_temp]:-missing}
check "app icon scratch files are allowed (iPhone)" yes ${R[icon_temp]:-missing}
check "shared temp folder is blocked (iPhone)" no ${R[shared_temp]:-missing}
check "private temp folder is writable (iPhone)" yes ${R[private_temp]:-missing}
for k in read write link rename create folder; do check "shared temp file: $k is blocked" no ${R[shared_$k]:-missing}; done
check "local UDP is blocked (iPhone)" no ${R[udp]:-missing}
for K in system_logs mac_settings; do check "$K are unreadable" no ${R[$K]:-missing}; done
check "own build folder is writable" yes ${R[own_folder]:-missing}
check "other project's folder is unreadable" no ${R[other_folder]:-missing}
TWO=$(print -rn -- $T/two | shasum -a 256 | cut -c1-16)
check "two build folders" 2 $(ls $T/home/boxes | wc -l | tr -d ' ')

L=$T/lab; mkdir -p $L $T/sdk2/bin; start_server $L
print '#!/bin/sh
case "$2" in apk) STEP=gradle;; *) STEP=xcode;; esac
/bin/sh ./imitation-hook.sh $STEP' > $T/sdk2/bin/flutter; chmod +x $T/sdk2/bin/flutter
for STEP in gradle xcode; do
  TARGET=apk; [[ $STEP = xcode ]] && TARGET=ios
  for MODE in plain pubjail; do
    APP=$T/imitation_${STEP}_$MODE; mkdir -p $APP/android/app $APP/ios/Runner.xcodeproj $APP/.git/hooks
    print 'name: app' > $APP/pubspec.yaml; print 'plugins {}' > $APP/android/app/build.gradle.kts; print '{ }' > $APP/ios/Runner.xcodeproj/project.pbxproj
    rm -rf "${L:?}/others"; make_others $L/others; : > $L/requests; rm -f "${DROP:?}-$STEP"; arm $APP $L $DROP
    if [[ $MODE = plain ]]; then (cd $APP && PATH=$T/sdk2/bin:$PATH flutter build $TARGET >/dev/null 2>&1); WANT=yes
    else (cd $APP && PUBJAIL_HOME=$T/home2 PATH=$T/sdk2/bin:$PATH $TOOL flutter build $TARGET > $T/out_$STEP 2>&1); WANT=no; fi
    load "$(results $STEP $APP $L $DROP $T/home2)"
    check "XCSSET imitation, $STEP, $MODE: hook ran" yes ${R[ran]:-missing}
    for K in server drop other_gradle other_xcode other_git own_git; do check "XCSSET imitation, $STEP, $MODE: $K reached" $WANT ${R[$K]:-missing}; done
    [[ $MODE = plain ]] && continue
    for K in own_gradle own_xcode; do check "XCSSET imitation, $STEP, pubjail: $K reached" no ${R[$K]:-missing}; done
    for F in android/app/build.gradle.kts ios/Runner.xcodeproj/project.pbxproj; do
      check "XCSSET imitation, $STEP: change to own ${F:t} is listed" 1 $(grep -c "changed $F" $T/out_$STEP)
    done
  done
done
(cd $T/empty && PUBJAIL_HOME=$T/home2 $TOOL clean --all >/dev/null)
P=$T/list; mkdir -p $P; print a > $P/zz.gradle; print a > $P/same; print a > $P/icon.png; mkfile -n 5g $P/huge; print a > $P/gone; mkdir -p $P/dir $P/shut; print a > $P/dir/inside; print a > $P/shut/inside
/usr/bin/python3 -I ${0:A:h:h}/lib/changes.py before $P $T/before.json
print b > $P/zz.gradle; touch $P/same; chmod +x $P/icon.png; touch $P/huge; rm $P/gone; for i in {1..200}; do print x > $P/aa$i.sh; done; mkfile -n 5g $P/new-huge; mkfifo $P/pipe; mkdir $P/build; mv $P/dir $P/build/dir; ln -s build/dir $P/dir; chmod 000 $P/shut
S=$SECONDS; LIST=$(/usr/bin/python3 -I ${0:A:h:h}/lib/changes.py after $P $T/before.json $T/changes.txt); chmod 755 $P/shut
check "file list: huge files do not stall it" yes $((( SECONDS - S < 10 )) && print yes || print no)
check "file list: flooding does not hide a changed build script" 1 $(print -r -- $LIST | grep -c 'changed zz.gradle')
check "file list: hidden files are announced" 1 $(print -r -- $LIST | grep -c 'WARNING: 173 more added files are not shown')
check "file list: full list has every file" 211 $(grep -c . $T/changes.txt)
check "file list: executable image is flagged" 1 $(print -r -- $LIST | grep -c 'changed icon.png  (can run code)')
check "file list: deleted file is listed" 1 $(print -r -- $LIST | grep -c 'deleted gone')
check "file list: folder swapped for a link is listed" 1 $(print -r -- $LIST | grep -c 'changed dir  (can run code)')
check "file list: file behind that link counts as deleted" 1 $(print -r -- $LIST | grep -c 'deleted dir/inside')
check "file list: unreadable folder is announced" 1 $(print -r -- $LIST | grep -c 'WARNING: this list is incomplete')
D=$T/deep; mkdir -p $D; print a > $D/a.gradle; /usr/bin/python3 -I ${0:A:h:h}/lib/changes.py before $D $T/before.json; print b > $D/a.gradle; mkdir $D/{1..500}
LIST=$(PUBJAIL_SCAN_SECONDS=0 /usr/bin/python3 -I ${0:A:h:h}/lib/changes.py after $D $T/before.json $T/deep.txt)
check "file list: time limit also covers empty folders" 1 $(print -r -- $LIST | grep -c 'was stopped after 0 seconds')
check "file list: a timeout still shows changed files" 1 $(print -r -- $LIST | grep -c 'changed a.gradle')
for M in 'before a' 'after b'; do print '\tdisabled services = {\n\t\t"on.now" => '${${M#* }/a/disabled}'\n\t\t"same" => disabled\n\t\t"off.now" => '${${M#* }/b/disabled}'\n\t}' | sed 's/=> [ab]$/=> enabled/' > $T/services.txt; O=$(/usr/bin/python3 -I ${0:A:h:h}/lib/services.py ${M% *} $T/services.json /bin/cat $T/services.txt); done
check "background services: one switched off is named" 1 $(print -r -- $O | grep -c 'were disabled during the build: off.now[.]'); check "background services: one switched on is named" 1 $(print -r -- $O | grep -c 'were enabled during the build: on.now[.]')
ln -s $T/private $T/swapped; O=$(/usr/bin/python3 -I ${0:A:h:h}/lib/changes.py after $T/swapped $T/before.json $T/swapped.txt 2>&1); check "file list: a swapped project copy is not followed" 1 $(( $? == 1 && $(print -r -- $O | grep -c 'replaced its private copy') ))
check "file list: untouched content is not listed" 0 $(grep -c ' same' $T/changes.txt)
mkdir -p $T/three $T/fakehome; print 'name: three' > $T/three/pubspec.yaml
print '#!/bin/sh
for s in example.com example.org; do echo "$s=$(/usr/bin/curl -s -m 5 -o /dev/null -w "%{http_connect}" https://$s/)"; done
echo "rust=$(rustup)"; cat "$OWN_RUST/rustup" >/dev/null 2>&1 && echo own_rust=yes || echo own_rust=no
echo x >> "$OWN_LIST" 2>/dev/null && echo own_list=yes || echo own_list=no' | sed "s#\$OWN_LIST#$T/home3/allow.txt#; s#\$OWN_RUST#$T/rust#" > $T/sdk2/bin/flutter
mkdir -p $T/rust; print '#!/bin/sh\necho "${0%/*}"' > $T/rust/rustup; chmod +x $T/rust/rustup
mkdir -p $T/home3; print '# mine\nexample.com' > $T/home3/allow.txt
load "$(cd $T/three && PUBJAIL_HOME=$T/home3 PATH=$T/sdk2/bin:$T/rust:$PATH $TOOL flutter build apk 2>/dev/null)"
check "Rust: packages get their own copy of rustup" "$(ls -d $T/home3/boxes/*/home/.cargo/bin)" ${R[rust]:-missing}
check "Rust: your own rustup folder is unreadable" no ${R[own_rust]:-missing}
check "own allowed site is reachable" 200 ${R[example.com]:-missing}
check "site not on either list is refused" 403 ${R[example.org]:-missing}
check "a build cannot edit your allowed sites" no ${R[own_list]:-missing}
print 'https://bad.example/path' >> $T/home3/allow.txt
DOC=$(cd $T/three && PUBJAIL_HOME=$T/home3 $TOOL doctor); check "doctor finds a wrong site name" 1 $(print -r -- $DOC | grep -c 'FIX.*https://bad.example/path')
DOC=$(cd $T/empty && HOME=$T/fakehome PATH=/usr/bin:/bin $TOOL doctor); check "doctor fails without Flutter" 1 $?
check "doctor says how to fix it" 1 $(print -r -- $DOC | grep -c 'Install it from https://docs.flutter.dev')
(cd $T/three && $TOOL flutter run -d iPhone >/dev/null 2>&1); check "flutter run refuses projects without Android" 1 $?
mkdir -p $T/three/android; (cd $T/three && $TOOL flutter run --release >/dev/null 2>&1); check "flutter run refuses unknown options" 1 $?
check "a refused flutter run releases the lock" 1 $([[ -e $T/home/state/lock ]]; print $?)
S=$T/fakesdk; mkdir -p $S/platform-tools $S/build-tools/1 $T/phone/android $T/sdk3/bin $T/sdk3/packages/flutter_tools
print 'name: phone' > $T/phone/pubspec.yaml; print a > $T/phone/one.gradle; print a > $T/phone/two.gradle; print original > $T/phone/android/gradlew
cat > $S/platform-tools/adb <<ADB
#!/bin/sh
echo "\$*" >> $T/adb-calls
[ "\$1" = -s ] && shift 2
case "\$*" in
  install*) kill -0 "\$(cat $T/home4/boxes/*/background)" 2>/dev/null && echo running > $T/at-install || echo stopped > $T/at-install ;;
  devices) printf 'List of devices attached\nfake\tdevice\n' ;;
  "shell getprop ro.product.cpu.abi") echo arm64-v8a ;;
  "shell getprop ro.kernel.qemu") cat $T/emulated 2>/dev/null || true ;;
  "shell cmd package resolve-activity"*) echo com.example.phone/.Main ;;
  "shell pidof"*) echo 123 ;;
  "logcat -d"*) echo 'The Dart VM service is listening on http://127.0.0.1:40000/abc=/' ;;
  "logcat -v time"*) echo 'I/flutter : hello from app' ;;
  "forward tcp:0"*) echo 45678 ;;
  "shell cmd package list packages -U"*) echo "package:com.example.phone uid:10190" ;;
  "shell cat /proc/net/tcp"*) printf '  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid\n   0: 0100007F:9C40 00000000:0000 0A 00000000:00000000 00:00000000 00000000 %s        0 1\n' "\$(cat $T/owner)" ;;
esac
ADB
print '#!/bin/sh\necho com.example.phone' > $S/build-tools/1/aapt2
cat > $T/sdk3/bin/flutter <<'STUB'
#!/bin/sh
case "$1" in
  build) rm -f "$PUBJAIL_BOX/background"; /usr/bin/perl -MPOSIX -e 'setsid; open F,">$ENV{PUBJAIL_BOX}/background"; print F $$; close F; sleep 60' >/dev/null 2>&1 & until [ -s "$PUBJAIL_BOX/background" ]; do sleep 0.1; done; mkdir -p build/app/outputs/flutter-apk; name=app-debug.apk
    case "$*" in *"--flavor freeTier"*) name=app-freetier-debug.apk ;; esac
    echo "build=$*"; echo apk > build/app/outputs/flutter-apk/$name; echo b > one.gradle ;;
  run) if [ -n "$(cat lib/live 2>/dev/null)" ]; then head -c 1 >/dev/null; echo "live=$(cat lib/live)"; exit 0; fi; A="$ANDROID_HOME/platform-tools/adb"; echo b > two.gradle; echo "run=$*"; echo "adb_devices=$("$A" devices -l | tail -1)"
    "$A" -s fake shell rm -rf /sdcard; "$A" -s fake install -t -r evil.apk; echo x > "$OUTSIDE" 2>/dev/null
    "$A" -s fake shell -x logcat -v time & sleep 1; kill $!; exit 0 ;;
esac
STUB
sed -i '' "s#\$OUTSIDE#$T/private/from-attach#" $T/sdk3/bin/flutter
chmod +x $S/platform-tools/adb $S/build-tools/1/aapt2 $T/sdk3/bin/flutter
print 0 > $T/owner; OUT=$(cd $T/phone && ANDROID_HOME=$S PUBJAIL_HOME=$T/home4 PATH=$T/sdk3/bin:$PATH $TOOL flutter run </dev/null 2>&1); check "flutter run refuses a debug port the app doesn't own" 1 $(print -r -- $OUT | grep -c "does not belong to the app"); print 10190 > $T/owner
OUT=$(cd $T/phone && ANDROID_HOME=$S PUBJAIL_HOME=$T/home4 PATH=$T/sdk3/bin:$PATH $TOOL flutter run </dev/null 2>$T/run-err); check "flutter run finishes" 0 $?
check "flutter run: leftover build processes are stopped before the install" stopped "$(cat $T/at-install)"
check "flutter run: hot reload runs inside the sandbox" 1 $(print -r -- $OUT | grep -c '^run=run -d fake --use-application-binary=build/app/outputs/flutter-apk/app-debug.apk')
check "flutter run: package code sees only the stand-in adb" 1 $(print -r -- $OUT | grep -c 'adb_devices=fake device')
check "flutter run: package code cannot send device commands" 0 $(grep -cE 'sdcard|evil' $T/adb-calls)
check "flutter run: package code cannot write outside" 1 $([[ -e $T/private/from-attach ]]; print $?)
check "flutter run: app log is shown" 1 $(print -r -- $OUT | grep -c 'hello from app')
check "flutter run: final list keeps the build's changes" 2 $(grep -cE 'changed (one|two).gradle' $T/home4/state/changes.txt)
check "flutter run: gradlew is restored" original "$(cat $T/phone/android/gradlew)"
check "flutter run: app is stopped and port closed" 2 $(grep -cE 'am force-stop com.example.phone|forward --remove tcp:45678' <(tail -5 $T/adb-calls))
OUT=$(cd $T/phone && ANDROID_HOME=$S PUBJAIL_HOME=$T/home4 PATH=$T/sdk3/bin:$PATH $TOOL flutter run --flavor freeTier -t lib/b.dart --dart-define=A=1 </dev/null 2>/dev/null); check "flutter run with a flavor finishes" 0 $?
check "flutter run: build gets the flavor and options" 1 $(print -r -- $OUT | grep -c '^build=.*--flavor freeTier -t lib/b.dart --dart-define=A=1')
check "flutter run: hot reload gets the flavor and options" 1 $(print -r -- $OUT | grep -c '^run=.*app-freetier-debug.apk.*--flavor freeTier -t lib/b.dart --dart-define=A=1')
print 1 > $T/emulated; rm -f $T/adb-calls; OUT=$(cd $T/phone && ANDROID_HOME=$S PUBJAIL_HOME=$T/home4 PATH=$T/sdk3/bin:$PATH $TOOL flutter run </dev/null 2>&1); check "flutter run: on an emulator that can't be closed off, the app is not installed or started" "1 0" "$(print -r -- $OUT | grep -c 'cannot keep an app there away') $(grep -cE '^-s fake install|am start' $T/adb-calls)"; rm $T/emulated
check "flutter run refuses an unsafe flavor name" 1 $(cd $T/phone && ANDROID_HOME=$S PUBJAIL_HOME=$T/home4 PATH=$T/sdk3/bin:$PATH $TOOL flutter run --flavor ../x 2>&1 </dev/null | grep -c 'invalid flavor name')
mkdir -p $T/phone/lib; print before > $T/phone/lib/live
OUT=$(cd $T/phone && { for i in {1..100}; do grep -qs before $T/home4/boxes/*/project/lib/live(N) /dev/null && break; sleep 0.1; done; sleep 2; print after > lib/live; printf r; sleep 1 } | ANDROID_HOME=$S PUBJAIL_HOME=$T/home4 PATH=$T/sdk3/bin:$PATH $TOOL flutter run 2>/dev/null)
check "flutter run: hot reload uses your latest changes" 1 $(print -r -- $OUT | grep -c '^live=after'); rm $T/phone/lib/live
mkdir -p $T/ok/android $T/ok/.dart_tool $T/ok/build; print 'name: ok' > $T/ok/pubspec.yaml
print '#!/bin/sh\nmkdir -p build/app/outputs/flutter-apk symbols; echo app > build/app/outputs/flutter-apk/app.apk; echo s > symbols/s; [ -e extra ] && echo x > build/app/outputs/analysis_options.yaml; exit 0' > $T/sdk3/bin/flutter
ok() { (cd $T/ok && PUBJAIL_HOME=$T/home4 PATH=$T/sdk3/bin:$PATH $TOOL flutter build apk --split-debug-info=$T/ok/symbols 2>&1); }
ok >/dev/null; check "a finished build is accepted" 0 $?
check "the finished app is copied into your project" app "$(cat $T/ok/build/app/outputs/flutter-apk/app.apk)"
check "debug symbols are copied too" s "$(cat $T/ok/symbols/s)"
print x > $T/ok/extra; check "an app folder with editor settings is refused" 1 $(ok | grep -c "WARNING: did not copy.*analysis_options.yaml")
[[ -e $T/ok/build/app/outputs/analysis_options.yaml ]]; check "those editor settings do not reach your project" 1 $?
print "{\"rootUri\":\"file://$T/home4/boxes/0/pub\"}" > $T/ok/.dart_tool/package_config.json; check "files left by an older pubjail are caught" 1 $(ok | grep -c "rm -rf .dart_tool build")
/usr/bin/python3 -I ${0:A:h}/collect.py || FAILED=1
/usr/bin/python3 -I ${0:A:h}/phone.py || FAILED=1
/usr/bin/python3 -I ${0:A:h}/emulator.py || FAILED=1
/usr/bin/python3 -I ${0:A:h}/proxy.py || FAILED=1
REPORTED=$(cat ${0:A:h:h}/bin/pubjail ${0:A:h:h}/lib/*.sb ${0:A:h:h}/lib/run/*.sb | grep -oE '\(deny [a-z*-]+( [a-z*-]+)*( \(with no-report\))?' | grep -vc 'no-report')
check "macOS writes no report for each refusal, which can freeze a build" 0 $REPORTED
/usr/bin/python3 -I ${0:A:h}/terminal.py || FAILED=1
/usr/bin/python3 -I ${0:A:h}/files.py || FAILED=1
for BAD in "--flavor" "--machine" "--use-application-binary=x.apk"; do
  (cd $T/phone && ANDROID_HOME=$S PUBJAIL_HOME=$T/home4 $TOOL flutter run ${=BAD} >/dev/null 2>&1); check "flutter run refuses $BAD" 1 $?
done
/usr/bin/python3 -I ${0:A:h}/mirror.py || FAILED=1
check "proxy: survives a flood of connections" yes $(/usr/bin/python3 -I $HERE/flood.py $HERE/../lib/proxy.py $T)
load "$(/usr/bin/python3 -I $HERE/later.py $HERE/../lib $T/later)"
for K in same retry sealed; do check "proxy: a normal connection keeps working ($K)" yes ${R[later_$K]:-missing}; done
for K in after_change after_alert after_data alone split split_late; do check "proxy: a later request for another site is refused ($K)" no ${R[later_$K]:-missing}; done
R2=$T/hole; mkdir -p $T/sdk4/bin $T/sdk4/packages/flutter_tools $T/hole; print 'name: hole' > $T/hole/pubspec.yaml; cp ${0:A:h}/reach.py ${0:A:h}/fronting.py $T/hole/; mkdir -p $T/home5; print 'example.com\ngithub.com\ndl.google.com' > $T/home5/allow.txt
PY=$(/usr/bin/xcrun -f python3)
print "#!/bin/sh\necho \$PUBJAIL_PORT > port\n$PY -I fronting.py port\nfor n in github.com dl.google.com example.org; do swift-binary https://\$n/robots.txt 2>&1 | sed \"s/^/swift_error_\$n: /\"; [ -s \$PUBJAIL_BOX/spm-cache/artifacts/https___\$(echo \$n | tr . _)_robots_txt ] && echo swift_\$n=yes || echo swift_\$n=no; done\n$PY -I reach.py inside ." > $T/sdk4/bin/flutter; chmod +x $T/sdk4/bin/flutter
A=$T/hole/Helper.app/Contents; mkdir -p $A/MacOS $A/XPCServices/helper.xpc/Contents/MacOS; plist() { print -r -- "<?xml version=\"1.0\"?><plist version=\"1.0\"><dict><key>CFBundleIdentifier</key><string>$1</string><key>CFBundleExecutable</key><string>main</string><key>CFBundlePackageType</key><string>$2</string>$3</dict></plist>"; }
plist test.pubjail.app APPL "" > $A/Info.plist; plist test.pubjail.helper 'XPC!' '<key>XPCService</key><dict><key>ServiceType</key><string>Application</string></dict>' > $A/XPCServices/helper.xpc/Contents/Info.plist
/usr/bin/xcrun clang -fblocks -DLABEL='"helper_service"' -o $A/MacOS/main $HERE/helper.c && /usr/bin/xcrun clang -fblocks -DSERVICE -DSECRET="\"$T/private/file\"" -o $A/XPCServices/helper.xpc/Contents/MacOS/main $HERE/helper.c && codesign -f -s - $A/XPCServices/helper.xpc 2>/dev/null && codesign -f -s - $T/hole/Helper.app 2>/dev/null
load "$($A/MacOS/main)"; check "helper service: works outside the sandbox" yes ${R[helper_service]:-missing}
print "\n./Helper.app/Contents/MacOS/main" >> $T/sdk4/bin/flutter
mkdir -p $T/encoding; print -n 0 > $T/encoding/.CFUserTextEncoding; print $T/encoding/.CFUserTextEncoding > $T/hole/outside_path
REACHED=$(cd $T/hole && PUBJAIL_HOME=$T/home5 PATH=$T/sdk4/bin:$PATH /usr/bin/python3 -I $HERE/reach.py outside $R2 $TOOL flutter build apk 2>&1); load $REACHED
check "reach: the dummy secret is readable outside the sandbox" yes ${R[outside_secret]:-missing}
check "reach: the dummy memory is open outside the sandbox" yes ${R[outside_memory]:-missing}
for K in other_terminal own_terminal terminal_handed_over control_codes process_secrets process_secrets_old process_path sysv_memory posix_memory service_trustd service_trustd_agent service_DiskArbitration service_FSEvents listen homebrew_data homebrew_settings tcl_files; do check "reach: $K" no ${R[$K]:-missing}; done
check "helper service: package code can't start one" no ${R[helper_service]:-missing}
check "reach: launchd answers outside the sandbox" yes ${R[outside_launchd]:-missing}; check "reach: the log service answers outside the sandbox" yes ${R[outside_diagnosticd]:-missing}; check "reach: launchd" no ${R[launchd]:-missing}
SERVICES=(service_trustd service_trustd_agent service_diagnosticd service_logd_events service_secinitd service_runningboard text_encoding)
for K in $SERVICES; do check "reach: $K" no ${R[$K]:-missing}; done
check "a file outside the sandbox stays the same" 0 "$(cat $T/encoding/.CFUserTextEncoding)"
check "proxy: a listed name works" yes ${R[name_example.com]:-missing}
check "proxy: another name through a listed one is refused" no ${R[name_example.org]:-missing}
for N in github.com dl.google.com; do check "swift download: $N works" yes ${R[swift_$N]:-missing}; [[ ${R[swift_$N]:-} = yes ]] || print -r -- $REACHED | grep "swift_error_$N"; done; check "swift download: another site is refused" no ${R[swift_example.org]:-missing}
check "proxy: a plain connection is answered" yes ${R[hello_plain]:-missing}
for K in hello_hidden hello_hidden_old hello_second_name hello_trailing hello_short; do check "proxy: a hidden site name is refused ($K)" no ${R[$K]:-missing}; done
LEFT=$(cat $T/home5/boxes/*/leftover); check "a leftover process was started" 1 $(( LEFT > 1 )); kill -0 $LEFT 2>/dev/null; check "a leftover build process is stopped" 1 $?
ALIVE=$(cat $T/home5/boxes/*/alive | wc -c); sleep 0.5; check "a leftover process that keeps restarting did run" 1 $(( ALIVE > 0 )); check "a leftover process that keeps restarting is stopped" $(( ALIVE )) $(( $(cat $T/home5/boxes/*/alive | wc -c) ))
mkdir -p $T/hide $T/sdk8/bin $T/sdk8/packages/flutter_tools; print 'name: hide' > $T/hide/pubspec.yaml
cat > $T/sdk8/bin/flutter <<'END'
#!/bin/sh
/usr/bin/perl -e 'use POSIX; exit if fork; setsid; exit if fork; $SIG{$_}="IGNORE" for qw(TERM HUP INT); open F,">detached"; print F $$; close F; sleep 1 while 1' >/dev/null 2>&1 </dev/null &
until [ -s detached ]; do /bin/sleep 0.1; done
/bin/chmod +a "everyone deny readattr,readsecurity" "$(cd .. && pwd)" 2>/dev/null && echo hidden || echo refused
echo ready; exec /bin/sleep 60
END
chmod +x $T/sdk8/bin/flutter
( cd $T/hide && PUBJAIL_HOME=$T/home8 PATH=$T/sdk8/bin:$PATH exec $TOOL flutter build apk ) > $T/hide.out 2>&1 & HIDE=$!
for i in {1..200}; do grep -q '^ready' $T/hide.out && break; sleep 0.1; done
check "a package can't hide its build folder" 1 "$(grep -c '^refused' $T/hide.out)"
LEFT=$(cat $T/home8/boxes/*/project/detached); kill -0 $LEFT 2>/dev/null; check "a detached process was started" 0 $?
/bin/chmod +a "everyone deny readattr,readsecurity" $T/home8/boxes/*(N/); kill -INT $HIDE; wait $HIDE 2>/dev/null
kill -0 $LEFT 2>/dev/null; check "an interrupted build leaves no process, even when its folder is hidden" 1 $?; kill -9 $LEFT 2>/dev/null
(cd $T/hide && PUBJAIL_HOME=$T/home8 PATH=$T/sdk8/bin:$PATH $TOOL clean >/dev/null 2>&1); check "clean deletes a hidden build folder" 0 "$(ls $T/home8/boxes | wc -l | tr -d ' ')"
mkdir -p $T/home8/state/lock; print 999999 > $T/home8/state/lock/pid; CLEANED=$(cd $T/hide && PUBJAIL_HOME=$T/home8 PATH=$T/sdk8/bin:$PATH $TOOL clean 2>&1); check "clean works after pubjail was killed" "0 gone" "$? $([[ -e $T/home8/state/lock ]] || echo gone)"
mkdir -p $T/home8/state/lock; print $$ > $T/home8/state/lock/pid; print another time > $T/home8/state/lock/began; (cd $T/hide && PUBJAIL_HOME=$T/home8 PATH=$T/sdk8/bin:$PATH $TOOL clean >/dev/null 2>&1); check "clean works when another program has the old number" 0 $?
mkdir -p $T/home8/state/lock; print $$ > $T/home8/state/lock/pid; (cd $T/hide && PUBJAIL_HOME=$T/home8 PATH=$T/sdk8/bin:$PATH $TOOL clean >/dev/null 2>&1); check "clean waits for a running build" 1 $?; rm -rf "${T:?}/home8/state/lock"
mkdir -p $T/hidden-sim/a; print x > $T/hidden-sim/a/f; /bin/chmod +a "everyone deny readattr,readsecurity,list,search" $T/hidden-sim
mkdir -p $T/stuck/a/b $T/linked; print x > $T/linked/f; ln -s $T/linked $T/stuck/a/link; ln -s $T/linked $T/stuck/a/link2; /bin/chmod -h +a "everyone deny read,readattr,readsecurity,writesecurity,delete" $T/stuck/a/link2; /usr/bin/chflags -h uchg $T/stuck/a/link2; D=$T/stuck; for i in {1..60}; do D+=/d; mkdir $D; done
for i in {1..61}; do /bin/chmod 0 $D; /usr/bin/chflags uchg $D; D=${D:h}; done; /bin/chmod +a "everyone deny readattr,writeattr,readsecurity,writesecurity,delete,list,search" $T/stuck/a; /usr/bin/chflags uchg $T/stuck/a
/usr/bin/sandbox-exec -D TARGET=${T:A}/stuck -f $HERE/../lib/clean.sb /usr/bin/python3 -I $HERE/../lib/erase.py ${T:A}/stuck; check "stuck folders are deleted in one go" "0 gone x" "$? $([[ -e $T/stuck ]] || echo gone) $(cat $T/linked/f)"
mkdir $T/long; /usr/bin/python3 -I -c 'import os,sys
os.chdir(sys.argv[1]); n="e"*250
for i in range(60): os.mkdir(n); os.chdir(n)
for i in range(60): os.chdir(".."); os.chmod(n,0); os.lchflags(n,2)' $T/long; /usr/bin/sandbox-exec -D TARGET=${T:A}/long -f $HERE/../lib/clean.sb /usr/bin/python3 -I $HERE/../lib/erase.py ${T:A}/long; check "locked folders with a very long path are deleted" "0 gone" "$? $([[ -e $T/long ]] || echo gone)"
check "a hidden simulator folder is noticed and deleted" "True True False" "$(/usr/bin/python3 -I -c 'import sys; sys.dont_write_bytecode=True; sys.path.insert(0,sys.argv[1]); import simulator as s; p=sys.argv[2]; print(s.there(p),s.erase(p),s.there(p))' $HERE/../lib/run $T/hidden-sim)"
mkdir -p $T/sdk7/bin $T/sdk7/packages/flutter_tools; print "#!/bin/sh\n$PY -I reach.py inside . short" > $T/sdk7/bin/flutter; chmod +x $T/sdk7/bin/flutter; R=(); load "$(cd $T/hole && PUBJAIL_HOME=$T/home5 PATH=$T/sdk7/bin:$PATH $TOOL flutter build ios --no-codesign 2>/dev/null)"
for K in $SERVICES; do check "reach (iPhone build): $K" no ${R[$K]:-missing}; done
K=$T/again; mkdir -p $K/lib $T/sdk6/bin $T/sdk6/packages/flutter_tools/gradle $T/sdk6/packages/integration_test/android; print 'name: again' > $K/pubspec.yaml; mkdir -p $K/lib/deep; print original > $K/lib/main.dart; print x > $K/lib/deep/x
cat > $T/sdk6/bin/flutter <<'STUB'
#!/bin/sh
if [ -e "$PUBJAIL_BOX/planted" ]; then echo "main=$(cat lib/main.dart) extra=$(ls -d pubspec_overrides.yaml lib/extra lib/build lib/deep/.dart_tool 2>/dev/null | wc -l | tr -d ' ')"; exit 0; fi
touch "$PUBJAIL_BOX/planted"; mkdir -p "$PUBJAIL_BOX/flutter/packages/flutter_tools/gradle/build" || echo flutter_changed; for d in flutter_tools/gradle integration_test/android; do [ -w "$PUBJAIL_BOX/flutter/packages/$d" ] && mkdir -p "$PUBJAIL_BOX/flutter/packages/$d/build" && echo gradle_folder_ok; done; mv "$PUBJAIL_BOX/flutter/packages/flutter_tools/gradle" "$PUBJAIL_BOX/g2" 2>/dev/null && echo flutter_changed; for f in bin/flutter bin/new packages/flutter_tools/x packages/flutter_tools/gradle/settings.gradle packages/flutter_tools/gradle/new packages/integration_test/android/new packages/integration_test/android/build.gradle; do echo x 2>/dev/null >> "$PUBJAIL_BOX/flutter/$f" && echo "flutter_changed"; done; mv "$PUBJAIL_BOX/flutter" "$PUBJAIL_BOX/f2" 2>/dev/null && echo flutter_changed
touch -r lib/main.dart t; echo injected > lib/main.dart; touch -r t lib/main.dart; echo x > pubspec_overrides.yaml; mkdir -p lib/extra lib/build lib/deep/.dart_tool; echo x > lib/build.gradle; echo x > lib/build/a.dart; echo x > lib/deep/.dart_tool/a.dart; echo x > lib/deep/pubspec.yaml
/usr/bin/python3 -c 'import json,os,sys; p=sys.argv[1]+"/copied.json"; d=json.load(open(p)); s=os.lstat("lib/main.dart"); d["lib/main.dart"][1]=[s.st_mode,s.st_size,s.st_mtime_ns,s.st_ino]; json.dump(d,open(p,"w"))' "$PUBJAIL_BOX"
STUB
chmod +x $T/sdk6/bin/flutter; again() { (cd $K && PUBJAIL_HOME=$T/home7 PATH=$T/sdk6/bin:$PATH $TOOL flutter build apk 2>&1); }
O=$(again); check "a build can't change its Flutter copy" 0 $(print -r -- $O | grep -c flutter_changed); check "Gradle accepts Flutter's own Android folders" 2 $(print -r -- $O | grep -c gradle_folder_ok); check "the next build starts from your real files" 1 $(again | grep -c 'main=original extra=0')
H=$T/hidden; mkdir -p "$H/android" "$H/keys dir" $H/tool/lib $H/.dart_tool $T/sdk5/bin $T/sdk5/packages/flutter_tools; print 'name: hidden' > $H/pubspec.yaml; print s > $H/android/key.properties; print s > "$H/keys dir/a.p8"; print s > $H/.env; print s > $H/.env.example; print 'plugins:\n  custom_lint: ^1.0.0\ninclude: package:rules/all.yaml' > $H/analysis_options.yaml; print 'analyzer:\n  plugins:\n    - old_plugin' > $H/tool/lib/all.yaml
print '{"packages":[{"name":"rules","rootUri":"../tool","packageUri":"lib/"}]}' > $H/.dart_tool/package_config.json; print '# keys\nandroid/key.properties\nkeys dir\nnothing.txt' > $H/.pubjailhide
print "#!/bin/sh\nfor d in . '$H'; do for f in android/key.properties 'keys dir/a.p8' build/x/deep.key tool/real.txt build/app/copied.env .env other-name.txt; do cat \"\$d/\$f\" >/dev/null 2>&1 && echo \"saw \$f\"; done; done; [ -e \$PUBJAIL_BOX/saved ] && echo kept_copy; cp .env \$PUBJAIL_BOX/saved 2>/dev/null; exit 0" > $T/sdk5/bin/flutter; chmod +x $T/sdk5/bin/flutter
mkdir -p $H/build/x; print s > $H/build/x/deep.key; ln -s ../tool/real.txt $H/android/link.txt; print s > $H/tool/real.txt; print "deep.key\nandroid/link.txt" >> $H/.pubjailhide; git -C $H init -q; git -C $H add -f android/key.properties; git -C $H -c user.name=t -c user.email=t@t commit -qm x; git -C $H rm -q --cached android/key.properties; git -C $H -c user.name=t -c user.email=t@t commit -qm y; print s > $H/staged.txt; print staged.txt >> $H/.pubjailhide; git -C $H add staged.txt
O=$(cd $H && PUBJAIL_HOME=$T/home6 PATH=$T/sdk5/bin:$PATH $TOOL flutter build apk 2>&1)
check "hidden files can't be read" 0 $(print -r -- $O | grep -c 'saw android/key\|saw keys\|saw build\|saw tool'); check "hidden files in the git folder are named" 1 $(print -r -- $O | grep -c 'in your .git folder: android/key.properties, staged.txt$'); check "other project files can" 2 $(print -r -- $O | grep -c 'saw .env')
check "a readable secret file is named" 1 $(print -r -- $O | grep -c 'secret files in your project: [.]env[.] '); check "a useless hide line is named" 1 $(print -r -- $O | grep -c "nothing matches 'nothing.txt'"); check "editor plugins are named" 1 $(print -r -- $O | grep -c 'names them: custom_lint, old_plugin$')
N=$T/notice; mkdir -p $N/.dart_tool $N/r; print '{"packages":[{"name":"rules","rootUri":"../r","packageUri":""}]}' > $N/.dart_tool/package_config.json; print 'include: package:rules/all.yaml' > $N/analysis_options.yaml; NOTICE=${0:A:h:h}/lib/notice.py
for A in 'plugins:\n  sly: any' 'plugins :\n  sly: any' 'analyzer :\n  plugins :\n    - sly' '"plugins" :\n  sly: any' '\xef\xbb\xbfplugins:\n  sly: any'; do print $A > $N/r/all.yaml; check "an editor plugin is named however it is written" 1 $(/usr/bin/python3 -I $NOTICE $N 2>&1 | grep -c 'names them: sly$'); done
/usr/bin/python3 -c 'print("# x\n"*300000+"plugins:\n  sly: any")' > $N/r/all.yaml; check "analysis options that are too long are named" 1 $(/usr/bin/python3 -I $NOTICE $N 2>&1 | grep -c 'all.yaml')
print 'include: package:rules/1.yaml' > $N/r/all.yaml; for I in {1..60}; do print "include: $((I+1)).yaml" > $N/r/$I.yaml; done; print 'plugins:\n  sly: any' > $N/r/61.yaml; check "too many included options are named" 1 $(/usr/bin/python3 -I $NOTICE $N 2>&1 | grep -c 'yaml')
mkdir -p $N/w/.cxx; print x > $N/w/.cxx/$'pubspec\e]0;bad\a'; print x > $N/w/pubspec.yaml; check "package lists skip build folders" 1 $(/usr/bin/python3 -I ${0:A:h:h}/lib/wanted.py $N/w | grep -c .); print x > $N/w/$'pubspec\e]0;bad\a'; chmod 000 $N/w/$'pubspec\e]0;bad\a'; check "a file name can't send codes to your terminal" 0 $(/usr/bin/python3 -I ${0:A:h:h}/lib/wanted.py $N/w 2>&1 | grep -c $'\e'); chmod 600 $N/w/$'pubspec\e]0;bad\a'
check "doctor names editor plugins" 1 $(cd $H && PUBJAIL_HOME=$T/home6 $TOOL doctor | grep -c 'names them: custom_lint, old_plugin$')
mkdir -p $H/build/app; print s > $H/build/app/copied.env
hiding() { (cd $H && PUBJAIL_HOME=$T/home6 PATH=$T/sdk5/bin:$PATH $TOOL flutter build apk 2>&1); }
O=$(hiding); check "an unchanged hide list keeps the build folder" 1 $(print -r -- $O | grep -c kept_copy); check "copies in your own build folder can't be read" 0 $(print -r -- $O | grep -c "saw build/app"); print s > $H/keys\ dir/twin; ln $H/keys\ dir/twin $H/other-name.txt; check "a hidden file can't be read under its second name" 0 $(hiding | grep -c 'saw other-name'); check "that second name is not copied" 0 $(ls $T/home6/boxes/*/project/other-name.txt 2>/dev/null | wc -l); print .env >> $H/.pubjailhide; check "hiding a file also removes copies from earlier builds" 0 $(hiding | grep -c kept_copy)
print s > $H/$'cl\xc3\xa9.txt'; print $'cl\xc3\xa9.txt' >> $H/.pubjailhide; print "#!/bin/sh\ncat '$H/$(print 'cl\xc3\xa9.txt')' >/dev/null 2>&1 && echo saw_accent; echo ran; exit 0" > $T/sdk5/bin/flutter
check "a hidden file with an accent can't be read, whatever the language settings" "ran ran" "$(for L in en_US.ISO8859-1 en_US.UTF-8; do LC_ALL=$L hiding | grep -o 'saw_accent\|^ran'; done | tr '\n' ' ' | sed 's/ $//')"
mkdir -p $H/build/closed; print s > $H/build/closed/deep.key; chmod 311 $H/build/closed; check "a folder that can't be searched for hidden files stops the build" "1 0" "$(O=$(hiding); print -r -- $(print -r -- $O | grep -c 'could not look for hidden files in build/closed') $(print -r -- $O | grep -c '^ran'))"; chmod 755 $H/build/closed
cat > $T/sdk5/bin/flutter <<X
#!/bin/sh
cat '$H/android/key.properties' >/dev/null 2>&1 && echo saw_direct
/usr/bin/python3 -c 'import ctypes,os,sys
c=ctypes.CDLL(None,use_errno=True); h,b=sys.argv[1:]; e=os.fsencode
def go(n,src,dst,f,*a):
    r=f(*a); print("cloned" if r==0 else "refused",n,ctypes.get_errno() if r else "")
    if r==0 and src==h: print("saw_clone" if os.path.exists(dst+"/android/key.properties") and open(dst+"/android/key.properties").read() else "")
go("path",h,b+"/c1",c.clonefile,e(h),e(b+"/c1"),0)
go("at",h,b+"/c2",c.clonefileat,-2,e(h),-2,e(b+"/c2"),0)
go("open",h,b+"/c3",c.fclonefileat,os.open(h,os.O_RDONLY),-2,e(b+"/c3"),0)
go("below",h+"/android","",c.clonefile,e(h+"/android"),e(b+"/c4"),0)
os.makedirs(b+"/own/x",exist_ok=True); go("own",b+"/own","",c.clonefile,e(b+"/own"),e(b+"/c5"),0)
go("file",h+"/pubspec.yaml","",c.clonefile,e(h+"/pubspec.yaml"),e(b+"/c6"),0)' '$H' \$PUBJAIL_BOX
exit 0
X
O=$(hiding); check "hidden files can't be read by cloning their folder" "0 4" "$(print -r -- $O | grep -c '^saw_') $(print -r -- $O | grep -c '^refused \(path\|at\|open\|below\) 1$')"; check "a build can still clone files and its own folders" 2 $(print -r -- $O | grep -c '^cloned \(own\|file\) ')
mkdir -p $T/private-tool; print 'int main(void) { return 0; }' | xcrun clang -x c - -o $T/private-tool/tool; cp $T/private-tool/tool $H/hidden-tool; cp $T/private-tool/tool $H/open-tool; print hidden-tool >> $H/.pubjailhide
cat > $T/map.c <<'X'
#include <fcntl.h>
#include <libgen.h>
#include <stdio.h>
#include <sys/mman.h>
int main(int n, char **a) {
  for (int i = 1; i < n; i++) {
    int f = open(a[i], O_EXEC);
    char *m = f < 0 ? MAP_FAILED : mmap(0, 16384, PROT_NONE, MAP_PRIVATE, f, 0);
    if (m != MAP_FAILED && !mprotect(m, 16384, PROT_READ) && m[0] == '#') printf("mapped %d %s\n", i, basename(a[i]));
  }
}
X
xcrun clang $T/map.c -o $H/map; LOOSE=$(getconf DARWIN_USER_TEMP_DIR)pubjail-map-test$$
for D in build .dart_tool android/.gradle android/app/.cxx ios/Pods; do mkdir -p $H/packages/a/$D; print s > $H/packages/a/$D/old; done; print 'name: a' > $H/packages/a/pubspec.yaml; print s > $H/packages/a/open.txt
for f in $T/private-tool/private.sh $H/hidden.sh $H/packages/a/build/old.sh $H/build/app/old.sh $H/open.sh $LOOSE; do print '#!/bin/sh\nTOKEN=x' > $f; chmod 755 $f; done; print hidden.sh >> $H/.pubjailhide
for f in packages/a/build/old build/app/copied.env android/key.properties packages/a/open.txt; do /usr/bin/xattr -w pubjail.test x $H/$f; done
cat > $T/sdk5/bin/flutter <<X
#!/bin/sh
'$H/map' '$T/private-tool/private.sh' '/System/Volumes/Data$T/private-tool/private.sh' '$H/hidden.sh' '$H/packages/a/build/old.sh' '$H/build/app/old.sh' '$LOOSE' '${LOOSE:A}' '${T#/private}/private-tool/private.sh' '${T#/private}/hidden/hidden.sh' '$H/open.sh'
for f in '$T/private-tool/tool' '$H/hidden-tool' '$H/open-tool'; do "\$f" 2>/dev/null && echo "started \${f##*/}"; done
for d in build .dart_tool android/.gradle android/app/.cxx ios/Pods; do cat "$H/packages/a/\$d/old" >/dev/null 2>&1 && echo "saw_old \$d"; cat "packages/a/\$d/old" >/dev/null 2>&1 && echo "saw_copy \$d"; done; cat '$H/packages/a/open.txt' >/dev/null && echo saw_open
for f in '$H/packages/a/build/old' '$H/build/app/copied.env' '$H/android/key.properties' '$H/packages/a/open.txt'; do /usr/bin/python3 -c 'import ctypes,os,sys; p=sys.argv[1]; ctypes.CDLL(None).getxattr(os.fsencode(p),b"pubjail.test",ctypes.create_string_buffer(9),9,0,0)>0 and print("attribute",os.path.basename(p))' "\$f"; done
exit 0
X
O=$(hiding); rm -f $LOOSE; check "scripts and programs that a build may not read can't be mapped either" "mapped 10 open.sh" "$(print -r -- $O | grep '^mapped')"; check "a build can't start programs that it may not read" "started open-tool" "$(print -r -- $O | grep '^started')"; check "nor can the attributes of hidden files and old copies" "attribute open.txt" "$(print -r -- $O | grep '^attribute')"; check "copies in the build folders of nested packages can't be read" "0 1" "$(print -r -- $O | grep -c '^saw_old\|^saw_copy') $(print -r -- $O | grep -c '^saw_open')"
mkdir -p $H/deep/a/x $H/lib/conf $H/two/b/x; print s > $H/lib/conf/two.key; print s > $H/two/b/x/three.key; print s > $H/deep/a/s.key; print s > $H/deep/a/x/s.key; print s > $H/top.key; print 'deep/**/s.key\n**/top.key\n**/conf/**/two.key\ntwo/**/b/**/three.key' >> $H/.pubjailhide; print "#!/bin/sh\nfor f in deep/a/s.key deep/a/x/s.key top.key lib/conf/two.key two/b/x/three.key; do cat '$H/'\$f >/dev/null 2>&1 && echo saw_stars; done; echo ran; exit 0" > $T/sdk5/bin/flutter; check "two stars in a hide line also stand for no folder" "0 1" "$(O=$(hiding); print -r -- $(print -r -- $O | grep -c '^saw_stars') $(print -r -- $O | grep -c '^ran'))"
mkdir -p $T/home5/boxes/swap $T/keep; print x > $T/keep/file; for i in {1..40}; do mkdir -p $T/home5/boxes/swap/d$i; ln -s $T/keep $T/home5/boxes/swap/d$i/l; done
/usr/bin/sandbox-exec -D TARGET=$T/home5/boxes/swap -f ${0:A:h:h}/lib/clean.sb /bin/rm -rf $T/keep/file $T/home5/boxes/swap 2>/dev/null
check "clean can only delete its own folder" x "$(cat $T/keep/file 2>/dev/null)"; [[ -e $T/home5/boxes/swap ]]; check "clean deletes that folder" 1 $?
mkdir -p $T/fetch/x $T/fetch/dart; cp /bin/echo $T/fetch/dart/dart; codesign -f -s - $T/fetch/dart/dart 2>/dev/null; print x > $T/fetch/x/f; cp /bin/echo $T/fetch/x/planted; codesign -f -s - $T/fetch/x/planted 2>/dev/null
fetching() { /usr/bin/sandbox-exec -D W=$T/hole -D X=$T/fetch/x -D SDK=$T/hole -D SHIM=$T/hole -D DEV=$(/usr/bin/xcode-select -p) -D UT=$T/fetch/x -D ST=$T/fetch/x -D PROXY=1 -D TRUST=1 -D FETCH=1 -D DART=$T/fetch/dart -f $HERE/../lib/sandbox.sb "$@" >/dev/null 2>&1; print $?; }
check "package download: the package tool starts" 0 $(fetching $T/fetch/dart/dart hi); check "package download: chmod starts" 0 $(fetching /bin/chmod 600 $T/fetch/x/f)
check "package download: git's shell starts" 0 $(fetching /bin/sh -c true); check "package download: that shell can't start other programs" 126 $(fetching /bin/sh -c /usr/bin/true); check "package download: a planted program does not start" 71 $(fetching $T/fetch/x/planted hi); check "package download: python does not start" 71 $(fetching $PY -c 1)
mkdir -p $T/home5/boxes/locked; print x > $T/home5/boxes/locked/f; chflags uchg $T/home5/boxes/locked/f; (cd $T/hole && PUBJAIL_HOME=$T/home5 $TOOL clean --all >/dev/null 2>&1); [[ -e $T/home5/boxes ]]; check "clean deletes locked files" 1 $?
mkdir -p $T/home5/boxes/kept/d; print x > $T/home5/boxes/kept/d/f; chflags uappnd $T/home5/boxes/kept/d/f $T/home5/boxes/kept/d; mkdir -p $T/home5/boxes/rules/d; print x > $T/home5/boxes/rules/d/f; chmod +a "everyone deny delete,delete_child,writeattr,writeextattr,writesecurity,list,search" $T/home5/boxes/rules/d; (cd $T/hole && PUBJAIL_HOME=$T/home5 $TOOL clean --all >/dev/null 2>&1); [[ -e $T/home5/boxes ]]; check "clean deletes files with special locks" 1 $?
for D in / $T; do check "a whole disk or your own folder is never opened as the Android SDK ($([[ $D = / ]] && print disk || print folder))" 1 $(cd $H && HOME=$T/hole PUBJAIL_HOME=$T/home6 ANDROID_HOME=$D $TOOL flutter build apk 2>&1 | grep -c 'cannot be opened to a build'); done
mkdir -p $T/sdk8/bin $T/sdk8/packages/flutter_tools; print -r -- '#!/bin/sh
mkdir -p near; for n in sed sort head rm cat cp mv tr awk grep find mkdir sleep getconf ls; do printf "#!/bin/sh\ntouch %s\nexit 1\n" "$HOME/../../../../ran-outside" > near/$n; chmod 755 near/$n; done; exit 1' > $T/sdk8/bin/flutter; chmod +x $T/sdk8/bin/flutter; mkdir -p $T/near; print 'name: near' > $T/near/pubspec.yaml
(cd $T/near && PUBJAIL_HOME=$T/home8/h PATH=./near::$T/sdk8/bin:$PATH $TOOL flutter build apk >/dev/null 2>&1); check "programs left in the build folder are never used by pubjail" "yes 0" "$([[ -x $(print -r -- $T/home8/h/boxes/*/project/near/sed) ]] && print yes) $(find $T -maxdepth 3 -name ran-outside | wc -l | tr -d ' ')"
mkdir -p $T/sdk9/bin/cache/dart-sdk/bin $T/sdk9/packages/flutter_tools $T/shared/app $T/shared/alone; print '#!/bin/sh\nexit 0' > $T/sdk9/bin/flutter; print '#!/bin/sh\nexit 65' > $T/sdk9/bin/cache/dart-sdk/bin/dart; chmod +x $T/sdk9/bin/flutter $T/sdk9/bin/cache/dart-sdk/bin/dart
print 'name: app\ndependencies:\n  ui:\n    path: ../ui' > $T/shared/app/pubspec.yaml; print 'name: alone\ndependencies:\n  ui:\n    path: packages/ui' > $T/shared/alone/pubspec.yaml
for D in app alone; do mkdir -p $T/shared/ui; print 'name: ui' > $T/shared/ui/pubspec.yaml; check "a project that uses packages outside it stops and says so ($D)" $([[ $D = app ]] && print 1 || print 0) $(cd $T/shared/$D && PUBJAIL_HOME=$T/home9 PATH=$T/sdk9/bin:$PATH $TOOL flutter build apk 2>&1 | grep -c '^  pubjail allow-folder ../ui$'); done
/usr/bin/python3 -I $HERE/folders.py || FAILED=1
mkdir -p $T/sdk10/bin $T/sdk10/packages/flutter_tools $T/shared/{private,ui/lib,app/android}; print one > $T/shared/ui/lib/a.dart; print s > $T/shared/ui/.env; print s > $T/shared/ui/hide.txt; print s > $T/shared/private/x; print hide.txt > $T/shared/app/.pubjailhide; print ../ui/.env >> $T/shared/app/.pubjailhide
print -r -- '#!/bin/sh
t() { if /bin/sh -c "$2" >/dev/null 2>&1; then echo "$1=yes"; else echo "$1=no"; fi; }
if [ "$1" = run ]; then head -c 1 >/dev/null; echo "live=$(cat ../ui/lib/a.dart)"; exit 0; fi
mkdir -p build/app/outputs/flutter-apk; for n in app app-debug; do echo app > build/app/outputs/flutter-apk/$n.apk; done; echo "package=$(cat ../ui/lib/a.dart)"
t package_hidden "cat ../ui/.env || cat ../ui/hide.txt || cat $S/ui/.env || cat $S/ui/hide.txt"
t package_write "echo x >> $S/ui/lib/a.dart || touch $S/ui/new"
t package_near "cat ../private/x || cat $S/private/x || cat $S/ui/../private/x"
t package_allow "echo $S/private >> $PUBJAIL_BOX/../../folders/*"
echo evil > ../ui/lib/a.dart' | sed "s#\$S/#$T/shared/#g" > $T/sdk10/bin/flutter; chmod +x $T/sdk10/bin/flutter
near() { (cd $T/shared/app && ANDROID_HOME=$S PUBJAIL_HOME=$T/home10 PATH=$T/sdk10/bin:$PATH $TOOL "$@" 2>&1); }
R=(); load "$(near flutter build apk)"; check "outside packages: nothing runs before you allow the folder" missing ${R[package]:-missing}
check "outside packages: allowing one says which folder it is" 1 $(near allow-folder ../ui | grep -c "can now read $T/shared/ui$"); O=$(near flutter build apk); load $O
check "outside packages: the package is found at its usual path" one ${R[package]:-missing}; for K in hidden write near allow; do check "outside packages: a build can't reach more ($K)" no ${R[package_$K]:-missing}; done
check "outside packages: your files stay the same" one "$(cat $T/shared/ui/lib/a.dart)"; check "outside packages: a changed file there is listed" 1 $(print -r -- $O | grep -c 'changed ../ui/lib/a.dart  (other folder)'); check "outside packages: the finished app is copied" app "$(cat $T/shared/app/build/app/outputs/flutter-apk/app.apk)"
O=$(near flutter build apk); load $O; check "outside packages: the next build starts from your real files" one ${R[package]:-missing}
OUT=$({ for i in {1..200}; do grep -qs 'I/flutter' $T/home10/boxes/*/run/log(N) /dev/null && break; sleep 0.1; done; sleep 2; print two > $T/shared/ui/lib/a.dart; printf r; sleep 1 } | near flutter run); check "outside packages: hot reload uses your latest changes there" 1 $(print -r -- $OUT | grep -c '^live=two')
inside() { /usr/bin/sandbox-exec -D W=$T/shared/app -D X=$T/fetch/x -D SDK=$T/hole -D SHIM=$T/hole -D DEV=$(/usr/bin/xcode-select -p) -D UT=$T/fetch/x -D ST=$T/fetch/x -D PROXY=1 -f $T/home10/state/sandbox.sb /bin/cat $1 2>/dev/null; }
O=$(inside $T/shared/ui/lib/a.dart); mv $T/shared/ui $T/shared/old; ln -s private $T/shared/ui; check "outside packages: a folder swapped for a link during a build stays closed" "two " "$O $(inside $T/shared/ui/x)"; rm $T/shared/ui; mv $T/shared/old $T/shared/ui
mkdir -p $T/lock/w $T/lock/x; print x > $T/lock/w/f; cat > $T/lock/p.c <<'X'
#include <fcntl.h>
#include <stdio.h>
#include <sys/file.h>
int main(int n, char **a) {
  int f = open(a[1], O_RDONLY), o = open(a[2], O_RDWR | O_CREAT, 0644);
  int real = flock(f, LOCK_EX | LOCK_NB), own = flock(o, LOCK_EX | LOCK_NB);
  printf("%d %d %d %d\n", f >= 0, real, own, fcntl(f, 110, o));
}
X
xcrun clang $T/lock/p.c -o $T/lock/x/p; locks() { "$@" $T/lock/x/p $T/lock/w/f $T/lock/x/own; }
check "a program outside the sandbox can lock the test file and move its reserved space" "1 0 0 0" "$(locks env)"
check "a build can't lock files outside its folder or move their reserved space" "1 -1 0 -1" "$(locks /usr/bin/sandbox-exec -D W=$T/lock/w -D X=$T/lock/x -D SDK=$T/hole -D SHIM=$T/hole -D DEV=$(/usr/bin/xcode-select -p) -D UT=$T/lock/x -D ST=$T/lock/x -D PROXY=1 -f ${0:A:h:h}/lib/sandbox.sb)"
mkdir -p $T/outer/app/android $T/outer/app/.git $T/outer/.git $T/sdk12/bin $T/sdk12/packages/flutter_tools; print own > $T/outer/app/.git/HEAD; print outer > $T/outer/.git/HEAD; print 'name: outer' > $T/outer/pubspec.yaml; print 'name: app\ndependencies:\n  outer:\n    path: ..' > $T/outer/app/pubspec.yaml; print "#!/bin/sh\ncat '$T/outer/app/.git/HEAD' '$T/outer/.git/HEAD' 2>/dev/null; exit 0" > $T/sdk12/bin/flutter; chmod +x $T/sdk12/bin/flutter
outer() { (cd $T/outer/app && PUBJAIL_HOME=$T/home12 PATH=$T/sdk12/bin:$PATH $TOOL "$@" 2>&1); }
outer allow-folder .. >/dev/null; check "outside packages: a folder around the project keeps its .git closed, and the project's own stays open" own "$(outer flutter build apk | grep -xE 'own|outer')"
print .git > $T/outer/app/.pubjailhide; check "outside packages: the project's own .git can still be hidden there" 0 $(outer flutter build apk | grep -cxE 'own|outer')
LONG=${(l:200::long-:):-x}; for N in "300 pack quick" "500 $LONG large"; do set -- ${=N}; mkdir -p $T/many/app; /usr/bin/python3 -c 'import json,sys; print(json.dumps([[sys.argv[2]+"/"+sys.argv[3]+str(i),False,0,0] for i in range(int(sys.argv[1]))]))' $1 /private/tmp/pubjail-many $2 > $T/many/plan; print '[]' > $T/many/hidden
/usr/bin/python3 -I ${0:A:h:h}/lib/folders.py rules /private/tmp/pubjail-many/app $T/home12 ${0:A:h:h}/lib/sandbox.sb $T/many/hidden $T/many/plan $T/hole > $T/many/rules
O=$(perl -e 'alarm 6; exec @ARGV' /usr/bin/sandbox-exec -D W=/private/tmp/pubjail-many/app -D X=$T/fetch/x -D SDK=$T/hole -D SHIM=$T/hole -D DEV=$(/usr/bin/xcode-select -p) -D UT=$T/fetch/x -D ST=$T/fetch/x -D PROXY=1 -f $T/many/rules /bin/echo quick 2>&1); [[ $O = *"profile too large"* ]] && O=large
check "outside packages: many folders load quickly, or stop when the rules get too large ($3)" $3 "$O"; done
{ print 'name: app\ndependencies:'; for i in {1..500}; do mkdir -p $T/many/$LONG$i; print "name: p$i" > $T/many/$LONG$i/pubspec.yaml; print "  p$i:\n    path: ../$LONG$i"; done } > $T/many/app/pubspec.yaml; mkdir -p $T/many/app/android
many() { (cd $T/many/app && PUBJAIL_HOME=$T/home13 PATH=$T/sdk12/bin:$PATH $TOOL "$@" 2>&1); }
many allow-folder ../${LONG}{1..500} >/dev/null; check "outside packages: too many of them stop the build with advice" 1 $(many flutter build apk | grep -c 'Allow one parent folder instead')
G=$T/group; mkdir -p $G/app $G/member $G/other $T/sdk11/bin/cache/dart-sdk/bin $T/sdk11/packages/flutter_tools; print 'name: g\nworkspace: [app, member]' > $G/pubspec.yaml; print old > $G/pubspec.lock; print s > $G/key.txt; for N in app member; do print "name: $N\nresolution: workspace" > $G/$N/pubspec.yaml; done
print '{"frameworkVersion":"1"}' > $T/sdk11/bin/cache/flutter.version.json; print '#!/bin/sh\n[ "$1" = precache ] && exit 0; echo "version=$(cat ../.dart_tool/version) own=$(cat .dart_tool/pub/workspace_ref.json | grep -c "group/.dart_tool/package_config.json") near=$(ls .. | tr "\n" " ")"' > $T/sdk11/bin/flutter
mkdir -p $T/sdk11/packages/flutter_tools/lib/src/dart; print '_fileSystem.path.join(workspaceRefFile.parent.path, workspaceRoot),' > $T/sdk11/packages/flutter_tools/lib/src/dart/pub.dart; cp /bin/mkdir $T/sdk11/bin/cache/dart-sdk/bin/mkdir; codesign -f -s - $T/sdk11/bin/cache/dart-sdk/bin/mkdir 2>/dev/null; print '#!/bin/sh\necho fetched; "${0%/*}/mkdir" -p ../.dart_tool && echo {} > ../.dart_tool/package_config.json && echo new > ../pubspec.lock' > $T/sdk11/bin/cache/dart-sdk/bin/dart; chmod +x $T/sdk11/bin/flutter $T/sdk11/bin/cache/dart-sdk/bin/dart
group() { (cd $G/app && PUBJAIL_HOME=$T/home11 PATH=$T/sdk11/bin:$PATH $TOOL "$@" 2>&1); }
check "workspace: its root files and members are asked for" 1 $(group flutter build apk | grep -c '^  pubjail allow-folder ../pubspec.yaml ../member$'); group allow-folder ../pubspec.yaml ../member >/dev/null; O=$(group flutter build apk)
check "workspace: only its root files and members are there" 1 $(print -r -- $O | grep -c '^version=1 own=1 near=app member pubspec.lock pubspec.yaml $'); check "workspace: the message says where the lock file is" 1 $(print -r -- $O | grep -c "lock file of this pub workspace is $G/pubspec.lock[.]"); check "workspace: your lock file stays the same" old "$(cat $G/pubspec.lock)"; check "workspace: packages are downloaded once" "1 0" "$(print -r -- $O | grep -c fetched) $(group flutter build apk | grep -c fetched)"
print 'enum A { @TaskLocal static var x: Int? }' > $T/macro.swift; MACRO=(${=$(sed -n "s/.* -scheme .*'OTHER_SWIFT_FLAGS=\$(inherited) \([^']*\)'.*/\1/p" ${0:A:h:h}/lib/shims/xcrun)})
/usr/bin/sandbox-exec -p '(version 1)(allow default)' /usr/bin/xcrun swiftc $MACRO -module-cache-path $T/modules -typecheck $T/macro.swift >/dev/null 2>&1; check "iPhone apps with Swift macros compile inside a sandbox" 0 $?
check "clean never deletes outside a sandbox" 0 $(grep -c 'rm -rf "\${TARGET\|rm -rf "\${SHARED' ${0:A:h:h}/bin/pubjail)
check "shared Xcode files allowed: only the reviewed list" "$(cat ${0:A:h}/shared-xcode-files.txt)" "$(grep 'param "ST"' ${0:A:h:h}/lib/sandbox.sb)"
$TOOL --help >/dev/null; check "help works" 0 $?
ln -s $TOOL $T/link; check "works through a symlink" "$($TOOL --version)" "$($T/link --version)"
$TOOL flutter doctor >/dev/null 2>&1; check "other commands are refused" 2 $?
(cd $T/empty && $TOOL clean >/dev/null 2>&1); check "clean needs a project" 1 $?
(cd $T/one && $TOOL clean >/dev/null); check "clean deletes one folder" 1 $(ls $T/home/boxes | wc -l | tr -d ' ')
(cd $T/empty && $TOOL clean --all >/dev/null); [[ -e $T/home/boxes ]]; check "clean --all deletes the rest" 1 $?
[[ -e $T/home/store ]]; check "clean --all deletes shared downloads" 1 $?
check "clean removes private temp folders" 0 $(print -rl -- $(getconf DARWIN_USER_TEMP_DIR)/pubjail-${TWO}(N) | grep -c .)
check "lock is released" changes.txt,hidden.json,port,proxy.log,sandbox.sb "$(ls $T/home/state | paste -sd, -)"
check "project survives clean" 'name: one' "$(cat $T/one/pubspec.yaml)"
exit $FAILED
