ADB=$SDK/platform-tools/adb
DEVICE=; APP_ID=; HOST_PORT=; LOG_PID=; TTY=

run_parse() {
  shift 2
  while (( $# )); do
    case $1 in
      -d|--device-id) [[ -n ${2:-} ]] || die "$1 needs a device id"; DEVICE=$2; shift 2 ;;
      *) die "flutter run only supports -d <device> so far, not $1" ;;
    esac
  done
  [[ -d android ]] || die "flutter run supports Android only, and this project has no android folder"
  [[ -x $ADB ]] || die "adb not found at $ADB; install Android SDK Platform-Tools"
  local -a found; found=(${(f)"$($ADB devices | awk '$2 == "device" {print $1}')"})
  if [[ -z $DEVICE ]]; then
    (( $#found )) || die "no Android device or emulator is connected. iPhone simulators and iPhones are not supported"
    (( $#found == 1 )) || die "more than one Android device is connected (${(j:, :)found}); choose one with -d"
    DEVICE=$found[1]
  fi
  (( ${found[(Ie)$DEVICE]} )) || die "Android device $DEVICE is not connected. iPhone simulators and iPhones are not supported"
}

run_cleanup() {
  [[ -n $TTY ]] && stty $TTY <&0 2>/dev/null
  [[ -n $LOG_PID ]] && kill $LOG_PID 2>/dev/null
  [[ -n $HOST_PORT ]] && $ADB -s $DEVICE forward --remove tcp:$HOST_PORT >/dev/null 2>&1
  [[ -n $APP_ID ]] && $ADB -s $DEVICE shell am force-stop $APP_ID >/dev/null 2>&1 </dev/null
  rm -f $STATE/run.apk
}

put() { jail /bin/sh -c 'rm -rf "$1" && cat > "$1"' sh $X/run/$1; }

run_app() {
  local abi apk=build/app/outputs/flutter-apk/app-debug.apk pid= line= tools platform
  abi=$($ADB -s $DEVICE shell getprop ro.product.cpu.abi </dev/null | tr -d '\r')
  case $abi in
    arm64-v8a) platform=android-arm64 ;;
    x86_64) platform=android-x64 ;;
    armeabi-v7a) platform=android-arm ;;
    *) die "unsupported device type $abi" ;;
  esac
  jail flutter build apk --debug --target-platform $platform </dev/null || return $?
  restore_gradlew
  cp $STATE/before.json $STATE/before.build.json || die "could not keep the file list"
  list_changes
  mv $STATE/before.build.json $STATE/before.json || die "could not keep the file list"
  LISTED=1

  tools=($SDK/build-tools/*(/nOn))
  (( $#tools )) || die "no Android build-tools in $SDK"
  APP_ID=$(jail $tools[1]/aapt2 dump packagename $apk) || die "could not read the app's id"
  if [[ ! $APP_ID =~ '^[A-Za-z][A-Za-z0-9_]*([.][A-Za-z][A-Za-z0-9_]*)+$' ]]; then APP_ID=; die "the built app has an invalid id"; fi
  jail /bin/cat $apk > $STATE/run.apk || die "could not read the built app"
  print -u2 -r -- "pubjail: installing $APP_ID on $DEVICE"
  local out; out=$($ADB -s $DEVICE install -r -t $STATE/run.apk </dev/null 2>&1) || {
    [[ $out = *INSTALL_FAILED_UPDATE_INCOMPATIBLE* ]] && die "$APP_ID is already on $DEVICE with a different signing key, usually from a normal flutter run. To replace it and delete its data there, run: $ADB -s $DEVICE uninstall $APP_ID"
    die "could not install the app: ${${(f)out}[-1]}"
  }
  $ADB -s $DEVICE shell am force-stop $APP_ID </dev/null
  line=$($ADB -s $DEVICE shell cmd package resolve-activity --brief -c android.intent.category.LAUNCHER $APP_ID </dev/null | tr -d '\r' | tail -1)
  [[ $line =~ "^${APP_ID//./[.]}/[A-Za-z0-9_.]+\$" ]] || die "could not find the app's start screen"
  $ADB -s $DEVICE shell am start -n $line </dev/null >/dev/null || die "could not start the app"
  line=
  for i in {1..150}; do
    pid=$($ADB -s $DEVICE shell pidof $APP_ID </dev/null | tr -d '\r')
    if [[ $pid = <-> ]]; then
      line=$($ADB -s $DEVICE logcat -d -v raw --pid=$pid </dev/null | grep -aoE 'Dart VM service is listening on http://127\.0\.0\.1:[0-9]{4,5}/[A-Za-z0-9_=-]+/' | tail -1)
      [[ -n $line ]] && break
    fi
    sleep 0.2
  done
  [[ -n $line ]] || die "the app started but did not open its debug connection"
  local url=${line##*http://127.0.0.1:}
  local device_port=${url%%/*} token=${${url#*/}%/}
  HOST_PORT=$($ADB -s $DEVICE forward tcp:0 tcp:$device_port </dev/null)
  if [[ $HOST_PORT != <1024-65535> ]]; then HOST_PORT=; die "could not connect to the app"; fi

  jail /bin/sh -c 'rm -rf "$1/run" && mkdir -p "$1/run/sdk/platform-tools" && ln -s "$2/adb" "$1/run/sdk/platform-tools/adb" && for d in build-tools platforms licenses cmdline-tools; do ln -s "$3/$d" "$1/run/sdk/$d"; done' sh $X $ROOT/lib/run $SDK || die "could not prepare hot reload"
  print -r -- $DEVICE | put device; print -r -- $HOST_PORT | put port
  $ADB -s $DEVICE shell getprop ro.product.model </dev/null | tr -cd 'A-Za-z0-9_\n' | put model
  for line in ro.hardware ro.product.cpu.abi ro.product.cpu.abilist ro.build.version.sdk ro.build.version.release; do
    print -r -- "[$line]: [$($ADB -s $DEVICE shell getprop $line </dev/null | tr -d '\r')]"
  done | put props
  $ADB -s $DEVICE logcat -v tag --pid=$pid </dev/null 2>/dev/null > >(LC_ALL=C grep --line-buffered -aE '^([VDIWEF]/flutter|[IE]/DartVM|[WEF]/AndroidRuntime|F/)' | LC_ALL=C grep --line-buffered -avF 'Dart VM service is listening' | LC_ALL=C tr -u -d '\000-\010\013-\037\177') &
  LOG_PID=$!
  if [[ -t 0 ]]; then TTY=$(stty -g <&0); stty -icanon -echo min 1 time 0 <&0; fi
  APP_PORT=$HOST_PORT
  jail /usr/bin/env ANDROID_HOME=$X/run/sdk NO_PROXY=127.0.0.1 no_proxy=127.0.0.1 flutter attach -d $DEVICE --debug-url=http://127.0.0.1:$device_port/$token/ --no-dds
}
