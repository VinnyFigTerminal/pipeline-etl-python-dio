import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from pipeline import extrair, transformar, carregar


class TestPipeline(unittest.TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.arquivo = Path(pasta.name) / "dados.csv"
        self.usuarios = extrair(Path(__file__).with_name("usuarios.csv"))

    def test_fluxo_local(self):
        linhas = transformar(self.usuarios)
        carregar(linhas, self.arquivo)
        with self.arquivo.open(encoding="utf-8-sig", newline="") as arquivo:
            salvas = list(csv.DictReader(arquivo))
        self.assertEqual(salvas, linhas)
        self.assertEqual(len(salvas), 5)
        self.assertIn("Olá, Érica!", salvas[-1]["Mensagem"])
        self.assertNotIn("Cartão", salvas[0])

    def test_ia_por_tema(self):
        cliente = Mock()
        cliente.responses.create.return_value.output_text = "Confira o app."
        linhas = transformar(self.usuarios, cliente)
        self.assertEqual(cliente.responses.create.call_count, 3)
        self.assertEqual(linhas[3]["Mensagem"], "Olá, Diego! Confira o app.")
        for chamada in cliente.responses.create.call_args_list:
            for pessoa in self.usuarios:
                for campo in ("Nome", "Conta", "Cartão"):
                    self.assertNotIn(pessoa[campo], chamada.kwargs["input"])

    def test_ia_sem_texto(self):
        cliente = Mock()
        cliente.responses.create.return_value.output_text = " "
        with self.assertRaises(ValueError):
            transformar(self.usuarios, cliente)

    def test_entrada_invalida(self):
        cab = "Nome,Conta,Cartão,Tema\n"
        linha = "Ana,DEMO-001,**** 0101,metas\n"
        for conteudo in ["Nome\nAna", cab, cab + linha * 2,
                         cab + linha.replace("****", "1234"),
                         cab + linha.replace("metas", "outro"),
                         cab + linha.replace("Ana", "")]:
            with self.subTest(conteudo=conteudo), self.assertRaises(ValueError):
                self.arquivo.write_text(conteudo, encoding="utf-8")
                extrair(self.arquivo)

    def test_preserva_destino(self):
        self.arquivo.write_text("original", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            carregar(transformar(self.usuarios), self.arquivo)
        self.assertEqual(self.arquivo.read_text(encoding="utf-8"), "original")


if __name__ == "__main__":
    unittest.main()
