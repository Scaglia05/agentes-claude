"""Testes da fonte neutra e dos arquivos montados a partir dela."""
import re
import shutil
import tempfile
import unittest
from pathlib import Path

import adaptador_claude
import gerar

RAIZ = gerar.RAIZ
# Folga sobre o tamanho atual; acima disso o arquivo fica incômodo de colar em um chat.
LIMITE_TIME_MD = 5500

# Nada que prenda o texto a um fornecedor, modelo ou ferramenta.
PRESO_A_FERRAMENTA = (r"claude|anthropic|openai|chatgpt|gpt|gemini|copilot|cursor|codex|llama|mistral|"
                      r"opus|sonnet|haiku|fable|grep|glob|bash|websearch|webfetch|explore")
# O arquivo universal vale para qualquer projeto, então também não cita linguagem nem programa.
LINGUAGENS = (r"python|javascript|typescript|java|html|css|js|sql|c#|dotnet|pytest|arduino|node|"
              r"git|hooks?")


def citados(texto, padrao):
    return re.findall(rf"(?<![\w-])(?:{padrao})(?![\w-])", texto, re.IGNORECASE)


class TesteArquivosMontados(unittest.TestCase):
    def test_versionados_batem_com_a_fonte(self):
        # Falha se alguém editar um arquivo montado à mão ou esquecer de rodar gerar.py.
        for caminho, texto in gerar.montar().items():
            with self.subTest(caminho=caminho):
                self.assertEqual((RAIZ / caminho).read_text(encoding="utf-8"), texto,
                                 "edite em agentes/ e rode: python ferramentas/gerar.py")

    def test_nao_sobra_agente_sem_fonte(self):
        montados = {c for c in gerar.montar() if c.startswith(adaptador_claude.PASTA)}
        na_pasta = {f"{adaptador_claude.PASTA}/{a.name}"
                    for a in (RAIZ / adaptador_claude.PASTA).glob("*.md")}
        self.assertEqual(na_pasta, montados)
        fontes = {a.stem for a in (RAIZ / "agentes").glob("*.md") if not a.name.startswith("_")}
        self.assertEqual(fontes, set(gerar.ORDEM))

    def test_cabecalho_do_claude_code_nao_mudou(self):
        # Valores que os agentes tinham antes da fonte neutra: mudar aqui muda custo e permissão.
        esperado = {
            "arquiteto": ("Read, Grep, Glob, Write, WebSearch, WebFetch", "opus", "high", "blue"),
            "front": ("Read, Grep, Glob, Edit, Write, Bash", "sonnet", "medium", "pink"),
            "implementador": ("Read, Grep, Glob, Edit, Write, Bash", "sonnet", "medium", "orange"),
            "orquestrador": (None, "opus", "medium", "purple"),
            "revisor": ("Read, Grep, Glob, Bash", "sonnet", "high", "red"),
            "seguranca": ("Read, Grep, Glob, Bash", "opus", "high", "green"),
        }
        montados = gerar.montar()
        for nome, valores in esperado.items():
            with self.subTest(agente=nome):
                cabecalho = montados[f".claude/agents/{nome}.md"].split("---\n")[1]
                campos = dict(l.split(": ", 1) for l in cabecalho.splitlines() if not l.startswith("#"))
                self.assertEqual(campos["name"], nome)
                self.assertEqual(tuple(campos.get(c) for c in ("tools", "model", "effort", "color")),
                                 valores)

    def test_nenhum_marcador_sobra(self):
        for caminho, texto in gerar.montar().items():
            with self.subTest(caminho=caminho):
                self.assertNotRegex(texto, r"\{\{|<!-- universal")

    def test_adaptacao_vem_antes_e_exige_aprovacao(self):
        montados = gerar.montar()
        for caminho in ("TIME.md", "AGENTS.md"):
            with self.subTest(caminho=caminho):
                texto = montados[caminho]
                self.assertLess(texto.index("## Adaptação"), texto.index("## Regras"))
                secao = texto.split("## Adaptação")[1].split("## Regras")[0]
                self.assertIn("espere a confirmação (ela não aprova ficha)", secao)
                self.assertIn("não substitua nem altere arquivo existente", secao)
                self.assertIn("conferiu o formato", secao)
                self.assertIn("só depois da aprovação", secao)

    def test_marcador_desconhecido_e_erro(self):
        with self.assertRaisesRegex(ValueError, "naoexiste"):
            gerar.preencher("antes {{naoexiste}} depois", {})

    def test_gravar_duas_vezes_e_restaurar_edicao(self):
        with tempfile.TemporaryDirectory() as pasta:
            copia = Path(pasta)
            shutil.copytree(RAIZ / "agentes", copia / "agentes")
            self.assertEqual(sorted(gerar.gravar(copia)), sorted(gerar.montar()))
            primeira = {c: (copia / c).read_bytes() for c in gerar.montar()}
            self.assertEqual(gerar.gravar(copia), [])
            # CRLF é o que o git do Windows entrega: não conta como diferença.
            (copia / "TIME.md").write_bytes(primeira["TIME.md"].replace(b"\n", b"\r\n"))
            self.assertEqual(gerar.gravar(copia), [])
            (copia / "AGENTS.md").write_bytes(b"editado\n")
            self.assertEqual(gerar.gravar(copia), ["AGENTS.md"])
            self.assertEqual({c: (copia / c).read_bytes().replace(b"\r\n", b"\n") for c in primeira},
                             primeira)


class TesteFonteNeutra(unittest.TestCase):
    def test_fonte_nao_cita_modelo_nem_ferramenta(self):
        for arquivo in (RAIZ / "agentes").glob("*.md"):
            with self.subTest(arquivo=arquivo.name):
                self.assertEqual(citados(arquivo.read_text(encoding="utf-8"), PRESO_A_FERRAMENTA), [])

    def test_nivel_e_permissao_validos_e_coerentes(self):
        for nome in gerar.ORDEM:
            with self.subTest(agente=nome):
                agente = gerar.ler_agente(RAIZ / "agentes" / f"{nome}.md")
                self.assertIn(agente["nivel"], adaptador_claude.MODELOS)
                self.assertIn(agente["permissao"], ("só lê", "edita"))
                ferramentas = adaptador_claude.AGENTES[nome]["ferramentas"]
                if agente["permissao"] == "só lê":
                    self.assertNotIn("Edit", ferramentas)

    def test_apelidos_iguais_aos_das_regras(self):
        regras = (RAIZ / "CLAUDE.md").read_text(encoding="utf-8")
        for nome in gerar.ORDEM:
            apelido = gerar.ler_agente(RAIZ / "agentes" / f"{nome}.md")["apelido"]
            self.assertIn(f"{apelido} = {nome}", regras)


class TesteUniversal(unittest.TestCase):
    def setUp(self):
        self.texto = gerar.montar()["TIME.md"]

    def test_curto_para_colar(self):
        self.assertLessEqual(len(self.texto), LIMITE_TIME_MD)

    def test_sem_fornecedor_modelo_ferramenta_ou_linguagem(self):
        # "--json" é o pedido de exemplo do usuário, não uma exigência do time.
        self.assertEqual(citados(self.texto, f"{PRESO_A_FERRAMENTA}|{LINGUAGENS}"), [])
        self.assertNotRegex(self.texto, r"ferramentas/|docs/|\.claude|\.py\b")

    def test_so_markdown(self):
        # Fora do bloco da ficha, nada de HTML: nem toda conversa o mostra.
        sem_blocos = re.sub(r"```.*?```", "", self.texto, flags=re.DOTALL)
        self.assertNotRegex(sem_blocos, r"<[a-zA-Z!/]")

    def test_autossuficiente(self):
        for trecho in ("Alfa", "Sigma", "Beta", "Pixel", "Lupa", "Ômega", "**PARE**",
                       "conversa nova", "# Ficha:"):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, self.texto)
        self.assertEqual(re.findall(r"^## (\d)\. ", self.texto, re.MULTILINE), list("1234567"))


if __name__ == "__main__":
    unittest.main()
