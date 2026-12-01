# Técnica de mineração escolhida

## 1. Algoritmo Apriori

Escolhemos regras de associação com o algoritmo Apriori para identificar quais categorias de procedimentos aparecem conjuntamente em um mesmo atendimento.

## 2. Justificativa da escolha

A tabela fato possui uma linha por item de atendimento. Ao agrupar os registros pelo `atendimento_id`, cada atendimento representa uma cesta de categorias de procedimentos.

Foram utilizadas as sete categorias existentes no Data Warehouse, em vez dos 100 procedimentos individuais, para reduzir a dispersão dos dados e facilitar a identificação de associações relevantes.

## 3. Comparação com outras técnicas

- **K-means:** poderia agrupar pacientes com características semelhantes, mas a geração sintética dos dados limita a identificação de padrões significativos.
- **Árvore de decisão:** poderia ser utilizada para prever cancelamentos. Entretanto, os cancelamentos são gerados aleatoriamente e não possuem itens na tabela fato.
- **Apriori:** permite explorar diretamente as combinações de categorias presentes nos atendimentos, sendo a técnica mais adequada ao objetivo escolhido.

## 4. Preparação dos dados

Os dados foram extraídos diretamente do modelo estrela do Data Warehouse.

Consulta utilizada:

```sql
SELECT DISTINCT f.atendimento_id, p.categoria
FROM dw.fato_atendimento f
JOIN dw.dim_procedimento p
    ON p.sk_procedimento = f.sk_procedimento
ORDER BY f.atendimento_id, p.categoria;
```

A extração retornou 2.460 registros, correspondentes a 1.705 atendimentos e sete categorias distintas.

Cada atendimento foi transformado em uma cesta, utilizando valores booleanos para representar a presença ou ausência de cada categoria.

## 5. Execução no Windows

### 5.1. Instalar as dependências

No PowerShell, na raiz do projeto:

```powershell
python -m pip install -r requirements-mineracao.txt
```

### 5.2. Exportar os dados

No psql, iniciado a partir da raiz do projeto, execute em uma única linha:

```sql
\copy (SELECT DISTINCT f.atendimento_id, p.categoria FROM dw.fato_atendimento f JOIN dw.dim_procedimento p ON p.sk_procedimento = f.sk_procedimento ORDER BY f.atendimento_id, p.categoria) TO 'dados/cestas_atendimentos.csv' WITH (FORMAT CSV, HEADER TRUE, ENCODING 'UTF8');
```

Resultado obtido:

```text
COPY 2460
```

### 5.3. Executar o Apriori

No PowerShell:

```powershell
python sql/mineracao/02_apriori.py
```

## 6. Parâmetros utilizados

| Parâmetro | Valor |
|---|---:|
| Suporte mínimo | 3% |
| Confiança mínima | 30% |
| Lift | Maior que 1 |

Os parâmetros iniciais foram suficientes para identificar três regras válidas, não sendo necessário reduzi-los.

## 7. Resultados da execução

| Indicador | Resultado |
|---|---:|
| Registros exportados | 2.460 |
| Atendimentos analisados | 1.705 |
| Categorias distintas | 7 |
| Conjuntos frequentes | 11 |
| Regras válidas | 3 |

### Regras encontradas

| Regra | Suporte | Confiança | Lift |
|---|---:|---:|---:|
| Exames de imagem → Exames laboratoriais | 6,22% | 41,57% | 1,392 |
| Vacinas → Consultas | 6,33% | 100% | 1,382 |
| Terapias → Consultas | 6,22% | 100% | 1,382 |

## 8. Interpretação dos resultados

- **Exames de imagem e laboratoriais:** avaliar o planejamento integrado das agendas e dos recursos necessários para ambos os serviços.
- **Vacinas e consultas:** avaliar a organização conjunta dos atendimentos e a disponibilidade de profissionais e materiais.
- **Terapias e consultas:** avaliar a integração das agendas e o planejamento da capacidade operacional.

## 9. Arquivos do projeto

| Arquivo | Finalidade |
|---|---|
| `sql/mineracao/01_preparar_cestas.sql` | Consulta de preparação |
| `sql/mineracao/02_apriori.py` | Implementação do algoritmo |
| `requirements-mineracao.txt` | Dependências Python |
| `dados/cestas_atendimentos.csv` | Dados exportados do DW |
| `resultados/regras_associacao.csv` | Regras encontradas |
| `resultados/resumo_mineracao.txt` | Resumo da execução |
| `docs/resultado_apriori_execucao.md` | Evidência da execução |
| `docs/relatorio_2f_mineracao.md` | Relatório acadêmico |
| `docs/questoes_12_e_13.md` | Respostas das questões |

## 10. Limitações

Os resultados foram obtidos pela execução do Apriori sobre os dados efetivamente exportados do Data Warehouse do projeto, sem utilizar cestas de uma simulação complementar.

Entretanto, os dados originais são sintéticos e refletem as regras programadas no gerador de dados.

Portanto, os resultados possuem finalidade acadêmica e não representam evidência clínica real. Associação não implica causalidade nem indicação clínica.