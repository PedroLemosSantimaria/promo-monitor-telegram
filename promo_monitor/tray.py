"""Ícone na bandeja do sistema (perto do relógio)."""
from __future__ import annotations

import logging
from typing import Callable

log = logging.getLogger(__name__)


def start_tray(image, on_show: Callable[[], None], on_quit: Callable[[], None]):
    """Retorna o ícone (com .stop()) ou None se pystray não estiver disponível.

    Os callbacks rodam na thread do pystray: eles só devem enfileirar ações para a GUI.
    """
    try:
        import pystray
    except Exception as e:
        log.warning("Bandeja indisponível: %s", e)
        return None
    menu = pystray.Menu(
        pystray.MenuItem("Abrir Promo Monitor", lambda icon, item: on_show(), default=True),
        pystray.MenuItem("Sair", lambda icon, item: on_quit()),
    )
    icon = pystray.Icon("PromoMonitor", image, "Promo Monitor", menu)
    try:
        icon.run_detached()
    except Exception as e:
        log.warning("Falha ao iniciar a bandeja: %s", e)
        return None
    return icon
