import contextlib
import io
import json
import os
import tempfile
import unittest

from contar_linhas import contar_pasta, main


class TesteContarLinhas(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.pasta = temporaria.name

    def criar(self, caminho, conteudo):
        completo = os.path.join(self.pasta, caminho)
        os.makedirs(os.path.dirname(completo), exist_ok=True)
        with open(completo, "wb") as arquivo:
            arquivo.write(conteudo)

    def executar(self, pasta, *extras):
        saida, erro = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erro):
            codigo = main([pasta, *extras])
        return codigo, saida.getvalue(), erro.getvalue()

    def test_conta_apenas_linhas_nao_vazias_em_ordem_decrescente(self):
        self.criar("a.js", b"x\n")
        self.criar("b.py", b"x\n\n   \ny\n")
        self.criar("sub/c.PY", b"z")
        self.assertEqual(
            contar_pasta(self.pasta), [("Python", 2, 3), ("JavaScript", 1, 1)]
        )

    def test_ignora_pastas_e_extensoes_desconhecidas(self):
        for pasta in (".git", "node_modules", "bin", "obj"):
            self.criar(f"sub/{pasta}/a.py", b"x\n")
        self.criar("imagem.png", b"x\n")
        self.assertEqual(contar_pasta(self.pasta), [])

    def test_arquivo_fora_do_utf8_e_com_bom(self):
        self.criar("latin1.py", "ação\n".encode("latin-1"))
        self.criar("bom.py", b"\xef\xbb\xbf\nx\n")
        self.assertEqual(contar_pasta(self.pasta), [("Python", 2, 2)])

    def test_utf16_e_pasta_com_maiusculas(self):
        self.criar("a.ps1", "x\n\ny\n".encode("utf-16"))
        self.criar("Bin/b.py", b"x\n")
        self.assertEqual(contar_pasta(self.pasta), [("PowerShell", 1, 2)])

    def test_imprime_tabela(self):
        self.criar("a.py", b"x\n")
        codigo, saida, _ = self.executar(self.pasta)
        self.assertEqual(codigo, 0)
        self.assertEqual(
            [linha.split() for linha in saida.splitlines()],
            [["Linguagem", "Arquivos", "Linhas"], ["Python", "1", "1"]],
        )

    def test_json_com_dados(self):
        self.criar("a.py", b"x\n")
        codigo, saida, _ = self.executar(self.pasta, "--json")
        self.assertEqual(codigo, 0)
        self.assertEqual(
            json.loads(saida), [{"linguagem": "Python", "arquivos": 1, "linhas": 1}]
        )

    def test_json_pasta_vazia(self):
        codigo, saida, _ = self.executar(self.pasta, "--json")
        self.assertEqual(codigo, 0)
        self.assertEqual(json.loads(saida), [])

    def test_json_pasta_inexistente(self):
        codigo, saida, _ = self.executar(
            os.path.join(self.pasta, "nao_existe"), "--json"
        )
        self.assertEqual(codigo, 2)
        self.assertEqual(saida, "")

    def test_pasta_inexistente(self):
        codigo, saida, erro = self.executar(os.path.join(self.pasta, "nao_existe"))
        self.assertEqual(codigo, 2)
        self.assertEqual(saida, "")
        self.assertIn("pasta não encontrada", erro)


if __name__ == "__main__":
    unittest.main()
