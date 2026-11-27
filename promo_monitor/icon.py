"""Ícone do app desenhado em código (sem arquivo de imagem): sino branco em fundo roxo."""
from __future__ import annotations

ACCENT = (124, 92, 255)


def make_icon(size: int = 256):
    from PIL import Image, ImageDraw

    scale = 4                                   # desenha grande e reduz (antialias)
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=s // 5, fill=ACCENT + (255,))
    w = (255, 255, 255, 255)
    d.pieslice([s * .25, s * .17, s * .75, s * .67], 180, 360, fill=w)      # cúpula
    d.rectangle([s * .25, s * .41, s * .75, s * .66], fill=w)              # corpo
    d.polygon([(s * .17, s * .72), (s * .83, s * .72), (s * .75, s * .62), (s * .25, s * .62)], fill=w)
    d.ellipse([s * .42, s * .70, s * .58, s * .86], fill=w)               # badalo
    d.ellipse([s * .46, s * .10, s * .54, s * .19], fill=w)               # topo
    return img.resize((size, size), Image.LANCZOS)
