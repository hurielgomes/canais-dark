"""Encerramento (cartão de comentário + 'Siga o Canal') e marca d'água, desenhados com PIL na fonte do kit."""
from __future__ import annotations
from pathlib import Path

W, H = 1080, 1920
ESCURO, BRANCO, AMARELO = (42, 31, 61, 255), (255, 255, 255, 255), (255, 210, 31, 255)
BARRAS = [(255, 215, 122, 255), (255, 179, 199, 255), (160, 232, 175, 255)]


def _fonte(caminho, tam):
    from PIL import ImageFont
    return ImageFont.truetype(str(caminho), tam)


def _circulo(logo, lado):
    from PIL import Image, ImageDraw
    if logo and Path(logo).is_file():
        im = Image.open(logo).convert("RGBA"); w, h = im.size; s = min(w, h)
        im = im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s)).resize((lado, lado), Image.Resampling.LANCZOS)
    else:
        im = Image.new("RGBA", (lado, lado), (90, 160, 255, 255))
    m = Image.new("L", (lado * 4, lado * 4), 0); ImageDraw.Draw(m).ellipse((0, 0, lado * 4 - 1, lado * 4 - 1), fill=255)
    im.putalpha(m.resize((lado, lado), Image.Resampling.LANCZOS))
    return im


def _quebrar(draw, texto, fonte, largura):
    linhas, atual = [], ""
    for p in texto.split():
        t = (atual + " " + p).strip()
        if draw.textlength(t, font=fonte) <= largura or not atual: atual = t
        else: linhas.append(atual); atual = p
    return linhas + ([atual] if atual else [])


def _sombra(im, caixa, raio, desloc=10, blur=14, alpha=90):
    from PIL import Image, ImageDraw, ImageFilter
    cam = Image.new("RGBA", im.size, (0, 0, 0, 0))
    x0, y0, x1, y1 = caixa
    ImageDraw.Draw(cam).rounded_rectangle((x0, y0 + desloc, x1, y1 + desloc), raio, fill=(0, 0, 0, alpha))
    im.alpha_composite(cam.filter(ImageFilter.GaussianBlur(blur)))


def gerar_cartao(destino, tamanho, fonte, nome, logo, pergunta, hashtags):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # ---- cartão de comentário
    caixa = (70, 230, 1010, 520)
    _sombra(im, caixa, 34)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle(caixa, 34, fill=BRANCO, outline=ESCURO, width=5)
    im.alpha_composite(_circulo(logo, 132), (caixa[0] + 40, caixa[1] + 40))
    f = _fonte(fonte, 66); linhas = _quebrar(d, pergunta, f, caixa[2] - caixa[0] - 260)[:2]
    y = caixa[1] + 40 + (146 - len(linhas) * 76) // 2 + 6
    for l in linhas:
        d.text((caixa[0] + 210, y), l, font=f, fill=ESCURO); y += 76
    d.text((caixa[0] + 40, caixa[3] - 70), "comentar...", font=_fonte(fonte, 40), fill=(150, 142, 165, 255))
    # ---- barras com as hashtags (levemente tortas, como num feed)
    pos = [(105, 585, -2.6), (150, 745, 2.2), (120, 905, -1.6)]
    for tag, cor, (x, yb, ang) in zip(hashtags, BARRAS, pos):
        fb = _fonte(fonte, 76); lw = int(d.textlength(tag, font=fb)) + 120
        barra = Image.new("RGBA", (lw, 128), (0, 0, 0, 0)); bd = ImageDraw.Draw(barra)
        bd.rounded_rectangle((0, 0, lw - 1, 127), 30, fill=cor, outline=ESCURO, width=5)
        bd.text((lw // 2, 66), tag, font=fb, fill=ESCURO, anchor="mm")
        barra = barra.rotate(ang, resample=Image.Resampling.BICUBIC, expand=True)
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.paste(Image.new("RGBA", barra.size, (0, 0, 0, 70)), (x, yb + 8), barra.split()[3])
        from PIL import ImageFilter
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8))); im.alpha_composite(barra, (x, yb))
    # ---- "Siga o <Canal>" + logo, embaixo
    a, b = "Siga o ", nome; d = ImageDraw.Draw(im); lado = 140
    for tam in range(104, 40, -4):                                         # o nome do canal pode ser longo: reduz até caber
        fs = _fonte(fonte, tam); wa, wb = d.textlength(a, font=fs), d.textlength(b, font=fs)
        total = lado + 24 + wa + wb
        if total <= W - 110: break
    x0 = (W - total) / 2; yc = 1690
    im.alpha_composite(_circulo(logo, lado), (int(x0), int(yc - lado / 2)))
    tx = x0 + lado + 24
    for txt, cor, xx in ((a, BRANCO, tx), (b, AMARELO, tx + wa)):
        d.text((xx, yc), txt, font=fs, fill=cor, anchor="lm", stroke_width=max(5, tam // 12), stroke_fill=(36, 24, 48, 255))
    if tamanho != (W, H): im = im.resize(tamanho, Image.Resampling.LANCZOS)
    im.save(destino); return destino


def gerar_marca(destino, tamanho, logo, pct=10.0, opacidade=.22, posicao="inferior_direita"):
    from PIL import Image
    w, h = tamanho; lado = max(24, int(w * pct / 100)); mg = int(w * .03)
    im = Image.new("RGBA", tamanho, (0, 0, 0, 0)); c = _circulo(logo, lado)
    c.putalpha(c.split()[3].point(lambda v: int(v * max(.05, min(1, opacidade)))))
    x = mg if "esquerda" in posicao else w - lado - mg
    y = mg + 20 if "superior" in posicao else h - lado - mg - 60
    im.alpha_composite(c, (x, y)); im.save(destino); return destino
