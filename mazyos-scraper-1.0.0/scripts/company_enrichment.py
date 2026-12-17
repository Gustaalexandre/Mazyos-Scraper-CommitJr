
import json
import urllib.request
import urllib.error

from pathlib import Path
from datetime import datetime
from getpass import getpass

BASE_URL = "https://api.econodata.com.br/v4/companies/match"

LIMITE_TESTE = 5
LIMITE_TOKENS = 6000

PASTA_DADOS = Path.home() / "MazyOS-testes"

ARQUIVO_ENTRADA = (
    PASTA_DADOS / "leads_instagram_20261217-162143.json"
)

CAMPOS = [
    "cadastro.razaoSocial",
    "cadastro.nomeFantasia",
    "cadastro.situacao",
    "cadastro.uf",
    "cadastro.cidade",
    "cadastro.endereco",
    "cadastro.dataAbertura",
    "cadastro.capitalSocial",
    "cadastro.cnaePrimario",
    "cadastro.enquadramentoPorte"
]


def consultar_empresa(nome, api_key, simular=False):

    dados = {
        "criterios": {
            "nome": nome,
            "uf": "MG"
        },
        "campos": CAMPOS
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    if simular:
        headers["X-Estimate-Only"] = "true"

    requisicao = urllib.request.Request(
        BASE_URL,
        data=json.dumps(dados).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    with urllib.request.urlopen(
        requisicao, timeout=30
    ) as resposta:

        tokens = resposta.headers.get("X-Tokens-Charged")

        return json.load(resposta), tokens


def selecionar_dados(candidato):

    empresa = candidato.get("empresa") or {}
    cadastro = empresa.get("cadastro") or {}

    return {
        "cnpj": candidato.get("cnpj"),
        "confianca": candidato.get("confianca"),
        "razao_social": candidato.get("razaoSocial"),
        "nome_fantasia": candidato.get("nomeFantasia"),
        "situacao": cadastro.get("situacao"),
        "cidade": cadastro.get("cidade"),
        "uf": cadastro.get("uf"),
        "endereco": cadastro.get("endereco"),
        "data_abertura": cadastro.get("dataAbertura"),
        "capital_social": cadastro.get("capitalSocial"),
        "cnae": cadastro.get("cnaePrimario"),
        "porte": cadastro.get("enquadramentoPorte")
    }


def main():

    if not ARQUIVO_ENTRADA.exists():
        print("Arquivo de entrada não encontrado.")
        return

    with ARQUIVO_ENTRADA.open(
        "r", encoding="utf-8"
    ) as arquivo:

        empresas = json.load(arquivo)

    api_key = getpass(
        "Informe sua API Key do Econodata: "
    ).strip()

    if not api_key:
        print("API Key não informada.")
        return

    amostra = empresas[:LIMITE_TESTE]
    estimativa_total = 0

    print(f"\nTotal de empresas: {len(empresas)}")
    print(f"Empresas selecionadas: {len(amostra)}")

    print("\n--- SIMULAÇÃO DE CONSUMO ---")

    try:

        for empresa in amostra:

            nome = empresa.get("title", "")

            resultado, _ = consultar_empresa(
                nome,
                api_key,
                simular=True
            )

            estimativa = resultado.get("tokensEstimados")

            if not isinstance(estimativa, int) or estimativa < 0:
                print("Estimativa inválida. Teste cancelado.")
                return

            estimativa_total += estimativa

            print(f"{nome}: {estimativa} tokens")

    except (urllib.error.URLError, ValueError) as erro:
        print(f"Erro na simulação: {erro}")
        return

    print(f"\nEstimativa total: {estimativa_total} tokens")
    print(f"Limite permitido: {LIMITE_TOKENS} tokens")

    if estimativa_total > LIMITE_TOKENS:
        print("Limite de tokens ultrapassado.")
        return

    confirmar = input(
        "\nDeseja realizar as consultas reais? (s/n): "
    ).strip().lower()

    if confirmar != "s":
        print("Consulta cancelada.")
        return

    for empresa in empresas:
        empresa["company_enrichment"] = {
            "source": None,
            "status": "not_searched",
            "candidates": []
        }

    tokens_consumidos = 0
    consumo_confirmado = True

    print("\n--- CONSULTAS REAIS ---")

    for empresa in amostra:

        nome = empresa.get("title", "")

        print(f"\nPesquisando: {nome}")

        enriquecimento = empresa["company_enrichment"]
        enriquecimento["source"] = "econodata"

        try:

            if tokens_consumidos >= LIMITE_TOKENS:
                print("Limite de consumo atingido.")
                break

            resultado, tokens = consultar_empresa(
                nome,
                api_key
            )

            candidatos = resultado.get("correspondencias", [])

            enriquecimento["candidates"] = [
                selecionar_dados(candidato)
                for candidato in candidatos
            ]

            if candidatos:
                enriquecimento["status"] = "pending_validation"

                for candidato in candidatos:

                    print("CNPJ:", candidato.get("cnpj"))
                    print("Confiança:", candidato.get("confianca"))
                    print("Razão social:", candidato.get("razaoSocial"))

            else:
                enriquecimento["status"] = "not_found"
                print("Nenhuma correspondência encontrada.")

            if tokens is None or not tokens.isdigit():
                consumo_confirmado = False
                print("Consumo não informado. Interrompendo consultas.")
                break

            tokens_consumidos += int(tokens)

            print(f"Tokens debitados: {tokens}")

        except (urllib.error.URLError, ValueError) as erro:

            enriquecimento["status"] = "error"
            consumo_confirmado = False

            print(f"Erro na consulta: {erro}")
            break

    data = datetime.now().strftime("%Y%m%d-%H%M%S")

    arquivo_saida = (
        PASTA_DADOS / f"leads_enriched_{data}.json"
    )

    with arquivo_saida.open("w", encoding="utf-8") as arquivo:

        json.dump(
            empresas,
            arquivo,
            indent=2,
            ensure_ascii=False
        )

    print("\n--- RESUMO ---")
    print(f"Total de empresas preservadas: {len(empresas)}")
    print(f"Tokens contabilizados: {tokens_consumidos}")

    if not consumo_confirmado:
        print("Atenção: o consumo total não pôde ser confirmado.")

    print(f"Arquivo exportado: {arquivo_saida}")


if __name__ == "__main__":
    main()
