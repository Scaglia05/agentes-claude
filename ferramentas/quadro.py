"""Cria ou atualiza um cartão em docs/planos/board.json.

Uso: python ferramentas/quadro.py <id> [--titulo T] [--etapa E] [--porte P] ...

--tokens-reais N|null define o consumo real; --somar-tokens N (inteiro >= 0)
acrescenta N ao valor atual (null conta como 0). As duas opções não se combinam.
"""
import argparse
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

PADRAO_ARQUIVO = Path(__file__).resolve().parent.parent / "docs" / "planos" / "board.json"

# O id é o nome da ficha sem ".md"; fora disso o cartão ficaria sem ficha.
PADRAO_ID = re.compile(r"\d{4}-\d{2}-\d{2}-[a-z0-9]+(-[a-z0-9]+)*")

# Mesmas chaves usadas pelas colunas de painel/index.html.
ETAPAS = ("ficha", "aprovacao", "implementacao", "revisao", "concluido")

# Ordem dos campos no arquivo e valores de um cartão recém-criado.
CARTAO_VAZIO = {
    "id": None, "titulo": None, "etapa": "ficha", "porte": None, "degrau": None,
    "criterio": None, "risco": None, "tokens_estimados": None, "tokens_reais": None,
    "subidas": 0,
}


def gravar_atomico(caminho, texto):
    """Grava em UTF-8 sem nunca deixar o arquivo pela metade."""
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    # O temporário fica na mesma pasta porque os.replace só é atômico no mesmo volume.
    descritor, temporario = tempfile.mkstemp(dir=caminho.parent, prefix=".tmp-")
    try:
        # Em bytes, para que as quebras de linha do texto não sejam convertidas.
        with os.fdopen(descritor, "wb") as arquivo:
            arquivo.write(texto.encode("utf-8"))
        # O temporário nasce 0600; fora do Windows isso restringiria o arquivo final.
        if os.name == "posix":
            modo = caminho.stat().st_mode & 0o777 if caminho.exists() else 0o644
            os.chmod(temporario, modo)
        # No Windows a troca falha enquanto o painel ou o antivírus lê o destino.
        for tentativa in range(3):
            try:
                os.replace(temporario, caminho)
                return
            except PermissionError:
                if tentativa == 2:
                    raise
                time.sleep(0.2)
    finally:
        # Depois de uma troca bem-sucedida o temporário já não existe.
        if os.path.exists(temporario):
            os.unlink(temporario)


def _ler_quadro(caminho):
    """Lê o quadro; só a ausência do arquivo autoriza começar um novo."""
    try:
        texto = Path(caminho).read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return {"cartoes": []}
    quadro = json.loads(texto)
    # Regravar um arquivo com formato inesperado apagaria o histórico.
    cartoes = quadro.get("cartoes") if isinstance(quadro, dict) else None
    if not isinstance(cartoes, list) or not all(isinstance(c, dict) for c in cartoes):
        raise ValueError('o quadro precisa ter a lista "cartoes"')
    return quadro


def atualizar(caminho, id, campos, somar_tokens=None):
    """Aplica os campos ao cartão do id, criando-o se preciso, e devolve o cartão."""
    if not PADRAO_ID.fullmatch(id):
        raise ValueError(f"id fora do padrão AAAA-MM-DD-nome: {id}")
    quadro = _ler_quadro(caminho)
    cartao = next((c for c in quadro["cartoes"] if c.get("id") == id), None)
    if cartao is None:
        if not campos.get("titulo"):
            raise ValueError("cartão novo exige --titulo")
        cartao = {**CARTAO_VAZIO, "id": id}
        quadro["cartoes"].append(cartao)
    cartao.update(campos)
    if somar_tokens is not None:
        # Soma sobre o valor lido sob o mesmo acesso, para acumular consumo de várias etapas.
        cartao["tokens_reais"] = (cartao.get("tokens_reais") or 0) + somar_tokens
    gravar_atomico(caminho, json.dumps(quadro, ensure_ascii=False, indent=2) + "\n")
    return cartao


def _texto(valor):
    if not valor.strip():
        raise argparse.ArgumentTypeError("não pode ser vazio")
    return valor


def _natural(valor):
    try:
        numero = int(valor)
    except ValueError:
        numero = -1
    if numero < 0:
        raise argparse.ArgumentTypeError(f"esperado inteiro maior ou igual a zero: {valor}")
    return numero


def _natural_ou_nulo(valor):
    # "null" permite registrar que o consumo real não foi informado.
    return None if valor == "null" else _natural(valor)


def main(argumentos=None):
    # Console redirecionado no Windows usa cp1252 e quebraria em caracteres fora dele.
    for saida in (sys.stdout, sys.stderr):
        if hasattr(saida, "reconfigure"):
            saida.reconfigure(errors="replace")

    # SUPPRESS deixa de fora o que não foi passado, distinguindo de um null explícito.
    parser = argparse.ArgumentParser(
        description="Cria ou atualiza um cartão do quadro.",
        argument_default=argparse.SUPPRESS,
        allow_abbrev=False,
    )
    parser.add_argument("id", help="nome da ficha sem .md")
    parser.add_argument("--titulo", type=_texto)
    parser.add_argument("--etapa", choices=ETAPAS)
    parser.add_argument("--porte", choices=("P", "M", "G"))
    parser.add_argument("--degrau", type=int, choices=range(1, 9))
    parser.add_argument("--criterio")
    parser.add_argument("--risco")
    parser.add_argument("--tokens-estimados", type=_natural)
    parser.add_argument("--tokens-reais", type=_natural_ou_nulo)
    parser.add_argument("--somar-tokens", type=_natural)
    parser.add_argument("--subidas", type=_natural)
    parser.add_argument("--arquivo", type=Path, default=PADRAO_ARQUIVO)
    campos = vars(parser.parse_args(argumentos))
    arquivo = campos.pop("arquivo")
    identificador = campos.pop("id")
    somar = campos.pop("somar_tokens", None)
    # Definir e somar ao mesmo tempo é ambíguo; falha antes de tocar no quadro.
    if somar is not None and "tokens_reais" in campos:
        print("Erro: --somar-tokens não pode ser usado com --tokens-reais", file=sys.stderr)
        return 1

    try:
        cartao = atualizar(arquivo, identificador, campos, somar)
    # TypeError: tokens_reais editado à mão como texto não pode ser somado.
    except (OSError, ValueError, TypeError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    print(f"Cartão {cartao['id']}: etapa {cartao.get('etapa')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
