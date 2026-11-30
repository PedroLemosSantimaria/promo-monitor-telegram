#!/usr/bin/env sh
# Remove o Promo Monitor. Use --tudo para apagar também alertas e login salvo.
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}"
rm -f "$HOME/.local/bin/promo-monitor" \
      "$DATA/applications/promo-monitor.desktop" \
      "$DATA/icons/hicolor/256x256/apps/promo-monitor.png" \
      "$CONF/autostart/promo-monitor.desktop"
rm -rf "$HOME/.local/lib/promo-monitor"
if [ "$1" = "--tudo" ]; then
    rm -rf "$HOME/.promo_monitor"
    command -v secret-tool >/dev/null 2>&1 && {
        secret-tool clear service PromoMonitor username session 2>/dev/null
        secret-tool clear service PromoMonitor username api_hash 2>/dev/null
    }
    echo "Promo Monitor removido, junto com alertas e login salvos."
else
    echo "Promo Monitor removido. Seus alertas ficaram em ~/.promo_monitor (use --tudo para apagar)."
fi
