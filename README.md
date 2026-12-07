# Habitação no Estado Novo vista pelos debates parlamentares

Neste projeto analisei computacionalmente o texto integral do *Diário das Sessões da Assembleia Nacional* (DAN) e das *Actas da Câmara Corporativa* (ACC) da I à XI Legislatura (1935–1974) sobre **habitação e rendas**: quando e com que frequência se falou do tema, como evoluíram as rendas citadas, quais foram os principais debates e preocupações e quem interveio.

| | |
|---|---|
| Números inventariados | 3 294 (2 682 DAN + 612 ACC) |
| Números lidos (texto integral) | 3 293 |
| Páginas / palavras | 63 308 / 46,4 milhões |
| Passagens sobre habitação | 9 869 (3 878 sobre rendas), em 1 509 números |
| Valores de rendas revistos à mão | 160 (de 492 candidatos) |
| Episódios parlamentares anotados | 22 |
| Rede de co-intervenção | 249 oradores, 897 ligações |

## Ver o site

- **Online (GitHub Pages):** depois de publicar o repositório, o site fica em `https://<utilizador>.github.io/<repositório>/` (ver abaixo).
- **Num só ficheiro:** `habitacao-estado-novo.html` abre com duplo clique, sem servidor e fora desta pasta. Traz os dados e o arquivo pesquisável dentro da própria página; só o ficheiro `passagens_habitacao.csv` (17 MB) fica de fora e está em `site/dados/`.
- **Localmente, a partir da pasta:** `python -m http.server -d site` e abrir <http://localhost:8000>.

### Publicar no GitHub Pages

1. Criar um repositório no GitHub e enviar o conteúdo desta pasta.
2. Em *Settings → Pages*, escolher *Source: GitHub Actions*.
3. O ficheiro `.github/workflows/pages.yml` publica a pasta `site/` a cada `push` para o ramo `main`.

## Estrutura

```
scripts/        pipeline Python numerado (01 → 12; 08b para a rede)
lexico/         léxico de habitação, exclusões e stopwords
anotacoes/      as minhas decisões manuais: valores de rendas, variações, episódios, legislação, temas, comunidades da rede
data/meta/      inventário bruto, falhas, validação manual e métricas
data/processed/ tabelas finais (CSV)
site/           website estático (index.html, assets/, data/*.json, dados/*.csv, codigo/)
habitacao-estado-novo.html   o site num só ficheiro
```

O texto integral do corpus (`data/raw/`, ~300 MB) e os ficheiros intermédios (`data/interim/`) não estão no repositório. Podem ser recriados com os passos 01–08b; o corpus também está disponível à parte (`corpus_texto_integral`: um `.tar.xz` por publicação e legislatura).

## Reproduzir

```bash
pip install -r requirements.txt
python scripts/01_catalogo.py           # inventário dos números (debates.parlamento.pt)
python scripts/02_descarregar.py        # texto OCR integral (~11 min; retomável)
python scripts/03_corpus.py             # páginas, parágrafos, oradores
python scripts/04_classificar.py        # passagens sobre habitação
python scripts/05_amostra_validacao.py  # amostra para validação (rotulagem em data/meta/validacao_manual.csv)
python scripts/05b_metricas_validacao.py
python scripts/06_rendas_extrair.py     # candidatos a valores e variações de rendas
python scripts/07_rendas_consolidar.py  # aplica anotacoes/anotacao_rendas_*.py
python scripts/08_analise.py            # séries, vocabulário, oradores, lugares, legislação, NMF
python scripts/08b_rede.py              # rede de co-intervenção (NetworkX)
python scripts/09_debates.py            # episódios (anotacoes/debates.py)
python scripts/10_site.py               # dados do site e CSV abertos
python scripts/11_pacote.py             # pacote de replicação + manifesto
python scripts/12_html_unico.py         # site num só ficheiro HTML
```

O portal recusa o *user-agent* por omissão de `urllib`, por isso usei `requests` com um *user-agent* próprio. A recolha usa 4–6 ligações simultâneas, com novas tentativas e espera progressiva.

## Ficheiros principais (site/dados/)

- `passagens_habitacao.csv`: todas as passagens, com texto, regra de classificação, termos, tópico NMF, orador e ligação à página.
- `rendas_valores.csv`, `rendas_variacoes.csv`, `rendas_esforco.csv`: dados sobre rendas, que revi à mão.
- `rede_nos.csv`, `rede_arestas.csv`, `rede_comunidades.csv`: rede de co-intervenção (podem ser abertos no Gephi).
- `episodios.csv`, `episodios_numeros.csv`: os 22 episódios parlamentares.
- `serie_anual.csv`, `categorias_anuais.csv`, `vocabulario_rendas_anual.csv`, `topicos_*.csv`, `palavras_chave_periodo.csv`, `oradores_habitacao.csv`, `lugares.csv`, `legislacao_citada.csv`.
- `lexico_habitacao.csv`, `exclusoes.csv`, `validacao_manual.csv`, `validacao_metricas.json`.

Os detalhes e os limites estão em `METODOLOGIA.md`; a bibliografia sobre o tema está em `BIBLIOGRAFIA.md`.

## Citar

Oliveira, João Pedro (2026). *Habitação no Estado Novo vista pelos debates parlamentares: corpus, dados e análise dos Diários da Assembleia Nacional e das Actas da Câmara Corporativa (1935–1974)*. Dados derivados sob CC BY 4.0; código sob MIT. Fonte: Assembleia da República, debates.parlamento.pt. Ver também `CITATION.cff`.
