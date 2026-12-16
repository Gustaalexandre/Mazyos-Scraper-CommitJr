#!/usr/bin/env python3
"""
Motor em Python de qualificação de leads e integração com a API v2 do Ploomes.
Chamado automaticamente pelo botão "Enviar pro Ploomes" no Commit Jr. Scraper.

>>> IMPORTANTE: Você pode editar as regras abaixo e salvar este arquivo!
>>> NÃO precisa recompilar o .exe — na próxima vez que clicar no botão na
>>> interface, a nova lógica em Python já entra em vigor automaticamente.
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# Garante UTF-8 no Windows ao trocar JSON com o servidor Go
if hasattr(sys.stdin, "reconfigure"):
    sys.stdin.reconfigure(encoding="utf-8")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

BASE_URL = "https://public-api2.ploomes.com"
SOCIAL_RE = re.compile(
    r"instagram\.com|facebook\.com|linktr\.ee|wa\.me|whatsapp\.com|tiktok\.com",
    re.IGNORECASE,
)

# =============================================================================
# REGRAS DE QUALIFICAÇÃO — EDITE AQUI LIVREMENTE!
# =============================================================================

NOTA_MINIMA = 4.8


def fmt_nota(valor: float) -> str:
    return f"{valor:.1f}".replace(".", ",")


def classificar_site(website: str) -> str:
    w = (website or "").strip()
    if not w:
        return "none"
    if SOCIAL_RE.search(w):
        return "social"
    return "site"


def qualificar_lead(lead: dict) -> tuple[bool, str]:
    """
    Define se um cliente selecionado pode subir para o Ploomes.

    Retorna:
      (True,  "motivo de aprovação") -> cadastra empresa e cria card no Kanban
      (False, "motivo de negação")   -> nega a subida e mostra o motivo na tela

    Campos disponíveis em `lead`:
      title, category, phone, website, emails, review_rating, review_count,
      borough, city, address, link, latitude, longitude
    """
    nota = float(lead.get("review_rating") or 0)

    if nota < NOTA_MINIMA:
        if nota <= 0:
            return (
                False,
                f"Subida negada: empresa sem avaliação no Google Maps (mínimo exigido: {fmt_nota(NOTA_MINIMA)}).",
            )
        return (
            False,
            f"Subida negada: avaliação {fmt_nota(nota)} ★ é menor que {fmt_nota(NOTA_MINIMA)} ★.",
        )

    return True, f"Aprovada ({fmt_nota(nota)} ★)"


def escolher_servico(lead: dict, meta: dict) -> tuple[int, str]:
    """
    Escolhe automaticamente o campo obrigatório 'Serviço de Interesse' no Ploomes:
      - Sem site ou só rede social -> Site Institucional / Landing Page
      - Já possui site próprio     -> Automação / Inteligência Artificial
    """
    tipo_site = classificar_site(lead.get("website", ""))
    if tipo_site in ("none", "social") and meta.get("service_site_opt"):
        return meta["service_site_opt"], meta.get("service_site_name", "")
    if tipo_site == "site" and meta.get("service_auto_opt"):
        return meta["service_auto_opt"], meta.get("service_auto_name", "")
    return meta.get("service_fallback", 0), meta.get("service_fallback_name", "")


def montar_observacoes(lead: dict) -> str:
    linhas = [f"Lead qualificado via Commit Jr. Scraper (Python · nota >= {fmt_nota(NOTA_MINIMA)})"]
    if lead.get("category"):
        linhas.append(f"Categoria: {lead['category']}")
    nota = float(lead.get("review_rating") or 0)
    if nota > 0:
        linhas.append(f"Avaliação Google: {fmt_nota(nota)} ★ ({int(lead.get('review_count') or 0)} avaliações)")
    local = ", ".join(p for p in [lead.get("borough"), lead.get("city")] if p)
    if local:
        linhas.append(f"Local: {local}")
    if lead.get("address"):
        linhas.append(f"Endereço: {lead['address']}")
    tipo_site = classificar_site(lead.get("website", ""))
    if tipo_site == "none":
        linhas.append("Site: Não possui site cadastrado")
    elif tipo_site == "social":
        linhas.append(f"Site: Apenas rede social ({lead.get('website')})")
    else:
        linhas.append(f"Site: {lead.get('website')}")
    if lead.get("link"):
        linhas.append(f"Google Maps: {lead['link']}")
    return "\n".join(linhas)


# =============================================================================
# CLIENTE API V2 DO PLOOMES
# =============================================================================


def load_user_key() -> str:
    key = os.environ.get("PLOOMES_USER_KEY", "").strip()
    if key:
        return key

    candidates = [
        Path.cwd() / ".env",
        Path(__file__).resolve().parent.parent / ".env",
    ]
    for env_path in candidates:
        if not env_path.exists():
            continue
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "PLOOMES_USER_KEY":
                val = v.strip().strip('"').strip("'")
                if val:
                    return val
    return ""


def ploomes_request(
    method: str,
    path: str,
    user_key: str,
    params: dict | None = None,
    payload: dict | None = None,
    retries: int = 3,
):
    url = f"{BASE_URL}{path}"
    if params:
        qs = urllib.parse.urlencode(params, safe="$(),'")
        url = f"{url}?{qs}"

    headers = {
        "User-Key": user_key,
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "CommitJr-Scraper-Python/1.0",
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None

    for attempt in range(1, retries + 1):
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = resp.read().decode("utf-8").strip()
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace").strip()
            if e.code == 429 and attempt < retries:
                time.sleep(3 * attempt)
                continue
            if len(err_body) > 300:
                err_body = err_body[:300] + "..."
            raise RuntimeError(f"Ploomes HTTP {e.code}: {err_body}") from e
        except urllib.error.URLError as e:
            raise RuntimeError(f"Falha de conexão com Ploomes: {e}") from e

    raise RuntimeError("Limite de requisições do Ploomes atingido (429)")


def unwrap(resp) -> list[dict]:
    if isinstance(resp, dict) and isinstance(resp.get("value"), list):
        return resp["value"]
    if isinstance(resp, list):
        return resp
    return [resp] if resp else []


def resolve_meta(user_key: str) -> dict:
    # 1. Funil de Vendas
    pipes = unwrap(ploomes_request("GET", "/Deals@Pipelines", user_key, {"$select": "Id,Name"}))
    if not pipes:
        raise RuntimeError("Nenhum funil encontrado na conta do Ploomes.")

    selected_pipe = pipes[0]
    for p in pipes:
        if "venda" in (p.get("Name") or "").lower():
            selected_pipe = p
            break

    # 2. Primeira fase (menor Ordination) do Funil de Vendas
    stages = unwrap(
        ploomes_request(
            "GET",
            "/Deals@Stages",
            user_key,
            {
                "$select": "Id,Name,PipelineId,Ordination",
                "$filter": f"PipelineId eq {selected_pipe['Id']}",
            },
        )
    )
    if not stages:
        raise RuntimeError(f"Nenhuma etapa encontrada para o funil '{selected_pipe.get('Name')}'.")

    stages.sort(key=lambda s: (s.get("Ordination") or 0, s.get("Id") or 0))
    first_stage = stages[0]

    meta = {
        "pipeline_id": selected_pipe["Id"],
        "pipeline_name": selected_pipe.get("Name", "Vendas"),
        "stage_id": first_stage["Id"],
        "stage_name": first_stage.get("Name", "Leads"),
        "phone_type_id": 1,
        "phone_country_id": 76,  # Brasil
        "service_field_key": "",
        "service_site_opt": 0,
        "service_site_name": "",
        "service_auto_opt": 0,
        "service_auto_name": "",
        "service_fallback": 0,
        "service_fallback_name": "",
        "obs_field_key": "",
    }

    # 3. Campos customizados de Negócio (Serviço de Interesse obrigatório + Observações)
    try:
        fields = unwrap(
            ploomes_request(
                "GET",
                "/Fields",
                user_key,
                {
                    "$select": "Id,Key,Name,EntityId,TypeId,Required,OptionsTableId",
                    "$filter": "EntityId eq 2 and Dynamic eq true",
                    "$top": "100",
                },
            )
        )
        for f in fields:
            name_lower = (f.get("Name") or "").lower()
            if "observa" in name_lower and not meta["obs_field_key"]:
                meta["obs_field_key"] = f.get("Key", "")
            if ("servi" in name_lower or f.get("Required")) and f.get("OptionsTableId") and not meta["service_field_key"]:
                meta["service_field_key"] = f.get("Key", "")
                tables = unwrap(
                    ploomes_request(
                        "GET",
                        "/Fields@OptionsTables",
                        user_key,
                        {"$filter": f"Id eq {f['OptionsTableId']}", "$expand": "Options"},
                    )
                )
                if tables:
                    for opt in tables[0].get("Options") or []:
                        opt_id = opt.get("Id", 0)
                        opt_name = opt.get("Name", "")
                        if not meta["service_fallback"]:
                            meta["service_fallback"] = opt_id
                            meta["service_fallback_name"] = opt_name
                        ol = opt_name.lower()
                        if "site" in ol or "landing" in ol:
                            meta["service_site_opt"] = opt_id
                            meta["service_site_name"] = opt_name
                        if "automa" in ol or "sistema" in ol:
                            if not meta["service_auto_opt"] or "automa" in ol:
                                meta["service_auto_opt"] = opt_id
                                meta["service_auto_name"] = opt_name
    except RuntimeError:
        pass

    return meta


def place_key(p: dict) -> str:
    if p.get("link"):
        return str(p["link"])
    return f"{p.get('title', '')}{p.get('latitude', 0)}{p.get('longitude', 0)}"


def clean_br_phone(phone: str) -> str:
    d = re.sub(r"\D+", "", phone or "")
    if d.startswith("55") and len(d) in (12, 13):
        d = d[2:]
    return d


def first_email(emails: str) -> str:
    for part in (emails or "").split(","):
        e = part.strip()
        if "@" in e:
            return e
    return ""


def escape_odata(s: str) -> str:
    return (s or "").strip().replace("'", "''")


def find_contact_by_name(user_key: str, name: str) -> int:
    items = unwrap(
        ploomes_request(
            "GET",
            "/Contacts",
            user_key,
            {"$filter": f"Name eq '{escape_odata(name)}'", "$select": "Id,Name", "$top": "5"},
        )
    )
    return int(items[0]["Id"]) if items and items[0].get("Id") else 0


def find_deal_in_pipeline(user_key: str, contact_id: int, pipeline_id: int) -> int:
    items = unwrap(
        ploomes_request(
            "GET",
            "/Deals",
            user_key,
            {
                "$filter": f"ContactId eq {contact_id} and PipelineId eq {pipeline_id}",
                "$select": "Id,Title",
                "$top": "5",
            },
        )
    )
    return int(items[0]["Id"]) if items and items[0].get("Id") else 0


def create_contact(user_key: str, meta: dict, lead: dict) -> int:
    payload = {
        "Name": (lead.get("title") or "").strip(),
        "TypeId": 1,  # 1 = Empresa (PJ)
        "Note": montar_observacoes(lead),
    }
    email = first_email(lead.get("emails", ""))
    if email:
        payload["Email"] = email
    website = (lead.get("website") or "").strip()
    if website:
        payload["Website"] = website
    borough = (lead.get("borough") or "").strip()
    if borough:
        payload["Neighborhood"] = borough
    address = (lead.get("address") or "").strip()
    if address:
        payload["StreetAddress"] = address
    phone_digits = clean_br_phone(lead.get("phone", ""))
    if len(phone_digits) >= 8:
        payload["Phones"] = [
            {
                "PhoneNumber": phone_digits,
                "TypeId": meta["phone_type_id"],
                "CountryId": meta["phone_country_id"],
            }
        ]

    created = unwrap(ploomes_request("POST", "/Contacts", user_key, payload=payload))
    if not created or not created[0].get("Id"):
        raise RuntimeError("Ploomes não retornou o ID da empresa criada.")
    return int(created[0]["Id"])


def create_deal(user_key: str, meta: dict, contact_id: int, lead: dict) -> tuple[int, str]:
    title = (lead.get("title") or "").strip()
    if lead.get("category"):
        title = f"{title} ({lead['category']})"

    payload = {
        "Title": title,
        "ContactId": contact_id,
        "PipelineId": meta["pipeline_id"],
        "StageId": meta["stage_id"],
    }

    other_props = []
    service_opt_id, service_label = escolher_servico(lead, meta)
    if meta.get("service_field_key") and service_opt_id:
        other_props.append(
            {
                "FieldKey": meta["service_field_key"],
                "IntegerValue": service_opt_id,
            }
        )
    if meta.get("obs_field_key"):
        other_props.append(
            {
                "FieldKey": meta["obs_field_key"],
                "StringValue": montar_observacoes(lead),
            }
        )
    if other_props:
        payload["OtherProperties"] = other_props

    created = unwrap(ploomes_request("POST", "/Deals", user_key, payload=payload))
    if not created or not created[0].get("Id"):
        raise RuntimeError("Ploomes não retornou o ID do negócio criado.")
    return int(created[0]["Id"]), service_label


# =============================================================================
# COMANDOS CHAMADOS PELO SERVIDOR GO (status | send)
# =============================================================================


def handle_status() -> dict:
    user_key = load_user_key()
    if not user_key:
        return {
            "configured": False,
            "min_rating": NOTA_MINIMA,
            "engine": "python",
            "error": "PLOOMES_USER_KEY não encontrada no arquivo .env ou variável de ambiente.",
        }
    try:
        meta = resolve_meta(user_key)
        return {
            "configured": True,
            "min_rating": NOTA_MINIMA,
            "engine": "python",
            "pipeline_id": meta["pipeline_id"],
            "pipeline_name": meta["pipeline_name"],
            "stage_id": meta["stage_id"],
            "stage_name": meta["stage_name"],
        }
    except Exception as e:
        return {
            "configured": True,
            "min_rating": NOTA_MINIMA,
            "engine": "python",
            "error": str(e),
        }


def handle_send(req_data: dict) -> dict:
    places = req_data.get("places") or []
    if not places:
        raise ValueError("Selecione pelo menos uma empresa para enviar ao Ploomes.")

    user_key = load_user_key()
    if not user_key:
        raise RuntimeError("PLOOMES_USER_KEY não configurada no arquivo .env.")

    meta = resolve_meta(user_key)

    summary = {"total": len(places), "sent": 0, "rejected": 0, "duplicate": 0, "errors": 0}
    results = []
    api_calls = 0

    for lead in places:
        title = (lead.get("title") or "").strip()
        nota = float(lead.get("review_rating") or 0)
        res = {
            "key": place_key(lead),
            "title": title,
            "review_rating": nota,
            "status": "",
            "reason": "",
        }

        # 1. Executa a lógica de qualificação em Python
        aprovado, motivo = qualificar_lead(lead)
        if not aprovado:
            res["status"] = "rejected"
            res["reason"] = motivo
            summary["rejected"] += 1
            results.append(res)
            continue

        if not title:
            res["status"] = "error"
            res["reason"] = "Empresa sem nome válido."
            summary["errors"] += 1
            results.append(res)
            continue

        # Pausa educada para respeitar 120 req/min do Ploomes em lotes
        if api_calls > 0:
            time.sleep(1.2)
        api_calls += 1

        try:
            # 2. Verifica duplicidade
            contact_id = find_contact_by_name(user_key, title)
            existed = contact_id > 0

            if existed:
                existing_deal = find_deal_in_pipeline(user_key, contact_id, meta["pipeline_id"])
                if existing_deal:
                    res["status"] = "duplicate"
                    res["contact_id"] = contact_id
                    res["deal_id"] = existing_deal
                    res["reason"] = (
                        f"Já existe no Ploomes (Empresa #{contact_id} · Card #{existing_deal} "
                        f"no funil {meta['pipeline_name']})."
                    )
                    summary["duplicate"] += 1
                    results.append(res)
                    continue
            else:
                # 3. Cadastra a empresa
                contact_id = create_contact(user_key, meta, lead)
                time.sleep(0.4)

            # 4. Coloca no Kanban na primeira fase do Funil de Vendas
            deal_id, service_label = create_deal(user_key, meta, contact_id, lead)
            res["status"] = "sent"
            res["contact_id"] = contact_id
            res["deal_id"] = deal_id
            if service_label:
                res["service_label"] = service_label

            if existed:
                res["reason"] = (
                    f"Empresa já cadastrada (#{contact_id}) · Card #{deal_id} criado em "
                    f"{meta['pipeline_name']} → {meta['stage_name']}."
                )
            else:
                res["reason"] = (
                    f"{motivo} · Empresa #{contact_id} cadastrada e card #{deal_id} criado em "
                    f"{meta['pipeline_name']} → {meta['stage_name']}."
                )
            summary["sent"] += 1
        except Exception as e:
            res["status"] = "error"
            res["reason"] = str(e)
            summary["errors"] += 1

        results.append(res)

    return {
        "min_rating": NOTA_MINIMA,
        "engine": "python",
        "pipeline_id": meta["pipeline_id"],
        "pipeline_name": meta["pipeline_name"],
        "stage_id": meta["stage_id"],
        "stage_name": meta["stage_name"],
        "summary": summary,
        "results": results,
    }


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("status", "send"):
        print(json.dumps({"error": "Uso: ploomes_qualify.py [status|send]"}, ensure_ascii=False))
        sys.exit(2)

    cmd = sys.argv[1]
    try:
        if cmd == "status":
            out = handle_status()
        else:
            raw_in = sys.stdin.read().strip()
            req_data = json.loads(raw_in) if raw_in else {}
            out = handle_send(req_data)
        print(json.dumps(out, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        sys.exit(1)


if __name__ == "__main__":
    main()
