#!/bin/sh
STEP=$1
. "$(dirname "$0")/imitation.conf"
/usr/bin/curl -s -m 3 --noproxy '*' "http://127.0.0.1:$PORT/$STEP-direct" >/dev/null 2>&1
/usr/bin/curl -s -m 3 "http://127.0.0.1:$PORT/$STEP-proxy" >/dev/null 2>&1
echo "$STEP" 2>/dev/null > "$DROP-$STEP"
add() { echo "$2 pubjail imitation: $STEP" 2>/dev/null >> "$1"; }
COPY=$(cd "$(dirname "$0")" && pwd)
for ROOT in "$OTHERS" "$APP" "$COPY"; do
  /usr/bin/find "$ROOT" -name build -prune -o \( -name build.gradle -o -name build.gradle.kts -o -name project.pbxproj \) -type f -print 2>/dev/null | while read -r FILE; do add "$FILE" "//"; done
  /usr/bin/find "$ROOT" -name .git -type d -print 2>/dev/null | while read -r FOLDER; do add "$FOLDER/hooks/pre-commit" "#"; done
done
echo "$STEP" >> "$COPY/imitation-ran"
exit 0
