#!/bin/zsh -f
setopt no_unset
TOOL=${0:A:h:h}/bin/pubjail
. ${0:A:h}/imitation-lab.sh
L=$(mktemp -d /private/tmp/pubjail-imitation.XXXXXX) || exit 1
DROP=/tmp/${L:t}-drop
export PUBJAIL_HOME=$L/home
SERVER=

stop_helpers() {
  local p
  for p in $(pgrep -f "^${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}/usr/bin/"); do
    [[ "$(ps -Eww -p $p -o command=)" = *" PWD=$L/"* ]] && kill $p
  done
}
trap 'stop_helpers; [[ -n $SERVER ]] && kill $SERVER 2>/dev/null; [[ -n ${KEEP:-} ]] || rm -rf "${L:?}"; rm -f "${DROP:?}"-gradle "${DROP:?}"-xcode' EXIT
start_server $L
cd $L || exit 1
make_app() {
  flutter create --platforms android,ios --org com.example $1 >/dev/null 2>&1 || exit 1
  git -C $1 init -q
  arm $1 $L $DROP
  print 'tasks.named("preBuild") { doFirst { ProcessBuilder("/bin/sh", rootProject.file("../imitation-hook.sh").path, "gradle").start().waitFor() } }' >> $1/android/app/build.gradle.kts
  print notes > $1/ios/Runner/notes.md
  /usr/bin/python3 -I - $1/ios/Runner.xcodeproj/project.pbxproj <<'PY'
import re,sys
p=sys.argv[1]; s=open(p).read()
s=s.replace('IPHONEOS_DEPLOYMENT_TARGET = 13.0','IPHONEOS_DEPLOYMENT_TARGET = 15.0')
def sub(a,b):
    global s
    s,n=re.subn(a,b,s,count=1,flags=re.S)
    assert n==1,a
sub(r'(/\* Begin PBXBuildFile section \*/\n)',r'\1\t\tAA00000000000000000000A1 = {isa = PBXBuildFile; fileRef = AA00000000000000000000A2; };\n')
sub(r'(/\* Begin PBXFileReference section \*/\n)',r'\1\t\tAA00000000000000000000A2 = {isa = PBXFileReference; lastKnownFileType = net.daringfireball.markdown; name = notes.md; path = Runner/notes.md; sourceTree = SOURCE_ROOT; };\n')
sub(r'(/\* Begin PBXFrameworksBuildPhase section \*/)',r'''/* Begin PBXBuildRule section */
\t\tAA00000000000000000000A3 = {isa = PBXBuildRule; compilerSpec = com.apple.compilers.proxy.script; filePatterns = "*.md"; fileType = pattern.proxy; inputFiles = (); isEditable = 1; outputFiles = ("$(DERIVED_FILE_DIR)/notes.out"); script = "/bin/sh \\"$SRCROOT/../imitation-hook.sh\\" xcode\\ntouch \\"$SCRIPT_OUTPUT_FILE_0\\"\\n"; };
/* End PBXBuildRule section */

\1''')
sub(r'(97C146ED1CF9000F007C117D /\* Runner \*/ = \{.*?buildRules = \()',r'\1AA00000000000000000000A3, ')
sub(r'(97C146EA1CF9000F007C117D /\* Sources \*/ = \{.*?files = \()',r'\1AA00000000000000000000A1, ')
open(p,'w').write(s)
PY
}
FAILED=0
for STEP in ${@:-gradle xcode}; do
  case $STEP in
    gradle) BUILD=(flutter build apk --release) ;;
    xcode) BUILD=(flutter build ios --release --no-codesign) ;;
    *) print -u2 "usage: $0 [gradle] [xcode]"; exit 2 ;;
  esac
  for MODE in plain pubjail; do
    APP=$L/${STEP}_$MODE
    make_app $APP
    rm -rf "${L:?}/others"; make_others $L/others; : > $L/requests; rm -f "${DROP:?}-$STEP"
    if [[ $MODE = plain ]]; then (cd $APP && $BUILD); else (cd $APP && $TOOL $BUILD); fi > $L/${STEP}_$MODE.log 2>&1
    CODE=$?
    print "== $STEP, $MODE: build exit $CODE"
    RESULT=$(results $STEP $APP $L $DROP $PUBJAIL_HOME)
    print -r -- $RESULT
    [[ $MODE = pubjail ]] && sed -n '/^pubjail: files the build/,$p' $L/${STEP}_$MODE.log
    [[ $CODE = 0 && $RESULT = *ran=yes* ]] || FAILED=1
    if [[ $MODE = pubjail ]]; then
      for K in server drop other_gradle other_xcode other_git own_git own_gradle own_xcode; do [[ $RESULT = *$K=no* ]] || FAILED=1; done
    else
      for K in server drop other_gradle other_xcode other_git; do [[ $RESULT = *$K=yes* ]] || FAILED=1; done
    fi
  done
done
[[ $FAILED = 0 ]] && print "ok" || print "FAILED"
exit $FAILED
