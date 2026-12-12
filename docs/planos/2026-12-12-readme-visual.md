# README visual

1. Esquema: README curto, com cartões dos agentes e fluxo em SVG animado; detalhes recolhidos.
2. Critério: imagens sem texto cortado, links válidos, testes OK.
3. Riscos: informação divergente do código (conferida nos arquivos dos agentes); SVG ilegível no celular (há alt e tabela recolhida).
4. Testes: `python -m unittest discover -s painel` e `-s ferramentas`; conferência dos SVGs no navegador.
5. Porte P, menos de 50 mil tokens, sem chamada de agente (estimativa).
6. Feito pelo orquestrador: documentação em poucos arquivos; chamar o front custaria releitura.
7. Registro final: feito pelo orquestrador, sem subagentes; SVGs conferidos no Edge; 29 e 37 testes OK.
