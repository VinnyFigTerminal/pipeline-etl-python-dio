# Pipeline ETL em Python · Santander Dev Week

Como gerar uma campanha personalizada se a API de clientes estiver indisponível? Este projeto implementa a alternativa com CSV completo do [desafio original](https://github.com/falvojr/santander-dev-week-2023/blob/master/SantanderDevWeek2023.ipynb). O arquivo de entrada substitui a consulta ao banco e o CSV de saída permite revisar a campanha antes de qualquer envio.

**[Ver os cinco usuários fictícios](usuarios.csv) · [Conferir o resultado local](exemplo.csv) · [Ler o código](pipeline.py)**

## Executar em um minuto

Com Python 3.10 ou superior, abra o terminal na pasta do projeto e rode:

```bash
python pipeline.py
```

O modo padrão funciona offline com a biblioteca padrão. Ele cria `mensagens.csv` e preserva arquivos já existentes. Para repetir, escolha outro destino com `python pipeline.py --entrada usuarios.csv --saida campanha2.csv`.

## Como os dados mudam

| Etapa | O que acontece |
| --- | --- |
| Extração | Lê o CSV em UTF-8, valida o cabeçalho, rejeita campos vazios e impede contas duplicadas. |
| Transformação | Seleciona o texto por tema ou solicita uma mensagem à IA. Acrescenta o primeiro nome localmente. |
| Carregamento | Grava conta fictícia, tema, origem e mensagem em outro CSV. O cartão e o sobrenome ficam fora da saída. |

O arquivo usa vírgulas como separadores. A conta segue o padrão DEMO-001 e o cartão usa quatro asteriscos, espaço e quatro dígitos. A coluna adicional Tema aceita `metas`, `extrato` e `cartão`.

**Exemplo de entrada**

```csv
Nome,Conta,Cartão,Tema
Ana Lima,DEMO-001,**** 0101,metas
```

**Mensagem gerada no modo local**

> Olá, Ana! Que tal escolher uma meta para o próximo mês? Abra o app e registre seu objetivo.

## Geração opcional com IA

Instale o SDK no mesmo ambiente Python e configure a variável de ambiente `OPENAI_API_KEY` fora do repositório. Consulte o [guia da OpenAI](https://developers.openai.com/api/docs/quickstart). O uso da API pode gerar custos.

```bash
python -m pip install -r requirements.txt
python pipeline.py --ia --saida campanha_ia.csv
```

A integração usa a Responses API com `gpt-4.1-mini` por padrão. A variável `OPENAI_MODEL` permite escolher outro modelo compatível. Cada tema distinto gera uma solicitação por execução. Com os cinco registros de exemplo, são três solicitações. O pedido contém instruções fixas e o tema validado. Os dados dos usuários permanecem no computador.

Se a API falhar, o programa interrompe a execução antes de gravar o CSV. Para trabalhar offline, execute novamente sem `--ia`. A coluna Origem distingue os modelos de texto locais das respostas da OpenAI.

## Verificação e limites

Execute `python -m unittest -v`. Os [testes](test_pipeline.py) cobrem a leitura e gravação, acentuação, entradas inválidas, preservação do destino, reutilização por tema e resposta vazia. O cliente de IA é simulado nos testes e não consome créditos.

Use apenas dados fictícios. Este exercício termina com a gravação do arquivo. Não envia mensagens aos clientes nem altera a API do Santander.
