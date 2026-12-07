"""06 — Extrair menções quantitativas a rendas de habitação (valores em escudos e variações).
Entrada: data/processed/passagens_habitacao.parquet
Saídas: data/interim/rendas_valores_candidatos.csv  (valores monetários em frases sobre rendas)
        data/interim/rendas_variacoes_candidatos.csv (percentagens / multiplicadores de aumento)
Os candidatos são depois revistos manualmente (data/meta/anotacao_rendas_*.csv)."""
import re, pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
SENT = re.compile(r"(?<=[.;!?»])\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ«(\d])")
RENT = re.compile(r"\brendas?\b|\balugue(?:r|res)\b|\barrendad[oa]s?\b|\bpaga(?:m|va|vam|r)? (?:de |por )?(?:casa|quarto)|\binquilin", re.I)
MONEY = re.compile(r"(?<![\d$])(\d{1,3}(?:[.:\s]\d{3})+|\d{1,6})(?:\s?\$\s?(\d{2})?|\s?(?:escudos|esc\.))(?![\d])|(?<![\d])(\d{1,3}(?:[.,]\d{1,3})?)\s?contos\b", re.I)
MENS = re.compile(r"mensa(?:l|is)|por m[êe]s|ao m[êe]s|cada m[êe]s|\bm[êe]s\b|\bmeses\b", re.I)
ANU = re.compile(r"anua(?:l|is)|por ano|ao ano|\bano\b", re.I)
PCT = re.compile(r"(\d{1,4}(?:[.,]\d+)?)\s?(?:%|por\s?cento)", re.I)
MULT = re.compile(r"\b(?:duplic\w+|triplic\w+|quadruplic\w+|quintuplic\w+|decuplic\w+|o dobro|o triplo|o quádruplo|o quíntuplo|o décuplo|(?:\d+|duas|três|quatro|cinco|seis|sete|oito|nove|dez|vinte) vezes (?:mais|superior|maior|o valor|a renda|as rendas))", re.I)
UP = re.compile(r"\b(?:aument|sub(?:iu|iram|ir|ida|ido|indo)|subida|elev(?:ação|ar|ou|aram|adas?|ad[oa]s?)|agrav|actualiz|atualiz|encarec|alta d|mais car|duplic|triplic|multiplic|decuplic)", re.I)
DOWN = re.compile(r"\b(?:baix(?:a|ar|ou|aram)|diminu|redu[zç]|desc(?:er|eu|ida))", re.I)

def parse_amount(g1, g2, g3):
    if g3:  # contos
        return float(g3.replace(",", ".")) * 1000
    v = float(re.sub(r"[.:\s]", "", g1))
    if g2:
        v += float(g2) / 100
    return v

def main():
    p = pd.read_parquet(ROOT / "data/processed/passagens_habitacao.parquet")
    p = p[p.termos.str.contains(r"R0|R1|P02|P03|P01", regex=True)]
    vals, chg = [], []
    for i, r in p.iterrows():
        for si, s in enumerate(SENT.split(r.texto)):
            if not RENT.search(s):
                continue
            for m in MONEY.finditer(s):
                v = parse_amount(m.group(1), m.group(2), m.group(3))
                w = s[max(0, m.start() - 60): m.end() + 60]
                unidade = "mensal" if MENS.search(w) else ("anual" if ANU.search(w) else "nd")
                vals.append(dict(par_id=i, doc_id=r.doc_id, publicacao=r.publicacao, data=r.data, pagina=r.pagina,
                                 orador=r.orador, valor_esc=v, unidade_auto=unidade, expressao=m.group(0).strip(), frase=s.strip()[:900]))
            if UP.search(s) or DOWN.search(s) or MULT.search(s):
                pcts = [m.group(0) for m in PCT.finditer(s)]
                mults = [m.group(0) for m in MULT.finditer(s)]
                if pcts or mults:
                    chg.append(dict(par_id=i, doc_id=r.doc_id, publicacao=r.publicacao, data=r.data, pagina=r.pagina,
                                    orador=r.orador, percentagens="; ".join(pcts), multiplicadores="; ".join(mults),
                                    sentido_auto="subida" if UP.search(s) else "descida", frase=s.strip()[:900]))
    v = pd.DataFrame(vals); c = pd.DataFrame(chg)
    v.to_csv(ROOT / "data/interim/rendas_valores_candidatos.csv", index_label="cand_id")
    c.to_csv(ROOT / "data/interim/rendas_variacoes_candidatos.csv", index_label="cand_id")
    print(len(v), "valores;", len(c), "variações")

if __name__ == "__main__":
    main()
