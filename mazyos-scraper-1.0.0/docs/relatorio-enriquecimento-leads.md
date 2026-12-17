
# Relatório Técnico — Enriquecimento de Leads

- **Projeto:** MazyOS Scraper — Commit Jr.
- **Responsável:** Luiz Henrique Santos Dias
- **Data:** 17/12/2026
- **Branch:** `feat/lead-enrichment`

---

## 1. Objetivo

Este trabalho tem como objetivo investigar a viabilidade técnica da automação do enriquecimento de leads coletados pelo MazyOS Scraper, buscando complementar as informações obtidas pelo Google Maps com perfis de Instagram e dados cadastrais empresariais.

A proposta é reduzir o tempo gasto pela equipe comercial na prospecção manual, melhorar a qualidade das informações coletadas e disponibilizar dados mais completos para as etapas posteriores de qualificação e integração com o CRM Ploomes.

O desenvolvimento foi realizado em caráter experimental, como parte da etapa de Discovery do projeto.

---

## 2. Escopo da atividade

As atividades realizadas foram:

- Configuração e execução local do MazyOS Scraper;
- Coleta de empresas reais na região de Ipatinga/MG;
- Validação da exportação de dados em JSON;
- Investigação da automação da busca de perfis de Instagram;
- Integração experimental com a API Serper;
- Investigação da BrasilAPI;
- Integração experimental com a API Econodata;
- Análise do consumo de créditos e tokens;
- Consolidação dos dados coletados;
- Validação manual de uma amostra dos resultados;
- Verificação da integridade dos dados originais.

---

## 3. Tecnologias utilizadas

| Tecnologia | Finalidade |
|---|---|
| Go | Execução da aplicação original |
| Python | Desenvolvimento dos scripts de enriquecimento |
| Google Maps Scraper | Coleta inicial de empresas |
| Serper API | Pesquisa automatizada de perfis de Instagram e investigação de CNPJs |
| BrasilAPI | Consulta de dados cadastrais por CNPJ |
| Econodata API | Identificação e enriquecimento empresarial |
| JSON | Armazenamento e intercâmbio dos dados |
| Git e GitHub | Versionamento e colaboração |
| Visual Studio Code | Ambiente de desenvolvimento |

Os scripts desenvolvidos utilizam bibliotecas nativas do Python, como `json`, `urllib`, `pathlib`, `datetime` e `getpass`.

---

## 4. Fluxo da solução

O fluxo experimental desenvolvido foi organizado da seguinte forma:

```mermaid
flowchart TD
    A[Google Maps Scraper] --> B[API local do Scraper]
    B --> C[Coleta dos dados em JSON]
    C --> D[Enriquecimento de Instagram com Serper]
    D --> E[JSON com perfis candidatos]
    E --> F[Enriquecimento empresarial com Econodata]
    F --> G[JSON consolidado]
    G --> H[Validação manual]
    H --> I[Leads para análise comercial]
```

A BrasilAPI foi investigada como alternativa complementar para consultas cadastrais quando o CNPJ da empresa já é conhecido.

A integração com o Ploomes não faz parte da implementação realizada nesta atividade.

---

## 5. Configuração do ambiente

O ambiente de desenvolvimento utilizado foi:

- Windows;
- Go 1.27.5;
- Python 3.12.10;
- Git;
- Visual Studio Code.

Foi utilizado o repositório disponibilizado por Gustavo Alexandre, preservando a implementação existente.

Para evitar alterações diretas na branch principal, foi criada uma branch específica:

```bash
git switch -c feat/lead-enrichment
```

As funcionalidades de enriquecimento foram desenvolvidas em scripts independentes, sem necessidade de modificar o funcionamento original do buscador ou da integração com o Ploomes.

---

## 6. Coleta inicial de empresas

Foi realizada uma pesquisa no MazyOS Scraper utilizando os seguintes parâmetros:

| Parâmetro | Valor |
|---|---|
| Nicho | Dentistas e clínicas odontológicas |
| Cidade | Ipatinga/MG |
| Raio de busca | 5 km |
| Limite de tempo | 10 minutos |
| Empresas coletadas | 32 |
| Identificador da pesquisa | 3921927e-8d50-4995-a1c6-0b28f2187092 |

A consulta retornou informações como:

- Nome da empresa;
- Endereço;
- Telefone;
- Site;
- Avaliação no Google;
- Quantidade de avaliações;
- Categoria;
- Bairro;
- Cidade;
- Coordenadas geográficas;
- Link do Google Maps;
- E-mails, quando disponíveis.

A quantidade de empresas coletadas foi superior à amostra inicial de aproximadamente 20 empresas solicitada para o teste.

---

## 7. Validação da API local

A exportação dos dados foi validada por meio da rota:

```http
GET /api/v1/jobs/{id}/places
```

Exemplo utilizado:

```http
GET http://localhost:8080/api/v1/jobs/3921927e-8d50-4995-a1c6-0b28f2187092/places
```

A API retornou os 32 registros em formato JSON.

Essa validação demonstrou que é possível utilizar os resultados do Scraper como entrada para processos externos de enriquecimento, sem depender exclusivamente da interface gráfica ou da exportação de planilhas.

---

## 8. Enriquecimento de Instagram

### 8.1. Identificação inicial

Inicialmente, foi desenvolvido um script para identificar links do Instagram existentes no campo `website` dos registros coletados.

Arquivo:

```text
scripts/instagram_enrichment.py
```

Resultado inicial:

| Indicador | Quantidade |
|---|---:|
| Empresas coletadas | 32 |
| Instagram identificado diretamente | 1 |
| Empresas que necessitavam de investigação | 31 |

Esse resultado demonstrou que a coleta original do Google Maps não era suficiente para identificar a presença das empresas no Instagram.

### 8.2. Integração com a Serper API

A Serper foi utilizada para automatizar pesquisas no Google a partir do nome e da localização das empresas.

Exemplo de consulta:

```text
site:instagram.com "Dental Clínica" Ipatinga
```

Foi desenvolvido inicialmente um script isolado para verificar o funcionamento da API:

```text
scripts/serper_test.py
```

Após a validação da comunicação com a API, a busca foi integrada ao script `instagram_enrichment.py`.

### 8.3. Estratégia de pesquisa

A estratégia adotada contempla:

- Identificação de links de Instagram já existentes;
- Normalização do nome das empresas;
- Pesquisa utilizando nome e cidade;
- Utilização de consultas alternativas;
- Filtragem de links de publicações e reels;
- Identificação de possíveis perfis empresariais;
- Reaproveitamento de resultados anteriormente coletados;
- Controle da quantidade de consultas;
- Exportação dos resultados em JSON.

Os perfis encontrados automaticamente são tratados como candidatos, pois a presença de um resultado na pesquisa não garante sua correspondência com a empresa original.

### 8.4. Resultados

| Indicador | Quantidade |
|---|---:|
| Empresas analisadas | 32 |
| Instagram identificado originalmente | 1 |
| Empresas com perfis candidatos | 30 |
| Empresas sem candidato encontrado | 1 |
| Cobertura da identificação | 96,88% |

Na execução final, foram reaproveitados cinco resultados anteriores e pesquisadas externamente outras 26 empresas, totalizando 37 chamadas à Serper e 37 créditos informados pela API.

Esse consumo se refere à execução final, não incluindo os testes exploratórios anteriores.

O resultado demonstra potencial para automatizar a identificação de perfis de Instagram, mas não representa uma taxa de precisão de 96,88%.

---

## 9. Investigação da BrasilAPI

A BrasilAPI foi investigada como alternativa para obtenção de informações cadastrais de empresas brasileiras.

Foi utilizada a rota:

```http
GET https://brasilapi.com.br/api/cnpj/v1/{cnpj}
```

Para testar a integração, foi criado o arquivo:

```text
scripts/brasilapi_test.py
```

Entre os dados disponibilizados pela API estão:

- CNPJ;
- Razão social;
- Nome fantasia;
- Situação cadastral;
- Porte empresarial;
- Capital social;
- Data de abertura;
- Atividade econômica;
- Endereço cadastral.

### 9.1. Consulta bem-sucedida

Foi consultado o CNPJ da Dental Clínica:

```text
63.167.323/0001-94
```

Foram identificadas as seguintes informações:

| Campo | Resultado |
|---|---|
| Nome fantasia | Dental Clínica Ipatinga |
| Município | Ipatinga |
| Situação cadastral | Ativa |
| Porte | Microempresa |
| Capital social | R$ 90.000,00 |
| Atividade econômica | Atividade odontológica |
| Endereço | Avenida Simon Bolívar, 1038 |

O endereço cadastral apresentou correspondência com o endereço coletado pelo Scraper.

### 9.2. Limitações identificadas

Durante os testes, foram observados:

- Necessidade de conhecer previamente o CNPJ;
- Limitações na quantidade de requisições;
- Respostas HTTP 429;
- Respostas HTTP 403;
- Bloqueio de algumas requisições automatizadas.

Embora tenham ocorrido consultas bem-sucedidas pelo navegador, o funcionamento automatizado por meio do script Python não foi validado com sucesso durante os testes.

Dessa forma, a BrasilAPI apresenta potencial como fonte complementar, mas sua adoção depende da avaliação das condições de acesso e estabilidade das consultas automatizadas.

---

## 10. Integração com a Econodata

A API Econodata foi investigada como alternativa para identificação e enriquecimento cadastral das empresas coletadas.

Foi utilizada a rota:

```http
POST https://api.econodata.com.br/v4/companies/match
```

Inicialmente, foi desenvolvido o arquivo:

```text
scripts/econodata_test.py
```

Esse script permite:

- Autenticação utilizando uma chave de API;
- Pesquisa de correspondências empresariais;
- Simulação de consumo;
- Consulta mediante confirmação do usuário;
- Identificação dos tokens debitados.

Após a validação inicial, foi desenvolvido o script:

```text
scripts/company_enrichment.py
```

### 10.1. Primeiro teste

O primeiro teste foi realizado com a empresa NobreDent Odontologia.

| Campo | Resultado |
|---|---|
| CNPJ | 17.751.152/0001-29 |
| Razão social | Nobredent Odontologia LTDA |
| Município | Ipatinga |
| Situação cadastral | Ativa |
| Confiança informada pela API | 100% |
| Tokens consumidos | 1.110 |

O endereço cadastral apresentou correspondência com o endereço coletado pelo Scraper.

### 10.2. Simulação de consumo

A seleção de campos específicos foi investigada como alternativa para reduzir o consumo de tokens.

| Consulta | Tokens |
|---|---:|
| Consulta inicial com cadastro completo | 1.110 |
| Estimativa com campos selecionados | 1.065 |
| Redução estimada | 45 |

A segunda consulta foi apenas simulada, sem consumo de tokens.

### 10.3. Automação do enriquecimento empresarial

Foi implementado um processo para:

1. Ler o JSON contendo as empresas e os perfis de Instagram;
2. Selecionar uma amostra de cinco empresas;
3. Simular o consumo de tokens;
4. Verificar a estimativa em relação ao limite configurado;
5. Solicitar confirmação antes das consultas reais;
6. Consultar a Econodata;
7. Armazenar os candidatos encontrados;
8. Exportar um novo JSON consolidado.

O limite configurado funciona como controle experimental de consumo estimado, não como garantia de um teto absoluto de cobrança.

### 10.4. Resultados da amostra

| Empresa | Maior confiança | Tokens debitados |
|---|---:|---:|
| OdontoCompany — Canaã | Sem correspondência | 0 |
| Dental Clínica | 9,03% | 1.025 |
| Vitale Clínica Odontológica | Sem correspondência | 0 |
| OdontoCompany — Cidade Nobre | 100% | 1.055 |
| SM Odontologia | 15,16% | 1.025 |
| Total | — | 3.105 |

A execução encontrou 11 CNPJs candidatos distribuídos entre três empresas.

Somente uma empresa apresentou uma correspondência de alta confiança acompanhada de dados cadastrais detalhados.

As outras correspondências permaneceram pendentes de validação.

### 10.5. Limitações identificadas

A pesquisa utilizando apenas o nome da empresa e o estado apresentou limitações importantes:

- Baixa confiança em empresas com nomes genéricos;
- Possibilidade de correspondências com outros estabelecimentos;
- Ausência de correspondências para algumas empresas;
- Dados cadastrais incompletos para candidatos;
- Consumo de tokens mesmo em resultados de baixa confiança;
- Necessidade de validação complementar.

Durante a investigação, foi identificado que a SM Odontologia possuía um CNPJ compatível com o endereço original, embora esse candidato tivesse recebido uma pontuação de confiança de apenas 4,44%.

Esse resultado demonstra que a pontuação informada pela API não deve ser utilizada isoladamente para determinar a validade das correspondências.

---

## 11. Consolidação dos dados

Os resultados do enriquecimento foram incorporados ao JSON sem remover os campos originais.

Foram adicionadas duas estruturas:

```json
{
  "instagram_enrichment": {
    "source": "serper",
    "status": "pending_validation",
    "candidates": []
  },
  "company_enrichment": {
    "source": "econodata",
    "status": "not_searched",
    "candidates": []
  }
}
```

A separação dessas estruturas permite identificar a origem dos dados, acompanhar o estado de cada enriquecimento e preservar as informações coletadas originalmente pelo Scraper.

### 11.1. Status utilizados

| Status | Significado |
|---|---|
| `original_link` | Link identificado diretamente nos dados originais |
| `pending_validation` | Candidato encontrado, aguardando validação |
| `validated` | Perfil de Instagram validado manualmente |
| `not_found` | Nenhum candidato encontrado |
| `not_searched` | Consulta ainda não realizada |
| `error` | Erro durante a consulta |

---

## 12. Validação manual

Foi desenvolvido o arquivo:

```text
scripts/validate_enrichment.py
```

O objetivo desse script é registrar as validações realizadas manualmente e suas respectivas evidências, sem realizar novas chamadas às APIs.

Foram verificadas cinco empresas:

| Empresa | Perfil | Resultado |
|---|---|---|
| OdontoCompany — Canaã | @odontocompanyipatinga | Validado |
| Dental Clínica | @dentalclinicaipatinga | Validado |
| Vitale Clínica | @vitale.clinica.odontologica | Validado |
| OdontoCompany — Cidade Nobre | @odontocompanycidadenobre | Validado |
| SM Odontologia | @odontologiasm_ | Validado |

A validação considerou informações como:

- Nome da empresa;
- Cidade;
- Endereço;
- Telefone;
- WhatsApp;
- Site;
- Identificação da unidade.

Os critérios variaram conforme as informações disponíveis em cada perfil.

### 12.1. Resultado da validação

| Indicador | Quantidade |
|---|---:|
| Perfis avaliados manualmente | 5 |
| Perfis considerados correspondentes | 5 |
| Precisão observada na amostra | 100% |
| Candidatos pendentes de validação | 25 |
| Instagram original | 1 |
| Empresa sem candidato | 1 |

A precisão de 100% refere-se exclusivamente à amostra de cinco empresas analisadas e não pode ser generalizada para todos os registros ou para outros nichos.

---

## 13. Integridade dos dados

Foi realizada uma comparação entre o JSON original do Scraper, o JSON enriquecido com Instagram e o JSON consolidado com dados empresariais.

| Verificação | Resultado |
|---|---|
| Estrutura JSON válida | Aprovado |
| Preservação dos 32 registros | Aprovado |
| Preservação dos dados originais | Aprovado |
| Preservação dos dados de Instagram | Aprovado |
| Preservação da ordem dos registros | Aprovado |
| Duplicidade de links do Google Maps | Nenhuma |
| Inclusão dos campos de enriquecimento | Aprovado |

O processo de enriquecimento demonstrou ser capaz de complementar os registros sem modificar os dados originais analisados.

---

## 14. Arquivos desenvolvidos

| Arquivo | Responsabilidade |
|---|---|
| `instagram_enrichment.py` | Identificação e pesquisa automatizada de Instagram |
| `serper_test.py` | Validação da comunicação com a Serper |
| `brasilapi_test.py` | Investigação da consulta cadastral por CNPJ |
| `econodata_test.py` | Teste de correspondências e simulação de consumo |
| `company_enrichment.py` | Enriquecimento empresarial automatizado |
| `validate_enrichment.py` | Registro das validações manuais |
| `.gitignore` | Exclusão de arquivos temporários do Python do versionamento |

---

## 15. Instruções de execução

Os comandos abaixo consideram a execução a partir da raiz do repositório.

### 15.1. Testar a Serper

```bash
python mazyos-scraper-1.0.0/scripts/serper_test.py
```

### 15.2. Executar o enriquecimento de Instagram

Com o Scraper em execução na porta 8080:

```bash
python mazyos-scraper-1.0.0/scripts/instagram_enrichment.py 3921927e-8d50-4995-a1c6-0b28f2187092
```

O identificador apresentado corresponde à pesquisa realizada durante os testes e deve ser substituído pelo identificador de uma pesquisa disponível na instalação local.

### 15.3. Testar a BrasilAPI

```bash
python mazyos-scraper-1.0.0/scripts/brasilapi_test.py 63167323000194
```

### 15.4. Testar a Econodata

```bash
python mazyos-scraper-1.0.0/scripts/econodata_test.py
```

### 15.5. Executar o enriquecimento empresarial

```bash
python mazyos-scraper-1.0.0/scripts/company_enrichment.py
```

### 15.6. Registrar as validações manuais

```bash
python mazyos-scraper-1.0.0/scripts/validate_enrichment.py
```

### 15.7. Arquivos de saída

Os arquivos JSON foram armazenados localmente na pasta:

```text
%USERPROFILE%\MazyOS-testes\
```

Os scripts experimentais de enriquecimento empresarial e validação utilizam nomes de arquivos de entrada específicos dos testes realizados. Para reproduzir o fluxo com outras pesquisas, é necessário ajustar esses caminhos.

---

## 16. Segurança e boas práticas

Durante o desenvolvimento, foram adotados os seguintes cuidados:

- Utilização de uma branch independente;
- Preservação dos arquivos originais;
- Solicitação das chaves de API durante a execução;
- Utilização de `getpass` para entrada das credenciais;
- Simulação de consumo antes das consultas reais à Econodata;
- Controle experimental da quantidade de consultas;
- Tratamento de erros HTTP;
- Reaproveitamento de resultados;
- Armazenamento dos arquivos de teste fora do repositório;
- Exclusão de arquivos de cache do Python do versionamento.

As chaves das APIs não devem ser inseridas diretamente no código-fonte ou publicadas no GitHub. Credenciais que tenham sido expostas devem ser substituídas.

Também é necessário avaliar as condições de uso dos serviços externos, a proteção dos dados coletados e a adequação do fluxo às políticas aplicáveis à prospecção comercial.

---

## 17. Recomendações e próximos passos

Com base nos resultados obtidos, recomenda-se:

- Utilizar a Serper como alternativa experimental para identificação de perfis de Instagram;
- Investigar a busca de CNPJ por nome, telefone, site e endereço;
- Avaliar a BrasilAPI como fonte complementar, caso o acesso automatizado seja viabilizado;
- Avaliar a Econodata considerando o consumo de tokens e a precisão das correspondências;
- Utilizar informações adicionais para reduzir falsos positivos;
- Implementar mecanismos de cache;
- Evitar consultas externas desnecessárias;
- Parametrizar os caminhos dos arquivos e os limites de consulta;
- Ampliar a validação manual dos resultados;
- Testar outros nichos e cidades;
- Definir o fluxo de enriquecimento antes da integração definitiva com o Ploomes.

A adoção definitiva dos serviços externos deve ser alinhada com a equipe, considerando os custos operacionais, as necessidades comerciais e a arquitetura do projeto.

---

## 18. Conclusão

Os testes realizados demonstraram a viabilidade técnica de complementar os dados coletados pelo MazyOS Scraper com informações obtidas por serviços externos.

A integração com a Serper apresentou resultados promissores, identificando perfis originais ou candidatos de Instagram para 31 das 32 empresas analisadas. A validação manual de cinco perfis apresentou correspondência positiva em todos os casos avaliados.

A Econodata demonstrou capacidade de identificar e enriquecer registros empresariais. Entretanto, foram observadas limitações relacionadas à precisão das correspondências e ao consumo de tokens.

A BrasilAPI apresentou potencial como fonte complementar de informações cadastrais, embora tenham sido encontradas restrições durante as tentativas de acesso automatizado.

A implementação experimental preservou os 32 registros originais e permitiu consolidar os dados em uma estrutura JSON.

Conclui-se que o enriquecimento automatizado apresenta potencial para contribuir com a prospecção comercial da Commit Jr., sendo necessário avaliar a precisão, os custos, a estabilidade e os requisitos de integração antes de sua adoção definitiva.

---

## 19. Referências

- Serper API: https://serper.dev/
- BrasilAPI: https://brasilapi.com.br/docs
- Econodata API: https://www.econodata.com.br/api-docs/reference.html
- Google Maps Scraper: https://github.com/gosom/google-maps-scraper
