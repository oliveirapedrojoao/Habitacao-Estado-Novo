"""10 — Preparar os dados do website (site/data/*.json) e a pasta de dados abertos (site/dados/*.csv).
Corre depois de 01–09. O site é estático: index.html + assets/ + data/ + dados/."""
import json, re, shutil, pathlib, importlib.util, math
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT / "site"; P = ROOT / "data/processed"
CAT_NOMES = {"habitacao_geral": "Habitação em geral", "rendas_inquilinato": "Rendas e inquilinato",
             "habitacao_economica_social": "Habitação económica e social", "habitacao_precaria": "Habitação precária",
             "construcao_solos_urbanismo": "Construção, solos e urbanismo", "credito_financiamento": "Crédito e financiamento",
             "habitacao_rural_piscatoria": "Habitação rural, operária e piscatória", "lugares": "Bairros de Lisboa"}

def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "anotacoes" / f"{name}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def clean(o):
    if isinstance(o, float) and (math.isnan(o) or math.isinf(o)): return None
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return None if np.isnan(o) else round(float(o), 4)
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    return o

def recs(df):
    return clean(df.to_dict("records"))

import sys
sys.path.insert(0, str(ROOT))

def main():
    (SITE / "data").mkdir(parents=True, exist_ok=True); (SITE / "dados").mkdir(parents=True, exist_ok=True)
    inv = pd.read_csv(P / "inventario_corrigido.csv")
    s = pd.read_csv(P / "serie_anual.csv")
    pm = pd.read_parquet(ROOT / "data/interim/passagens_meta.parquet")
    lex = pd.read_csv(ROOT / "lexico/lexico_habitacao.csv")
    fl = pd.read_parquet(ROOT / "data/interim/flags.parquet")
    val = json.loads((ROOT / "data/meta/validacao_metricas.json").read_text())
    T = load("topicos").T
    # --- KPIs
    kpi = dict(numeros=int(len(inv)), numeros_lidos=int(inv.descarregado.sum()), dan=int((inv.publicacao == "dan").sum()),
               acc=int((inv.publicacao == "acc").sum()), paginas=int(inv.paginas.sum()), paginas_sem_ocr=int(inv.paginas_sem_ocr.fillna(0).sum()),
               palavras=int(s.palavras_corpus.sum()), passagens=int(len(pm)), passagens_rendas=int(pm.rendas.sum()),
               numeros_com_habitacao=int(pm.doc_id.nunique()), oradores=int(pm.orador.dropna().nunique()),
               palavras_habitacao=int(pm.palavras.sum()))
    # --- séries
    tot = s.groupby("ano")[["numeros", "palavras_corpus", "paragrafos_habitacao", "paragrafos_rendas", "palavras_habitacao", "paragrafos_substantivos"]].sum().reset_index()
    tot["por_100k"] = (tot.paragrafos_habitacao / tot.palavras_corpus * 1e5).round(2)
    tot["rendas_100k"] = (tot.paragrafos_rendas / tot.palavras_corpus * 1e5).round(2)
    pub = s.pivot_table(index="ano", columns="publicacao", values=["palavras_corpus", "paragrafos_habitacao", "numeros"], aggfunc="sum").fillna(0)
    pub.columns = [f"{a}_{b}" for a, b in pub.columns]; pub = pub.reset_index()
    cat = pd.read_csv(P / "categorias_anuais.csv").groupby(["ano", "categoria"]).paragrafos.sum().reset_index()
    voc = pd.read_csv(P / "vocabulario_rendas_anual.csv")
    # --- tópicos
    tp = pd.read_csv(ROOT / "data/interim/topicos_passagens.csv", index_col=0)
    tj = json.loads((ROOT / "data/interim/topicos_nmf.json").read_text())
    tp["periodo"] = pd.cut(tp.data.str[:4].astype(int), [1934, 1944, 1954, 1964, 1974], labels=["1935–1944", "1945–1954", "1955–1964", "1965–1974"])
    share = tp.groupby(["periodo", "topico"], observed=False).size().rename("n").reset_index()
    share["pct"] = share.groupby("periodo", observed=False).n.transform(lambda x: x / x.sum() * 100).round(1)
    topicos = [dict(id=k, rotulo=T[k], palavras=tj["palavras"][k][:12], n=int((tp.topico == k).sum()),
                    exemplo=tj["exemplos"][str(k)][0]["texto"][:260] if tj["exemplos"][str(k)] else "") for k in range(len(T))]
    # --- rendas
    rv = pd.read_csv(P / "rendas_valores.csv")
    rva = rv[["ano", "ano_referencia", "data", "publicacao", "orador", "tipo", "local", "segmento", "valor_mensal_esc", "nota", "frase", "url"]].copy()
    rva["frase"] = rva.frase.str.slice(0, 420)
    rc = pd.read_csv(P / "rendas_variacoes.csv")
    re_ = pd.read_csv(P / "rendas_esforco.csv")
    # --- episódios
    ep = pd.read_csv(P / "episodios.csv"); epn = pd.read_csv(P / "episodios_numeros.csv")
    eps = []
    for _, e in ep.iterrows():
        d = e.to_dict(); d["numeros_lista"] = recs(epn[epn.episodio == e.id][["data", "publicacao", "numero", "paragrafos_habitacao", "url"]])
        eps.append(d)
    # --- outros
    kw = pd.read_csv(P / "palavras_chave_periodo.csv").groupby("periodo").head(25)
    orad = pd.read_csv(P / "oradores_habitacao.csv").head(40)
    lug = pd.read_csv(P / "lugares.csv")
    lg = pd.read_csv(P / "legislacao_citada.csv").head(30)
    termos = pd.read_csv(P / "termos_frequencia.csv")
    cobertura = inv.assign(ano=inv.data.str[:4].astype(int)).groupby(["ano", "publicacao"]).agg(numeros=("doc_id", "size"), paginas=("paginas", "sum")).reset_index()
    # --- rede de co-intervenção (08b_rede.py)
    rede = json.loads((ROOT / "data/interim/rede.json").read_text())
    from anotacoes.rede import COMUNIDADES, OUTRAS
    for c in rede["comunidades"]:
        c["rotulo"] = COMUNIDADES.get(c["comunidade"], OUTRAS)
    rede["nos"] = [{k: n[k] for k in ["orador", "passagens", "palavras", "sessoes", "primeiro_ano", "ultimo_ano", "passagens_rendas", "grau",
                                     "grau_ponderado", "intermediacao", "comunidade", "periodo", "tema_principal", "x", "y"]} for n in rede["nos"]]
    site = dict(kpi=kpi, rede=rede, serie=recs(tot), serie_pub=recs(pub), categorias=recs(cat), cat_nomes=CAT_NOMES, vocabulario=recs(voc),
                topicos=topicos, topicos_periodo=recs(share), rendas_valores=recs(rva), rendas_variacoes=recs(rc), rendas_esforco=recs(re_),
                episodios=clean(eps), palavras_chave=recs(kw), oradores=recs(orad), lugares=recs(lug), legislacao=recs(lg),
                termos=recs(termos), validacao=val, cobertura=recs(cobertura))
    (SITE / "data/site.json").write_text(json.dumps(site, ensure_ascii=False, separators=(",", ":")))
    # --- arquivo pesquisável (excertos)
    pas = pd.read_parquet(P / "passagens_habitacao.parquet")
    inv_i = inv.set_index("doc_id")
    cats = lex.groupby("categoria").id.apply(list).to_dict(); cat_keys = list(CAT_NOMES)
    allrx = re.compile("|".join(f"(?:{r})" for r in lex[lex.tipo == "forte"].regex))
    catm = pd.DataFrame({c: fl.loc[pas.index, cats.get(c, [])].any(axis=1) for c in cat_keys})
    arq = []
    for i, r in pas.iterrows():
        t = r.texto; m = allrx.search(t.lower())
        a = max(0, (m.start() if m else 0) - 220); b = a + 640
        ex = ("… " if a > 0 else "") + t[a:b].strip() + (" …" if b < len(t) else "")
        cs = [k for k, c in enumerate(cat_keys) if catm.at[i, c]]
        arq.append([int(i), r.data, r.publicacao.upper(), r.legislatura, int(r.pagina), pm.at[i, "orador"] if isinstance(pm.at[i, "orador"], str) else "",
                    cs, int(tp.at[i, "topico"]) if i in tp.index else -1, int(bool(pm.at[i, "rendas"])), ex, f"{inv_i.at[r.doc_id, 'url']}/{int(r.pagina)}"])
    (SITE / "data/arquivo.json").write_text(json.dumps(dict(campos=["id", "data", "fonte", "leg", "pagina", "orador", "categorias", "topico", "rendas", "excerto", "url"],
                                                            categorias=cat_keys, linhas=arq), ensure_ascii=False, separators=(",", ":")))
    # --- dados abertos (CSV)
    out = pas.copy(); out["orador"] = pm.loc[out.index, "orador"]; out["url_pagina"] = [f"{inv_i.at[d, 'url']}/{int(p)}" for d, p in zip(out.doc_id, out.pagina)]
    out["topico_nmf"] = tp.topico.reindex(out.index); out["n_termos"] = pm.n_termos; out["menciona_rendas"] = pm.rendas
    out.index.name = "id_paragrafo"
    out[["doc_id", "publicacao", "legislatura", "sessao", "numero", "data", "pagina", "paragrafo", "orador", "regra", "termos", "exclusoes", "n_termos",
         "menciona_rendas", "topico_nmf", "palavras", "url_pagina", "texto"]].to_csv(SITE / "dados/passagens_habitacao.csv")
    for f in ["inventario_corrigido", "serie_anual", "categorias_anuais", "termos_frequencia", "vocabulario_rendas_anual", "rendas_valores",
              "rendas_variacoes", "rendas_esforco", "episodios", "episodios_numeros", "numeros_mais_habitacao", "oradores_habitacao", "lugares",
              "legislacao_citada", "palavras_chave_periodo", "rede_nos", "rede_arestas", "rede_comunidades"]:
        shutil.copy(P / f"{f}.csv", SITE / "dados" / f"{f}.csv")
    pd.DataFrame([dict(topico=k, rotulo=v, palavras=" ".join(tj["palavras"][k]), paragrafos=int((tp.topico == k).sum())) for k, v in T.items()]).to_csv(SITE / "dados/topicos_nmf.csv", index=False)
    share.to_csv(SITE / "dados/topicos_por_periodo.csv", index=False)
    for f in ["lexico_habitacao", "exclusoes"]:
        shutil.copy(ROOT / "lexico" / f"{f}.csv", SITE / "dados" / f"{f}.csv")
    shutil.copy(ROOT / "data/meta/validacao_manual.csv", SITE / "dados/validacao_manual.csv")
    shutil.copy(ROOT / "data/meta/validacao_metricas.json", SITE / "dados/validacao_metricas.json")
    print("site/data:", {p.name: p.stat().st_size for p in (SITE / "data").iterdir()})

if __name__ == "__main__":
    main()
