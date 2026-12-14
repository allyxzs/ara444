"""CLI do ARA 444 Farol: demo / scan / serve / grafico / help."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import farol
import grafico

AJUDA = """ARA 444 Farol — auditor local de observabilidade do código
"O que o sistema conta de si mesmo."

Uso:
  ./bin/ara444 demo [--json]          exemplo embutido determinístico
  ./bin/ara444 scan <pasta> [--json]  audita uma pasta local (só leitura)
  ./bin/ara444 serve                  farol web em http://127.0.0.1:4440
  ./bin/ara444 grafico [destino]      regenera assets/grafico.svg da demo
  ./bin/ara444 help                   esta ajuda

Métricas, traces, logs estruturados, health checks e correlação,
procurados por heurística textual nos arquivos. 100% local, sem rede:
o único servidor escuta em 127.0.0.1:4440.
"""


def _fmt(valor: float) -> str:
    return f"{valor:.1f}".replace(".", ",")


def imprimir(relatorio: dict) -> None:
    print(f"ARA 444 Farol — {relatorio['origem']}")
    print(f"Nota {_fmt(relatorio['nota'])}/100 · {relatorio['veredito']} · "
          f"{relatorio['total_sinais']} sinais "
          f"({relatorio['sinais_fortes']} fortes, "
          f"{relatorio['sinais_fracos']} fracos)")
    print(f"Arquivos lidos: {relatorio['arquivos_lidos']} "
          f"({relatorio['linhas_lidas']} linhas) · com sinal: "
          f"{relatorio['arquivos_com_sinal']} "
          f"({_fmt(relatorio['cobertura_arquivos_pct'])}%)")
    print()
    print("Livro do faroleiro, por turno:")
    for cat in relatorio["categorias"]:
        sinal = "sinal" if cat["sinais"] == 1 else "sinais"
        forte = "forte" if cat["fortes"] == 1 else "fortes"
        fraco = "fraco" if cat["fracos"] == 1 else "fracos"
        print(f"  {cat['nome']:<14} {_fmt(cat['nota']):>5}  "
              f"{cat['sinais']} {sinal} ({cat['fortes']} {forte}, "
              f"{cat['fracos']} {fraco}) em {cat['arquivos']} arquivo(s)")
    if relatorio["rochas"]:
        print()
        print("Rochas (pontos cegos):")
        for rocha in relatorio["rochas"]:
            print(f"  [{rocha['severidade']}] {rocha['titulo']}")
            print(f"      {rocha['detalhe']}")
            print(f"      → {rocha['recomendacao']}")
    if relatorio["arquivos_sem_sinal"]:
        print()
        print("Arquivos sem nenhum sinal: "
              + ", ".join(relatorio["arquivos_sem_sinal"]))


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("help", "-h", "--help"):
        print(AJUDA, end="")
        return 0
    comando, resto = args[0], args[1:]
    quer_json = "--json" in resto
    resto = [a for a in resto if a != "--json"]

    if comando == "demo" and not resto:
        relatorio = farol.demo()
    elif comando == "scan" and len(resto) == 1:
        try:
            relatorio = farol.scan(resto[0])
        except ValueError as erro:
            print(f"erro: {erro}", file=sys.stderr)
            return 2
    elif comando == "serve" and not resto and not quer_json:
        import web
        web.servir()
        return 0
    elif comando == "grafico" and len(resto) <= 1 and not quer_json:
        destino = (Path(resto[0]) if resto else
                   Path(__file__).resolve().parent.parent
                   / "assets" / "grafico.svg")
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(grafico.gerar(farol.demo()), encoding="utf-8")
        print(f"gráfico gravado em {destino}")
        return 0
    else:
        print(f"erro: comando ou argumentos inválidos: {' '.join(args)}",
              file=sys.stderr)
        print("rode ./bin/ara444 help", file=sys.stderr)
        return 2

    if quer_json:
        print(json.dumps(relatorio, ensure_ascii=False, indent=2))
    else:
        imprimir(relatorio)
    return 0
