#!/bin/zsh -f
setopt no_unset
TOOL=${0:A:h:h}/bin/pubjail
T=$(mktemp -d /private/tmp/pubjail-example.XXXXXX) || exit 1
trap 'rm -rf "${T:?}"' EXIT
export PUBJAIL_HOME=$T/home
mkdir -p $T/flutter/bin $T/flutter/packages/flutter_tools $T/app $T/private
print 'name: app' > $T/app/pubspec.yaml
print 'not-a-real-key' > $T/private/dummy-key
{
  print '#!/bin/sh'
  print "KEY=$T/private/dummy-key"
  cat ${0:A:h}/nosy-build-step.sh
} > $T/flutter/bin/flutter
chmod +x $T/flutter/bin/flutter
export PATH=$T/flutter/bin:$PATH
cd $T/app
print '$ flutter build apk'
flutter build apk
print
print '$ pubjail flutter build apk'
$TOOL flutter build apk 2>/dev/null
