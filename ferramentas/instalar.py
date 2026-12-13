"""Instala o time de agentes em outro projeto sem sobrescrever nem apagar nada.

Uso: python ferramentas/instalar.py <destino> [--simular]
"""
import argparse
import json
import math
import os
import sys
from collections import namedtuple
from pathlib import Path

from quadro import gravar_atomico

ORIGEM = Path(__file__).resolve().parent.parent

REGISTRAR = ".claude/hooks/registrar.py"
ORQUESTRADOR = ".claude/agents/orquestrador.md"
AJUSTES = ".claude/settings.json"
REGRAS = "CLAUDE.md"
# O destino costuma já ter os seus: nos dois o conteúdo é acrescentado, nunca trocado.
MESCLADOS = (REGRAS, "AGENTS.md")

# Copiados como estão, além dos agentes. Quadro, log e fichas são de cada projeto.
ARQUIVOS = (
    REGISTRAR,
    "painel/servidor.py",
    "painel/index.html",
    "painel/editor.html",
    "ferramentas/quadro.py",
    "ferramentas/registro.py",
    "docs/planos/_modelo-ficha.md",
    "docs/exemplos/ficha-exemplo-porte-p.md",
)

# Delimitam o bloco no CLAUDE.md para que uma nova execução não o repita.
MARCA_INICIO = "<!-- base-agentes:inicio -->"
MARCA_FIM = "<!-- base-agentes:fim -->"

# tipo: criar, acrescentar, manter, conflito, aviso ou erro.
Acao = namedtuple("Acao", "tipo caminho motivo", defaults=("",))


class DestinoInvalido(ValueError):
    pass


def _ler(alvo):
    """Bytes do arquivo, ou None se ele não existe."""
    # Gravar sobre um link o trocaria por um arquivo comum.
    if alvo.is_symlink():
        raise OSError("é um link simbólico")
    try:
        return alvo.read_bytes()
    except FileNotFoundError:
        return None


def _gravar(destino, caminho, texto, simular, tipo):
    """Único ponto de escrita no destino, para que --simular não deixe rastro."""
    if not simular:
        try:
            gravar_atomico(destino / caminho, texto)
        except (OSError, ValueError) as erro:
            return Acao("erro", caminho, f"não foi possível gravar: {erro}")
    return Acao(tipo, caminho)


def _copiar(destino, caminho, fonte, simular):
    try:
        atual = _ler(destino / caminho)
    except OSError as erro:
        return Acao("conflito", caminho, f"não alterado: {erro}")
    if atual is None:
        return _gravar(destino, caminho, fonte.decode("utf-8"), simular, "criar")
    # O git no Windows troca LF por CRLF; isso não torna o arquivo diferente.
    if atual.replace(b"\r\n", b"\n") == fonte.replace(b"\r\n", b"\n"):
        return Acao("manter", caminho)
    return Acao("conflito", caminho, "arquivo diferente; mantido o do destino")


def _instalar_regras(destino, caminho, fonte, simular):
    """Cria o arquivo de instruções ou acrescenta o bloco da base ao que já existe."""
    try:
        atual = _ler(destino / caminho)
    except OSError as erro:
        return Acao("conflito", caminho, f"não alterado: {erro}")
    if atual is None:
        texto, tipo = "", "criar"
        quebra = "\r\n" if b"\r\n" in fonte else "\n"
    else:
        try:
            # "utf-8" mantém o BOM no texto, e a regravação o preserva.
            texto = atual.decode("utf-8")
        except UnicodeDecodeError:
            texto = None
        # UTF-16 sem BOM passa pela decodificação, mas é denunciado pelos nulos.
        if texto is None or "\x00" in texto:
            return Acao("conflito", caminho, "não está em UTF-8; regras não acrescentadas")
        if MARCA_INICIO in texto:
            return Acao("manter", caminho)
        # Regras copiadas à mão não têm marcadores; o título as identifica.
        titulo = fonte.decode("utf-8-sig").splitlines()[0]
        if titulo in texto.lstrip("﻿").splitlines():
            return Acao("aviso", caminho, "as regras já estão no arquivo, sem marcadores; nada acrescentado")
        tipo = "acrescentar"
        quebra = "\r\n" if "\r\n" in texto else "\n"

    linhas = [MARCA_INICIO, *fonte.decode("utf-8-sig").splitlines(), MARCA_FIM]
    separador = ""
    if texto.lstrip("﻿"):
        # Uma linha em branco entre o texto do usuário e o bloco.
        separador = quebra if texto.endswith("\n") else quebra * 2
    return _gravar(destino, caminho, texto + separador + quebra.join(linhas) + quebra, simular, tipo)


def _equivalente(existente, novo):
    """Mesmo matcher e ao menos um hook com o mesmo command e args."""
    if not isinstance(existente, dict):
        return False

    def matcher(grupo):
        # Ausente, vazio e "*" significam o mesmo: todas as ferramentas.
        valor = grupo.get("matcher") or ""
        return "" if valor == "*" else valor

    def comandos(grupo):
        hooks = grupo.get("hooks")
        if not isinstance(hooks, list):
            return []
        return [(h.get("command"), h.get("args")) for h in hooks if isinstance(h, dict)]

    return matcher(existente) == matcher(novo) and any(
        comando in comandos(existente) for comando in comandos(novo))


def _ler_ajustes(atual, eventos):
    """Interpreta o settings.json do destino; ValueError se não der para mesclar."""

    # A regravação perderia chaves repetidas e geraria "Infinity", que não é JSON.
    def sem_repetidas(pares):
        if len(dict(pares)) != len(pares):
            raise ValueError("há chaves repetidas")
        return dict(pares)

    def finito(texto):
        numero = float(texto)
        if not math.isfinite(numero):
            raise ValueError(f"número fora do limite: {texto}")
        return numero

    ajustes = json.loads(atual.decode("utf-8-sig"), object_pairs_hook=sem_repetidas,
                         parse_float=finito, parse_constant=finito)
    if not isinstance(ajustes, dict):
        raise ValueError("o conteúdo não é um objeto")
    hooks = ajustes.get("hooks", {})
    if not isinstance(hooks, dict):
        raise ValueError('"hooks" não é um objeto')
    for evento in eventos:
        if not isinstance(hooks.get(evento, []), list):
            raise ValueError(f'"hooks.{evento}" não é uma lista')
    return ajustes


def _json(dados, quebra="\n"):
    return (json.dumps(dados, ensure_ascii=False, indent=2) + "\n").replace("\n", quebra)


def _instalar_ajustes(destino, fonte, ganchos_liberados, simular):
    base = json.loads(fonte.decode("utf-8-sig"))
    hooks_base = base.get("hooks", {})
    # Sem o nosso registrar.py, os hooks executariam um script desconhecido.
    sem_ganchos = Acao("aviso", AJUSTES,
                       f"hooks não acrescentados porque {REGISTRAR} não é o desta base")
    try:
        atual = _ler(destino / AJUSTES)
        ajustes = None if atual is None else _ler_ajustes(atual, hooks_base)
    except (OSError, ValueError) as erro:
        return [Acao("conflito", AJUSTES,
                     f"não alterado ({erro}); o orquestrador não será o padrão")]

    if ajustes is None:
        if ganchos_liberados or not hooks_base:
            return [_gravar(destino, AJUSTES, fonte.decode("utf-8"), simular, "criar")]
        del base["hooks"]
        return [_gravar(destino, AJUSTES, _json(base), simular, "criar"), sem_ganchos]

    avisos = []
    mudou = False
    for chave, valor in base.items():
        if chave == "hooks":
            continue
        if chave not in ajustes:
            ajustes[chave] = valor
            mudou = True
        elif ajustes[chave] != valor:
            motivo = f"{chave} já é {ajustes[chave]!r}; mantido"
            if chave == "agent":
                motivo += " (o orquestrador não será o padrão)"
            avisos.append(Acao("aviso", AJUSTES, motivo))

    existentes = ajustes.get("hooks", {})
    pendentes = [(evento, grupo) for evento, grupos in hooks_base.items() for grupo in grupos
                 if not any(_equivalente(g, grupo) for g in existentes.get(evento, []))]
    if pendentes and not ganchos_liberados:
        avisos.append(sem_ganchos)
    elif pendentes:
        for evento, grupo in pendentes:
            # Sempre no fim: os grupos do usuário continuam na frente.
            ajustes.setdefault("hooks", {}).setdefault(evento, []).append(grupo)
        mudou = True

    # Sem acréscimo o arquivo não é regravado, para não reformatar o do usuário.
    if not mudou:
        return [Acao("manter", AJUSTES), *avisos]
    texto = _json(ajustes, "\r\n" if b"\r\n" in atual else "\n")
    if atual.startswith(b"\xef\xbb\xbf"):
        texto = "﻿" + texto
    return [_gravar(destino, AJUSTES, texto, simular, "acrescentar"), *avisos]


def instalar(origem, destino, simular=False):
    """Instala a base de origem no destino e devolve a lista de ações."""
    origem = Path(origem).resolve()
    # Um texto vazio viraria a pasta atual sem o usuário ter pedido.
    if not str(destino).strip() or not Path(destino).is_dir():
        raise DestinoInvalido(f"o destino não é uma pasta existente: {destino}")
    destino = Path(destino).resolve()
    if os.path.samefile(origem, destino):
        raise DestinoInvalido("o destino é a própria base")

    agentes = [f".claude/agents/{a.name}" for a in sorted((origem / ".claude/agents").glob("*.md"))]
    # Tudo é lido antes da primeira escrita: base incompleta não instala pela metade.
    fontes = {c: (origem / c).read_bytes() for c in (*agentes, *ARQUIVOS, AJUSTES, *MESCLADOS)}

    acoes = [_copiar(destino, c, fontes[c], simular) for c in (*agentes, *ARQUIVOS)]
    por_caminho = {a.caminho: a.tipo for a in acoes}
    acoes += [_instalar_regras(destino, c, fontes[c], simular) for c in MESCLADOS]
    acoes += _instalar_ajustes(
        destino, fontes[AJUSTES], por_caminho[REGISTRAR] in ("criar", "manter"), simular)
    if por_caminho.get(ORQUESTRADOR) == "conflito":
        acoes.append(Acao("aviso", ORQUESTRADOR,
                          '"agent": "orquestrador" usará o agente que já estava no destino'))
    return acoes


def main(argumentos=None):
    # Console redirecionado no Windows usa cp1252 e quebraria em caracteres fora dele.
    for saida in (sys.stdout, sys.stderr):
        if hasattr(saida, "reconfigure"):
            saida.reconfigure(errors="replace")

    parser = argparse.ArgumentParser(description="Instala o time de agentes em um projeto.")
    parser.add_argument("destino", help="pasta do projeto que vai receber o time")
    parser.add_argument("--simular", action="store_true",
                        help="só lista as ações, sem alterar nada")
    opcoes = parser.parse_args(argumentos)

    try:
        acoes = instalar(ORIGEM, opcoes.destino, opcoes.simular)
    except DestinoInvalido as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1

    if opcoes.simular:
        print("Simulação: nada foi alterado. Ações previstas:")
    pendencias = [a for a in acoes if a.tipo in ("conflito", "aviso", "erro")]
    for acao in acoes:
        if acao not in pendencias:
            print(f"  {acao.tipo:<11} {acao.caminho}")
    print(f"Conflitos e avisos: {len(pendencias)}")
    for acao in pendencias:
        print(f"  {acao.tipo:<11} {acao.caminho}: {acao.motivo}")
    print("Dica: acrescente docs/planos/log.jsonl ao .gitignore do destino.")
    return 1 if any(a.tipo == "erro" for a in acoes) else 0


if __name__ == "__main__":
    sys.exit(main())
