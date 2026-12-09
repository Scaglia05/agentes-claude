# Ficha de análise — Melhorias do fluxo dos agentes

Data: 2026-12-09 · Porte: M · Status: concluída

## 1. Esquema da ideia
Quatro frentes, na ordem pedida:
1. Paralelismo: regras no `orquestrador.md` (o que pode rodar junto e o que não pode).
2. Assertividade: relatório do implementador com contagem final dos testes; todo risco da ficha com teste ou justificativa; revisor confere essa ligação; desvio de tokens registrado.
3. Planos: campo "Fora do escopo" na ficha; `quadro.py` ganha `--somar-tokens` para acumular o consumo de cada agente.
4. Front: `painel/index.html` destaca cartões aguardando aprovação, mostra desvio de tokens, avisa quando o `/dados` falha e indica coluna vazia.
- Fluxo: docs (orquestrador) || implementador A (quadro) || implementador B (painel) -> revisor -> fechamento.

## 2. Objetivo e critério de sucesso
- Objetivo: menos retrabalho e menos pontos cegos no fluxo.
- Pronto quando: testes passam (`python -m unittest discover -s ferramentas` e `-s painel`); `--somar-tokens` soma sobre o valor existente (e sobre null); painel abre sem erro de console e mostra os novos elementos; arquivos .md dos agentes contêm as novas regras.

## 3. Possíveis erros e riscos
| Risco | Impacto | Como evitar |
|-------|---------|-------------|
| `--somar-tokens` junto com `--tokens-reais` | Valor ambíguo | Rejeitar a combinação com erro |
| Soma sobre cartão com `tokens_reais` null | Quebra | Tratar null como 0; teste |
| Front usa dado do quadro como HTML | XSS | Manter `textContent` (`no()`) |
| Editar `.claude/agents` altera o comportamento de sessões futuras | Fluxo quebrado | Mudanças só aditivas; revisor confere |
| Dois implementadores no mesmo arquivo | Sobrescrita | Arquivos disjuntos (quadro vs painel) |

## 4. Testes
| Teste | Como rodar | Resultado esperado |
|-------|-----------|--------------------|
| Somar sobre null e sobre valor | `python -m unittest discover -s ferramentas` | soma correta; combinação inválida retorna erro |
| Regressão geral | idem e `-s painel` | tudo OK |
| Front | preview do painel, console e leitura da página | sem erros; destaque, desvio e avisos visíveis |

## 5. Consumo aproximado de tokens (estimativa)
- Arquivos a ler: agentes, quadro.py, painel (já lidos).
- Chamadas: 2 implementadores em paralelo + 1 revisor.
- Faixa estimada: M, cerca de 60-90 mil tokens (estimativa).

## 6. Modelo/effort por etapa
| Etapa | Agente | Degrau | Por quê | Opção mais barata descartada e motivo |
|-------|--------|--------|---------|----------------------------------------|
| Docs dos agentes e ficha | orquestrador | atual | Textos curtos e aditivos | Delegar: custo de contexto maior que a edição |
| quadro.py + testes | implementador | 3 (sonnet/medium) | 1-2 arquivos, lógica simples | Degrau 2: inclui testes |
| index.html | implementador | 3 (sonnet/medium) | 1 arquivo, sem regra de negócio | Degrau 2: exige verificação visual |
| Revisão | revisor | 6 (opus/high), regra do porte M | Mexe em definição de agentes | Degrau 4: regra do projeto pede 6 para M |

## 7. Registro final
- Degraus realmente usados: docs e ficha pelo orquestrador; 2 implementadores no degrau 3 (sonnet/medium) em paralelo; revisão no degrau 6 (opus/high). Ajuste do desvio no painel feito pelo orquestrador.
- Subidas de degrau e motivo: nenhuma; revisor aprovou de primeira.
- Observações sobre a estimativa de tokens: subagentes somaram 73.833 tokens (22.619 + 20.806 + revisor 30.408), contra 75.000 estimados: desvio de cerca de -2%. Orquestrador fora do total (não informado).
- Verificação: 33 testes de `ferramentas` e 5 de `painel` OK (6 rodadas minhas, 24 do revisor). Painel conferido no navegador (texto e console); o destaque "Aguardando você" e o aviso "Sem conexão" não foram vistos em ação.
- Falha única de teste relatada por um implementador: não reproduzida em 30 execuções; causa não identificada (hipótese não verificada: PermissionError do Windows ao trocar/limpar arquivo temporário).
- Fora do escopo / sugestões não aplicadas: (1) `quadro.py` ler-somar-gravar sem trava: duas chamadas simultâneas de `--somar-tokens` perdem uma soma e o comentário do código sugere atomicidade; (2) `tokens_reais` textual no JSON gera TypeError com traceback; (3) conferir `returncode` nas somas intermediárias de `test_quadro.py`; (4) painel pode mostrar "NaN%" se `tokens_reais` não for número, e este ficou com desvio restrito a cartões concluídos; (5) o aviso "Sem conexão" e o destaque de aprovação ainda sem teste automatizado.
