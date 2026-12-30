set -euo pipefail
python -m pip install --quiet pillow requests
python -u -B collect.py
python build.py Shore-1.0.apk
sdk=$(find "$ANDROID_HOME/build-tools" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -1)
"$sdk/apksigner" verify --verbose Shore-1.0.apk
"$sdk/aapt" dump badging Shore-1.0.apk
bytes=$(stat -c %s Shore-1.0.apk)
echo "APK_SIZE $bytes"
test "$bytes" -ge 94371840 && test "$bytes" -le 100000000
