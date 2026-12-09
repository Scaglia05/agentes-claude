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
from contextlib import contextmanager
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

# Menor que o timeout de 10 s do hook, para o erro ainda chegar a quem chamou.
ESPERA_MAXIMA_S = 5
# Uma gravação leva muito menos que isso; trava mais velha é de processo que morreu.
TRAVA_ABANDONADA_S = 10


def _criar_exclusivo(caminho):
    """Cria o arquivo só se ele não existir; False se outro processo chegou antes."""
    try:
        os.close(os.open(caminho, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    # No Windows, um arquivo ainda em exclusão responde com PermissionError.
    except (FileExistsError, PermissionError):
        return False
    return True


def _abandonado(caminho):
    try:
        return time.time() - os.path.getmtime(caminho) > TRAVA_ABANDONADA_S
    except OSError:
        return False  # liberado nesse meio-tempo


def _apagar(caminho):
    # Não propaga a falha: depois de gravar, um erro faria o chamador repetir a soma.
    # Se não der para apagar, a trava vence sozinha pela idade.
    for _ in range(10):
        try:
            os.unlink(caminho)
            return
        except FileNotFoundError:
            return
        except OSError:
            time.sleep(0.05)


def _remover_trava_abandonada(trava):
    # Sem a guarda, dois processos poderiam ver a mesma trava velha e o segundo
    # apagaria a trava nova que o primeiro acabou de criar.
    guarda = trava + ".limpeza"
    if not _criar_exclusivo(guarda):
        if _abandonado(guarda):
            _apagar(guarda)
        return
    try:
        # Confere de novo já com a guarda: a trava pode ter sido trocada.
        if _abandonado(trava):
            _apagar(trava)
    finally:
        _apagar(guarda)


@contextmanager
def _travar(caminho):
    """Deixa um processo por vez ler e regravar o quadro."""
    trava = f"{caminho}.lock"
    Path(trava).parent.mkdir(parents=True, exist_ok=True)
    limite = time.monotonic() + ESPERA_MAXIMA_S
    while not _criar_exclusivo(trava):
        if _abandonado(trava):
            _remover_trava_abandonada(trava)
        if time.monotonic() >= limite:
            raise TimeoutError(f"não foi possível obter a trava {trava}: quadro ocupado "
                               "ou pasta sem permissão de escrita")
        time.sleep(0.05)
    try:
        yield
    finally:
        _apagar(trava)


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
    # A trava cobre da leitura à gravação: senão uma chamada apaga o que a outra fez.
    with _travar(caminho):
        quadro = _ler_quadro(caminho)
        cartao = next((c for c in quadro["cartoes"] if c.get("id") == id), None)
        if cartao is None:
            if not campos.get("titulo"):
                raise ValueError("cartão novo exige --titulo")
            cartao = {**CARTAO_VAZIO, "id": id}
            quadro["cartoes"].append(cartao)
        cartao.update(campos)
        if somar_tokens is not None:
            # Soma sobre o valor lido sob a trava, para acumular o consumo de várias etapas.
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
