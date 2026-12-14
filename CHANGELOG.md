# Changelog — ARA 444 Farol

## 1.0.0 — 2026-12-14

Primeira versão da costa rochosa com o livro do faroleiro.

- Auditor local de observabilidade do código: lê arquivos de código e
  configuração da pasta indicada (só leitura, sem rede, sem executar
  nada) e procura sinais de métricas, traces, logs estruturados,
  health checks e correlação por heurística textual documentada — um
  sinal por linha e por família, o mais específico.
- Qualidade forte/fraco por indícios na própria linha: labels, ajuda e
  unidade em métricas; span/atributo/exceção em traces; contexto
  (`extra=`, chave=valor, objeto) em logs contra `print`/`console.log`;
  readiness/liveness e dependência conferida contra `/health`
  superficial; propagação por header e contexto contra id solto.
- Nota 0–100 por família (sinais fortes 50, diversidade de tipos 30,
  proporção de fortes 20) e média geral com vereditos farol aceso /
  costa visível / nevoeiro na costa / costa escura; cobertura de
  arquivos com algum sinal.
- Rochas (pontos cegos) com severidade e recomendação: família ausente
  ou fraca, logs improvisados, health superficial, correlação sem
  propagação, spans sem atributos nem erro, métricas sem
  labels/unidade, maioria dos arquivos sem sinal.
- Exemplo embutido determinístico pelo mesmo núcleo do scan: 6
  arquivos, 95 linhas, nota 87,4, 43 sinais (28 fortes, 15 fracos),
  83,3% dos arquivos com sinal, 2 rochas.
- CLI `bin/ara444` com `demo`, `scan <pasta>`, `serve`, `grafico` e
  `help` (relatório em texto ou `--json`); scan ignora dependências,
  testes, binários, `.env*` e links simbólicos, com limites de
  arquivos/tamanho/linhas e trechos mascarados.
- Costa web em `127.0.0.1:4440`: farol listrado sobre rochas à noite,
  feixe girando que acende as luzes dos sinais ao passar, rochas
  rotuladas no mar e livro do faroleiro com um turno por família
  (filtro por turno, detalhe por luz). API JSON com 200/400/404/405.
- `assets/grafico.svg` gerado pelo código e conferido byte a byte nos
  testes e no CI; `print.png`/`demo.gif` 820×460 via
  `tools/make_assets.py`, com números lidos do núcleo.
- 33 testes `unittest` cobrindo âncoras, heurísticas, rochas, scan,
  CLI, API, gráfico e assets.
