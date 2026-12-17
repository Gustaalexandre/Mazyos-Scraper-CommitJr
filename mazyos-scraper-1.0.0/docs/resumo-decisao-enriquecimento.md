
# Resumo de Decisão — Enriquecimento de Leads

- **Projeto:** MazyOS Scraper — Commit Jr.
- **Responsável:** Luiz Henrique Santos Dias
- **Data:** 17/12/2026
- **Branch:** `feat/lead-enrichment`

---

## 1. Contexto

Foi realizada uma investigação sobre alternativas para automatizar o enriquecimento dos leads coletados pelo MazyOS Scraper, com foco na identificação de perfis de Instagram e na obtenção de dados cadastrais empresariais.

O objetivo foi avaliar a viabilidade técnica, a qualidade dos resultados, as limitações e o consumo das APIs externas, considerando as necessidades da equipe comercial da Commit Jr.

## 2. Resultados principais

A pesquisa inicial foi realizada com empresas do segmento odontológico em Ipatinga/MG.

| Indicador | Resultado |
|---|---:|
| Empresas coletadas | 32 |
| Instagram identificado originalmente | 1 |
| Empresas com perfis candidatos encontrados pela Serper | 30 |
| Cobertura da identificação de Instagram | 96,88% |
| Perfis validados manualmente | 5 |
| Correspondências positivas na amostra validada | 5 |
| Empresas testadas na automação com Econodata | 5 |
| Correspondências de alta confiança na amostra da Econodata | 1 |
| Registros originais preservados | 32 |

Os resultados positivos da validação manual referem-se exclusivamente à amostra analisada, não representando uma garantia de precisão sobre toda a base coletada.

## 3. Avaliação das alternativas

### 3.1. Serper API

A Serper apresentou resultados promissores para a identificação automatizada de perfis de Instagram.

**Vantagens:**

- Facilidade de integração;
- Possibilidade de pesquisar empresas por nome e cidade;
- Retorno estruturado em JSON;
- Possibilidade de realizar consultas alternativas;
- Boa cobertura na amostra analisada.

**Limitações:**

- Dependência da indexação dos perfis pelo Google;
- Possibilidade de resultados incorretos;
- Retorno de links de publicações e reels;
- Necessidade de validação complementar;
- Consumo de créditos por consulta.

**Recomendação:** manter a Serper como alternativa experimental para a identificação de perfis de Instagram, com controle de consultas e reaproveitamento de resultados.

### 3.2. BrasilAPI

A BrasilAPI apresentou potencial para a obtenção de informações cadastrais das empresas quando o CNPJ já é conhecido.

**Vantagens:**

- Disponibilização de informações cadastrais;
- Consulta de situação empresarial;
- Identificação de razão social, porte e atividade econômica;
- Possibilidade de complementar e validar dados empresariais.

**Limitações:**

- Necessidade de identificar previamente o CNPJ;
- Respostas HTTP 403 e 429 durante os testes;
- Automação das consultas não validada com sucesso.

**Recomendação:** manter a BrasilAPI como alternativa complementar em investigação, sem depender exclusivamente dela até que a viabilidade do acesso automatizado seja avaliada.

### 3.3. Econodata

A Econodata demonstrou viabilidade técnica para identificar e enriquecer registros empresariais.

**Vantagens:**

- Retorno estruturado de informações empresariais;
- Identificação de possíveis CNPJs;
- Possibilidade de simular o consumo de tokens;
- Disponibilização de informações cadastrais detalhadas.

**Limitações:**

- Consumo de tokens;
- Possibilidade de correspondências incorretas;
- Baixa precisão em determinadas buscas por nome;
- Necessidade de validação complementar;
- Possibilidade de consumir tokens sem obter resultados úteis.

Na amostra de cinco empresas, somente uma apresentou correspondência de alta confiança.

**Recomendação:** utilizar a Econodata de maneira seletiva, caso sua adoção seja aprovada pela equipe, evitando consultas indiscriminadas para todos os leads.

## 4. Análise de consumo

| Teste | Consumo registrado |
|---|---:|
| Execução final do enriquecimento de Instagram | 37 créditos Serper |
| Primeiro teste real da Econodata | 1.110 tokens |
| Enriquecimento empresarial de cinco empresas | 3.105 tokens |
| Total de tokens registrados nos testes da Econodata | 4.215 tokens |
| Validação manual dos cinco perfis | 0 créditos ou tokens |

O consumo informado para a Serper corresponde à execução final do enriquecimento, sem contabilizar todos os testes exploratórios anteriores.

Os tokens da Econodata não representam diretamente valores monetários. A avaliação financeira depende das condições comerciais disponibilizadas pelo fornecedor.

## 5. Estratégia proposta

Recomenda-se avaliar uma arquitetura híbrida, utilizando as fontes de informação de forma complementar.

```mermaid
flowchart TD
    A[Google Maps Scraper] --> B[Dados iniciais das empresas]
    B --> C[Identificação de Instagram com Serper]
    C --> D[Investigação de CNPJ]
    D --> E[Consulta cadastral quando disponível]
    E --> F[Validação dos dados]
    F --> G[Qualificação dos leads]
    G --> H[Integração com Ploomes]
```

A proposta busca reduzir chamadas desnecessárias a serviços externos, preservar os dados coletados originalmente e melhorar a confiabilidade das informações encaminhadas ao Comercial.

Sempre que possível, devem ser reaproveitados dados já disponíveis antes da realização de novas consultas.

## 6. Decisão recomendada

A recomendação, nesta etapa de Discovery, é:

1. Preservar o MazyOS Scraper como ferramenta inicial de coleta.
2. Manter a Serper como opção experimental para enriquecimento de Instagram.
3. Investigar alternativas para identificar CNPJs com maior precisão.
4. Avaliar a BrasilAPI como fonte complementar.
5. Utilizar a Econodata seletivamente, caso exista aprovação para sua adoção.
6. Validar os dados antes de encaminhá-los ao CRM.
7. Evitar a contratação de serviços externos antes da definição do fluxo operacional e da análise dos custos.

Essa recomendação não representa uma decisão definitiva de arquitetura, devendo ser discutida com os responsáveis pelo projeto.

## 7. Pendências

- Definição do fluxo completo de prospecção;
- Avaliação dos custos operacionais;
- Validação de perfis adicionais;
- Melhoria dos critérios de correspondência empresarial;
- Parametrização dos scripts experimentais;
- Definição da estratégia de armazenamento e reaproveitamento dos dados;
- Avaliação da integração definitiva com o Ploomes;
- Testes em outros nichos e localidades.

## 8. Conclusão

Os resultados demonstraram que a automação do enriquecimento de leads é tecnicamente viável e possui potencial para reduzir atividades manuais da equipe comercial.

Entretanto, a adoção definitiva das APIs externas deve considerar não apenas a disponibilidade dos dados, mas também a precisão, a estabilidade, o consumo de recursos e os custos operacionais.

A implementação desenvolvida constitui uma prova de conceito para apoiar as próximas decisões relacionadas à evolução do MazyOS Scraper.
