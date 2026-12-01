# Relatório 2f — Mineração de dados: KDD, tarefas e algoritmos

## 1. Processo KDD no projeto Clínica Médica

KDD (Knowledge Discovery in Databases) é o processo de transformar dados armazenados em conhecimento útil.

No projeto, o processo começa nos atendimentos e itens do OLTP, passa pela preparação no ETL e termina na análise das associações entre categorias de procedimentos no Data Warehouse.

1. **Seleção:** selecionar os registros da tabela `dw.fato_atendimento` e suas categorias em `dw.dim_procedimento`.
2. **Pré-processamento:** remover valores nulos, considerar categorias válidas e agrupar os itens pelo `atendimento_id`.
3. **Transformação:** transformar cada atendimento em uma cesta de categorias distintas, representadas por valores booleanos.
4. **Mineração:** aplicar o algoritmo Apriori para encontrar conjuntos frequentes e gerar regras de associação.
5. **Interpretação e avaliação:** analisar suporte, confiança e lift, identificando associações relevantes para o negócio.

## 2. Tarefas de mineração

- **Classificação:** prevê uma classe ou categoria a partir de dados rotulados.
- **Agrupamento (clusterização):** identifica grupos de registros semelhantes, como pacientes com frequência de atendimento e valores gastos semelhantes.
- **Associação:** identifica itens que aparecem juntos em transações.
- **Regressão:** estima valores numéricos, como o valor líquido esperado de um atendimento.

## 3. Algoritmos representativos

- **Árvore de decisão:** utilizada para classificação e regressão.
- **K-means:** utilizado para agrupamento de registros semelhantes.
- **Apriori:** utilizado para identificação de conjuntos frequentes e regras de associação.
- **Regressão linear:** utilizada para estimar valores numéricos.

## 4. Justificativa da escolha do Apriori

O algoritmo Apriori foi escolhido porque a granularidade da tabela fato corresponde a uma linha por item de atendimento.

Dessa forma, é possível agrupar os procedimentos pelo identificador do atendimento e identificar categorias que ocorrem conjuntamente.

A técnica também atende à necessidade de apresentar uma regra de associação na questão 13.

## 5. Preparação dos dados

Os dados foram extraídos diretamente do Data Warehouse PostgreSQL, utilizando as tabelas `dw.fato_atendimento` e `dw.dim_procedimento`.

Foram exportados 2.460 registros distintos de associações entre atendimentos e categorias para o arquivo `dados/cestas_atendimentos.csv`.

O processamento foi realizado pelo script `sql/mineracao/02_apriori.py`, utilizando Python e a biblioteca mlxtend.

## 6. Parâmetros utilizados

- Suporte mínimo: 3%.
- Confiança mínima: 30%.
- Filtro adicional: lift maior que 1.

## 7. Resultados obtidos

| Indicador | Resultado |
|---|---:|
| Atendimentos analisados | 1.705 |
| Registros exportados | 2.460 |
| Categorias distintas | 7 |
| Conjuntos frequentes | 11 |
| Regras de associação válidas | 3 |

### Regras de associação encontradas

| Antecedente | Consequente | Suporte | Confiança | Lift |
|---|---|---:|---:|---:|
| Exames de imagem | Exames laboratoriais | 6,22% | 41,57% | 1,392 |
| Vacinas | Consultas | 6,33% | 100% | 1,382 |
| Terapias | Consultas | 6,22% | 100% | 1,382 |

O suporte representa a proporção de atendimentos que apresentam ambos os itens da regra.

A confiança representa a probabilidade de ocorrência do consequente quando o antecedente está presente.

O lift indica a força da associação em relação à ocorrência esperada sob independência. Valores superiores a 1 indicam associação positiva.

## 8. Conclusões de negócio

### 8.1. Exames de imagem e exames laboratoriais

Entre os atendimentos com exames de imagem, 41,57% também apresentaram exames laboratoriais.

O lift de 1,392 indica que essa combinação ocorre aproximadamente 39,2% mais frequentemente do que seria esperado sob independência.

A clínica poderia avaliar o planejamento integrado das agendas, equipes e recursos desses dois serviços.

### 8.2. Vacinas e consultas

Todos os atendimentos com vacinas na base analisada também apresentaram consultas, resultando em confiança de 100% e lift de 1,382.

Essa associação pode auxiliar no planejamento conjunto das agendas de consultas e vacinação, bem como na disponibilidade de profissionais e materiais.

### 8.3. Terapias e consultas

Todos os atendimentos com terapias na base analisada também apresentaram consultas, com confiança de 100% e lift de 1,382.

Esse resultado sugere uma oportunidade de avaliar a organização integrada das agendas de consultas e terapias, considerando a capacidade operacional da clínica.

## 9. Arquivos e evidências da execução

- `sql/mineracao/01_preparar_cestas.sql`
- `sql/mineracao/02_apriori.py`
- `dados/cestas_atendimentos.csv`
- `resultados/regras_associacao.csv`
- `resultados/resumo_mineracao.txt`
- `docs/resultado_apriori_execucao.md`
- `requirements-mineracao.txt`

## 10. Limitações

Os dados do projeto são sintéticos e foram gerados por regras programadas. Entretanto, os resultados apresentados foram efetivamente obtidos pela execução do algoritmo Apriori sobre os dados exportados do Data Warehouse do projeto.

As associações identificadas descrevem a massa de dados acadêmica e não constituem evidência de comportamento clínico real.

Associação não implica causalidade nem indicação clínica.

## 11. Conclusão

A aplicação do algoritmo Apriori permitiu identificar três regras de associação entre categorias de procedimentos, atendendo aos parâmetros mínimos estabelecidos.

Os resultados demonstram como a mineração de dados, integrada ao Data Warehouse, pode apoiar análises gerenciais e o planejamento operacional de uma clínica médica.