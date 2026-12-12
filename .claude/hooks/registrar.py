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


def deve_registrar(evento):
    """Descarta início e fim de agentes sem tipo (internos, como sugestões de prompt)."""
    if evento.get("hook_event_name") in ("SubagentStart", "SubagentStop"):
        return bool(evento.get("agent_type"))
    return True


# Etapa do quadro em que a ideia está quando cada agente começa a trabalhar.
ETAPA_DO_AGENTE = {"implementador": "implementacao", "front": "implementacao",
                   "revisor": "revisao", "seguranca": "revisao"}


def mover_cartao(raiz, evento):
    """Leva o cartão aberto mais recente para a etapa do agente que acabou de começar."""
    etapa = ETAPA_DO_AGENTE.get(evento.get("agent_type"))
    if evento.get("hook_event_name") != "SubagentStart" or not etapa:
        return
    arquivo = raiz / "docs" / "planos" / "board.json"
    if not arquivo.is_file():
        return
    # O quadro é mantido por ferramentas/quadro.py; reutilizá-lo garante escrita atômica.
    sys.path.insert(0, str(raiz / "ferramentas"))
    import quadro
    abertos = [c for c in quadro._ler_quadro(arquivo)["cartoes"] if c.get("etapa") != "concluido"]
    if abertos and abertos[-1].get("etapa") != etapa:
        quadro.atualizar(arquivo, abertos[-1]["id"], {"etapa": etapa})


def main():
    # Falha no registro nunca pode atrapalhar o trabalho dos agentes.
    try:
        evento = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        if not deve_registrar(evento):
            return
        raiz = Path(os.environ.get("CLAUDE_PROJECT_DIR") or evento.get("cwd") or ".")
        destino = raiz / "docs" / "planos" / "log.jsonl"
        destino.parent.mkdir(parents=True, exist_ok=True)
        with destino.open("a", encoding="utf-8") as arquivo:
            arquivo.write(json.dumps(montar_registro(evento), ensure_ascii=False) + "\n")
        try:
            mover_cartao(raiz, evento)
        except Exception as erro:
            print(f"registrar.py: quadro não atualizado: {erro}", file=sys.stderr)
    except Exception as erro:
        print(f"registrar.py: {erro}", file=sys.stderr)


if __name__ == "__main__":
    main()
