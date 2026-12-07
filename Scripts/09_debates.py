"""09 — Episódios parlamentares (curadoria em anotacoes/debates.py) e legislação anotada.
Saídas: data/processed/episodios.csv, episodios_numeros.csv, legislacao_citada.csv (com descrição)"""
import re, pathlib, importlib.util, sys
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "anotacoes" / f"{name}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def main():
    E = load("debates").E; L = load("legislacao").D
    full = pd.read_parquet(ROOT / "data/interim/paragrafos.parquet", columns=["doc_id", "texto"])
    head = full.groupby("doc_id").head(40).groupby("doc_id").texto.apply(lambda x: " ".join(x))
    pm = pd.read_parquet(ROOT / "data/interim/passagens_meta.parquet")
    inv = pd.read_csv(ROOT / "data/processed/inventario_corrigido.csv").set_index("doc_id")
    cnt = pm.groupby("doc_id").size()
    rows, links = [], []
    for e in E:
        cand = inv[(inv.data >= e["inicio"]) & (inv.data <= e["fim"]) & (inv.descarregado == True)].index
        docs = [d for d in cand if cnt.get(d, 0) >= e["minimo"] and re.search(e["rx"], head.get(d, ""), re.I)]
        docs = sorted(set(docs) | set(d for d in e["docs"] if d in inv.index), key=lambda d: (inv.at[d, "data"], d))
        s = pm[pm.doc_id.isin(docs)]
        spk = s[s.orador.notna() & ~s.orador.fillna("").str.startswith("Presidente")].groupby("orador").palavras.sum().sort_values(ascending=False)
        rows.append(dict(id=e["id"], titulo=e["titulo"], tipo=e["tipo"], camara=e["camara"],
                         data_inicio=inv.loc[docs, "data"].min() if docs else e["inicio"], data_fim=inv.loc[docs, "data"].max() if docs else e["fim"],
                         numeros=len(docs), paragrafos_habitacao=int(len(s)), palavras_habitacao=int(s.palavras.sum()),
                         paragrafos_rendas=int(s.rendas.sum()), oradores_principais="; ".join(spk.head(8).index),
                         sintese=e["sintese"], url_primeiro=inv.at[docs[0], "url"] if docs else ""))
        for d in docs:
            links.append(dict(episodio=e["id"], doc_id=d, data=inv.at[d, "data"], publicacao=inv.at[d, "publicacao"].upper(),
                              numero=inv.at[d, "numero"], paginas=int(inv.at[d, "paginas"]), paragrafos_habitacao=int(cnt.get(d, 0)), url=inv.at[d, "url"]))
        print(e["id"], len(docs), len(s), file=sys.stderr)
    pd.DataFrame(rows).to_csv(ROOT / "data/processed/episodios.csv", index=False)
    pd.DataFrame(links).to_csv(ROOT / "data/processed/episodios_numeros.csv", index=False)
    lg = pd.read_csv(ROOT / "data/processed/legislacao_citada.csv")
    lg["descricao"] = lg.diploma.map(L).fillna("")
    lg.to_csv(ROOT / "data/processed/legislacao_citada.csv", index=False)

if __name__ == "__main__":
    main()
