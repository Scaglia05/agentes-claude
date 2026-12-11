# agentes-claude

Time de seis agentes para o Claude Code que analisa uma ideia, planeja, implementa, testa, revisa e audita, com o modelo de menor custo capaz de cumprir o objetivo.

![Python 3.11](https://img.shields.io/badge/Python-3.11-blue)
![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-yellow)
![Sem dependências](https://img.shields.io/badge/depend%C3%AAncias-nenhuma-brightgreen)
![Claude Code](https://img.shields.io/badge/Claude_Code-subagentes-8A5CF6)

![Demonstração animada do painel: os agentes recebem e executam tarefas](docs/img/painel.gif)

*Modo demonstração do painel, com dados de exemplo.*

## O time

| ![orquestrador](https://img.shields.io/badge/orquestrador-8B5CF6?style=for-the-badge) | ![arquiteto](https://img.shields.io/badge/arquiteto-2F80ED?style=for-the-badge) | ![implementador](https://img.shields.io/badge/implementador-F2870D?style=for-the-badge) |
|:---:|:---:|:---:|
| Recebe a ideia e delega | Planeja e pesquisa | Implementa e testa |
| ![front](https://img.shields.io/badge/front-E64FB0?style=for-the-badge) | ![revisor](https://img.shields.io/badge/revisor-E5484D?style=for-the-badge) | ![seguranca](https://img.shields.io/badge/seguran%C3%A7a-1F8A5B?style=for-the-badge) |
| Implementa a interface | Revisa sem editar | Audita sem editar |

Todos seguem a mesma postura, definida em `CLAUDE.md`: críticos, assertivos, minimalistas, diretos, analíticos, questionadores e versáteis.

## Sumário

- [Sobre o projeto](#sobre-o-projeto)
- [Funcionalidades](#funcionalidades)
- [Início rápido](#início-rápido)
- [Instalação](#instalação)
- [Uso](#uso)
- [Referência dos agentes](#referência-dos-agentes)
- [Exemplos incluídos](#exemplos-incluídos)
- [Arquitetura](#arquitetura)
- [Tratamento de erros](#tratamento-de-erros)
- [Testes](#testes)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Limitações conhecidas](#limitações-conhecidas)
- [Solução de problemas](#solução-de-problemas)
- [Documentação](#documentação)
- [Autores](#autores)
- [Licença](#licença)

## Sobre o projeto

O repositório define um orquestrador e cinco subagentes do Claude Code, as regras que eles seguem e um painel local para acompanhá-los.

Problemas que busca resolver:

1. **Implementação sem plano.** Cada ideia ganha uma ficha de análise, aprovada pelo usuário antes do código.
2. **Gasto sem controle.** A escada de custo começa no modelo mais barato com chance real de sucesso.
3. **Código sem segunda leitura.** O revisor não escreve o código que avalia.
4. **Trabalho invisível.** O painel mostra quem faz o quê.

## Funcionalidades

- Orquestrador como agente padrão da sessão.
- Agente de interface no lugar do implementador nas tarefas de tela.
- Auditoria de segurança em paralelo com a revisão, apenas em mudanças sensíveis.
- Ficha de análise por ideia em `docs/planos/`.
- Quadro de tarefas em `docs/planos/board.json`, protegido contra chamadas simultâneas.
- Registro dos eventos dos subagentes por hooks.
- Painel com bonecos animados, balões, quadro e modo demonstração.
- Instalador que leva o time a outro projeto sem apagar nem substituir arquivos.

## Início rápido

Requer Claude Code, Git e Python.

```bash
git clone https://github.com/Scaglia05/agentes-claude.git
```

```bash
cd agentes-claude
```

```bash
claude
```

Na sessão, descreva a ideia em linguagem natural.

## Instalação

| Requisito | Versão | Finalidade |
|---|---|---|
| Claude Code | com suporte a subagentes e hooks | executar os agentes |
| Python | 3.11 (testado com 3.11.9) | hooks, quadro, instalador e painel |
| Git | qualquer recente | clonar o repositório |
| Node.js | opcional (testado com 24.18.0) | parte dos testes do painel |

Não há pacotes a instalar nem ambiente virtual: o código usa apenas a biblioteca padrão. O comando `python` precisa estar no `PATH`, pois os hooks o chamam.

### Em outro projeto

1. Simule, sem alterar nada:

```bash
python ferramentas/instalar.py C:\caminho\do\projeto --simular
```

2. Instale:

```bash
python ferramentas/instalar.py C:\caminho\do\projeto
```

3. Abra uma sessão do Claude Code na pasta do projeto.

<details>
<summary>O que o instalador faz</summary>

- Cria os seis agentes, o hook, o painel, `ferramentas/quadro.py`, o modelo de ficha e a ficha de exemplo.
- Cria `CLAUDE.md` ou acrescenta as regras entre marcadores.
- Cria ou mescla `.claude/settings.json`.
- Não substitui arquivos existentes e avisa sobre os conflitos.

Os arquivos passam a fazer parte da pasta do projeto. Confira o `git status` antes de commitar; acrescente `docs/planos/log.jsonl` ao `.gitignore`.

</details>

## Uso

### Conversa com os agentes

| Para | Escreva |
|---|---|
| Começar | "Quero que o contador de linhas aceite a opção --json" |
| Aprovar a ficha | "Aprovado" |
| Pedir ajuste | "Mude o critério de sucesso para ..." |
| Dispensar a aprovação em tarefas pequenas | "Se for porte P, pode seguir sem aprovação" |
| Chamar um agente específico | "Use o revisor nas mudanças atuais" |
| Auditar segurança fora do fluxo | "Use o seguranca nas mudanças atuais" |

Para uma mudança de uma linha, é mais barato pedir diretamente, sem o fluxo.

### Painel

```bash
python painel/servidor.py
```

Abra `http://127.0.0.1:8765`. Para usar outra porta, informe o número ao fim do comando.

| Área | Conteúdo |
|---|---|
| Cena | um boneco e um lote por agente (grade 3x2 na tela larga, 2x3 no celular); livres passeiam, ocupados trabalham no posto |
| Quem faz o quê agora | situação e tarefa de cada agente |
| Quadro de tarefas | cartões por etapa: ficha, aprovação, implementação, revisão, concluído |
| Detalhes recolhidos | métricas, escada de custo e últimos eventos |
| Ver demonstração | simula um fluxo completo no navegador, sem gravar dados |

Se a conexão cair, a cena para e mostra "Último estado conhecido". A página `/editor` gera o texto de um agente e do `settings.json` para copiar, sem gravar no disco.

### Linha de comando

Atualizar o quadro:

```bash
python ferramentas/quadro.py 2026-01-31-exemplo --titulo Exemplo --porte P --etapa ficha
```

```text
Cartão 2026-01-31-exemplo: etapa ficha
```

O exemplo grava no quadro do projeto. Para experimentar sem alterá-lo, acrescente `--arquivo` com outro caminho.

Contar linhas por linguagem (ferramenta de exemplo):

```bash
python ferramentas/contar_linhas.py ferramentas
```

```text
Linguagem    Arquivos   Linhas
Python              6      959
```

## Referência dos agentes

| Agente | Função | Modelo / effort padrão | Ferramentas |
|---|---|---|---|
| orquestrador | recebe a ideia, preenche a ficha e delega | opus / medium | todas |
| arquiteto | planeja ideias de porte M ou G | opus / high | leitura, escrita de plano e pesquisa na web |
| implementador | implementa, testa e depura | sonnet / medium | leitura, edição e terminal |
| front | implementa interface, responsividade e acessibilidade | sonnet / medium | leitura, edição e terminal |
| revisor | revisa o diff contra a ficha | sonnet / high | leitura e terminal |
| seguranca | audita segurança e confiabilidade | opus / high | leitura e terminal |

O orquestrador pode trocar modelo e effort a cada chamada.

- `front` substitui o `implementador` nas tarefas de tela; os dois só trabalham juntos com arquivos separados.
- `seguranca` é chamado somente quando o diff toca login, permissão, SQL, segredos, entrada externa ou rede.

<details>
<summary>Escada de custo</summary>

| Degrau | Modelo / effort | Uso |
|---|---|---|
| 1 | haiku | buscas, listagens, resumos |
| 2 | sonnet / low | edições simples, documentação, commits |
| 3 | sonnet / medium | código comum e testes de rotina |
| 4 | sonnet / high | features médias, bugs de causa incerta |
| 5 | opus / medium | mudanças em várias camadas |
| 6 | opus / high | segurança, bugs difíceis, concorrência |
| 7 | opus / xhigh | arquitetura e decisões difíceis de desfazer |
| 8 | fable / high | somente com autorização do usuário |

Após duas subidas sem sucesso, o usuário é consultado.

</details>

<details>
<summary>Conteúdo da ficha de análise</summary>

1. Esquema da ideia.
2. Objetivo e critério de sucesso.
3. Erros e riscos.
4. Testes.
5. Estimativa de tokens (porte P, M ou G).
6. Modelo e effort por etapa.
7. Registro final.

</details>

## Exemplos incluídos

| Arquivo | Descrição |
|---|---|
| `docs/exemplos/ficha-exemplo-porte-p.md` | ficha de referência para o formato |
| `docs/planos/2026-12-09-contador-de-linhas.md` | primeira execução do implementador e do revisor |
| `docs/planos/2026-12-09-painel-vivo.md` | tarefa com reprovação e subida de degrau |

## Arquitetura

```mermaid
flowchart TD
    U[Ideia do usuário] --> O[orquestrador]
    O --> F[Ficha de análise]
    F -- "porte M ou G" --> A[arquiteto]
    A --> AP{Aprovação}
    F -- "porte P" --> AP
    AP -- "aprovada" --> I[implementador]
    AP -- "tarefa de tela" --> FR[front]
    I --> R[revisor]
    FR --> R
    I -- "código sensível" --> S[seguranca]
    S -- "reprovado" --> I
    FR -- "código sensível" --> S
    R -- "reprovado: sobe um degrau" --> I
    R -- "aprovado" --> C[Registro final]
    S -- "aprovado" --> C
    classDef orq fill:#8B5CF6,stroke:#5B21B6,color:#fff
    classDef arq fill:#2F80ED,stroke:#1E4E8C,color:#fff
    classDef imp fill:#F2870D,stroke:#9A5200,color:#fff
    classDef rev fill:#E5484D,stroke:#8F1D21,color:#fff
    classDef fro fill:#E64FB0,stroke:#9C3A78,color:#fff
    classDef seg fill:#1F8A5B,stroke:#146844,color:#fff
    class O,F,C orq
    class A arq
    class I imp
    class R rev
    class FR fro
    class S seg
```

<details>
<summary>Como o painel recebe os dados</summary>

```mermaid
sequenceDiagram
    participant C as Claude Code
    participant H as registrar.py
    participant D as docs/planos
    participant S as servidor.py
    participant N as Navegador
    C->>H: evento de subagente
    H->>D: grava em log.jsonl e move o cartão
    N->>S: GET /dados
    S->>D: lê board.json e log.jsonl
    S-->>N: cartões e eventos
```

</details>

| Módulo | Responsabilidade |
|---|---|
| `.claude/agents/` | definição dos seis agentes |
| `.claude/hooks/registrar.py` | grava os eventos e move o cartão aberto mais recente |
| `ferramentas/quadro.py` | cria e atualiza cartões, com trava e escrita atômica |
| `ferramentas/instalar.py` | copia o time para outro projeto |
| `ferramentas/contar_linhas.py` | exemplo de entrega feita pelo time |
| `painel/servidor.py` | serve `/`, `/editor` e `/dados` em `127.0.0.1` |
| `painel/index.html` | cena, quadro e demonstração |

Decisões de projeto:

- Somente biblioteca padrão, para instalar sem dependências.
- O log guarda tipo do agente, descrição curta, modelo, identificador e horário; o prompt não é gravado.
- O painel escuta apenas no próprio computador e usa rotas fixas.
- Falha no registro não interrompe o trabalho dos agentes.

## Tratamento de erros

| Origem | Mensagem |
|---|---|
| `quadro.py`, id inválido | `Erro: id fora do padrão AAAA-MM-DD-nome: nao-existe` |
| `quadro.py`, trava ocupada ou sem escrita | `não foi possível obter a trava ...` |
| `instalar.py`, destino inválido | `Erro: o destino não é uma pasta existente: C:\nao\existe` |
| `contar_linhas.py`, pasta inválida | `Erro: pasta não encontrada: C:\nao\existe` |
| Painel, servidor parado | `Sem conexão com o painel` |
| Painel, resposta de erro | `O painel respondeu com erro <código>` |
| Painel, resposta inválida | `Dados do painel ilegíveis` |

## Testes

```bash
python -m unittest discover -s ferramentas
```

```bash
python -m unittest discover -s painel
```

Na última execução: 37 testes em `ferramentas` e 29 em `painel`, todos aprovados. Cobrem contagem de linhas, instalação, quadro (inclusive concorrência), servidor e lógica da página. Sem Node.js, os testes que executam o JavaScript são pulados. Não há integração contínua configurada.

## Estrutura do projeto

```text
.
├── .claude/
│   ├── agents/              # seis agentes
│   ├── hooks/registrar.py   # registro dos eventos
│   ├── launch.json          # inicia o painel no aplicativo
│   └── settings.json        # agente padrão e hooks
├── docs/
│   ├── exemplos/            # ficha de referência
│   ├── img/painel.gif       # animação deste README
│   └── planos/              # fichas e board.json
├── ferramentas/             # quadro, instalador, contador e testes
├── painel/                  # servidor, páginas e testes
├── .gitignore
├── CLAUDE.md                # regras, escada de custo e ficha
├── LICENSE                  # licença MIT
└── README.md
```

## Limitações conhecidas

- O consumo de tokens do próprio orquestrador não é medido, só o dos subagentes.
- As faixas de porte são grosseiras: houve tarefa de porte M com 307 mil tokens, acima do limite de 250 mil.
- Reinstalar não atualiza arquivos já instalados, e não há desinstalador.
- O log não tem rotação e registra encerramentos do orquestrador sem início correspondente.
- Um cartão abandonado na etapa de ficha mantém o orquestrador como ocupado no painel.
- Durante a demonstração, a atividade real não aparece.
- Em telas de 400 px, rótulos longos da coluna da esquerda podem ficar cortados na borda durante o passeio.
- Em janelas baixas, a cena de duas linhas e a faixa de agentes não cabem juntas sem rolar.
- O cartão do quadro avança sempre que um desses agentes começa, mesmo se chamado fora do fluxo: `implementador` e `front` levam à implementação; `revisor` e `seguranca`, à revisão.
- O painel não foi conferido em Firefox, e os agentes não foram testados em Linux ou macOS.

## Solução de problemas

| Sintoma | Causa provável | Ação |
|---|---|---|
| Agentes novos não são chamados | sessão aberta antes da instalação | abra uma nova sessão |
| Todos os bonecos livres | nenhuma tarefa em andamento | use "Ver demonstração" ou inicie uma tarefa |
| Painel mostra outro projeto ou vazio | porta usada por outro painel | informe outra porta |
| Eventos não aparecem | `python` fora do `PATH` ou sessão aberta fora da raiz | ajuste o `PATH` e abra a sessão na raiz |
| Sessão com worktree sem eventos locais | o log é gravado na pasta principal | consulte o painel da pasta principal |

## Documentação

- [Regras gerais, escada de custo e ficha](CLAUDE.md)
- [Modelo de ficha](docs/planos/_modelo-ficha.md)
- [Documentação oficial de subagentes](https://code.claude.com/docs/en/sub-agents)

## Autores

- Guilherme Augusto Scaglia

## Licença

Distribuído sob a licença MIT. Consulte o arquivo [LICENSE](LICENSE).
