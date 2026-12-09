# Ficha de análise — base completa (instalador, quadro e editor)

Data: 2026-12-09 · Porte: M · Status: aprovada

## 1. Esquema da ideia
- `ferramentas/quadro.py`: cria ou atualiza um cartão em `docs/planos/board.json` pela linha de comando, com validação e escrita atômica. O `orquestrador.md` passa a chamá-lo.
- `painel/editor.html` (rota `/editor` em `painel/servidor.py`): formulário que gera o texto do `.md` de um agente e de um `settings.json` para copiar. Não grava nada.
- `ferramentas/instalar.py <destino> [--simular]`: copia o time para outro projeto sem sobrescrever nem apagar nada; rodar de novo não duplica.
- Só Python 3.11 (biblioteca padrão), HTML/JS puro e `unittest`.
- Fluxo: quadro.py (base de escrita atômica) -> editor.html + rota -> instalar.py (copia tudo, inclusive editor e quadro).

### Opções
| Opção | Prós | Contras | Custo aprox. (implementação + revisão) |
|-------|------|---------|----------------------------------------|
| **A (recomendada)**: 2 scripts independentes + página estática; `instalar.py` importa `gravar_atomico` de `quadro.py` | Segue os nomes pedidos; cada peça testável sozinha; sem código duplicado de escrita | `instalar.py` depende de `quadro.py` (mesma pasta, sempre copiados juntos) | 100-150 mil |
| B: um só `ferramentas/base.py` com subcomandos `instalar` e `quadro` | Um arquivo a menos | Foge dos nomes pedidos; diffs e testes misturados; revisão mais cara | 110-160 mil |
| C: editor gera o texto no servidor (rota POST) e instalador guiado por manifesto JSON | Lógica do editor testável em Python | Mais superfície no servidor (entrada do navegador), mais um arquivo de dados para manter | 140-190 mil |

Recomendação: **A**, a de menor custo que cumpre o critério.

### Decisões tomadas (suposições declaradas)
1. O instalador também copia `ferramentas/quadro.py`. Motivo: o `orquestrador.md` instalado passa a chamar esse script; sem ele, o time instalado fica quebrado. Fora isso, o conjunto é o pedido.
2. De `painel/` o instalador copia só `servidor.py`, `index.html` e `editor.html` (sem `test_*.py` e `__pycache__/`). Não copia `board.json`, `log.jsonl`, fichas, `settings.local.json`, `launch.json` nem `README.md`.
3. O editor oferece os modelos `haiku`, `sonnet`, `opus` e `inherit`. O `fable` fica de fora porque a regra 5 da escada exige autorização explícita.

## 2. Objetivo e critério de sucesso
- Objetivo: instalar o time em qualquer projeto com um comando, atualizar o quadro sem editar JSON à mão e criar agentes novos sem errar o formato.
- Pronto quando (verificável):
  1. `python -m unittest discover -s ferramentas` e `python -m unittest discover -s painel` passam.
  2. Instalar duas vezes no mesmo destino deixa os arquivos byte a byte iguais aos da primeira vez, e nenhum arquivo do usuário perde conteúdo.
  3. `--simular` não cria nem altera nenhum arquivo no destino e lista as ações previstas.
  4. Entrada inválida no `quadro.py` sai com erro e deixa o `board.json` intacto.
  5. `GET /editor` responde 200; no navegador, xhigh/max só ficam disponíveis com `opus`; nenhuma requisição além do carregamento da página.

## 3. Possíveis erros e riscos
| Risco | Impacto | Como evitar |
|-------|---------|-------------|
| `CLAUDE.md` do destino recebe o bloco de novo a cada execução | Instruções duplicadas, gasto de tokens em toda sessão | Bloco sempre entre marcadores (`<!-- base-agentes:inicio -->` / `<!-- base-agentes:fim -->`), **inclusive quando o arquivo é criado**; marcador presente = pular |
| `CLAUDE.md` do destino em UTF-16 (o `>` do Windows PowerShell 5 grava assim) | Bloco anexado corrompe o arquivo | Ler com `utf-8-sig` estrito; `UnicodeDecodeError` -> avisar e pular |
| Quebra de linha misturada (LF do usuário + CRLF anexado) | Diff ruidoso no projeto do usuário | Detectar `\r\n` no arquivo existente e anexar usando o mesmo padrão (`newline=""`) |
| `settings.json` do destino com JSON inválido ou `hooks` que não é objeto | Mescla perde dados do usuário | Não tocar no arquivo; avisar |
| Mescla de `settings.json` duplica grupos de hooks | `registrar.py` roda 2x por evento; `log.jsonl` duplicado | Grupo é equivalente se tem o mesmo `matcher` e um hook com o mesmo `command` + `args`; equivalente = não acrescentar |
| Chave do usuário trocada (`agent`, `effortLevel`, `model`, `$schema`) | Projeto do usuário muda de comportamento | Só acrescentar chaves ausentes; valor diferente = manter o do usuário e avisar (ex.: "agent já é X; orquestrador não será o padrão") |
| `.claude/hooks/registrar.py` do destino existe e é diferente | Hooks mesclados executariam o script do usuário | Se esse arquivo for conflito, não acrescentar os hooks e avisar |
| `.claude/agents/orquestrador.md` do destino é diferente | `"agent": "orquestrador"` aponta para outro agente | Avisar no resumo final |
| Destino inexistente, arquivo em vez de pasta, ou igual à origem | Cópia sobre si mesmo / erro sem explicação | `Path.resolve()`; sair com código 2 e mensagem clara |
| `os.replace` falha no Windows com `PermissionError` se `painel/servidor.py` (`ler_dados`) ou antivírus estiver lendo o `board.json` | Cartão não atualizado | `gravar_atomico`: temporário na mesma pasta + `os.replace`, até 3 tentativas com pausa curta; falhou = apagar o temporário e sair com 1 |
| `board.json` corrompido ou sem a chave `cartoes` | `quadro.py` apagaria o histórico | Sair com 1 sem escrever (o painel já trata esse caso como lista vazia) |
| `board.json` com BOM | Falha de leitura | Ler com `utf-8-sig`, como `ler_dados` faz |
| Valores inválidos no cartão (etapa fora de `ficha/aprovacao/implementacao/revisao/concluido`, porte fora de P/M/G, degrau fora de 1-8, tokens/subidas negativos) | Painel mostra coluna errada ou soma errada em `index.html` | `argparse` com `choices`/tipos próprios; `--tokens-reais null` aceito |
| Cartão novo sem título | Cartão vazio no painel | Exigir `--titulo` na criação |
| `id` fora do padrão da ficha | Cartão sem ficha correspondente | Regex `^\d{4}-\d{2}-\d{2}-[a-z0-9]+(-[a-z0-9]+)*$` |
| Descrição com `: `, `#` ou aspas no frontmatter gerado pelo editor | YAML inválido; agente não carrega | Texto em uma linha; se não for seguro como escalar simples, emitir `JSON.stringify(texto)` (string JSON é escalar YAML válido) |
| Nome com `:` ou começando com `-` | Agente ignorado pelo Claude Code (doc oficial de subagentes) | Validar `^[a-z0-9][a-z0-9-]*$`; inválido = sem saída e mensagem |
| `effortLevel: "max"` no `settings.json` | Valor rejeitado: a referência oficial lista só `low`, `medium`, `high`, `xhigh` | Editor omite `effortLevel` quando o esforço é `max` e mostra a nota; no frontmatter `max` é aceito |
| Saída no editor montada com `innerHTML` | XSS a partir do texto digitado | Usar só `.value`/`textContent`, como `painel/index.html` |
| Saída com acentos em console redirecionado (cp1252) | `UnicodeEncodeError` em caminhos exóticos | `sys.stdout.reconfigure(errors="replace")` nos dois scripts |
| Agente criado no editor não aparece no painel | Confusão do usuário | Fora do escopo: `AGENTES` é fixo em `painel/index.html`; registrar como pendência |

## 4. Testes
| Teste | Como rodar | Resultado esperado |
|-------|-----------|--------------------|
| `ferramentas/test_quadro.py`: cria cartão em `board.json` inexistente | `python -m unittest discover -s ferramentas` | Arquivo com `{"cartoes": [...]}`, 10 campos; `etapa` padrão `ficha`, `subidas` 0, demais `null` |
| Atualiza só os campos passados | idem | Outros campos e outros cartões iguais |
| Etapa inválida, degrau 9, tokens negativos, criação sem `--titulo`, `id` fora do padrão | idem | Código de saída != 0; bytes do `board.json` iguais aos de antes |
| `board.json` corrompido | idem | Saída 1; arquivo intacto |
| `--tokens-reais null` e texto com acento; arquivo de entrada com BOM | idem | `null` gravado; acento preservado (`ensure_ascii=False`) |
| `ferramentas/test_instalar.py`: destino vazio | idem | Todos os itens criados; `CLAUDE.md` com 1 par de marcadores; `settings.json` igual ao da origem |
| Duas execuções seguidas | idem | Retrato (caminho -> bytes) do destino igual após a 1ª e a 2ª |
| `CLAUDE.md` existente `# Meu projeto` | idem | Começa com o texto do usuário; marcador aparece 1 vez após 2 execuções |
| `settings.json` com `model`, `agent: "outro"` e um grupo `PreToolUse` do usuário | idem | `model` e `agent` mantidos; grupo do usuário primeiro, o nosso depois; 2ª execução sem mudança |
| `settings.json` inválido; `CLAUDE.md` em UTF-16 | idem | Arquivos intactos; aviso na saída |
| `revisor.md` e `registrar.py` diferentes no destino | idem | Intactos; hooks não acrescentados; avisos |
| `--simular` | idem | Retrato do destino idêntico antes e depois; saída lista as ações |
| Destino inexistente e destino = origem | idem | Saída 2 |
| `painel/test_painel.py`: `GET /editor` e rota desconhecida | `python -m unittest discover -s painel` | 200 com `text/html` e o id do formulário; 404 (servidor na porta 0 em thread) |
| Editor, verificação manual no navegador (config `painel` de `.claude/launch.json`) | abrir `http://127.0.0.1:8765/editor` | Com `sonnet`, xhigh/max desabilitados e seleção volta para `high`; nome `a:b` dá erro; descrição com `: ` sai entre aspas; `max` omite `effortLevel`; aba Rede só mostra o carregamento |

Limitação declarada: a lógica JS do editor não tem teste automatizado (sem Node no escopo); fica coberta pela verificação manual acima.

## 5. Consumo aproximado de tokens (estimativa)
- Arquivos a ler: esta ficha, `painel/servidor.py`, `painel/index.html`, `painel/test_painel.py`, `.claude/settings.json`, `.claude/agents/orquestrador.md`, `docs/planos/board.json`.
- Chamadas de agente previstas: implementador 2x (passos 1-3 juntos; passo 4 separado, em degrau mais alto) e revisor 1x.
- Faixa estimada: **M, 100-150 mil** (sem contar esta ficha). É estimativa; a ficha P anterior estimou < 30 mil e gastou 41 mil, então o risco é estourar para cima.

## 6. Modelo/effort por etapa

### Passos de implementação
1. **`ferramentas/quadro.py` + `ferramentas/test_quadro.py`**. Funções `gravar_atomico(caminho, texto)` e `atualizar(caminho, id, campos)`; CLI `python ferramentas/quadro.py <id> [--titulo] [--etapa] [--porte] [--degrau] [--criterio] [--risco] [--tokens-estimados] [--tokens-reais] [--subidas] [--arquivo]`; `--arquivo` padrão `<raiz do script>/../docs/planos/board.json`. Testável: testes do quadro passam.
2. **`orquestrador.md`, seção QUADRO**: trocar "atualize o cartão" por exemplos do comando (criação na etapa `ficha`; mudança de etapa; `--tokens-reais` no fechamento). Testável: rodar o exemplo da seção em uma cópia temporária do `board.json` e conferir o resultado.
3. **`painel/editor.html` + rota `/editor` em `painel/servidor.py` + teste da rota**. Campos: name, description, tools (caixas: Read, Grep, Glob, Edit, Write, Bash, WebSearch, WebFetch, Agent; nenhuma = herda todas), model, effort, color (8 cores da doc oficial), corpo. Saídas em `<textarea readonly>` com botão Copiar. O `settings.json` gerado segue a estrutura do `.claude/settings.json` atual (`agent`, `effortLevel`, hooks do `registrar.py` opcionais por caixa). Link opcional para `/editor` no `index.html`. Testável: `test_painel.py` + checklist manual.
4. **`ferramentas/instalar.py` + `ferramentas/test_instalar.py`**. Função `instalar(origem, destino, simular) -> list[ação]` e `main(argv)`; códigos de saída 0 (concluído, com ou sem conflitos) e 2 (destino inválido); resumo final com conflitos e dica para pôr `docs/planos/log.jsonl` no `.gitignore` do destino. Testável: testes do instalador passam.

| Etapa | Agente | Degrau (modelo/effort) | Por quê | Opção mais barata descartada e motivo |
|-------|--------|------------------------|---------|----------------------------------------|
| Passos 1-3 (1 chamada) | implementador | 3 (sonnet/medium) | Código comum, regras já especificadas aqui, testes claros | 2 (sonnet/low): há validação, escrita atômica e escape de YAML |
| Passo 4 | implementador | 4 (sonnet/high) | Mescla com idempotência em arquivos do usuário: erro aqui apaga ou duplica dados de outro projeto | 3 (sonnet/medium): muitos casos de borda combinados (marcadores, CRLF, UTF-16, equivalência de hooks) |
| Revisão | revisor | 6 (opus/high) | Regra para porte M; o instalador escreve fora do repositório | 4 (sonnet/high): a revisão é a última barreira antes de mexer em projetos reais |

Opus/medium (5) descartado para o passo 4: o comportamento já está decidido nesta ficha e o código fica em uma camada só.

Fora do escopo (pendências): atualizar o `README.md`; mostrar no painel agentes criados pelo editor; desinstalador.

Fontes oficiais consultadas (dúvida real sobre valores aceitos):
- Referência de configurações, chave `effortLevel` (aceita `low`, `medium`, `high`, `xhigh`): https://code.claude.com/docs/en/settings-reference
- Subagentes, campos do frontmatter (`effort` com `max`, cores, regras do `name`): https://code.claude.com/docs/en/sub-agents

## 7. Registro final
- Degraus realmente usados: arquiteto opus/high, implementador sonnet/high (os 4 passos em uma chamada), revisor opus/high.
- Subidas de degrau e motivo: nenhuma; aprovado na primeira revisão.
- Observações sobre a estimativa de tokens (acertou / errou para mais / para menos): errou para menos. 191.305 nos três subagentes (62.484 + 79.196 + 49.625), sem contar o orquestrador; previsto de 100 a 150 mil.
