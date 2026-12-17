
import json

from pathlib import Path
from datetime import datetime
from collections import Counter

PASTA_DADOS = Path.home() / "MazyOS-testes"

ARQUIVO_ENTRADA = (
    PASTA_DADOS / "leads_enriched_20261217-170851.json"
)

VALIDACOES = {
    "OdontoCompany Ipatinga - Canaã": {
        "profile": "https://www.instagram.com/odontocompanyipatinga/",
        "evidence": ["Nome", "Site", "Telefone associado à unidade"]
    },
    "Dental Clínica": {
        "profile": "https://www.instagram.com/dentalclinicaipatinga/",
        "evidence": ["Nome", "Cidade", "WhatsApp"]
    },
    "Vitale Clínica Odontológica | Aparelhos Dental em Ipatinga": {
        "profile": "https://www.instagram.com/vitale.clinica.odontologica/",
        "evidence": ["Nome", "Endereço"]
    },
    "OdontoCompany Ipatinga - Cidade Nobre": {
        "profile": "https://www.instagram.com/odontocompanycidadenobre/",
        "evidence": ["Nome da unidade", "Site", "Telefone associado à unidade"]
    },
    "Sm Odontologia": {
        "profile": "https://www.instagram.com/odontologiasm_/",
        "evidence": ["Nome", "Endereço", "Cidade"]
    }
}


def main():

    if not ARQUIVO_ENTRADA.exists():
        print("Arquivo de entrada não encontrado.")
        return

    with ARQUIVO_ENTRADA.open(
        "r", encoding="utf-8"
    ) as arquivo:

        empresas = json.load(arquivo)

    print(f"Total de empresas: {len(empresas)}")

    print("\n--- VALIDAÇÃO MANUAL ---")

    validados = 0

    for empresa in empresas:

        nome = empresa.get("title", "")

        validacao = VALIDACOES.get(nome)

        if not validacao:
            continue

        instagram = empresa.get("instagram_enrichment", {})

        candidatos = instagram.get("candidates", [])

        if validacao["profile"] not in candidatos:

            print(f"\nCandidato não encontrado: {nome}")
            continue

        instagram["status"] = "validated"

        instagram["validated_profile"] = validacao["profile"]

        instagram["validation"] = {
            "method": "manual",
            "evidence": validacao["evidence"],
            "validated_at": "2026-12-17"
        }

        empresa["instagram_enrichment"] = instagram

        validados += 1

        print(f"\nEmpresa: {nome}")
        print(f"Instagram: {validacao['profile']}")
        print("Status: validated")

    resumo = Counter(
        empresa.get("instagram_enrichment", {}).get(
            "status", "unknown"
        )
        for empresa in empresas
    )

    data = datetime.now().strftime("%Y%m%d-%H%M%S")

    arquivo_saida = (
        PASTA_DADOS / f"leads_validated_{data}.json"
    )

    with arquivo_saida.open("w", encoding="utf-8") as arquivo:

        json.dump(
            empresas,
            arquivo,
            indent=2,
            ensure_ascii=False
        )

    print("\n--- RESUMO ---")
    print(f"Total de empresas: {len(empresas)}")
    print(f"Validações realizadas: {validados}")

    for status, quantidade in resumo.items():
        print(f"{status}: {quantidade}")

    print(f"\nArquivo exportado: {arquivo_saida}")


if __name__ == "__main__":
    main()
