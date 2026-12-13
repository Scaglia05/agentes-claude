"""Registra no painel o começo e o fim de um papel, para quem não tem hooks.

Uso: python ferramentas/registro.py inicio <agente> [--descricao "tarefa"]
     python ferramentas/registro.py fim <agente>
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

PADRAO_ARQUIVO = Path(__file__).resolve().parent.parent / "docs" / "planos" / "log.jsonl"

# Mesmos ids de painel/index.html: um nome fora da lista não apareceria na tela.
AGENTES = ("orquestrador", "arquiteto", "implementador", "front", "revisor", "seguranca")


def eventos(acao, agente, descricao, quando):
    """Linhas no mesmo formato que os hooks gravam, para o painel não precisar mudar."""
    base = {"quando": quando, "agente": agente}
    # Id fixo por agente: o "fim" encontra o "inicio" sem guardar estado entre comandos.
    ident = f"manual-{agente}"
    if acao == "fim":
        return [{**base, "evento": "SubagentStop", "id": ident}]
    # O painel tira a tarefa exibida do PreToolUse; sem ele mostraria a da vez anterior.
    return [{**base, "evento": "PreToolUse", "descricao": descricao},
            {**base, "evento": "SubagentStart", "id": ident}]


def registrar(arquivo, acao, agente, descricao="Trabalhando"):
    arquivo = Path(arquivo)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    quando = datetime.now().isoformat(timespec="seconds")
    linhas = "".join(json.dumps(e, ensure_ascii=False) + "\n"
                     for e in eventos(acao, agente, descricao, quando))
    # Só acrescenta: o log pode estar sendo escrito pelos hooks ao mesmo tempo.
    with arquivo.open("a", encoding="utf-8") as saida:
        saida.write(linhas)


def main(argumentos=None):
    parser = argparse.ArgumentParser(description="Registra começo ou fim de um agente no painel.")
    parser.add_argument("acao", choices=("inicio", "fim"))
    parser.add_argument("agente", choices=AGENTES)
    parser.add_argument("--descricao", default="Trabalhando", help="tarefa exibida (só no inicio)")
    parser.add_argument("--arquivo", type=Path, default=PADRAO_ARQUIVO)
    opcoes = parser.parse_args(argumentos)
    try:
        registrar(opcoes.arquivo, opcoes.acao, opcoes.agente, opcoes.descricao)
    except OSError as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    print(f"Registrado: {opcoes.acao} de {opcoes.agente}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
