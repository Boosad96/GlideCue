#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sdk="${ANDROID_HOME:?Set ANDROID_HOME to your Android SDK}"
tools="$sdk/build-tools/35.0.0"
jarfile="$sdk/platforms/android-35/android.jar"
work="$(mktemp -d)"
mkdir -p "$work"/{classes,dex,assets,gen} build
cp ../src/glidecue/brain.json "$work/assets/"
"$tools/aapt2" compile --dir res -o "$work/res.zip"
"$tools/aapt2" link -o "$work/base.apk" -I "$jarfile" --manifest AndroidManifest.xml -A "$work/assets" --java "$work/gen" "$work/res.zip"
javac -encoding UTF-8 --release 11 -cp "$jarfile" -d "$work/classes" "$work/gen/dev/glidecue/R.java" src/dev/glidecue/*.java
jar cf "$work/classes.jar" -C "$work/classes" .
"$tools/d8" --min-api 30 --lib "$jarfile" --output "$work/dex" "$work/classes.jar"
(cd "$work/dex" && zip -q "$work/base.apk" classes.dex)
"$tools/zipalign" -f 4 "$work/base.apk" "$work/aligned.apk"
# A disposable debug certificate only. No production signing material.
keytool -genkeypair -alias preview -keystore "$work/test.jks" -storepass android -keypass android -keyalg RSA -keysize 2048 -validity 90 -dname "CN=GlideCue local preview"
"$tools/apksigner" sign --ks "$work/test.jks" --ks-pass pass:android --out build/GlideCue-preview.apk "$work/aligned.apk"
"$tools/apksigner" verify --verbose build/GlideCue-preview.apk
"$tools/aapt2" dump badging build/GlideCue-preview.apk | head -10 || true
