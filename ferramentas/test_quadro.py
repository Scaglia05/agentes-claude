import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import quadro

SCRIPT = Path(__file__).resolve().parent / "quadro.py"
ID = "2026-12-09-ideia-de-teste"

# Alarga a janela entre ler e gravar: sem isso os processos mal se sobrepõem e o
# teste de concorrência passaria mesmo sem trava.
LEITURA_LENTA = """
import sys, time, quadro
original = quadro._ler_quadro
def lenta(caminho):
    lido = original(caminho)
    time.sleep(0.1)
    return lido
quadro._ler_quadro = lenta
sys.exit(quadro.main(sys.argv[1:]))
"""


class TesteQuadro(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        # Subpasta inexistente: o script precisa criá-la.
        self.arquivo = Path(pasta.name) / "planos" / "board.json"

    def rodar(self, *argumentos):
        return subprocess.run([sys.executable, str(SCRIPT), *argumentos,
                               "--arquivo", str(self.arquivo)], capture_output=True)

    def cartoes(self):
        return json.loads(self.arquivo.read_text(encoding="utf-8"))["cartoes"]

    def envelhecer(self, trava):
        """Cria uma trava com data antiga, como a deixada por um processo morto."""
        trava.touch()
        antes = time.time() - quadro.TRAVA_ABANDONADA_S - 1
        os.utime(trava, (antes, antes))

    def sobras(self):
        """Arquivos da pasta além do quadro: travas e temporários."""
        return sorted(p.name for p in self.arquivo.parent.iterdir() if p != self.arquivo)

    def test_somas_simultaneas_chegam_ao_total_exato(self):
        self.rodar(ID, "--titulo", "Ideia")
        # Potências de dois: se alguma soma se perder, o total mostra qual.
        processos = [subprocess.Popen(
            [sys.executable, "-c", LEITURA_LENTA, ID, "--somar-tokens", str(2 ** i),
             "--arquivo", str(self.arquivo)],
            cwd=SCRIPT.parent, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            for i in range(8)]
        for processo in processos:
            erro = processo.communicate(timeout=60)[1]
            self.assertEqual(processo.returncode, 0, erro)
        self.assertEqual(self.cartoes()[0]["tokens_reais"], 255)
        self.assertEqual(self.sobras(), [])

    def test_trava_abandonada_nao_impede_a_atualizacao(self):
        self.rodar(ID, "--titulo", "Ideia")
        trava = self.arquivo.with_name("board.json.lock")
        guarda = self.arquivo.with_name("board.json.lock.limpeza")
        # Segundo caso: o processo morreu também no meio da limpeza.
        for travas in ([trava], [trava, guarda]):
            with self.subTest(travas=[t.name for t in travas]):
                for sobra in travas:
                    self.envelhecer(sobra)
                resultado = self.rodar(ID, "--somar-tokens", "5")
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertEqual(self.sobras(), [])
        self.assertEqual(self.cartoes()[0]["tokens_reais"], 10)

    def test_trava_em_uso_faz_desistir_sem_alterar_nada(self):
        self.rodar(ID, "--titulo", "Ideia")
        antes = self.arquivo.read_bytes()
        trava = self.arquivo.with_name("board.json.lock")
        trava.touch()
        with mock.patch("quadro.ESPERA_MAXIMA_S", 0.2):
            with self.assertRaisesRegex(TimeoutError, "board.json.lock"):
                quadro.atualizar(self.arquivo, ID, {"etapa": "revisao"})
        self.assertEqual(self.arquivo.read_bytes(), antes)
        # A trava é de outro processo e precisa continuar lá.
        self.assertTrue(trava.exists())

    def test_erro_durante_a_atualizacao_libera_a_trava(self):
        self.rodar(ID, "--titulo", "Ideia")
        self.assertEqual(self.rodar("2026-12-09-sem-titulo").returncode, 1)
        self.assertEqual(self.sobras(), [])

    def test_cria_cartao_em_arquivo_inexistente(self):
        self.assertEqual(self.rodar(ID, "--titulo", "Ideia").returncode, 0)
        self.assertEqual(self.cartoes(), [{
            "id": ID, "titulo": "Ideia", "etapa": "ficha", "porte": None, "degrau": None,
            "criterio": None, "risco": None, "tokens_estimados": None,
            "tokens_reais": None, "subidas": 0}])

    def test_atualiza_so_os_campos_passados(self):
        self.rodar(ID, "--titulo", "Ideia", "--porte", "M", "--tokens-estimados", "500")
        self.rodar("2026-12-09-outra", "--titulo", "Outra")
        antes = self.cartoes()
        self.assertEqual(self.rodar(ID, "--etapa", "revisao", "--degrau", "4").returncode, 0)
        depois = self.cartoes()
        self.assertEqual(depois[0], {**antes[0], "etapa": "revisao", "degrau": 4})
        self.assertEqual(depois[1], antes[1])

    def test_entrada_invalida_nao_altera_o_arquivo(self):
        self.rodar(ID, "--titulo", "Ideia")
        antes = self.arquivo.read_bytes()
        casos = [
            [ID, "--etapa", "feito"],
            [ID, "--porte", "X"],
            [ID, "--degrau", "9"],
            [ID, "--degrau", "0"],
            [ID, "--tokens-reais", "-1"],
            [ID, "--tokens-estimados", "null"],
            [ID, "--subidas", "-1"],
            [ID, "--titulo", "  "],
            ["2026-12-09-sem-titulo"],
            ["Ideia Solta", "--titulo", "x"],
            [ID + "\n", "--titulo", "x"],
        ]
        for caso in casos:
            with self.subTest(caso=caso):
                self.assertNotEqual(self.rodar(*caso).returncode, 0)
                self.assertEqual(self.arquivo.read_bytes(), antes)

    def test_somar_tokens_sobre_null_valor_e_duas_somas(self):
        self.rodar(ID, "--titulo", "Ideia")
        self.assertIsNone(self.cartoes()[0]["tokens_reais"])
        self.assertEqual(self.rodar(ID, "--somar-tokens", "100").returncode, 0)
        self.assertEqual(self.cartoes()[0]["tokens_reais"], 100)
        self.rodar(ID, "--somar-tokens", "50")
        self.rodar(ID, "--somar-tokens", "0")
        self.assertEqual(self.cartoes()[0]["tokens_reais"], 150)
        self.rodar(ID, "--tokens-reais", "1000")
        self.rodar(ID, "--somar-tokens", "5")
        self.assertEqual(self.cartoes()[0]["tokens_reais"], 1005)

    def test_somar_tokens_invalido_ou_combinado_deixa_quadro_intacto(self):
        self.rodar(ID, "--titulo", "Ideia", "--tokens-reais", "10")
        antes = self.arquivo.read_bytes()
        resultado = self.rodar(ID, "--somar-tokens", "5", "--tokens-reais", "7")
        self.assertEqual(resultado.returncode, 1)
        self.assertIn(b"--somar-tokens", resultado.stderr)
        self.assertNotEqual(self.rodar(ID, "--somar-tokens", "-1").returncode, 0)
        self.assertEqual(self.arquivo.read_bytes(), antes)

    def test_quadro_corrompido_fica_intacto(self):
        self.arquivo.parent.mkdir()
        for conteudo in (b'{"cartoes": [', b'{"outra": 1}', b'[]', b'{"cartoes": [1]}',
                         '{"cartoes": []}'.encode("utf-16")):
            with self.subTest(conteudo=conteudo):
                self.arquivo.write_bytes(conteudo)
                self.assertEqual(self.rodar(ID, "--titulo", "Ideia").returncode, 1)
                self.assertEqual(self.arquivo.read_bytes(), conteudo)

    def test_null_acento_e_bom(self):
        self.arquivo.parent.mkdir()
        self.arquivo.write_text(json.dumps({"cartoes": [
            {"id": ID, "titulo": "Ideia", "tokens_reais": 10}]}), encoding="utf-8-sig")
        resultado = self.rodar(ID, "--tokens-reais", "null", "--risco", "Revisão difícil")
        self.assertEqual(resultado.returncode, 0)
        self.assertIsNone(self.cartoes()[0]["tokens_reais"])
        self.assertIn("Revisão difícil".encode("utf-8"), self.arquivo.read_bytes())

    def test_destino_bloqueado_preserva_o_arquivo_e_apaga_o_temporario(self):
        self.rodar(ID, "--titulo", "Ideia")
        antes = self.arquivo.read_bytes()
        with mock.patch("quadro.os.replace", side_effect=PermissionError) as troca, \
                mock.patch("quadro.time.sleep"):
            with self.assertRaises(PermissionError):
                quadro.atualizar(self.arquivo, ID, {"etapa": "revisao"})
        self.assertEqual(troca.call_count, 3)
        self.assertEqual(self.arquivo.read_bytes(), antes)
        self.assertEqual(list(self.arquivo.parent.iterdir()), [self.arquivo])


if __name__ == "__main__":
    unittest.main()
