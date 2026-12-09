"""Conta linhas não vazias por linguagem em uma pasta.

Uso: python ferramentas/contar_linhas.py <pasta> [--json]

Com --json, a saída é uma lista JSON de objetos
{"linguagem", "arquivos", "linhas"} em vez da tabela.
"""
import argparse
import codecs
import json
import os
import sys

# Pastas de controle de versão, dependências e compilação inflariam os números.
PASTAS_IGNORADAS = {".git", "node_modules", "bin", "obj"}

# Só extensões conhecidas entram na contagem, para que binários e outros
# arquivos sem linguagem definida não distorçam o resultado.
LINGUAGENS = {
    ".c": "C",
    ".h": "C",
    ".cpp": "C++",
    ".hpp": "C++",
    ".cs": "C#",
    ".css": "CSS",
    ".go": "Go",
    ".html": "HTML",
    ".ino": "Arduino",
    ".java": "Java",
    ".js": "JavaScript",
    ".json": "JSON",
    ".md": "Markdown",
    ".php": "PHP",
    ".ps1": "PowerShell",
    ".py": "Python",
    ".rs": "Rust",
    ".sh": "Shell",
    ".sql": "SQL",
    ".ts": "TypeScript",
}


def contar_arquivo(caminho):
    """Retorna a quantidade de linhas não vazias do arquivo."""
    # "utf-8-sig" descarta o BOM (comum no Windows), que faria uma linha vazia
    # contar; "replace" evita falha em arquivos que não são UTF-8.
    # O ">" do Windows PowerShell 5.1 grava UTF-16, identificado pelo BOM.
    with open(caminho, "rb") as arquivo:
        utf16 = arquivo.read(2) in (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)
    codificacao = "utf-16" if utf16 else "utf-8-sig"
    with open(caminho, encoding=codificacao, errors="replace") as arquivo:
        return sum(1 for linha in arquivo if linha.strip())


def contar_pasta(pasta):
    """Retorna uma lista de (linguagem, arquivos, linhas), da maior para a menor."""
    totais = {}
    for raiz, pastas, arquivos in os.walk(pasta):
        # A alteração precisa ser no próprio objeto da lista para que o
        # os.walk não desça nas pastas ignoradas.
        pastas[:] = [p for p in pastas if p.lower() not in PASTAS_IGNORADAS]
        for nome in arquivos:
            linguagem = LINGUAGENS.get(os.path.splitext(nome)[1].lower())
            if linguagem is None:
                continue
            quantidade, linhas = totais.get(linguagem, (0, 0))
            try:
                linhas += contar_arquivo(os.path.join(raiz, nome))
            except OSError as erro:
                # Um arquivo bloqueado não deve interromper a contagem inteira.
                print(f"Aviso: arquivo ignorado: {erro}", file=sys.stderr)
                continue
            totais[linguagem] = (quantidade + 1, linhas)
    resultado = [(nome, qtd, linhas) for nome, (qtd, linhas) in totais.items()]
    # O nome como segundo critério mantém a saída estável em caso de empate.
    return sorted(resultado, key=lambda item: (-item[2], item[0]))


def formatar_tabela(resultado):
    """Monta a tabela em texto com colunas alinhadas."""
    saida = [f"{'Linguagem':<12} {'Arquivos':>8} {'Linhas':>8}"]
    saida += [f"{nome:<12} {qtd:>8} {linhas:>8}" for nome, qtd, linhas in resultado]
    return "\n".join(saida)


def formatar_json(resultado):
    """Monta o JSON na mesma ordem da tabela."""
    # ensure_ascii (padrão) escapa acentos, evitando corrupção em consoles Windows.
    return json.dumps(
        [
            {"linguagem": nome, "arquivos": qtd, "linhas": linhas}
            for nome, qtd, linhas in resultado
        ]
    )


def main(argumentos=None):
    parser = argparse.ArgumentParser(description="Conta linhas por linguagem.")
    parser.add_argument("pasta", help="pasta a ser analisada")
    parser.add_argument(
        "--json", action="store_true", help="imprime o resultado em JSON"
    )
    args = parser.parse_args(argumentos)
    pasta = args.pasta

    # Sem esta checagem o os.walk apenas devolveria uma tabela vazia.
    if not os.path.isdir(pasta):
        print(f"Erro: pasta não encontrada: {pasta}", file=sys.stderr)
        return 2

    resultado = contar_pasta(pasta)
    print(formatar_json(resultado) if args.json else formatar_tabela(resultado))
    return 0


if __name__ == "__main__":
    sys.exit(main())
