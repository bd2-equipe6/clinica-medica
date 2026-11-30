-- Comparação de tempo: a mesma consulta no OLTP, no modelo estrela e no floco de neve
--
-- Consulta escolhida: Roll-up 2 de consultas_olap.sql (integrante 5)
-- "receita líquida por unidade, subindo para cidade, estado e total geral"
--
-- Ela foi escolhida porque percorre a hierarquia unidade -> cidade -> estado,
-- que é justamente uma das dimensões normalizadas no floco de neve. Assim a
-- diferença de junções entre os três modelos aparece:
--
--   modelo      junções  tabelas lidas
--   OLTP        2        item_atendimento, atendimento, unidade
--   estrela     1        fato_atendimento, dim_unidade
--   floco       3        fato_atendimento, dim_unidade, dim_cidade, dim_estado
--
-- As três devolvem os mesmos valores (o OLTP com os textos sem padronização).
--
-- Como medir: rodar cada consulta com EXPLAIN (ANALYZE) várias vezes e olhar
-- o "Execution Time" (ou ligar \timing no psql). A medição da equipe rodou
-- cada uma 30 vezes, alternando a ordem, e usou a mediana.


-- 1) OLTP (esquema public)
-- Precisa filtrar os atendimentos REALIZADOS e calcular o valor líquido na
-- hora, porque no OLTP essas regras não estão prontas como no DW.

SELECT CASE GROUPING(u.uf, u.cidade, u.nome)
            WHEN 0 THEN 'unidade'
            WHEN 1 THEN 'cidade'
            WHEN 3 THEN 'estado'
            ELSE 'total geral'
       END AS nivel,
       u.uf, u.cidade, u.nome AS unidade,
       COUNT(DISTINCT a.id) AS atendimentos,
       SUM(i.quantidade * i.valor_unitario - COALESCE(i.desconto, 0)) AS receita_liquida
FROM public.item_atendimento i
INNER JOIN public.atendimento a ON a.id = i.atendimento_id
INNER JOIN public.unidade u     ON u.id = a.unidade_id
WHERE a.statusatendimento = 'REALIZADO'
GROUP BY ROLLUP (u.uf, u.cidade, u.nome)
ORDER BY u.uf, u.cidade, u.nome;


-- 2) Modelo estrela (esquema dw)
-- Cidade e UF estão dentro da própria dim_unidade: uma junção só.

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


-- 3) Modelo floco de neve (esquema dw_floco)
-- A hierarquia está normalizada: unidade -> cidade -> estado (três junções).

SELECT CASE GROUPING(e.uf, c.nome, u.nome)
            WHEN 0 THEN 'unidade'
            WHEN 1 THEN 'cidade'
            WHEN 3 THEN 'estado'
            ELSE 'total geral'
       END AS nivel,
       e.uf, c.nome AS cidade, u.nome AS unidade,
       COUNT(DISTINCT f.atendimento_id) AS atendimentos,
       SUM(f.valor_liquido) AS receita_liquida
FROM dw_floco.fato_atendimento f
INNER JOIN dw_floco.dim_unidade u ON u.sk_unidade = f.sk_unidade
INNER JOIN dw_floco.dim_cidade c  ON c.sk_cidade  = u.sk_cidade
INNER JOIN dw_floco.dim_estado e  ON e.sk_estado  = c.sk_estado
GROUP BY ROLLUP (e.uf, c.nome, u.nome)
ORDER BY e.uf, c.nome, u.nome;
