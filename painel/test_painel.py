import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from servidor import ler_dados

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

    def test_gancho_nao_falha_com_entrada_invalida(self):
        with tempfile.TemporaryDirectory() as raiz:
            self.assertEqual(acionar(raiz, "isto não é json").returncode, 0)

    def test_sem_arquivos_ou_com_linha_incompleta(self):
        with tempfile.TemporaryDirectory() as raiz:
            planos = Path(raiz)
            self.assertEqual(ler_dados(planos), {"cartoes": [], "eventos": []})
            (planos / "log.jsonl").write_text('{"evento":"SubagentStart"}\n{"eve', encoding="utf-8")
            self.assertEqual(len(ler_dados(planos)["eventos"]), 1)


if __name__ == "__main__":
    unittest.main()
