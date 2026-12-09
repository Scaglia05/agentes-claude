# Ficha de análise — contador de linhas por linguagem

Data: 2026-12-09 · Porte: P · Status: concluída

## 1. Esquema da ideia
- Script `ferramentas/contar_linhas.py`, apenas biblioteca padrão.
- Fluxo: pasta -> percorrer arquivos -> classificar por extensão -> contar linhas não vazias -> tabela.

## 2. Objetivo e critério de sucesso
- Objetivo: saber quantas linhas há por linguagem em uma pasta.
- Pronto quando: `python ferramentas/contar_linhas.py <pasta>` imprime linguagem, arquivos e linhas, em ordem decrescente de linhas, e os testes passam.

## 3. Possíveis erros e riscos
| Risco | Impacto | Como evitar |
|-------|---------|-------------|
| Contar `.git`, `node_modules`, `bin`, `obj` | Números inflados | Ignorar essas pastas |
| Arquivo que não é UTF-8 | Falha na leitura | `errors="replace"` |
| Pasta inexistente | Erro sem explicação | Mensagem clara e código de saída 2 |

## 4. Testes
| Teste | Como rodar | Resultado esperado |
|-------|-----------|--------------------|
| Unitários em `ferramentas/test_contar_linhas.py` | `python -m unittest discover -s ferramentas` | Todos passam |

## 5. Consumo aproximado de tokens (estimativa)
- Arquivos a ler: 1 (esta ficha).
- Chamadas de agente previstas: implementador e revisor.
- Faixa estimada: P.

## 6. Modelo/effort por etapa
| Etapa | Agente | Degrau (modelo/effort) | Por quê | Opção mais barata descartada e motivo |
|-------|--------|------------------------|---------|----------------------------------------|
| Implementação | implementador | 3 (sonnet/medium) | Código comum | sonnet/low: há testes e casos de borda |
| Revisão | revisor | 4 (sonnet/high) | Regra para porte P | sonnet/medium: a revisão é a última barreira |

## 7. Registro final
- Degraus realmente usados: implementador 3 (sonnet/medium), revisor 4 (sonnet/high).
- Subidas de degrau e motivo: nenhuma; aprovado na primeira revisão. Três sugestões opcionais aplicadas depois (UTF-16, arquivo ilegível, pastas com maiúsculas).
- Observações sobre a estimativa de tokens: 41.132 nos dois subagentes (21.840 + 19.292), sem contar o orquestrador; acima da faixa P (< 30 mil).
