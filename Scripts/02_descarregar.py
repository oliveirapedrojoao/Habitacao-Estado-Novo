"""02 — Descarregar o texto OCR integral de cada número inventariado,
através do serviço de exportação de texto do portal debates.parlamento.pt.
Guarda data/raw/<pub>/<leg>/<pub>_<leg>_<sessao>_<numero>_<data>.txt
(as páginas vêm separadas por ' \\n\\n \\n\\n'). Retomável: salta ficheiros existentes."""
import csv, sys, time, pathlib, json
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = pathlib.Path(__file__).resolve().parents[1]
INV = ROOT / "data" / "meta" / "inventario.csv"
RAW = ROOT / "data" / "raw"
EXPORT = "https://debates.parlamento.pt/pagina/export"
UA = "Mozilla/5.0 (investigacao academica; habitacao-estado-novo)"

def doc_id(r):
    return f"{r['publicacao']}_{r['legislatura']}_{r['sessao']}_{r['numero']}_{r['data']}"

def path_for(r):
    return RAW / r["publicacao"] / r["legislatura"] / (doc_id(r) + ".txt")

def fetch(r, tries=6):
    p = path_for(r)
    if p.exists() and p.stat().st_size > 0:
        return r, "skip"
    data = dict(exportType="txt", exportControl="documentoCompleto", paginaInicial="1",
                paginaFinal=r["paginas"], periodo="r2", publicacao=r["publicacao"], serie=r["serie"],
                legis=r["legislatura"], sessao=r["sessao"], numero=r["numero"], data=r["data"],
                pagina="1", exportar="Exportar")
    for k in range(tries):
        try:
            resp = requests.post(EXPORT, data=data, headers={"User-Agent": UA}, timeout=180)
            if resp.status_code == 200 and resp.text.strip():
                resp.encoding = "utf-8"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(resp.text, encoding="utf-8")
                return r, "ok"
        except Exception:
            pass
        time.sleep(3 * (k + 1))
    return r, "falhou"

def main():
    rows = list(csv.DictReader(open(INV, encoding="utf-8")))
    res = {"ok": 0, "skip": 0, "falhou": []}
    with ThreadPoolExecutor(6) as ex:
        futs = [ex.submit(fetch, r) for r in rows]
        for i, f in enumerate(as_completed(futs), 1):
            r, st = f.result()
            if st == "falhou":
                res["falhou"].append(doc_id(r))
            else:
                res[st] += 1
            if i % 200 == 0:
                print(i, "/", len(rows), {k: (len(v) if isinstance(v, list) else v) for k, v in res.items()}, file=sys.stderr, flush=True)
    (ROOT / "data" / "meta" / "falhas_download.json").write_text(json.dumps(res["falhou"], indent=1))
    print("fim", {k: (len(v) if isinstance(v, list) else v) for k, v in res.items()}, file=sys.stderr)

if __name__ == "__main__":
    main()
