"""01 — Mapear o catálogo dos Diários da Assembleia Nacional (DAN) e das
Actas da Câmara Corporativa (ACC), I–XI Legislaturas (1935–1974).
Produz data/meta/inventario.csv com uma linha por número publicado."""
import re, csv, time, sys, pathlib
import requests
from concurrent.futures import ThreadPoolExecutor

BASE = "https://debates.parlamento.pt"
OUT = pathlib.Path(__file__).resolve().parents[1] / "data" / "meta" / "inventario.csv"

S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (investigacao academica; habitacao-estado-novo)"

def get(url, tries=5):
    for k in range(tries):
        try:
            r = S.get(url, timeout=60)
            if r.status_code == 200:
                return r.text
        except Exception:
            pass
        time.sleep(2 * (k + 1))
    raise RuntimeError(url)

def sub_links(html, prefix):
    pat = re.escape(prefix) + r"/[0-9A-Za-z]+"
    return sorted(set(m for m in re.findall(r'href="(' + pat + r')"', html)))

ROW = re.compile(r'<a href="(/catalogo/r2/(dan|acc)/[^"]+)">([^<]+)</a>\s*</td>\s*<td>\s*([0-9-]+)\s*</td>\s*<td>\s*(\d+)\s*</td>', re.S)

def session_rows(url):
    h = get(BASE + url)
    out = []
    for href, pub, label, date, pages in ROW.findall(h):
        parts = href.split("/")  # ['', 'catalogo','r2',pub,serie,legis,sessao,numero,data]
        out.append(dict(publicacao=pub, serie=parts[4], legislatura=parts[5], sessao=parts[6],
                        numero=parts[7], data=date, paginas=int(pages), rotulo=label.strip(),
                        url=BASE + href))
    return url, out

def main():
    sessions = []
    for pub in ("dan", "acc"):
        top = get(f"{BASE}/catalogo/r2/{pub}")
        for leg in sub_links(top, f"/catalogo/r2/{pub}/01"):
            for ses in sub_links(get(BASE + leg), leg):
                sessions.append(ses)
    print(len(sessions), "sessões legislativas", file=sys.stderr)
    rows = []
    with ThreadPoolExecutor(4) as ex:
        for url, rs in ex.map(session_rows, sessions):
            print(url, len(rs), file=sys.stderr)
            rows += rs
    rows.sort(key=lambda r: (r["publicacao"], r["legislatura"], r["sessao"], r["data"], r["numero"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print(len(rows), "números →", OUT, file=sys.stderr)

if __name__ == "__main__":
    main()
