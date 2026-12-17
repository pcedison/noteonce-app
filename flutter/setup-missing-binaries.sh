#!/usr/bin/env bash
# Regenerate binary files not stored in this repo:
#   android/gradle/wrapper/gradle-wrapper.jar
#   android/app/src/main/res/mipmap-*/ic_launcher.png (5 files)
#   ios/Runner/Assets.xcassets/**/ *.png (18 files)
# Run once after cloning, before the first build:
#   cd flutter && bash setup-missing-binaries.sh
set -euo pipefail

cd "$(dirname "$0")"

if ! command -v flutter >/dev/null 2>&1; then
  echo "error: flutter not found in PATH. Install Flutter first: https://docs.flutter.dev/get-started/install" >&2
  exit 1
fi

# Preserve hand-written sources: flutter create may overwrite templates.
BACKUP="$(mktemp -d)"
trap 'rm -rf "$BACKUP"' EXIT
for p in lib test pubspec.yaml pubspec.lock README.md analysis_options.yaml setup-missing-binaries.sh; do
  [ -e "$p" ] && cp -R "$p" "$BACKUP/"
done

flutter create --platforms=android,ios --project-name noteonce .

# Restore hand-written sources over any regenerated templates.
for p in lib test pubspec.yaml pubspec.lock README.md analysis_options.yaml setup-missing-binaries.sh; do
  if [ -e "$BACKUP/$p" ]; then
    rm -rf "$p"
    cp -R "$BACKUP/$p" "$p"
  fi
done

missing=0
for f in \
  android/gradle/wrapper/gradle-wrapper.jar \
  android/app/src/main/res/mipmap-mdpi/ic_launcher.png \
  android/app/src/main/res/mipmap-hdpi/ic_launcher.png \
  android/app/src/main/res/mipmap-xhdpi/ic_launcher.png \
  android/app/src/main/res/mipmap-xxhdpi/ic_launcher.png \
  android/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png; do
  if [ ! -f "$f" ]; then echo "still missing: $f" >&2; missing=1; fi
done
ios_pngs="$(find ios/Runner/Assets.xcassets -name '*.png' | wc -l | tr -d ' ')"
echo "iOS icon PNGs present: $ios_pngs (expected 18)"
[ "$ios_pngs" -ge 18 ] || missing=1
[ "$missing" -eq 0 ] || { echo "setup incomplete; check flutter create output above." >&2; exit 1; }

echo "Done. Next: flutter pub get && flutter test && flutter build apk --debug"
