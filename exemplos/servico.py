"""Exemplo mínimo bem instrumentado — aponte o Farol para esta pasta:

    ./bin/ara444 scan exemplos
"""

import contextvars
import logging

from opentelemetry import trace
from prometheus_client import Counter, Histogram

logger = logging.getLogger("exemplo")
request_id_ctx = contextvars.ContextVar("request_id")
PEDIDOS = Counter("pedidos_total", "Pedidos recebidos", ["metodo", "status"])
LATENCIA = Histogram("pedido_duracao_seconds", "Duração do pedido", ["rota"])
tracer = trace.get_tracer("exemplo")


def atender(request):
    request_id = request.headers.get("X-Request-ID", "sem-id")
    request_id_ctx.set(request_id)
    logger.info("requisição recebida", extra={"request_id": request_id})
    with tracer.start_as_current_span("atender") as span:
        span.set_attribute("http.rota", "/pedidos")
        PEDIDOS.labels(metodo="GET", status="200").inc()
        LATENCIA.labels(rota="/pedidos").observe(0.05)


@app.get("/livez")
def livez():
    return {"status": "vivo"}


@app.get("/readyz")
def readyz():
    db.ping()
    return {"status": "pronto"}


@app.get("/metrics")
def metrics():
    return generate_latest()
