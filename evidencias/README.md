# Evidências da execução

Os arquivos de saída são gerados por `.\evidencias\registrar-demo.ps1` somente após a execução real no Docker. Não substitua esses arquivos por saídas simuladas.

Guarde nesta pasta:

- `fila-inicial.txt` e `fila-final.txt`: configuração e contagens das filas antes/depois.
- `produtor.txt`: confirmação do envio das 21 mensagens.
- `consumidores.txt` e os arquivos `consumidor-1.txt`/`consumidor-2.txt`: saídas dos processos, com PIDs, guias, ACKs e tentativas do pedido inválido.

Para a entrega, acrescente capturas de tela próprias mostrando o Docker/ElasticMQ ativo e os dois terminais de consumidores. Grave também o vídeo de até 3 minutos conforme o roteiro no README principal.
