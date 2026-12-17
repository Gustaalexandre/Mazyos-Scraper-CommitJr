import json
import sys
import re
import urllib.request
import urllib.error
from urllib.parse import urlparse
from getpass import getpass
from pathlib import Path
from datetime import datetime

BASE_URL = "http://localhost:8080/api/v1/jobs"
SERPER_URL = "https://google.serper.dev/search"

LIMITE_TESTE = 32

METRICAS_SERPER = {
    "chamadas": 0,
    "creditos": 0
}


def buscar_empresas(job_id):
    url = f"{BASE_URL}/{job_id}/places"

    with urllib.request.urlopen(url, timeout=30) as resposta:
        return json.load(resposta)


def identificar_instagram(website):
    url = urlparse(website or "")
    dominio = url.hostname or ""

    if dominio not in ("instagram.com", "www.instagram.com"):
        return None

    caminho = url.path.strip("/")

    if not re.fullmatch(r"[a-zA-Z0-9_.]{1,30}", caminho):
        return None

    ignorados = {
        "p", "reel", "reels", "stories",
        "explore", "accounts", "direct", "tv"
    }

    if caminho.lower() in ignorados:
        return None

    return f"https://www.instagram.com/{caminho}/"


def normalizar_nome(nome):
    nome = nome.split("|")[0]
    return nome.strip()


def consultar_serper(consulta, api_key):
    dados = {
        "q": consulta,
        "gl": "br",
        "hl": "pt-br"
    }

    headers = {
        "X-API-KEY": api_key,
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    requisicao = urllib.request.Request(
        SERPER_URL,
        data=json.dumps(dados).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    METRICAS_SERPER["chamadas"] += 1

    with urllib.request.urlopen(
        requisicao, timeout=30
    ) as resposta:
        resultado = json.load(resposta)

    METRICAS_SERPER["creditos"] += resultado.get("credits", 0) or 0

    candidatos = []

    for item in resultado.get("organic", []):
        perfil = identificar_instagram(item.get("link"))

        if perfil and perfil not in candidatos:
            candidatos.append(perfil)

    return candidatos


def pesquisar_instagram(nome, cidade, api_key):
    nome = normalizar_nome(nome)

    consultas = [
        f'site:instagram.com "{nome}" {cidade}',
        f'site:instagram.com {nome} {cidade}'
    ]

    for numero, consulta in enumerate(consultas, start=1):
        print(f"Tentativa {numero}: {consulta}")

        candidatos = consultar_serper(
            consulta,
            api_key
        )

        if candidatos:
            return candidatos

    return []


def main():
    if len(sys.argv) != 2:
        print("Informe o ID da pesquisa.")
        return

    job_id = sys.argv[1]
    empresas = buscar_empresas(job_id)

    # Carregar os resultados anteriores
    arquivo_anterior = (
        Path.home()
        / "MazyOS-testes"
        / "leads_instagram_20261217-160704.json"
    )

    resultados_anteriores = {}

    if not arquivo_anterior.exists():
        print("Arquivo de resultados anteriores não encontrado.")
        return

    with arquivo_anterior.open("r", encoding="utf-8") as arquivo:
        dados_anteriores = json.load(arquivo)

    resultados_anteriores = {
        empresa["link"]: empresa
        for empresa in dados_anteriores
        if empresa.get("link")
    }

    # Solicitar a credencial da Serper
    api_key = getpass(
        "Informe sua API Key da Serper: "
    ).strip()

    if not api_key:
        print("API Key não informada.")
        return

    consultas = 0
    reaproveitados = 0
    encontrou_erro = False
    empresas_enriquecidas = []

    print(f"\nTotal de empresas: {len(empresas)}")
    print(f"Limite de empresas pesquisadas: {LIMITE_TESTE}")

    for empresa in empresas:
        nome = empresa.get("title", "")
        cidade = empresa.get("city", "")
        website = empresa.get("website", "")

        empresa_enriquecida = empresa.copy()

        enriquecimento = {
            "source": None,
            "status": "not_searched",
            "candidates": []
        }

        instagram = identificar_instagram(website)

        resultado_anterior = resultados_anteriores.get(
            empresa.get("link"), {}
        )

        enriquecimento_anterior = resultado_anterior.get(
            "instagram_enrichment", {}
        )

        # 1. Verificar Instagram nos dados originais
        if instagram:
            enriquecimento = {
                "source": "scraper",
                "status": "original_link",
                "candidates": [instagram]
            }

            print(f"\nEmpresa: {nome}")
            print(f"Instagram original: {instagram}")

        # 2. Reaproveitar resultados anteriores
        elif (
            enriquecimento_anterior.get("status")
            == "pending_validation"
            and resultado_anterior.get("title") == nome
            and resultado_anterior.get("city") == cidade
            and enriquecimento_anterior.get("candidates")
        ):
            enriquecimento = enriquecimento_anterior.copy()

            reaproveitados += 1

            print(f"\nEmpresa: {nome}")
            print("Resultado anterior reaproveitado.")

            for perfil in enriquecimento["candidates"]:
                print(f"Perfil candidato: {perfil}")

        # 3. Pesquisar empresas restantes pela Serper
        elif consultas < LIMITE_TESTE and not encontrou_erro:
            consultas += 1

            print(f"\nPesquisando: {nome}")

            enriquecimento["source"] = "serper"

            try:
                candidatos = pesquisar_instagram(
                    nome,
                    cidade,
                    api_key
                )

                enriquecimento["candidates"] = candidatos

                if candidatos:
                    enriquecimento["status"] = (
                        "pending_validation"
                    )

                    for perfil in candidatos:
                        print(f"Perfil candidato: {perfil}")

                else:
                    enriquecimento["status"] = "not_found"
                    print("Nenhum candidato encontrado.")

            except urllib.error.URLError as erro:
                enriquecimento["status"] = "error"
                encontrou_erro = True

                print(f"Erro na consulta: {erro}")

        # 4. Preservar os dados originais e adicionar enriquecimento
        empresa_enriquecida["instagram_enrichment"] = (
            enriquecimento
        )

        empresas_enriquecidas.append(
            empresa_enriquecida
        )

    # 5. Exportar o JSON enriquecido
    pasta_saida = Path.home() / "MazyOS-testes"
    pasta_saida.mkdir(exist_ok=True)

    data = datetime.now().strftime("%Y%m%d-%H%M%S")

    arquivo = pasta_saida / f"leads_instagram_{data}.json"

    with arquivo.open("w", encoding="utf-8") as saida:
        json.dump(
            empresas_enriquecidas,
            saida,
            indent=2,
            ensure_ascii=False
        )

    # 6. Exibir resumo
    print("\n--- RESUMO ---")
    print(f"Total de empresas: {len(empresas_enriquecidas)}")
    print(f"Resultados reaproveitados: {reaproveitados}")
    print(f"Empresas pesquisadas externamente: {consultas}")
    print(f"Chamadas à Serper: {METRICAS_SERPER['chamadas']}")
    print(f"Créditos informados: {METRICAS_SERPER['creditos']}")

    status_possiveis = [
        "original_link",
        "pending_validation",
        "not_found",
        "not_searched",
        "error"
    ]

    for status in status_possiveis:
        quantidade = sum(
            empresa["instagram_enrichment"]["status"] == status
            for empresa in empresas_enriquecidas
        )

        print(f"{status}: {quantidade}")

    print(f"\nArquivo exportado: {arquivo}")


if __name__ == "__main__":
    main()
