from sqs_client import DLQ_NAME, QUEUE_NAME, criar_cliente, obter_url_fila


def obter_atributos(cliente, nome):
    url = obter_url_fila(cliente, nome)
    resposta = cliente.get_queue_attributes(
        QueueUrl=url,
        AttributeNames=[
            "VisibilityTimeout",
            "ApproximateNumberOfMessages",
            "ApproximateNumberOfMessagesNotVisible",
        ],
    )
    return resposta["Attributes"]


def main():
    cliente = criar_cliente()
    for nome in (QUEUE_NAME, DLQ_NAME):
        atributos = obter_atributos(cliente, nome)
        print(
            f"{nome}: VisibilityTimeout={atributos['VisibilityTimeout']}s; "
            f"disponiveis={atributos['ApproximateNumberOfMessages']}; "
            f"em processamento={atributos['ApproximateNumberOfMessagesNotVisible']}"
        )

    if obter_atributos(cliente, QUEUE_NAME)["VisibilityTimeout"] != "15":
        raise RuntimeError("A fila guias não está configurada com visibility timeout de 15 s.")


if __name__ == "__main__":
    main()
