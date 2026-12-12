# Agentes de segurança e front

## 1. Esquema da ideia

- `seguranca`: auditor somente leitura (Read, Grep, Glob, Bash), opus/high. Chamado só quando o diff toca login, permissão, SQL, segredos, entrada externa ou rede. Roda em paralelo com o revisor.
- `front`: implementador de interface (HTML, CSS, JS, responsividade, acessibilidade), sonnet/medium. Substitui o implementador nas tarefas de tela; os dois só trabalham juntos com arquivos disjuntos.
- Perfil do `seguranca` (pedido do usuário): analisa brechas de segurança e confiabilidade (falhas sem tratamento, perda ou corrupção de dados, concorrência, recursos não liberados). Crítico, assertivo, direto e minimalista: só achados com arquivo:linha, cenário de falha, gravidade e correção; veredito no topo.
- Perfil do `front` (pedido do usuário): animações dinâmicas, interatividade e funcionamento real; identidade visual própria, fiel ao tema do projeto, com padrões que remetam a IA (redes de nós, fluxo de partículas, estados de processamento).
- Regra geral para os 6 agentes (pedido do usuário), em "Regras gerais" do CLAUDE.md do projeto: críticos, assertivos, minimalistas, diretos, analíticos, questionadores e versáteis. Questionar = apontar premissa frágil ou alternativa melhor com motivo; perguntar ao usuário só o que muda o resultado (máximo 3). Versátil = adaptar-se à linguagem e ao tema do projeto.
- Orquestrador: regras de quando chamar cada um.
- Painel: dois bonecos novos, com lotes "Vitrine" (front) e "Guarita" (segurança), em grade 3x2 (tela larga) e 2x3 (celular).
- Instalador, testes, README e GIF atualizados. Depois, atualizar a instalação em C:\Delta.

Fluxo: `ficha -> implementador ou front -> revisor (+ seguranca, se sensível) -> fechamento`

## 2. Objetivo e critério de sucesso

- Os dois arquivos existem em `.claude/agents/` e o instalador os copia para um projeto vazio.
- O painel mostra 6 agentes, anima os novos pelos eventos do log, sem erros no console, em 1366 px e 400 px.
- Todos os testes passam.

## 3. Riscos

| Risco | Tratamento |
|---|---|
| Custo: auditoria opus/high em toda tarefa | Regra com gatilhos no orquestrador; conferida na revisão (sem teste automático) |
| Front e implementador no mesmo arquivo | Regra de arquivos disjuntos; sem teste automático |
| Seis lotes apertados no celular | Conferência visual em 400 px |
| Painel antigo com nomes fixos ignora os novos | Teste de estado da equipe com 6 agentes |
| Instalação antiga em C:\Delta com arquivos diferentes | Simular antes; mostrar conflitos antes de sobrescrever |
| Agentes novos só aparecem em sessão nova | Avisar na entrega |

## 4. Testes

- `python -m unittest discover -s painel` e `python -m unittest discover -s ferramentas`: terminam em OK.
- Caso de borda: `front` e `seguranca` abertos ao mesmo tempo aparecem os dois como trabalhando.
- Painel no navegador: demonstração completa em 1366 px e 400 px.

## 5. Consumo aproximado de tokens (estimativa)

Porte M, 120 a 220 mil. A última mudança do painel custou 306 mil contra 90 mil estimados.
Chamadas: implementador (1) e revisor (1).

## 6. Modelo e effort por etapa

- Ficha: orquestrador. Arquiteto dispensado: o código já foi mapeado nesta sessão.
- Implementação: degrau 4 (sonnet/high), por causa do desenho em canvas. Sonnet/medium descartado pelo histórico de duas reprovações no painel.
- Revisão: degrau 6 (opus/high), porte M. Sonnet/high descartado pela regra do porte.

## 7. Registro final

- Degraus usados: implementação 4 (sonnet/high) e revisão 6 (opus/high), sem subida de degrau.
- Revisão: reprovou por duas linhas desatualizadas no README e pelos agentes novos ocultos pelo ignore global; README corrigido pelo orquestrador, sem nova revisão.
- Ajustes do orquestrador: hook com as etapas de front e seguranca (com teste), GIF e instalação em C:\Delta (0 conflitos ao fim).
- Testes: 29 (painel) e 37 (ferramentas), OK.
- Tokens dos subagentes: 189 mil contra 170 mil estimados (+11%).
- Pendente no commit: `git add -f .claude/agents/front.md .claude/agents/seguranca.md`.

## Fora do escopo

- Rótulos longos podem ser cortados em 400 px durante o passeio.
- Em código sensível de porte P, o revisor sobe para opus/high junto com o seguranca; avaliar economia.
