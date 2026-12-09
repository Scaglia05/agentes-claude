# agentes-claude

Time de quatro agentes para o Claude Code que recebe uma ideia em linguagem natural, analisa, planeja, implementa, testa e revisa, escolhendo o modelo de menor custo capaz de cumprir o critério de sucesso.

## Agentes

| Agente | Função | Padrão (modelo / effort) |
|---|---|---|
| orquestrador | Recebe a ideia, preenche a ficha e delega as etapas | opus / medium |
| arquiteto | Planeja ideias de porte médio ou grande; não altera código | opus / high |
| implementador | Implementa, testa e depura o plano aprovado | sonnet / medium |
| revisor | Revisa o diff contra a ficha; não edita arquivos | sonnet / high |

O orquestrador pode alterar o modelo e o esforço a cada chamada.

## Fluxo

1. Entendimento da ideia, com no máximo três perguntas.
2. Ficha de análise em `docs/planos/`: esquema, critério de sucesso, riscos, testes, estimativa de tokens e modelo por etapa.
3. Aprovação do usuário.
4. Implementação e testes.
5. Revisão; em caso de reprovação, a tarefa sobe um degrau de modelo.
6. Registro final e sugestão de commit.

## Escada de custo

haiku, sonnet (low, medium, high), opus (medium, high, xhigh) e fable (somente com autorização). Começa-se no degrau mais baixo com chance real de sucesso; após duas subidas sem êxito, o usuário é consultado. Os critérios de cada degrau estão em `CLAUDE.md`.

## Estrutura

```
CLAUDE.md                 regras gerais, escada de custo e ficha
.claude/settings.json     orquestrador como agente padrão
.claude/agents/           definição dos quatro agentes
docs/planos/              uma ficha por ideia (AAAA-MM-DD-nome.md)
```

## Uso

Com o Claude Code instalado:

```
git clone https://github.com/Scaglia05/agentes-claude.git
cd agentes-claude
claude
```

Para usar em outro projeto, copie `CLAUDE.md`, `.claude/` e `docs/planos/` para a raiz. Se já existir um `CLAUDE.md`, acrescente o conteúdo ao final.

## Situação e limitações

- O fluxo completo dos agentes ainda não foi testado.
- As faixas de tokens da ficha são estimativas grosseiras.
- Registro das ações por hooks, `board.json` e interface de acompanhamento estão planejados.

## Referência

[Documentação oficial de subagentes](https://code.claude.com/docs/en/sub-agents)
