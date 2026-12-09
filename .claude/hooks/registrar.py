"""Acrescenta uma linha em docs/planos/log.jsonl a cada evento de subagente."""
import json
import os
import sys
from datetime import datetime
from pathlib import Path


def montar_registro(evento):
    entrada = evento.get("tool_input") or {}
    registro = {
        "quando": datetime.now().isoformat(timespec="seconds"),
        "evento": evento.get("hook_event_name"),
        "agente": entrada.get("subagent_type") or evento.get("agent_type"),
        "id": evento.get("agent_id"),
        # Só a descrição curta: o prompt completo pode conter dados do projeto.
        "descricao": entrada.get("description"),
        "modelo": entrada.get("model"),
    }
    return {chave: valor for chave, valor in registro.items() if valor}


def main():
    # Falha no registro nunca pode atrapalhar o trabalho dos agentes.
    try:
        evento = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        raiz = Path(os.environ.get("CLAUDE_PROJECT_DIR") or evento.get("cwd") or ".")
        destino = raiz / "docs" / "planos" / "log.jsonl"
        destino.parent.mkdir(parents=True, exist_ok=True)
        with destino.open("a", encoding="utf-8") as arquivo:
            arquivo.write(json.dumps(montar_registro(evento), ensure_ascii=False) + "\n")
    except Exception as erro:
        print(f"registrar.py: {erro}", file=sys.stderr)


if __name__ == "__main__":
    main()
