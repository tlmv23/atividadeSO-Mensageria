import json
import unittest
from unittest.mock import patch

from consumidor import processar_mensagem
from produtor import criar_pedidos, publicar_pedidos


class ClienteFalso:
    def __init__(self):
        self.chamadas = []

    def send_message(self, **kwargs):
        self.chamadas.append(("send", kwargs))
        return {"MessageId": f"msg-{len(self.chamadas)}"}

    def delete_message(self, **kwargs):
        self.chamadas.append(("delete", kwargs))


class TestProdutor(unittest.TestCase):
    def test_publica_vinte_pedidos_validos_e_um_invalido(self):
        cliente = ClienteFalso()
        pedidos = criar_pedidos()

        with patch("builtins.print"):
            publicar_pedidos(cliente, "fila-teste")

        self.assertEqual(len(pedidos), 21)
        self.assertEqual(len(cliente.chamadas), 21)
        corpos = [json.loads(chamada[1]["MessageBody"]) for chamada in cliente.chamadas]
        self.assertEqual(corpos[0]["requisicaoId"], "R-001")
        self.assertEqual(corpos[19]["requisicaoId"], "R-020")
        self.assertNotIn("requisicaoId", corpos[20])


class TestConsumidor(unittest.TestCase):
    def test_apaga_somente_depois_do_processamento(self):
        cliente = ClienteFalso()
        mensagem = {
            "Body": json.dumps({"requisicaoId": "R-001", "hospital": "H-Recife"}),
            "ReceiptHandle": "receipt-1",
            "Attributes": {"ApproximateReceiveCount": "1"},
        }
        eventos = []

        def processador(pedido):
            eventos.append(("processar", pedido["requisicaoId"]))

        with patch("builtins.print"), patch("consumidor.processar", side_effect=processador):
            resultado = processar_mensagem(cliente, "fila-teste", mensagem)

        eventos.extend((tipo, dados.get("ReceiptHandle")) for tipo, dados in cliente.chamadas)
        self.assertTrue(resultado)
        self.assertEqual(eventos, [("processar", "R-001"), ("delete", "receipt-1")])

    def test_mensagem_invalida_permanece_sem_delete(self):
        cliente = ClienteFalso()
        mensagem = {
            "Body": json.dumps({"hospital": "H-Recife"}),
            "ReceiptHandle": "receipt-invalido",
            "Attributes": {"ApproximateReceiveCount": "2"},
        }

        with patch("builtins.print"):
            resultado = processar_mensagem(cliente, "fila-teste", mensagem)

        self.assertFalse(resultado)
        self.assertEqual(cliente.chamadas, [])

    def test_json_malformado_permanece_sem_delete(self):
        cliente = ClienteFalso()
        mensagem = {
            "Body": "{",
            "ReceiptHandle": "receipt-json-invalido",
            "Attributes": {"ApproximateReceiveCount": "1"},
        }

        with patch("builtins.print"):
            resultado = processar_mensagem(cliente, "fila-teste", mensagem)

        self.assertFalse(resultado)
        self.assertEqual(cliente.chamadas, [])


if __name__ == "__main__":
    unittest.main()
