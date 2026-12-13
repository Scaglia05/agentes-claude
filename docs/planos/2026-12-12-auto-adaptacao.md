# Baixar um arquivo e a IA se adaptar

## 1. Esquema da ideia

`baixar TIME.md -> entregar à IA -> ela se examina -> escolhe o modo -> começa`

- Nova seção "Adaptação" no topo do TIME.md (e no AGENTS.md). Ao receber o arquivo, a IA verifica o que consegue fazer: ler e gravar arquivos, executar comandos, criar agentes separados.
- Com agentes separados: ela oferece criar os seis no formato dela própria, a partir dos papéis do arquivo, e só grava com aprovação.
- Sem isso: assume os papéis na própria conversa.
- Informa em até 3 linhas o modo escolhido e pede a ideia.
- Não mantemos um adaptador por ferramenta: quem conhece o formato é a própria IA.

## 2. Objetivo e critério de sucesso

- Um único arquivo, sem instalação, sem Python e sem configuração.
- Testado pelo usuário em pelo menos duas ferramentas que não sejam o Claude: uma de conversa e uma que edita arquivos.

## 3. Riscos

| Risco | Tratamento |
|---|---|
| IA inventar um formato de agente que não existe | O texto manda só criar se tiver certeza; senão, seguir na conversa |
| IA gravar arquivos sem pedir | Exige aprovação e nunca substitui arquivo existente; teste confere só as frases |
| Arquivo longo demais | Teste de tamanho já existente |
| Ferramenta não ler o arquivo sozinha | O usuário anexa ou cola; declarado no README |

## 4. Testes

- `python -m unittest discover -s ferramentas`: OK, com teste de que a seção existe e exige aprovação.
- Manual: entregar o arquivo em cada ferramenta e conferir o modo anunciado e a parada na ficha.

## 5. Consumo aproximado de tokens

Porte P, menos de 40 mil (estimativa).

## 6. Modelo e effort por etapa

Orquestrador escreve o texto; revisor no degrau 4 (sonnet/high). Implementador dispensado: mudança em um texto.

## 7. Registro final

Texto escrito pelo orquestrador; revisor (degrau 4) reprovou com 2 pontos críticos e importantes, corrigidos conforme a sugestão dele, sem nova revisão. Pendente: teste do usuário em outras ferramentas.
