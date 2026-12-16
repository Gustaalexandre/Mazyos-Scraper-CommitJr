#!/usr/bin/env python3
"""
Script de teste controlado para integração do Commit Jr. Scraper com a API v2 do Ploomes.
Usa apenas a biblioteca padrão do Python (sem precisar instalar pacotes extras).

Configuração da chave (escolha uma das duas opções):
  1) No PowerShell (sessão atual):
       $env:PLOOMES_USER_KEY = "SUA_USER_KEY_AQUI"
  2) Em um arquivo .env na raiz do projeto (ignorado pelo .gitignore):
       PLOOMES_USER_KEY=SUA_USER_KEY_AQUI

Comandos disponíveis:
  python scripts/ploomes_test.py mapear
  python scripts/ploomes_test.py buscar --nome "Clinica"
  python scripts/ploomes_test.py testar-lead --pipeline-id 1 --stage-id 2
  python scripts/ploomes_test.py limpar --deal-id 123 --contact-id 456
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE_URL = "https://public-api2.ploomes.com"


def load_user_key() -> str:
    key = os.environ.get("PLOOMES_USER_KEY", "").strip()
    if key:
        return key

    env_path = Path(__file__).resolve().parent.parent / ".env"
    if env_path.exists():
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "PLOOMES_USER_KEY":
                val = v.strip().strip('"').strip("'")
                if val:
                    return val

    print(
        "[ERRO] Variável PLOOMES_USER_KEY não encontrada.\n\n"
        "Defina no PowerShell antes de rodar:\n"
        '  $env:PLOOMES_USER_KEY = "SUA_CHAVE_DO_PLOOMES"\n\n'
        "Ou crie um arquivo .env na pasta do projeto com:\n"
        "  PLOOMES_USER_KEY=SUA_CHAVE_DO_PLOOMES",
        file=sys.stderr,
    )
    sys.exit(1)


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
        # OData usa $select, $filter, $top, $expand; preservamos $ e ()
        qs = urllib.parse.urlencode(params, safe="$(),'")
        url = f"{url}?{qs}"

    headers = {
        "User-Key": user_key,
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "CommitJr-Scraper-PloomesTest/1.0",
    }

    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None

    for attempt in range(1, retries + 1):
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = resp.read().decode("utf-8").strip()
                if not body:
                    return {}
                return json.loads(body)
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            if e.code == 429 and attempt < retries:
                wait_s = 3 * attempt
                print(f"[AVISO] Rate limit (429). Aguardando {wait_s}s para tentar novamente...")
                time.sleep(wait_s)
                continue

            print(f"\n[ERRO HTTP {e.code}] {method} {path}", file=sys.stderr)
            if e.code in (401, 403):
                print("Verifique se a User-Key está correta e se o usuário de integração tem permissão.", file=sys.stderr)
            if err_body:
                print(f"Resposta do Ploomes:\n{err_body}", file=sys.stderr)
            sys.exit(1)
        except urllib.error.URLError as e:
            print(f"\n[ERRO DE CONEXÃO] Não foi possível acessar {BASE_URL}: {e}", file=sys.stderr)
            sys.exit(1)

    return {}


def unwrap_items(resp: dict) -> list[dict]:
    if isinstance(resp, dict) and isinstance(resp.get("value"), list):
        return resp["value"]
    if isinstance(resp, list):
        return resp
    return [resp] if resp else []


def cmd_mapear(args):
    user_key = load_user_key()
    print("=== 1. Testando autenticação e listando Funis (Pipelines) ===")
    pipelines = unwrap_items(
        ploomes_request("GET", "/Deals@Pipelines", user_key, {"$select": "Id,Name"})
    )
    stages = unwrap_items(
        ploomes_request("GET", "/Deals@Stages", user_key, {"$select": "Id,Name,PipelineId,Ordination"})
    )

    stages_by_pipe: dict[int, list[dict]] = {}
    for st in stages:
        stages_by_pipe.setdefault(st.get("PipelineId"), []).append(st)

    if not pipelines:
        print("Nenhum funil encontrado.")
    for p in pipelines:
        pid = p.get("Id")
        print(f"\n[Funil] PipelineId={pid} | Nome: {p.get('Name')}")
        pipe_stages = sorted(stages_by_pipe.get(pid, []), key=lambda x: x.get("Ordination") or 0)
        for st in pipe_stages:
            print(f"   └── StageId={st.get('Id')} | Etapa: {st.get('Name')}")

    print("\n=== 2. Usuários (OwnerId) ===")
    users = unwrap_items(
        ploomes_request("GET", "/Users", user_key, {"$select": "Id,Name,Email", "$top": "50"})
    )
    for u in users:
        print(f"  OwnerId={u.get('Id')} | {u.get('Name')} ({u.get('Email', '')})")

    print("\n=== 3. Amostra de Contato existente (para conferir Phone TypeId / CountryId) ===")
    sample = unwrap_items(
        ploomes_request(
            "GET",
            "/Contacts",
            user_key,
            {"$select": "Id,Name,TypeId,CountryId", "$expand": "Phones", "$top": "3"},
        )
    )
    for c in sample:
        phones = c.get("Phones") or []
        phone_summary = [
            f"{ph.get('PhoneNumber')} (TypeId={ph.get('TypeId')}, CountryId={ph.get('CountryId')})"
            for ph in phones[:2]
        ]
        print(
            f"  ContactId={c.get('Id')} | TypeId={c.get('TypeId')} | CountryId={c.get('CountryId')} | "
            f"Phones={phone_summary or 'nenhum'}"
        )

    print("\n=== 4. Campos Customizados (Contatos e Negócios — Dynamic=true) ===")
    try:
        fields = unwrap_items(
            ploomes_request(
                "GET",
                "/Fields",
                user_key,
                {
                    "$select": "Id,Key,Name,EntityId,Dynamic,Required",
                    "$filter": "Dynamic eq true",
                    "$top": "100",
                },
            )
        )
        if not fields:
            print("  Nenhum campo customizado dinâmico retornado.")
        else:
            entity_names = {1: "Contato/Cliente", 2: "Negócio (Deal)"}
            for f in fields:
                ent = f.get("EntityId")
                if ent not in (1, 2):
                    continue
                req_flag = " [OBRIGATÓRIO]" if f.get("Required") else ""
                print(
                    f"  [{entity_names.get(ent, ent)}] FieldId={f.get('Id')} | "
                    f"FieldKey={f.get('Key')} | Nome: {f.get('Name')}{req_flag}"
                )
    except SystemExit:
        print("  (Não foi possível listar /Fields com esse filtro — seguimos sem travar.)")

    print("\n[OK] Mapeamento concluído sem alterar nenhum dado no Ploomes!")


def cmd_buscar(args):
    user_key = load_user_key()
    termo = args.nome.replace("'", "''")
    print(f"Buscando contatos cujo nome contém '{args.nome}'...")
    results = unwrap_items(
        ploomes_request(
            "GET",
            "/Contacts",
            user_key,
            {
                "$filter": f"contains(Name,'{termo}')",
                "$select": "Id,Name,TypeId,Email",
                "$expand": "Phones",
                "$top": "10",
            },
        )
    )
    if not results:
        print("Nenhum contato encontrado (livre para cadastro sem duplicar!).")
        return
    print(f"Encontrados {len(results)} contato(s):")
    for c in results:
        phones = [ph.get("PhoneNumber") for ph in (c.get("Phones") or [])]
        print(f"  Id={c.get('Id')} | {c.get('Name')} | TypeId={c.get('TypeId')} | Telefones={phones}")


def cmd_inspecionar_campo(args):
    user_key = load_user_key()
    fields = unwrap_items(
        ploomes_request(
            "GET",
            "/Fields",
            user_key,
            {"$filter": f"Id eq {args.field_id}"},
        )
    )
    if not fields:
        print(f"Campo FieldId={args.field_id} não encontrado.")
        return

    f = fields[0]
    print("=== Detalhes do Campo ===")
    print(f"  Id:             {f.get('Id')}")
    print(f"  Nome:           {f.get('Name')}")
    print(f"  FieldKey:       {f.get('Key')}")
    print(f"  TypeId:         {f.get('TypeId')}")
    print(f"  Required:       {f.get('Required')}")
    print(f"  Multiple:       {f.get('Multiple')}")
    print(f"  OptionsTableId: {f.get('OptionsTableId')}")

    opt_table_id = f.get("OptionsTableId")
    if opt_table_id:
        print(f"\n=== Opções disponíveis (OptionsTableId={opt_table_id}) ===")
        tables = unwrap_items(
            ploomes_request(
                "GET",
                "/Fields@OptionsTables",
                user_key,
                {"$filter": f"Id eq {opt_table_id}", "$expand": "Options"},
            )
        )
        for t in tables:
            for opt in t.get("Options") or []:
                print(f"  OptionId={opt.get('Id')} | Nome: {opt.get('Name')}")
    else:
        print("\nEsse campo não usa tabela de opções (provavelmente texto livre ou numérico).")


def cmd_testar_lead(args):
    user_key = load_user_key()
    nome_teste = args.nome

    print(f"=== 1. Verificando se '{nome_teste}' já existe ===")
    termo = nome_teste.replace("'", "''")
    existentes = unwrap_items(
        ploomes_request(
            "GET",
            "/Contacts",
            user_key,
            {"$filter": f"Name eq '{termo}'", "$select": "Id,Name", "$top": "5"},
        )
    )

    if existentes:
        contact_id = existentes[0]["Id"]
        print(f"[INFO] Contato de teste já existia! Reutilizando ContactId={contact_id}")
    else:
        print("=== 2. Criando Empresa de teste (POST /Contacts) ===")
        phone_obj = {
            "PhoneNumber": args.telefone,
            "TypeId": args.phone_type_id,
        }
        if args.country_id:
            phone_obj["CountryId"] = args.country_id

        contact_payload = {
            "Name": nome_teste,
            "TypeId": 1,  # 1 = Empresa (PJ)
            "Phones": [phone_obj],
        }
        if args.owner_id:
            contact_payload["OwnerId"] = args.owner_id

        created_contact = unwrap_items(
            ploomes_request("POST", "/Contacts", user_key, payload=contact_payload)
        )
        if not created_contact or not created_contact[0].get("Id"):
            print("[ERRO] Resposta inesperada ao criar contato:", created_contact, file=sys.stderr)
            sys.exit(1)
        contact_id = created_contact[0]["Id"]
        print(f"[OK] Empresa criada! ContactId={contact_id}")

    time.sleep(1.5)

    print("=== 3. Criando Negócio no Funil (POST /Deals) ===")
    deal_payload = {
        "Title": f"[TESTE API] Prospecção - {nome_teste}",
        "ContactId": contact_id,
        "PipelineId": args.pipeline_id,
        "StageId": args.stage_id,
    }
    if args.owner_id:
        deal_payload["OwnerId"] = args.owner_id

    other_props = []
    if args.servico_option_id:
        other_props.append({
            "FieldKey": args.servico_key,
            "IntegerValue": args.servico_option_id,
        })
    elif args.servico_texto:
        other_props.append({
            "FieldKey": args.servico_key,
            "StringValue": args.servico_texto,
        })
    if args.obs_texto:
        other_props.append({
            "FieldKey": args.obs_key,
            "StringValue": args.obs_texto,
        })
    if other_props:
        deal_payload["OtherProperties"] = other_props

    created_deal = unwrap_items(
        ploomes_request("POST", "/Deals", user_key, payload=deal_payload)
    )
    if not created_deal or not created_deal[0].get("Id"):
        print("[ERRO] Resposta inesperada ao criar negócio:", created_deal, file=sys.stderr)
        sys.exit(1)
    deal_id = created_deal[0]["Id"]

    print(f"[OK] Negócio criado! DealId={deal_id}")
    print("\nAbra o Ploomes agora e confira o card no funil escolhido.")
    print("Quando quiser apagar esse registro de teste, rode:")
    print(f"  python scripts/ploomes_test.py limpar --deal-id {deal_id} --contact-id {contact_id}")


def cmd_limpar(args):
    user_key = load_user_key()
    if args.deal_id:
        print(f"Removendo Negócio DealId={args.deal_id}...")
        ploomes_request("DELETE", f"/Deals({args.deal_id})", user_key)
        print("[OK] Negócio removido.")
        time.sleep(1)
    if args.contact_id:
        print(f"Removendo Contato ContactId={args.contact_id}...")
        ploomes_request("DELETE", f"/Contacts({args.contact_id})", user_key)
        print("[OK] Contato removido.")


def main():
    parser = argparse.ArgumentParser(
        description="Teste prático da API v2 do Ploomes para o Commit Jr. Scraper"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_map = sub.add_parser("mapear", help="Somente leitura: lista funis, etapas, usuários e campos customizados")
    p_map.set_defaults(func=cmd_mapear)

    p_fld = sub.add_parser("inspecionar-campo", help="Somente leitura: mostra o tipo e as opções de um campo customizado")
    p_fld.add_argument("--field-id", type=int, required=True, help="FieldId do campo (ex: 53131975)")
    p_fld.set_defaults(func=cmd_inspecionar_campo)

    p_bus = sub.add_parser("buscar", help="Somente leitura: testa busca/deduplicação de contatos por nome")
    p_bus.add_argument("--nome", required=True, help="Parte do nome da empresa para buscar")
    p_bus.set_defaults(func=cmd_buscar)

    p_test = sub.add_parser("testar-lead", help="Cria 1 empresa + 1 negócio fictício de teste no Ploomes")
    p_test.add_argument("--pipeline-id", type=int, required=True, help="PipelineId obtido no comando mapear")
    p_test.add_argument("--stage-id", type=int, required=True, help="StageId obtido no comando mapear")
    p_test.add_argument("--owner-id", type=int, default=None, help="(Opcional) OwnerId do responsável")
    p_test.add_argument("--nome", default="[TESTE API] Clínica Exemplo Commit Jr.", help="Nome da empresa de teste")
    p_test.add_argument("--telefone", default="31999990000", help="Telefone fictício de teste")
    p_test.add_argument("--phone-type-id", type=int, default=1, help="TypeId do telefone (padrão 1)")
    p_test.add_argument("--country-id", type=int, default=0, help="CountryId do telefone (0 ou ID do Brasil na sua conta)")
    p_test.add_argument("--servico-key", default="deal_BB95C8AF-BF00-4887-A940-2E246B54BAAA", help="FieldKey de Serviço de Interesse")
    p_test.add_argument("--servico-option-id", type=int, default=None, help="OptionId de Serviço de Interesse (se for lista)")
    p_test.add_argument("--servico-texto", default=None, help="Texto de Serviço de Interesse (se for texto livre)")
    p_test.add_argument("--obs-key", default="deal_1182A55E-86EC-492F-BD8F-5FF247A46A58", help="FieldKey de Observações")
    p_test.add_argument("--obs-texto", default="Lead de teste enviado via API (Commit Jr. Scraper).", help="Texto para Observações")
    p_test.set_defaults(func=cmd_testar_lead)

    p_del = sub.add_parser("limpar", help="Remove o negócio e o contato fictício criados no teste")
    p_del.add_argument("--deal-id", type=int, default=None, help="ID do negócio de teste")
    p_del.add_argument("--contact-id", type=int, default=None, help="ID do contato de teste")
    p_del.set_defaults(func=cmd_limpar)

    args = parser.parse_args()
    # Evita enviar CountryId=0 se não especificado
    if getattr(args, "cmd", None) == "testar-lead" and args.country_id == 0:
        args.country_id = None
    args.func(args)


if __name__ == "__main__":
    main()
