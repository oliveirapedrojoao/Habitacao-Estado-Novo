"""11 — Pacote de replicação (zip) e manifesto dos ficheiros descarregáveis do site."""
import json, zipfile, pathlib, csv, datetime
ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
DESC = {
 "passagens_habitacao.csv": "Todas as passagens (parágrafos) sobre habitação, com texto integral, metadados, regra de classificação, termos, tópico e ligação à página",
 "rendas_valores.csv": "Valores de rendas mencionados nos debates (escudos/mês), que revi e classifiquei à mão",
 "rendas_variacoes.csv": "Afirmações quantitativas sobre a evolução das rendas (estatísticas oficiais e estimativas)",
 "rendas_esforco.csv": "Peso da renda no rendimento familiar, segundo os exemplos citados",
 "episodios.csv": "Os 22 episódios parlamentares sobre habitação, com síntese e oradores principais",
 "episodios_numeros.csv": "Números do Diário/Actas que compõem cada episódio",
 "serie_anual.csv": "Série anual: palavras do corpus, passagens sobre habitação e sobre rendas, por publicação",
 "categorias_anuais.csv": "Passagens por categoria temática e ano",
 "vocabulario_rendas_anual.csv": "Famílias de expressões sobre rendas por ano",
 "topicos_nmf.csv": "Os 12 tópicos (NMF): rótulo, palavras e dimensão",
 "topicos_por_periodo.csv": "Peso de cada tópico por período",
 "palavras_chave_periodo.csv": "Palavras-chave de cada período (log-likelihood)",
 "oradores_habitacao.csv": "Oradores que mais falaram de habitação",
 "rede_nos.csv": "Rede de co-intervenção: oradores (nós) com passagens, sessões, grau, intermediação, comunidade e posição no gráfico",
 "rede_arestas.csv": "Rede de co-intervenção: pares de oradores que falaram de habitação na mesma sessão, com o número de sessões comuns",
 "rede_comunidades.csv": "Rede de co-intervenção: comunidades (Louvain) com anos, temas dominantes e oradores principais",
 "lugares.csv": "Lugares mencionados nas passagens, por período",
 "legislacao_citada.csv": "Diplomas legais citados nas passagens, com datas e descrição",
 "numeros_mais_habitacao.csv": "Os 80 números com mais texto sobre habitação, com sumário",
 "termos_frequencia.csv": "Frequência de cada termo do léxico",
 "inventario_corrigido.csv": "Inventário dos 3 294 números (DAN e ACC) com páginas, palavras e ligações",
 "lexico_habitacao.csv": "Léxico de habitação (expressões regulares, categoria, tipo)",
 "exclusoes.csv": "Marcadores de exclusão (rendas vitalícias, arrendamento rural, etc.)",
 "validacao_manual.csv": "Amostra de 180 parágrafos que rotulei à mão para validar a classificação",
 "validacao_metricas.json": "Métricas de precisão e cobertura da classificação",
}
INCLUDE = ["scripts", "lexico", "anotacoes", "data/meta", "data/processed", "README.md", "METODOLOGIA.md", "BIBLIOGRAFIA.md", "requirements.txt", "LICENCA.md",
           "site/index.html", "site/assets"]
def rows(p):
    if p.suffix != ".csv": return None
    with open(p, encoding="utf-8") as f: return sum(1 for _ in csv.reader(f)) - 1
def main():
    (ROOT / "dist").mkdir(exist_ok=True)
    z = ROOT / "dist/habitacao-estado-novo_pacote_replicacao.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for inc in INCLUDE:
            p = ROOT / inc
            files = [p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file() and "__pycache__" not in x.parts and x.suffix != ".parquet")
            for f in files:
                zf.write(f, "habitacao-estado-novo/" + str(f.relative_to(ROOT)))
        for f in sorted((SITE / "dados").glob("*")):
            if True:
                zf.write(f, "habitacao-estado-novo/site/dados/" + f.name)
        for f in sorted((SITE / "data").glob("*.json")):
            zf.write(f, "habitacao-estado-novo/site/data/" + f.name)
    man = []
    for name, d in DESC.items():
        p = SITE / "dados" / name
        man.append(dict(ficheiro=name, descricao=d, bytes=p.stat().st_size, linhas=rows(p)))
    # código e documentação servidos pelo site como texto (.txt / .md)
    cod = SITE / "codigo"; cod.mkdir(exist_ok=True)
    for f in cod.glob("*"): f.unlink()
    codigo = []
    for f in [ROOT / "README.md", ROOT / "METODOLOGIA.md", ROOT / "BIBLIOGRAFIA.md", ROOT / "LICENCA.md"]:
        (cod / f.name).write_bytes(f.read_bytes()); codigo.append(dict(ficheiro=f.name, servido=f.name, bytes=f.stat().st_size))
    (cod / "requirements.txt").write_bytes((ROOT / "requirements.txt").read_bytes()); codigo.append(dict(ficheiro="requirements.txt", servido="requirements.txt", bytes=(ROOT / "requirements.txt").stat().st_size))
    for sub in ["scripts", "anotacoes"]:
        for f in sorted((ROOT / sub).glob("*.py")):
            name = f"{sub}__{f.name}.txt"; (cod / name).write_bytes(f.read_bytes())
            codigo.append(dict(ficheiro=f"{sub}/{f.name}", servido=name, bytes=f.stat().st_size))
    (SITE / "data/manifest.json").write_text(json.dumps(dict(gerado=str(datetime.date.today()), ficheiros=man, codigo=codigo), ensure_ascii=False, indent=1))
    print(z.stat().st_size, "bytes")
if __name__ == "__main__":
    main()
