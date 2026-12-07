"""08b — Rede de co-intervenção dos oradores que falaram de habitação.

Definição (documentada em METODOLOGIA.md):
- Nó: orador com pelo menos MIN_PAR passagens sobre habitação (sem o Presidente da Mesa).
- Aresta: dois oradores intervieram sobre habitação na mesma sessão (mesmo número do Diário).
  Peso = número de sessões em que isso aconteceu.
- Métricas: grau, grau ponderado, intermediação (distância = 1/peso), comunidades de Louvain
  (semente fixa) e posições calculadas com um algoritmo de forças (semente fixa), para que
  a figura seja reproduzível.

Entradas: data/interim/passagens_meta.parquet, data/interim/topicos_passagens.csv, anotacoes/topicos.py
Saídas:   data/processed/rede_nos.csv, data/processed/rede_arestas.csv, data/processed/rede_comunidades.csv,
          data/interim/rede.json
"""
import collections
import itertools
import json
import sys
from pathlib import Path

import networkx as nx
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from anotacoes.topicos import T as ROTULOS  # noqa: E402

MIN_PAR = 3
SEED = 42
PER = [(1935, 1944), (1945, 1954), (1955, 1964), (1965, 1974)]


def periodo(ano):
    for i, (a, b) in enumerate(PER):
        if a <= ano <= b:
            return i
    return 3


def main():
    m = pd.read_parquet(ROOT / "data/interim/passagens_meta.parquet")
    tp = pd.read_csv(ROOT / "data/interim/topicos_passagens.csv")
    m = m.merge(tp[["doc_id", "pagina", "paragrafo", "topico"]], on=["doc_id", "pagina", "paragrafo"], how="left")
    s = m[m.orador.notna() & ~m.orador.fillna("").str.startswith("Presidente")].copy()

    por = s.groupby("orador").agg(
        passagens=("paragrafo", "size"), palavras=("palavras", "sum"), sessoes=("doc_id", "nunique"),
        primeiro_ano=("ano", "min"), ultimo_ano=("ano", "max"), ano_mediano=("ano", "median"),
        passagens_rendas=("rendas", "sum"))
    nos = por[por.passagens >= MIN_PAR].copy()
    s = s[s.orador.isin(nos.index)]

    pares = collections.Counter()
    sessoes_par = collections.defaultdict(list)
    for doc, grupo in s.groupby("doc_id"):
        ns = sorted(set(grupo.orador))
        for a, b in itertools.combinations(ns, 2):
            pares[(a, b)] += 1
            sessoes_par[(a, b)].append(doc)

    G = nx.Graph()
    G.add_nodes_from(nos.index)
    for (a, b), w in pares.items():
        G.add_edge(a, b, weight=w, dist=1.0 / w)
    G.remove_nodes_from([n for n in list(G.nodes) if G.degree(n) == 0])

    bet = nx.betweenness_centrality(G, weight="dist", normalized=True)
    com = nx.community.louvain_communities(G, weight="weight", seed=SEED)
    com = sorted(com, key=len, reverse=True)
    cid = {n: i for i, c in enumerate(com) for n in c}
    # disposição: Kamada–Kawai na componente principal (distâncias sem peso), afinada por forças com peso;
    # as componentes pequenas ficam num canto, para não comprimirem o desenho
    comps = sorted(nx.connected_components(G), key=len, reverse=True)
    Gc = G.subgraph(comps[0])
    pos = nx.kamada_kawai_layout(Gc, weight=None)
    pos = nx.spring_layout(Gc, pos=pos, weight="weight", seed=SEED, iterations=40, k=2.2 / (Gc.number_of_nodes() ** 0.5))
    xs0 = [p[0] for p in pos.values()]; ys0 = [p[1] for p in pos.values()]
    for j, comp in enumerate(comps[1:]):
        for t, n in enumerate(sorted(comp)):
            pos[n] = (max(xs0) - 0.06 * t, min(ys0) - 0.08 * (j + 1))
    # escala robusta (percentis 2–98), para que alguns nós periféricos não comprimam o resto
    q = lambda v, f: sorted(v)[int(f * (len(v) - 1))]
    xv = [p[0] for p in pos.values()]; yv = [p[1] for p in pos.values()]
    xs = [q(xv, .02), q(xv, .98)]; ys = [q(yv, .02), q(yv, .98)]
    nx_ = lambda v, lo, hi: round(min(1.04, max(-0.04, (v - lo) / (hi - lo))), 4)

    # tema dominante e episódio mais frequente de cada orador
    tema = s.dropna(subset=["topico"]).groupby("orador").topico.agg(lambda x: int(x.value_counts().idxmax()))
    nos = nos.loc[list(G.nodes)].copy()
    nos["grau"] = [G.degree(n) for n in nos.index]
    nos["grau_ponderado"] = [G.degree(n, weight="weight") for n in nos.index]
    nos["intermediacao"] = [round(bet[n], 4) for n in nos.index]
    nos["comunidade"] = [cid[n] for n in nos.index]
    nos["periodo"] = [periodo(int(a)) for a in nos.ano_mediano]
    nos["tema_principal"] = [ROTULOS.get(int(tema[n]), "") if n in tema.index else "" for n in nos.index]
    nos["x"] = [nx_(pos[n][0], min(xs), max(xs)) for n in nos.index]
    nos["y"] = [nx_(pos[n][1], min(ys), max(ys)) for n in nos.index]
    nos = nos.sort_values("palavras", ascending=False)
    nos.rename_axis("orador").reset_index().to_csv(ROOT / "data/processed/rede_nos.csv", index=False)

    arestas = pd.DataFrame([{"orador_a": a, "orador_b": b, "sessoes_comuns": w,
                             "primeira": min(sessoes_par[(a, b)])[-10:], "ultima": max(sessoes_par[(a, b)])[-10:]}
                            for (a, b), w in pares.items() if G.has_edge(a, b)]).sort_values("sessoes_comuns", ascending=False)
    arestas.to_csv(ROOT / "data/processed/rede_arestas.csv", index=False)

    linhas = []
    for i, c in enumerate(com):
        sub = s[s.orador.isin(c)]
        top = sub.dropna(subset=["topico"]).topico.value_counts(normalize=True).head(2)
        lider = nos.loc[[n for n in nos.index if n in c]].sort_values("palavras", ascending=False).index[:5].tolist()
        anos = sub.ano
        linhas.append({"comunidade": i, "oradores": len(c), "passagens": len(sub),
                       "ano_q1": int(anos.quantile(.25)), "ano_mediano": int(anos.median()), "ano_q3": int(anos.quantile(.75)),
                       "ano_com_mais_passagens": int(anos.value_counts().idxmax()),
                       "temas": "; ".join(f"{ROTULOS[int(t)]} ({round(p * 100)}%)" for t, p in top.items()),
                       "oradores_com_mais_palavras": "; ".join(lider)})
    comunidades = pd.DataFrame(linhas)
    comunidades.to_csv(ROOT / "data/processed/rede_comunidades.csv", index=False)

    dens = nx.density(G)
    out = {
        "definicao": {"min_passagens": MIN_PAR, "semente": SEED},
        "resumo": {"nos": G.number_of_nodes(), "arestas": G.number_of_edges(), "componentes": nx.number_connected_components(G),
                   "densidade": round(dens, 4), "comunidades": len(com),
                   "modularidade": round(nx.community.modularity(G, com, weight="weight"), 3)},
        "nos": nos.rename_axis("orador").reset_index().to_dict("records"),
        "arestas": arestas[["orador_a", "orador_b", "sessoes_comuns"]].values.tolist(),
        "comunidades": linhas,
    }
    (ROOT / "data/interim/rede.json").write_text(json.dumps(out, ensure_ascii=False, default=int), encoding="utf-8")
    print(out["resumo"])
    print(comunidades.to_string())


if __name__ == "__main__":
    main()
