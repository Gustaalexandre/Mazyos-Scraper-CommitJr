# Decisão — Integração Buscador de Leads (Commit Jr.) × Ploomes

**Objetivo:** Definir a forma mais simples de conectar o buscador de empresas do Google Maps ao Ploomes **sem mexer no sistema atual da Commit Jr.**

---

## 1. Comparativo das Opções

| Opção | Complexidade | Tempo | Prós | Contras | Decisão |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Buscador separado + Planilha → Ploomes** | Muito baixa | Horas | Zero risco; não precisa de API Key; comercial revisa antes de subir; o Ploomes detecta duplicados no upload. | Manual (baixar e importar); importar Clientes não cria o card no funil automaticamente sem uma 2ª etapa. | Backup |
| **2. Buscador separado + Botão/Script via API do Ploomes** | Baixa / Média | 1–3 dias | 1 clique envia leads qualificados; cria **Empresa + Card no funil/etapa certos**; deduplicação automática; não mexe no sistema da Commit. | Exige Usuário de Integração (`User-Key`), mapear IDs de funil/campos e respeitar limite de 120 req/min. | **Escolhida agora** |
| **3. Buscador + n8n / Make → API do Ploomes** | Baixa / Média | 1–2 dias | Regras de qualificação visuais (fácil alterar sem mexer em código); controle nativo de fila e retries; facilita novos canais depois. | Mais uma ferramenta para hospedar e manter. | **Evolução futura** |
| **4. CRM próprio no futuro** | Muito alta | Meses | Controle total de regras e zero custo de licença. | Alto custo de desenvolvimento e manutenção (rotatividade de EJ); desvia foco de projetos de clientes. | **Não fazer agora** |

---

## 2. Decisão Escolhida

* **Curto prazo — Opção 2 (API direta com motor em Python):** manter o buscador rodando separado do sistema atual da Commit Jr. e enviar os leads selecionados direto para a API v2 do Ploomes através de um script Python acionado pelo botão da interface. Assim, toda a lógica comercial fica fácil de ajustar em Python, sem tocar no sistema atual da EJ e sem precisar recompilar o buscador.
* **Médio prazo — Evolução para Opção 3 (n8n / Make):** depois que o fluxo comercial estiver validado, a mesma integração pode ser movida para um fluxo visual (n8n/Make), dando autonomia para ajustar filtros e adicionar notificações.
* **CRM próprio — Descartado por hora:** só será reavaliado no futuro caso o Ploomes vire gargalo financeiro ou funcional após a prospecção estar madura.

---

## 3. O que Já Foi Testado e Validado

Foi construída e validada uma prova de conceito real conectada ao Ploomes da Commit Jr.:

* **Personalização do buscador:** interface adaptada com a identidade visual e logo da Commit Jr.
* **Conexão real com a API do Ploomes:** criação de Usuário de Integração (sem custo adicional de licença) e autenticação via `User-Key` salva localmente em `.env`.
* **Mapeamento automático da conta:** identificação do funil **`Vendas`**, da 1ª etapa do Kanban (**`Leads`**) e dos campos personalizados, incluindo o campo obrigatório **`Serviço de Interesse`** (preenchido automaticamente conforme a empresa já possua site ou não) e **`Observações`**.
* **Seleção + qualificação em Python:** adicionados checkboxes de seleção de clientes na tabela e o botão **Enviar pro Ploomes**, que aciona um script em Python (`scripts/ploomes_qualify.py`) com regra de teste de qualificação:
  * **Nota `< 4,8 ★` (ou sem nota):** subida negada automaticamente com feedback na tela.
  * **Nota `≥ 4,8 ★`:** verifica duplicidade, cadastra a empresa no Ploomes e cria o card na 1ª fase do funil (**`Vendas → Leads`**), respeitando o limite de requisições da API (120 req/min).
