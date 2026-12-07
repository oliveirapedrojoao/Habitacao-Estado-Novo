"""03 — Normalizar o corpus: separar páginas e parágrafos, atribuir oradores.
Entrada: data/raw/**.txt + data/meta/inventario.csv
Saída:  data/interim/paragrafos.parquet (um registo por parágrafo)
        data/processed/inventario_corrigido.csv (inventário deduplicado, com nº de palavras e páginas sem OCR)
"""
import re, csv, pathlib, sys
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PAGE_SEP = " \n\n \n\n"
NOT_OCR = "Página não processada!"
WORD = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ]+")
SPEAKER = re.compile(r"^((?:O|A)\s+(?:Digno\s+)?Sr[\.,_]?\s*(?:ª|a\.?)?\s*(?:D\.\s*)?[A-ZÁÉÍÓÚÂÊÔÃÕÇ][^:\n]{1,110}?)\s*[:;]\s", re.S)
ABERTURA = re.compile(r"^.{0,140}?[:;]\s*[-—–]?\s*(?:Sr\.?|Senhor) Presidente\b")
PALAVRA = re.compile(r"[Tt]em a palavra (?:o|a) (?:Sr\.?ª?|Sra\.?) (?:Deputad[oa] |Digno Procurador )?([A-ZÁÉÍÓÚÂÊÔÃÕÇ][^.,:;]{2,60})")
ORADOR = re.compile(r"^O\s+Orador\s*[:;.]")
RESET = re.compile(r"^(PARECER|Parecer n|CÂMARA CORPORATIVA|Câmara Corporativa\s*$|PROPOSTA DE LEI|Proposta de lei n|PROJECTO DE LEI|Projecto de lei n|TEXTO APROVADO|Texto aprovado|IMPRENSA NACIONAL|O REDACTOR|O Redactor|Rectifica|RECTIFICA|Requerimento|REQUERIMENTO|Nota de perguntas|Aviso prévio|AVISO PRÉVIO|SUMÁRIO|Sumário)")

# O catálogo arquiva sob a XI Legislatura alguns suplementos de 1971–1973 (X Legislatura).
# Regra: a XI Legislatura abriu a 15-11-1973; entradas anteriores a essa data passam para a X.
def leg_fix(leg, date):
    return "10" if leg == "11" and date < "1973-11-15" else leg

def clean_speaker(s):
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"^(O|A)\s+(Digno\s+)?Sr[\.,_]?\s*(ª|a\.?)?\s*", "", s)
    return s.strip(" .,")

def main():
    inv = pd.read_csv(ROOT / "data" / "meta" / "inventario.csv", dtype=str)
    inv["legislatura_catalogo"] = inv["legislatura"]
    inv["legislatura"] = [leg_fix(l, d) for l, d in zip(inv["legislatura_catalogo"], inv["data"])]
    inv["doc_id"] = inv.apply(lambda r: f"{r['publicacao']}_{r['legislatura_catalogo']}_{r['sessao']}_{r['numero']}_{r['data']}", axis=1)
    inv = inv.drop_duplicates(subset=["publicacao", "numero", "data"], keep="first").copy()
    recs, meta = [], []
    for _, r in inv.iterrows():
        p = RAW / r["publicacao"] / r["legislatura_catalogo"] / (r["doc_id"] + ".txt")
        if not p.exists():
            meta.append({**r.to_dict(), "descarregado": False, "palavras": 0, "paginas_sem_ocr": None})
            continue
        txt = p.read_text(encoding="utf-8")
        pages = txt.split(PAGE_SEP)
        speaker = None; tribuna = None
        nwords = 0; no_ocr = 0
        for pi, page in enumerate(pages, 1):
            if page.strip().startswith(NOT_OCR):
                no_ocr += 1; continue
            for qi, para in enumerate(re.split(r"\n\s*\n", page)):
                para = re.sub(r"\s+", " ", para).strip()
                if not para:
                    continue
                m = SPEAKER.match(para)
                if m and len(m.group(1)) < 120:
                    speaker = clean_speaker(m.group(1))
                    # quem está na tribuna: intervenção longa ou que abre com "Sr. Presidente" (não o próprio Presidente)
                    if speaker.startswith("Presidente"):
                        g = PALAVRA.search(para)
                        if g:
                            tribuna = clean_speaker("O Sr. " + g.group(1))
                    elif tribuna is None or ABERTURA.match(para):
                        tribuna = speaker
                elif ORADOR.match(para):
                    speaker = tribuna
                elif RESET.match(para):
                    speaker = None; tribuna = None
                nw = len(WORD.findall(para)); nwords += nw
                recs.append((r["doc_id"], r["publicacao"], r["legislatura"], r["sessao"], r["numero"], r["data"],
                             pi, qi, speaker, nw, para))
        meta.append({**r.to_dict(), "descarregado": True, "palavras": nwords, "paginas_sem_ocr": no_ocr,
                     "paginas_texto": len(pages)})
    df = pd.DataFrame(recs, columns=["doc_id", "publicacao", "legislatura", "sessao", "numero", "data",
                                     "pagina", "paragrafo", "orador", "palavras", "texto"])
    (ROOT / "data" / "interim").mkdir(parents=True, exist_ok=True)
    (ROOT / "data" / "processed").mkdir(parents=True, exist_ok=True)
    df.to_parquet(ROOT / "data" / "interim" / "paragrafos.parquet", index=False)
    pd.DataFrame(meta).to_csv(ROOT / "data" / "processed" / "inventario_corrigido.csv", index=False)
    print(len(df), "parágrafos;", df["palavras"].sum(), "palavras", file=sys.stderr)

if __name__ == "__main__":
    main()
