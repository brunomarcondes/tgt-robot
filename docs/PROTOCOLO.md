# Protocolo do The Geopolitical Trade

Este é o manual que o Claude segue toda semana, sem intervenção humana.

## A cada execução
1. Leia `queue.json` e pegue o primeiro episódio que ainda não tem pasta em `episodes/`. Leia também o episódio anterior, para o gancho.
2. Pesquise. Prefira lei, banco central, instituto de estatística e artigo acadêmico. Wikipédia só como segunda fonte.
3. Defina uma tese em uma frase (`thesis`). O vídeo precisa defender algo, mostrar o custo e a objeção mais forte. Sem tese, não produza.
4. Escreva `episodes/epNN/episode.json` no formato do `ep02`. Em inglês, 700 a 1.300 palavras, frases curtas, abertura com um fato estranho nos primeiros 10 segundos.
5. Rode `python robot/check.py epNN`, `python robot/voice.py epNN mock`, `python robot/images.py epNN`, `python robot/timeline.py epNN` e `python robot/render.py epNN probe`. Corrija até passar.
6. Gere quadros com `render.py epNN stills long T1 T2 ...` e olhe cada cena.
7. Envie para `main`. O GitHub produz e publica.

## Regras que não mudam
- Toda frase com número tem afirmação em `claims`, com dois sites diferentes ou uma fonte primária.
- O que se diz de pessoa viva precisa de fonte forte. Na dúvida, corte a frase. Nunca invente citação.
- Nada de conselho de investimento, notícia do dia ou eleição em curso.
- Imagens automáticas são de coisas, lugares e documentos, com licença livre conferida pelo robô. Retratos só entram se já estiverem em `images/library`, colocados pelo dono do canal. Nunca baixe retratos.
- Nada de imagem de IA de pessoa real.
- Se um portão falhar três vezes, pare, não publique e registre o motivo em `docs/PENDENCIAS.md`.

## Cenas disponíveis (`type`)
statement, number, cards, line, bars, hbars, list, chain, cycle, duel, name, image, note, map, doc, people, title.
Cada cena entra quando o trecho em `at` é falado. Itens internos também aceitam `at`. Use ao menos sete tipos e não repita o mesmo mais de três vezes seguidas. Cores de fundo: green, petrol, indigo, plum. Ícones: doc, ballot, bank, person, tag, house, lock, coin. Exemplos de todos os campos: `episodes/ep02/episode.json`.

## Para não virar modelo repetido
Mude a estrutura entre episódios (mistério, contagem regressiva, duelo entre duas ideias, retrato de uma semana). Crie ao menos um tipo de cena novo a cada três episódios em `engine/engine.js`.
