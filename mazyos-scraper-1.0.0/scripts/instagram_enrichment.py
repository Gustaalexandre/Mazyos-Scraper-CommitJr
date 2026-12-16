import json
import sys
import urllib.request
from urllib.parse import urlparse

BASE_URL = "http://localhost:8080/api/v1/jobs"


def buscar_empresas(job_id):
    url = f"{BASE_URL}/{job_id}/places"

    with urllib.request.urlopen(url, timeout=30) as resposta:
        return json.load(resposta)


def identificar_instagram(website):
    dominio = urlparse(website or "").hostname or ""

    if dominio == "instagram.com" or dominio.endswith(".instagram.com"):
        return website

    return None


def main():
    if len(sys.argv) != 2:
        print("Informe o ID da pesquisa.")
        return

    job_id = sys.argv[1]
    empresas = buscar_empresas(job_id)

    encontrados = 0

    for empresa in empresas:
        nome = empresa.get("title")
        website = empresa.get("website")

        instagram = identificar_instagram(website)

        if instagram:
            encontrados += 1
            print(f"{nome}: {instagram}")

    print(f"\nTotal de empresas: {len(empresas)}")
    print(f"Instagram identificado: {encontrados}")
    print(f"Instagram a investigar: {len(empresas) - encontrados}")


if __name__ == "__main__":
    main()