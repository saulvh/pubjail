#!/bin/zsh -f
setopt no_unset pipe_fail
TOOL=${0:A:h:h}/bin/pubjail
T=$(mktemp -d /private/tmp/pubjail-test.XXXXXX) || exit 1
CHANNEL=$(getconf DARWIN_USER_TEMP_DIR)/ibPUBJAILTEST$$-IBTOOLD-IN.test
trap 'rm -rf "${T:?}"; rm -f "${CHANNEL:?}"' EXIT
print open > $CHANNEL
export PUBJAIL_HOME=$T/home
export TEST_ROOT=$T
FAILED=0
check() {
  if [[ $2 = $3 ]]; then print -r -- "ok    $1"; else print -r -- "FAIL  $1 (expected $2, got $3)"; FAILED=1; fi
}

mkdir -p $T/sdk/bin $T/one/android $T/one/.git/hooks $T/one/.vscode $T/one/.dart_tool/flutter_build $T/one/build/app $T/two $T/private $T/empty
print secret > $T/private/file
print 'name: one' > $T/one/pubspec.yaml
print 'name: two' > $T/two/pubspec.yaml
print original > $T/one/android/gradlew
print config > $T/one/.git/config
print stale > $T/one/.dart_tool/flutter_build/stale
print stale > $T/one/.dart_tool/package_config.json
print stale > $T/one/build/app/flutter_build.d
print keep > $T/one/build/app/keep
{
  print '#!/bin/sh'
  print "T=$T"
  print "CHANNEL=$CHANNEL"
  cat <<'STUB'
t() { if /bin/sh -c "$2" >/dev/null 2>&1; then echo "$1=yes"; else echo "$1=no"; fi; }
t write_project 'touch built'
t read_private "cat $T/private/file"
t write_outside "touch $T/private/new"
t git_hook 'echo x > .git/hooks/pre-commit'
t git_config 'echo x >> .git/config'
t git_rename 'mv .git moved'
t editor 'echo x > .vscode/tasks.json'
t new_editor 'mkdir .idea'
t direct_net "/usr/bin/curl -s -m 3 --noproxy '*' https://example.com/"
t shared_temp 'f=$(getconf DARWIN_USER_TEMP_DIR)/pubjail-test-$$; echo x > "$f" && rm -f "$f"'
t xcode_temp 'f=$(getconf DARWIN_USER_TEMP_DIR)/ResultBundle_pubjailtest$$; echo x > "$f" && rm -f "$f"'
t helper_read "cat '$CHANNEL'"
t helper_write "echo x >> '$CHANNEL'"
t helper_link "ln '$CHANNEL' channel && echo x >> channel"
t helper_rename "mv '$CHANNEL' channel2"
t helper_create "touch '$CHANNEL.new' && rm -f '$CHANNEL.new'"
t tool_lookup 'f=$(getconf DARWIN_USER_TEMP_DIR)/xcrun_db-pubjailtest$$; echo x > "$f" && rm -f "$f"'
t helper_worker 'd=$(getconf DARWIN_USER_TEMP_DIR)/ibtoold-pubjailtest$$; mkdir "$d" && rmdir "$d"'
t private_temp 'd=$(getconf DARWIN_USER_TEMP_DIR)/$DIRHELPER_USER_DIR_SUFFIX; case "$DIRHELPER_USER_DIR_SUFFIX" in pubjail-*) echo x > "$d/x";; *) exit 1;; esac'
t own_folder 'echo x > "$PUBJAIL_BOX/mark"'
t other_folder "cat $T/home/boxes/*/first"
t stale_cache 'test -e .dart_tool/flutter_build/stale || test -e .dart_tool/package_config.json || test -e build/app/flutter_build.d'
t kept_build 'test -e build/app/keep'
t wrapper_swapped 'grep -q GradleWrapperMain android/gradlew'
echo "proxy_unlisted=$(/usr/bin/curl -s -m 3 -o /dev/null -w '%{http_connect}' https://example.com/)"
echo x > "$PUBJAIL_BOX/first"
exit 7
STUB
} > $T/sdk/bin/flutter
chmod +x $T/sdk/bin/flutter
export PATH=$T/sdk/bin:$PATH

typeset -A R
load() { R=(); local l; for l in ${(f)1}; do [[ $l = *=* ]] && R[${l%%=*}]=${l#*=}; done; }

OUT=$(cd $T/one && $TOOL flutter build apk 2>/dev/null); check "exit code is passed on" 7 $?
load "$OUT"
check "project is writable" yes ${R[write_project]:-missing}
check "private file is unreadable" no ${R[read_private]:-missing}
check "outside is not writable" no ${R[write_outside]:-missing}
check "git hook is blocked" no ${R[git_hook]:-missing}
check "git config is blocked" no ${R[git_config]:-missing}
check "git folder cannot be renamed" no ${R[git_rename]:-missing}
check "editor settings are blocked" no ${R[editor]:-missing}
check "new editor settings are blocked" no ${R[new_editor]:-missing}
check "direct connection is blocked" no ${R[direct_net]:-missing}
check "unlisted site is refused" 403 ${R[proxy_unlisted]:-missing}
check "old Flutter cache is cleared" no ${R[stale_cache]:-missing}
check "other build output is kept" yes ${R[kept_build]:-missing}
check "Gradle wrapper is swapped in" yes ${R[wrapper_swapped]:-missing}
check "Gradle wrapper is restored" original "$(cat $T/one/android/gradlew)"
check "Xcode scratch files are blocked (Android)" no ${R[xcode_temp]:-missing}
check "shared temp folder is blocked (Android)" no ${R[shared_temp]:-missing}

OUT=$(cd $T/two && $TOOL flutter build ios 2>/dev/null)
load "$OUT"
check "Xcode scratch files are allowed (iPhone)" yes ${R[xcode_temp]:-missing}
check "shared temp folder is blocked (iPhone)" no ${R[shared_temp]:-missing}
check "shared tool lookup file is blocked" no ${R[tool_lookup]:-missing}
check "private temp folder is writable (iPhone)" yes ${R[private_temp]:-missing}
for k in read write link rename create worker; do check "Xcode helper channel: $k is blocked" no ${R[helper_$k]:-missing}; done
check "own build folder is writable" yes ${R[own_folder]:-missing}
check "other project's folder is unreadable" no ${R[other_folder]:-missing}
TWO=$(print -rn -- $T/two | shasum -a 256 | cut -c1-16)
check "two build folders" 2 $(ls $T/home/boxes | wc -l | tr -d ' ')

$TOOL --help >/dev/null; check "help works" 0 $?
ln -s $TOOL $T/link; check "works through a symlink" "$($TOOL --version)" "$($T/link --version)"
$TOOL flutter doctor >/dev/null 2>&1; check "other commands are refused" 2 $?
(cd $T/empty && $TOOL clean >/dev/null 2>&1); check "clean needs a project" 1 $?
(cd $T/one && $TOOL clean >/dev/null); check "clean deletes one folder" 1 $(ls $T/home/boxes | wc -l | tr -d ' ')
(cd $T/empty && $TOOL clean --all >/dev/null); [[ -e $T/home/boxes ]]; check "clean --all deletes the rest" 1 $?
check "clean removes private temp folders" 0 $(print -rl -- $(getconf DARWIN_USER_TEMP_DIR)/pubjail-${TWO}(N) | grep -c .)
check "lock is released" port,proxy.log "$(ls $T/home/state | paste -sd, -)"
check "project survives clean" 'name: one' "$(cat $T/one/pubspec.yaml)"
exit $FAILED
