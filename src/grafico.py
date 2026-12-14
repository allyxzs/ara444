"""grafico.svg determinístico do ARA 444 Farol (gerado da demo)."""

from __future__ import annotations

from xml.sax.saxutils import escape

CORES = {
    "metricas": "#e8a33d",
    "traces": "#5ec8b4",
    "logs": "#e8dcc0",
    "health": "#8fd14f",
    "correlacao": "#e86a5e",
}


def _fmt(valor: float) -> str:
    return f"{valor:.1f}".replace(".", ",")


def gerar(relatorio: dict) -> str:
    partes = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="820" height="460" '
        'viewBox="0 0 820 460" font-family="Georgia, serif">',
        '<rect width="820" height="460" fill="#0b1526"/>',
        # estrelas fixas
        "".join(
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="#dfe9f5" opacity="{o}"/>'
            for x, y, r, o in [
                (60, 40, 1.6, .8), (150, 80, 1.2, .6), (260, 34, 1.4, .7),
                (390, 62, 1.1, .5), (520, 30, 1.5, .8), (640, 74, 1.2, .6),
                (740, 38, 1.7, .9), (700, 120, 1.1, .5), (90, 130, 1.1, .5),
                (460, 110, 1.2, .55),
            ]),
        '<circle cx="756" cy="66" r="22" fill="#e9e2c8"/>',
        '<circle cx="746" cy="58" r="19" fill="#0b1526" opacity="0.35"/>',
        # feixe do farol
        '<polygon points="118,128 560,58 560,168" fill="#f5d67b" opacity="0.20"/>',
        '<polygon points="118,128 560,84 560,142" fill="#f5d67b" opacity="0.16"/>',
        # torre
        '<polygon points="96,330 108,150 132,150 144,330" fill="#e8e0cc"/>',
        '<polygon points="101,262 139,262 142,306 98,306" fill="#b3402e"/>',
        '<polygon points="105,196 135,196 137,232 103,232" fill="#b3402e"/>',
        '<rect x="104" y="118" width="32" height="34" fill="#22344d"/>',
        '<circle cx="120" cy="135" r="10" fill="#ffd970"/>',
        '<polygon points="98,118 142,118 120,96" fill="#16233a"/>',
        '<rect x="114" y="286" width="12" height="26" rx="6" fill="#22344d"/>',
        # rochas e mar
        '<polygon points="30,460 60,348 120,322 190,356 240,460" fill="#1c2735"/>',
        '<polygon points="120,322 190,356 170,400 96,392" fill="#26344a"/>',
        '<rect y="392" width="820" height="68" fill="#10233d"/>',
        "".join(
            f'<path d="M{x} {y} q14 -7 28 0 t28 0" fill="none" '
            f'stroke="#3d6a96" stroke-width="2" opacity="0.7"/>'
            for x, y in [(280, 412), (420, 430), (580, 410), (690, 436),
                         (340, 444), (520, 446)]),
        '<text x="196" y="52" font-size="27" fill="#f0e6cc">'
        'ARA 444 Farol — sinais da demo</text>',
        f'<text x="196" y="80" font-size="15" fill="#a9bdd4">'
        f'nota {_fmt(relatorio["nota"])}/100 · {escape(relatorio["veredito"])} · '
        f'{relatorio["total_sinais"]} sinais '
        f'({relatorio["sinais_fortes"]} fortes, {relatorio["sinais_fracos"]} fracos) · '
        f'{len(relatorio["rochas"])} rocha(s)</text>',
    ]
    y = 118
    for cat in relatorio["categorias"]:
        largura = round(cat["nota"] / 100 * 360, 1)
        partes.append(
            f'<text x="196" y="{y + 16}" font-size="15" fill="#e8dcc0">'
            f'{escape(cat["nome"])}</text>')
        partes.append(
            f'<rect x="330" y="{y}" width="360" height="20" rx="3" '
            f'fill="#1a2c47"/>')
        partes.append(
            f'<rect x="330" y="{y}" width="{largura}" height="20" rx="3" '
            f'fill="{CORES[cat["id"]]}"/>')
        partes.append(
            f'<text x="700" y="{y + 16}" font-size="15" fill="#f0e6cc">'
            f'{_fmt(cat["nota"])}</text>')
        partes.append(
            f'<text x="330" y="{y + 36}" font-size="11.5" fill="#8fa6bf">'
            f'{cat["sinais"]} sinais · {cat["fortes"]} fortes · '
            f'{cat["fracos"]} fracos · {cat["arquivos"]} arquivo(s)</text>')
        y += 56
    partes.append(
        '<text x="196" y="424" font-size="12.5" fill="#8fa6bf">'
        'Exemplo embutido determinístico · heurística textual local, sem rede'
        '</text>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
