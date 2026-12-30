set -euo pipefail
python -m pip install --quiet pillow requests
python -B -u collect.py
python build.py Together-1.0.apk
sdk=$(find "$ANDROID_HOME/build-tools" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -1)
"$sdk/apksigner" verify --verbose Together-1.0.apk
"$sdk/aapt" dump badging Together-1.0.apk
bytes=$(stat -c %s Together-1.0.apk)
echo "APK_SIZE $bytes"
test "$bytes" -ge 1 && test "$bytes" -le 30000000
