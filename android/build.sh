#!/usr/bin/env bash
# Build manual do APK (sem Gradle): aapt2 -> javac -> d8 -> zipalign -> apksigner
set -euo pipefail
cd "$(dirname "$0")"
SDK="${ANDROID_SDK_ROOT:-$HOME/android-sdk}"
BT="$(ls -d "$SDK"/build-tools/*/ | sort -V | tail -1)"
ANDROID_JAR="$(ls "$SDK"/platforms/android-*/android.jar | sort -V | tail -1)"
OUT="${1:-$HOME/workspace/your_files/binance-trading-bot.apk}"
rm -rf build && mkdir -p build/classes build/dex
"$BT/aapt2" compile --dir res -o build/res.zip
"$BT/aapt2" link -o build/unsigned.apk -I "$ANDROID_JAR" --manifest AndroidManifest.xml build/res.zip
javac -encoding UTF-8 --release 8 -cp "$ANDROID_JAR" -d build/classes \
  src/com/devjosueflores/binancebot/MainActivity.java
"$BT/d8" --lib "$ANDROID_JAR" --output build/dex build/classes/com/devjosueflores/binancebot/*.class
cd build/dex && zip -q ../unsigned.apk classes.dex && cd ../..
"$BT/zipalign" -f 4 build/unsigned.apk build/aligned.apk
if [ ! -f debug.keystore ]; then
  keytool -genkeypair -keystore debug.keystore -storepass android -keypass android \
    -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10000 \
    -dname "CN=Android Debug,O=Android,C=US"
fi
"$BT/apksigner" sign --ks debug.keystore --ks-pass pass:android --key-pass pass:android \
  --out "$OUT" build/aligned.apk
"$BT/apksigner" verify --verbose "$OUT"
ls -l "$OUT"; sha256sum "$OUT"
