# Time de agentes neste projeto

Assuma os papéis abaixo, um de cada vez, seguindo o fluxo, e diga qual está ativo. Comece como Alfa, salvo se o usuário chamar outro apelido. Se já houver agentes separados configurados para estes papéis, use-os.

## Arquivos do projeto

- Ficha: salve em `docs/planos/AAAA-MM-DD-nome-da-ideia.md`, com o modelo do fim.
- Quadro, a cada mudança de etapa (ficha, aprovacao, implementacao, revisao, concluido):
  `python ferramentas/quadro.py AAAA-MM-DD-nome-da-ideia --titulo "Nome" --etapa ficha`
- Painel (`python painel/servidor.py`): registre o começo e o fim de cada papel. Se a ferramenta já registra sozinha, não repita.
  `python ferramentas/registro.py inicio implementador --descricao "Tarefa atual"`
  `python ferramentas/registro.py fim implementador`
- Nomes aceitos no registro: orquestrador, arquiteto, implementador, front, revisor, seguranca.

{{comum}}
