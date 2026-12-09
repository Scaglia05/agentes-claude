import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from servidor import Painel, ler_dados

GANCHO = Path(__file__).resolve().parent.parent / ".claude" / "hooks" / "registrar.py"


def acionar(raiz, entrada):
    return subprocess.run([sys.executable, str(GANCHO)], input=entrada.encode("utf-8"),
                          env={**os.environ, "CLAUDE_PROJECT_DIR": raiz}, capture_output=True)


class TestePainel(unittest.TestCase):
    def test_gancho_grava_sem_o_prompt(self):
        with tempfile.TemporaryDirectory() as raiz:
            acionar(raiz, json.dumps({"hook_event_name": "PreToolUse", "tool_input": {
                "subagent_type": "revisor", "description": "Revisão", "prompt": "segredo"}}))
            eventos = ler_dados(Path(raiz) / "docs" / "planos")["eventos"]
            self.assertEqual(eventos[0]["agente"], "revisor")
            self.assertEqual(eventos[0]["descricao"], "Revisão")
            self.assertNotIn("segredo", json.dumps(eventos))

    def test_gancho_ignora_agente_sem_tipo(self):
        with tempfile.TemporaryDirectory() as raiz:
            acionar(raiz, json.dumps({"hook_event_name": "SubagentStop", "agent_id": "x"}))
            acionar(raiz, json.dumps({"hook_event_name": "SubagentStop", "agent_type": "revisor", "agent_id": "y"}))
            eventos = ler_dados(Path(raiz) / "docs" / "planos")["eventos"]
            self.assertEqual([e["id"] for e in eventos], ["y"])

    def test_gancho_move_o_cartao_aberto_mais_recente(self):
        with tempfile.TemporaryDirectory() as raiz:
            pasta = Path(raiz)
            (pasta / "ferramentas").mkdir()
            origem = Path(__file__).resolve().parent.parent / "ferramentas" / "quadro.py"
            (pasta / "ferramentas" / "quadro.py").write_bytes(origem.read_bytes())
            quadro = pasta / "docs" / "planos" / "board.json"
            quadro.parent.mkdir(parents=True)
            cartao = {"id": "2026-01-01-ideia", "titulo": "Ideia", "etapa": "aprovacao"}
            antigo = {"id": "2025-01-01-velha", "titulo": "Velha", "etapa": "concluido"}
            quadro.write_text(json.dumps({"cartoes": [antigo, cartao]}), encoding="utf-8")
            acionar(raiz, json.dumps({"hook_event_name": "SubagentStart", "agent_type": "implementador", "agent_id": "a"}))
            etapas = [c["etapa"] for c in json.loads(quadro.read_text(encoding="utf-8"))["cartoes"]]
            self.assertEqual(etapas, ["concluido", "implementacao"])
            acionar(raiz, json.dumps({"hook_event_name": "SubagentStart", "agent_type": "revisor", "agent_id": "b"}))
            etapas = [c["etapa"] for c in json.loads(quadro.read_text(encoding="utf-8"))["cartoes"]]
            self.assertEqual(etapas, ["concluido", "revisao"])

    def test_gancho_nao_falha_com_entrada_invalida(self):
        with tempfile.TemporaryDirectory() as raiz:
            self.assertEqual(acionar(raiz, "isto não é json").returncode, 0)

    def test_sem_arquivos_ou_com_linha_incompleta(self):
        with tempfile.TemporaryDirectory() as raiz:
            planos = Path(raiz)
            self.assertEqual(ler_dados(planos), {"cartoes": [], "eventos": []})
            (planos / "log.jsonl").write_text('{"evento":"SubagentStart"}\n{"eve', encoding="utf-8")
            self.assertEqual(len(ler_dados(planos)["eventos"]), 1)


class TesteRotas(unittest.TestCase):
    def setUp(self):
        # Porta 0: o sistema escolhe uma livre, sem conflitar com um painel aberto.
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), Painel)
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        self.addCleanup(servidor.server_close)
        self.addCleanup(servidor.shutdown)
        self.base = f"http://127.0.0.1:{servidor.server_address[1]}"
        # Sem proxy: variáveis de ambiente não podem desviar o acesso local.
        self.abrir = urllib.request.build_opener(urllib.request.ProxyHandler({})).open

    def test_editor_responde_html(self):
        with self.abrir(self.base + "/editor", timeout=5) as resposta:
            self.assertEqual(resposta.status, 200)
            self.assertEqual(resposta.headers.get_content_type(), "text/html")
            self.assertIn('id="formulario"', resposta.read().decode("utf-8"))

    def test_rota_desconhecida(self):
        for caminho in ("/nada", "/editor.html", "/../CLAUDE.md"):
            with self.subTest(caminho=caminho):
                with self.assertRaises(urllib.error.HTTPError) as contexto:
                    self.abrir(self.base + caminho, timeout=5)
                self.assertEqual(contexto.exception.code, 404)
                contexto.exception.close()


if __name__ == "__main__":
    unittest.main()
