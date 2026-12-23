# agentes-claude

Um time de seis agentes para a sua IA: da ideia ao código revisado, gastando o mínimo de modelo.

![Python 3.11](https://img.shields.io/badge/Python-3.11-blue)
![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-yellow)
![Sem dependências](https://img.shields.io/badge/depend%C3%AAncias-nenhuma-brightgreen)
![Claude Code](https://img.shields.io/badge/Claude_Code-subagentes-8A5CF6)

[Use na sua IA](#use-na-sua-ia) · [Time](#time) · [Fluxo](#fluxo) · [Como usar](#como-usar) · [Painel](#painel) · [Detalhes](#detalhes)

## Use na sua IA

| Modo | Para quem | O que usar | Situação |
|---|---|---|---|
| Universal | IA de conversa, sem instalar nada | [TIME.md](TIME.md) | ainda não testado em outra IA |
| Projeto | ferramenta que lê `AGENTS.md` | [AGENTS.md](AGENTS.md) | ainda não testado |
| Subagentes | Claude Code | [.claude/agents](.claude/agents) | em uso neste repositório |

**Basta um arquivo:** baixe o `TIME.md`, entregue à IA e escreva a ideia.

```text
TIME.md → a IA verifica o que consegue fazer
            ├─ cria agentes separados: oferece criar os seis no formato dela
            └─ não cria: assume um papel de cada vez
         → para na ficha e espera o seu "aprovado"
```

**Projeto:** rode o [instalador](#1-instalar-no-seu-projeto) e peça a ideia na sua ferramenta. Um `AGENTS.md` que já exista não é substituído.

**Subagentes:** instale e abra uma sessão, como em [Como usar](#como-usar).

![Painel animado: os seis agentes recebem e executam tarefas](docs/img/painel.gif)

## Time

![Os seis agentes: quando cada um entra, como trabalha e o que entrega](docs/img/time.svg)

<details>
<summary>Mesma informação em tabela</summary>

| Apelido | Agente | Quando | Como | Entrega | Modelo / effort |
|---|---|---|---|---|---|
| Alfa | orquestrador | toda ideia | entende, escreve a ficha, delega | ficha e resumo | opus / medium |
| Sigma | arquiteto | toda tarefa não trivial | lê o código, pesquisa, compara até 3 opções | plano em passos | opus / high |
| Beta | implementador | ficha aprovada | segue os passos, testa, corrige | código e testes | sonnet / medium |
| Pixel | front | tarefa de tela | monta, anima, confere no celular | interface | sonnet / medium |
| Lupa | revisor | fim da entrega | compara diff e ficha, roda os testes | aprovado ou reprovado | sonnet / high |
| Ômega | seguranca | login, permissão, SQL, segredos, entrada externa, rede | audita o diff sem editar | achados com correção | opus / high |

O orquestrador pode trocar modelo e effort a cada chamada.

</details>

**Todos:** críticos, assertivos, minimalistas, diretos, analíticos, questionadores e versáteis.

## Fluxo

![Ideia, ficha, sua aprovação, implementação, revisão e entrega](docs/img/fluxo.svg)

## Como usar

### 1. Instalar no seu projeto

```bash
git clone https://github.com/Scaglia05/agentes-claude.git
cd agentes-claude
python ferramentas/instalar.py C:\caminho\do\projeto --simular
python ferramentas/instalar.py C:\caminho\do\projeto
```

Não apaga nem substitui arquivos. Antes de commitar, confira o `git status`.

### 2. Abrir e pedir

Abra uma **sessão nova** do Claude Code na pasta do projeto:

```bash
claude
```

| Você escreve | Acontece |
|---|---|
| "Quero que o contador aceite a opção --json" | ficha para aprovar |
| "Aprovado" | implementação e revisão |
| "Mude o critério de sucesso para ..." | ficha ajustada |
| "Lupa, revise as mudanças atuais" | só a revisão |
| "Ômega, audite as mudanças atuais" | só a auditoria |

Mudança de uma linha: peça direto, sem o fluxo.

### 3. Acompanhar

```bash
python painel/servidor.py
```

Abra `http://127.0.0.1:8765`.

No Claude Code o painel se atualiza sozinho. Sem hooks, registre o começo e o fim de cada papel:

```bash
python ferramentas/registro.py inicio implementador --descricao "Criar a opção --json"
python ferramentas/registro.py fim implementador
```

## Painel

| Área | Mostra |
|---|---|
| Cena | um boneco e um lote por agente |
| Quem faz o quê agora | situação e tarefa de cada um |
| Quadro | ficha → aprovação → implementação → revisão → concluído |
| Ver demonstração | fluxo completo com dados de exemplo |

Página `/editor`: gera o texto de um novo agente para copiar. Outra porta: informe o número ao fim do comando.

## Detalhes

<details>
<summary>Requisitos</summary>

| Requisito | Versão |
|---|---|
| Claude Code | com subagentes e hooks; só no modo com subagentes |
| Python | 3.11 (testado com 3.11.9), `python` no `PATH` |
| Git | qualquer recente |
| Node.js | opcional, para parte dos testes (testado com 24.18.0) |

Sem pacotes a instalar. O modo universal não tem requisito: basta o `TIME.md`.

</details>

<details>
<summary>Escada de custo</summary>

| Degrau | Modelo / effort | Uso |
|---|---|---|
| 1 | haiku | buscas, resumos |
| 2 | sonnet / low | edições simples |
| 3 | sonnet / medium | código comum |
| 4 | sonnet / high | features médias |
| 5 | opus / medium | várias camadas |
| 6 | opus / high | segurança, bugs difíceis |
| 7 | opus / xhigh | arquitetura |
| 8 | fable / high | só com autorização |

Falhou, sobe um degrau. Após duas subidas, o usuário é consultado. Regras em [CLAUDE.md](CLAUDE.md).

</details>

<details>
<summary>Arquitetura</summary>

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

| Caminho | Conteúdo |
|---|---|
| `agentes/` | fonte do time, sem nada específico de ferramenta |
| `TIME.md`, `AGENTS.md`, `.claude/agents/` | montados a partir de `agentes/` |
| `.claude/hooks/registrar.py` | registra eventos e move o cartão |
| `ferramentas/` | gerador, instalador, quadro, registro manual, contador de linhas e testes |
| `painel/` | servidor, páginas e testes |
| `docs/planos/` | fichas e `board.json` |

O prompt não é gravado no log. O painel escuta apenas no próprio computador.

</details>

<details>
<summary>Alterar o time</summary>

Edite em `agentes/` e monte os arquivos de novo:

```bash
python ferramentas/gerar.py
```

Um teste falha se um arquivo montado for editado à mão. O que é próprio do Claude Code (modelo, effort, ferramentas, cor) fica em `ferramentas/adaptador_claude.py`.

</details>

<details>
<summary>Testes</summary>

```bash
python -m unittest discover -s ferramentas
python -m unittest discover -s painel
```

Última execução: 53 e 31 testes, todos aprovados. Não há integração contínua.

</details>

<details>
<summary>Problemas comuns</summary>

| Sintoma | Ação |
|---|---|
| Agente novo não é chamado | abra uma nova sessão |
| Bonecos parados e livres | não há tarefa; use "Ver demonstração" |
| Painel de outro projeto ou vazio | informe outra porta |
| Eventos não aparecem | confira o `PATH` e abra a sessão na raiz |
| Sessão com worktree | veja o painel da pasta principal |

</details>

<details>
<summary>Limitações</summary>

- Os modos universal e de projeto não foram testados em outra IA.
- Sem subagentes, a revisão depende de você abrir uma conversa nova.
- Fora do Claude Code, o painel só se move com o registro manual, e um início sem fim some após 30 minutos.
- O instalador não copia o `TIME.md` nem a pasta `agentes/`.
- O consumo do orquestrador não é medido, só o dos subagentes.
- Reinstalar não atualiza arquivos já instalados; não há desinstalador.
- O log não tem rotação.
- O cartão avança quando um agente começa, mesmo fora do fluxo.
- Em telas de 400 px, alguns rótulos podem ficar cortados.
- Não conferido em Firefox, Linux ou macOS.

</details>

Exemplos de ficha: [modelo](docs/planos/_modelo-ficha.md) e [exemplo preenchido](docs/exemplos/ficha-exemplo-porte-p.md).

## Autor e licença

Guilherme Augusto Scaglia. Licença [MIT](LICENSE).
