"""Testes do ARA 444 Farol: núcleo, scan, CLI, API, gráfico e assets."""

import io
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import cli  # noqa: E402
import farol  # noqa: E402
import grafico  # noqa: E402
import web  # noqa: E402


def cat(relatorio, cat_id):
    return next(c for c in relatorio["categorias"] if c["id"] == cat_id)


class TestDemo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = farol.demo()

    def test_valores_ancora(self):
        r = self.r
        self.assertEqual(r["nota"], 87.4)
        self.assertEqual(r["veredito"], "farol aceso")
        self.assertEqual(r["arquivos_lidos"], 6)
        self.assertEqual(r["linhas_lidas"], 95)
        self.assertEqual(r["arquivos_com_sinal"], 5)
        self.assertEqual(r["cobertura_arquivos_pct"], 83.3)
        self.assertEqual(r["arquivos_sem_sinal"], ["app/util.py"])
        self.assertEqual(r["total_sinais"], 43)
        self.assertEqual(r["sinais_fortes"], 28)
        self.assertEqual(r["sinais_fracos"], 15)

    def test_notas_por_categoria(self):
        esperado = {"metricas": (92.5, 16, 10, 6), "traces": (83.3, 6, 4, 2),
                    "logs": (92.0, 10, 6, 4), "health": (83.3, 6, 4, 2),
                    "correlacao": (86.0, 5, 4, 1)}
        for cat_id, (nota, sinais, fortes, fracos) in esperado.items():
            c = cat(self.r, cat_id)
            self.assertEqual((c["nota"], c["sinais"], c["fortes"],
                              c["fracos"]), (nota, sinais, fortes, fracos))

    def test_rochas_da_demo(self):
        self.assertEqual(len(self.r["rochas"]), 2)
        self.assertEqual(self.r["rochas"][0]["severidade"], "média")
        self.assertIn("Logs improvisados", self.r["rochas"][0]["titulo"])
        self.assertIn("3 print/console.log", self.r["rochas"][0]["detalhe"])
        self.assertEqual(self.r["rochas"][1]["severidade"], "baixa")
        self.assertIn("Métricas sem labels", self.r["rochas"][1]["titulo"])

    def test_demo_deterministica(self):
        self.assertEqual(farol.demo(), farol.demo())


class TestHeuristicas(unittest.TestCase):
    def analisar(self, texto, nome="app.py"):
        return farol.analisar_textos({nome: texto}, origem="teste")

    def test_codigo_sem_sinal_nota_zero(self):
        r = self.analisar("def soma(a, b):\n    return a + b\n")
        self.assertEqual(r["nota"], 0.0)
        self.assertEqual(r["veredito"], "costa escura")
        self.assertEqual(len([x for x in r["rochas"]
                              if x["severidade"] == "alta"]), 5)

    def test_print_eh_fraco_log_estruturado_eh_forte(self):
        r = self.analisar(
            'print("oi")\nlogger.info("oi", extra={"id": 1})\n'
            'logger.info("sem contexto")\n')
        logs = [s for s in r["sinais"] if s["categoria"] == "logs"]
        self.assertEqual([s["qualidade"] for s in logs],
                         ["fraco", "forte", "fraco"])
        self.assertEqual(logs[0]["tipo"], "log-improvisado")

    def test_metrica_com_labels_e_unidade_eh_forte(self):
        r = self.analisar(
            'A = Counter("pedidos_total", "ajuda", ["rota"])\n'
            'B = Counter("coisas")\n')
        metricas = [s for s in r["sinais"] if s["categoria"] == "metricas"]
        self.assertEqual([s["qualidade"] for s in metricas],
                         ["forte", "fraco"])

    def test_health_superficial_vira_rocha(self):
        r = self.analisar('@app.get("/health")\ndef h(): return {"ok": 1}\n')
        titulos = [x["titulo"] for x in r["rochas"]]
        self.assertIn("Health check superficial", titulos)
        self.assertEqual(cat(r, "health")["fortes"], 0)

    def test_ready_e_live_sao_fortes(self):
        r = self.analisar('@app.get("/readyz")\n@app.get("/livez")\n')
        self.assertEqual(cat(r, "health")["fortes"], 2)
        self.assertNotIn("Health check superficial",
                         [x["titulo"] for x in r["rochas"]])

    def test_correlacao_sem_propagacao_vira_rocha(self):
        r = self.analisar("def f(request_id):\n    return request_id\n")
        self.assertIn("Correlação sem propagação",
                      [x["titulo"] for x in r["rochas"]])

    def test_propagacao_por_header_eh_forte(self):
        r = self.analisar(
            'rid = request.headers.get("X-Request-ID")\n')
        corr = [s for s in r["sinais"] if s["categoria"] == "correlacao"]
        self.assertEqual([(s["tipo"], s["qualidade"]) for s in corr],
                         [("propagacao", "forte")])

    def test_span_sem_atributos_vira_rocha(self):
        r = self.analisar(
            'with tracer.start_as_current_span("op"):\n    pass\n')
        self.assertIn("Spans sem atributos nem erro",
                      [x["titulo"] for x in r["rochas"]])

    def test_uma_linha_um_sinal_por_categoria(self):
        r = self.analisar(
            'logger.info("x", extra={"request_id": request_id})\n')
        self.assertEqual(len(r["sinais"]), 2)  # logs + correlação

    def test_trecho_mascara_segredo(self):
        r = self.analisar(
            'logger.info("login", extra={"token": token})\n'
            'api_key = "abcdef0123456789abcdef0123456789"  # /metrics\n')
        trechos = " ".join(s["trecho"] for s in r["sinais"])
        self.assertNotIn("abcdef0123456789", trechos)
        self.assertIn("***", trechos)


class TestScan(unittest.TestCase):
    def test_scan_pasta_real(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            (raiz / "app.py").write_text(
                'import structlog\nlog = structlog.get_logger()\n'
                '@app.get("/readyz")\n', encoding="utf-8")
            (raiz / "node_modules").mkdir()
            (raiz / "node_modules" / "x.js").write_text(
                "console.log(1)\n", encoding="utf-8")
            (raiz / "tests").mkdir()
            (raiz / "tests" / "test_app.py").write_text(
                'print("teste")\n', encoding="utf-8")
            (raiz / ".env").write_text("SEGREDO=1\n", encoding="utf-8")
            (raiz / "binario.py").write_bytes(b"\x00\x01print(1)")
            r = farol.scan(tmp)
            self.assertEqual(r["arquivos_lidos"], 1)
            self.assertEqual(r["leitura"]["ignorados_testes"], 1)
            self.assertEqual(r["leitura"]["ignorados_binarios"], 1)
            self.assertGreater(r["total_sinais"], 0)

    def test_scan_nao_segue_link_simbolico(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            (raiz / "real.py").write_text('print("x")\n', encoding="utf-8")
            try:
                os.symlink(raiz / "real.py", raiz / "atalho.py")
            except (OSError, NotImplementedError):
                self.skipTest("sem symlink neste ambiente")
            r = farol.scan(tmp)
            self.assertEqual(r["arquivos_lidos"], 1)

    def test_scan_pasta_vazia_nota_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = farol.scan(tmp)
            self.assertEqual(r["arquivos_lidos"], 0)
            self.assertEqual(r["nota"], 0.0)

    def test_scan_invalido(self):
        with self.assertRaises(ValueError):
            farol.scan("/nao/existe/ara444")
        with tempfile.NamedTemporaryFile() as f:
            with self.assertRaises(ValueError):
                farol.scan(f.name)


class TestCLI(unittest.TestCase):
    def rodar(self, args):
        saida, erro = io.StringIO(), io.StringIO()
        with redirect_stdout(saida), redirect_stderr(erro):
            codigo = cli.main(args)
        return codigo, saida.getvalue(), erro.getvalue()

    def test_demo_texto(self):
        codigo, saida, _ = self.rodar(["demo"])
        self.assertEqual(codigo, 0)
        self.assertIn("87,4/100", saida)
        self.assertIn("Livro do faroleiro", saida)
        self.assertIn("Rochas", saida)

    def test_demo_json(self):
        codigo, saida, _ = self.rodar(["demo", "--json"])
        self.assertEqual(codigo, 0)
        self.assertEqual(json.loads(saida)["nota"], 87.4)

    def test_help(self):
        for args in (["help"], ["-h"], ["--help"], []):
            codigo, saida, _ = self.rodar(args)
            self.assertEqual(codigo, 0)
            self.assertIn("127.0.0.1:4440", saida)

    def test_comando_invalido(self):
        codigo, _, erro = self.rodar(["voar"])
        self.assertEqual(codigo, 2)
        self.assertIn("inválidos", erro)

    def test_scan_invalido_codigo_2(self):
        codigo, _, erro = self.rodar(["scan", "/nao/existe/ara444"])
        self.assertEqual(codigo, 2)
        self.assertIn("não encontrada", erro)

    def test_grafico_byte_a_byte(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "grafico.svg"
            codigo, _, _ = self.rodar(["grafico", str(destino)])
            self.assertEqual(codigo, 0)
            self.assertEqual(destino.read_bytes(),
                             (RAIZ / "assets" / "grafico.svg").read_bytes())
        self.assertEqual(grafico.gerar(farol.demo()),
                         (RAIZ / "assets" / "grafico.svg")
                         .read_text(encoding="utf-8"))


class TestAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = web.criar_servidor(porta=0)
        cls.porta = cls.servidor.server_address[1]
        cls.fio = threading.Thread(target=cls.servidor.serve_forever,
                                   daemon=True)
        cls.fio.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def pedir(self, rota, metodo="GET", corpo=None):
        dados = None
        cabecalhos = {}
        if corpo is not None:
            dados = corpo if isinstance(corpo, bytes) else \
                json.dumps(corpo).encode()
            cabecalhos["Content-Type"] = "application/json"
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}{rota}", data=dados,
            headers=cabecalhos, method=metodo)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_porta_padrao_4440(self):
        self.assertEqual(web.PORTA, 4440)
        self.assertEqual(web.HOST, "127.0.0.1")

    def test_pagina_do_farol(self):
        status, corpo = self.pedir("/")
        self.assertEqual(status, 200)
        self.assertIn("Livro do faroleiro", corpo)
        self.assertIn("feixe", corpo)
        self.assertNotIn("https://cdn", corpo)
        self.assertNotIn("http://cdn", corpo)

    def test_health_e_demo(self):
        status, corpo = self.pedir("/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(corpo)["ok"])
        status, corpo = self.pedir("/api/demo")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(corpo)["nota"], 87.4)

    def test_scan_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a.py").write_text('print("x")\n', encoding="utf-8")
            status, corpo = self.pedir("/api/scan", "POST", {"path": tmp})
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(corpo)["arquivos_lidos"], 1)

    def test_400(self):
        for corpo in (b"{invalido", {}, {"path": ""}, {"path": 3},
                      {"path": "/nao/existe/ara444"}):
            status, texto = self.pedir("/api/scan", "POST", corpo)
            self.assertEqual(status, 400, corpo)
            self.assertIn("erro", json.loads(texto))

    def test_404_e_405(self):
        self.assertEqual(self.pedir("/nada")[0], 404)
        self.assertEqual(self.pedir("/nada", "POST", {})[0], 404)
        self.assertEqual(self.pedir("/api/scan")[0], 405)
        self.assertEqual(self.pedir("/api/demo", "POST", {})[0], 405)
        self.assertEqual(self.pedir("/", "PUT", {})[0], 405)
        self.assertEqual(self.pedir("/api/health", "DELETE")[0], 405)


class TestArquivosDoProjeto(unittest.TestCase):
    def test_assets_dimensoes(self):
        from PIL import Image
        for nome in ("print.png", "demo.gif"):
            with Image.open(RAIZ / "assets" / nome) as img:
                self.assertEqual(img.size, (820, 460), nome)
        with Image.open(RAIZ / "assets" / "demo.gif") as gif:
            self.assertGreater(gif.n_frames, 8)

    def test_licenca_e_atributos(self):
        licenca = (RAIZ / "LICENSE").read_bytes()
        self.assertEqual(len(licenca), 1064)
        self.assertIn(b"Copyright (c) 2026 allyxzs", licenca)
        atributos = (RAIZ / ".gitattributes").read_text(encoding="utf-8")
        self.assertIn("linguist-language=Python", atributos)

    def test_makefile_com_tabs_e_lancador_executavel(self):
        makefile = (RAIZ / "Makefile").read_text(encoding="utf-8")
        self.assertIn("\n\t", makefile)
        self.assertTrue(os.access(RAIZ / "bin" / "ara444", os.X_OK))


if __name__ == "__main__":
    unittest.main()
