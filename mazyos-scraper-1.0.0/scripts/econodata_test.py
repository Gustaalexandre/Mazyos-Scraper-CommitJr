
import json
import urllib.request
import urllib.error
from getpass import getpass

API_URL = "https://api.econodata.com.br/v4/companies/match"


def consultar_empresa(api_key, simular=False):
    dados = {
    "criterios": {
        "nome": "NobreDent Odontologia",
        "uf": "MG"
    },
    "campos": [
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
}

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    if simular:
        headers["X-Estimate-Only"] = "true"

    requisicao = urllib.request.Request(
        API_URL,
        data=json.dumps(dados).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    with urllib.request.urlopen(
        requisicao, timeout=30
    ) as resposta:

        print(f"Status HTTP: {resposta.status}")

        tokens = resposta.headers.get(
            "X-Tokens-Charged", "Não informado"
        )

        print(f"Tokens debitados: {tokens}")

        return json.load(resposta)


def main():
    api_key = getpass(
        "Informe sua API Key do Econodata: "
    ).strip()

    if not api_key:
        print("API Key não informada.")
        return

    try:
        print("\n--- SIMULAÇÃO DE CUSTO ---")

        estimativa = consultar_empresa(
            api_key,
            simular=True
        )

        print(json.dumps(
            estimativa,
            indent=2,
            ensure_ascii=False
        ))

        confirmar = input(
            "\nDeseja realizar a consulta real? (s/n): "
        ).strip().lower()

        if confirmar != "s":
            print("Consulta cancelada.")
            return

        print("\n--- CONSULTA REAL ---")

        resultado = consultar_empresa(api_key)

        print(json.dumps(
            resultado,
            indent=2,
            ensure_ascii=False
        ))

    except urllib.error.HTTPError as erro:
        print(f"Status HTTP: {erro.code}")

        print(erro.read().decode(
            "utf-8",
            errors="replace"
        )[:500])

    except urllib.error.URLError as erro:
        print(f"Erro de conexão: {erro.reason}")


if __name__ == "__main__":
    main()
