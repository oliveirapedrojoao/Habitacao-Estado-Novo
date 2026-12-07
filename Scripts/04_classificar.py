"""04 — Identificar parágrafos sobre habitação (regras transparentes e validadas manualmente).
Um parágrafo é classificado como 'habitação' se:
 (a) contém um termo FORTE do léxico (não neutralizado por uma exclusão específica), ou
 (b) contém um termo AMBÍGUO-gatilho com uma palavra de contexto habitacional a ±200 caracteres
     e sem marcador de exclusão nessa mesma janela, ou
 (c) contém um termo ambíguo de arrendamento (renda, senhorio, arrendamento, despejo, avaliação fiscal)
     num número do Diário/Actas que é um debate de inquilinato urbano (≥3 parágrafos com termos fortes
     de inquilinato e mais do dobro dos parágrafos com marcadores rurais), sem exclusão no parágrafo.
Termos de domínio (urbanização, construção civil, expropriação, crédito, previdência) não disparam a
classificação: servem apenas para etiquetar passagens já classificadas.
Saídas: data/interim/flags.parquet, data/processed/passagens_habitacao.parquet, data/meta/classificacao_resumo.json
"""
import re, json, pathlib, sys
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
CTX = re.compile(r"\bcasas?\b|habita[çc]|pr[ée]dios? urbanos?|\binquilin|\bmoradias?\b|\bandar(?:es)?\b|\bbairros?\b|\bquartos?\b|\bfogos\b|\blares?\b|\barrendat[áa]rios? (?:urbanos?|habitacionais)|\bconstru[çc][ãa]o de (?:casas|prédios|habita)|\bfam[íi]lias?\b|\bconstru[çc](?:ões|ão) (?:modestas|urbanas|novas)|\bedif[íi]cios? de (?:habita|rendimento)")
# contexto alargado para termos de habitação precária e alojamento
CTX_LARGO = re.compile(CTX.pattern + r"|\bpobres\b|\bmis[ée]ria\b|\bhigiene\b|\binsalubr|\bcrian[çc]as\b|\burban[oa]s?\b|\bpopula[çc](?:ão|ões)\b|\bconforto\b")
TERMOS_LARGOS = {"C01", "C05", "C06", "C07", "C08", "H06"}
INST = re.compile(r"\b(?:esta|nesta|desta|da|a|na|pela|à|naquela|nessa) casa\b(?! de)|casas? do povo|casas? dos pescadores|casas? de (?:sa[úu]de|correc|reclus|espect|trabalho|deten|assist|penhores|jogo|câmara)|casa pia|casa de bragan[çc]a")
RENT_STRONG = ["R02", "R03", "R04", "R07", "R11", "R12", "R14", "R15"]
RENT_AMB = ["R01", "R05", "R06", "R08", "R09", "R13"]
NEUTRALIZE = {"X09": ["R02"]}  # exclusão que anula um termo forte específico

def main():
    df = pd.read_parquet(ROOT / "data/interim/paragrafos.parquet")
    lex = pd.read_csv(ROOT / "lexico/lexico_habitacao.csv")
    exc = pd.read_csv(ROOT / "lexico/exclusoes.csv")
    low = df["texto"].str.lower()
    flags = pd.DataFrame(index=df.index)
    for _, t in lex.iterrows():
        flags[t["id"]] = low.str.contains(t["regex"], regex=True)
    for _, t in exc.iterrows():
        flags[t["id"]] = low.str.contains(t["regex"], regex=True)
    forte = lex.loc[lex.tipo == "forte", "id"].tolist()
    amb_trig = lex.loc[(lex.tipo == "ambiguo") & lex.gatilho, "id"].tolist()
    exc_ids = exc["id"].tolist()
    # (a) termos fortes, com neutralizações
    F = flags[forte].copy()
    for x, ids in NEUTRALIZE.items():
        for i in ids:
            F.loc[flags[x], i] = False
    rule_a = F.any(axis=1)
    # (b) ambíguos com contexto na janela
    exc_rx = re.compile("|".join(f"(?:{r})" for r in exc["regex"]))
    amb_rx = {r["id"]: re.compile(r["regex"]) for _, r in lex.iterrows() if r["id"] in amb_trig}
    # documentos dominados pelo arrendamento rural: termos ambíguos de arrendamento não contam
    rs0 = flags[RENT_STRONG].any(axis=1)
    d0 = pd.DataFrame({"doc": df.doc_id, "rs": rs0, "rural": flags["X04"]}).groupby("doc").sum()
    rural_docs = set(d0.index[(d0.rural >= 5) & (d0.rural > d0.rs)])
    in_rural = df.doc_id.isin(rural_docs)
    cand = flags.index[(~rule_a) & flags[amb_trig].any(axis=1)]
    rule_b = pd.Series(False, index=df.index)
    for i in cand:
        s = low.at[i]; s_ctx = INST.sub(" ", s)
        ok = False
        for tid, rx in amb_rx.items():
            if not flags.at[i, tid]:
                continue
            if tid in RENT_AMB and in_rural.at[i]:
                continue
            for m in rx.finditer(s):
                a, b = max(0, m.start() - 200), m.end() + 200
                win = s_ctx[a:b]
                ctx_rx = CTX_LARGO if tid in TERMOS_LARGOS else CTX
                if ctx_rx.search(win) and not exc_rx.search(s[a:b]):
                    ok = True; break
            if ok: break
        rule_b.at[i] = ok
    # (c) debates de inquilinato urbano ao nível do documento
    rs = flags[RENT_STRONG].any(axis=1) & F[RENT_STRONG].any(axis=1)
    doc = pd.DataFrame({"doc": df.doc_id, "rs": rs, "rural": flags["X04"]}).groupby("doc").sum()
    inq_docs = set(doc.index[(doc.rs >= 3) & (doc.rs > 2 * doc.rural)])
    rule_c = (~rule_a) & (~rule_b) & df.doc_id.isin(inq_docs) & flags[RENT_AMB].any(axis=1) & ~flags[exc_ids].any(axis=1)
    hab = rule_a | rule_b | rule_c
    flags["regra"] = np.select([rule_a, rule_b, rule_c], ["a_forte", "b_contexto", "c_debate_inquilinato"], "")
    flags.to_parquet(ROOT / "data/interim/flags.parquet")
    out = df.loc[hab].copy()
    out["regra"] = flags.loc[hab, "regra"]
    allids = lex["id"].tolist()
    out["termos"] = [";".join(c for c in allids if flags.at[i, c]) for i in out.index]
    out["exclusoes"] = [";".join(c for c in exc_ids if flags.at[i, c]) for i in out.index]
    out.to_parquet(ROOT / "data/processed/passagens_habitacao.parquet")
    res = dict(documentos_rurais=sorted(rural_docs), paragrafos_corpus=int(len(df)), regra_a=int(rule_a.sum()), regra_b=int(rule_b.sum()), regra_c=int(rule_c.sum()),
               candidatos_ambiguos=int(len(cand)), total=int(hab.sum()), documentos=int(out.doc_id.nunique()),
               documentos_inquilinato=sorted(inq_docs))
    (ROOT / "data/meta/classificacao_resumo.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print({k: v for k, v in res.items() if not k.startswith("documentos_")}, len(inq_docs), file=sys.stderr)

if __name__ == "__main__":
    main()
