#!/bin/sh
ADB=$1; E=$2; APP=$3; SERVE='import socket,sys
s=socket.socket(); s.bind(("127.0.0.1",0)); s.listen(20); s.settimeout(120); print(s.getsockname()[1],flush=True)
try:
    while 1: c=s.accept()[0]; c.sendall(b"DUMMY"); c.close()
except OSError: pass'
F=$(mktemp); python3 -c "$SERVE" > "$F" 2>/dev/null & S=$!; sleep 2; PORT=$(cat "$F"); rm -f "$F"
U=$("$ADB" -s "$E" shell cmd package list packages -u -U "$APP" | tr -d '\r' | sed -n 's/.*uid://p' | head -1); [ -n "$U" ] || U=10999
"$ADB" -s "$E" root > /dev/null; sleep 3; "$ADB" -s "$E" wait-for-device; bad=0
try() { "$ADB" -s "$E" shell "su $1,$1,3003 sh -c 'sleep 1 | nc -w 3 $2 $3 >/dev/null 2>&1 && echo open || echo closed'" | tr -d '\r'; }
check() { if [ "$2" = "$3" ]; then echo "ok    $1"; else echo "FAIL  $1: $3"; bad=1; fi; }
check "emulator: a program outside the block reaches a dummy server on this computer" open "$(try 2000 10.0.2.2 "$PORT")"
check "emulator: the app that pubjail started does not" closed "$(try "$U" 10.0.2.2 "$PORT")"
D=$("$ADB" -s "$E" shell cmd package list packages -U com.android.providers.downloads | tr -d '\r' | sed -n 's/^package:com.android.providers.downloads uid://p' | head -1)
check "emulator: nor does the download service" closed "$(try "$D" 10.0.2.2 "$PORT")"
check "emulator: nor adb on this computer" closed "$(try "$U" 10.0.2.2 5037)"
check "emulator: nor adb in the emulator" closed "$(try "$U" 127.0.0.1 5555)"
check "emulator: a broadcast from the app does not leave the emulator" 1 "$("$ADB" -s "$E" shell iptables -S OUTPUT | grep -c -- "-d 255.255.255.255/32 -m owner --uid-owner 10000-4294967294 -j REJECT")"
check "emulator: the app is removed after you quit" 0 "$("$ADB" -s "$E" shell cmd package list packages "$APP" | grep -c "package:$APP")"
"$ADB" -s "$E" unroot > /dev/null; kill $S; exit $bad
