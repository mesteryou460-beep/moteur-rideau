#!/bin/bash
# Builds apk/Moteur-rideau.apk, the file people install.
# Tools, on Ubuntu: apt-get install aapt apksigner zipalign android-sdk-platform-23 dalvik-exchange default-jdk-headless python3
# Signing: CLE = path of the key file (.jks), MDP = its password. Always the same key, or phones refuse the update.
set -euo pipefail
cd "$(dirname "$0")"
VERSION=1.1   # shown to people
CODE=2        # +1 for every new version
JAR=${JAR:-/usr/lib/android-sdk/platforms/android-23/android.jar}
rm -rf sortie/tmp && mkdir -p apk sortie/tmp/{gen,plus,classes}
python3 preparer.py "$VERSION" sortie/tmp/assets
aapt package -f -m -J sortie/tmp/gen -M AndroidManifest.xml -S res -A sortie/tmp/assets -I "$JAR" -F sortie/tmp/base.apk \
  --min-sdk-version 23 --target-sdk-version 35 --version-code $CODE --version-name $VERSION -0 arsc
javac --release 8 -Xlint:-options -encoding UTF-8 -classpath "$JAR" -d sortie/tmp/plus $(find plus -name '*.java')
javac --release 8 -Xlint:-options -encoding UTF-8 -classpath "$JAR:sortie/tmp/plus" -d sortie/tmp/classes $(find src sortie/tmp/gen -name '*.java')
dalvik-exchange --dex --output=sortie/tmp/classes.dex sortie/tmp/classes
(cd sortie/tmp && aapt add base.apk classes.dex >/dev/null)
zipalign -f -p 4 sortie/tmp/base.apk sortie/tmp/aligne.apk
OUT=apk/Moteur-rideau.apk
apksigner sign --ks "$CLE" --ks-pass env:MDP --min-sdk-version 23 --out "$OUT" sortie/tmp/aligne.apk
rm -f "$OUT.idsig"
apksigner verify --min-sdk-version 23 "$OUT"
echo "$OUT version $VERSION, $(stat -c %s "$OUT") octets, sha256 $(sha256sum "$OUT" | cut -c1-64)"
