BAD=0
good() { print -r -- "  ok    ${(V)1}"; }
bad() { print -r -- "  FIX   ${(V)1}"; print -r -- "        ${(V)2}"; BAD=1; }
note() { print -r -- "  note  ${(V)1}"; }

BASICS=0; ANDROID=0; IPHONE=0
print "Basics"
if xcode-select -p >/dev/null 2>&1 && /usr/bin/python3 -I -c '' 2>/dev/null; then good "Apple command line tools"
else bad "Apple command line tools are missing" "Run: xcode-select --install"; fi
if /usr/bin/sandbox-exec -p '(version 1)(allow default)' /usr/bin/true 2>/dev/null; then good "macOS sandbox"
else bad "the macOS sandbox does not start" "Run pubjail from a normal Terminal window, not from inside another sandboxed app"; fi
if [[ -n $FLUTTER ]]; then
  FLUTTER=${FLUTTER:h:h}
  if [[ -d $FLUTTER/packages/flutter_tools ]]; then
    FV=$(sed -n 's/.*"frameworkVersion": *"\([^"]*\)".*/\1/p' $FLUTTER/bin/cache/flutter.version.json 2>/dev/null)
    good "Flutter ${FV:-(version unknown)} at $FLUTTER"
  else bad "flutter on your PATH is a launcher, not a Flutter folder" "Put the real Flutter's bin folder first on your PATH"; fi
else bad "Flutter is not on your PATH" "Install it from https://docs.flutter.dev/get-started, then add its bin folder to your PATH"; fi
FREE=$(df -g $W | awk 'NR == 2 {print $4}')
if [[ $FREE = <-> ]] && (( FREE < 10 )); then bad "only $FREE GB of disk space is free" "Free up space; a first build can take several GB"
else good "$FREE GB of disk space free"; fi
if [[ -e $BASE/state/swap ]]; then bad "a previous build did not restore android/gradlew in $(cat $BASE/state/swap/project 2>/dev/null)" "Put $BASE/state/swap/gradlew back there, then delete $BASE/state/swap"; fi
if [[ -e $BASE/state/lock ]]; then
  OLD=$(cat $BASE/state/lock/pid 2>/dev/null)
  if [[ -n $OLD ]] && kill -0 $OLD 2>/dev/null; then note "a pubjail build is running (pid $OLD)"
  else bad "a previous build was interrupted" "Delete $BASE/state/lock"; fi
fi
if [[ -f $BASE/allow.txt ]]; then
  WRONG=$(grep -vE '^[[:space:]]*(#.*)?$|^[[:space:]]*[a-z0-9-]+(\.[a-z0-9-]+)+[[:space:]]*$' $BASE/allow.txt | head -3 | paste -sd, -)
  if [[ -n $WRONG ]]; then bad "these lines in $BASE/allow.txt are not site names: $WRONG" "Use one lowercase name per line, such as example.com, without https:// or a path"
  else good "your own allowed sites: $(grep -cE '^[[:space:]]*[a-z0-9]' $BASE/allow.txt)"; fi
fi
if [[ -f pubspec.yaml ]]; then
  PLUGINS=$(/usr/bin/python3 -I $ROOT/lib/notice.py $W 2>/dev/null | sed -n 's/^pubjail: WARNING: your editor runs these packages outside pubjail.*: //p')
  [[ -z $PLUGINS ]] || note "your editor runs these packages outside pubjail, because analysis_options.yaml names them: $PLUGINS"
fi
if [[ $OSTYPE = darwin* ]]; then
  FOUND=(); LISTS=(); MORE=(); TOPS=($W $PWD)
  for D in $TOPS; do
    while true; do
      [[ ! -f $D/WORKSPACE || ! -e $D/dart/config/ide/flutter.json ]] || FOUND+=${D%/}/dart/config/ide/flutter.json
      [[ ! -d $D/.jiri_root ]] || FOUND+=${D%/}/.jiri_root
      [[ ! -e $D/.dart_code/autolaunch.json && ! -L $D/.dart_code/autolaunch.json ]] || LISTS+=${D%/}/.dart_code/autolaunch.json
      [[ $D != / ]] || break
      D=${D:h}
    done
  done
  MORE=(${(0)"$(/usr/bin/python3 -I -c '
import os,re,sys
todo=sys.argv[1:]; tops=set(todo); seen=0; found=[]; copies=[]; above=set()
START=("analyzerPath","analyzerVmAdditionalArgs","analyzerVmServicePort","env","sdkPath","flutterSdkPath","getDartSdkCommand","getFlutterSdkCommand")
def named(path):
    try:
        if not os.path.isfile(path): return []
        with open(path,"rb") as f: text=f.read().replace(b"\0",b"")
        text=re.sub(rb"\\u00([0-9A-Fa-f]{2})",lambda m:bytes([int(m[1],16)]),text)
        names=["dart."+n for n in START if b"\"dart."+n.encode()+b"\"" in text]; return ["s"+", ".join(names)+"\t"]*bool(names)+["r"]*(b"editor.rename.enablePreview" in text)
    except OSError: return []
def settings(d):
    path=os.path.join(d,".vscode/settings.json")
    found.extend(k+path for k in named(path))
for d in tops:
    while d!=os.path.dirname(d): d=os.path.dirname(d); above.add(d)
for d in sorted(above-tops): settings(d)
for d in todo:
    seen+=1
    if seen>20000: found.append("more"); break
    if os.path.basename(d)==".dart_code" and os.path.lexists(d+"/autolaunch.json"): found.append("l"+d+"/autolaunch.json")
    settings(d)
    if d in tops or os.path.lexists(d+"/pubspec.yaml"):
        for n in (".flutter","vendor/flutter","bin/flutter"):
            path=os.path.join(d,n)
            if os.path.lexists(path) and not any(path.startswith(c+"/") for c in copies): copies.append(path); found.append("f"+path)
    try: todo+=sorted(e.path for e in os.scandir(d) if e.is_dir(follow_symlinks=False))
    except OSError: pass
sys.stdout.write("\0".join(found))' ${(u)TOPS} 2>/dev/null)"})
  [[ ${MORE[-1]-} != more ]] || { MORE[-1]=(); note "only the first 20000 folders of this project were searched for files that change what VS Code starts"; }
  for D in ${(u)${(M)MORE:#f*}#f}; do note "unless dart.flutterSdkPath is in your VS Code settings, VS Code can use $D as Flutter, and then nothing in it runs in pubjail"; done
  for D in ${(u)${(M)MORE:#s*}#s}; do note "${D#*$'\t'} names ${D%%$'\t'*}. If you open its folder in VS Code and trust it, that is used instead of your own setting, and the analysis can run outside pubjail"; done
  for D in ${(u)${(M)MORE:#r*}#r}; do note "$D names editor.rename.enablePreview. If it is off, a rename in VS Code changes other files without asking you"; done
  LISTS+=(${${(M)MORE:#l*}#l})
  for D in ${(u)LISTS}; do note "VS Code starts the programs listed in $D by itself once you trust its folder, and they run outside pubjail"; done
  for D in ${(u)FOUND}; do note "because of $D, VS Code can use another Flutter or Dart for this project, also when dart.flutterSdkPath is in your settings, and then nothing in it runs in pubjail"; done
fi
(( BAD )) || BASICS=1

BAD=0
print "\nAndroid"
if [[ -x $STUDIO_JAVA/bin/java ]]; then good "Java at $STUDIO_JAVA"
else bad "Android Studio is not in /Applications, and JAVA_HOME has no Java" "Install Android Studio from https://developer.android.com/studio"; fi
if [[ -d $SDK ]]; then
  for D in platform-tools build-tools platforms; do
    F=($SDK/$D/*(N))
    if (( $#F )); then good "Android SDK $D"; else bad "Android SDK $D is missing in $SDK" "Android Studio > Settings > Android SDK"; fi
  done
  if [[ -s $SDK/licenses/android-sdk-license ]]; then good "Android SDK licenses"
  else bad "Android SDK licenses are not accepted" "Run: flutter doctor --android-licenses"; fi
else bad "no Android SDK at $SDK" "Open Android Studio once to install it, or set ANDROID_HOME"; fi
(( BAD )) || ANDROID=1

BAD=0
print "\niPhone"
XCODE=$(xcode-select -p 2>/dev/null); XCODE=${XCODE:A}; [[ $XCODE = *.app/Contents/Developer ]] && XCODE=${XCODE%/Contents/Developer} || XCODE=/Applications/Xcode.app
if [[ -d $XCODE ]]; then
  if XV=$(DEVELOPER_DIR=$XCODE/Contents/Developer xcodebuild -version 2>/dev/null); then
    XV=${${(f)XV}[1]}
    if (( ${${XV#Xcode }%%.*} >= 27 )); then good "$XV"; else bad "$XV is too old for iPhone builds in pubjail" "Install Xcode 27 or newer"; fi
    if [[ $(xcode-select -p 2>/dev/null) = $XCODE/* ]]; then good "Xcode is selected"
    else bad "another copy of the developer tools is selected" "Run: sudo xcode-select -s $XCODE"; fi
    if [[ -f ios/Runner.xcodeproj/project.pbxproj && $XV = "Xcode "<27-> ]] || [[ -f ios/Runner.xcodeproj/project.pbxproj && $XV = "Xcode "<27->.* ]]; then
      LOW=$(grep -oE 'IPHONEOS_DEPLOYMENT_TARGET = [0-9]+' ios/Runner.xcodeproj/project.pbxproj | awk '$3 < 15 {print $3}' | sort -n | head -1)
      if [[ -n $LOW ]]; then bad "this project supports iOS $LOW, and $XV needs 15 or later" "Set IPHONEOS_DEPLOYMENT_TARGET to 15.0 in ios/Runner.xcodeproj/project.pbxproj"; fi
    fi
  else bad "Xcode is not ready" "Open Xcode once and accept its license"; fi
  if [[ -f ios/Podfile ]] && ! PATH=/opt/homebrew/bin:/usr/bin:/bin whence -p pod >/dev/null; then bad "this project uses CocoaPods, which is missing" "Run: brew install cocoapods"; fi
else bad "Xcode is not at $XCODE" "Install it from the App Store"; fi
(( BAD )) || IPHONE=1
print
if (( ! BASICS )); then print "Not ready: fix the basics first."; exit 1; fi
print "Android builds: $((( ANDROID )) && print ready || print 'not ready')"
print "iPhone builds:  $((( IPHONE )) && print ready || print 'not ready')"
(( ANDROID || IPHONE )); exit $?
