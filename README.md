# Lakehouse Sísmico

Pipeline medalhão de terremotos no Databricks, configurado como um **Databricks Asset Bundle** (hoje chamado Declarative Automation Bundle).

## Fontes de dados e licenciamento

O Seismic Lakehouse Analytics usa dados históricos de janeiro a dezembro de 2025 (UTC), processados, padronizados e agregados em uma arquitetura Lakehouse com camadas Bronze, Silver e Gold. O dashboard apresenta os resultados para fins educacionais e analíticos.

Os catálogos podem registrar o mesmo terremoto físico. O projeto mantém os registros separados por instituição, sem deduplicação entre catálogos.

### EMSC — European-Mediterranean Seismological Centre

- Fonte · [EMSC-CSEM SeismicPortal](https://www.seismicportal.eu/)
- API · [Serviço de eventos FDSN WS-EVENT](https://www.seismicportal.eu/fdsn-wsevent.html)
- Licença dos dados disponibilizados pela API · [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)
- [Termos de utilização do SeismicPortal](https://www.seismicportal.eu/terms.html)

### USGS — United States Geological Survey

- Fonte · [USGS Earthquake Hazards Program](https://earthquake.usgs.gov/)
- [Política de direitos autorais e créditos do USGS](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits)

Os dados produzidos pelo USGS estão em domínio público nos Estados Unidos. Conteúdos de terceiros podem estar sujeitos aos direitos e às condições definidos por seus titulares.

## O que o bundle implanta

O recurso `lakehouse_sismico_pipeline` executa os notebooks em sequência: `bronze_ingestao.py` → `03_silver.py` → `04_gold.py`. Bronze e Silver recebem os parâmetros do job; Gold lê as tabelas produzidas. O job usa um cluster existente, para não presumir o provedor de nuvem ou o tamanho de compute da workspace.

## Pré-requisitos

- Databricks CLI instalada e autenticada para a workspace de destino (`databricks configure` ou um perfil em `~/.databrickscfg`).
- Um cluster existente compatível com Unity Catalog. O principal que executa o job precisa poder usá-lo e criar/ler/gravar o catálogo `sismos`, seus schemas e volumes.
- Acesso de rede às APIs USGS/EMSC para a extração Bronze.

## Validar, implantar e executar

Na raiz deste repositório:

```bash
databricks bundle validate --var="cluster_id=<ID_DO_CLUSTER>"
databricks bundle deploy --var="cluster_id=<ID_DO_CLUSTER>"
databricks bundle run lakehouse_sismico_pipeline --var="cluster_id=<ID_DO_CLUSTER>"
```

O alvo `dev` usa a workspace selecionada na autenticação da CLI e implanta em modo de desenvolvimento. O bundle não agenda execuções automaticamente.

O job recebe estes parâmetros, que também podem ser alterados ao iniciar uma execução:

| Parâmetro | Padrão | Uso |
|---|---|---|
| `fonte` | `usgs` | `usgs` ou `emsc` |
| `ano` | `2025` | Ano a extrair na Bronze |
| `extrair` | `sim` | `sim` para chamar a API; `nao` para processar os dados já na landing |
| `simular_revisao` | `nao` | `sim` habilita a simulação didática da Silver (USGS) |

Exemplo para validar com EMSC:

```bash
databricks bundle run --var="cluster_id=<ID_DO_CLUSTER>" --params fonte=emsc,ano=2025 lakehouse_sismico_pipeline
```

O catálogo `sismos` é definido diretamente nos notebooks. Antes de executar, confirme que a workspace permite o nome do catálogo e que o usuário do cluster tem as permissões necessárias.
