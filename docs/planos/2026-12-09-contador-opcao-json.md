# Ficha de análise — Opção --json no contador de linhas

Data: 2026-12-09 · Porte: P · Status: concluída

## 1. Esquema da ideia
- Adicionar a flag `--json` em `ferramentas/contar_linhas.py`.
- Com a flag, imprimir o resultado de `contar_pasta` como JSON em vez da tabela.
- Fluxo: argparse (`--json`) -> `contar_pasta(pasta)` -> `formatar_json(resultado)` ou `formatar_tabela(resultado)` -> stdout.
- Formato proposto (suposição): lista de objetos ordenada como a tabela, `[{"linguagem": "Python", "arquivos": 2, "linhas": 3}]`; pasta vazia gera `[]`.
- Erros (pasta inexistente) continuam em stderr com código 2, sem alterar o stdout.

## 2. Objetivo e critério de sucesso
- Objetivo: saída legível por máquina, mantendo a tabela como padrão.
- Pronto quando (verificável): `python ferramentas/contar_linhas.py <pasta> --json` imprime JSON válido com os mesmos números da tabela; sem a flag a saída é idêntica à atual; testes existentes e novos passam.

## 3. Possíveis erros e riscos
| Risco | Impacto | Como evitar |
|-------|---------|-------------|
| Acentos/Unicode no JSON (console Windows) | Saída corrompida | `ensure_ascii=False` só se seguro; padrão ASCII escapado é mais robusto |
| Avisos de arquivos ignorados misturados na saída | JSON inválido | Avisos já vão para stderr; manter assim |
| Regressão na tabela padrão | Quebra de uso atual | Teste existente `test_imprime_tabela` |
| Pasta vazia | Saída ambígua | Imprimir `[]` |

## 4. Testes
| Teste | Como rodar | Resultado esperado |
|-------|-----------|--------------------|
| Regressão da tabela | `python -m unittest discover -s ferramentas` | `test_imprime_tabela` continua passando |
| `--json` com dados | idem (novo teste) | `json.loads(saida)` igual a `[{"linguagem": "Python", "arquivos": 1, "linhas": 1}]` |
| `--json` pasta vazia | idem (novo teste) | `[]`, código 0 |
| `--json` pasta inexistente | idem (novo teste) | código 2, stdout vazio |

## 5. Consumo aproximado de tokens (estimativa)
- Arquivos a ler: `contar_linhas.py`, `test_contar_linhas.py` (já lidos).
- Chamadas de agente previstas: implementador (1) e revisor (1).
- Faixa estimada: P, cerca de 25-40 mil tokens (estimativa).

## 6. Modelo/effort por etapa
| Etapa | Agente | Degrau (modelo/effort) | Por quê | Opção mais barata descartada e motivo |
|-------|--------|------------------------|---------|----------------------------------------|
| Ficha | orquestrador | atual | Porte P, preenchimento direto | Explore/haiku: arquivo já conhecido, sem busca necessária |
| Implementação | implementador | 3 (sonnet/medium) | Mudança em 1 arquivo + testes | Degrau 2: inclui testes novos, low arrisca cobertura fraca |
| Revisão | revisor | 4 (sonnet/high) | Porte P, regra do projeto | Degrau 3: regra do projeto exige 4 para P |

## 7. Registro final
- Degraus realmente usados: ficha pelo orquestrador; implementação no 3 (sonnet/medium); revisão no 4 (sonnet/high).
- Subidas de degrau e motivo: nenhuma; revisor aprovou de primeira.
- Observações sobre a estimativa de tokens (acertou / errou para mais / para menos): implementador 23.527 + revisor 21.149 = 44.676 tokens (só subagentes; o consumo do orquestrador não foi informado). Dentro da faixa P, acima da estimativa de 30 mil.
- Sugestão do revisor, não aplicada (fora do escopo aprovado): teste de que o aviso de arquivo ignorado fica fora do stdout com `--json`.
