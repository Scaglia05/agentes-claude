"""Testes do instalador: todo destino é uma pasta temporária."""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import instalar

ORIGEM = instalar.ORIGEM
INICIO = instalar.MARCA_INICIO.encode()
ESPERADOS = {
    ".claude/agents/arquiteto.md", ".claude/agents/implementador.md",
    ".claude/agents/orquestrador.md", ".claude/agents/revisor.md",
    ".claude/agents/front.md", ".claude/agents/seguranca.md",
    ".claude/hooks/registrar.py", ".claude/settings.json", "CLAUDE.md",
    "painel/servidor.py", "painel/index.html", "painel/editor.html",
    "ferramentas/quadro.py", "docs/planos/_modelo-ficha.md",
    "docs/exemplos/ficha-exemplo-porte-p.md",
    "AGENTS.md", "ferramentas/registro.py",
}


class TesteInstalar(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.destino = Path(pasta.name)

    def rodar(self, *extras, destino=None):
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(saida):
            codigo = instalar.main([str(self.destino if destino is None else destino), *extras])
        return codigo, saida.getvalue()

    def escrever(self, caminho, conteudo):
        alvo = self.destino / caminho
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_bytes(conteudo)

    def ler(self, caminho):
        return (self.destino / caminho).read_bytes()

    def retrato(self):
        # Inclui as pastas, para que uma pasta vazia criada também apareça.
        return {p.relative_to(self.destino).as_posix(): p.read_bytes() if p.is_file() else None
                for p in self.destino.rglob("*")}

    def ajustes_origem(self):
        return json.loads((ORIGEM / ".claude/settings.json").read_text(encoding="utf-8-sig"))

    def test_destino_vazio(self):
        self.assertEqual(self.rodar()[0], 0)
        arquivos = {c for c, conteudo in self.retrato().items() if conteudo is not None}
        self.assertEqual(arquivos, ESPERADOS)
        for caminho in ESPERADOS - set(instalar.MESCLADOS):
            self.assertEqual(self.ler(caminho), (ORIGEM / caminho).read_bytes(), caminho)
        for caminho in instalar.MESCLADOS:
            regras = self.ler(caminho)
            self.assertEqual(regras.count(INICIO), 1, caminho)
            self.assertEqual(regras.count(instalar.MARCA_FIM.encode()), 1, caminho)

    def test_ajustes_que_perderiam_dados_nao_sao_regravados(self):
        for conteudo in (b'{"model": "a", "model": "b"}', b'{"x": 1e400}', b'{"x": NaN}'):
            with self.subTest(conteudo=conteudo):
                self.escrever(".claude/settings.json", conteudo)
                self.assertIn("conflito", self.rodar()[1])
                self.assertEqual(self.ler(".claude/settings.json"), conteudo)

    def test_regras_copiadas_a_mao_nao_sao_duplicadas(self):
        conteudo = (ORIGEM / "CLAUDE.md").read_bytes()
        self.escrever("CLAUDE.md", b"# Meu projeto\n\n" + conteudo)
        self.rodar()
        self.assertEqual(self.ler("CLAUDE.md"), b"# Meu projeto\n\n" + conteudo)

    def test_segunda_execucao_nao_muda_nada(self):
        self.rodar()
        antes = self.retrato()
        codigo, saida = self.rodar()
        self.assertEqual(codigo, 0)
        self.assertEqual(self.retrato(), antes)
        self.assertIn("Conflitos e avisos: 0", saida)

    def test_claude_md_do_usuario(self):
        self.escrever("CLAUDE.md", b"# Meu projeto")
        self.rodar()
        self.rodar()
        regras = self.ler("CLAUDE.md")
        self.assertTrue(regras.startswith(b"# Meu projeto\n\n" + INICIO))
        self.assertEqual(regras.count(INICIO), 1)

    def test_agents_md_do_usuario_e_preservado(self):
        original = b"\xef\xbb\xbf# Meu projeto\r\n\r\nUse tabs.\r\n"
        self.escrever("AGENTS.md", original)
        self.assertEqual(self.rodar()[0], 0)
        antes = self.retrato()
        self.rodar()
        self.assertEqual(self.retrato(), antes)
        texto = self.ler("AGENTS.md")
        self.assertTrue(texto.startswith(original + b"\r\n" + INICIO))
        self.assertEqual(texto.count(INICIO), 1)
        self.assertEqual(texto.count(b"\n"), texto.count(b"\r\n"))

    def test_agents_md_que_nao_da_para_ler_fica_intacto(self):
        original = "# Meu projeto\r\n".encode("utf-16")
        self.escrever("AGENTS.md", original)
        codigo, saida = self.rodar()
        self.assertEqual(codigo, 0)
        self.assertEqual(self.ler("AGENTS.md"), original)
        self.assertRegex(saida, r"conflito +AGENTS\.md")

    def test_claude_md_com_bom_e_crlf(self):
        original = b"\xef\xbb\xbf# Meu projeto\r\n"
        self.escrever("CLAUDE.md", original)
        self.rodar()
        regras = self.ler("CLAUDE.md")
        self.assertTrue(regras.startswith(original + b"\r\n" + INICIO))
        self.assertEqual(regras.count(b"\n"), regras.count(b"\r\n"))

    def test_mescla_settings(self):
        meu = {"matcher": "Bash", "hooks": [{"type": "command", "command": "meu"}]}
        self.escrever(".claude/settings.json", json.dumps(
            {"model": "opus", "agent": "outro", "hooks": {"PreToolUse": [meu]}}).encode())
        codigo, saida = self.rodar()
        self.assertEqual(codigo, 0)
        ajustes = json.loads(self.ler(".claude/settings.json"))
        base = self.ajustes_origem()
        self.assertEqual((ajustes["model"], ajustes["agent"]), ("opus", "outro"))
        self.assertEqual(ajustes["effortLevel"], base["effortLevel"])
        self.assertEqual(ajustes["hooks"]["PreToolUse"], [meu, *base["hooks"]["PreToolUse"]])
        self.assertEqual(ajustes["hooks"]["SubagentStop"], base["hooks"]["SubagentStop"])
        self.assertIn("o orquestrador não será o padrão", saida)
        antes = self.retrato()
        self.rodar()
        self.assertEqual(self.retrato(), antes)

    def test_grupo_equivalente_nao_duplica_nem_reformata(self):
        base = self.ajustes_origem()
        # Matcher "*" equivale a não ter matcher.
        base["hooks"]["SubagentStart"][0]["matcher"] = "*"
        original = json.dumps(base).encode()
        self.escrever(".claude/settings.json", original)
        self.rodar()
        self.assertEqual(self.ler(".claude/settings.json"), original)

    def test_settings_que_nao_da_para_mesclar_fica_intacto(self):
        for original in (b'{"agent": ', b"[]", b'{"hooks": []}',
                         b'{"hooks": {"PreToolUse": {}}}', b"\xff\xfe{\x00}\x00"):
            with self.subTest(original=original):
                self.escrever(".claude/settings.json", original)
                codigo, saida = self.rodar()
                self.assertEqual(codigo, 0)
                self.assertEqual(self.ler(".claude/settings.json"), original)
                self.assertRegex(saida, r"conflito +\.claude/settings\.json")

    def test_claude_md_em_utf16_fica_intacto(self):
        for codificacao in ("utf-16", "utf-16-le"):
            with self.subTest(codificacao=codificacao):
                original = "# Meu projeto\r\n".encode(codificacao)
                self.escrever("CLAUDE.md", original)
                codigo, saida = self.rodar()
                self.assertEqual(codigo, 0)
                self.assertEqual(self.ler("CLAUDE.md"), original)
                self.assertIn("não está em UTF-8", saida)

    def test_arquivos_diferentes_sao_mantidos_e_bloqueiam_os_hooks(self):
        meus = {".claude/agents/revisor.md": b"meu revisor",
                ".claude/agents/orquestrador.md": b"meu orquestrador",
                ".claude/hooks/registrar.py": b"print('meu')"}
        for ajustes_previos in (None, b'{"model": "opus"}'):
            with self.subTest(ajustes_previos=ajustes_previos):
                (self.destino / ".claude/settings.json").unlink(missing_ok=True)
                if ajustes_previos:
                    self.escrever(".claude/settings.json", ajustes_previos)
                for caminho, conteudo in meus.items():
                    self.escrever(caminho, conteudo)
                codigo, saida = self.rodar()
                self.assertEqual(codigo, 0)
                for caminho, conteudo in meus.items():
                    self.assertEqual(self.ler(caminho), conteudo)
                ajustes = json.loads(self.ler(".claude/settings.json"))
                self.assertNotIn("hooks", ajustes)
                self.assertEqual(ajustes["agent"], "orquestrador")
                self.assertIn("hooks não acrescentados", saida)
                self.assertIn("usará o agente que já estava no destino", saida)

    def test_arquivo_convertido_para_crlf_nao_e_conflito(self):
        self.rodar()
        for caminho in ESPERADOS:
            self.escrever(caminho, self.ler(caminho).replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        antes = self.retrato()
        self.assertIn("Conflitos e avisos: 0", self.rodar()[1])
        self.assertEqual(self.retrato(), antes)

    def test_simular_nao_altera_nada(self):
        codigo, saida = self.rodar("--simular")
        self.assertEqual(codigo, 0)
        self.assertEqual(self.retrato(), {})
        for caminho in ESPERADOS:
            self.assertIn(caminho, saida)

        self.escrever("CLAUDE.md", b"# Meu projeto\n")
        self.escrever(".claude/settings.json", b'{"model": "opus"}')
        antes = self.retrato()
        saida = self.rodar("--simular")[1]
        self.assertEqual(self.retrato(), antes)
        self.assertRegex(saida, r"acrescentar +CLAUDE\.md")
        self.assertRegex(saida, r"acrescentar +\.claude/settings\.json")

    def test_destino_invalido(self):
        arquivo = self.destino / "arquivo.txt"
        arquivo.write_bytes(b"x")
        for destino in (self.destino / "nao-existe", arquivo, ""):
            with self.subTest(destino=destino):
                self.assertEqual(self.rodar(destino=destino)[0], 2)
        # A "base" aqui é a própria pasta temporária: o repositório real não é alvo.
        with mock.patch("instalar.ORIGEM", self.destino):
            self.assertEqual(self.rodar()[0], 2)
        self.assertEqual(self.retrato(), {"arquivo.txt": b"x"})

    def test_falha_de_escrita_e_informada(self):
        # "docs" como arquivo impede criar docs/planos.
        self.escrever("docs", b"meu arquivo")
        codigo, saida = self.rodar()
        self.assertEqual(codigo, 1)
        self.assertEqual(self.ler("docs"), b"meu arquivo")
        self.assertRegex(saida, r"erro +docs/planos/_modelo-ficha\.md")

    def test_quadro_instalado_funciona_no_destino(self):
        self.rodar()
        resultado = subprocess.run(
            [sys.executable, "-B", "ferramentas/quadro.py", "2026-12-09-teste", "--titulo", "T"],
            cwd=self.destino, capture_output=True)
        self.assertEqual(resultado.returncode, 0)
        self.assertTrue((self.destino / "docs/planos/board.json").is_file())


if __name__ == "__main__":
    unittest.main()
