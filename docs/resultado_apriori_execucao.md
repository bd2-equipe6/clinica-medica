# Resultado Apriori — CSV exportado do DW

Dados sintéticos do projeto; não representam evidência clínica real.

```text
RELATÓRIO DE MINERAÇÃO - APRIORI
Atendimentos analisados: 1705
Categorias distintas: 7
Suporte mínimo: 3%
Confiança mínima: 30%
Filtro adicional: lift > 1
Conjuntos frequentes encontrados: 11
Regras após os filtros: 3

TRÊS PRINCIPAIS REGRAS (ordenadas por lift):
1. EXAMES DE IMAGEM -> EXAMES LABORATORIAIS | suporte=0.062 (6.2%) | confiança=0.416 (41.6%) | lift=1.392
2. VACINAS -> CONSULTAS | suporte=0.063 (6.3%) | confiança=1.000 (100.0%) | lift=1.382
3. TERAPIAS -> CONSULTAS | suporte=0.062 (6.2%) | confiança=1.000 (100.0%) | lift=1.382

PONTOS PARA DISCUSSÃO DE NEGÓCIO:
1. A regra com maior lift indica a combinação mais acima da ocorrência esperada ao acaso.
2. A confiança informa a proporção de atendimentos com o antecedente que também tiveram o consequente.
3. O suporte mostra a representatividade da combinação no conjunto total; priorize regras com suporte suficiente.
As conclusões devem ser revisadas considerando a frequência absoluta e o contexto da clínica.
```

## Interpretações para revisão
1. **EXAMES DE IMAGEM → EXAMES LABORATORIAIS**: suporte 6.22%, confiança 41.57%, lift 1.392. Avaliar disponibilidade conjunta de recursos para essas categorias; associação não implica indicação clínica.
2. **VACINAS → CONSULTAS**: suporte 6.33%, confiança 100.00%, lift 1.382. Avaliar disponibilidade conjunta de recursos para essas categorias; associação não implica indicação clínica.
3. **TERAPIAS → CONSULTAS**: suporte 6.22%, confiança 100.00%, lift 1.382. Avaliar disponibilidade conjunta de recursos para essas categorias; associação não implica indicação clínica.
