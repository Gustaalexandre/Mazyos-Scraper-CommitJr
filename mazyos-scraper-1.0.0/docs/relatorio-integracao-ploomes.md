# Relatório de Decisão — Integração Buscador de Leads (Commit Jr.) × Ploomes

> **Objetivo da Task:** Definir a forma mais simples, segura e escalável de conectar o buscador de empresas do Google Maps (**Commit Jr. Scraper**) ao CRM **Ploomes**, **sem modificar o sistema atual da Commit Jr.**

---

## 1. Resumo Executivo da Decisão

| Item | Definição |
| :--- | :--- |
| **Decisão Imediata (Curto Prazo)** | **Opção 2 — Buscador separado integrado diretamente via API do Ploomes** (botão/script ponte rodando fora do sistema atual da Commit Jr.). |
| **Evolução Planejada (Médio Prazo)** | **Opção 3 — Orquestração via n8n / Make**, consumindo a API do buscador e disparando para a API do Ploomes com regras visuais ajustáveis pelo time comercial. |
| **CRM Próprio (Longo Prazo)** | **Descartado no momento.** Só será reavaliado se o Ploomes se tornar gargalo financeiro ou funcional após a operação de prospecção estar madura e validada. |
| **Impacto no Sistema Atual da Commit** | **Zero.** Toda a operação roda de forma independente e isolada. |

---

## 2. Comparativo das Opções Avaliadas

| Opção | Complexidade | Tempo Estimado | Prós | Contras | Decisão |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Buscador separado + Planilha → Ploomes** | Muito baixa | Horas | Zero risco; não exige API Key; comercial revisa antes de subir; o Ploomes detecta duplicados no upload (`.xlsx`). | Processo manual (baixar e importar); importar Clientes não abre automaticamente o Negócio (`Deal`) no funil sem uma 2ª importação. | Contingência / backup |
| **2. Buscador separado + Botão/Script via API do Ploomes** | Baixa / Média | 1–3 dias | 1 clique envia leads já qualificados; cria **Empresa + Negócio no funil/etapa certos**; deduplicação automática via API; não mexe no sistema da Commit. | Exige criar Usuário de Integração (`User-Key`), mapear IDs de funil/campos e respeitar o limite de 120 req/min. | **Escolhida agora** |
| **3. Buscador + n8n / Make → API do Ploomes** | Baixa / Média | 1–2 dias | Regras de qualificação visuais (fácil alterar filtros sem recompilar código); controle nativo de fila, logs e retries; facilita ligar WhatsApp/Slack/e-mail no futuro. | Mais uma ferramenta/serviço para hospedar e manter. | **Evolução planejada** |
| **4. CRM próprio no futuro** | Muito alta | Meses | Controle total das regras, zero custo de licença, potencial projeto interno. | Alto custo de desenvolvimento e manutenção (especialmente com rotatividade de EJ); desvia foco de projetos de clientes e recria recursos prontos do Ploomes. | **Não fazer agora** |

---

## 3. Arquitetura da Solução (Atual e Evolução)

```mermaid
flowchart LR
    subgraph Atual["Fase Atual — Opção 2 (API Direta)"]
        S1["Commit Jr. Scraper (Local / Isolado)"] --> B1["Ponte Backend (Go ou Script Python)"]
        B1 -->|"Regras + Deduplicação"| P1["API v2 Ploomes (public-api2.ploomes.com)"]
    end

    subgraph Evolucao["Evolução — Opção 3 (Orquestração Visual)"]
        S2["Commit Jr. Scraper (GET /api/v1/jobs/id/places)"] --> N1["n8n / Make (Webhook + Fila + Regras)"]
        N1 -->|"POST /Contacts + POST /Deals"| P2["API v2 Ploomes"]
        N1 -.->|"Opcional futuro"| A1["Notificações (Discord / Slack / WhatsApp)"]
    end

    C["Sistema Atual da Commit Jr."] -.-x|"Sem acoplamento"| Atual
```

### Por que a transição da Opção 2 para a Opção 3 é natural?
O Commit Jr. Scraper já possui uma API REST interna pronta (`/api/v1/jobs/{id}/places`).
* Na **Opção 2**, construímos e validamos o contrato exato de campos, deduplicação e regras de qualificação falando direto com a API do Ploomes.
* Na **Opção 3**, basta apontar o envio do buscador para um **Webhook do n8n/Make** em vez de chamar o Ploomes diretamente — reaproveitando exatamente os mesmos IDs (`PipelineId`, `StageId`, `OtherProperties`) e a mesma lógica já validada, mas ganhando flexibilidade visual para o time comercial ajustar regras ou adicionar novos canais (como alertas no Discord/Slack ou enriquecimento de dados).

---

## 4. Especificação Técnica — API v2 do Ploomes

A API do Ploomes segue **REST + OData v4** (documentação oficial: https://developers.ploomes.com/).

* **URL Base:** `https://public-api2.ploomes.com` *(também aceita `https://api2.ploomes.com`)*
* **Autenticação:** Cabeçalho `User-Key` gerado em **Administração → Usuários de integração**.
  ```http
  User-Key: SUA_USER_KEY_AQUI
  Content-Type: application/json
  ```
* **Rate Limit:** **120 requisições por minuto por conta** (somando todas as integrações). Exceder esse teto retorna `HTTP 429 Too Many Requests`.
* **Ritmo seguro de envio:** Como cada lead consome ~3 chamadas (verificar duplicidade + criar `Contact` + criar `Deal`), o script deve manter intervalo de **1,5s a 2s por lead** (~30–40 leads/min) e *retry* automático em caso de `429`.
* **Segurança da `User-Key`:** Nunca coloque a chave diretamente no código JavaScript do navegador (frontend). Ela deve ficar exclusivamente no backend (variável de ambiente `.env` no servidor Go, script Python ou credenciais criptografadas do n8n).

### Fluxo por Lead (Sequência de Chamadas)

```mermaid
sequenceDiagram
    participant Script as Script / Backend Ponte
    participant Ploomes as API Ploomes (public-api2.ploomes.com)

    Script->>Ploomes: 1. GET /Contacts?$filter=Name eq '...'&$select=Id,Name&$top=5
    alt Empresa já existe
        Ploomes-->>Script: Retorna Id existente (evita duplicação)
    else Empresa nova
        Script->>Ploomes: 2. POST /Contacts (TypeId=1, Phones, Email, OtherProperties)
        Ploomes-->>Script: Retorna novo ContactId
    end
    Script->>Ploomes: 3. POST /Deals (ContactId, PipelineId, StageId, Title)
    Ploomes-->>Script: Retorna DealId criado no funil
```

### Exemplos de Payload

**1. Criar Empresa (`POST /Contacts`)** — `TypeId: 1` = Empresa (PJ) | `TypeId: 2` = Pessoa (PF)
```json
{
  "Name": "Clínica Exemplo LTDA",
  "TypeId": 1,
  "CountryId": 1,
  "Email": "contato@clinicaexemplo.com.br",
  "Phones": [
    {
      "PhoneNumber": "31999998888",
      "TypeId": 1
    }
  ],
  "OtherProperties": [
    {
      "FieldKey": "contact_chave_campo_customizado",
      "StringValue": "https://maps.google.com/..."
    }
  ]
}
```

**2. Criar Negócio no Funil (`POST /Deals`)**
```json
{
  "Title": "Prospecção Site - Clínica Exemplo LTDA",
  "ContactId": 12345678,
  "PipelineId": 2,
  "StageId": 5,
  "OtherProperties": [
    {
      "FieldKey": "deal_chave_nicho",
      "StringValue": "Dentista - Sem Site"
    }
  ]
}
```

---

## 5. Passo a Passo para o Teste Prático

Siga esta ordem para testar a integração real com total segurança (sem risco de bagunçar a base oficial do Ploomes):

### Etapa 1 — Obter acesso de integração no Ploomes
1. Acesse o Ploomes com uma conta **Administradora**.
2. Vá em **Administração → Usuários de integração**.
3. Crie um usuário dedicado (ex.: `Integracao Buscador Commit`).
4. Copie a **`User-Key`** gerada e guarde em local seguro (não suba em repositórios Git).

### Etapa 2 — Mapear os IDs reais da conta da Commit Jr. (somente leitura)
Antes de criar qualquer registro, rode consultas `GET` (sem alterar nada no CRM) para descobrir os IDs reais da conta:
* `GET https://public-api2.ploomes.com/Deals@Pipelines?$select=Id,Name` → anote o **`PipelineId`** do funil de prospecção.
* `GET https://public-api2.ploomes.com/Deals@Stages?$select=Id,Name,PipelineId` → anote o **`StageId`** da primeira etapa do funil.
* `GET https://public-api2.ploomes.com/Users?$select=Id,Name` → anote o **`OwnerId`** caso queira definir um responsável padrão.
* `GET https://public-api2.ploomes.com/Fields?$select=Id,Key,Name,EntityId` → anote as `FieldKey` dos campos personalizados que desejar preencher (se houver).

### Etapa 3 — Teste controlado com 1 único lead fictício
1. Execute um `POST /Contacts` criando uma empresa claramente marcada como teste (ex.: `"[TESTE API] Clínica Exemplo"`).
2. Confirme no painel do Ploomes que a empresa apareceu com telefone e campos preenchidos corretamente.
3. Execute um `POST /Deals` vinculado ao `ContactId` retornado, no `PipelineId` e `StageId` anotados na Etapa 2.
4. Confirme o card no funil do Ploomes e, após validar, exclua o registro de teste.

### Etapa 4 — Conectar ao Commit Jr. Scraper (Opção 2)
Com o teste validado:
1. Definir as regras de qualificação dos leads (ex.: *sem site*, *WhatsApp válido*, *nota mínima*, *avaliações mínimas*).
2. Adicionar o endpoint/script ponte com a `User-Key` em variável de ambiente, deduplicação automática e pausa de ~1,5s–2s entre envios.
3. Adicionar o botão **"Enviar para o Ploomes"** no painel do Commit Jr. Scraper com feedback visual (enviados, ignorados por duplicidade, erros).

### Etapa 5 — Evolução futura para n8n / Make (Opção 3)
Quando o comercial quiser autonomia para alterar regras, rodar envios agendados ou conectar outros canais (Discord, WhatsApp, planilhas de acompanhamento), migrar a ponte para um fluxo visual no **n8n/Make** mantendo o mesmo mapeamento de campos validado na Etapa 2.
