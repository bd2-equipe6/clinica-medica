# Questões 12 e 13 — Integrante 5

## 12. Explique cada operação OLAP mostrando a consulta SQL correspondente executada pela equipe.

As consultas foram executadas e validadas no PostgreSQL, utilizando o modelo estrela do Data Warehouse. As dez operações completas estão disponíveis no arquivo `sql/olap/consultas_olap.sql`.

### Roll-up

Resume os dados, subindo os níveis de uma hierarquia.

No projeto, foram utilizadas duas hierarquias:

- Temporal: mês, trimestre, semestre e ano.
- Geográfica: unidade, cidade e estado.

O SQL utiliza `GROUP BY ROLLUP`.

Consultas executadas:

```sql
SELECT CASE GROUPING(t.ano, t.semestre, t.trimestre, t.mes)
            WHEN 0 THEN 'mês'
            WHEN 1 THEN 'trimestre'
            WHEN 3 THEN 'semestre'
            WHEN 7 THEN 'ano'
            ELSE 'total geral'
       END AS nivel,
       t.ano, t.semestre, t.trimestre, t.mes,
       COUNT(DISTINCT f.atendimento_id) AS atendimentos,
       SUM(f.valor_liquido) AS receita_liquida
FROM dw.fato_atendimento f
INNER JOIN dw.dim_tempo t ON t.sk_tempo = f.sk_tempo
GROUP BY ROLLUP (t.ano, t.semestre, t.trimestre, t.mes)
ORDER BY t.ano, t.semestre, t.trimestre, t.mes;
```

```sql
SELECT CASE GROUPING(u.uf, u.cidade, u.nome)
            WHEN 0 THEN 'unidade'
            WHEN 1 THEN 'cidade'
            WHEN 3 THEN 'estado'
            ELSE 'total geral'
       END AS nivel,
       u.uf, u.cidade, u.nome AS unidade,
       COUNT(DISTINCT f.atendimento_id) AS atendimentos,
       SUM(f.valor_liquido) AS receita_liquida
FROM dw.fato_atendimento f
INNER JOIN dw.dim_unidade u ON u.sk_unidade = f.sk_unidade
GROUP BY ROLLUP (u.uf, u.cidade, u.nome)
ORDER BY u.uf, u.cidade, u.nome;
```

Resultado geral validado: 1.705 atendimentos e receita líquida de R$ 641.319,75.

### Drill-down

Detalha uma informação, descendo os níveis de uma hierarquia.

No projeto, foram realizadas análises da receita anual até o nível mensal e das categorias até os procedimentos individuais.

Consultas executadas:

```sql
SELECT t.ano,
       SUM(f.valor_liquido) AS receita_liquida
FROM dw.fato_atendimento f
INNER JOIN dw.dim_tempo t ON t.sk_tempo = f.sk_tempo
GROUP BY t.ano
ORDER BY t.ano;
```

```sql
SELECT t.ano, t.trimestre,
       SUM(f.valor_liquido) AS receita_liquida
FROM dw.fato_atendimento f
INNER JOIN dw.dim_tempo t ON t.sk_tempo = f.sk_tempo
WHERE t.ano = 2025
GROUP BY t.ano, t.trimestre
ORDER BY t.trimestre;
```

```sql
SELECT t.ano, t.trimestre, t.mes, t.nome_mes,
       COUNT(DISTINCT f.atendimento_id) AS atendimentos,
       SUM(f.valor_liquido) AS receita_liquida
FROM dw.fato_atendimento f
INNER JOIN dw.dim_tempo t ON t.sk_tempo = f.sk_tempo
WHERE t.ano = 2025 AND t.trimestre = 2
GROUP BY t.ano, t.trimestre, t.mes, t.nome_mes
ORDER BY t.mes;
```

```sql
SELECT p.categoria,
       SUM(f.quantidade) AS procedimentos_realizados,
       SUM(f.valor_liquido) AS receita_liquida
FROM dw.fato_atendimento f
INNER JOIN dw.dim_procedimento p ON p.sk_procedimento = f.sk_procedimento
GROUP BY p.categoria
ORDER BY receita_liquida DESC;
```

```sql
SELECT p.categoria, p.codigo, p.nome AS procedimento,
       SUM(f.quantidade) AS procedimentos_realizados,
       SUM(f.valor_liquido) AS receita_liquida
FROM dw.fato_atendimento f
INNER JOIN dw.dim_procedimento p ON p.sk_procedimento = f.sk_procedimento
WHERE UPPER(TRIM(p.categoria)) = 'EXAMES DE IMAGEM'
GROUP BY p.categoria, p.codigo, p.nome
ORDER BY receita_liquida DESC;
```

Resultado: quatro trimestres de 2025, totalizando R$ 326.695,75.

### Slice

Seleciona um valor específico de uma dimensão, mantendo as demais disponíveis para análise.

No projeto, foram selecionados a unidade de Goiânia e o ano de 2025.

Consultas executadas:

```sql
SELECT u.nome AS unidade, p.categoria,
       COUNT(DISTINCT f.atendimento_id) AS atendimentos,
       SUM(f.valor_liquido) AS receita_liquida,
       ROUND(SUM(f.valor_liquido) / COUNT(DISTINCT f.atendimento_id), 2) AS ticket_medio
FROM dw.fato_atendimento f
INNER JOIN dw.dim_unidade u       ON u.sk_unidade = f.sk_unidade
INNER JOIN dw.dim_procedimento p  ON p.sk_procedimento = f.sk_procedimento
WHERE UPPER(TRIM(u.cidade)) LIKE 'GOI_NIA'
GROUP BY u.nome, p.categoria
ORDER BY receita_liquida DESC;
```

```sql
SELECT t.ano, u.nome AS unidade,
       COUNT(DISTINCT f.atendimento_id) AS atendimentos,
       SUM(f.valor_bruto) AS receita_bruta,
       SUM(f.desconto) AS descontos,
       SUM(f.valor_liquido) AS receita_liquida
FROM dw.fato_atendimento f
INNER JOIN dw.dim_tempo t    ON t.sk_tempo = f.sk_tempo
INNER JOIN dw.dim_unidade u  ON u.sk_unidade = f.sk_unidade
WHERE t.ano = 2025
GROUP BY t.ano, u.nome
ORDER BY receita_liquida DESC;
```

Resultado: sete categorias de procedimentos na unidade de Goiânia, com receita líquida total de R$ 128.979,25.

### Dice

Seleciona conjuntos de valores em múltiplas dimensões simultaneamente.

No projeto, foram realizados filtros por anos, unidades e categorias, além de filtros por semestre, categorias e convênios.

Consultas executadas:

```sql
SELECT t.ano, u.nome AS unidade, p.categoria,
       COUNT(DISTINCT f.atendimento_id) AS atendimentos,
       SUM(f.valor_liquido) AS receita_liquida
FROM dw.fato_atendimento f
INNER JOIN dw.dim_tempo t         ON t.sk_tempo = f.sk_tempo
INNER JOIN dw.dim_unidade u       ON u.sk_unidade = f.sk_unidade
INNER JOIN dw.dim_procedimento p  ON p.sk_procedimento = f.sk_procedimento
WHERE t.ano IN (2025, 2026)
  AND (UPPER(TRIM(u.cidade)) LIKE 'GOI_NIA' OR UPPER(TRIM(u.cidade)) LIKE 'AN_POLIS')
  AND UPPER(TRIM(p.categoria)) IN ('CONSULTAS', 'EXAMES DE IMAGEM')
GROUP BY t.ano, u.nome, p.categoria
ORDER BY t.ano, u.nome, p.categoria;
```

```sql
SELECT pac.convenio, p.categoria,
       SUM(f.quantidade) AS procedimentos_realizados,
       SUM(f.valor_bruto) AS receita_bruta,
       SUM(f.desconto) AS descontos,
       SUM(f.valor_liquido) AS receita_liquida
FROM dw.fato_atendimento f
INNER JOIN dw.dim_tempo t         ON t.sk_tempo = f.sk_tempo
INNER JOIN dw.dim_procedimento p  ON p.sk_procedimento = f.sk_procedimento
INNER JOIN dw.dim_paciente pac    ON pac.sk_paciente = f.sk_paciente
WHERE t.semestre = 1
  AND UPPER(TRIM(p.categoria)) IN ('TERAPIAS', 'VACINAS')
  AND (UPPER(TRIM(pac.convenio)) IN ('UNIMED', 'AMIL') OR UPPER(TRIM(pac.convenio)) LIKE 'BRADESCO SA_DE')
GROUP BY pac.convenio, p.categoria
ORDER BY pac.convenio, p.categoria;
```

Resultado: oito combinações entre anos, unidades e categorias.

### Pivot

Reorganiza os eixos de apresentação dos dados para facilitar comparações.

No projeto, foram utilizadas unidades nas linhas e trimestres nas colunas, além de categorias nas linhas e anos nas colunas.

Consultas executadas:

```sql
SELECT u.nome AS unidade,
       COALESCE(SUM(f.valor_liquido) FILTER (WHERE t.trimestre = 1), 0) AS trimestre_1,
       COALESCE(SUM(f.valor_liquido) FILTER (WHERE t.trimestre = 2), 0) AS trimestre_2,
       COALESCE(SUM(f.valor_liquido) FILTER (WHERE t.trimestre = 3), 0) AS trimestre_3,
       COALESCE(SUM(f.valor_liquido) FILTER (WHERE t.trimestre = 4), 0) AS trimestre_4,
       SUM(f.valor_liquido) AS total_2025
FROM dw.fato_atendimento f
INNER JOIN dw.dim_tempo t    ON t.sk_tempo = f.sk_tempo
INNER JOIN dw.dim_unidade u  ON u.sk_unidade = f.sk_unidade
WHERE t.ano = 2025
GROUP BY u.nome
ORDER BY u.nome;
```

```sql
SELECT p.categoria,
       COALESCE(SUM(f.valor_liquido) FILTER (WHERE t.ano = 2024), 0) AS ano_2024,
       COALESCE(SUM(f.valor_liquido) FILTER (WHERE t.ano = 2025), 0) AS ano_2025,
       COALESCE(SUM(f.valor_liquido) FILTER (WHERE t.ano = 2026), 0) AS ano_2026,
       SUM(f.valor_liquido) AS total
FROM dw.fato_atendimento f
INNER JOIN dw.dim_tempo t         ON t.sk_tempo = f.sk_tempo
INNER JOIN dw.dim_procedimento p  ON p.sk_procedimento = f.sk_procedimento
GROUP BY p.categoria
ORDER BY total DESC;
```

Resultado: cinco unidades com suas respectivas receitas trimestrais.

### CUBE — Operação complementar

O `GROUP BY CUBE` calcula subtotais para todas as combinações dos atributos informados.

Diferentemente do ROLLUP, que segue uma hierarquia, o CUBE permite analisar diferentes combinações de dimensões.

A consulta complementar do projeto utilizou ano, estado e categoria de procedimento, retornando 95 linhas.

```sql
SELECT
    CASE
        WHEN GROUPING(t.ano) = 1 THEN 'TOTAL GERAL'
        ELSE t.ano::text
    END AS ano,
    CASE
        WHEN GROUPING(u.uf) = 1 THEN 'TODOS OS ESTADOS'
        ELSE u.uf
    END AS uf,
    CASE
        WHEN GROUPING(p.categoria) = 1 THEN 'TODAS AS CATEGORIAS'
        ELSE p.categoria
    END AS categoria,
    COUNT(DISTINCT f.atendimento_id) AS atendimentos,
    SUM(f.valor_liquido) AS receita_liquida
FROM dw.fato_atendimento f
JOIN dw.dim_tempo t ON t.sk_tempo = f.sk_tempo
JOIN dw.dim_unidade u ON u.sk_unidade = f.sk_unidade
JOIN dw.dim_procedimento p ON p.sk_procedimento = f.sk_procedimento
GROUP BY CUBE (t.ano, u.uf, p.categoria)
ORDER BY t.ano, u.uf, p.categoria;
```

Todas as operações OLAP foram executadas e validadas sem erros.

## 13. Explique suporte, confiança e lift em regras de associação, interpretando uma regra encontrada no trabalho.

A equipe utilizou o algoritmo Apriori, aplicado às categorias de procedimentos que aparecem conjuntamente em um mesmo atendimento.

Cada atendimento representa uma transação (cesta), e cada categoria representa um item.

### Suporte

Representa a proporção de transações que contêm simultaneamente o antecedente e o consequente da regra.

Suporte(A → B) = P(A ∩ B)

### Confiança

Representa a proporção de transações que contêm o consequente entre aquelas que já contêm o antecedente.

Confiança(A → B) = P(A ∩ B) / P(A)

### Lift

Compara a confiança da regra com a frequência geral do consequente.

Lift(A → B) = Confiança(A → B) / P(B)

- Lift maior que 1: associação positiva.
- Lift igual a 1: independência.
- Lift menor que 1: associação negativa.

### Resultados da execução

- Atendimentos analisados: 1.705.
- Categorias distintas: 7.
- Suporte mínimo: 3%.
- Confiança mínima: 30%.
- Filtro adicional: lift maior que 1.
- Conjuntos frequentes encontrados: 11.
- Regras válidas encontradas: 3.

### Interpretação da regra encontrada

**EXAMES DE IMAGEM → EXAMES LABORATORIAIS**

| Métrica | Resultado |
|---|---:|
| Suporte | 6,22% |
| Confiança | 41,57% |
| Lift | 1,392 |

O suporte indica que aproximadamente 6,22% dos atendimentos analisados apresentaram simultaneamente exames de imagem e exames laboratoriais.

A confiança indica que 41,57% dos atendimentos que apresentaram exames de imagem também apresentaram exames laboratoriais.

O lift de 1,392 indica que a ocorrência conjunta dessas categorias foi aproximadamente 39,2% superior à esperada sob independência.

Essa foi a regra com maior lift encontrada na execução do Apriori.

### Aplicação ao negócio

A associação identificada pode auxiliar na avaliação do planejamento integrado das agendas, equipes, equipamentos e recursos dos serviços de exames de imagem e laboratoriais.

Os resultados foram obtidos diretamente dos dados exportados do Data Warehouse do projeto.

Como a base de dados é sintética, os resultados possuem finalidade acadêmica e não representam evidência clínica real. Associação não implica causalidade nem indicação clínica.

### Evidências

- `dados/cestas_atendimentos.csv`
- `resultados/regras_associacao.csv`
- `resultados/resumo_mineracao.txt`
- `docs/resultado_apriori_execucao.md`
- `docs/relatorio_2f_mineracao.md`