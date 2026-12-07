# Metodologia

## 1. Corpus
- **Fonte:** catálogo `r2/dan` (Diário das Sessões da Assembleia Nacional) e `r2/acc` (Actas da Câmara Corporativa) de debates.parlamento.pt.
- **Inventário (01):** percorri as legislaturas e as sessões legislativas e li cada tabela de números (número, data, páginas). Obtive 3 296 entradas. Duas são duplicados do catálogo (números de 1971 repetidos na XI Legislatura), o que dá 3 294 números únicos.
- **Correção de legislatura:** cinco suplementos de 1973, anteriores à abertura da XI Legislatura (15-11-1973), aparecem no catálogo da XI. Atribuí-os à X.
- **Texto (02):** descarreguei o texto completo de cada número através da exportação do portal (`/pagina/export`, `exportType=txt`). As páginas vêm separadas por uma linha em branco com espaço; as páginas sem OCR vêm marcadas «Página não processada!» (358 páginas). Um número (ACC, 1946-02-21, suplemento 035S2) devolve «página não encontrada». Fiquei com 3 293 números, 63 308 páginas e 46,4 milhões de palavras.
- **Actas antes de 1953:** o catálogo `acc` quase não tem números anteriores à VI Legislatura, porque os pareceres da Câmara Corporativa eram então publicados como suplementos do Diário das Sessões. Esses pareceres estão, por isso, no corpus DAN.

## 2. Parágrafos e oradores (03)
- Dividi o texto em páginas e parágrafos (793 223).
- **Orador:** uma linha «O Sr. X:» abre uma intervenção. «O Orador:» devolve a palavra a quem está na tribuna: quem abriu com «Sr. Presidente», ou quem o Presidente anunciou com «Tem a palavra o Sr. Deputado X». Os parágrafos seguintes herdam o orador até à intervenção seguinte. Os títulos de pareceres e propostas reiniciam a atribuição.
- Fundi os nomes com variantes ortográficas ou de OCR por semelhança (≥ 0,92), com correções manuais (`data/meta/oradores_normalizacao.csv`). Separei o homónimo conhecido de Sá Carneiro: as intervenções de 1969 em diante são atribuídas a Francisco Sá Carneiro (X Legislatura). Outros homónimos de épocas diferentes podem continuar fundidos.

## 3. Classificação das passagens (04)
- **Léxico** (`lexico/lexico_habitacao.csv`): 63 expressões regulares em 8 categorias. Cada uma é *forte* (basta para classificar) ou *ambígua* (precisa de contexto). Cinco termos de domínio (urbanização, construção civil, expropriação, crédito, previdência) e o rendimento colectável só servem para etiquetar.
- **Exclusões** (`lexico/exclusoes.csv`): rendas vitalícias e perpétuas, renda nacional e imposto de renda, rendas de bilros, arrendamento rural e renda da terra, fogos florestais e fogos como agregados de uma povoação, alojamento turístico, barracas militares e de feira, monopólios, rendas de casa como despesa orçamental.
- **Regras:** (a) termo forte; (b) termo ambíguo com uma palavra de contexto habitacional a ±200 caracteres e sem exclusão nessa janela; (c) termo ambíguo de arrendamento num número que é um debate de inquilinato urbano. Considero que um número é um debate de inquilinato urbano se tiver pelo menos 3 parágrafos com termos fortes de inquilinato e mais do dobro dos parágrafos com marcadores rurais. Nos números dominados pelo arrendamento rural (por exemplo, a lei de 1961–62), os termos ambíguos de arrendamento não contam.
- Testei e abandonei um classificador supervisionado (TF-IDF e regressão logística treinada com os rótulos das regras). Na revisão manual tinha muitos falsos positivos (previdência, urbanização administrativa, arrendamento rural). Optei por regras transparentes, validadas à mão.
- Resultado: 9 869 passagens em 1 509 números, 3 878 delas sobre rendas.

## 4. Validação (05)
Rotulei à mão uma amostra estratificada (semente 2026) de 180 parágrafos: 60 da regra (a), 40 da (b), 30 da (c) e 50 candidatos rejeitados. Depois afinei as regras com base nos erros (léxico de «fogos», «hóspedes», alojamento turístico, contexto alargado para habitação precária). As métricas reaplicam as regras finais aos itens rotulados, com pós-estratificação:
- precisão estimada: **85,4%**; nas passagens com 2 ou mais termos do léxico: **92,9%**;
- cobertura entre os parágrafos com termos do léxico: **97,9%**. Este método não permite medir a cobertura de passagens sem nenhum termo do léxico.
Os falsos positivos típicos são menções incidentais: «zona habitacional», «marginada de habitações», «Rendas de casa» como rubrica orçamental.

## 5. Rendas (06–07)
- **Valores:** extraí os montantes em escudos (`300$00`, `1.500$`, `1:500$00`, `x contos`) em frases com «renda», «aluguer», «inquilino»… dentro das passagens sobre rendas: 492 candidatos. Revi-os todos à mão (`anotacoes/anotacao_rendas_valores.py`) e classifiquei-os como *praticada* (paga ou pedida no mercado), *programa* (casas económicas, de renda económica, bairros sociais e assistenciais), *acessível* (renda que as famílias podiam pagar), *legal* (limiares legais e fiscais) ou *hipotética* (exemplos de cálculo). Para cada valor registei o lugar, o segmento e o valor mensal normalizado (anual ÷ 12; semanal × 52/12; diário × 30). Descartei salários, multas, rendas rurais, orçamentos e duplicados. Datei quatro valores pelo ano a que o orador se refere. Ficaram 160 valores.
- **Variações:** encontrei 245 frases com percentagens ou multiplicadores perto de verbos de subida e descida. Retive 21 afirmações sobre a evolução observada ou estimada das rendas (estatísticas oficiais do INE citadas, estimativas de oradores, propostas legais) e 7 sobre o peso da renda no rendimento.
- **Interpretação:** são valores *discursivos*, escolhidos pelos oradores para argumentar, e não uma amostra representativa nem um índice de preços. No site mostro-os em escala linear e resumo-os por década com a mediana e o número de valores.

## 6. Análises (08)
- Séries anuais normalizadas por 100 mil palavras do corpus de cada ano.
- Famílias de expressões sobre rendas (expressões regulares documentadas no script), em percentagem das passagens sobre habitação de cada período.
- Palavras-chave por período: log-likelihood de Dunning (frequência ≥ 15) das passagens de um período contra as dos outros três.
- Temas: TF-IDF (unigramas e bigramas, min_df = 8, max_df = 0,35, stopwords próprias) sobre 7 784 passagens com 40 ou mais palavras; NMF com 12 componentes (nndsvda, semente 42). Escrevi os rótulos à mão depois de ler as palavras e os exemplos (`anotacoes/topicos.py`).
- Legislação citada: expressões regulares sobre «Lei / Decreto-Lei / Decreto n.º …» (excluindo «projecto/proposta de lei n.º»), com a data mais frequente. Só escrevi descrições quando o contexto no próprio corpus as confirmava (`anotacoes/legislacao.py`).

## 7. Rede de co-intervenção (08b)
- **Nós:** oradores com 3 ou mais passagens sobre habitação, sem o Presidente da Mesa (249 oradores ligados).
- **Ligações:** dois oradores ficam ligados quando ambos intervieram sobre habitação na mesma sessão (o mesmo número do Diário). O peso é o número de sessões em que isso aconteceu (897 ligações).
- **Métricas:** grau, grau ponderado e intermediação (Brandes, com distância = 1/peso). Comunidades pelo método de Louvain (semente 42; modularidade 0,51). Posições calculadas com o algoritmo de Kamada–Kawai na componente principal e afinadas com o algoritmo de forças de Fruchterman–Reingold (semente 42), para que a figura seja reproduzível; as duas componentes pequenas ficam num canto.
- **Rótulos:** escrevi os nomes das comunidades depois de ver os anos, os temas e os oradores principais de cada uma (`anotacoes/rede.py`).
- **Leitura:** uma ligação indica presença no mesmo debate, não acordo nem diálogo direto. Como só coincide na mesma sessão quem pertence à mesma legislatura, a rede reflete sobretudo a cronologia.

## 8. Episódios (09)
Defini 22 episódios em `anotacoes/debates.py`. Cada episódio tem uma janela de datas, uma expressão regular aplicada ao sumário ou cabeçalho (40 primeiros parágrafos) de cada número, um mínimo de passagens e números acrescentados explicitamente. Escrevi as sínteses a partir dos sumários oficiais e das passagens e confirmei as afirmações factuais no texto.

## 9. Limites
- Erros de OCR do portal: números deturpados («1110$»), palavras trocadas («habitações» por «habilitados»), tabelas «[Ver quadro na imagem]» sem conteúdo.
- A classificação é lexical e a atribuição de oradores é heurística.
- Os valores de rendas sobrerrepresentam Lisboa e o Porto e os casos extremos usados como argumento.
- A Câmara Corporativa está representada pelas Actas a partir de 1953; antes, pelos pareceres publicados no Diário.

## 10. Bibliografia
A bibliografia sobre o tema (teses de doutoramento, livros e artigos) está em `BIBLIOGRAFIA.md` e no site.

## 11. Referências de método
- Blondel, V. D., Guillaume, J.-L., Lambiotte, R., & Lefebvre, E. (2008). Fast unfolding of communities in large networks. *Journal of Statistical Mechanics: Theory and Experiment*, P10008.
- Brandes, U. (2001). A faster algorithm for betweenness centrality. *Journal of Mathematical Sociology*, 25(2), 163–177.
- Dunning, T. (1993). Accurate methods for the statistics of surprise and coincidence. *Computational Linguistics*, 19(1), 61–74.
- Fruchterman, T. M. J., & Reingold, E. M. (1991). Graph drawing by force-directed placement. *Software: Practice and Experience*, 21(11), 1129–1164.
- Kamada, T., & Kawai, S. (1989). An algorithm for drawing general undirected graphs. *Information Processing Letters*, 31(1), 7–15.
- Hagberg, A. A., Schult, D. A., & Swart, P. J. (2008). Exploring network structure, dynamics, and function using NetworkX. *Proceedings of the 7th Python in Science Conference*, 11–15.
- Lee, D. D., & Seung, H. S. (1999). Learning the parts of objects by non-negative matrix factorization. *Nature*, 401, 788–791.
- Pedregosa, F., et al. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research*, 12, 2825–2830.
