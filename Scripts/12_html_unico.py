"""12 — Versão do site num só ficheiro HTML, que abre fora da pasta (duplo clique, sem servidor).

Junta index.html, site.css, site.js e os dados (site.json, arquivo.json, manifest.json) numa única página.
Os ficheiros de dados abertos e o código ficam embutidos para descarregar a partir da página, exceto
passagens_habitacao.csv (17 MB), que continua em site/dados/.
Saída: habitacao-estado-novo.html (na raiz do repositório).
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
GRANDES = {"dados/passagens_habitacao.csv"}


def bloco(id_, texto):
    # dentro de <script type="application/json">, «<» escapado como \u003c (válido em JSON) evita fechar o bloco
    seguro = texto.replace("<", "\\u003c")
    return '<script type="application/json" id="' + id_ + '">' + seguro + '</script>\n'


def main():
    html = (SITE / "index.html").read_text(encoding="utf-8")
    css = (SITE / "assets/site.css").read_text(encoding="utf-8")
    js = (SITE / "assets/site.js").read_text(encoding="utf-8")
    ficheiros = {}
    for pasta in ["dados", "codigo"]:
        for f in sorted((SITE / pasta).iterdir()):
            chave = f"{pasta}/{f.name}"
            if f.is_file() and chave not in GRANDES:
                ficheiros[chave] = f.read_text(encoding="utf-8")
    dados = (bloco("emb-site", (SITE / "data/site.json").read_text(encoding="utf-8"))
             + bloco("emb-manifest", (SITE / "data/manifest.json").read_text(encoding="utf-8"))
             + bloco("emb-arquivo", (SITE / "data/arquivo.json").read_text(encoding="utf-8"))
             + bloco("emb-ficheiros", json.dumps(ficheiros, ensure_ascii=False)))
    a = '<link rel="stylesheet" href="assets/site.css">'
    b = '<script src="assets/site.js"></script>'
    assert a in html and b in html
    html = html.replace(a, "<style>\n" + css + "\n</style>")
    html = html.replace(b, dados + "<script>\n" + js.replace("</script", "<\\/script") + "\n</script>")
    html = html.replace("<title>Habitação no Estado Novo</title>", "<title>Habitação no Estado Novo (ficheiro único)</title>")
    out = ROOT / "habitacao-estado-novo.html"
    out.write_text(html, encoding="utf-8")
    print(out, round(out.stat().st_size / 1e6, 1), "MB;", len(ficheiros), "ficheiros embutidos")


if __name__ == "__main__":
    main()
