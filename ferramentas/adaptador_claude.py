"""O que só o Claude Code entende: cabeçalho dos subagentes e nomes usados no corpo.

Fica fora de agentes/ para a fonte continuar valendo em qualquer ferramenta.
"""

PASTA = ".claude/agents"

MODELOS = {"leve": "haiku", "médio": "sonnet", "forte": "opus"}

# ferramentas None = o agente herda todas (o orquestrador precisa delegar).
AGENTES = {
    "arquiteto": {
        "comentario": "Pensa antes de codar. Só leitura + pesquisa na web. "
                      "O orquestrador pode sobrescrever modelo/effort na chamada.",
        "ferramentas": "Read, Grep, Glob, Write, WebSearch, WebFetch",
        "esforco": "high", "cor": "blue",
    },
    "front": {
        "comentario": "Substitui o implementador nas tarefas de tela. "
                      "Padrão barato: o orquestrador sobe o degrau quando a tarefa exige.",
        "ferramentas": "Read, Grep, Glob, Edit, Write, Bash",
        "esforco": "medium", "cor": "pink",
    },
    "implementador": {
        "comentario": "Implementa, testa e depura. "
                      "Padrão barato: o orquestrador sobe o degrau na chamada quando a tarefa exige.",
        "ferramentas": "Read, Grep, Glob, Edit, Write, Bash",
        "esforco": "medium", "cor": "orange",
    },
    "orquestrador": {
        "comentario": "Agente PADRÃO da sessão. "
                      "Herda todas as ferramentas (inclusive Agent, para delegar).",
        "ferramentas": None,
        "esforco": "medium", "cor": "purple",
    },
    "revisor": {
        "comentario": "Só leitura: revisa com olhos novos, sem ter visto a implementação.",
        "ferramentas": "Read, Grep, Glob, Bash",
        "esforco": "high", "cor": "red",
    },
    "seguranca": {
        "comentario": "Só leitura e modelo caro: chamado apenas quando o diff toca área sensível, "
                      "em paralelo com o revisor.",
        "ferramentas": "Read, Grep, Glob, Bash",
        "esforco": "high", "cor": "green",
    },
}

# Valores dos {{marcadores}} escritos nos corpos de agentes/*.md.
MARCADORES = {
    "regras": "CLAUDE.md",
    "busca": "Grep/Glob",
    "terminal": "Bash",
    "delegacao": "Agent",
    "buscador": "Explore",
    "explorador": "Use o agente embutido Explore (degrau 1: haiku)",
    "revisao_p": "degrau 4 (sonnet/high)",
    "revisao_mg": "degrau 6 (opus/high)",
}


def cabecalho(nome, agente):
    """Bloco inicial do arquivo de subagente, a partir dos campos neutros."""
    proprio = AGENTES[nome]
    linhas = ["---", f"# {proprio['comentario']}", f"name: {nome}",
              f"description: {agente['descricao']}"]
    if proprio["ferramentas"]:
        linhas.append(f"tools: {proprio['ferramentas']}")
    linhas += [f"model: {MODELOS[agente['nivel']]}", f"effort: {proprio['esforco']}",
               f"color: {proprio['cor']}", "---"]
    return "\n".join(linhas) + "\n"
