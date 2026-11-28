from sqs_client import DLQ_NAME, QUEUE_NAME, criar_cliente, obter_url_fila


def main():
    cliente = criar_cliente()
    for nome in (QUEUE_NAME, DLQ_NAME):
        url = obter_url_fila(cliente, nome)
        cliente.purge_queue(QueueUrl=url)
        print(f"Fila {nome} purgada.")


if __name__ == "__main__":
    main()
