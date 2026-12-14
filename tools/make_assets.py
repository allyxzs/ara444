#!/usr/bin/env python3
"""print.png e demo.gif 820×460 do ARA 444 Farol (PIL, determinístico).

Cena: farol listrado sobre rochas à noite, feixe girando e acendendo as
luzes dos sinais; à direita, o livro do faroleiro com os turnos da demo.
Os números vêm do próprio núcleo (src/farol.py), não são digitados aqui.
"""

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))
import farol  # noqa: E402

L, A = 820, 460
CORES = {"metricas": (232, 163, 61), "traces": (94, 200, 180),
         "logs": (232, 220, 192), "health": (143, 209, 79),
         "correlacao": (232, 106, 94)}
HORAS = {"metricas": "18h00", "traces": "20h00", "logs": "22h00",
         "health": "00h00", "correlacao": "02h00"}
# luzes na costa: (x, y, categoria, rótulo, forte)
LUZES = [
    (300, 150, "metricas", "contador", True),
    (392, 205, "traces", "span", True),
    (428, 122, "logs", "log estruturado", True),
    (338, 268, "health", "/readyz", True),
    (446, 292, "correlacao", "X-Request-ID", True),
    (262, 322, "logs", "print", False),
    (430, 352, "metricas", "/metrics", True),
    (466, 196, "health", "/health", False),
]
LAMPADA = (132, 128)


def fonte(tamanho, negrito=False, serifada=True):
    candidatos = []
    if serifada:
        candidatos = ["/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
                      if negrito else
                      "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"]
    else:
        candidatos = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
                      if negrito else
                      "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                      "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]
    for caminho in candidatos:
        if Path(caminho).exists():
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def fmt(v):
    return f"{v:.1f}".replace(".", ",")


def cena(angulo_graus, relatorio):
    img = Image.new("RGB", (L, A), (11, 21, 38))
    d = ImageDraw.Draw(img, "RGBA")
    # céu em faixas
    for y in range(330):
        t = y / 330
        d.line([(0, y), (520, y)],
               fill=(int(9 + 14 * t), int(18 + 22 * t), int(34 + 34 * t)))
    # estrelas determinísticas
    for i in range(70):
        x = (i * 137 + 41) % 512
        y = (i * 89 + 17) % 250
        r = 1 + (i % 3 == 0)
        d.ellipse([x, y, x + r, y + r], fill=(223, 233, 245, 140 + (i % 5) * 22))
    # lua
    d.ellipse([448, 26, 492, 70], fill=(233, 226, 200))
    d.ellipse([438, 18, 478, 60], fill=(13, 25, 44, 90))
    # mar
    d.rectangle([0, 330, 520, A], fill=(16, 35, 61))
    for i in range(9):
        x = 190 + (i * 67) % 300
        y = 348 + (i * 29) % 96
        d.arc([x, y, x + 44, y + 12], 200, 340, fill=(61, 106, 150), width=2)

    # feixe girando (e o contra-feixe fraco)
    for delta, alfa, comp in ((0, 66, 470), (180, 26, 300)):
        a = math.radians(angulo_graus + delta)
        espalha = math.radians(11)
        p1 = (LAMPADA[0] + comp * math.cos(a - espalha),
              LAMPADA[1] + comp * math.sin(a - espalha))
        p2 = (LAMPADA[0] + comp * math.cos(a + espalha),
              LAMPADA[1] + comp * math.sin(a + espalha))
        d.polygon([LAMPADA, p1, p2], fill=(245, 214, 123, alfa))
        d.polygon([LAMPADA,
                   (LAMPADA[0] + comp * math.cos(a - espalha / 2),
                    LAMPADA[1] + comp * math.sin(a - espalha / 2)),
                   (LAMPADA[0] + comp * math.cos(a + espalha / 2),
                    LAMPADA[1] + comp * math.sin(a + espalha / 2))],
                  fill=(245, 214, 123, alfa // 2))

    # rochas
    d.polygon([(0, 460), (36, 356), (110, 326), (196, 362), (244, 460)],
              fill=(28, 39, 53))
    d.polygon([(110, 326), (196, 362), (168, 412), (78, 400)], fill=(38, 52, 74))
    d.polygon([(318, 460), (352, 398), (408, 386), (452, 426), (466, 460)],
              fill=(26, 37, 52))
    d.polygon([(352, 398), (408, 386), (428, 420), (372, 428)], fill=(36, 51, 74))
    d.ellipse([352, 428, 432, 440], fill=(232, 242, 251, 150))
    d.ellipse([176, 392, 248, 402], fill=(232, 242, 251, 130))

    # torre listrada (segmentos com largura interpolada)
    topo, base, y_topo, y_base = 17, 27, 150, 344
    faixas = [(232, 224, 204), (179, 64, 46), (232, 224, 204),
              (179, 64, 46), (232, 224, 204)]
    altura = (y_base - y_topo) / len(faixas)
    for i, cor in enumerate(faixas):
        y0, y1 = y_topo + i * altura, y_topo + (i + 1) * altura
        w0 = topo + (base - topo) * i / len(faixas)
        w1 = topo + (base - topo) * (i + 1) / len(faixas)
        d.polygon([(132 - w0, y0), (132 + w0, y0), (132 + w1, y1),
                   (132 - w1, y1)], fill=cor)
    d.rectangle([126, 292, 138, 320], fill=(34, 52, 77))       # porta
    d.rectangle([127, 252, 137, 266], fill=(255, 217, 112))     # janela acesa
    d.rectangle([110, 142, 154, 150], fill=(22, 35, 58))        # galeria
    d.rectangle([114, 108, 150, 142], fill=(34, 52, 77))        # lanterna
    d.ellipse([120, 116, 144, 140], fill=(255, 217, 112))
    d.ellipse([104, 100, 160, 156], fill=(255, 217, 112, 46))
    d.polygon([(108, 108), (156, 108), (132, 84)], fill=(22, 35, 58))

    # luzes dos sinais: acendem quando o feixe passa
    for x, y, cat, rotulo, forte in LUZES:
        ang = math.degrees(math.atan2(y - LAMPADA[1], x - LAMPADA[0]))
        dif = abs((angulo_graus - ang + 180) % 360 - 180)
        brilho = max(0.0, 1 - dif / 26)
        r = 7 if forte else 5
        if brilho > 0.05:
            halo = r + 13 * brilho
            d.ellipse([x - halo, y - halo, x + halo, y + halo],
                      fill=(255, 217, 112, int(120 * brilho)))
        cor = CORES[cat]
        if not forte:
            cor = tuple(int(c * 0.62) for c in cor)
        d.ellipse([x - r, y - r, x + r, y + r], fill=cor,
                  outline=(255, 255, 255), width=2 if forte else 1)
        f_rot = fonte(11, serifada=False)
        if x > 400:
            d.text((x - 11 - d.textlength(rotulo, font=f_rot), y - 7),
                   rotulo, font=f_rot, fill=(223, 233, 245))
        else:
            d.text((x + 11, y - 7), rotulo, font=f_rot,
                   fill=(223, 233, 245))
    d.text((386, 414), "! logs improvisados", font=fonte(12),
           fill=(200, 184, 160))

    # título sobre o céu
    d.text((22, 18), "ARA 444 Farol", font=fonte(27, negrito=True),
           fill=(240, 230, 204))
    d.text((22, 52), "O que o sistema conta de si mesmo.",
           font=fonte(14), fill=(169, 189, 212))
    d.text((22, 74), f"nota {fmt(relatorio['nota'])}/100 · "
                     f"{relatorio['veredito']} · "
                     f"{relatorio['total_sinais']} sinais",
           font=fonte(13, serifada=False), fill=(255, 217, 112))

    # livro do faroleiro
    x0 = 520
    d.rectangle([x0, 0, L, A], fill=(243, 234, 210))
    d.rectangle([x0, 0, x0 + 12, A], fill=(110, 59, 52))
    for y in range(34, A, 28):
        d.line([(x0 + 16, y), (L - 8, y)], fill=(217, 203, 166))
    d.line([(x0 + 34, 0), (x0 + 34, A)], fill=(179, 64, 46), width=1)
    d.text((x0 + 46, 16), "Livro do faroleiro", font=fonte(20, negrito=True),
           fill=(51, 48, 42))
    d.text((x0 + 46, 44), "registros por turno · exemplo embutido",
           font=fonte(12), fill=(107, 95, 69))
    y = 78
    for cat in relatorio["categorias"]:
        d.ellipse([x0 + 46, y + 5, x0 + 58, y + 17], fill=CORES[cat["id"]],
                  outline=(120, 100, 70))
        d.text((x0 + 66, y), f"{HORAS[cat['id']]}  {cat['nome']}",
               font=fonte(15), fill=(51, 48, 42))
        texto = fmt(cat["nota"])
        d.text((L - 24 - d.textlength(texto, font=fonte(16, negrito=True)), y),
               texto, font=fonte(16, negrito=True), fill=(51, 48, 42))
        d.rectangle([x0 + 66, y + 24, L - 24, y + 30], fill=(221, 208, 172))
        d.rectangle([x0 + 66, y + 24,
                     x0 + 66 + (L - 24 - x0 - 66) * cat["nota"] / 100, y + 30],
                    fill=CORES[cat["id"]])
        d.text((x0 + 66, y + 34),
               f"{cat['sinais']} sinais · {cat['fortes']} fortes · "
               f"{cat['fracos']} fracos",
               font=fonte(11.5, serifada=False), fill=(92, 84, 66))
        y += 62
    d.text((x0 + 46, y + 2), "Rochas avistadas:", font=fonte(14, negrito=True),
           fill=(140, 47, 32))
    y += 26
    for rocha in relatorio["rochas"]:
        titulo = rocha["titulo"].replace(" (print/console)", "")
        titulo = titulo.replace("Métricas sem labels/unidade visíveis",
                                "Métrica sem labels/unidade")
        d.text((x0 + 46, y), f"[{rocha['severidade']}] {titulo}",
               font=fonte(12), fill=(76, 70, 56))
        y += 20
    return img


def main():
    relatorio = farol.demo()
    destino = RAIZ / "assets"
    destino.mkdir(exist_ok=True)
    cena(16, relatorio).save(destino / "print.png")
    quadros = [cena(-24 + i * 15, relatorio).quantize(colors=160)
               for i in range(24)]
    quadros[0].save(destino / "demo.gif", save_all=True,
                    append_images=quadros[1:], duration=130, loop=0)
    print(f"print.png e demo.gif ({L}×{A}, {len(quadros)} quadros) "
          f"em {destino}")


if __name__ == "__main__":
    main()
