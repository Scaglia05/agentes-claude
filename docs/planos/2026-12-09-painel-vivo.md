# Ficha de análise — Painel vivo

Data: 2026-12-09 · Porte: M · Status: concluída

## 1. Esquema da ideia
- Cena maior, ocupando a largura da tela, como peça principal.
- Bonecos maiores e distintos por papel, com animação mesmo ociosos (andar pela fazenda).
- Balão com a tarefa de cada um e uma faixa "quem faz o quê agora", em letra grande.
- Quadro de tarefas simplificado; métricas e eventos recolhidos abaixo.
- Modo demonstração: botão que simula um fluxo completo, identificado como simulação.
- Fluxo: dados do servidor -> estado de cada agente -> cena e faixa de tarefas.

## 2. Objetivo e critério de sucesso
- Objetivo: painel bonito, dinâmico e de leitura imediata.
- Critério: em 1366x768, sem rolar, vê-se a cena e a tarefa de cada agente; a demonstração percorre os quatro agentes; sem erros no console; testes do painel passam.

## 3. Possíveis erros e riscos
- Gosto visual é subjetivo: validar com captura de tela antes do commit.
- Simulação confundida com trabalho real: selo "Demonstração" e nenhum dado gravado.
- Descrição longa estourar o balão: cortar com reticências, texto completo na faixa.
- Janela estreita: faixa passa para duas colunas.

## 4. Testes
- `python -m unittest discover -s painel` -> OK.
- Navegador: demonstração do início ao fim, console sem erros, larguras 1366 e 400.

## 5. Consumo aproximado de tokens (estimativa)
- Porte M. Arquivos: painel/index.html e test_painel.py. Implementação e revisão: 60 a 120 mil.

## 6. Modelo/effort por etapa
| Etapa | Agente | Degrau | Por quê | Opção mais barata descartada e motivo |
|-------|--------|--------|---------|----------------------------------------|
| Implementação | implementador | 4 (sonnet/high) | Redesenho com animação | sonnet/medium: a versão anterior não agradou |
| Revisão | revisor | 4 (sonnet/high) | Só interface, sem dado sensível | opus/high: custo sem ganho |

Fora do escopo: biblioteca gráfica externa, som e edição de tarefas pela tela.

## 7. Registro final
- Degraus usados: implementador 4 (sonnet/high) e 5 (opus/medium); revisor 4 (sonnet/high, abaixo do 6 previsto para porte M) e 6 (opus/high); ajuste final feito pelo orquestrador.
- Subidas: 1. A primeira revisão reprovou ("Pronto!" falso, animação sem conexão, testes que não pegavam erro). A segunda achou um erro no servidor com id que não é texto, corrigido em seguida com teste, sem nova revisão.
- Testes: 25 do painel e 37 das ferramentas, OK. Navegador: demonstração até o fim, larguras 1366 e 400, console sem erros.
- Tokens nos subagentes: 306.549, contra 90.000 estimados (+241%). Causa: duas rodadas extras e testes com navegador simulado.
- Fora do escopo: eventos "orquestrador" sem início no log; log sem rotação; cartão abandonado em "ficha" mantém o orquestrador ocupado; atividade real fica oculta durante a demonstração; rótulo do implementador cortado na borda em 400 px.
