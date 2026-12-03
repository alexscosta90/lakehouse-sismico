# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# MAGIC %md
# MAGIC # 04_gold · da Silver para a primeira resposta
# MAGIC
# MAGIC **Lakehouse Sísmico · aula 3 de 4**
# MAGIC
# MAGIC | | |
# MAGIC |---|---|
# MAGIC | **Entra** | `sismos.silver.eventos` · as duas fontes |
# MAGIC | **Sai** | `sismos.gold.terremotos_por_mes` · 1 linha por mês **e por fonte** |
# MAGIC | **Filtro** | só `tipo = 'earthquake'`: aqui a pergunta é sobre terremoto |
# MAGIC | **Regra** | `CREATE OR REPLACE`: a Gold é recalculada inteira a cada execução |
# MAGIC
# MAGIC A pergunta da resseguradora: **onde o chão treme, com que força, com que frequência, e quanto a primeira
# MAGIC estimativa erra.** Em aula sai a frequência. **Com que força** e **onde** são o desafio 3, num notebook só de SQL.
# MAGIC A quarta precisa do Change Data Feed acumulando revisões, e fica para a aula 4.
# MAGIC
# MAGIC Por que recalcular inteira, se na Bronze e na Silver a gente fez de tudo para não reprocessar? Porque a Gold é
# MAGIC **pequena** (dezenas de linhas) e **derivada**: tudo o que ela tem dá para refazer a partir da Silver. Na
# MAGIC Bronze, o `overwrite` jogaria fora o histórico. Aqui, não há o que perder. E o Delta guarda as versões anteriores
# MAGIC mesmo assim.

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE CATALOG IF NOT EXISTS sismos;
# MAGIC CREATE SCHEMA  IF NOT EXISTS sismos.gold;

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1 · Com que frequência: terremotos por mês e por fonte
# MAGIC A `fonte` entra no `GROUP BY` e vira coluna da Gold. Somar USGS com EMSC daria um número sem sentido: o mesmo
# MAGIC terremoto grande está nos dois catálogos e seria contado duas vezes. A Gold mostra as duas visões lado a lado,
# MAGIC e quem lê escolhe.
# MAGIC
# MAGIC `count_if` conta as linhas em que a condição é verdadeira: dá várias contagens numa passada só.

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE sismos.gold.terremotos_por_mes
# MAGIC COMMENT 'Terremotos de magnitude >= 2,5 por mês (UTC) e por fonte. Não some as fontes: o mesmo evento está nas duas. Origem: sismos.silver.eventos, tipo = earthquake'
# MAGIC AS
# MAGIC SELECT CAST(date_trunc('MONTH', evento_em) AS DATE) AS mes,
# MAGIC        fonte,
# MAGIC        count(*)                                    AS terremotos,
# MAGIC        round(avg(magnitude), 2)                    AS magnitude_media,
# MAGIC        max(magnitude)                              AS magnitude_max,
# MAGIC        count_if(magnitude >= 5)                    AS m5_ou_mais
# MAGIC FROM sismos.silver.eventos
# MAGIC WHERE tipo = 'earthquake'
# MAGIC GROUP BY ALL
# MAGIC ORDER BY mes, fonte;
# MAGIC
# MAGIC SELECT * FROM sismos.gold.terremotos_por_mes ORDER BY mes, fonte;

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2 · As duas fontes lado a lado
# MAGIC A Gold tem uma linha por mês e fonte, o formato certo para guardar. Para **ler**, um analista quer as fontes em
# MAGIC colunas. `FILTER (WHERE ...)` faz isso sem `PIVOT`: cada agregação olha só as linhas da sua fonte.

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT mes,
# MAGIC        sum(terremotos) FILTER (WHERE fonte = 'usgs') AS usgs,
# MAGIC        sum(terremotos) FILTER (WHERE fonte = 'emsc') AS emsc,
# MAGIC        sum(m5_ou_mais) FILTER (WHERE fonte = 'usgs') AS usgs_m5,
# MAGIC        sum(m5_ou_mais) FILTER (WHERE fonte = 'emsc') AS emsc_m5
# MAGIC FROM sismos.gold.terremotos_por_mes
# MAGIC GROUP BY mes
# MAGIC ORDER BY mes

# COMMAND ----------

# MAGIC %md
# MAGIC Duas leituras:
# MAGIC - **No total**, o EMSC vê quase o triplo. Ele agrega as redes regionais da Europa e do Mediterrâneo, que
# MAGIC   registram muito terremoto pequeno que o USGS não cataloga fora dos EUA.
# MAGIC - **Na magnitude 5 ou mais**, os dois ficam perto. Terremoto grande, a rede global inteira vê.
# MAGIC
# MAGIC Quem conta terremoto pequeno mede onde tem sismógrafo, e não onde o chão treme. É o **viés de detecção**, e o
# MAGIC desafio 3 vai medir isso grau a grau.
# MAGIC
# MAGIC Julho tem o maior número de magnitude 5 ou mais nas duas fontes: são as réplicas de Kamchatka. Uma média anual
# MAGIC esconderia isso.

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3 · Conferências
# MAGIC A Gold tem que somar, por fonte, o mesmo que a Silver filtrada. Se a consulta perder linha no caminho (um
# MAGIC `JOIN` errado, um filtro a mais), a soma denuncia.

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT s.fonte,
# MAGIC        s.na_silver,
# MAGIC        g.na_gold,
# MAGIC        s.na_silver = g.na_gold AS bate
# MAGIC FROM (SELECT fonte, count(*) AS na_silver FROM sismos.silver.eventos
# MAGIC       WHERE tipo = 'earthquake' GROUP BY fonte) AS s
# MAGIC JOIN (SELECT fonte, sum(terremotos) AS na_gold FROM sismos.gold.terremotos_por_mes
# MAGIC       GROUP BY fonte) AS g
# MAGIC   ON s.fonte = g.fonte
# MAGIC ORDER BY s.fonte

# COMMAND ----------

# MAGIC %md
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3.1 · Conferências AULA 4
# MAGIC A Gold tem que somar, por fonte, o mesmo que a Silver filtrada. Se a consulta perder linha no caminho (um
# MAGIC `JOIN` errado, um filtro a mais), a soma denuncia.

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT
# MAGIC     fonte,
# MAGIC     COUNT(*) AS na_silver,
# MAGIC     COUNT_IF(tipo = 'earthquake') AS terremotos
# MAGIC FROM sismos.silver.eventos
# MAGIC GROUP BY fonte
# MAGIC ORDER BY fonte;

# COMMAND ----------

# MAGIC %md
# MAGIC Rode o notebook de novo: a tabela é recriada e os números não mudam. `DESCRIBE HISTORY` mostra uma versão
# MAGIC `CREATE OR REPLACE TABLE AS SELECT` por execução.

# COMMAND ----------

# MAGIC %sql
# MAGIC DESCRIBE HISTORY sismos.gold.terremotos_por_mes

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT
# MAGIC     fonte,
# MAGIC     FLOOR(magnitude) AS grau_magnitude,
# MAGIC     COUNT(*) AS total_terremotos
# MAGIC FROM sismos.silver.eventos
# MAGIC WHERE tipo = 'earthquake'
# MAGIC GROUP BY
# MAGIC     fonte,
# MAGIC     FLOOR(magnitude)
# MAGIC ORDER BY
# MAGIC     fonte,
# MAGIC     grau_magnitude;

# COMMAND ----------

# MAGIC %sql
# MAGIC WITH contagem AS (
# MAGIC     SELECT
# MAGIC         fonte,
# MAGIC         FLOOR(magnitude) AS grau_magnitude,
# MAGIC         COUNT(*) AS total_terremotos
# MAGIC     FROM sismos.silver.eventos
# MAGIC     WHERE tipo = 'earthquake'
# MAGIC     GROUP BY fonte, FLOOR(magnitude)
# MAGIC )
# MAGIC
# MAGIC SELECT
# MAGIC     fonte,
# MAGIC     grau_magnitude,
# MAGIC     total_terremotos,
# MAGIC     ROUND(
# MAGIC         100.0 * total_terremotos
# MAGIC         / SUM(total_terremotos) OVER (PARTITION BY fonte),
# MAGIC         2
# MAGIC     ) AS percentual
# MAGIC FROM contagem
# MAGIC ORDER BY fonte, grau_magnitude;

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE sismos.gold.terremotos_por_magnitude
# MAGIC COMMENT 'Distribuicao de terremotos por grau inteiro de magnitude e fonte, com quantidade e percentual dentro de cada catalogo.'
# MAGIC AS
# MAGIC
# MAGIC WITH contagem AS (
# MAGIC     SELECT
# MAGIC         fonte,
# MAGIC         FLOOR(magnitude) AS grau_magnitude,
# MAGIC         COUNT(*) AS total_terremotos
# MAGIC     FROM sismos.silver.eventos
# MAGIC     WHERE tipo = 'earthquake'
# MAGIC     GROUP BY fonte, FLOOR(magnitude)
# MAGIC )
# MAGIC
# MAGIC SELECT
# MAGIC     fonte,
# MAGIC     grau_magnitude,
# MAGIC     total_terremotos,
# MAGIC     ROUND(
# MAGIC         100.0 * total_terremotos
# MAGIC         / SUM(total_terremotos) OVER (PARTITION BY fonte),
# MAGIC         2
# MAGIC     ) AS percentual
# MAGIC FROM contagem;

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE sismos.gold.terremotos_por_regiao
# MAGIC COMMENT 'Terremotos por regiao textual e fonte, com contagem total, magnitude 5 ou superior, magnitude maxima e profundidade media. As regioes sao extraidas das descricoes originais das APIs.'
# MAGIC AS
# MAGIC
# MAGIC WITH eventos_com_regiao AS (
# MAGIC     SELECT
# MAGIC         fonte,
# MAGIC         magnitude,
# MAGIC         profundidade_km,
# MAGIC
# MAGIC         CASE
# MAGIC             WHEN lugar IS NULL OR TRIM(lugar) = ''
# MAGIC                 THEN 'NAO INFORMADA'
# MAGIC
# MAGIC             WHEN fonte = 'usgs' AND lugar LIKE '%,%'
# MAGIC                 THEN UPPER(TRIM(element_at(split(lugar, ','), -1)))
# MAGIC
# MAGIC             WHEN fonte = 'emsc' AND lugar LIKE '%,%'
# MAGIC                 THEN UPPER(TRIM(element_at(split(lugar, ','), -1)))
# MAGIC
# MAGIC             ELSE UPPER(
# MAGIC                 TRIM(regexp_replace(lugar, '\\s+', ' '))
# MAGIC             )
# MAGIC         END AS regiao
# MAGIC
# MAGIC     FROM sismos.silver.eventos
# MAGIC     WHERE tipo = 'earthquake'
# MAGIC )
# MAGIC
# MAGIC SELECT
# MAGIC     fonte,
# MAGIC     regiao,
# MAGIC     COUNT(*) AS terremotos,
# MAGIC     COUNT_IF(magnitude >= 5) AS m5_ou_mais,
# MAGIC     MAX(magnitude) AS magnitude_max,
# MAGIC     ROUND(AVG(profundidade_km), 2) AS profundidade_media_km
# MAGIC
# MAGIC FROM eventos_com_regiao
# MAGIC
# MAGIC GROUP BY fonte, regiao;

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT *
# MAGIC FROM sismos.gold.terremotos_por_regiao
# MAGIC ORDER BY m5_ou_mais DESC
# MAGIC LIMIT 20;

# COMMAND ----------

# MAGIC %sql
# MAGIC WITH ranking AS (
# MAGIC     SELECT
# MAGIC         fonte,
# MAGIC         regiao,
# MAGIC         terremotos,
# MAGIC         m5_ou_mais,
# MAGIC         magnitude_max,
# MAGIC         ROW_NUMBER() OVER (
# MAGIC             PARTITION BY fonte
# MAGIC             ORDER BY m5_ou_mais DESC, regiao
# MAGIC         ) AS posicao
# MAGIC     FROM sismos.gold.terremotos_por_regiao
# MAGIC )
# MAGIC
# MAGIC SELECT
# MAGIC     fonte,
# MAGIC     posicao,
# MAGIC     regiao,
# MAGIC     terremotos,
# MAGIC     m5_ou_mais,
# MAGIC     magnitude_max
# MAGIC FROM ranking
# MAGIC WHERE posicao <= 5
# MAGIC ORDER BY fonte, posicao;

# COMMAND ----------

# MAGIC %sql
# MAGIC WITH silver AS (
# MAGIC     SELECT fonte, COUNT(*) AS total
# MAGIC     FROM sismos.silver.eventos
# MAGIC     WHERE tipo = 'earthquake'
# MAGIC     GROUP BY fonte
# MAGIC ),
# MAGIC gold_mes AS (
# MAGIC     SELECT fonte, SUM(terremotos) AS total
# MAGIC     FROM sismos.gold.terremotos_por_mes
# MAGIC     GROUP BY fonte
# MAGIC ),
# MAGIC gold_magnitude AS (
# MAGIC     SELECT fonte, SUM(total_terremotos) AS total
# MAGIC     FROM sismos.gold.terremotos_por_magnitude
# MAGIC     GROUP BY fonte
# MAGIC ),
# MAGIC gold_regiao AS (
# MAGIC     SELECT fonte, SUM(terremotos) AS total
# MAGIC     FROM sismos.gold.terremotos_por_regiao
# MAGIC     GROUP BY fonte
# MAGIC )
# MAGIC
# MAGIC SELECT
# MAGIC     s.fonte,
# MAGIC     s.total AS silver,
# MAGIC     m.total AS gold_mes,
# MAGIC     g.total AS gold_magnitude,
# MAGIC     r.total AS gold_regiao,
# MAGIC
# MAGIC     (
# MAGIC         s.total = m.total
# MAGIC         AND s.total = g.total
# MAGIC         AND s.total = r.total
# MAGIC     ) AS validacao
# MAGIC
# MAGIC FROM silver s
# MAGIC LEFT JOIN gold_mes m ON s.fonte = m.fonte
# MAGIC LEFT JOIN gold_magnitude g ON s.fonte = g.fonte
# MAGIC LEFT JOIN gold_regiao r ON s.fonte = r.fonte
# MAGIC ORDER BY s.fonte;

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT
# MAGIC     fonte,
# MAGIC     grau_magnitude,
# MAGIC     total_terremotos,
# MAGIC     LEAD(total_terremotos) OVER (
# MAGIC         PARTITION BY fonte
# MAGIC         ORDER BY grau_magnitude
# MAGIC     ) AS terremotos_grau_seguinte,
# MAGIC
# MAGIC     ROUND(
# MAGIC         total_terremotos * 1.0 /
# MAGIC         LEAD(total_terremotos) OVER (
# MAGIC             PARTITION BY fonte
# MAGIC             ORDER BY grau_magnitude
# MAGIC         ),
# MAGIC         2
# MAGIC     ) AS razao
# MAGIC
# MAGIC FROM sismos.gold.terremotos_por_magnitude
# MAGIC ORDER BY fonte, grau_magnitude;