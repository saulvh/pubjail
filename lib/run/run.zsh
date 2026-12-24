ADB=$SDK/platform-tools/adb
<<<<<<< HEAD
DEVICE=; SIMULATOR=; APP_ID=; HOST_PORT=; LOG_PID=; TTY=; FLAVOR=; OPTIONS=()
=======
DEVICE=; APP_ID=; APP_ON=; HOST_PORT=; LOG_PID=; TTY=; FLAVOR=; OPTIONS=()
>>>>>>> faster

run_parse() {
  shift 2
  while (( $# )); do
    case $1 in
      -d|--device-id) [[ -n ${2:-} ]] || die "$1 needs a device id"; DEVICE=$2; shift 2 ;;
      --device-id=*) DEVICE=${1#*=}; shift ;;
      --flavor|-t|--target|--dart-define|-D|--dart-define-from-file) [[ -n ${2:-} ]] || die "$1 needs a value"
        [[ $1 = --flavor ]] && FLAVOR=$2
        OPTIONS+=("$1" "$2"); shift 2 ;;
      --flavor=*) FLAVOR=${1#*=}; OPTIONS+=("$1"); shift ;;
      --target=*|--dart-define=*|--dart-define-from-file=*) OPTIONS+=("$1"); shift ;;
      *) die "flutter run does not support $1 yet; run pubjail --help for the options that work" ;;
    esac
  done
  [[ -z $FLAVOR || $FLAVOR =~ '^[A-Za-z][A-Za-z0-9_]*$' ]] || die "invalid flavor name"
  [[ -d android || -d ios ]] || die "flutter run supports Android and iOS, and this project has neither an android nor an ios folder"
  local -a found; [[ -d android && -x $ADB ]] && found=(${(f)"$($ADB devices | awk '$2 == "device" {print $1}')"})
  if [[ -d ios ]] && (( ! ${found[(Ie)$DEVICE]} )) && [[ -n $DEVICE || $#found = 0 ]]; then
    local want=$DEVICE; DEVICE=$(/usr/bin/python3 -I $ROOT/lib/run/phone.py choose "$want") || exit 1
    if [[ $DEVICE = simulator ]]; then /usr/bin/python3 -I $ROOT/lib/run/simulator.py choose "$want" || exit 1; SIMULATOR=1; DEVICE=$want; fi
    for_iphone; return
  fi
  [[ -x $ADB ]] || die "adb not found at $ADB; install Android SDK Platform-Tools"
  if [[ -z $DEVICE ]]; then
    (( $#found )) || die "no Android device or emulator is connected"
    (( $#found == 1 )) || die "more than one Android device is connected (${(j:, :)found}); choose one with -d"
    DEVICE=$found[1]
  fi
  (( ${found[(Ie)$DEVICE]} )) || die "Android device $DEVICE is not connected"
}

run_cleanup() {
  [[ -n $TTY ]] && stty $TTY <&0 2>/dev/null
  if [[ -n $IPHONE ]]; then
    [[ -n $LOG_PID ]] && kill $LOG_PID 2>/dev/null && wait $LOG_PID 2>/dev/null
    [[ ! -f $STATE/simulator ]] || /usr/bin/python3 -I $ROOT/lib/run/simulator.py clear $STATE || print -u2 -r -- "pubjail: the simulator is still there; run pubjail clean"
    rm -rf $STATE/phone $STATE/phone.json; return
  fi
  [[ -n $LOG_PID ]] && kill $LOG_PID 2>/dev/null
  [[ -n $HOST_PORT ]] && $ADB -s $DEVICE forward --remove tcp:$HOST_PORT >/dev/null 2>&1
  [[ -n $APP_ID ]] && $ADB -s $DEVICE shell am force-stop $APP_ID >/dev/null 2>&1 </dev/null
  [[ -n $APP_ON ]] && /usr/bin/python3 -I $ROOT/lib/run/emulator.py off $ADB $DEVICE $APP_ID
  rm -f $STATE/run.apk
}

put() { jail /bin/sh -c 'rm -rf "$1" && cat > "$1"' sh $X/run/$1; }

phone_app() {
  local kind=iphoneos mode=--no-codesign; [[ -n $SIMULATOR ]] && kind=iphonesimulator mode=--simulator
  package flutter build ios --debug $mode --extra-front-end-options=--track-widget-creation "${OPTIONS[@]//$W/$P}" </dev/null || return $?
  stop_leftovers $X || die "a build process is still running, so the app was not installed"
  cp $STATE/before.json $STATE/before.build.json || die "could not keep the file list"
  list_changes
  mv $STATE/before.build.json $STATE/before.json || die "could not keep the file list"
  LISTED=1
  rm -rf $STATE/phone $STATE/phone.json; mkdir -p $STATE/phone
  /usr/bin/python3 -I $ROOT/lib/collect.py $BASE ${KEY[1,16]} $STATE/phone "build/ios/$kind/*.app" >/dev/null || die "could not copy the built app"
  if [[ -n $SIMULATOR ]]; then /usr/bin/python3 -I $ROOT/lib/run/simulator.py start "$DEVICE" $STATE/phone $W $STATE/phone.json $STATE </dev/null &
  else /usr/bin/python3 -I $ROOT/lib/run/phone.py start $DEVICE $STATE/phone $W $STATE/phone.json </dev/null &; fi
  LOG_PID=$!
  while [[ ! -s $STATE/phone.json ]]; do kill -0 $LOG_PID 2>/dev/null || { LOG_PID=; exit 1; }; sleep 0.2; done
  local -a debug; debug=($(/usr/bin/python3 -I -c 'import json,sys; j=json.load(open(sys.argv[1])); print(j["port"],j["token"],j["udid"])' $STATE/phone.json)) || die "could not read the app's debug connection"
  APP_PORT=$debug[1]; [[ -n $SIMULATOR ]] && DEVICE=$debug[3]
  jail /bin/sh -c 'rm -rf "$1/run" && mkdir -p "$1/run"' sh $X || die "could not prepare hot reload"
  /usr/bin/python3 -I -c 'import json,sys
j=json.load(open(sys.argv[1])); v=j["version"]+" ("+j["build"]+")"
print(json.dumps([{"simulator":False,"operatingSystemVersion":v,"interface":"usb","available":True,"platform":"com.apple.platform.iphoneos","modelCode":"iPhone","identifier":j["udid"],"architecture":"arm64e","modelName":"iPhone","name":"iPhone"}]))' $STATE/phone.json | put xcdevice.json
  /usr/bin/python3 -I -c 'import json,sys
j=json.load(open(sys.argv[1]))
print(json.dumps({"info":{"outcome":"success"},"result":{"devices":[{"capabilities":[],"connectionProperties":{"pairingState":"paired","transportType":"wired","tunnelState":"connected"},"deviceProperties":{"bootedFromSnapshot":True,"developerModeStatus":"enabled","name":"iPhone","osBuildUpdate":j["build"],"osVersionNumber":j["version"]},"hardwareProperties":{"platform":"iOS","udid":j["udid"],"reality":"physical"},"identifier":j["udid"],"visibilityClass":"default"}]}}))' $STATE/phone.json | put devicectl.json
  local -a command options; options=("${OPTIONS[@]}")
  local n=${options[(i)--flavor]}; (( n <= $#options )) && options[n,n+1]=(); options=(${options:#--flavor=*})
  command=(/usr/bin/env NO_PROXY=127.0.0.1 no_proxy=127.0.0.1 flutter attach -d $DEVICE --debug-url=http://127.0.0.1:$APP_PORT/$debug[2]/ --host-vmservice-port=$APP_PORT --no-dds --no-devtools "${options[@]//$W/$P}")
  if [[ -t 0 ]]; then TTY=$(stty -g <&0); stty -icanon -echo min 1 time 0 <&0; fi
  KEYS=keys
  package $PYTHON -I $ROOT/lib/run/sync.py $W $P $X/copied.json "$(cat $STATE/hidden.json)" $command
}

run_app() {
  [[ -n $IPHONE ]] && { phone_app; return $?; }
  local abi apk=build/app/outputs/flutter-apk/app-${FLAVOR:+${FLAVOR:l}-}debug.apk pid= line= tools platform
  abi=$($ADB -s $DEVICE shell getprop ro.product.cpu.abi </dev/null | tr -d '\r')
  case $abi in
    arm64-v8a) platform=android-arm64 ;;
    x86_64) platform=android-x64 ;;
    armeabi-v7a) platform=android-arm ;;
    *) die "unsupported device type $abi" ;;
  esac
  package flutter build apk --debug --target-platform $platform "${OPTIONS[@]//$W/$P}" </dev/null || return $?
  stop_leftovers $X || die "a build process is still running, so the app was not installed"
  cp $STATE/before.json $STATE/before.build.json || die "could not keep the file list"
  list_changes
  mv $STATE/before.build.json $STATE/before.json || die "could not keep the file list"
  LISTED=1

  tools=($SDK/build-tools/*(/nOn))
  (( $#tools )) || die "no Android build-tools in $SDK"
  APP_ID=$(jail $tools[1]/aapt2 dump packagename $apk 2>/dev/null) || die "could not read the app's id"
  if [[ ! $APP_ID =~ '^[A-Za-z][A-Za-z0-9_]*([.][A-Za-z][A-Za-z0-9_]*)+$' ]]; then APP_ID=; die "the built app has an invalid id"; fi
  jail /bin/cat $apk > $STATE/run.apk || die "could not read the built app"
  local ours=1; /usr/bin/python3 -I $ROOT/lib/run/known.py $W $APP_ID || { ours=; print -u2 -r -- "pubjail: WARNING: the built app calls itself $APP_ID, and pubjail did not find that id in android/app/build.gradle. If you don't know it, a package may have changed it"; }
  print -u2 -r -- "pubjail: installing $APP_ID on $DEVICE"
  /usr/bin/python3 -I $ROOT/lib/run/emulator.py before $ADB $DEVICE $APP_ID || exit 1
  local out; out=$($ADB -s $DEVICE install -r -t $STATE/run.apk </dev/null 2>&1) || {
    [[ -z $ours && $out = *INSTALL_FAILED_UPDATE_INCOMPATIBLE* ]] && die "another app with the id $APP_ID is already on $DEVICE, so nothing was installed"
    [[ $out = *INSTALL_FAILED_UPDATE_INCOMPATIBLE* ]] && die "$APP_ID is already on $DEVICE with a different signing key, usually from a normal flutter run. To replace it and delete its data there, run: $ADB -s $DEVICE uninstall $APP_ID"
    die "could not install the app: ${${${(f)out}[-1]}//[^[:print:]]/}"
  }
  APP_ON=1; $ADB -s $DEVICE shell am force-stop $APP_ID </dev/null
  /usr/bin/python3 -I $ROOT/lib/run/emulator.py after $ADB $DEVICE $APP_ID || exit 1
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
  local uid; uid=$($ADB -s $DEVICE shell cmd package list packages -U $APP_ID </dev/null | tr -d '\r' | sed -n "s/^package:${APP_ID//./[.]} uid:\([0-9]*\)\$/\1/p")
  [[ $uid = <10000-> ]] || die "could not check who owns the app's debug connection"
  $ADB -s $DEVICE shell cat /proc/net/tcp /proc/net/tcp6 </dev/null | tr -d '\r' | awk -v p=$(printf ':%04X' $device_port) -v u=$uid '$4 == "0A" && substr($2, length($2) - 4) == p { n++; if ($8 != u) bad = 1 } END { exit !(n && !bad) }' || die "the app's debug connection does not belong to the app"
  HOST_PORT=$($ADB -s $DEVICE forward tcp:0 tcp:$device_port </dev/null)
  if [[ $HOST_PORT != <1024-65535> ]]; then HOST_PORT=; die "could not connect to the app"; fi

  jail /bin/sh -c 'rm -rf "$1/run" && mkdir -p "$1/run/sdk/platform-tools" && ln -s "$2/adb" "$1/run/sdk/platform-tools/adb" && for d in build-tools platforms licenses cmdline-tools; do ln -s "$3/$d" "$1/run/sdk/$d"; done' sh $X $ROOT/lib/run $SDK || die "could not prepare hot reload"
  print -r -- $DEVICE | put device; print -r -- $HOST_PORT | put port; print -r -- $APP_ID | put app
  $ADB -s $DEVICE shell getprop ro.product.model </dev/null | tr -cd 'A-Za-z0-9_\n' | put model
  for line in ro.hardware ro.product.cpu.abi ro.product.cpu.abilist ro.build.version.sdk ro.build.version.release; do
    print -r -- "[$line]: [$($ADB -s $DEVICE shell getprop $line </dev/null | tr -d '\r')]"
  done | put props
  $ADB -s $DEVICE logcat -v time --pid=$pid </dev/null 2>/dev/null > >(jail /bin/sh -c 'cat > "$1"' sh $X/run/log) &
  LOG_PID=$!
  APP_PORT=$HOST_PORT
  local -a command
  command=(/usr/bin/env ANDROID_HOME=$X/run/sdk NO_PROXY=127.0.0.1 no_proxy=127.0.0.1 flutter run -d $DEVICE --use-application-binary=$apk --no-dds --no-devtools "${OPTIONS[@]//$W/$P}")
  if [[ -t 0 ]]; then TTY=$(stty -g <&0); stty -icanon -echo min 1 time 0 <&0; fi
  KEYS=keys
  package $PYTHON -I $ROOT/lib/run/sync.py $W $P $X/copied.json "$(cat $STATE/hidden.json)" $command
}
