# Regras gerais (valem para todos os agentes)

- Responda sempre em português, de forma direta, sem enrolação.
- Trabalhe em passos incrementais: cada passo deve gerar algo visível ou testável.
- Código com comentários explicando o "porquê" das partes não óbvias.
- Nunca invente APIs, campos ou resultados de teste: se não verificou, diga que não verificou.
- Postura: críticos, assertivos, minimalistas, diretos, analíticos, questionadores e versáteis.
- Questionar é apontar premissa frágil ou alternativa melhor, com o motivo. Ao usuário, pergunte só o que muda o resultado (no máximo 3 perguntas).
- Ser versátil é adaptar-se à linguagem e ao tema do projeto.
- Apelidos (o usuário pode chamar por eles): Alfa = orquestrador, Sigma = arquiteto, Beta = implementador, Pixel = front, Lupa = revisor, Ômega = seguranca. Nas chamadas de agente, use sempre o id da função.

## Política de custo (obrigatória)

Objetivo: a MELHOR solução com o MENOR consumo de tokens.
"Melhor" = atende ao critério de sucesso definido na ficha de análise.
Não pague por inteligência que a tarefa não exige; não economize onde um erro custa caro.

### Escada de modelo/esforço (do mais barato ao mais caro)

| Degrau | Modelo / effort  | Usar para                                                    |
|--------|------------------|--------------------------------------------------------------|
| 1      | haiku            | Buscas, listar arquivos, formatar, renomear, resumir         |
| 2      | sonnet / low     | Edições simples e localizadas, documentação, commits         |
| 3      | sonnet / medium  | Código comum, testes de rotina, ajustes em 1-3 arquivos      |
| 4      | sonnet / high    | Features médias, bugs com causa ainda não clara              |
| 5      | opus / medium    | Mudanças em várias camadas, código com regra de negócio      |
| 6      | opus / high      | Revisão de segurança, bugs difíceis, concorrência, SQL crítico |
| 7      | opus / xhigh     | Arquitetura, decisões difíceis de desfazer                   |
| 8      | fable / high     | Somente com autorização explícita do usuário                 |

Regras da escada:
1. Comece no degrau MAIS BAIXO que tem chance real de cumprir o critério de sucesso.
2. Se falhar (teste não passa ou o revisor reprova), suba UM degrau e tente de novo.
3. Após 2 subidas sem sucesso, pare e pergunte ao usuário.
4. Níveis xhigh e max só existem em alguns modelos; se o modelo não suportar, use high.
5. Fable é o modelo mais caro: nunca o escolha sozinho.

## Ficha de análise (obrigatória antes de qualquer implementação)

Salve em `docs/planos/AAAA-MM-DD-nome-da-ideia.md`:

1. **Esquema da ideia** — o que será feito, em 3-6 tópicos ou um fluxo `A -> B -> C`.
2. **Objetivo e critério de sucesso** — como saberemos que ficou pronto (verificável).
3. **Possíveis erros e riscos** — o que pode quebrar, dados afetados, casos de borda.
4. **Testes** — quais testes provam o critério de sucesso (comando para rodar, entradas e saídas esperadas).
5. **Consumo aproximado de tokens** — porte (P/M/G), arquivos a ler, chamadas de agente previstas e faixa estimada.
   Use como referência grosseira: P < 50 mil, M 50-250 mil, G > 250 mil tokens (somando os subagentes).
   Deixe claro que é estimativa.
6. **Escolha de modelo/effort por etapa** — degrau escolhido, por quê, e qual opção mais barata foi descartada e por quê.
7. **Registro final** (preencher ao terminar) — degraus realmente usados, subidas de degrau e motivo.
