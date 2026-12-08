#!/bin/sh
# Adds VHS Revive Studio to the application menu of the current user (no root needed).
# Run it again after moving the folder. Use --remove to uninstall the menu entry.
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICONS="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/256x256/apps"
if [ "$1" = "--remove" ]; then
    rm -f "$APPS/vhs-revive-studio.desktop" "$ICONS/vhs-revive-studio.png"
    echo "Menu entry removed."
    exit 0
fi
mkdir -p "$APPS" "$ICONS"
cp "$HERE/vhs-revive-studio.png" "$ICONS/vhs-revive-studio.png"
cat > "$APPS/vhs-revive-studio.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=VHS Revive Studio
GenericName=Video Restoration
Comment=Restore digitized VHS, S-VHS and Video8 tapes (SECAM, PAL, NTSC)
Exec="$HERE/vhs-revive-studio" %F
Icon=vhs-revive-studio
Terminal=false
Categories=AudioVideo;Video;AudioVideoEditing;
MimeType=video/mp4;video/x-msvideo;video/x-matroska;video/quicktime;video/mpeg;video/dvd;video/mp2t;video/x-flv;video/webm;
StartupWMClass=vhs-revive-studio
DESKTOP
chmod +x "$APPS/vhs-revive-studio.desktop"
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APPS" >/dev/null 2>&1
echo "VHS Revive Studio added to your application menu."
