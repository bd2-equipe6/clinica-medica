# Evidências de validação — Integrante 5

Execução registrada em 30/11/2026 no PostgreSQL local.

- OLTP: 2.000 atendimentos e 2.960 itens.
- Staging, fato estrela e fato floco: 2.752 itens cada; receita líquida das fatos R$ 641.319,75.
- SCD2: alteração da cidade do paciente 21; 200 para 201 versões em cada dimensão, versão anterior inativa e nova ativa.
- Incremental: inserção de um item de R$ 320 em transação; staging e fatos receberam um item; repetição do ETL sem diferenças; rollback restaurou as contagens iniciais. A alteração SCD2 anterior foi mantida.
- OLAP: 14 consultas (dez operações, etapas de drill-down e CUBE). Linhas por consulta, na ordem do arquivo: 43, 13, 3, 4, 3, 7, 24, 7, 5, 8, 6, 5, 7, 95. Total geral: 1.705 atendimentos distintos e R$ 641.319,75.
- Apriori: 2.460 pares atendimento/categoria; 1.705 cestas; 7 categorias; 11 conjuntos frequentes; 3 regras. Métricas verificadas independentemente a partir do CSV.

Os números correspondem à carga testada, não a uma nova execução do PostgreSQL durante o empacotamento. Dados sintéticos, sem validade clínica.
