# agentes-claude

Time de quatro agentes para o Claude Code: orquestrador, arquiteto, implementador e revisor. O orquestrador recebe a ideia, preenche a ficha de análise, aguarda aprovação e delega as etapas pelo menor custo que cumpre o critério de sucesso.

## Estrutura

- `CLAUDE.md`: regras gerais, escada de custo e ficha obrigatória.
- `.claude/settings.json`: define o orquestrador como agente padrão.
- `.claude/agents/`: definição dos agentes.
- `docs/planos/`: uma ficha por ideia (`AAAA-MM-DD-nome.md`), a partir de `_modelo-ficha.md`.

## Uso

Execute `claude` na raiz da pasta. Para usar em outro projeto, copie `CLAUDE.md`, `.claude/` e `docs/planos/` para a raiz; se já existir um `CLAUDE.md`, acrescente o conteúdo ao final.
