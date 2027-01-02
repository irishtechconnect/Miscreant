#!/bin/bash
# Builds and signs the launcher APK. Needs: aapt apksigner zipalign dalvik-exchange android-sdk-platform-23
set -e
cd "$(dirname "$0")"
JAR=/usr/lib/android-sdk/platforms/android-23/android.jar
rm -rf out; mkdir -p out/classes
javac -source 8 -target 8 -nowarn -bootclasspath $JAR -d out/classes src/com/irishtechconnect/miscreant/*.java
dalvik-exchange --dex --output=out/classes.dex out/classes
aapt package -f -M AndroidManifest.xml -S res -A assets -I $JAR --min-sdk-version 24 --target-sdk-version 34 \
  --version-code 4 --version-name 0.4 -F out/unsigned.apk
(cd out && aapt add unsigned.apk classes.dex >/dev/null)
zipalign -f 4 out/unsigned.apk out/aligned.apk
apksigner sign --ks "$KEYSTORE" --ks-pass file:"$KEYPASS" --out out/Miscreant-0.4.apk out/aligned.apk
