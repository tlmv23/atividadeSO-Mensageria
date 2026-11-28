import argparse
import json

from sqs_client import QUEUE_NAME, criar_cliente, obter_url_fila


def criar_pedidos(quantidade=20):
    pedidos = [
        {"requisicaoId": f"R-{numero:03d}", "hospital": "H-Recife"}
        for numero in range(1, quantidade + 1)
    ]
    pedidos.append({"hospital": "H-Recife"})
    return pedidos


def publicar_pedidos(cliente, url, quantidade=20):
    pedidos = criar_pedidos(quantidade)
    for pedido in pedidos:
        resposta = cliente.send_message(
            QueueUrl=url,
            MessageBody=json.dumps(pedido, ensure_ascii=False),
        )
        tipo = pedido.get("requisicaoId", "invalida")
        print(f"Enviada {tipo}; MessageId={resposta['MessageId']}", flush=True)
    print(f"Total: {len(pedidos)} mensagens ({quantidade} validas e 1 invalida).")


def main():
    parser = argparse.ArgumentParser(description="Publica pedidos de guias na fila SQS.")
    parser.add_argument(
        "--quantidade",
        type=int,
        default=20,
        help="quantidade de pedidos válidos (padrão: 20)",
    )
    args = parser.parse_args()
    if args.quantidade < 1:
        parser.error("--quantidade deve ser maior que zero")

    cliente = criar_cliente()
    url = obter_url_fila(cliente, QUEUE_NAME)
    publicar_pedidos(cliente, url, args.quantidade)


if __name__ == "__main__":
    main()
