"""
Apriori sobre categorias de procedimentos por atendimento.
Entrada: dados/cestas_atendimentos.csv (colunas atendimento_id,categoria).
Saídas: resultados/regras_associacao.csv e resultados/resumo_mineracao.txt
"""
from pathlib import Path
import argparse
import pandas as pd
from mlxtend.preprocessing import TransactionEncoder
from mlxtend.frequent_patterns import apriori, association_rules

ROOT = Path(__file__).resolve().parents[2]
ARQ_ENTRADA = ROOT / "dados" / "cestas_atendimentos.csv"
DIR_SAIDA = ROOT / "resultados"
DIR_SAIDA.mkdir(exist_ok=True)

if not ARQ_ENTRADA.exists():
    raise SystemExit(
        f"Arquivo não encontrado: {ARQ_ENTRADA}\n"
        "Exporte a consulta sql/mineracao/01_preparar_cestas.sql para esse caminho."
    )

df = pd.read_csv(ARQ_ENTRADA, encoding="utf-8-sig", dtype={"atendimento_id": str})
obrigatorias = {"atendimento_id", "categoria"}
if not obrigatorias.issubset(df.columns):
    raise SystemExit("O CSV precisa conter as colunas atendimento_id e categoria.")

df = df.dropna(subset=["atendimento_id", "categoria"])
df["categoria"] = df["categoria"].astype(str).str.strip()
df["atendimento_id"] = df["atendimento_id"].str.strip()
df = df[(df["categoria"] != "") & (df["atendimento_id"] != "")].drop_duplicates(subset=["atendimento_id", "categoria"])
cestas = (df.groupby("atendimento_id")["categoria"]
            .apply(lambda x: sorted(set(x))).tolist())
cestas = [c for c in cestas if c]

if len(cestas) < 2:
    raise SystemExit("Não há atendimentos suficientes para executar Apriori.")

te = TransactionEncoder()
matriz = te.fit(cestas).transform(cestas)
transacoes = pd.DataFrame(matriz, columns=te.columns_)

parser = argparse.ArgumentParser()
parser.add_argument("--support", type=float, default=0.03)
parser.add_argument("--confidence", type=float, default=0.30)
args = parser.parse_args()
min_support, min_confidence = args.support, args.confidence
if not (0 < min_support <= 1 and 0 < min_confidence <= 1):
    parser.error("Suporte e confiança devem estar entre 0 (exclusive) e 1.")
itemsets = apriori(transacoes, min_support=min_support, use_colnames=True)

if itemsets.empty or itemsets["itemsets"].map(len).max() < 2:
    regras = pd.DataFrame()
else:
    regras = association_rules(itemsets, metric="confidence",
                               min_threshold=min_confidence)
    if not regras.empty:
        regras = regras[regras["lift"] > 1].copy()
        regras["antecedents"] = regras["antecedents"].apply(
            lambda x: ", ".join(sorted(x)))
        regras["consequents"] = regras["consequents"].apply(
            lambda x: ", ".join(sorted(x)))
        regras = regras.sort_values(
            ["lift", "confidence", "support"], ascending=False)

if not regras.empty:
    colunas = ["antecedents", "consequents", "support",
               "confidence", "lift"]
    regras[colunas].to_csv(DIR_SAIDA / "regras_associacao.csv",
                           index=False, encoding="utf-8-sig")
else:
    pd.DataFrame(columns=["antecedents","consequents","support",
                          "confidence","lift"]).to_csv(
        DIR_SAIDA / "regras_associacao.csv", index=False, encoding="utf-8-sig")

linhas = [
    "RELATÓRIO DE MINERAÇÃO - APRIORI",
    f"Atendimentos analisados: {len(cestas)}",
    f"Categorias distintas: {len(te.columns_)}",
    f"Suporte mínimo: {min_support:.0%}",
    f"Confiança mínima: {min_confidence:.0%}",
    "Filtro adicional: lift > 1",
    f"Conjuntos frequentes encontrados: {len(itemsets)}",
    f"Regras após os filtros: {len(regras)}",
    "",
]
if regras.empty:
    linhas += [
        "Nenhuma regra passou pelos parâmetros definidos.",
        "Teste suporte mínimo de 0.02 ou 0.01, mantendo o registro dos parâmetros.",
        "Não invente regra: a interpretação depende de uma regra efetivamente encontrada."
    ]
else:
    linhas.append("TRÊS PRINCIPAIS REGRAS (ordenadas por lift):")
    for i, r in regras.head(3).reset_index(drop=True).iterrows():
        linhas.append(
            f"{i+1}. {r['antecedents']} -> {r['consequents']} | "
            f"suporte={r['support']:.3f} ({r['support']:.1%}) | "
            f"confiança={r['confidence']:.3f} ({r['confidence']:.1%}) | "
            f"lift={r['lift']:.3f}"
        )
    linhas += [
        "",
        "PONTOS PARA DISCUSSÃO DE NEGÓCIO:",
        "1. A regra com maior lift indica a combinação mais acima da ocorrência esperada ao acaso.",
        "2. A confiança informa a proporção de atendimentos com o antecedente que também tiveram o consequente.",
        "3. O suporte mostra a representatividade da combinação no conjunto total; priorize regras com suporte suficiente.",
        "As conclusões devem ser revisadas considerando a frequência absoluta e o contexto da clínica."
    ]
(DIR_SAIDA / "resumo_mineracao.txt").write_text(
    "\n".join(linhas), encoding="utf-8")
doc = ["# Resultado Apriori — CSV exportado do DW", "", "Dados sintéticos do projeto; não representam evidência clínica real.", "", "```text", *linhas, "```", "", "## Interpretações para revisão"]
for i, r in regras.head(3).reset_index(drop=True).iterrows():
    doc.append(f"{i+1}. **{r['antecedents']} → {r['consequents']}**: suporte {r['support']:.2%}, confiança {r['confidence']:.2%}, lift {r['lift']:.3f}. Avaliar disponibilidade conjunta de recursos para essas categorias; associação não implica indicação clínica.")
if len(regras) < 3:
    doc.append("Menos de três regras encontradas: revisar parâmetros com justificativa ou documentar a limitação. Não inventar conclusões.")
(ROOT / "docs" / "resultado_apriori_execucao.md").write_text("\n".join(doc)+"\n", encoding="utf-8")
print("\n".join(linhas))
