import os

import boto3


QUEUE_NAME = "guias"
DLQ_NAME = "guias-dlq"
DEFAULT_ENDPOINT_URL = "http://localhost:9324"


def criar_cliente():
    region = os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION") or "us-east-1"
    endpoint_url = os.getenv("SQS_ENDPOINT_URL", DEFAULT_ENDPOINT_URL).strip()
    options = {"region_name": region}

    if endpoint_url:
        options["endpoint_url"] = endpoint_url
        options["aws_access_key_id"] = os.getenv("AWS_ACCESS_KEY_ID", "x")
        options["aws_secret_access_key"] = os.getenv("AWS_SECRET_ACCESS_KEY", "x")

    return boto3.client("sqs", **options)


def obter_url_fila(cliente, nome=QUEUE_NAME):
    return cliente.get_queue_url(QueueName=nome)["QueueUrl"]
