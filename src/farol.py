"""ARA 444 Farol — auditor local de observabilidade do código.

Lê apenas arquivos de texto da pasta indicada (sem rede, sem executar
nada) e procura, por heurística textual documentada, sinais de cinco
famílias: métricas, traces, logs estruturados, health checks e
correlação. Cada sinal é classificado como forte ou fraco conforme
indícios de qualidade na própria linha (labels, unidade, contexto,
propagação...). Ausências e fraquezas viram "rochas": pontos cegos.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

CATEGORIAS = [
    ("metricas", "Métricas"),
    ("traces", "Traces"),
    ("logs", "Logs"),
    ("health", "Health checks"),
    ("correlacao", "Correlação"),
]
NOMES = dict(CATEGORIAS)

EXTENSOES = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".java",
    ".rb", ".php", ".rs", ".cs", ".kt", ".kts", ".scala", ".ex", ".exs",
    ".erl", ".sh", ".bash", ".yaml", ".yml", ".toml", ".json", ".cfg",
    ".ini", ".conf", ".properties", ".tf", ".lua", ".pl", ".pm", ".swift",
    ".m", ".mm", ".cpp", ".cc", ".c", ".h", ".hpp",
}
NOMES_ARQUIVO = {"Dockerfile", "docker-compose.yml", "docker-compose.yaml"}
IGNORAR_DIRS = {
    ".git", "node_modules", "vendor", "__pycache__", ".venv", "venv",
    "dist", "build", "target", ".next", "coverage", ".tox", ".mypy_cache",
    ".pytest_cache", "tmp", ".idea", ".vscode",
}
MAX_ARQUIVOS = 2000
MAX_BYTES = 512 * 1024
MAX_LINHAS = 20000

# Regras em ordem de prioridade dentro de cada categoria: por linha e por
# categoria vale só o primeiro sinal que casa (o mais específico), para
# uma linha rica não inflar a contagem.
REGRAS = [
    # --- métricas ---
    ("metricas", "contador", r"\b(?:Counter|CounterVec|NewCounter|create_counter|counter)\s*\("),
    ("metricas", "histograma", r"\b(?:Histogram|HistogramVec|NewHistogram|create_histogram|histogram)\s*\("),
    ("metricas", "gauge", r"\b(?:Gauge|GaugeVec|NewGauge|create_gauge|gauge|UpDownCounter)\s*\("),
    ("metricas", "sumario", r"\b(?:Summary|SummaryVec|NewSummary|create_summary)\s*\("),
    ("metricas", "anotacao-metrica", r"@(?:Timed|Counted|Gauge|Metered)\b"),
    ("metricas", "endpoint-metricas", r"/metrics\b|prometheus\.io/scrape"),
    ("metricas", "uso-com-labels", r"\.labels?\s*\([^)]*\)\s*\.\s*(?:inc|observe|set|add|record)\s*\("),
    ("metricas", "uso-metrica", r"\.\s*(?:inc|observe)\s*\("),
    ("metricas", "biblioteca-metricas",
     r"prometheus|micrometer|prom-client|statsd|dogstatsd|MeterRegistry|metrics\.get_meter|get_meter_provider"),
    # --- traces ---
    ("traces", "span", r"start_as_current_span|start_span|startSpan|tracer\.start|with_span|span_builder|start_active_span"),
    ("traces", "atributo-span", r"set_attribute|setAttribute|set_tag|setTag|span\.set\("),
    ("traces", "erro-span", r"record_exception|recordException|StatusCode\.ERROR|set_status\s*\([^)]*ERROR"),
    ("traces", "amostragem", r"\bsampler\b|TraceIdRatio|ParentBased|sampling_rate|sample_rate"),
    ("traces", "biblioteca-trace",
     r"opentelemetry|jaeger|zipkin|@traced\b|tracing::|otel_|OTEL_"),
    # --- logs ---
    ("logs", "log-estruturado",
     r"structlog\.get_logger|pino\s*\(|winston\.createLogger|zap\.New|slog\.New|loguru|"
     r"JsonFormatter|JSONFormatter|dictConfig|log\.bind\s*\(|logger\.bind\s*\("),
    ("logs", "log-nivel",
     r"\b(?:logger|log|logging|LOG|LOGGER)\s*\.\s*"
     r"(?:debug|info|warning|warn|error|critical|exception|fatal|trace)\s*\("),
    ("logs", "log-improvisado",
     r"^\s*print\s*\(|console\.log\s*\(|System\.out\.print|fmt\.Println\s*\(|^\s*puts\s"),
    # --- health checks ---
    ("health", "readiness", r"readinessProbe|/readyz?\b|readiness"),
    ("health", "liveness", r"livenessProbe|/livez?\b|liveness"),
    ("health", "dependencia", r"\bdb\.ping\s*\(|ping\s*\([^)]*db|cache\.ping|SELECT 1|check_database|verificar_banco"),
    ("health", "health-generico", r"/healthz?\b|healthcheck|health_check|healthCheck"),
    # --- correlação ---
    ("correlacao", "propagacao",
     r"X-Request-ID|X-Correlation-ID|traceparent|baggage|propagat\w*\.inject|inject\s*\([^)]*context|extract\s*\([^)]*header"),
    ("correlacao", "contexto",
     r"contextvars\.|\bContextVar\b|MDC\.put|request_id\w*\.set\s*\(|correlation_id\w*\.set\s*\(|"
     r"context\.WithValue|AsyncLocalStorage"),
    ("correlacao", "identificador",
     r"request_id|correlation_id|trace_id|span_id|requestId|correlationId|traceId"),
]
REGRAS_COMPILADAS = [(c, t, re.compile(p, re.IGNORECASE)) for c, t, p in REGRAS]

_SEGREDO = re.compile(
    r"(?i)\b(password|passwd|secret|token|api[_-]?key|authorization)\b"
    r"(\s*[:=]\s*)([\"'][^\"']*[\"']|\S+)")
_LONGO = re.compile(r"\b[A-Za-z0-9_\-]{32,}\b")


def _trecho(linha: str) -> str:
    """Trecho curto e mascarado da linha, para o relatório."""
    texto = _SEGREDO.sub(r"\1\2***", linha.strip())
    texto = _LONGO.sub("***", texto)
    return texto[:117] + "…" if len(texto) > 118 else texto


def _qualidade(categoria: str, tipo: str, linha: str) -> str:
    """Forte/fraco a partir de indícios de qualidade na própria linha."""
    baixa = linha.lower()
    if categoria == "metricas":
        if tipo in ("contador", "histograma", "gauge", "sumario"):
            bom = any(p in baixa for p in (
                "label", "help", "description", "unit", "buckets",
                "_total", "_seconds", "_bytes", "_ratio", "_ms"))
            return "forte" if bom else "fraco"
        if tipo in ("biblioteca-metricas", "uso-metrica"):
            return "fraco"
        return "forte"
    if categoria == "traces":
        return "fraco" if tipo == "biblioteca-trace" else "forte"
    if categoria == "logs":
        if tipo == "log-estruturado":
            return "forte"
        if tipo == "log-improvisado":
            return "fraco"
        # log-nivel: forte quando carrega contexto (extra=, exc_info,
        # exception, pares chave=valor ou objeto) além da mensagem.
        if "exception" in baixa or "extra" in baixa or "exc_info" in baixa:
            return "forte"
        if re.search(r"\(\s*\{", linha) or re.search(r",\s*\w+\s*=", linha):
            return "forte"
        if re.search(r"[\"'][^\"']*\w+=\S", linha):
            return "forte"
        return "fraco"
    if categoria == "health":
        return "fraco" if tipo == "health-generico" else "forte"
    if categoria == "correlacao":
        if tipo == "identificador":
            bom = any(p in baixa for p in ("bind", "extra", "header", "headers", "uuid"))
            return "forte" if bom else "fraco"
        return "forte"
    return "fraco"


def _eh_teste(caminho: str) -> bool:
    partes = caminho.split("/")
    nome = partes[-1].lower()
    if any(p in ("tests", "test", "__tests__", "spec") for p in partes[:-1]):
        return True
    return (nome.startswith("test_") or nome.endswith("_test.py")
            or nome.endswith("_test.go") or ".test." in nome
            or ".spec." in nome or nome.startswith("conftest"))


def analisar_textos(arquivos: dict[str, str], origem: str) -> dict:
    """Núcleo puro: {caminho: texto} -> relatório. Usado por demo e scan."""
    sinais = []
    total_linhas = 0
    com_sinal = set()
    for caminho in sorted(arquivos):
        texto = arquivos[caminho]
        linhas = texto.splitlines()[:MAX_LINHAS]
        total_linhas += len(linhas)
        for numero, linha in enumerate(linhas, start=1):
            vistas = set()
            for categoria, tipo, padrao in REGRAS_COMPILADAS:
                if categoria in vistas:
                    continue
                if padrao.search(linha):
                    vistas.add(categoria)
                    sinais.append({
                        "categoria": categoria,
                        "tipo": tipo,
                        "qualidade": _qualidade(categoria, tipo, linha),
                        "arquivo": caminho,
                        "linha": numero,
                        "trecho": _trecho(linha),
                    })
                    com_sinal.add(caminho)
    sinais.sort(key=lambda s: (s["arquivo"], s["linha"], s["categoria"]))

    categorias = []
    for cat_id, nome in CATEGORIAS:
        da_cat = [s for s in sinais if s["categoria"] == cat_id]
        fortes = sum(1 for s in da_cat if s["qualidade"] == "forte")
        fracos = len(da_cat) - fortes
        tipos = sorted({s["tipo"] for s in da_cat})
        if not da_cat:
            nota = 0.0
        else:
            # 50 presença de sinais fortes (satura em 5), 30 diversidade
            # de tipos (satura em 3), 20 proporção de fortes.
            nota = round(
                min(fortes, 5) / 5 * 50
                + min(len(tipos), 3) / 3 * 30
                + fortes / len(da_cat) * 20, 1)
        categorias.append({
            "id": cat_id, "nome": nome, "nota": nota,
            "sinais": len(da_cat), "fortes": fortes, "fracos": fracos,
            "tipos": tipos,
            "arquivos": len({s["arquivo"] for s in da_cat}),
        })

    nota_geral = round(sum(c["nota"] for c in categorias) / len(categorias), 1)
    if nota_geral >= 80:
        veredito = "farol aceso"
    elif nota_geral >= 60:
        veredito = "costa visível"
    elif nota_geral >= 40:
        veredito = "nevoeiro na costa"
    else:
        veredito = "costa escura"

    rochas = _rochas(categorias, sinais, arquivos, com_sinal)
    sem_sinal = sorted(set(arquivos) - com_sinal)
    return {
        "origem": origem,
        "nota": nota_geral,
        "veredito": veredito,
        "arquivos_lidos": len(arquivos),
        "linhas_lidas": total_linhas,
        "arquivos_com_sinal": len(com_sinal),
        "cobertura_arquivos_pct": (
            round(len(com_sinal) / len(arquivos) * 100, 1) if arquivos else 0.0),
        "arquivos_sem_sinal": sem_sinal[:12],
        "total_sinais": len(sinais),
        "sinais_fortes": sum(1 for s in sinais if s["qualidade"] == "forte"),
        "sinais_fracos": sum(1 for s in sinais if s["qualidade"] == "fraco"),
        "categorias": categorias,
        "sinais": sinais,
        "rochas": rochas,
    }


def _rochas(categorias, sinais, arquivos, com_sinal) -> list[dict]:
    rochas = []

    def add(titulo, categoria, severidade, detalhe, recomendacao):
        rochas.append({
            "titulo": titulo, "categoria": categoria,
            "severidade": severidade, "detalhe": detalhe,
            "recomendacao": recomendacao,
        })

    por_cat = {c["id"]: c for c in categorias}
    for cat_id, nome in CATEGORIAS:
        c = por_cat[cat_id]
        if c["sinais"] == 0:
            add(f"{nome}: nenhum sinal", cat_id, "alta",
                f"Nenhum sinal de {nome.lower()} nos arquivos lidos.",
                _RECOMENDACOES[cat_id])
        elif c["nota"] < 40:
            add(f"{nome}: sinal fraco", cat_id, "média",
                f"{c['sinais']} sinal(is), só {c['fortes']} forte(s) "
                f"(nota {c['nota']:.1f}).",
                _RECOMENDACOES[cat_id])

    improvisados = [s for s in sinais if s["tipo"] == "log-improvisado"]
    if improvisados:
        onde = ", ".join(sorted({s["arquivo"] for s in improvisados})[:3])
        add("Logs improvisados (print/console)", "logs",
            "média" if len(improvisados) >= 3 else "baixa",
            f"{len(improvisados)} print/console.log em {onde}: sem nível, "
            "sem contexto, difíceis de filtrar num incidente.",
            "Troque por logger com nível e campos estruturados.")

    tipos_health = {s["tipo"] for s in sinais if s["categoria"] == "health"}
    if tipos_health and tipos_health <= {"health-generico"}:
        add("Health check superficial", "health", "média",
            "Só há /health genérico: ele diz que o processo vive, não "
            "que está pronto para receber tráfego.",
            "Separe liveness de readiness e faça a readiness conferir "
            "as dependências (banco, cache, fila).")

    tipos_corr = {s["tipo"] for s in sinais if s["categoria"] == "correlacao"}
    if tipos_corr and tipos_corr <= {"identificador"}:
        add("Correlação sem propagação", "correlacao", "média",
            "Há ids mencionados, mas nenhum sinal de propagação por "
            "header nem de contexto (contextvar/MDC).",
            "Aceite e devolva X-Request-ID, guarde o id em contexto e "
            "inclua-o em logs e spans.")

    tipos_trace = {s["tipo"] for s in sinais if s["categoria"] == "traces"}
    if "span" in tipos_trace and not (tipos_trace & {"atributo-span", "erro-span"}):
        add("Spans sem atributos nem erro", "traces", "baixa",
            "Há spans, mas nenhum atributo ou registro de exceção: o "
            "trace mostra o caminho, não o que aconteceu nele.",
            "Adicione atributos úteis (ids, tamanhos) e record_exception "
            "nos caminhos de erro.")

    metricas_fracas = [s for s in sinais
                       if s["categoria"] == "metricas" and s["qualidade"] == "fraco"
                       and s["tipo"] in ("contador", "histograma", "gauge", "sumario")]
    if metricas_fracas:
        add("Métricas sem labels/unidade visíveis", "metricas", "baixa",
            f"{len(metricas_fracas)} definição(ões) sem labels, ajuda ou "
            "unidade no nome (_total, _seconds, _bytes).",
            "Nomeie com unidade e dimensione com labels de baixa "
            "cardinalidade (rota, método, status).")

    if arquivos and len(com_sinal) / len(arquivos) < 0.5:
        add("Metade dos arquivos sem nenhum sinal", "geral", "baixa",
            f"Só {len(com_sinal)} de {len(arquivos)} arquivos lidos têm "
            "algum sinal de observabilidade.",
            "Confira se os arquivos sem sinal são mesmo biblioteca pura "
            "ou se são caminho crítico sem instrumentação.")

    ordem = {"alta": 0, "média": 1, "baixa": 2}
    rochas.sort(key=lambda r: (ordem[r["severidade"]], r["categoria"], r["titulo"]))
    return rochas


_RECOMENDACOES = {
    "metricas": "Defina contador/histograma com labels e exponha /metrics.",
    "traces": "Instrumente as operações principais com spans e atributos.",
    "logs": "Use logger estruturado (JSON ou chave=valor) com níveis.",
    "health": "Exponha liveness e readiness separados, com dependências.",
    "correlacao": "Propague X-Request-ID/traceparent e ligue logs a spans.",
}


def ler_pasta(pasta: Path) -> tuple[dict[str, str], dict]:
    """Lê arquivos de texto candidatos, sem seguir links simbólicos."""
    arquivos: dict[str, str] = {}
    stats = {"ignorados_grandes": 0, "ignorados_binarios": 0,
             "ignorados_testes": 0, "truncado": False}
    raiz = pasta.resolve()
    for dirpath, dirnames, filenames in os.walk(raiz, followlinks=False):
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in IGNORAR_DIRS and not d.startswith(".")
            and not os.path.islink(os.path.join(dirpath, d)))
        for nome in sorted(filenames):
            caminho = Path(dirpath) / nome
            if caminho.is_symlink():
                continue
            if nome not in NOMES_ARQUIVO and caminho.suffix.lower() not in EXTENSOES:
                continue
            if nome.startswith(".env"):
                continue
            relativo = caminho.relative_to(raiz).as_posix()
            if _eh_teste(relativo):
                stats["ignorados_testes"] += 1
                continue
            if len(arquivos) >= MAX_ARQUIVOS:
                stats["truncado"] = True
                return arquivos, stats
            try:
                if caminho.stat().st_size > MAX_BYTES:
                    stats["ignorados_grandes"] += 1
                    continue
                bruto = caminho.read_bytes()
            except OSError:
                continue
            if b"\x00" in bruto[:8192]:
                stats["ignorados_binarios"] += 1
                continue
            arquivos[relativo] = bruto.decode("utf-8", errors="replace")
    return arquivos, stats


def scan(pasta: str) -> dict:
    caminho = Path(pasta).expanduser()
    if not caminho.exists():
        raise ValueError(f"pasta não encontrada: {pasta}")
    if not caminho.is_dir():
        raise ValueError(f"não é uma pasta: {pasta}")
    arquivos, stats = ler_pasta(caminho)
    relatorio = analisar_textos(arquivos, origem=str(caminho))
    relatorio["leitura"] = stats
    return relatorio


# ---------------------------------------------------------------- demo

DEMO_ARQUIVOS = {
    "app/main.py": '''\
import contextvars
import logging
import uuid

from opentelemetry import trace
from prometheus_client import Counter, Histogram

logger = logging.getLogger("loja")
request_id_ctx = contextvars.ContextVar("request_id")
PEDIDOS = Counter("pedidos_total", "Pedidos recebidos", ["metodo", "status"])
LATENCIA = Histogram("pedido_duracao_seconds", "Duração do pedido", ["rota"],
                     buckets=(0.05, 0.1, 0.25, 0.5, 1.0))
tracer = trace.get_tracer("loja")


def middleware(request):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    request_id_ctx.set(request_id)
    logger.info("requisição recebida", extra={"request_id": request_id})
    with tracer.start_as_current_span("processar_pedido") as span:
        span.set_attribute("pedido.id", request.pedido_id)
        PEDIDOS.labels(metodo="POST", status="201").inc()
        LATENCIA.labels(rota="/pedidos").observe(0.12)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    db.ping()
    return {"status": "pronto"}


@app.get("/metrics")
def metrics():
    return generate_latest()
''',
    "app/worker.py": '''\
import structlog
from opentelemetry import trace
from prometheus_client import Gauge

log = structlog.get_logger()
FILA = Gauge("fila_pendentes", "Jobs aguardando", labelnames=["fila"])
tracer = trace.get_tracer("worker")


def processar(job):
    with tracer.start_as_current_span("processar_job") as span:
        try:
            FILA.labels(fila="pedidos").set(3)
            log.info("job concluído", job_id=job.id, duracao_ms=42)
        except Exception as erro:
            span.record_exception(erro)
            log.exception("job falhou", job_id=job.id)
''',
    "app/legado.py": '''\
import logging

from prometheus_client import Counter

logger = logging.getLogger("legado")
COISAS = Counter("coisas")


def importar():
    print("começando a importação")
    print("lendo arquivo")
    logger.info("importação começou")
    COISAS.inc()
''',
    "web/server.js": '''\
const pino = require("pino");
const logger = pino({ level: "info" });
const client = require("prom-client");
const httpTotal = new client.Counter({ name: "http_requests_total", help: "Requisições HTTP", labelNames: ["method", "status"] });
app.get("/health", (req, res) => res.json({ status: "ok" }));
app.get("/metrics", async (req, res) => res.send(await client.register.metrics()));
console.log("servidor no ar");
logger.info({ requestId: req.id }, "requisição atendida");
''',
    "infra/k8s.yaml": '''\
apiVersion: apps/v1
kind: Deployment
metadata:
  annotations:
    prometheus.io/scrape: "true"
spec:
  template:
    spec:
      containers:
        - name: loja
          livenessProbe: { httpGet: { path: /healthz, port: 8080 } }
          readinessProbe: { httpGet: { path: /readyz, port: 8080 } }
''',
    "app/util.py": '''\
def formatar_moeda(valor):
    return f"R$ {valor:,.2f}"


def slug(texto):
    return texto.strip().lower().replace(" ", "-")
''',
}


def demo() -> dict:
    """Exemplo embutido determinístico, pelo mesmo núcleo do scan."""
    relatorio = analisar_textos(dict(DEMO_ARQUIVOS), origem="exemplo embutido")
    relatorio["leitura"] = {"ignorados_grandes": 0, "ignorados_binarios": 0,
                            "ignorados_testes": 0, "truncado": False}
    return relatorio
