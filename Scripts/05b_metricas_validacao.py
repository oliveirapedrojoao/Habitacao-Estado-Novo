"""05b — Métricas da validação manual (precisão por estrato e estimativa ponderada).
A amostra (data/meta/amostra_validacao.csv) foi rotulada à mão em data/meta/validacao_manual.csv.
As estimativas usam a pós-estratificação: cada item rotulado representa o seu estrato original;
a decisão final das regras atuais é reaplicada aos itens rotulados."""
import json, pathlib
import pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]
def main():
    v = pd.read_csv(ROOT / "data/meta/validacao_manual.csv")
    fl = pd.read_parquet(ROOT / "data/interim/flags.parquet")
    lex = pd.read_csv(ROOT / "lexico/lexico_habitacao.csv")
    ids = [i for i in lex.id if i not in ("U01", "U04", "U06", "F01", "F02", "R13")]
    v["positivo_final"] = (fl.loc[v.id, "regra"] != "").values
    v["n_termos"] = fl.loc[v.id, ids].sum(axis=1).values
    # tamanhos dos estratos no momento da amostragem (registados no ficheiro de amostra)
    sizes = json.loads((ROOT / "data/meta/amostra_estratos.json").read_text())
    est_tp = est_pos = est_fn = 0.0
    out = {"estratos": {}}
    for st, g in v.groupby("estrato"):
        w = sizes[st] / len(g)
        pos = g[g.positivo_final]
        est_pos += len(pos) * w; est_tp += pos.habitacao_manual.sum() * w
        est_fn += g[(~g.positivo_final) & (g.habitacao_manual == 1)].shape[0] * w
        out["estratos"][st] = dict(n_amostra=int(len(g)), tamanho_estrato=int(sizes[st]),
                                   precisao_amostra=round(float(g.habitacao_manual.mean()), 3) if st != "rejeitado" else None,
                                   prop_habitacao_entre_rejeitados=round(float(g.habitacao_manual.mean()), 3) if st == "rejeitado" else None)
    out["precisao_estimada"] = round(est_tp / est_pos, 3)
    sub = v[v.positivo_final & (v.n_termos >= 2)]
    out["precisao_amostra_substantivas_(>=2_termos)"] = round(float(sub.habitacao_manual.mean()), 3)
    out["n_amostra_substantivas"] = int(len(sub))
    out["recall_estimado_entre_candidatos_lexicais"] = round(est_tp / (est_tp + est_fn), 3)
    out["nota"] = ("Recall medido apenas sobre parágrafos que contêm algum termo do léxico; "
                   "parágrafos sobre habitação sem qualquer termo do léxico não são medidos.")
    (ROOT / "data/meta/validacao_metricas.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps(out, ensure_ascii=False, indent=1))
if __name__ == "__main__":
    main()
