# Ficha de análise — Pendências finais

Data: 2026-12-09 · Porte: P · Status: concluída

## 1. Esquema da ideia
- Trava no `ferramentas/quadro.py` para que duas chamadas simultâneas não percam atualização.
- Balões de conversa na fazenda (`painel/index.html`).
- Fluxo: quadro.py + teste -> balões -> testes.

## 2. Objetivo e critério de sucesso
- Objetivo: fechar as pendências de funcionamento.
- Pronto quando: (a) um teste com várias chamadas simultâneas de `--somar-tokens` chega à soma exata; (b) quando um subagente começa, o orquestrador mostra por 6 s o balão "<agente>: <descrição>"; quando termina, o agente mostra "Pronto" por 4 s antes de voltar; (c) todos os testes passam.
- Fora do escopo: desinstalador, atualização pelo instalador, consumo de tokens do orquestrador.

## 3. Possíveis erros e riscos
| Risco | Impacto | Como evitar |
|-------|---------|-------------|
| Trava esquecida por processo morto | Quadro nunca mais atualiza | Trava com mais de 10 s é considerada abandonada |
| Espera infinita pela trava | Hook ou orquestrador pendurado | Desistir após cerca de 5 s com erro (o hook tem timeout de 10 s) |
| Texto do log usado como HTML | XSS | Só `textContent` |
| Balão na primeira carga da página para eventos antigos | Balões falsos | Não anunciar na primeira leitura |

## 4. Testes
| Teste | Como rodar | Resultado esperado |
|-------|-----------|--------------------|
| Somas simultâneas (8 processos) | `python -m unittest discover -s ferramentas` | soma exata; sem arquivo de trava sobrando |
| Trava abandonada | idem | atualização funciona |
| Regressão | idem e `-s painel` | OK |

## 5. Consumo aproximado de tokens (estimativa)
- Arquivos a ler: quadro.py, test_quadro.py, painel/index.html.
- Chamadas: implementador e revisor. Faixa: P/M, 40 a 60 mil.

## 6. Modelo/effort por etapa
| Etapa | Agente | Degrau | Por quê | Opção mais barata descartada e motivo |
|-------|--------|--------|---------|----------------------------------------|
| Implementação | implementador | 4 (sonnet/high) | Concorrência | sonnet/medium: erro sutil custa caro |
| Revisão | revisor | 4 (sonnet/high) | Porte P | sonnet/medium: última barreira |

## 7. Registro final
- Degraus realmente usados: implementador 4 (sonnet/high, trava), revisor 4 (sonnet/high). Balões e dois ajustes sugeridos pelo revisor feitos pelo orquestrador.
- Subidas de degrau e motivo: nenhuma.
- Observações sobre a estimativa de tokens: 78.252 nos subagentes (49.233 + 29.019), acima dos 50 mil previstos (+57%).
