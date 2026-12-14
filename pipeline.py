"""ETL de mensagens para uma campanha bancária fictícia."""

import argparse
import csv
import os
import re
from pathlib import Path

CAMPANHAS = {
    "metas": "Que tal escolher uma meta para o próximo mês? Abra o app e registre seu objetivo.",
    "extrato": "Confira seu extrato no app e descubra em quais categorias você mais gastou neste mês.",
    "cartão": "Quer acompanhar as compras do cartão? Consulte os lançamentos na aba Cartões do app.",
}
CAMPOS = ["Nome", "Conta", "Cartão", "Tema"]


def extrair(caminho):
    usuarios = []
    contas = set()
    with caminho.open(encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        if sorted(leitor.fieldnames or []) != sorted(CAMPOS):
            raise ValueError("Cabeçalho esperado: " + ",".join(CAMPOS))
        for linha in leitor:
            if None in linha or not all(v and v.strip() for v in linha.values()):
                raise ValueError(f"Linha {leitor.line_num}: confira as colunas e os campos vazios.")
            dados = {k: v.strip() for k, v in linha.items()}
            conta = dados["Conta"]
            if not re.fullmatch(r"DEMO-[0-9]{3}", conta) or conta in contas:
                raise ValueError(f"Linha {leitor.line_num}: conta inválida ou duplicada.")
            if not re.fullmatch(r"\*{4} [0-9]{4}", dados["Cartão"]):
                raise ValueError(f"Linha {leitor.line_num}: use cartão mascarado.")
            if dados["Tema"] not in CAMPANHAS or not dados["Nome"][0].isalpha():
                raise ValueError(f"Linha {leitor.line_num}: nome ou tema inválido.")
            contas.add(conta)
            usuarios.append(dados)
    if not usuarios:
        raise ValueError("O CSV não contém usuários.")
    return usuarios


def gerar_ia(cliente, tema):
    resposta = cliente.responses.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        input=f"Escreva uma mensagem curta de marketing bancário sobre {tema}. "
              "Use português brasileiro e convide a usar o app. Sem saudação, nomes, "
              "promessas de rendimento ou dados pessoais. Retorne apenas o texto.",
        store=False,
    )
    texto = " ".join(resposta.output_text.split())
    if not texto:
        raise ValueError("A IA não retornou uma mensagem.")
    return texto


def transformar(usuarios, cliente=None):
    textos = {}
    saida = []
    for usuario in usuarios:
        tema = usuario["Tema"]
        if tema not in textos:
            textos[tema] = gerar_ia(cliente, tema) if cliente is not None else CAMPANHAS[tema]
        primeiro = usuario["Nome"].split()[0]
        saida.append({
            "Conta": usuario["Conta"],
            "Tema": tema,
            "Origem": "OpenAI" if cliente is not None else "local",
            "Mensagem": f"Olá, {primeiro}! {textos[tema]}",
        })
    return saida


def carregar(linhas, destino):
    with destino.open("x", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=["Conta", "Tema", "Origem", "Mensagem"])
        escritor.writeheader()
        escritor.writerows(linhas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada", type=Path, default=Path("usuarios.csv"))
    parser.add_argument("--saida", type=Path, default=Path("mensagens.csv"))
    parser.add_argument("--ia", action="store_true", help="Usar a API da OpenAI")
    args = parser.parse_args()
    try:
        usuarios = extrair(args.entrada)
        if args.saida.exists():
            parser.error("O destino já existe. Use --saida com outro nome.")
        cliente = None
        if args.ia:
            if not os.getenv("OPENAI_API_KEY"):
                parser.error("Configure OPENAI_API_KEY no ambiente para usar --ia.")
            try:
                from openai import OpenAI, OpenAIError
            except ImportError:
                parser.error("Instale as dependências de requirements.txt.")
            cliente = OpenAI(max_retries=0, timeout=30)
            try:
                linhas = transformar(usuarios, cliente)
            except OpenAIError:
                parser.error("Falha na API. Confira conexão, acesso ao modelo e cota.")
        else:
            linhas = transformar(usuarios)
        carregar(linhas, args.saida)
    except (OSError, ValueError, csv.Error) as erro:
        parser.error(str(erro))
    print(f"{len(linhas)} mensagens gravadas em {args.saida}.")


if __name__ == "__main__":
    main()
