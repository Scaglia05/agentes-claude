# Time utilizável em qualquer IA

## 1. Esquema da ideia

Fonte única neutra -> gerador -> formato de cada ferramenta.

- `agentes/*.md`: papel, apelido, nível (leve, médio, forte) e permissão (só lê, edita), sem nomes de modelo ou ferramenta.
- Três modos de uso:
  1. Universal: um arquivo `TIME.md` que se cola ou anexa em qualquer IA de conversa. Ela assume os papéis em sequência. Sem instalação.
  2. Ferramentas que leem o projeto: `AGENTS.md` gerado e instalado.
  3. Com subagentes: arquivos nativos. Claude Code agora; outras só depois de conferidas na documentação oficial.
- Princípio (pedido do usuário): o mais genérico possível. O modo universal é o principal: só Markdown, sem instalação, sem Python, sem nome de fornecedor, modelo, ferramenta ou linguagem de programação; traz os 6 papéis, o fluxo e o modelo da ficha em um único arquivo. O que é específico de ferramenta fica em adaptadores opcionais gerados.
- `gerar.py` produz `.claude/agents/`, `AGENTS.md` e `TIME.md` (os três versionados, para funcionar sem rodar nada).
- Painel: comando manual de registro para quem não tem hooks.
- README: "Use na sua IA" no topo, um bloco por modo.

## 2. Objetivo e critério de sucesso

- Quem baixar usa o modo universal só copiando um arquivo.
- O Claude Code continua funcionando como hoje.
- Um teste falha se os arquivos gerados divergirem da fonte.
- Modo universal conferido em pelo menos uma IA que não seja o Claude (teste feito pelo usuário).

## 3. Riscos

| Risco | Tratamento |
|---|---|
| Quebrar o Claude Code atual | Testes comparam o gerado com os agentes de hoje |
| IA sem subagentes revisar o próprio código | O TIME.md manda revisar em conversa nova; sem teste automático |
| Arquivo universal longo demais para colar | Teste com limite de tamanho |
| Prometer compatibilidade não testada | README separa o que foi testado do que não foi |
| Painel parado fora do Claude | Comando manual; limitação declarada |
| Arquivos gerados editados à mão | Teste de divergência |

## 4. Testes

- `python -m unittest discover -s ferramentas` e `-s painel`: OK.
- Gerar duas vezes produz o mesmo resultado.
- Manual: colar o TIME.md em outra IA com o pedido "quero um botão para exportar o relatório" e conferir se ela para na ficha.

## 5. Consumo aproximado de tokens (estimativa)

Porte M, 120 a 220 mil. Chamadas: arquiteto (conferir documentação oficial), implementador e revisor.

## 6. Modelo e effort por etapa

- Arquiteto: degrau 5 (opus/medium); só pesquisa e formato. Degrau 6 descartado: não há decisão difícil de desfazer.
- Implementador: degrau 4 (sonnet/high); vários arquivos e gerador. Degrau 3 descartado pelo risco de quebrar o fluxo atual.
- Revisor: degrau 6 (opus/high), porte M.

## 7. Registro final

- Degraus usados: implementação 4 (sonnet/high) e revisão 6 (opus/high), sem subida.
- Arquiteto dispensado: nenhuma ferramenta específica nova entrou no escopo.
- Revisão: reprovou por uma linha do orquestrador no CLAUDE.md que seria instalada em projetos sem `agentes/`; linha removida, sem nova revisão.
- Tokens dos subagentes: 152 mil contra 170 mil estimados (-11%).
- Pendente: teste do TIME.md em outra IA (usuário).
