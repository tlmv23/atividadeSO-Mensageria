import argparse
import json
import os
import time
from datetime import datetime

from sqs_client import QUEUE_NAME, criar_cliente, obter_url_fila


def horario():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def processar(pedido):
    if not isinstance(pedido, dict) or not pedido.get("requisicaoId"):
        raise ValueError("mensagem sem requisicaoId")
    if not isinstance(pedido["requisicaoId"], str):
        raise ValueError("requisicaoId deve ser texto")

    print(
        f"{horario()} PID={os.getpid()} guia G-{pedido['requisicaoId']} "
        f"hospital={pedido.get('hospital', 'nao informado')}",
        flush=True,
    )


def processar_mensagem(cliente, url, mensagem):
    atributos = mensagem.get("Attributes", {})
    tentativas = atributos.get("ApproximateReceiveCount", "?")
    try:
        pedido = json.loads(mensagem["Body"])
        processar(pedido)
    except (json.JSONDecodeError, KeyError, ValueError) as erro:
        print(
            f"{horario()} FALHA; mensagem mantida na fila; "
            f"tentativa={tentativas}; erro={erro}",
            flush=True,
        )
        return False

    cliente.delete_message(QueueUrl=url, ReceiptHandle=mensagem["ReceiptHandle"])
    print(
        f"{horario()} ACK; ReceiptHandle confirmado; tentativa={tentativas}",
        flush=True,
    )
    return True


def consumir(cliente, url, duracao_segundos=0, espera_segundos=10):
    encerra_em = time.monotonic() + duracao_segundos if duracao_segundos else None
    print(
        f"{horario()} Consumidor iniciado; PID={os.getpid()}; "
        f"duracao={'infinita' if not duracao_segundos else f'{duracao_segundos}s'}",
        flush=True,
    )

    while encerra_em is None or time.monotonic() < encerra_em:
        espera = espera_segundos
        if encerra_em is not None:
            restante = encerra_em - time.monotonic()
            if restante <= 0:
                break
            espera = min(espera, max(1, int(restante)))

        resposta = cliente.receive_message(
            QueueUrl=url,
            MaxNumberOfMessages=1,
            WaitTimeSeconds=espera,
            MessageSystemAttributeNames=["ApproximateReceiveCount"],
        )
        for mensagem in resposta.get("Messages", []):
            processar_mensagem(cliente, url, mensagem)

    print(f"{horario()} Consumidor encerrado; PID={os.getpid()}", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Consome pedidos da fila SQS.")
    parser.add_argument(
        "--duration-seconds",
        type=int,
        default=0,
        help="tempo de execução; 0 mantém o consumidor ativo",
    )
    parser.add_argument(
        "--wait-seconds",
        type=int,
        default=10,
        help="long polling entre 0 e 20 segundos (padrão: 10)",
    )
    args = parser.parse_args()
    if args.duration_seconds < 0:
        parser.error("--duration-seconds não pode ser negativo")
    if not 0 <= args.wait_seconds <= 20:
        parser.error("--wait-seconds deve estar entre 0 e 20")

    cliente = criar_cliente()
    url = obter_url_fila(cliente, QUEUE_NAME)
    consumir(cliente, url, args.duration_seconds, args.wait_seconds)


if __name__ == "__main__":
    main()
