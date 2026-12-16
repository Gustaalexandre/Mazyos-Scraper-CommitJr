import json
import urllib.request
import urllib.error
from getpass import getpass

API_URL = "https://google.serper.dev/search"

api_key = getpass("Informe sua API Key da Serper: ").strip()

if not api_key:
    print("Erro: nenhuma API Key foi informada.")
    exit(1)

print(f"Quantidade de caracteres da chave: {len(api_key)}")

dados = {
    "q": 'site:instagram.com "Dental Clínica" "Ipatinga"',
    "gl": "br",
    "hl": "pt-br"
}

headers = {
    "X-API-KEY": api_key,
    "Content-Type": "application/json",
    "Accept": "application/json"
}

requisicao = urllib.request.Request(
    API_URL,
    data=json.dumps(dados).encode("utf-8"),
    headers=headers,
    method="POST"
)

try:
    with urllib.request.urlopen(requisicao, timeout=30) as resposta:
        print(f"Status HTTP: {resposta.status}")

        resultado = json.load(resposta)

        print(json.dumps(
            resultado,
            indent=2,
            ensure_ascii=False
        ))

except urllib.error.HTTPError as erro:
    print(f"Status HTTP: {erro.code}")
    print("Resposta da API:")
    print(erro.read().decode("utf-8", errors="replace"))

except urllib.error.URLError as erro:
    print(f"Erro de conexão: {erro.reason}")