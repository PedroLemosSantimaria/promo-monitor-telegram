#!/usr/bin/env sh
# Instala o Promo Monitor só para o seu usuário (não precisa de sudo).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
APP_DIR="$HOME/.local/lib/promo-monitor"
BIN_DIR="$HOME/.local/bin"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"

mkdir -p "$APP_DIR" "$BIN_DIR" "$DATA/applications" "$DATA/icons/hicolor/256x256/apps"
install -m 755 "$HERE/PromoMonitor" "$APP_DIR/PromoMonitor"
install -m 644 "$HERE/promo-monitor.png" "$DATA/icons/hicolor/256x256/apps/promo-monitor.png"
install -m 755 "$HERE/uninstall.sh" "$APP_DIR/uninstall.sh"
ln -sf "$APP_DIR/PromoMonitor" "$BIN_DIR/promo-monitor"

cat > "$DATA/applications/promo-monitor.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Promo Monitor
Comment=Alertas em tempo real de promoções do Telegram
Exec=$APP_DIR/PromoMonitor
Icon=promo-monitor
Terminal=false
Categories=Network;Utility;
StartupWMClass=PromoMonitor
DESKTOP

command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$DATA/applications" >/dev/null 2>&1 || true
command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q "$DATA/icons/hicolor" >/dev/null 2>&1 || true

echo ""
echo "✅ Promo Monitor instalado!"
echo "   Abra pelo menu de aplicativos (\"Promo Monitor\") ou rode: promo-monitor"
echo "   Para desinstalar: $APP_DIR/uninstall.sh"
case ":$PATH:" in *":$BIN_DIR:"*) ;; *) echo "   (Obs: $BIN_DIR não está no seu PATH; use o menu de aplicativos.)";; esac
