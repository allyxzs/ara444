<p align="center">
  <img src="assets/demo.gif" alt="ARA 444 Farol em ação: o feixe do farol gira sobre a costa rochosa à noite e acende, uma a uma, as luzes dos sinais de métricas, traces, logs, health e correlação, enquanto o livro do faroleiro registra os turnos" width="820">
</p>

<p align="center">
  <img src="assets/logo.svg" alt="Logo do ARA 444 Farol" width="140">
</p>

# ARA 444 Farol

**O que o sistema conta de si mesmo.**

Auditor local de **observabilidade do código**: ele lê os arquivos do
seu projeto — só leitura, sem rede, sem executar nada — e procura os
sinais que um sistema emite sobre si mesmo: **métricas**, **traces**,
**logs estruturados**, **health checks** e **correlação**. Cada sinal é
classificado como **forte** ou **fraco** conforme indícios de qualidade
na própria linha (labels, unidade, contexto, propagação), cada família
ganha uma nota, e as ausências e fraquezas viram **rochas**: os pontos
cegos onde um incidente bate sem ninguém ver.

Tudo roda **100% local**: Python 3 só com biblioteca padrão, servidor
web apenas em `127.0.0.1:4440`, nenhuma rede externa, nenhum código sai
da sua máquina.

![A costa do ARA 444 Farol com o livro do faroleiro](assets/print.png)

## A costa

A interface é a **costa rochosa à noite**: o farol listrado de vermelho
e branco sobre a rocha, a lua, o mar com espuma nas pedras e o **feixe
girando** — cada sinal encontrado é uma **luz na costa**, colorida por
família, que **acende quando o feixe passa** por ela; luz cheia é sinal
forte, luz vazada e pontilhada é sinal fraco. As **rochas** no mar
levam o nome dos pontos cegos. Ao lado, o **livro do faroleiro**
(papel pautado, margem vermelha, lombada de couro) registra **um turno
por família** — 18h00 métricas, 20h00 traces, 22h00 logs, 00h00
health, 02h00 correlação — com nota, contagem e observação do turno.
Clique num turno para filtrar as luzes da costa, ou numa luz para ver
arquivo, linha e trecho. Fontes do sistema, sem CDN.

## O que ele procura

Por linha e por família vale só o sinal mais específico (uma linha rica
não infla a contagem). São lidos arquivos de código e configuração
(`.py`, `.js`, `.ts`, `.go`, `.java`, `.rb`, `.rs`, `.yaml`, `.toml`,
`Dockerfile` e afins), fora de `node_modules/`, `vendor/`, pastas
ocultas e arquivos de teste; links simbólicos não são seguidos.

| Família | Sinais procurados | Forte quando… | Fraco quando… |
| --- | --- | --- | --- |
| Métricas | contador, histograma, gauge, sumário, `@Timed`, `/metrics`, scrape do Prometheus | há labels, ajuda, buckets ou unidade no nome (`_total`, `_seconds`, `_bytes`) | definição pelada, só a biblioteca importada, `.inc()` sem labels |
| Traces | span, atributo de span, registro de exceção, amostragem | span de verdade, atributo, `record_exception` | só a biblioteca de tracing importada |
| Logs | logger estruturado (structlog, pino, winston, zap, slog), log com nível | há contexto: `extra=`, pares chave=valor, objeto, `logger.exception` | `print`/`console.log`, ou mensagem sem contexto nenhum |
| Health checks | readiness, liveness, conferência de dependência, `/health` | readiness/liveness separados, `db.ping()`, `SELECT 1` | só `/health` genérico que devolve "ok" |
| Correlação | propagação por header, contexto, identificadores | `X-Request-ID`/`traceparent`, contextvar/MDC, id em log/span | id mencionado sem propagar nem guardar em contexto |

A **nota de cada família (0–100)** combina presença de sinais fortes
(50, satura em 5), diversidade de tipos (30, satura em 3) e proporção
de fortes (20). A nota geral é a média das cinco: **farol aceso**
(≥ 80), **costa visível** (≥ 60), **nevoeiro na costa** (≥ 40) e
**costa escura** (< 40).

As **rochas** nomeiam os pontos cegos com severidade e recomendação:
família ausente ou fraca, logs improvisados (`print`/`console.log`),
health check superficial, correlação sem propagação, spans sem
atributos nem erro, métricas sem labels/unidade e maioria dos arquivos
sem nenhum sinal.

## Uso

```sh
./bin/ara444 demo                    # exemplo embutido determinístico
./bin/ara444 demo --json             # o mesmo, em JSON
./bin/ara444 scan ~/meu-projeto      # audita uma pasta local (só leitura)
./bin/ara444 scan . --json
./bin/ara444 scan exemplos           # o exemplo bem instrumentado da pasta exemplos/
./bin/ara444 serve                   # a costa em http://127.0.0.1:4440
./bin/ara444 grafico                 # regrava assets/grafico.svg
./bin/ara444 help
```

Ou via `make demo`, `make scan PASTA=~/meu-projeto`, `make serve`,
`make grafico`, `make testes`, `make assets`.

A API da costa web responde JSON com **200/400/404/405**:
`GET /` (a costa), `GET /api/health`, `GET /api/demo` e
`POST /api/scan` com `{"path": "/home/voce/projeto"}`. Erros vêm em
JSON (`{"erro": "..."}`): `400` para JSON inválido, `path` ausente ou
pasta inexistente; `404` para rota desconhecida; `405` para método
errado numa rota conhecida.

## O exemplo embutido

`demo` analisa seis arquivos sintéticos embutidos (um serviço Python
bem instrumentado, um worker com structlog, um módulo legado cheio de
`print`, um servidor Node com pino, um manifesto Kubernetes com probes
e um utilitário sem sinal) pelo **mesmo núcleo do scan real** — mesmos
números em qualquer máquina. Valores-âncora: nota **87,4/100**,
veredito **farol aceso**, **43 sinais** (**28 fortes, 15 fracos**) em
**5 de 6 arquivos** (**83,3%**; `app/util.py` fica no escuro), 95
linhas lidas. Por turno: métricas **92,5**, traces **83,3**, logs
**92,0**, health **83,3**, correlação **86,0**. E duas rochas: os
**3 logs improvisados** do legado e do Node (severidade média) e a
**métrica `Counter("coisas")`** sem labels nem unidade (baixa) — farol
aceso, mas com pedra conhecida no caminho.

![Gráfico dos sinais da demo gerado pelo código](assets/grafico.svg)

O `assets/grafico.svg` acima é gerado pelo próprio código
(`./bin/ara444 grafico`) a partir do exemplo embutido e conferido byte
a byte nos testes e no CI. `print.png` e `demo.gif` (820×460, 24
quadros) saem de `tools/make_assets.py` (PIL), com os números lidos do
núcleo — nada digitado à mão.

## Privacidade e limitações

- **100% local, sem rede**: o único servidor escuta em
  `127.0.0.1:4440`; nada é enviado para fora, nenhum arquivo é
  modificado e nenhum código do projeto auditado é executado.
- **Heurística textual, declarada**: o Farol lê o que está *escrito*,
  linha a linha, com expressões regulares documentadas em
  `src/farol.py`. Ele não entende o programa: instrumentação gerada
  dinamicamente, wrappers próprios com nomes exóticos, definições
  multilinha (labels na linha seguinte) e comentários que citam
  `/metrics` podem escapar ou contar a mais. É um mapa da costa, não o
  território — confirme as rochas no código antes de agir.
- **Presença não é qualidade em produção**: sinal forte aqui significa
  "bem escrito no arquivo", não que a métrica chega ao Prometheus, que
  o trace é amostrado ou que alguém olha o dashboard às 3h da manhã.
- **Trechos mascarados**: o relatório mostra arquivo, linha e um trecho
  curto de cada sinal, com valores de `password`/`token`/`api_key` e
  sequências longas mascarados. Arquivos `.env*` nunca são lidos.
- **Limites de leitura**: até 2.000 arquivos, 512 KiB e 20.000 linhas
  por arquivo; binários, arquivos de teste, pastas de dependência e
  links simbólicos ficam fora (o relatório conta o que foi ignorado).
- **Biblioteca pura pode não precisar de sinal**: um arquivo de
  funções puras sem log nem métrica não é defeito — por isso a
  cobertura de arquivos é informação, não nota.

## Estrutura

```
bin/ara444            lançador (demo/scan/serve/grafico/help)
src/farol.py          núcleo: regras, qualidade, notas, rochas, demo
src/cli.py            linha de comando
src/web.py            a costa + livro do faroleiro (127.0.0.1:4440) + API JSON
src/grafico.py        grafico.svg determinístico da demo
tests/test_farol.py   testes unittest (núcleo, scan, CLI, API, gráfico, assets)
tools/make_assets.py  print.png e demo.gif 820×460 com PIL
exemplos/servico.py   serviço mínimo bem instrumentado para scan
assets/               demo.gif, logo.svg, print.png, grafico.svg
```

## Testes

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

33 testes cobrindo os valores-âncora da demo, cada heurística de
qualidade, as rochas, o scan (pastas ignoradas, binários, symlink,
pasta vazia), a CLI, a API 200/400/404/405, o gráfico byte a byte e as
dimensões dos assets.

Python 3.10+ só com biblioteca padrão (PIL apenas para regenerar os
assets). Licença MIT — veja [LICENSE](LICENSE).
