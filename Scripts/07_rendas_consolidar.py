"""07 — Consolidar as anotações manuais das rendas em tabelas finais.
Saídas: data/processed/rendas_valores.csv, rendas_variacoes.csv, rendas_esforco.csv"""
import pathlib, sys, importlib.util
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]

def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "anotacoes" / f"{name}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def page_url(inv, doc_id, pag):
    return f"{inv.at[doc_id, 'url']}/{int(pag)}"

def main():
    inv = pd.read_csv(ROOT / "data/processed/inventario_corrigido.csv").set_index("doc_id")
    pas = pd.read_parquet(ROOT / "data/processed/passagens_habitacao.parquet")
    cv = pd.read_csv(ROOT / "data/interim/rendas_valores_candidatos.csv").set_index("cand_id")
    cc = pd.read_csv(ROOT / "data/interim/rendas_variacoes_candidatos.csv").set_index("cand_id")
    av = load("anotacao_rendas_valores"); ac = load("anotacao_rendas_variacoes")
    rows = []
    def add(cid, tipo, local, seg, val, anoref, nota, origem):
        r = cv.loc[cid]; par = pas.loc[r.par_id]
        rows.append(dict(id_candidato=cid, origem=origem, data=r.data, ano=int(r.data[:4]),
                         ano_referencia=int(anoref) if anoref else int(r.data[:4]), publicacao=r.publicacao.upper(),
                         legislatura=par.legislatura, doc_id=r.doc_id, pagina=int(r.pagina),
                         orador=par.orador if isinstance(par.orador, str) else "", tipo=tipo, local=local, segmento=seg,
                         valor_mensal_esc=float(val), expressao_original=r.expressao, nota=nota, frase=r.frase,
                         url=page_url(inv, r.doc_id, r.pagina)))
    for cid, (tipo, local, seg, val, anoref, nota) in av.A.items():
        add(cid, tipo, local, seg, val, anoref, nota, "extraccao_automatica+revisao")
    for (cid, tipo, local, seg, val, anoref, nota) in av.EXTRA:
        add(cid, tipo, local, seg, val, anoref, nota, "acrescento_manual")
    v = pd.DataFrame(rows).sort_values(["ano_referencia", "data", "valor_mensal_esc"])
    v = v.drop_duplicates(subset=["doc_id", "valor_mensal_esc", "tipo", "segmento"])
    v.to_csv(ROOT / "data/processed/rendas_valores.csv", index=False)
    rows = []
    for cid, (local, per, ind, pct, sentido, nat, resumo) in ac.V.items():
        r = cc.loc[cid]; par = pas.loc[r.par_id]
        rows.append(dict(id_candidato=cid, data=r.data, ano=int(r.data[:4]), publicacao=r.publicacao.upper(), doc_id=r.doc_id,
                         pagina=int(r.pagina), orador=par.orador if isinstance(par.orador, str) else "", local=local,
                         periodo_referido=per, indicador=ind, variacao_pct=pct, sentido=sentido, natureza=nat,
                         resumo=resumo, frase=r.frase, url=page_url(inv, r.doc_id, r.pagina)))
    pd.DataFrame(rows).sort_values("data").to_csv(ROOT / "data/processed/rendas_variacoes.csv", index=False)
    rows = []
    for tab, cid, local, a, b, resumo in ac.ESFORCO:
        src = cv if tab == "valores" else cc
        r = src.loc[cid]; par = pas.loc[r.par_id]
        rows.append(dict(data=r.data, ano=int(r.data[:4]), publicacao=r.publicacao.upper(), doc_id=r.doc_id, pagina=int(r.pagina),
                         orador=par.orador if isinstance(par.orador, str) else "", local=local, pct_min=a, pct_max=b,
                         resumo=resumo, frase=r.frase, url=page_url(inv, r.doc_id, r.pagina)))
    pd.DataFrame(rows).sort_values("data").to_csv(ROOT / "data/processed/rendas_esforco.csv", index=False)
    print(len(v), "valores;", len(ac.V), "variações;", len(ac.ESFORCO), "esforço", file=sys.stderr)
    print(v.groupby("tipo").size().to_dict(), file=sys.stderr)

if __name__ == "__main__":
    main()
