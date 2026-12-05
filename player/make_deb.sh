#!/bin/bash
# Builds a Linux package from dist/PlayHavenArcade:  bash player/make_deb.sh 1.0.0
# Installs to /opt/playhaven-arcade, adds the command `playhaven-arcade` and an entry in the applications menu.
# The player's data lives in ~/.local/share/playhaven-arcade, which install, update and removal never touch.
set -euo pipefail
VERSION="${1:-0.0.0}"
VERSION="${VERSION#v}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PKG="$ROOT/build/deb/playhaven-arcade_${VERSION}_amd64"

rm -rf "$PKG"
mkdir -p "$PKG/DEBIAN" "$PKG/opt" "$PKG/usr/bin" "$PKG/usr/share/applications"
cp -a "$ROOT/dist/PlayHavenArcade" "$PKG/opt/playhaven-arcade"

cat > "$PKG/DEBIAN/control" <<EOF
Package: playhaven-arcade
Version: $VERSION
Section: games
Priority: optional
Architecture: amd64
Maintainer: PlayHaven Arcade
Depends: libtk8.6 | tk
Description: Three AI mini games in one retro arcade
 Midnight Mansion, Fridge Wars and Quiz Showdown. Everything runs on your own computer.
EOF

cat > "$PKG/usr/bin/playhaven-arcade" <<'EOF'
#!/bin/sh
exec /opt/playhaven-arcade/PlayHavenArcade "$@"
EOF
chmod 755 "$PKG/usr/bin/playhaven-arcade"

cat > "$PKG/usr/share/applications/playhaven-arcade.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=PlayHaven Arcade
Comment=Three AI mini games in one arcade
Exec=/usr/bin/playhaven-arcade
Terminal=false
Categories=Game;
EOF

mkdir -p "$ROOT/dist"
dpkg-deb --build --root-owner-group "$PKG" "$ROOT/dist/playhaven-arcade_${VERSION}_amd64.deb"
echo "Built dist/playhaven-arcade_${VERSION}_amd64.deb"
