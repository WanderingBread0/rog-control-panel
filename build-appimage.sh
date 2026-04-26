#!/bin/bash
set -euo pipefail

APPNAME="ROG-Control-Panel"
BINARY="rog-control-panel"

echo "==> Building with PyInstaller..."
~/.local/bin/pyinstaller \
    --onefile \
    --windowed \
    --name "$BINARY" \
    --clean \
    src/main.py

echo "==> Creating AppDir..."
rm -rf AppDir
mkdir -p AppDir/usr/bin AppDir/usr/share/applications AppDir/usr/share/icons/hicolor/256x256/apps

cp "dist/$BINARY"              AppDir/usr/bin/
cp rog-control-panel.desktop   AppDir/usr/share/applications/
cp rog-control-panel.desktop   AppDir/

# Use a bundled icon if available, otherwise copy a system fallback
if [[ -f assets/rog-control-panel.png ]]; then
    cp assets/rog-control-panel.png AppDir/usr/share/icons/hicolor/256x256/apps/
    cp assets/rog-control-panel.png AppDir/
else
    # Grab any available battery icon as placeholder
    ICON=$(find /usr/share/icons -name "battery*.png" 2>/dev/null | head -1)
    if [[ -n "$ICON" ]]; then
        cp "$ICON" AppDir/rog-control-panel.png
    fi
fi

cat > AppDir/AppRun <<'EOF'
#!/bin/bash
exec "$APPDIR/usr/bin/rog-control-panel" "$@"
EOF
chmod +x AppDir/AppRun

echo "==> Downloading appimagetool..."
if [[ ! -f appimagetool-x86_64.AppImage ]]; then
    wget -q --show-progress \
        "https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage" \
        -O appimagetool-x86_64.AppImage
    chmod +x appimagetool-x86_64.AppImage
fi

echo "==> Building AppImage..."
ARCH=x86_64 ./appimagetool-x86_64.AppImage AppDir "${APPNAME}-x86_64.AppImage"

echo ""
echo "Done: ${APPNAME}-x86_64.AppImage"
echo "Mark executable and run: chmod +x ${APPNAME}-x86_64.AppImage && ./${APPNAME}-x86_64.AppImage"
