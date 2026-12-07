"""08 — Análises: séries anuais, categorias, vocabulário das rendas, debates, oradores, lugares,
legislação citada, palavras-chave por período e modelação de tópicos (NMF).
Saídas em data/processed/*.csv e data/interim/topicos_*.json"""
import re, json, math, pathlib, sys, collections
import numpy as np, pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.decomposition import NMF

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "data/processed"
STOP = set((ROOT / "lexico/stopwords_pt.txt").read_text(encoding="utf-8").split())
PERIODOS = [(1935, 1944, "1935–1944"), (1945, 1954, "1945–1954"), (1955, 1964, "1955–1964"), (1965, 1974, "1965–1974")]
def periodo(a):
    for x, y, n in PERIODOS:
        if x <= a <= y: return n

VOCAB = {
 "rendas altas / caras / especulativas": r"rendas? (?:altas?|elevad[ao]s?|exorbitantes?|incomport[áa]ve(?:l|is)|caras?|proibitivas?|excessivas?|especulativas?|astron[óo]micas?|fabulosas?|escandalosas?|insuport[áa]ve(?:l|is)|impossíve(?:l|is))|carestia d[ao]s? rendas?|encarecimento d[ao]s? rendas?|alta d[ao]s? rendas|pre[çc]os? d[ao]s? rendas",
 "rendas baixas / antigas / desactualizadas": r"rendas? (?:baixas?|irris[óo]rias?|insignificantes?|desa(?:c)?tualizadas?|antigas?|congeladas?|bloqueadas?|ínfimas?|m[íi]nimas?|vis)\b|desa(?:c)?tualiza[çc][ãa]o d[ao]s? rendas",
 "congelamento / limitação das rendas": r"congela\w* (?:d[ao]s? |as )?rendas?|rendas? congeladas|limita[çc][ãa]o d[ao]s? rendas|bloqueio d[ao]s? rendas|tabelamento d[ao]s? rendas",
 "actualização / aumento das rendas": r"(?:a(?:c)?tualiza[çc](?:ão|ões)|aumentos?|subidas?|eleva[çc](?:ão|ões)|agravamentos?) (?:d[ao]s? |de )?rendas?",
 "renda justa / remuneração do capital": r"rendas? just[ao]s?|justa renda|renda compensadora|rendas? equitativas?|remunera[çc][ãa]o (?:justa |normal |adequada )?d[oa]s? capita(?:l|is)|rendimento d[oa]s? capita(?:l|is) investidos?",
 "rendas acessíveis / económicas / limitadas": r"rendas? (?:acess[íi]ve(?:l|is)|modestas?|m[óo]dicas?|moderadas?|econ[óo]micas?|limitadas?|compat[íi]ve(?:l|is)|comport[áa]ve(?:l|is)|reduzidas?|baratas?)",
 "especulação": r"especula[çc](?:ão|ões)|especulativ|especulador",
 "despejos": r"\bdespej(?:o|os|ar|ado|ados|ada|adas)\b",
 "sublocação / quartos": r"subloca[çc]|subarrend|quartos? (?:alugad|arrendad|sublocad)|partes? de casa",
 "crise / falta de habitação": r"crise d[ae] (?:habita|alojamento|casas)|(?:falta|car[êe]ncia|escassez|d[ée]fice|d[ée]ficit) de (?:casas|habita|alojamento|fogos|moradias)|problema d[ao]s? (?:habita|alojamento|casas)",
}

# padrões aplicados ao texto original (sensíveis a maiúsculas, para distinguir «Porto» de «porto»)
LUGARES = {"Lisboa": r"\bLisboa\b|\bLISBOA\b|\blisboeta", "Porto": r"\bPorto\b(?! de (?:pesca|abrigo|Leixões|Lisboa))|\bPÔRTO\b|\bPORTO\b|\bportuense|\bPôrto\b", "Coimbra": r"\bCoimbra\b", "Setúbal": r"\bSet[úu]bal\b",
           "Braga": r"\bBraga\b(?! da Cruz)", "Almada": r"\bAlmada\b", "Barreiro": r"\bBarreiro\b", "Vila Nova de Gaia": r"\bGaia\b", "Matosinhos": r"\bMatosinhos\b",
           "Faro / Algarve": r"\bFaro\b|\bAlgarve\b", "Évora": r"\b[ÉE]vora\b", "Aveiro": r"\bAveiro\b", "Viseu": r"\bViseu\b", "Covilhã": r"\bCovilh[ãa]\b",
           "Madeira / Funchal": r"\bMadeira\b|\bFunchal\b", "Açores": r"\bA[çc]ores\b|Ponta Delgada|Angra do Hero",
           "Angola / Luanda": r"\bAngola\b|\bLuanda\b", "Moçambique / Lourenço Marques": r"Mo[çc]ambique|Louren[çc]o Marques",
           "Cabo Verde": r"Cabo Verde|Mindelo", "Guiné": r"\bGuin[ée]\b|\bBissau\b", "Macau": r"\bMacau\b", "Timor": r"\bTimor\b", "São Tomé": r"S\. Tom[ée]|São Tom[ée]",
           "Estado da Índia": r"\bGoa\b|Estado da [ÍI]ndia"}

LEI = re.compile(r"\b(Lei|Decreto-Lei|Decreto)\s+n\.?\s*[º°o]?\s*\.?\s*(\d{1,2}[\s.:]?\d{3}|\d{3,4})(?:\s*,\s*de\s+(\d{1,2})\s+de\s+([A-Za-zçÇ]+)\s+de\s+(\d{4}))?", re.I)

def normalizar_oradores(nomes):
    """Funde variantes ortográficas/OCR do mesmo nome (ex.: Guimarãis/Guimarães) — razão de semelhança ≥ 0.92."""
    import difflib, unicodedata
    def k(x):
        x = unicodedata.normalize("NFKD", x).encode("ascii", "ignore").decode().lower()
        return re.sub(r"[^a-z ]", "", x.replace("ais", "aes")).strip()
    cnt = collections.Counter(nomes)
    ordem = [n for n, _ in cnt.most_common()]
    mapa, canon = {}, []
    for n in ordem:
        kn = k(n)
        alvo = next((c for c in canon if k(c) == kn or (len(kn) > 8 and difflib.SequenceMatcher(None, k(c), kn).ratio() >= 0.92)), None)
        if alvo is None:
            canon.append(n); alvo = n
        mapa[n] = alvo
    return mapa

def tokens(s):
    return [w for w in re.findall(r"[a-zà-öø-ÿ]+", s.lower()) if len(w) > 2 and w not in STOP]

def loglik(a, b, c, d):
    # a: freq no alvo, b: freq na referência, c: total alvo, d: total referência
    e1 = c * (a + b) / (c + d); e2 = d * (a + b) / (c + d)
    ll = 2 * ((a * math.log(a / e1) if a else 0) + (b * math.log(b / e2) if b else 0))
    return ll if a / c > b / d else -ll

def main():
    df = pd.read_parquet(ROOT / "data/interim/paragrafos.parquet", columns=["doc_id", "publicacao", "data", "palavras"])
    inv = pd.read_csv(ROOT / "data/processed/inventario_corrigido.csv")
    pas = pd.read_parquet(ROOT / "data/processed/passagens_habitacao.parquet")
    lex = pd.read_csv(ROOT / "lexico/lexico_habitacao.csv")
    fl = pd.read_parquet(ROOT / "data/interim/flags.parquet")
    pas["ano"] = pas.data.str[:4].astype(int)
    pas["orador"] = pas.orador.str.replace(r"^(?:Deputado|Dr\.|Eng\.º|Prof\.)\s+", "", regex=True).str.replace(r"\s*\(.*$", "", regex=True).str.strip()
    mapa = normalizar_oradores(pas.orador.dropna().tolist())
    # correcções manuais quando a variante mais frequente é a deturpada pelo OCR
    OVR = {"Miguei Bastos": "Miguel Bastos", "Magalhães Rama lho": "Magalhães Ramalho", "Alçada Guimarãis": "Alçada Guimarães",
           "Parva Brandão": "Paiva Brandão", "Alberto Alaroão": "Alberto de Alarcão", "Alberto Alarcão": "Alberto de Alarcão",
           "D). Maria Leonor Correia Botelho": "D. Maria Leonor Correia Botelho"}
    mapa = {k: OVR.get(v, v) for k, v in mapa.items()}
    for k, v in OVR.items():
        mapa.setdefault(k, v)
    pas["orador"] = pas.orador.map(lambda x: mapa.get(x, x) if isinstance(x, str) else x)
    # homónimo documentado: o Sá Carneiro das legislaturas de 1942–1957 e Francisco Sá Carneiro (X Legislatura, 1969–1973)
    pas.loc[(pas.orador == "Sá Carneiro") & (pas.ano >= 1969), "orador"] = "Francisco Sá Carneiro"
    pd.Series(mapa).rename("orador_normalizado").rename_axis("orador_original").reset_index().query("orador_original != orador_normalizado").to_csv(ROOT / "data/meta/oradores_normalizacao.csv", index=False)
    idx_terms = [i for i in lex.id if i not in ("U01", "U04", "U06", "F01", "F02", "R13")]
    pas["n_termos"] = fl.loc[pas.index, idx_terms].sum(axis=1).values
    pas["substantiva"] = pas.n_termos >= 2
    rent_ids = [i for i in lex.id if i.startswith("R")] + ["P02", "P03"]
    pas["rendas"] = fl.loc[pas.index, rent_ids].any(axis=1).values
    pas["periodo"] = pas.ano.map(periodo)
    low = pas.texto.str.lower()

    # A. séries anuais
    df["ano"] = df.data.str[:4].astype(int)
    w = df.groupby(["ano", "publicacao"]).palavras.sum().rename("palavras_corpus")
    nnum = inv[inv.descarregado == True].assign(ano=lambda x: x.data.str[:4].astype(int)).groupby(["ano", "publicacao"]).size().rename("numeros")
    g = pas.groupby(["ano", "publicacao"])
    s = pd.concat([nnum, w, g.size().rename("paragrafos_habitacao"), g.substantiva.sum().rename("paragrafos_substantivos"),
                   g.rendas.sum().rename("paragrafos_rendas"), g.palavras.sum().rename("palavras_habitacao"),
                   g.doc_id.nunique().rename("numeros_com_habitacao")], axis=1).fillna(0).astype(int).reset_index()
    s["por_100k_palavras"] = (s.paragrafos_habitacao / s.palavras_corpus * 1e5).round(2)
    s["pct_palavras_habitacao"] = (s.palavras_habitacao / s.palavras_corpus * 100).round(3)
    s["rendas_por_100k"] = (s.paragrafos_rendas / s.palavras_corpus * 1e5).round(2)
    s.to_csv(OUT / "serie_anual.csv", index=False)

    # B. categorias por ano
    cats = lex.groupby("categoria").id.apply(list).to_dict()
    rows = []
    for c, ids in cats.items():
        m = fl.loc[pas.index, ids].any(axis=1).values
        for (a, pub), n in pas[m].groupby(["ano", "publicacao"]).size().items():
            rows.append(dict(ano=a, publicacao=pub, categoria=c, paragrafos=int(n)))
    pd.DataFrame(rows).to_csv(OUT / "categorias_anuais.csv", index=False)
    # termos (frequência total)
    tf = []
    for _, t in lex.iterrows():
        m = fl.loc[pas.index, t["id"]].values
        tf.append(dict(id=t["id"], categoria=t["categoria"], termo=t["termo"], paragrafos=int(m.sum()),
                       numeros=int(pas[m].doc_id.nunique()), primeiro_ano=int(pas[m].ano.min()) if m.any() else None,
                       ultimo_ano=int(pas[m].ano.max()) if m.any() else None))
    pd.DataFrame(tf).to_csv(OUT / "termos_frequencia.csv", index=False)

    # C. vocabulário das rendas por ano
    rows = []
    for k, rx in VOCAB.items():
        m = low.str.contains(rx, regex=True)
        for a, n in pas[m].groupby("ano").size().items():
            rows.append(dict(ano=a, familia=k, paragrafos=int(n)))
    voc = pd.DataFrame(rows)
    voc.to_csv(OUT / "vocabulario_rendas_anual.csv", index=False)

    # D. debates (números com mais passagens)
    full = pd.read_parquet(ROOT / "data/interim/paragrafos.parquet", columns=["doc_id", "paragrafo", "pagina", "texto"])
    head = full.groupby("doc_id").head(40)
    def sumario(d):
        t = head[head.doc_id == d].texto.tolist()
        if d.startswith("dan"):
            keep = [x for x in t if re.match(r"^(SUMÁRIO|Sumário|Antes da ordem do dia|Ordem do dia|ORDEM DO DIA)", x)]
            return " ".join(keep)[:1500]
        return " | ".join(t[:8])[:900]
    dg = pas.groupby("doc_id").agg(paragrafos=("texto", "size"), palavras=("palavras", "sum"), substantivos=("substantiva", "sum"),
                                     rendas=("rendas", "sum"), data=("data", "first"), publicacao=("publicacao", "first"),
                                     legislatura=("legislatura", "first"))
    tot = df.groupby("doc_id").palavras.sum()
    dg["palavras_numero"] = tot.reindex(dg.index).values
    dg["pct_habitacao"] = (dg.palavras / dg.palavras_numero * 100).round(1)
    top = dg.sort_values("palavras", ascending=False).head(80).copy()
    top["sumario"] = [sumario(d) for d in top.index]
    spk = pas[pas.orador.notna() & ~pas.orador.fillna("").str.startswith("Presidente")]
    top["oradores"] = [", ".join(spk[spk.doc_id == d].groupby("orador").palavras.sum().sort_values(ascending=False).head(6).index) for d in top.index]
    top["url"] = inv.set_index("doc_id").loc[top.index, "url"].values
    top.reset_index().to_csv(OUT / "numeros_mais_habitacao.csv", index=False)

    # E. oradores
    o = spk.groupby("orador").agg(paragrafos=("texto", "size"), palavras=("palavras", "sum"), numeros=("doc_id", "nunique"),
                                   primeiro_ano=("ano", "min"), ultimo_ano=("ano", "max"),
                                   legislaturas=("legislatura", lambda x: ",".join(sorted(set(x)))),
                                   paragrafos_rendas=("rendas", "sum"))
    o = o.sort_values("palavras", ascending=False)
    o.reset_index().to_csv(OUT / "oradores_habitacao.csv", index=False)

    # F. lugares
    rows = []
    for k, rx in LUGARES.items():
        m = pas.texto.str.contains(rx, regex=True)
        for per, n in pas[m].groupby("periodo").size().items():
            rows.append(dict(lugar=k, periodo=per, paragrafos=int(n)))
    pd.DataFrame(rows).to_csv(OUT / "lugares.csv", index=False)

    # G. legislação citada
    cit = []
    for i, t in pas.texto.items():
        for m in LEI.finditer(t):
            if re.search(r"(?:projecto|proposta|projectos|propostas) de\s*$", t[max(0, m.start() - 15):m.start()], re.I):
                continue
            num = re.sub(r"[\s.:]", "", m.group(2))
            tipo = m.group(1).capitalize().replace("Decreto-lei", "Decreto-Lei")
            data = f"{m.group(3)} de {m.group(4).lower()} de {m.group(5)}" if m.group(5) else ""
            cit.append(dict(par_id=i, ano=pas.at[i, "ano"], doc_id=pas.at[i, "doc_id"], diploma=f"{tipo} n.º {num}", data_diploma=data))
    cit = pd.DataFrame(cit)
    # o mesmo número citado como «Decreto» e «Decreto-Lei» (ex.: 23 052) → forma mais frequente
    cit["num"] = cit.diploma.str.extract(r"(\d+)$")[0]
    canon = cit.groupby(["num", "diploma"]).size().reset_index().sort_values(0).drop_duplicates("num", keep="last").set_index("num").diploma
    dec = cit.diploma.str.startswith("Decreto")
    cit.loc[dec, "diploma"] = [canon[n] if canon[n].startswith("Decreto") else d for n, d in zip(cit.loc[dec, "num"], cit.loc[dec, "diploma"])]
    lg = cit.groupby("diploma").agg(citacoes=("par_id", "size"), numeros=("doc_id", "nunique"), primeiro_ano=("ano", "min"), ultimo_ano=("ano", "max"),
                                    data_diploma=("data_diploma", lambda x: collections.Counter([y for y in x if y]).most_common(1)[0][0] if any(x) else ""))
    lg.sort_values("citacoes", ascending=False).reset_index().to_csv(OUT / "legislacao_citada.csv", index=False)

    # H. palavras-chave por período (log-likelihood, passagens de habitação)
    cnt = {n: collections.Counter() for *_, n in PERIODOS}
    for per, t in zip(pas.periodo, pas.texto):
        cnt[per].update(tokens(t))
    rows = []
    totals = {k: sum(v.values()) for k, v in cnt.items()}
    for per in cnt:
        ref = collections.Counter()
        for q in cnt:
            if q != per: ref.update(cnt[q])
        rt = sum(ref.values())
        for wd, a in cnt[per].most_common(6000):
            if a < 15: continue
            ll = loglik(a, ref.get(wd, 0), totals[per], rt)
            if ll > 0:
                rows.append(dict(periodo=per, palavra=wd, freq=a, por_10k=round(a / totals[per] * 1e4, 2), log_likelihood=round(ll, 1)))
    kw = pd.DataFrame(rows).sort_values(["periodo", "log_likelihood"], ascending=[True, False]).groupby("periodo").head(60)
    kw.to_csv(OUT / "palavras_chave_periodo.csv", index=False)

    # I. tópicos (NMF) — passagens com ≥ 40 palavras
    sub = pas[pas.palavras >= 40]
    vec = TfidfVectorizer(tokenizer=tokens, lowercase=False, token_pattern=None, ngram_range=(1, 2), min_df=8, max_df=0.35, sublinear_tf=True)
    X = vec.fit_transform(sub.texto)
    K = 12
    nmf = NMF(n_components=K, init="nndsvda", random_state=42, max_iter=600)
    W = nmf.fit_transform(X); H = nmf.components_
    feats = np.array(vec.get_feature_names_out())
    topw = [feats[np.argsort(H[k])[::-1][:25]].tolist() for k in range(K)]
    dom = W.argmax(axis=1); strength = W.max(axis=1)
    sub = sub.assign(topico=dom, peso_topico=strength.round(4))
    reps = {}
    for k in range(K):
        s_k = sub[sub.topico == k].sort_values("peso_topico", ascending=False)
        reps[k] = s_k.head(8)[["doc_id", "data", "pagina", "orador", "texto"]].assign(texto=lambda x: x.texto.str[:400]).to_dict("records")
    json.dump(dict(palavras=topw, exemplos=reps), open(ROOT / "data/interim/topicos_nmf.json", "w"), ensure_ascii=False, indent=1, default=str)
    sub[["doc_id", "pagina", "paragrafo", "data", "topico", "peso_topico"]].to_csv(ROOT / "data/interim/topicos_passagens.csv")
    ta = sub.groupby(["ano", "topico"]).size().rename("paragrafos").reset_index()
    ta.to_csv(ROOT / "data/interim/topicos_anuais_raw.csv", index=False)
    pas.drop(columns=["texto"]).to_parquet(ROOT / "data/interim/passagens_meta.parquet")
    print("ok", len(pas), "passagens;", len(sub), "para tópicos", file=sys.stderr)
    for k in range(K): print(k, (sub.topico == k).sum(), " ".join(topw[k][:14]), file=sys.stderr)

if __name__ == "__main__":
    main()
