"""05 — Gerar amostra estratificada para validação manual da classificação (semente fixa).
Saída: data/meta/amostra_validacao.csv (a rotulagem manual fica em data/meta/validacao_manual.csv)."""
import pathlib, re
import pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]
SEED = 2026
def main():
    df = pd.read_parquet(ROOT / "data/interim/paragrafos.parquet")
    fl = pd.read_parquet(ROOT / "data/interim/flags.parquet")
    lex = pd.read_csv(ROOT / "lexico/lexico_habitacao.csv").set_index("id")
    trig = lex[(lex.tipo == "ambiguo") & lex.gatilho].index.tolist()
    strata = {"a_forte": (fl.regra == "a_forte", 60), "b_contexto": (fl.regra == "b_contexto", 40),
              "c_debate_inquilinato": (fl.regra == "c_debate_inquilinato", 30),
              "rejeitado": ((fl.regra == "") & fl[trig].any(axis=1), 50)}
    rows = []
    for name, (mask, n) in strata.items():
        idx = fl.index[mask].to_series().sample(n, random_state=SEED)
        for i in idx:
            ids = [c for c in lex.index if fl.at[i, c]]
            t = df.at[i, "texto"]; m = re.search(lex.loc[ids[0], "regex"], t.lower()) if ids else None
            a = max(0, m.start() - 150) if m else 0
            rows.append(dict(id=i, estrato=name, data=df.at[i, "data"], doc_id=df.at[i, "doc_id"], termos=";".join(ids), excerto=t[a:a + 320]))
    pd.DataFrame(rows).to_csv(ROOT / "data/meta/amostra_validacao.csv", index=False)
if __name__ == "__main__":
    main()
