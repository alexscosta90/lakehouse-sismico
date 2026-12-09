# Seismic Lakehouse Analytics

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white) ![Databricks](https://img.shields.io/badge/Databricks-FF3621?logo=databricks&logoColor=white) ![Spark](https://img.shields.io/badge/Apache%20Spark-E25A1C?logo=apachespark&logoColor=white) ![Delta Lake](https://img.shields.io/badge/Delta%20Lake-0088CC) ![SQL](https://img.shields.io/badge/SQL-336791) ![DuckDB](https://img.shields.io/badge/DuckDB-FFF000?logo=duckdb&logoColor=black) ![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white) ![Plotly](https://img.shields.io/badge/Plotly-3F4F75?logo=plotly&logoColor=white)

[![Acessar Dashboard](https://img.shields.io/badge/Acessar%20Dashboard-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://seismic-lakehouse-analytics.streamlit.app/)

Projeto de Engenharia de Dados desenvolvido em Databricks para ingestão, padronização e análise da atividade sísmica mundial em 2025, integrando os catálogos USGS e EMSC.

A solução demonstra um **pipeline Lakehouse ponta a ponta**, desde a extração de dados de APIs REST até a disponibilização de um dashboard interativo, com arquitetura Medalhão, Auto Loader, Delta MERGE, Unity Catalog, orquestração e validação de dados.

A camada de consumo utiliza um snapshot histórico em Parquet, consultas com DuckDB e visualizações em Streamlit e Plotly, sem exigir uma conexão ativa com o Databricks.

<!-- Após validar o deploy, inserir aqui o link público do Streamlit. -->

![Panorama global do Seismic Lakehouse Analytics](docs/images/dashboard_overview.png)

## Destaques técnicos

- Ingestão parametrizada de duas APIs FDSN com contratos distintos.
- Processamento incremental de arquivos com Auto Loader e checkpoints independentes.
- Padronização com PySpark e schema explícito em Delta Lake.
- Delta MERGE por chave composta e timestamp de revisão.
- Agregações analíticas em Spark SQL e governança com Unity Catalog.
- Orquestração de cinco tarefas com Databricks Asset Bundles (Declarative Automation Bundles).
- Snapshot Parquet auditado, consultas analíticas com DuckDB e dashboard responsivo.
- Testes automatizados com pytest, lint com Ruff e dependências gerenciadas com uv.
- Versionamento incremental com Git, branches e Pull Requests.

## 1. Pergunta analítica

Onde se concentra a atividade sísmica registrada em 2025, com que frequência e magnitude, e como os resultados variam entre os catálogos USGS e EMSC?

O projeto permite explorar padrões espaciais e temporais e comparar a distribuição de magnitudes. A comparação considera os registros de cada catálogo, sem pressupor equivalência de cobertura ou deduplicação de terremotos físicos entre instituições.

## 2. Resultados do projeto

| Indicador | Resultado |
|---|---:|
| Período de referência (UTC) | Janeiro–dezembro de 2025 |
| Catálogos integrados | 2 |
| Registros Silver | 108.838 |
| Registros classificados como terremotos | 108.481 |
| Magnitude mínima / máxima | 2,5 / 8,8 |
| Chaves duplicadas na Silver | 0 |
| Coordenadas inválidas ou nulas | 0 |
| Tabelas Gold | 3 |
| Linhas analíticas Gold | 827 |
| Divergências na auditoria do snapshot | 0 |
| Testes automatizados aprovados | 41 |

Resultados referentes ao snapshot `snapshot_2025`, criado em 07/12/2026 (UTC), e à execução local de testes da versão do dashboard. As 827 linhas Gold são agregações de diferentes granularidades, não eventos independentes.

| Catálogo | Registros Silver | Registros de terremotos |
|---|---:|---:|
| EMSC | 79.515 | 79.401 |
| USGS | 29.323 | 29.080 |
| **Total de registros** | **108.838** | **108.481** |

## 3. Dashboard interativo

O Seismic Lakehouse Analytics foi desenvolvido para explorar os dados históricos de forma independente do ambiente de processamento. Os filtros globais permitem selecionar período, catálogo e magnitude, além de opções avançadas de análise.

| Página | Finalidade |
|---|---|
| Panorama global | Indicadores e evolução temporal da atividade sísmica |
| Radar sísmico | Distribuição geográfica, epicentros e densidade |
| Perfil dos terremotos | Distribuição de magnitudes e características dos registros |
| Catálogos sísmicos | Comparação entre USGS e EMSC |

### Radar sísmico

A visualização espacial permite identificar concentrações de registros e explorar a localização dos epicentros.

![Radar sísmico — distribuição geográfica dos epicentros](docs/images/dashboard_epicentros.png)

### Perfil dos terremotos

A distribuição de magnitudes permite comparar os catálogos em escala linear ou logarítmica, com visualização por quantidade ou percentual.

![Distribuição de magnitudes por catálogo](docs/images/dashboard_magnitudes.png)

<details>
<summary>Outras visualizações do dashboard</summary>

### Densidade sísmica

![Mapa de densidade sísmica](docs/images/dashboard_densidade.png)

### Evolução temporal

![Evolução temporal dos registros](docs/images/dashboard_temporal.png)

### Comparação dos catálogos

![Comparação entre USGS e EMSC](docs/images/dashboard_catalogos.png)

</details>

## 4. Fontes de dados e licenciamento

| Fonte | Serviço | Recorte |
|---|---|---|
| USGS — United States Geological Survey | [FDSN Event Web Service](https://earthquake.usgs.gov/fdsnws/event/1/) | 2025, magnitude ≥ 2,5 |
| EMSC — European-Mediterranean Seismological Centre | [FDSN WS-EVENT](https://www.seismicportal.eu/fdsn-wsevent.html) | 2025, magnitude ≥ 2,5 |

A ingestão utiliza os endpoints `/count` e `/query`, com extração por mês e respostas em formato JSON/GeoJSON. Os contratos diferem na representação de datas, revisões e propriedades dos eventos.

**EMSC:** dados disponibilizados pela API sob [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), conforme documentação do serviço. Consulte os [termos do SeismicPortal](https://www.seismicportal.eu/terms.html). Fonte: [EMSC-CSEM SeismicPortal](https://www.seismicportal.eu/).

**USGS:** fonte [Earthquake Hazards Program](https://earthquake.usgs.gov/). Dados produzidos pelo USGS estão em domínio público nos Estados Unidos; conteúdos de terceiros podem ter condições próprias. Consulte a [política de direitos autorais e créditos](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits).

Os dados foram extraídos, padronizados e agregados para fins educacionais e analíticos. O snapshot não é um produto oficial das instituições. Os catálogos podem registrar o mesmo terremoto físico; a identidade é preservada por fonte.

## 5. Arquitetura

A arquitetura Medalhão separa ingestão, padronização e consumo analítico. O snapshot desacopla a aplicação de visualização do ambiente Databricks.

```mermaid
flowchart TD
    U[USGS API] --> L[Landing - arquivos mensais por fonte]
    E[EMSC API] --> L
    L --> B[Bronze - Auto Loader e checkpoints independentes]
    B --> S[Silver - PySpark, schema e Delta MERGE]
    S --> G[Gold - agregações SQL]
    S --> P[Snapshot Parquet e manifesto]
    G --> P
    P --> D[DuckDB - consultas analíticas]
    D --> V[Streamlit - dashboard interativo]
```

### Unity Catalog

```text
sismos
├── bronze
│   ├── landing (Volume)
│   ├── checkpoints (Volume)
│   ├── usgs_raw
│   └── emsc_raw
├── silver
│   └── eventos
└── gold
    ├── terremotos_por_mes
    ├── terremotos_por_magnitude
    └── terremotos_por_regiao
```

![Organização das camadas no Unity Catalog](docs/images/unity_catalog.png)

## 6. Camada Bronze

O notebook `bronze_ingestao.py` atende às duas fontes por meio do parâmetro `fonte`. As diferenças de configuração ficam centralizadas no dicionário `FONTES`.

A extração consulta os endpoints da API e grava respostas mensais no Landing, separadas por fonte e ano. O Auto Loader lê os arquivos JSON e registra o progresso de cada fluxo em seu próprio checkpoint, utilizando o modo `availableNow`.

```text
landing/terremotos/<fonte>/ano=2025/mes=MM.geojson
checkpoints/terremotos/<fonte>/
```

**Decisão de engenharia:** um checkpoint por fonte. Compartilhar o mesmo checkpoint entre consultas com caminhos e contratos diferentes pode provocar falhas ou comprometer o controle de arquivos já processados.

A granularidade da Bronze é uma resposta da API por linha, contendo a coleção de eventos. A Silver transforma essas coleções em registros individuais.

## 7. Camada Silver

Tabela consolidada: `sismos.silver.eventos`.

**Grão:** um evento de um catálogo, na revisão mais recente conhecida.

**Chave composta:** `(fonte, id)`.

| Campo | Finalidade |
|---|---|
| fonte, id | Identidade do evento dentro do catálogo |
| evento_em | Data e hora do evento |
| atualizado_em | Timestamp de revisão informado pela fonte |
| magnitude | Magnitude registrada |
| profundidade_km | Profundidade em quilômetros |
| tipo | Classificação do evento |
| lugar | Descrição geográfica da origem |
| _arquivo_origem | Rastreabilidade do arquivo de origem |

A Silver aplica funções de normalização específicas para cada catálogo, converte timestamps, padroniza tipos e mantém um schema explícito. Antes do MERGE, seleciona a revisão mais recente de cada chave composta.

### Estratégia de atualização e idempotência

| Situação | Comportamento |
|---|---|
| Chave inexistente | Inserção |
| Revisão mais recente | Atualização |
| Revisão igual ou anterior | Nenhuma alteração |

A estratégia evita duplicação e impede que uma revisão antiga sobrescreva uma versão mais recente. O histórico Delta permite inspecionar as métricas de inserção, atualização e exclusão das operações MERGE.

![Histórico das operações MERGE na Silver](docs/images/silver_idempotencia.png)

### Qualidade dos dados

| Verificação no snapshot | Ocorrências |
|---|---:|
| Chaves inválidas ou duplicadas | 0 |
| Coordenadas nulas ou inválidas | 0 |
| Magnitudes nulas, negativas ou não finitas | 0 |
| Profundidades nulas ou não finitas | 0 |
| Datas nulas ou fora do período | 0 |
| Profundidades negativas | 75 |

As profundidades negativas foram preservadas: podem ser válidas dependendo da referência vertical utilizada pelo catálogo. A Silver mantém também os eventos de outros tipos; a Gold restringe a análise a `tipo = 'earthquake'`.

## 8. Camada Gold

As tabelas são construídas em Spark SQL com `CREATE OR REPLACE TABLE`, permitindo reconstrução a partir da Silver.

| Tabela | Linhas | Objetivo |
|---|---:|---|
| terremotos_por_mes | 24 | Frequência mensal, magnitude média e máxima, registros M≥5 |
| terremotos_por_magnitude | 14 | Distribuição por grau inteiro de magnitude e percentual por fonte |
| terremotos_por_regiao | 789 | Frequência regional, magnitude máxima e profundidade média |

### Conciliação Silver × Gold

| Agregação | Registros Silver | Registros Gold | Diferença |
|---|---:|---:|---:|
| Mensal | 108.481 | 108.481 | 0 |
| Magnitude | 108.481 | 108.481 | 0 |
| Região | 108.481 | 108.481 | 0 |

![Conciliação quantitativa entre Silver e Gold](docs/images/gold_validacao.png)

Além da conciliação de totais, a auditoria local do snapshot compara as linhas esperadas e observadas nas três agregações. Na execução de referência, não foram identificadas linhas faltantes ou extras, nem problemas reportados na Silver ou na Gold.

## 9. Análise dos resultados

- **USGS:** julho apresentou o maior número mensal de registros classificados como terremotos (4.159).
- **EMSC:** dezembro apresentou o maior número mensal de registros classificados como terremotos (7.650).
- **Comparação:** o EMSC contabilizou mais registros que o USGS no recorte. Essa diferença não demonstra maior precisão ou qualidade de um catálogo, pois os critérios e a cobertura podem variar.

As análises regionais utilizam descrições geográficas dos catálogos. A distribuição de registros não representa, isoladamente, uma avaliação de risco sísmico ou previsão de terremotos.

## 10. Orquestração e automação

O pipeline é configurado em `databricks.yml` e `resources/pipeline.yml`. O mesmo notebook Bronze e o mesmo notebook Silver são reutilizados com parâmetros diferentes para cada fonte.

```mermaid
flowchart TD
    BU[bronze_usgs] --> SU[silver_usgs]
    BE[bronze_emsc] --> SE[silver_emsc]
    SU --> SE
    SU --> G[gold]
    SE --> G
```

As ingestões Bronze podem executar em paralelo. As tarefas Silver são sequenciadas, pois escrevem na mesma tabela consolidada. A Gold depende da conclusão das duas tarefas Silver.

![Execução do pipeline no Databricks](docs/images/pipeline_success.png)

<details>
<summary>Timeline da execução</summary>

![Timeline das tarefas do pipeline](docs/images/pipeline_timeline.png)

</details>

## 11. Estrutura do repositório

```text
lakehouse-sismico/
├── 00_teste_api.ipynb
├── bronze_ingestao.py
├── 03_silver.py
├── 04_gold.py
├── databricks.yml
├── resources/
│   └── pipeline.yml
├── app.py
├── seismic_dashboard/
│   ├── assets/
│   ├── components/
│   ├── data/
│   ├── domain/
│   └── pages/
├── data/
│   └── snapshots/
│       └── snapshot_2025/
│           ├── eventos.parquet
│           ├── terremotos_por_mes.parquet
│           ├── terremotos_por_magnitude.parquet
│           ├── terremotos_por_regiao.parquet
│           └── manifest.json
├── scripts/
├── tests/
├── docs/images/
├── .streamlit/
├── pyproject.toml
├── uv.lock
└── README.md
```

## 12. Como reproduzir

### Dashboard local

Pré-requisitos: Git, Python 3.12 e uv. O snapshot histórico está versionado no repositório.

```bash
git clone https://github.com/alexscosta90/lakehouse-sismico.git
cd lakehouse-sismico
uv sync --locked
uv run --locked streamlit run app.py
```

A aplicação não exige credenciais do Databricks para consultar o snapshot.

### Auditoria e testes

```bash
uv run --locked python -m scripts.validar_snapshot
uv run --locked pytest
uv run --locked ruff check .
```

### Pipeline Databricks

Pré-requisitos: Databricks CLI autenticada, workspace com Unity Catalog, compute compatível, permissões para criar e acessar catálogo, schemas e volumes, além de conectividade às APIs para a extração.

```bash
databricks auth login --host https://<seu-workspace> --profile lakehouse
databricks bundle validate --profile lakehouse
databricks bundle deploy --profile lakehouse
databricks bundle run lakehouse_sismico_pipeline --profile lakehouse --params ano=2025,extrair=sim,simular_revisao=nao
```

| Parâmetro | Padrão | Finalidade |
|---|---|---|
| ano | 2025 | Ano de referência da extração |
| extrair | nao | `sim` consulta a API; `nao` reutiliza arquivos do Landing |
| simular_revisao | nao | Simulação didática de revisão USGS, desativada na execução normal |

Em um ambiente novo, use `extrair=sim` para preencher o Landing. O modo `extrair=nao` pressupõe que os arquivos já estejam disponíveis. O target `dev` do Bundle não é a branch Git `develop`. O Bundle atual não define um agendamento automático.

## 13. Limitações e próximos passos

- O dashboard apresenta um snapshot histórico de 2025, não monitoramento em tempo real.
- A chave `(fonte, id)` não deduplica terremotos físicos entre instituições.
- Diferenças de cobertura, classificação e revisão limitam comparações diretas entre catálogos.
- As regiões são derivadas das descrições textuais das fontes, não de uma malha geográfica padronizada.
- A aplicação não é um sistema de alerta ou previsão sísmica.
- Evoluções possíveis: atualização periódica do snapshot, conciliação entre catálogos e monitoramento automatizado de qualidade.

## Autor

**Alex Santos da Costa**

**Engenharia de Dados | Databricks | Python | SQL | Apache Spark | Delta Lake | Engenheiro Eletricista**

Profissional com experiência no setor elétrico, conectando conhecimentos de Engenharia Elétrica e Engenharia de Dados para desenvolver pipelines, automações e soluções analíticas orientadas a problemas reais.

[GitHub](https://github.com/alexscosta90)

---

Projeto desenvolvido no programa EmpregaDados, a partir das aulas de Lakehouse Sísmico de Carlos Oliveira, com extensão para orquestração, auditoria e visualização interativa dos dados.
