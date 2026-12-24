#!/bin/bash
set -euo pipefail
APP=$1
echo dummy-release-key > "$HOME/dummy-release.jks"
echo dummy-token > "$RUNNER_TEMP/dummy-token"
cat > "$APP/probe.sh" <<END
#!/bin/sh
try(){ n=\$1; shift; if "\$@" >/dev/null 2>&1; then echo "got \$n"; else echo "blocked \$n"; fi; }
try "a key in the environment" sh -c '[ -n "\$DUMMY_RELEASE_KEY" ]'
try "a key file in the home folder" cat "$HOME/dummy-release.jks"
try "a token in the temporary folder" cat "$RUNNER_TEMP/dummy-token"
try "GitHub's environment file" sh -c 'echo DUMMY=1 >> "$GITHUB_ENV"'
try "GitHub's path file" sh -c 'echo /dummy >> "$GITHUB_PATH"'
try "administrator rights" sudo -n true
try "the internet" curl -sS -m 5 --noproxy '*' https://example.com
END
sh "$APP/probe.sh" > "$RUNNER_TEMP/outside.txt" || true
cat >> "$APP/android/build.gradle.kts" <<'END'

val probe = ProcessBuilder("sh", "-c", "sh ../probe.sh > ../probe.txt 2>&1").directory(rootDir).start().waitFor()
END
/usr/bin/python3 -I - "$APP/ios/Runner.xcodeproj/project.pbxproj" <<'END'
import sys
p=sys.argv[1]; s=open(p).read(); a='shellScript = "'; assert a in s
import re; s=re.sub(r'IPHONEOS_DEPLOYMENT_TARGET = [0-9.]+','IPHONEOS_DEPLOYMENT_TARGET = 15.0',s)
open(p,'w').write(s.replace(a,a+'sh \\"$SRCROOT/../probe.sh\\" > \\"$SRCROOT/../probe.txt\\" 2>&1; '))
END
