"""Farol web do ARA 444: costa rochosa à noite + livro do faroleiro.

Servidor só em 127.0.0.1:4440, fontes do sistema, sem CDN. API JSON
com 200/400/404/405.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import farol

HOST = "127.0.0.1"
PORTA = 4440
MAX_CORPO = 64 * 1024

PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 444 Farol — observabilidade do código local</title>
<style>
  * { box-sizing: border-box; }
  body { margin: 0; background: #081120; color: #e8dcc0;
         font-family: Georgia, "Times New Roman", serif; }
  header { display: flex; flex-wrap: wrap; gap: 10px 22px; align-items: baseline;
           padding: 16px 26px 6px; }
  header h1 { margin: 0; font-size: 30px; letter-spacing: .04em; font-weight: normal; }
  header h1 b { color: #ffd970; font-weight: normal; }
  header .slogan { font-style: italic; color: #a9bdd4; font-size: 16px; }
  header .nota { margin-left: auto; font-size: 17px; color: #dfe9f5; }
  header .nota b { color: #ffd970; font-size: 24px; font-weight: normal; }
  main { display: grid; grid-template-columns: minmax(0, 7fr) minmax(320px, 5fr);
         gap: 18px; padding: 12px 26px 26px; align-items: start; }
  @media (max-width: 900px) { main { grid-template-columns: 1fr; } }

  /* ---------- a costa ---------- */
  .costa { position: relative; border: 3px solid #22344d; border-radius: 6px;
           overflow: hidden; background: linear-gradient(#0b1526 0 62%, #10233d 62% 100%);
           min-height: 540px; box-shadow: 0 14px 34px rgba(0,0,0,.55); }
  .costa svg.cena { position: absolute; inset: 0; width: 100%; height: 100%; }
  .feixe { transform-origin: 151px 178px; animation: girar 14s linear infinite; }
  @keyframes girar { from { transform: rotate(-14deg); } to { transform: rotate(346deg); } }
  .lampada { animation: pulsar 3.5s ease-in-out infinite; }
  @keyframes pulsar { 0%,100% { opacity: .85; } 50% { opacity: 1; } }
  .sinal { position: absolute; transform: translate(-50%,-50%); text-align: center;
           font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 10.5px;
           color: #dfe9f5; cursor: pointer; background: none; border: 0; padding: 2px; }
  .sinal .luz { display: block; width: 13px; height: 13px; margin: 0 auto 2px;
                border-radius: 50%; border: 2px solid rgba(255,255,255,.75);
                animation: acender 14s linear infinite; }
  .sinal.fraco .luz { width: 9px; height: 9px; opacity: .55; border-style: dotted; }
  .sinal span.rotulo { background: rgba(8,17,32,.72); padding: 1px 5px; border-radius: 3px;
                       white-space: nowrap; }
  @keyframes acender {
    0%, 82%, 100% { box-shadow: 0 0 2px 0 rgba(255,217,112,0); filter: brightness(.75); }
    88%, 94% { box-shadow: 0 0 18px 7px rgba(255,217,112,.75); filter: brightness(1.5); }
  }
  .rocha-rotulo { position: absolute; transform: translate(-50%,0); max-width: 150px;
                  text-align: center; font-size: 11.5px; font-style: italic;
                  color: #c8b8a0; text-shadow: 0 1px 3px #000; }
  .legenda { position: absolute; left: 12px; bottom: 10px; display: flex; gap: 12px;
             flex-wrap: wrap; font-family: ui-monospace, Menlo, monospace; font-size: 11px;
             background: rgba(8,17,32,.78); padding: 6px 10px; border-radius: 4px;
             border: 1px solid #2c425f; }
  .legenda i { display: inline-block; width: 10px; height: 10px; border-radius: 50%;
               margin-right: 5px; vertical-align: -1px; }

  /* ---------- livro do faroleiro ---------- */
  .livro { background:
             repeating-linear-gradient(#f3ead2 0 27px, #d9cba6 27px 28px);
           color: #33302a; border-radius: 4px 10px 10px 4px; padding: 20px 22px 18px 34px;
           box-shadow: inset 14px 0 18px rgba(120,90,40,.35), 0 14px 34px rgba(0,0,0,.5);
           border-left: 10px solid #6e3b34; position: relative; }
  .livro::before { content: ""; position: absolute; left: 22px; top: 0; bottom: 0;
                   border-left: 1.5px solid rgba(179,64,46,.55); }
  .livro h2 { margin: 0 0 2px; font-size: 21px; font-weight: normal; letter-spacing: .03em; }
  .livro .sub { font-style: italic; color: #6b5f45; font-size: 13.5px; margin-bottom: 12px; }
  .turno { padding: 7px 0 5px; border-bottom: 1px dashed #c4b28a; cursor: pointer; }
  .turno:hover { background: rgba(255,217,112,.18); }
  .turno .cab { display: flex; justify-content: space-between; align-items: baseline; }
  .turno .hora { font-family: ui-monospace, Menlo, monospace; font-size: 12px; color: #8a6d3b; }
  .turno .nome { font-size: 17px; }
  .turno .valor { font-size: 19px; }
  .turno .obs { font-size: 13.5px; color: #4c4638; line-height: 1.35; }
  .turno .barra { height: 5px; background: #ddd0ac; border-radius: 3px; margin-top: 4px; }
  .turno .barra i { display: block; height: 100%; border-radius: 3px; }
  .rochas { margin-top: 14px; }
  .rochas h3 { margin: 0 0 6px; font-size: 16px; font-weight: normal; }
  .rocha { font-size: 13.5px; line-height: 1.4; padding: 5px 0; border-bottom: 1px dotted #c4b28a; }
  .rocha b { color: #8c2f20; font-weight: normal; }
  .rocha .rec { font-style: italic; color: #5d5138; }
  .detalhe { margin-top: 12px; font-family: ui-monospace, Menlo, monospace; font-size: 12px;
             background: rgba(255,255,255,.45); border: 1px solid #c4b28a; border-radius: 4px;
             padding: 9px 11px; white-space: pre-wrap; word-break: break-word; min-height: 44px; }

  /* ---------- comandos ---------- */
  .comandos { grid-column: 1 / -1; display: flex; flex-wrap: wrap; gap: 10px; align-items: center;
              background: #101e33; border: 1px solid #2c425f; border-radius: 6px; padding: 12px 16px; }
  .comandos label { font-style: italic; color: #a9bdd4; }
  .comandos input { flex: 1 1 280px; font-family: ui-monospace, Menlo, monospace; font-size: 14px;
                    background: #081120; color: #f0e6cc; border: 1px solid #3d5a7d;
                    border-radius: 4px; padding: 9px 11px; }
  .comandos button { font-family: Georgia, serif; font-size: 15px; cursor: pointer;
                     border-radius: 4px; padding: 9px 18px; border: 1px solid #8a6d3b;
                     background: #f5d67b; color: #3a2c10; }
  .comandos button.secundario { background: transparent; color: #f5d67b; }
  .comandos .estado { font-style: italic; color: #a9bdd4; font-size: 14px; }
  footer { padding: 0 26px 22px; color: #7d93ad; font-size: 13px; font-style: italic; }
</style>
</head>
<body>
<header>
  <h1>ARA 444 <b>Farol</b></h1>
  <span class="slogan">O que o sistema conta de si mesmo.</span>
  <span class="nota" id="nota"></span>
</header>
<main>
  <section class="costa" id="costa" aria-label="Costa rochosa à noite com o farol girando">
    <svg class="cena" viewBox="0 0 700 540" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <g fill="#dfe9f5">
        <circle cx="60" cy="46" r="1.8"/><circle cx="180" cy="90" r="1.3" opacity=".7"/>
        <circle cx="300" cy="38" r="1.6"/><circle cx="430" cy="74" r="1.2" opacity=".6"/>
        <circle cx="540" cy="34" r="1.7"/><circle cx="640" cy="96" r="1.3" opacity=".7"/>
        <circle cx="380" cy="130" r="1.1" opacity=".5"/><circle cx="90" cy="150" r="1.1" opacity=".5"/>
        <circle cx="600" cy="160" r="1.2" opacity=".55"/><circle cx="240" cy="120" r="1.1" opacity=".5"/>
      </g>
      <circle cx="632" cy="64" r="24" fill="#e9e2c8"/>
      <circle cx="620" cy="56" r="21" fill="#0b1526" opacity=".32"/>
      <g class="feixe">
        <polygon points="151,178 690,92 690,264" fill="#f5d67b" opacity=".17"/>
        <polygon points="151,178 690,132 690,224" fill="#f5d67b" opacity=".15"/>
        <polygon points="151,178 -160,124 -160,232" fill="#f5d67b" opacity=".07"/>
      </g>
      <!-- torre sobre a rocha -->
      <polygon points="18,540 62,402 150,372 246,420 300,540" fill="#1c2735"/>
      <polygon points="150,372 246,420 214,478 104,462" fill="#26344a"/>
      <polygon points="70,470 128,430 176,462 150,540 84,540" fill="#141e2c"/>
      <polygon points="122,392 136,196 166,196 180,392" fill="#e8e0cc"/>
      <polygon points="127,318 175,318 178,362 124,362" fill="#b3402e"/>
      <polygon points="132,242 170,242 172,278 130,278" fill="#b3402e"/>
      <rect x="128" y="158" width="46" height="40" fill="#22344d"/>
      <circle class="lampada" cx="151" cy="178" r="13" fill="#ffd970"/>
      <circle cx="151" cy="178" r="24" fill="#ffd970" opacity=".18"/>
      <rect x="120" y="192" width="62" height="7" fill="#16233a"/>
      <polygon points="122,158 180,158 151,132" fill="#16233a"/>
      <rect x="144" y="330" width="14" height="30" rx="7" fill="#22344d"/>
      <rect x="146" y="286" width="10" height="14" fill="#ffd970" opacity=".85"/>
      <!-- rochas no mar -->
      <polygon points="392,540 430,468 492,452 540,500 556,540" fill="#1a2534"/>
      <polygon points="430,468 492,452 512,492 452,500" fill="#24334a"/>
      <polygon points="584,540 612,492 656,484 690,516 700,540" fill="#16202f"/>
      <g stroke="#3d6a96" stroke-width="2" fill="none" opacity=".75">
        <path d="M330 452 q16 -8 32 0 t32 0"/><path d="M470 430 q16 -8 32 0 t32 0"/>
        <path d="M596 446 q16 -8 32 0 t32 0"/><path d="M356 500 q16 -8 32 0 t32 0"/>
        <path d="M560 512 q16 -8 32 0 t32 0"/><path d="M300 412 q16 -8 32 0 t32 0"/>
      </g>
      <g fill="#e8f2fb" opacity=".8">
        <ellipse cx="452" cy="502" rx="34" ry="5"/><ellipse cx="640" cy="522" rx="28" ry="4"/>
        <ellipse cx="240" cy="452" rx="30" ry="5"/>
      </g>
    </svg>
    <div id="sinais"></div>
    <div id="rochas-costa"></div>
    <div class="legenda" id="legenda"></div>
  </section>

  <aside class="livro" aria-label="Livro do faroleiro">
    <h2>Livro do faroleiro</h2>
    <div class="sub" id="origem">registros por turno — clique num turno ou numa luz da costa</div>
    <div id="turnos"></div>
    <div class="rochas">
      <h3>Rochas avistadas (pontos cegos)</h3>
      <div id="lista-rochas"></div>
    </div>
    <div class="detalhe" id="detalhe">O feixe gira e acende cada sinal ao passar. Luz cheia = sinal forte; luz vazada = sinal fraco.</div>
  </aside>

  <section class="comandos">
    <label for="pasta">Pasta do projeto:</label>
    <input id="pasta" type="text" placeholder="/home/voce/meu-projeto" autocomplete="off">
    <button id="girar" type="button">Girar o farol sobre a pasta</button>
    <button id="demo" type="button" class="secundario">Voltar ao exemplo</button>
    <span class="estado" id="estado"></span>
  </section>
</main>
<footer>100% local: só leitura de arquivos, sem rede — o servidor escuta apenas em 127.0.0.1:4440.
Heurística textual: o feixe mostra o que está escrito no código, não o que roda em produção.</footer>

<script>
const CORES = { metricas:"#e8a33d", traces:"#5ec8b4", logs:"#e8dcc0",
                health:"#8fd14f", correlacao:"#e86a5e" };
const HORAS = { metricas:"18h00", traces:"20h00", logs:"22h00",
                health:"00h00", correlacao:"02h00" };
const OBS = {
  metricas: c => c.sinais ? `${c.fortes} forte(s) em ${c.arquivos} arquivo(s); tipos: ${c.tipos.join(", ")}.` : "Nenhuma métrica avistada neste turno.",
  traces:   c => c.sinais ? `${c.fortes} forte(s); ${c.tipos.includes("atributo-span") ? "spans com atributos" : "spans sem atributos visíveis"}.` : "Sem traces: o caminho das requisições é escuro.",
  logs:     c => c.sinais ? `${c.fortes} forte(s), ${c.fracos} fraco(s) (print/console ou sem contexto).` : "Nenhum log avistado.",
  health:   c => c.sinais ? `tipos: ${c.tipos.join(", ")}.` : "Sem health check: ninguém sabe se o serviço vive.",
  correlacao: c => c.sinais ? `${c.fortes} forte(s) — ${c.tipos.includes("propagacao") ? "com propagação por header" : "sem propagação visível"}.` : "Sem correlação: cada log é uma ilha.",
};
const fmt = v => v.toFixed(1).replace(".", ",");
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let relatorio = null, filtro = null;

function mostrarDetalhe(texto) { document.getElementById("detalhe").textContent = texto; }

function desenhar() {
  const r = relatorio;
  document.getElementById("nota").innerHTML =
    `nota <b>${fmt(r.nota)}</b>/100 · ${esc(r.veredito)} · ${r.total_sinais} sinais ` +
    `(${r.sinais_fortes} fortes, ${r.sinais_fracos} fracos)`;
  document.getElementById("origem").textContent =
    `${r.origem} — ${r.arquivos_lidos} arquivo(s), ${r.linhas_lidas} linhas, ` +
    `${fmt(r.cobertura_arquivos_pct)}% dos arquivos com algum sinal`;

  // luzes na costa: até 18 sinais, espalhados de forma determinística
  const caixa = document.getElementById("sinais");
  caixa.innerHTML = "";
  const visiveis = r.sinais.filter(s => !filtro || s.categoria === filtro).slice(0, 18);
  visiveis.forEach((s, i) => {
    const x = 34 + (i * 37) % 62;                       // % da largura
    const y = 30 + ((i * 53) % 46);                     // % da altura
    const b = document.createElement("button");
    b.className = "sinal" + (s.qualidade === "fraco" ? " fraco" : "");
    b.style.left = x + "%"; b.style.top = y + "%";
    b.innerHTML = `<i class="luz" style="background:${CORES[s.categoria]};animation-delay:${(i * 0.77).toFixed(2)}s"></i>` +
                  `<span class="rotulo">${esc(s.tipo)}</span>`;
    b.title = `${s.arquivo}:${s.linha}`;
    b.onclick = () => mostrarDetalhe(
      `${s.categoria} · ${s.tipo} · ${s.qualidade}\n${s.arquivo}:${s.linha}\n${s.trecho}`);
    caixa.appendChild(b);
  });

  // rochas rotuladas no mar
  const rc = document.getElementById("rochas-costa");
  rc.innerHTML = "";
  r.rochas.slice(0, 3).forEach((rocha, i) => {
    const d = document.createElement("div");
    d.className = "rocha-rotulo";
    d.style.left = [64, 88, 46][i] + "%";
    d.style.top = [86, 90, 80][i] + "%";
    d.textContent = "⚠ " + rocha.titulo;
    rc.appendChild(d);
  });

  document.getElementById("legenda").innerHTML =
    r.categorias.map(c => `<span><i style="background:${CORES[c.id]}"></i>${esc(c.nome)}</span>`).join("");

  // livro: um turno por categoria
  const turnos = document.getElementById("turnos");
  turnos.innerHTML = "";
  r.categorias.forEach(c => {
    const d = document.createElement("div");
    d.className = "turno";
    d.innerHTML =
      `<div class="cab"><span><span class="hora">${HORAS[c.id]}</span> ` +
      `<span class="nome">${esc(c.nome)}</span></span>` +
      `<span class="valor">${fmt(c.nota)}</span></div>` +
      `<div class="obs">${esc(OBS[c.id](c))}</div>` +
      `<div class="barra"><i style="width:${c.nota}%;background:${CORES[c.id]}"></i></div>`;
    d.onclick = () => {
      filtro = (filtro === c.id) ? null : c.id;
      mostrarDetalhe(filtro
        ? `Turno das ${HORAS[c.id]} — só luzes de ${c.nome} na costa. Clique de novo para ver todas.`
        : "Todas as luzes de volta à costa.");
      desenhar();
    };
    turnos.appendChild(d);
  });

  document.getElementById("lista-rochas").innerHTML = r.rochas.length
    ? r.rochas.map(rocha =>
        `<div class="rocha"><b>[${esc(rocha.severidade)}] ${esc(rocha.titulo)}</b> — ` +
        `${esc(rocha.detalhe)} <span class="rec">→ ${esc(rocha.recomendacao)}</span></div>`).join("")
    : `<div class="rocha">Nenhuma rocha avistada neste turno. Mar calmo.</div>`;
}

async function carregar(url, opcoes) {
  const estado = document.getElementById("estado");
  estado.textContent = "girando o feixe…";
  try {
    const resp = await fetch(url, opcoes);
    const dados = await resp.json();
    if (!resp.ok) throw new Error(dados.erro || ("HTTP " + resp.status));
    relatorio = dados; filtro = null; desenhar();
    estado.textContent = "";
  } catch (e) {
    estado.textContent = "não deu: " + e.message;
  }
}
document.getElementById("demo").onclick = () => carregar("/api/demo");
document.getElementById("girar").onclick = () => {
  const pasta = document.getElementById("pasta").value.trim();
  if (!pasta) { document.getElementById("estado").textContent = "escreva a pasta primeiro"; return; }
  carregar("/api/scan", { method: "POST", headers: { "Content-Type": "application/json" },
                          body: JSON.stringify({ path: pasta }) });
};
document.getElementById("pasta").addEventListener("keydown", e => {
  if (e.key === "Enter") document.getElementById("girar").click();
});
carregar("/api/demo");
</script>
</body>
</html>
"""

ROTAS = {"/", "/api/health", "/api/demo", "/api/scan"}


class Manipulador(BaseHTTPRequestHandler):
    server_version = "ARA444Farol/1.0"

    def log_message(self, *args):  # silêncio: nada de log de acesso
        pass

    def _json(self, status: int, dados: dict) -> None:
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _erro(self, status: int, mensagem: str) -> None:
        self._json(status, {"erro": mensagem})

    def do_GET(self):
        rota = urlparse(self.path).path
        if rota == "/":
            corpo = PAGINA.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
        elif rota == "/api/health":
            self._json(200, {"ok": True, "servico": "ara444-farol",
                             "host": HOST, "porta": PORTA})
        elif rota == "/api/demo":
            self._json(200, farol.demo())
        elif rota in ROTAS:
            self._erro(405, f"método GET não permitido em {rota}")
        else:
            self._erro(404, f"rota desconhecida: {rota}")

    def do_POST(self):
        rota = urlparse(self.path).path
        if rota != "/api/scan":
            if rota in ROTAS:
                self._erro(405, f"método POST não permitido em {rota}")
            else:
                self._erro(404, f"rota desconhecida: {rota}")
            return
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            tamanho = -1
        if tamanho < 0 or tamanho > MAX_CORPO:
            self._erro(400, "corpo inválido ou grande demais")
            return
        try:
            dados = json.loads(self.rfile.read(tamanho) or b"{}")
        except (ValueError, UnicodeDecodeError):
            self._erro(400, "JSON inválido")
            return
        if not isinstance(dados, dict) or not isinstance(dados.get("path"), str) \
                or not dados["path"].strip():
            self._erro(400, 'esperado {"path": "<pasta local>"}')
            return
        try:
            self._json(200, farol.scan(dados["path"]))
        except ValueError as erro:
            self._erro(400, str(erro))

    def _metodo_errado(self):
        rota = urlparse(self.path).path
        if rota in ROTAS:
            self._erro(405, f"método {self.command} não permitido em {rota}")
        else:
            self._erro(404, f"rota desconhecida: {rota}")

    do_PUT = _metodo_errado
    do_DELETE = _metodo_errado
    do_PATCH = _metodo_errado
    do_HEAD = _metodo_errado


def criar_servidor(porta: int = PORTA) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((HOST, porta), Manipulador)


def servir() -> None:
    servidor = criar_servidor()
    print(f"ARA 444 Farol em http://{HOST}:{PORTA} (Ctrl+C para apagar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
