# Mensageria de guias do Rota Vital

Atividade individual 2 — Fundamentos/Infraestrutura de Software, Unidade II. A solução usa **ElasticMQ local**, compatível com a API do Amazon SQS. Não requer conta AWS, cartão ou AWS CLI.

## O que foi implementado

- Fila Standard `guias`, configurada com visibility timeout de **15 segundos**.
- Fila de mensagens mortas `guias-dlq`: depois de **3 recebimentos** sem confirmação, a mensagem inválida é encaminhada para a DLQ.
- Produtor que envia **20 pedidos válidos** e **1 inválido** (sem `requisicaoId`).
- Consumidor que valida/processa a guia antes de chamar `DeleteMessage`. Mensagens inválidas ou JSON malformado não são apagados.
- É possível iniciar duas instâncias do consumidor; cada uma informa seu PID. O processamento concorrente divide os pedidos, sem garantia de divisão equilibrada ou ordem.

## Requisitos

- Docker Desktop instalado e **em execução** (Linux containers).
- Python 3.12 ou mais recente.
- PowerShell no Windows.

## Como executar no Windows

Abra um terminal PowerShell na pasta do projeto:

```powershell
python -m pip install -r requirements.txt
docker compose up -d
python .\verificar_fila.py
```

A saída de `verificar_fila.py` deve mostrar `guias: VisibilityTimeout=15s` e a fila `guias-dlq`. O ElasticMQ cria as duas filas a partir de `elasticmq.conf`.

Para reproduzir com dois consumidores:

1. Em um terminal, limpe as mensagens de uma execução anterior: `python .\limpar_filas.py`. Não execute enquanto consumidores estiverem ativos; o SQS limita purgas sucessivas a uma por minuto.
2. Em dois terminais separados, execute `python .\consumidor.py`. Anote os PIDs que aparecem.
3. Em outro terminal, execute `python .\produtor.py`. São publicados 21 pedidos.
4. Observe nos dois terminais as guias `G-R-001` a `G-R-020`, as linhas `ACK` e a mensagem inválida retornando com `tentativa=1`, `tentativa=2` e `tentativa=3`. Cada tentativa seguinte só fica disponível depois do timeout de 15 s; atingido o limite configurado, ela aparece na DLQ. Interrompa os consumidores com `Ctrl+C`.
5. Execute `python .\verificar_fila.py`: a contagem da fila `guias-dlq` deve ser 1. Os números de mensagens por consumidor podem variar em cada execução.

Para uma execução automatizada que grava os resultados em `evidencias/`, use:

```powershell
.\evidencias\registrar-demo.ps1
```

O script sobe o ElasticMQ, registra as filas, inicia dois consumidores por 75 segundos, publica os pedidos e salva as saídas. Depois, acrescente capturas de tela reais dos terminais e da execução do Docker à pasta `evidencias/`; não publique evidências simuladas. Para desligar o ElasticMQ ao terminar: `docker compose down`.

## AWS SQS (alternativa)

Os scripts também aceitam uma fila SQS real. Configure as credenciais com o mecanismo padrão da AWS (por exemplo, `aws configure`); **nunca** grave chaves no código ou no repositório. Defina `SQS_ENDPOINT_URL` como vazio e `AWS_DEFAULT_REGION` para a região da fila:

```powershell
$env:SQS_ENDPOINT_URL = ""
$env:AWS_DEFAULT_REGION = "us-east-1"
python .\produtor.py
```

No SQS da AWS, crie previamente as filas e configure a redrive policy da `guias` para `guias-dlq`, com `maxReceiveCount=3` e visibility timeout de 15 segundos. Mantenha `SQS_ENDPOINT_URL` vazio também ao iniciar cada consumidor. O caminho recomendado e documentado para esta entrega, contudo, é o ElasticMQ.

## Testes locais do código

```powershell
python -m unittest discover -s tests -v
```

Os testes verificam o lote produzido, a validação, que mensagens inválidas não são confirmadas e que uma mensagem válida é apagada somente após o processamento. A reentrega e a DLQ devem ser verificadas executando a demonstração no ElasticMQ.

## Respostas às perguntas

1. **Por que apagar só depois de processar?** Ao receber uma mensagem, ela fica invisível por um período, mas continua armazenada. Só o `DeleteMessage` com o recibo daquela entrega confirma que o trabalho terminou. Se apagássemos antes e o processo falhasse no meio, a mensagem já teria sumido e o pedido poderia ficar sem guia.
2. **O que aconteceu com dois consumidores e com a ordem?** Na execução registrada, o PID 14968 processou os 10 pedidos ímpares (R-001, R-003, ..., R-019) e o PID 25604 os 10 pares (R-002, R-004, ..., R-020). Em cada terminal os IDs ficaram em ordem crescente; como os consumidores trabalharam em paralelo, isso não prova uma ordem global. O SQS documenta que filas Standard entregam pelo menos uma vez e podem reordenar mensagens; em outra execução a divisão pode mudar.
3. **O que significa “pelo menos uma vez” e como tornar idempotente?** Uma mensagem pode reaparecer, por exemplo, se o consumidor concluir o trabalho e falhar antes do ACK, ou se houver uma entrega duplicada. O processamento precisa tolerar repetição. Eu usaria `requisicaoId` como chave idempotente e gravaria a conclusão em uma tabela com restrição única, na mesma transação da emissão/registro da guia; uma repetição encontraria a chave já concluída e não criaria uma segunda guia.
4. **O que é o visibility timeout e para que serve DLQ?** Quando um consumidor recebe a mensagem, ela fica invisível por 15 segundos para dar tempo ao processamento. Como a inválida não é apagada, volta a ficar disponível depois desse prazo e o contador de recebimentos aumenta. A DLQ separa mensagens que falharam repetidamente, permitindo investigar sem que elas travem o fluxo normal; aqui o limite é três recebimentos.
5. **Chamada síncrona ou fila assíncrona no Rota Vital?** Na chamada síncrona, o hospital espera a emissão da guia e recebe o resultado na mesma interação; é simples de acompanhar, mas fica dependente da disponibilidade e do tempo de resposta do serviço. Com fila, o hospital publica o pedido e pode continuar mesmo que o serviço de guias esteja temporariamente indisponível; a fila absorve picos e permite repetir falhas. Em contrapartida, a confirmação é posterior, há mais componentes para monitorar e o consumidor precisa lidar com duplicidade e possíveis atrasos.

> **Antes de entregar:** confira se a divisão do item 2 corresponde aos seus próprios logs e escreva as respostas com suas palavras, conforme solicitado na atividade. Não declare resultados que não tenha observado.

## Roteiro do vídeo (até 3 minutos)

1. (0:00–0:25) Mostre `docker compose ps` e `python .\verificar_fila.py`, destacando o timeout de 15 s.
2. (0:25–0:45) Mostre o produtor enviando as 21 mensagens.
3. (0:45–1:45) Mostre os dois terminais, seus PIDs e guias divididas entre eles; destaque que cada `ACK` vem após o processamento.
4. (1:45–2:30) Mostre a mensagem inválida sem `requisicaoId`, o contador subindo após o timeout e a DLQ com uma mensagem.
5. (2:30–3:00) Resuma que Standard não garante ordem e que a confirmação só ocorre depois do processamento.

## Uso de IA

Usei o assistente de IA **Copilot SDK no VS Code** para estruturar os scripts, testes e documentação e revisar a explicação dos conceitos. Os testes automatizados verificam a ordem processamento/ACK e o tratamento da mensagem inválida. A execução integrada do ElasticMQ precisa ser feita localmente com o Docker Desktop em execução; valide as evidências e ajuste a descrição da divisão dos pedidos após observar seus próprios resultados.

## Referências

- [ElasticMQ — compatibilidade e configuração de filas](https://github.com/softwaremill/elasticmq)
- [Amazon SQS — filas Standard](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues.html)
- [Amazon SQS — visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html)
- [Amazon SQS — filas de mensagens mortas](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html)
