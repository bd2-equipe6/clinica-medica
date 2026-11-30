# Relatório – Parte do integrante 4 (Engenheiro de ETL)

> **Para o líder:** seções 2d e 2e do roteiro, questão de fixação 11 e a comparação de tempo
> OLTP x estrela x floco de neve. Os números vêm do banco `clinica` da equipe (PostgreSQL 18.4),
> com os dados do `GeradorDados` e o atendimento do `TesteFluxoCompleto`.
> **Uso de IA:** esta parte foi escrita com apoio do Claude (redação e organização do texto,
> scripts do ETL e da medição). Os resultados foram executados e conferidos no banco da equipe.

---

## 2d. ETL: extração, transformação e carga

ETL (*Extract, Transform, Load*) é o processo que leva os dados dos sistemas operacionais para o
Data Warehouse. Kimball e Caserta (2004) o dividem em três etapas:

- **Extração:** leitura dos dados na origem, sem alterar o sistema operacional.
- **Transformação:** limpeza (tratamento de nulos e erros), padronização (mesmos formatos e
  códigos), integração (juntar dados de várias tabelas ou fontes) e cálculo de medidas derivadas.
- **Carga:** gravação no modelo dimensional, trocando as chaves do sistema de origem pelas chaves
  substitutas do DW.

### Área de staging

A *staging area* é uma área intermediária onde os dados extraídos ficam guardados e são
transformados antes de chegar ao DW. Ela isola o sistema operacional (lido uma vez, sem
interferência das transformações) e permite conferir os dados antes da carga.

**No nosso sistema:** o ETL foi feito em SQL (funções PL/pgSQL, pasta `sql/etl/`) e usa o esquema
`staging`, separado do OLTP (`public`) e dos dois modelos (`dw` e `dw_floco`). A cada execução,
`staging.extrair_oltp()` esvazia o staging e copia o OLTP já transformado:

| Tabela de staging | Origem no OLTP |
|---|---|
| `stg_paciente` | `paciente` + `pessoa` (herança JOINED) + `convenio` |
| `stg_medico` | `medico` + `pessoa` |
| `stg_unidade` | `unidade` (endereço `@Embeddable`) |
| `stg_procedimento` | `procedimento` + `categoria_procedimento` |
| `stg_item_atendimento` | `item_atendimento` + `atendimento`, só atendimentos `REALIZADO` |

### Transformações aplicadas

| Transformação | Como foi feita | Exemplo real |
|---|---|---|
| Padronização de textos | função `staging.padronizar`: tira espaços, junta espaços repetidos e passa para maiúsculas | `Bradesco Saúde` → `BRADESCO SAÚDE`; `Clínica Vida - Goiânia` → `CLÍNICA VIDA - GOIÂNIA` |
| Tratamento de nulos | `COALESCE` com valor padrão | paciente sem convênio → `PARTICULAR` (47 pacientes); cidade nula → `NAO INFORMADO`; UF nula → `NI`; desconto nulo → `0` |
| Filtro de negócio | só itens de atendimentos `REALIZADO` | dos 2.961 itens do OLTP, 2.753 são de atendimentos realizados |
| Medidas derivadas | calculadas no staging | `valor_bruto = quantidade × valor_unitario`; `valor_liquido = valor_bruto − desconto` |
| Integração | junção das tabelas da herança e das associações | `pessoa` + `paciente` + `convenio` viram uma linha de `stg_paciente` |
| Chaves substitutas | colunas `SERIAL` (`sk_*`) geradas pelo DW; a chave do OLTP fica em `*_id` | `paciente_id = 21` tem `sk_paciente = 1` |
| Geração da dimensão Tempo | `generate_series`, um dia por linha, de 1º/jan do primeiro ano a 31/dez do último | 1.096 dias (2024 a 2026), com dia, mês, nome do mês, trimestre, semestre, ano e dia da semana |

A ordem de execução importa: primeiro as dimensões (Tempo, médico, unidade, procedimento e
paciente), depois a fato, porque a fato precisa das chaves substitutas das dimensões. No floco de
neve, os níveis de cima das hierarquias (estado, cidade, categoria) são carregados antes dos de baixo.
Toda a execução (`staging.executar_etl()`) roda numa única transação: se um passo falhar, nada é
gravado no DW.

### Carga inicial x carga incremental

- **Carga inicial:** primeira carga, com todo o histórico do sistema de origem.
- **Carga incremental:** nas execuções seguintes, só entra o que é novo ou mudou desde a última
  carga. Ela é mais rápida e preserva o que já está no DW (Kimball; Caserta, 2004).

**No nosso sistema:** a granularidade da fato é um procedimento realizado em um atendimento (um
`ItemAtendimento`), e cada linha guarda o `item_atendimento_id` do OLTP (coluna `UNIQUE`). A carga
da fato (`05_fato.sql`) insere só os itens cujo `item_atendimento_id` ainda não está na fato. As
dimensões fazem o mesmo pela chave natural: inserem os registros novos e atualizam os que mudaram.

As contagens antes e depois de cada execução ficam registradas na tabela `staging.log_carga`:

| Tabela | Carga inicial (antes → depois) | Carga incremental (antes → depois) |
|---|---|---|
| `staging.stg_item_atendimento` | 0 → 2.752 | 2.752 → 2.753 |
| `dw.dim_tempo` | 0 → 1.096 | sem alteração |
| `dw.dim_paciente` | 0 → 200 | sem alteração |
| `dw.dim_medico` | 0 → 20 | sem alteração |
| `dw.dim_unidade` | 0 → 5 | sem alteração |
| `dw.dim_procedimento` | 0 → 100 | sem alteração |
| `dw.fato_atendimento` | 0 → 2.752 | **2.752 → 2.753** |
| `dw_floco.dim_estado` / `dim_cidade` / `dim_categoria` | 0 → 2 / 5 / 7 | sem alteração |
| `dw_floco.fato_atendimento` | 0 → 2.752 | **2.752 → 2.753** |

A carga incremental foi feita depois de o `TesteFluxoCompleto` cadastrar um atendimento novo
pela aplicação JPA (atendimento 2001, item 2961, valor líquido R$ 544,00). Só esse item entrou nas
duas fatos, e o script `sql/validacao/teste_fluxo_completo.sql` confirmou: *"OK: o atendimento
chegou no DW com os mesmos valores"*. Rodar o ETL de novo sem mudanças no OLTP não altera
nenhuma tabela (diferença zero em todas). Depois da carga, OLTP e DW batem: 2.753 itens
realizados e R$ 641.863,75 de valor líquido nos dois lados, nos dois modelos.

### SCD tipo 2 na dimensão paciente

A dimensão paciente guarda o histórico da cidade (SCD tipo 2). Quando a cidade muda no OLTP, o ETL
fecha a versão atual (`data_fim` e `registro_atual = false`) e cria uma versão nova com outra chave
substituta. Nome e convênio são tratados como SCD tipo 1 (sobrescritos). A fato liga cada
atendimento à versão válida na data dele (`data_inicio <= data < data_fim`).

Teste feito no banco (dentro de uma transação desfeita no final, para não alterar a base da
equipe): o paciente 21 teve a cidade alterada de Goiânia para Rio Verde no OLTP e recebeu um
atendimento novo. Depois de rodar o ETL:

| sk_paciente | paciente_id | cidade | data_inicio | data_fim | registro_atual | linhas na fato |
|---|---|---|---|---|---|---|
| 1 | 21 | GOIÂNIA | 2023-07-10 | 2026-11-28 | false | 17 |
| 202 | 21 | RIO VERDE | 2026-11-28 | – | true | 1 |

Os 17 atendimentos antigos continuam contando para Goiânia e o novo conta para Rio Verde. Com
SCD tipo 1, os 17 atendimentos antigos passariam a aparecer como de Rio Verde, e a análise de
receita por cidade ao longo do tempo ficaria errada.

---

## 2e. OLAP x OLTP; ROLAP, MOLAP e HOLAP

**OLTP** (*Online Transaction Processing*) são os sistemas que executam as operações do dia a dia:
muitas transações curtas de inserção, alteração e consulta de poucos registros, com dados
normalizados e sempre atuais. **OLAP** (*Online Analytical Processing*), termo proposto por Codd,
Codd e Salley (1993), é o processamento voltado à análise: consultas que agregam grandes volumes de
dados históricos sob várias perspectivas (dimensões), sobre um modelo dimensional (Chaudhuri; Dayal,
1997).

No nosso trabalho, o OLTP é o sistema da clínica feito com JPA/Hibernate (esquema `public`), e o
OLAP é feito sobre o DW (esquemas `dw` e `dw_floco`), alimentado pelo ETL.

### Arquiteturas de servidores OLAP

| Arquitetura | Como armazena | Vantagens | Desvantagens |
|---|---|---|---|
| **ROLAP** (*Relational OLAP*) | em tabelas relacionais (estrela ou floco), e as agregações são calculadas por SQL na hora da consulta | aproveita o SGBD relacional, escala para grandes volumes, dados sempre atualizados após o ETL | consultas mais lentas que cubos pré-calculados quando o volume é muito grande |
| **MOLAP** (*Multidimensional OLAP*) | em cubos multidimensionais próprios, com as agregações pré-calculadas | respostas muito rápidas | cubo precisa ser reprocessado a cada carga, ocupa mais espaço e tem limite de volume |
| **HOLAP** (*Hybrid OLAP*) | dados detalhados no relacional e agregações em cubos | equilibra desempenho e volume | mais complexo de administrar |

**No nosso sistema, a arquitetura é ROLAP:** o DW está em tabelas do PostgreSQL e as operações
OLAP são consultas SQL com `GROUP BY ROLLUP` e `GROUPING`, que calculam os subtotais na hora (por
exemplo, receita por unidade, cidade, estado e total geral). Não há cubo pré-calculado.

### Operações OLAP

As operações navegam pelo cubo formado pela fato e suas dimensões: **roll-up** sobe na hierarquia
agregando (mês → trimestre → ano); **drill-down** desce para mais detalhe (ano → trimestre → mês);
**slice** fixa um valor em uma dimensão (só o ano de 2025); **dice** restringe várias dimensões ao
mesmo tempo (anos 2025 e 2026, duas unidades, duas categorias); e **pivot** gira o resultado, passando
uma dimensão das linhas para as colunas (unidades nas linhas e trimestres nas colunas). As consultas
da equipe para cada operação estão em `sql/olap/consultas_olap.sql` e são explicadas na questão 12.

---

## Comparação de tempo: OLTP x estrela x floco de neve

**Consulta:** o Roll-up 2 de `sql/olap/consultas_olap.sql`, receita líquida por unidade, com
subtotais por cidade, estado e total geral (`GROUP BY ROLLUP`). Ela foi escolhida porque percorre a
hierarquia unidade → cidade → estado, que é uma das dimensões normalizadas no floco de neve. As três
versões estão em `sql/olap/comparacao_tempo.sql`.

**Método:** PostgreSQL 18.4 no Windows, banco `clinica`. Cada versão foi executada 30 vezes com
`EXPLAIN (ANALYZE)`, alternando a ordem entre as três a cada rodada, depois de uma execução de
aquecimento. Foi usada a mediana do *Execution Time*. As três versões devolveram exatamente o mesmo
resultado (13 linhas, total de R$ 641.863,75).

| Modelo | Tabelas lidas | Junções | Mediana | Mínimo | Máximo |
|---|---|---|---|---|---|
| OLTP (`public`) | `item_atendimento`, `atendimento`, `unidade` | 2 | 3,19 ms | 3,08 ms | 3,62 ms |
| Estrela (`dw`) | `fato_atendimento`, `dim_unidade` | 1 | **2,49 ms** | 2,33 ms | 2,92 ms |
| Floco de neve (`dw_floco`) | `fato_atendimento`, `dim_unidade`, `dim_cidade`, `dim_estado` | 3 | 3,06 ms | 2,96 ms | 3,34 ms |

**Interpretação:**

1. **O estrela foi o mais rápido** (cerca de 22% mais rápido que o OLTP e 19% mais rápido que o
   floco), porque cidade e UF já estão dentro de `dim_unidade`: basta uma junção, e a medida
   `valor_liquido` já vem calculada.
2. **O floco de neve precisou de três junções** para a mesma informação (unidade → cidade → estado).
   Ele economiza espaço e evita repetir cidade e estado, mas paga isso em junções em cada consulta.
3. **O OLTP foi o mais lento** mesmo tendo menos junções que o floco, porque precisa ler a tabela de
   atendimentos para filtrar os `REALIZADO` e calcular o valor líquido linha a linha. No DW essas
   regras já foram aplicadas uma vez, no ETL.
4. **As diferenças são pequenas em valores absolutos** (menos de 1 ms) porque a base é pequena
   (2.753 linhas na fato, todas em memória). Com milhões de linhas, como em um DW real, o custo das
   junções extras e dos cálculos repetidos cresce junto com o volume. Além disso, consultas pesadas
   no OLTP concorreriam com as transações dos usuários da clínica, o que é um dos motivos para
   separar os dois ambientes.

---

## Questão 11 – Quadro comparativo OLTP x OLAP

| Critério | OLTP (sistema da clínica) | OLAP (Data Warehouse) |
|---|---|---|
| **Objetivo** | executar as operações do dia a dia: cadastrar paciente, registrar atendimento | apoiar decisões: receita por unidade, cidade, período e categoria |
| **Usuários** | recepcionistas, médicos, aplicação JPA | gestores e analistas da clínica |
| **Operações típicas** | `INSERT`, `UPDATE`, `DELETE` e `SELECT` de poucos registros (`em.persist(atendimento)`) | `SELECT` com agregações (`SUM`, `COUNT`, `GROUP BY ROLLUP`) sobre muitas linhas |
| **Volume por operação** | poucos registros (um atendimento e seus itens) | milhares de linhas (as 2.753 linhas da fato em uma consulta) |
| **Modelagem** | entidade-relacionamento normalizada (12 tabelas, herança `Pessoa` → `Paciente`/`Medico` em JOINED) | dimensional: estrela (1 fato + 5 dimensões) e floco de neve (dimensões normalizadas em hierarquias) |
| **Normalização** | alta (3FN), para evitar redundância e anomalias de atualização | baixa no estrela (cidade e UF repetidas em `dim_unidade`), para reduzir junções |
| **Histórico** | só o estado atual: se o paciente muda de cidade, o endereço é sobrescrito | guarda o histórico: SCD tipo 2 mantém as duas versões do paciente com datas de vigência |
| **Atualização dos dados** | em tempo real, a cada transação | periódica, pelo ETL (`staging.executar_etl()`); não volátil entre as cargas |
| **Chaves** | chaves do sistema (`IDENTITY`), como `paciente.id` | chaves substitutas (`sk_paciente`), independentes do OLTP |
| **Dados derivados** | não armazena valor bruto e líquido; calcula quando precisa | medidas já calculadas na fato (`valor_bruto`, `valor_liquido`) |
| **Prioridade de desempenho** | resposta rápida a muitas transações simultâneas, com integridade (ACID) | resposta rápida a consultas analíticas complexas |
| **Tempo de resposta na consulta de roll-up medida** | 3,19 ms, com 2 junções e cálculo das medidas | 2,49 ms no estrela (1 junção) |

---

## Referências citadas nesta parte

CHAUDHURI, S.; DAYAL, U. An overview of data warehousing and OLAP technology. **ACM SIGMOD Record**,
v. 26, n. 1, p. 65-74, 1997.

CODD, E. F.; CODD, S. B.; SALLEY, C. T. **Providing OLAP (On-Line Analytical Processing) to
user-analysts**: an IT mandate. [S. l.]: E. F. Codd & Associates, 1993.

ELMASRI, R.; NAVATHE, S. B. **Sistemas de banco de dados**. 7. ed. São Paulo: Pearson, 2018.

INMON, W. H. **Building the data warehouse**. 4. ed. Indianapolis: Wiley, 2005.

KIMBALL, R.; CASERTA, J. **The data warehouse ETL toolkit**. Indianapolis: Wiley, 2004.

KIMBALL, R.; ROSS, M. **The data warehouse toolkit**. 3. ed. Indianapolis: Wiley, 2013.

POSTGRESQL GLOBAL DEVELOPMENT GROUP. **PostgreSQL documentation**: GROUPING SETS, CUBE, and ROLLUP.
Disponível em: https://www.postgresql.org/docs/current/queries-table-expressions.html. Acesso em: 28 nov. 2026.
