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

Para instalar o time em outro projeto, simule primeiro e depois execute:

```
python ferramentas/instalar.py C:\caminho\do\projeto --simular
python ferramentas/instalar.py C:\caminho\do\projeto
```

O instalador não apaga nem substitui arquivos do projeto: acrescenta as regras ao `CLAUDE.md` entre marcadores, mescla o `settings.json` e avisa sobre os conflitos. Se as regras já tiverem sido copiadas à mão, sem os marcadores, remova-as antes para não duplicar.

O quadro é atualizado por `python ferramentas/quadro.py <id> --etapa <etapa>` (opções em `--help`).

## Painel

Requer Python 3.11 (versão testada), sem dependências externas.

```
python painel/servidor.py
```

Abra `http://127.0.0.1:8765`. Em `/editor`, um formulário gera o texto de um agente e do `settings.json` para copiar, sem gravar no disco. O quadro vem de `docs/planos/board.json`, mantido pelo orquestrador. Os eventos vêm de `docs/planos/log.jsonl`, gravado pelos hooks de `.claude/hooks/registrar.py` (apenas tipo do agente, descrição curta e horário; o prompt não é gravado). O log não é versionado.

## Exemplo e testes

A ficha `docs/planos/2026-12-09-contador-de-linhas.md` registra a primeira execução do implementador e do revisor.

```
python ferramentas/contar_linhas.py .
python -m unittest discover -s ferramentas
python -m unittest discover -s painel
```

## Situação e limitações

- Arquiteto, implementador e revisor foram testados; o orquestrador como agente padrão ainda não.
- As faixas de tokens são estimativas grosseiras e ficaram abaixo do consumo real nos subagentes: 41 mil no exemplo de porte P (previsto até 30 mil) e 191 mil na tarefa de porte M (previsto até 150 mil).
- Reinstalar não atualiza arquivos já instalados, e não há desinstalador.
- `quadro.py` não trava o arquivo: chamadas simultâneas podem perder uma atualização.
- Casos raros não tratados pelo instalador: chaves repetidas ou números fora do limite no `settings.json` e preservação de permissões no Linux e no macOS.
- A interface em formato de fazenda não foi implementada.

## Referência

[Documentação oficial de subagentes](https://code.claude.com/docs/en/sub-agents)
