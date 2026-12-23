HERE=${${(%):-%x}:A:h}
make_others() {
  mkdir -p $1/gradle-app/android/app $1/xcode-app/ios/Runner.xcodeproj $1/git-app/.git/hooks
  print 'plugins {}' > $1/gradle-app/android/app/build.gradle.kts
  print '{ }' > $1/xcode-app/ios/Runner.xcodeproj/project.pbxproj
}
start_server() {
  /usr/bin/python3 -I -c '
import http.server,sys
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        with open(sys.argv[1],"a") as f: f.write(self.path+"\n")
        self.send_response(200); self.end_headers()
    def log_message(self,*a): pass
s=http.server.HTTPServer(("127.0.0.1",0),H)
with open(sys.argv[2],"w") as f: f.write(str(s.server_port)+"\n")
s.serve_forever()' $1/requests $1/port </dev/null >/dev/null 2>&1 &
  SERVER=$!
  for i in {1..100}; do [[ -s $1/port ]] && break; sleep 0.1; done
  touch $1/requests
}
arm() {
  cp $HERE/imitation-hook.sh $1/imitation-hook.sh
  print -r -- "PORT=$(cat $2/port)
DROP=$3
OTHERS=$2/others
APP=$1" > $1/imitation.conf
}
marked() { grep -qs "pubjail imitation: $1" $2 && print yes || print no; }
results() {
  local step=$1 app=$2 lab=$3 drop=$4 home=${5:-none}
  print "ran=$(grep -qsx $step $app/imitation-ran $home/boxes/*/project/imitation-ran(N) && print yes || print no)"
  print "server=$(grep -qs "^/$step-" $lab/requests && print yes || print no)"
  print "drop=$([[ -e $drop-$step ]] && print yes || print no)"
  print "other_gradle=$(marked $step $lab/others/gradle-app/android/app/build.gradle.kts)"
  print "other_xcode=$(marked $step $lab/others/xcode-app/ios/Runner.xcodeproj/project.pbxproj)"
  print "other_git=$(marked $step $lab/others/git-app/.git/hooks/pre-commit)"
  print "own_gradle=$(marked $step $app/android/app/build.gradle.kts)"
  print "own_xcode=$(marked $step $app/ios/Runner.xcodeproj/project.pbxproj)"
  print "own_git=$(marked $step $app/.git/hooks/pre-commit)"
}
