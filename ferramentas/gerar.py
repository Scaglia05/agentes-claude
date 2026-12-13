"""Monta, a partir de agentes/, os arquivos de cada modo de uso.

Uso: python ferramentas/gerar.py
"""
import re
import sys
from pathlib import Path

import adaptador_claude
from quadro import gravar_atomico

RAIZ = Path(__file__).resolve().parent.parent

# Ordem em que os papéis aparecem nos arquivos; a do alfabeto separaria o fluxo.
ORDEM = ("orquestrador", "arquiteto", "implementador", "front", "revisor", "seguranca")
# Separa o corpo completo (subagentes) do resumo que vai nos arquivos de um agente só.
SEPARADOR = "<!-- universal -->\n"


def ler_agente(arquivo):
    """Campos do cabeçalho, mais "corpo" e "universal"."""
    # read_text já converte CRLF, então o resultado não depende de como o git baixou.
    texto = Path(arquivo).read_text(encoding="utf-8-sig")
    _, cabecalho, resto = texto.split("---\n", 2)
    agente = dict(linha.split(": ", 1) for linha in cabecalho.splitlines())
    agente["corpo"], agente["universal"] = resto.split(SEPARADOR)
    return agente


def preencher(texto, valores):
    """Troca {{nome}} pelo valor; marcador sem valor é erro, para não sair literal no arquivo."""
    def trocar(achado):
        if achado[1] not in valores:
            raise ValueError(f"marcador sem valor: {achado[0]}")
        return valores[achado[1]]

    return re.sub(r"\{\{(\w+)\}\}", trocar, texto)


def _papel(nome, agente):
    return (f"### {agente['apelido']} ({agente.get('funcao', nome)})\n\n"
            f"Nível {agente['nivel']}; {agente['permissao']}.\n\n{agente['universal'].strip()}")


def montar(raiz=RAIZ):
    """Dicionário {caminho relativo: texto} de tudo que sai da fonte."""
    fonte = Path(raiz) / "agentes"
    agentes = {nome: ler_agente(fonte / f"{nome}.md") for nome in ORDEM}
    saidas = {}
    for nome, agente in agentes.items():
        saidas[f"{adaptador_claude.PASTA}/{nome}.md"] = (
            adaptador_claude.cabecalho(nome, agente)
            + preencher(agente["corpo"], adaptador_claude.MARCADORES))

    def ler(nome):
        return (fonte / nome).read_text(encoding="utf-8-sig")

    papeis = "\n\n".join(_papel(nome, agente) for nome, agente in agentes.items())
    comum = preencher(ler("_comum.md"), {"papeis": papeis}).strip()
    for saida, moldura in (("TIME.md", "_universal.md"), ("AGENTS.md", "_projeto.md")):
        saidas[saida] = preencher(ler(moldura), {"comum": comum})
    return saidas


def gravar(raiz=RAIZ):
    """Grava só o que mudou e devolve a lista desses caminhos."""
    raiz = Path(raiz)
    mudados = []
    for caminho, texto in montar(raiz).items():
        alvo = raiz / caminho
        # Comparar ignorando CRLF evita reescrever tudo em um clone com autocrlf.
        if not alvo.is_file() or alvo.read_text(encoding="utf-8") != texto:
            gravar_atomico(alvo, texto)
            mudados.append(caminho)
    return mudados


def main():
    # Console redirecionado no Windows usa cp1252 e quebraria em caracteres fora dele.
    for saida in (sys.stdout, sys.stderr):
        if hasattr(saida, "reconfigure"):
            saida.reconfigure(errors="replace")
    try:
        mudados = gravar()
    except (OSError, ValueError, KeyError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    for caminho in mudados:
        print(f"  gravado {caminho}")
    print(f"Arquivos atualizados: {len(mudados)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
