
import json
import sys
import urllib.request
import urllib.error

BASE_URL = "https://brasilapi.com.br/api/cnpj/v1"


def consultar_cnpj(cnpj):
    url = f"{BASE_URL}/{cnpj}"

    with urllib.request.urlopen(url, timeout=30) as resposta:
        return json.load(resposta)


def main():
    if len(sys.argv) != 2:
        print("Informe o CNPJ da empresa.")
        return

    cnpj = sys.argv[1]

    try:
        empresa = consultar_cnpj(cnpj)

        campos = [
            "cnpj",
            "razao_social",
            "nome_fantasia",
            "porte",
            "capital_social",
            "data_inicio_atividade",
            "descricao_situacao_cadastral",
            "cnae_fiscal_descricao",
            "municipio",
            "uf",
            "bairro",
            "logradouro",
            "numero",
            "cep"
        ]

        resultado = {
            campo: empresa.get(campo)
            for campo in campos
        }

        print(json.dumps(
            resultado,
            indent=2,
            ensure_ascii=False
        ))

    except urllib.error.HTTPError as erro:
        print(f"Status HTTP: {erro.code}")

        if erro.code == 429:
            print("Limite de requisições atingido.")

        elif erro.code == 403:
            print("Acesso recusado pela BrasilAPI.")

        print("Resposta do servidor:")

        print(erro.read().decode(
            "utf-8",
            errors="replace"
        )[:500])

        retry_after = erro.headers.get("Retry-After")

        if retry_after:
            print(f"Retry-After: {retry_after}")

    except urllib.error.URLError as erro:
        print(f"Erro de conexão: {erro.reason}")


if __name__ == "__main__":
    main()
