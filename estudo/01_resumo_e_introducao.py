# %% [markdown]
# # Estudo 1 — Resumo, Introdução e Objetivos (Seções 1 e 1.1)
#
# Este caderno responde aos pontos da sua revisão de 16/10 sobre o **Resumo**, a **Introdução** e a **Seção 1.1**.
# Cada bloco traz (1) o trecho do TCC, (2) a explicação em linguagem simples e (3), quando dá, um exemplo que você
# roda e confere. Os números saem dos dados reais do TCC (`extras/linhagem.json`), e não de cópia manual: se um
# número do texto estiver errado, o caderno mostra.
#
# **Como usar**
# - VS Code: abra o `.ipynb` e clique em *Run All*; ou abra o `.py` e clique em *Run Cell* acima de cada `# %%`.
# - Terminal, de dentro da pasta `estudo`: `python 01_resumo_e_introducao.py` roda tudo e imprime os resultados.
# - Só precisa de Python 3.10 ou mais novo; este caderno não usa pacote extra.
#
# As fórmulas têm cadernos próprios: `02` (LLM e busca), `03` (consistência e entropia), `04` (engenharia de dados) e
# `05` (métricas, AURC, *G* e *bootstrap*).

# %%
# Carrega os dados reais do TCC. O arquivo é gerado pelo extras/exportar_linhagem.py e tem, para cada pergunta,
# a busca, o contexto, as 6 chamadas ao modelo, a consistência, a validação e a decisão de cada configuração.
import json                                    # lê o arquivo .json
import re                                      # expressões regulares (procurar padrões em texto)
import hashlib                                 # SHA-256
from pathlib import Path                       # caminhos de arquivo que funcionam no Windows e no Linux


def carregar_linhagem():
    """Procura extras/linhagem.json subindo a partir da pasta deste arquivo (ou da pasta atual, no caderno)."""
    base = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
    for pasta in (base, base.parent, Path.cwd(), Path.cwd().parent):
        arquivo = pasta / "extras" / "linhagem.json"
        if arquivo.exists():
            return json.loads(arquivo.read_text(encoding="utf-8"))
    raise FileNotFoundError("Não achei extras/linhagem.json: rode este arquivo de dentro da pasta TCC/estudo.")


LIN = carregar_linhagem()
PERG = {q["id"]: q for q in LIN["perguntas"]}             # pergunta por id: PERG["p076"]
UNID = {u["id"]: u for u in LIN["unidades"]}              # unidade por id: UNID["TD:s13.1"]
TESTE = [q for q in LIN["perguntas"] if q["conjunto"] == "teste"]   # as 74 perguntas do teste
TAU = LIN["parametros"]["tau"]                            # limiar de consistência calibrado na validação
print(len(LIN["perguntas"]), "perguntas,", len(LIN["unidades"]), "unidades,", len(TESTE), "no teste, tau =", TAU)


def brl(x):
    """Formata em reais no padrão brasileiro: 1234.5 -> 'R$ 1.234,50'."""
    return "R$ " + f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(x, casas=1):
    """Formata fração como percentual brasileiro: 0.175 -> '17,5%'."""
    return f"{100 * x:.{casas}f}".replace(".", ",") + "%"

# %% [markdown]
# ---
# # Parte A — Resumo
#
# ## A1. O conector entre o 1º e o 2º período
#
# **Antes:** "...como a tributação das aplicações, a garantia do Fundo Garantidor de Créditos e as regras do Tesouro
# Direto. Bases de conhecimento consultadas por Modelos de Linguagem de Grande Escala (LLMs) respondem a partir de
# trechos recuperados..."
#
# **Depois:** "...como as de tributação, do Fundo Garantidor de Créditos e do Tesouro Direto. **Para consultá-las, o setor
# usa** bases de conhecimento com Modelos de Linguagem de Grande Escala (LLMs), que respondem a partir de trechos
# recuperados..."
#
# O 1º período apresenta o **problema** (regras espalhadas em várias fontes); o 2º apresentava a **ferramenta** sem
# dizer por que ela aparecia. "Para consultá-las" liga as duas ideias: a ferramenta existe *para* consultar aquelas
# regras, e o pronome "-las" retoma "regras de negócio".
#
# ## A2. "Quatro fontes públicas": a banca pode questionar? Mais fontes melhorariam as respostas?
#
# Pode questionar, e a resposta está nos seus próprios dados. Primeiro, o que são as quatro fontes:

# %%
print(f"{'fonte':9} {'formato':12} {'silver':>6} {'gold':>5} {'quarentena':>10}   nome")
for f in LIN["fontes"]:                                   # uma linha por fonte do corpus
    u = f["unidades"]                                     # quantas unidades cada fonte gerou em cada camada
    print(f"{f['fonte']:9} {f['tipo']:12} {u['silver']:>6} {u['gold']:>5} {u['quarentena']:>10}   {f['nome']}")

# %% [markdown]
# **Por que quatro bastam para o objetivo do TCC.** O objetivo não é cobrir toda a regulação, e sim medir se dois
# controles reduzem a alucinação. Para isso, o corpus precisa (a) cobrir os assuntos das perguntas (imposto, garantia do
# FGC, regras e tarifas do Tesouro Direto); (b) ter **formatos diferentes**, porque cada formato exige um conector
# próprio na *Silver* (`pdf_qa`, `pdf_artigos` e `html` na tabela acima); e (c) ser pequeno o bastante para o autor
# conferir cada resposta do gabarito no documento original. Quatro fontes, de quatro instituições e em três formatos,
# cumprem os três requisitos. É a "versão pequena e fiel" que a DSR pede.
#
# **Mais fontes melhorariam as respostas? Pelos seus resultados, provavelmente não:**
# 1. **A busca já acha a evidência.** O *recall*@5 do teste (fração das perguntas respondíveis cuja unidade de
#    evidência ficou entre as 5 primeiras da busca) foi 0,98. Não falta texto: o modelo lê errado o texto que recebe.
# 2. **O erro dominante é de leitura.** 14 dos 24 erros de G0 foram escolher, no contexto, o número que responde a
#    *outra* pergunta. Mais fontes trazem mais trechos parecidos, com mais percentuais, prazos e horários, isto é,
#    mais **distratores** (SHI et al., 2023); isso tende a piorar, e não a melhorar, esse erro.
# 3. **Mais fontes aumentariam a cobertura**, mas o estrato C (sem resposta na base) é proposital: é ele que testa se
#    o sistema sabe se abster.
# 4. **O protocolo está congelado.** Trocar o corpus exigiria novo gabarito e novo teste (a lista do teste foi selada
#    por SHA-256 antes de qualquer resposta).
#
# **Frase pronta para a defesa:** "O número de fontes não foi o fator limitante: a evidência esteve entre os cinco
# primeiros trechos em 98% das perguntas, e o limite foi a leitura do modelo. Mais fontes ampliariam a cobertura, mas
# também os distratores, e exigiriam novo gabarito; ficam como trabalho futuro."

# %%
rec = LIN["resumo"]["teste"]["oficial"]["recuperacao"]   # recall@k de cada busca, no teste
print("perguntas respondíveis no teste:", rec["n_perguntas"])
for busca in ("bm25", "densa", "hibrida"):
    print(f"  recall@5 da busca {busca:8}: {rec[busca]['@5']:.2f}")
print("\nTipos dos 24 erros de G0 (base sem controle) no teste:")
for tipo, n in LIN["resumo"]["teste"]["erros_g0"].items():
    print(f"  {tipo:25} {n}")

# %% [markdown]
# ## A3. "...divide quatro fontes públicas em unidades de conhecimento (perguntas, artigos e seções)"
#
# Uma **unidade de conhecimento** é o menor pedaço de texto que responde a algo sozinho, com a origem anotada. A camada
# *Silver* corta cada fonte assim:
# - a Receita (PDF de perguntas e respostas): **uma unidade por pergunta oficial** (704 a 745);
# - o regulamento do FGC (PDF de artigos): **uma unidade por artigo**;
# - o Tesouro Direto e a B3 (páginas HTML): **uma unidade por seção** da página.
#
# Se a unidade passa de 1.200 caracteres, ela é dividida no fim de um bloco ou de uma frase (por isso a Receita tem 42
# perguntas, mas 53 unidades). Toda unidade, venha de onde vier, tem **os mesmos campos**: é o "esquema único", como
# numa tabela em que toda linha tem as mesmas colunas.

# %%
for uid in ("RFB-IRPF:q737", "FGC:art2.8", "TD:s13.1", "B3-TD:s01"):   # uma unidade de cada fonte
    u = UNID[uid]
    print(f"id={u['id']}  fonte={u['fonte']}  caracteres={u['caracteres']}")
    print(f"   seção: {u['secao'][:70]}")
    print(f"   conteúdo: {u['conteudo'][:140].replace(chr(10), ' / ')}...\n")
esquemas = {tuple(sorted(u)) for u in LIN["unidades"]}   # cada esquema = a lista de campos de uma unidade
print("esquemas distintos entre as", len(LIN["unidades"]), "unidades:", len(esquemas), "(1 = esquema único)")
print("campos:", sorted(LIN["unidades"][0]))

# %% [markdown]
# ## A4. "...recupera trechos por busca híbrida, por palavras e por sentido"
#
# São duas buscas que se completam:
# - **por palavras** (lexical, BM25): acha a unidade que tem as mesmas palavras da pergunta. É boa para termos exatos,
#   como "come-cotas" ou "D+1".
# - **por sentido** (densa, vetorial): transforma pergunta e unidades em vetores de números e acha a unidade de sentido
#   parecido, mesmo com outras palavras ("resgate" e "retirada", "imposto" e "alíquota de IR").
#
# "Híbrida" é juntar as duas listas numa só, pela posição de cada unidade em cada lista. As contas, passo a passo, estão
# no **Estudo 2**.
#
# ## A5. Os dois controles, com casos reais
#
# Depois de recuperar os trechos, o modelo responde **uma vez com temperatura zero** (a resposta "gulosa", a que será
# entregue) e **mais 5 vezes com temperatura 0,7** (as "amostras", que servem só para conferir a gulosa). Aí entram os
# controles:
# - **C1, consistência entre amostras**: conta quantas das 5 amostras repetem o valor da gulosa. A fração é o escore
#   *s*; com τ = 0,4, pelo menos 2 das 5 precisam repetir.
# - **C2, validação estrutural**: três regras, na ordem: **V1** o formato do valor é do tipo pedido (percentual,
#   prazo, valor em reais...)? **V2** o trecho citado (T1, T2...) existe no contexto? **V3** o valor aparece no trecho
#   citado?
#
# A função abaixo mostra o que aconteceu, passo a passo, em três perguntas reais do teste.

# %%
def explicar_decisao(pid):
    """Mostra o que os dois controles fizeram com a resposta de uma pergunta do TCC."""
    q = PERG[pid]
    gulosa = q["chamadas"][0]                                   # a 1ª chamada é a gulosa (temperatura 0)
    amostras = [c["resposta"] for c in q["chamadas"][1:6]]      # as 5 seguintes são as amostras (temperatura 0,7)
    c, v = q["consistencia"], q["validacao"]
    print(f"{pid}: {q['pergunta']}")
    print(f"  gabarito: {q['gabarito'] or '(sem resposta na base: o certo é abster-se)'}")
    print(f"  resposta gulosa: {gulosa['resposta']!r}, citando {gulosa['citacao']}")
    print(f"  amostras: {amostras}")
    print(f"  C1: s = {c['s']:.1f} -> {'passa' if c['s'] >= TAU else 'BARRA'} (precisa s >= {TAU})")
    print(f"  C2: V1 formato = {v['V1']}, V2 citação existe = {v['V2']}, V3 valor no trecho citado = {v['V3']}")
    print(f"      valores achados no trecho citado ({v['citado']['id']}): {v['valores_no_citado']}")
    entregou = q["decisao"]["entrega"]["A3"]                    # A3 = o artefato, com os dois controles
    certa = q["decisao"]["valor_julgado_gulosa"] == q["gabarito_valor"]
    print(f"  decisão: {'ENTREGA a resposta' if entregou else 'responde que não encontrou'}; a gulosa estava certa? {certa}\n")


for pid in ("p076", "p104", "p074"):
    explicar_decisao(pid)

# %% [markdown]
# **Lendo os três casos:**
# - **p076** — os controles **salvaram**. A gulosa "9h30" passou no C1 (4 das 5 amostras repetiram), mas falhou na V3:
#   o trecho citado (T2) só tem 0h e 18h. O sistema respondeu que não encontrou, em vez de entregar um horário errado
#   (o certo era 18h).
# - **p104** — os controles **não salvaram**. As 5 amostras repetiram "17,5%" (s = 1) e 17,5% está no trecho citado
#   (V3 ok), mas para 200 dias a alíquota é 20%. É o **erro sistemático** do item A12.
# - **p074** — o único caso do teste barrado **só pelo C1**: as amostras disseram "2" sem a unidade (fora do formato),
#   então nenhuma repetiu o valor "2 dias úteis" da gulosa e s = 0. A gulosa também estava errada (o certo era 4 dias
#   úteis).
#
# ## A6. "...caso contrário, a base se abstém": a base é o modelo?
#
# Não: quem se abstém é o **sistema** (o artefato inteiro), e há dois caminhos até a abstenção:
# 1. o **próprio modelo** diz que os trechos não têm a resposta (campo `status` = `NAO_CONSTA`);
# 2. o modelo responde, mas os **controles barram** a resposta.
#
# Nos dois, o usuário recebe "não encontrei". Por isso o Resumo agora diz "o sistema responde que não a encontrou".

# %%
modelo_absteve = sum(not q["decisao"]["entrega"]["G0"] for q in TESTE)   # G0 entrega tudo o que o modelo respondeu
barradas = [q for q in TESTE if q["decisao"]["entrega"]["G0"] and not q["decisao"]["entrega"]["A3"]]
print("perguntas no teste:", len(TESTE))
print("1) o próprio modelo se absteve (NAO_CONSTA):", modelo_absteve)
print("2) o modelo respondeu e os controles barraram:", len(barradas))
print("   das barradas, erradas:", sum(not q["decisao"]["acerto"]["G0"] for q in barradas),
      "| certas:", sum(q["decisao"]["acerto"]["G0"] for q in barradas))
assert sum(not q["decisao"]["acerto"]["G0"] for q in barradas) == 9 and len(barradas) == 13   # conferência: Seção 4.2

# %% [markdown]
# ## A7. "...os controles reduziram o risco de 0,45 para 0,38": quais controles?
#
# Os **dois juntos**: a configuração A3 (C1 + C2) comparada com G0 (a base sem controle nenhum, o uso comum de um RAG).
# **Risco** é a fração das respostas **entregues** que estão erradas: de cada 100 respostas que o assessor recebe,
# quantas estão erradas.

# %%
def risco(config):
    """Risco = respostas entregues erradas / respostas entregues."""
    entregues = [q for q in TESTE if q["decisao"]["entrega"][config]]
    erradas = [q for q in entregues if not q["decisao"]["acerto"][config]]
    return len(erradas), len(entregues), len(erradas) / len(entregues)


for cfg, nome in (("G0", "sem controle"), ("A3", "com os dois controles")):
    e, n, r = risco(cfg)
    print(f"{cfg} ({nome:21}): {e:2d} erradas / {n} entregues = risco {r:.3f}")
assert risco("G0")[:2] == (24, 53) and risco("A3")[:2] == (15, 40)             # conferência: Seção 4.2

# %% [markdown]
# ## A8. O que é o IC ("IC 95% da diferença: 0,00 a 0,16")
#
# **IC** é o **intervalo de confiança**. A redução do risco (0,453 − 0,375 = 0,078) foi medida em 74 perguntas; com
# outras 74 perguntas do mesmo tipo, o número sairia um pouco diferente. O IC de 95% é a faixa de valores plausíveis para
# a redução "verdadeira": aqui, de cerca de 0 a 16 pontos. Como a faixa fica (por pouco) acima de zero, é improvável que
# a redução seja só sorte; como chega perto de zero, ela é **modesta**. O cálculo (*bootstrap*) e a interpretação exata
# estão no **Estudo 5, Parte C**.
#
# ## A9. O que é revocação ("ao custo de 7 pontos de revocação")
#
# **Revocação** (*recall*) responde: das perguntas que **têm** resposta na base (estrato A, 54 no teste), em quantas o
# sistema entregou a resposta certa? É o outro lado do risco: abster-se sempre zera o risco, mas também zera a
# revocação. "7 pontos" são **pontos percentuais**: 53,7% − 46,3% = 7,4 pontos (e não 7,4% a menos).

# %%
respondiveis = [q for q in TESTE if q["estrato"] == "A"]           # perguntas cuja resposta está na base
for cfg in ("G0", "A3"):
    acertos = sum(q["decisao"]["acerto"][cfg] for q in respondiveis)
    print(f"{cfg}: {acertos} acertos entregues / {len(respondiveis)} respondíveis = revocação {acertos / len(respondiveis):.3f}")
    assert acertos == {"G0": 29, "A3": 25}[cfg] and len(respondiveis) == 54  # conferência: Tabela 1

# %% [markdown]
# ## A10. "...a consistência não separou acertos de erros melhor que o acaso (*G* = 0,05)"
#
# Se o escore *s* servisse para detectar erro, as respostas erradas teriam *s* menor que as certas. Não tiveram: entre
# as respostas que passaram na validação, *s* = 1 aconteceu em 72% das certas e em 69% das erradas, quase igual.
#
# O ***G*** (ganho normalizado) resume isso numa escala: **0** = o escore ordena as respostas como um sorteio; **1** = o
# escore põe todas as certas antes de todas as erradas (ideal); **negativo** = pior que o sorteio. *G* = 0,05 é
# praticamente o sorteio. A conta completa (AURC, curva de risco e cobertura) está no **Estudo 5, Parte B**.

# %%
validadas = [q for q in TESTE if q["decisao"]["entrega"]["G1"]]   # passaram na validação (C2)
certas = [q for q in validadas if q["decisao"]["acerto"]["G1"]]
erradas = [q for q in validadas if not q["decisao"]["acerto"]["G1"]]


def fracao_s1(grupo):
    """Fração do grupo em que as 5 amostras repetiram a gulosa (s = 1)."""
    return sum(q["consistencia"]["s"] == 1.0 for q in grupo) / len(grupo)


print(f"respostas validadas: {len(validadas)} ({len(certas)} certas, {len(erradas)} erradas)")
print(f"s = 1 entre as certas : {fracao_s1(certas):.0%}")
print(f"s = 1 entre as erradas: {fracao_s1(erradas):.0%}")
print(f"G oficial: {LIN['resumo']['teste']['oficial']['H2_consistencia']['G']:.3f}")

# %% [markdown]
# ## A11. "...pois a maioria dos erros, induzidos pelo contexto recuperado, repetiu-se em todas as amostras"
#
# Dos 24 erros de G0, 15 tiveram *s* = 1: o **mesmo valor errado** nas 5 amostras. "Induzidos pelo contexto" quer
# dizer que o valor errado **estava nos trechos entregues ao modelo** (um número de outra regra), e o modelo o escolheu
# todas as vezes. A célula abaixo confere as duas coisas.

# %%
erros_g0 = [q for q in TESTE if q["decisao"]["entrega"]["G0"] and not q["decisao"]["acerto"]["G0"]]
repetidos = [q for q in erros_g0 if q["consistencia"]["s"] == 1.0]
print(f"erros de G0: {len(erros_g0)}; repetidos nas 5 amostras (s = 1): {len(repetidos)}")
no_contexto = 0
for q in repetidos:
    onde = list(q["marcas"]["resposta"])                  # unidades do contexto onde o valor respondido aparece
    no_contexto += bool(onde)
    print(f"  {q['id']} ({q['tipo']:10}) respondeu {q['chamadas'][0]['resposta']!r:18} "
          f"certo: {q['gabarito'] or '(abster-se)'!r:18} valor achado no contexto em: {onde or '-'}")
print(f"com o valor errado presente em algum trecho do contexto: {no_contexto} de {len(repetidos)}")
assert len(erros_g0) == 24 and len(repetidos) == 15                            # conferência: Seção 4.3

# %% [markdown]
# Onde aparece "-", o valor respondido não está em nenhum trecho: nos dois de sim ou não, o modelo inverteu a
# resposta (não há valor para procurar); nos outros dois, o valor respondido não está em trecho nenhum (o p101
# respondeu 40 mil reais, e o certo era 40 milhões), e a V3 barrou.
#
# ## A12. O que é "erro sistemático"
#
# Há dois tipos de erro de medição:
# - **aleatório**: muda a cada repetição (uma balança que oscila: 70,2 kg, 69,8 kg, 70,1 kg...). Repetir e comparar
#   **revela** esse erro: as medidas discordam.
# - **sistemático**: é sempre o mesmo (uma balança que marca sempre 2 kg a mais). Repetir **não revela** nada: as
#   medidas concordam entre si, e todas estão erradas.
#
# A consistência é "repetir e comparar". Ela pega o erro aleatório do modelo (a **confabulação**, que muda entre
# amostras), mas não o sistemático. No TCC, o erro sistemático nasce do contexto: o trecho tem vários números e o modelo
# pega sempre o mesmo número errado. Veja o trecho que o p104 citou:

# %%
trecho = UNID[PERG["p104"]["validacao"]["citado"]["id"]]["conteudo"]   # o trecho que a resposta citou (TD:s15)
for linha in trecho.split("\n")[:5]:
    print(linha)

# %% [markdown]
# A pergunta era sobre **200 dias** (linha ii, 20%), e o modelo pegou a linha iii (17,5%, de 361 a 720 dias), nas 5
# amostras. A V3 confere só se "17,5%" **está** no trecho, e está. Conferir o **papel** do valor seria conferir se a
# linha onde o valor aparece trata da condição perguntada (200 dias cabe em "181 dias até 360 dias"?). É a "ancoragem
# pelo papel do valor" das Considerações Finais. Um protótipo de 10 linhas mostra a ideia:

# %%
padrao = r"([\d,]+)% para aplicações com prazo (?:de até (\d+)|de (\d+) dias até (\d+)|acima de (\d+))"
faixas = []                                                   # (dias mínimos, dias máximos, alíquota)
for m in re.finditer(padrao, trecho):
    aliquota = float(m.group(1).replace(",", "."))            # "17,5" -> 17.5
    if m.group(2):                                            # "de até 180"
        faixas.append((0, int(m.group(2)), aliquota))
    elif m.group(3):                                          # "de 181 dias até 360"
        faixas.append((int(m.group(3)), int(m.group(4)), aliquota))
    else:                                                     # "acima de 721"
        faixas.append((int(m.group(5)) + 1, 10**9, aliquota))
print("faixas lidas do trecho:", faixas)

dias, respondido = 200, 17.5
papel_certo = [a for lo, hi, a in faixas if lo <= dias <= hi]  # alíquota da linha que trata de 200 dias
print(f"para {dias} dias a linha do trecho diz {papel_certo}; a resposta foi {respondido}:",
      "PASSA" if respondido in papel_certo else "BARRA (o valor está no trecho, mas no papel errado)")

# %% [markdown]
# Repare num detalhe de **qualidade de dados** da própria fonte: a página do Tesouro diz "acima de **721** dias", mas a
# lei (Lei 11.033/2004) diz "acima de **720** dias". Pela página, um título com exatamente 721 dias não cabe em nenhuma
# faixa. É o mesmo tipo de defeito da Seção 4.3 (a Receita que se contradiz), e só aparece quando alguém lê a fonte com
# atenção.
#
# ---
# # Parte B — Introdução
#
# ## B1. A organização agora é fictícia
#
# Três trechos mudaram: a Introdução ("A organização fictícia que contextualiza este trabalho..."), a Seção 3.1 ("A
# organização é fictícia, e nenhum dado de empresa é usado.") e o verbete "Assessoria" do glossário. Assim fica claro
# que nenhum dado da empresa entrou no trabalho: o corpus é só de fontes públicas.
#
# ## B2. "...a base interna da Cerebras, que funde buscas lexical e vetorial"
#
# A Cerebras (empresa americana que fabrica chips para IA) publicou como construiu a base de conhecimento interna dela
# (TAI; KIM; GAO, 2026): um assistente que responde a perguntas dos funcionários a partir dos documentos internos e
# recebe mais de 15 mil perguntas por dia. "Funde buscas lexical e vetorial" quer dizer que ela roda as duas buscas do
# item A4 (por palavras e por sentido) e **junta as duas listas de resultados numa só**: é a mesma busca híbrida do TCC.
# O exemplo serve de evidência de que a arquitetura do TCC é a que o setor usa de fato (o código cita a mesma fonte na
# ideia de acrescentar a unidade vizinha da mesma seção ao contexto).
#
# ## B3. Alíquota (agora no glossário)
#
# **Alíquota** é o percentual aplicado sobre a base de cálculo de um imposto. No imposto de renda das aplicações de renda
# fixa e do Tesouro Direto, a base é o **rendimento** (o ganho, não o valor aplicado), e a alíquota cai com o tempo de
# aplicação (tabela regressiva da Lei 11.033/2004). Nos primeiros 30 dias também incide IOF, que fica fora deste exemplo.

# %%
def aliquota_ir(dias):
    """Tabela regressiva do IR sobre o rendimento: quanto mais tempo aplicado, menor a alíquota."""
    if dias <= 180:
        return 0.225          # 22,5% até 180 dias
    if dias <= 360:
        return 0.20           # 20% de 181 a 360 dias
    if dias <= 720:
        return 0.175          # 17,5% de 361 a 720 dias
    return 0.15               # 15% acima de 720 dias


rendimento = 1000.00                                       # R$ 1.000,00 de ganho
for d in (100, 200, 500, 800):
    a = aliquota_ir(d)
    print(f"{d:3d} dias -> alíquota {pct(a):>5} -> IR de {brl(rendimento * a)} sobre {brl(rendimento)} de rendimento")
print("\np104 (200 dias): certo =", pct(aliquota_ir(200)), "| o modelo respondeu 17,5% nas 5 amostras")

# %% [markdown]
# ## B4. "...a resposta alucinada é um defeito de exatidão (WANG; STRONG, 1996)"
#
# Wang e Strong (1996) perguntaram a usuários de dados o que é "dado de qualidade" e organizaram as respostas em
# dimensões. Duas importam aqui:
# - **exatidão** (*accuracy*): o valor registrado é igual ao valor real?
# - **completude** (*completeness*): o valor que deveria estar lá está?
#
# A resposta de um LLM é um dado como outro qualquer. A **resposta errada** é um defeito de exatidão (valor preenchido,
# mas errado); a **abstenção indevida** (não responder quando a base tem a resposta) é um defeito de completude (valor
# faltando). Por isso o TCC chama a mitigação de alucinação de "controle de qualidade de dados".

# %%
verdade = {"CDB, 200 dias": 0.20, "Tesouro, 500 dias": 0.175, "Tesouro, 800 dias": 0.15}
cadastro = {"CDB, 200 dias": 0.175, "Tesouro, 500 dias": 0.175, "Tesouro, 800 dias": None}   # None = faltando
preenchidos = [k for k in verdade if cadastro[k] is not None]
exatos = [k for k in preenchidos if cadastro[k] == verdade[k]]
print(f"exatidão  : {len(exatos)}/{len(preenchidos)} dos valores preenchidos estão certos")
print(f"completude: {len(preenchidos)}/{len(verdade)} dos valores esperados estão preenchidos")

# %% [markdown]
# ## B5. "...que *pipelines* maduros tratam com verificações automatizadas antes da publicação e com a retenção dos registros reprovados"
#
# Um *pipeline* de dados é a sequência de etapas que leva o dado da fonte até quem o usa (um relatório, um sistema, um
# assistente).
# - **Imaturo**: copia da fonte para o destino e confia. Se a fonte mudou de formato, ou se uma etapa perdeu linhas, o
#   erro chega ao usuário sem ninguém perceber.
# - **Maduro**: trata cada lote como suspeito até prova em contrário. Antes de **publicar**, roda verificações
#   automáticas, como testes de software, mas sobre dados (Schelter et al., 2018, chamam de "testes unitários de
#   dados"): "o campo não pode ser vazio", "a alíquota fica entre 0 e 1", "toda citação aponta para um trecho que
#   existe". O registro reprovado não é apagado: vai para a **quarentena**, com o motivo, para alguém ver e corrigir.
#   E uma **reconciliação** confere se o que entrou é igual ao que saiu publicado mais o que ficou retido.
#
# O TCC aplica essa disciplina à resposta do LLM: a resposta é o registro, os controles são as verificações e a
# abstenção é a retenção. O exemplo executável de verificação, quarentena e reconciliação está no **Estudo 4**.
#
# ## B6. "...análogos algorítmicos do monitoramento metacognitivo"
#
# **Metacognição** é "pensar sobre o próprio pensamento" (Flavell, 1979). O **monitoramento metacognitivo** é a parte
# que avalia o próprio conhecimento antes de agir: o aluno que, antes de entregar a prova, se pergunta "tenho certeza
# disso? de onde eu tirei isso?".
#
# Os dois controles fazem uma versão **algorítmica** (feita por regra, por um programa) dessas duas perguntas:
# - "tenho certeza?" -> **consistência**: se eu responder de novo, digo a mesma coisa?
# - "de onde eu tirei?" -> **validação**: consigo apontar o trecho, e o valor está nele?
#
# "**Análogo**" quer dizer que cumprem a **mesma função**, por outro mecanismo: o modelo não "sabe" que está se
# avaliando; é o sistema em volta dele que faz a checagem. A citação de Almeida (2018), seu coorientador, liga o TCC ao
# trabalho dele sobre metacognição no ensino de engenharia.
#
# ---
# # Parte C — Seção 1.1 (objetivos específicos)
#
# ## C1. "a) constituir corpus auditável..."
#
# **Corpus** é o conjunto de documentos usados (as quatro fontes). **Auditável** é: qualquer pessoa consegue conferir
# **exatamente** o que foi usado e o que foi feito com cada arquivo. A peça central é o **SHA-256**, uma "impressão
# digital" do conteúdo: o mesmo conteúdo dá sempre o mesmo código de 64 caracteres, e mudar um único caractere muda o
# código inteiro.

# %%
a = "Exemplo: a garantia é de até R$ 250.000,00 por pessoa."
b = "Exemplo: a garantia é de até R$ 250.000,01 por pessoa."      # um único caractere diferente
print(hashlib.sha256(a.encode("utf-8")).hexdigest())
print(hashlib.sha256(b.encode("utf-8")).hexdigest())
print("\nO manifesto da Bronze registra, para cada fonte, o SHA-256 do arquivo salvo:")
for f in LIN["fontes"]:
    print(f"  {f['fonte']:9} salva em {f['vigencia_conferida_em']}  SHA-256 {f['sha256'][:16]}...  confere hoje: {f['sha256_confere']}")

# %% [markdown]
# ## C2. "...com proveniência registrada, em unidades de conhecimento de esquema único"
#
# **Proveniência** é a origem de cada dado: de que arquivo, de que seção, de que versão ele veio (Buneman; Khanna; Tan,
# 2001). Com ela, qualquer resposta pode ser rastreada até o documento original. **Esquema único** é o item A3: todas
# as unidades têm os mesmos campos, então o resto do *pipeline* trata unidades de PDF e de HTML do mesmo jeito.
#
# Rastreando uma unidade até a fonte:

# %%
u = UNID["TD:s13.1"]
f = next(f for f in LIN["fontes"] if f["fonte"] == u["fonte"])     # a fonte de onde a unidade veio
print(f"unidade {u['id']}  (posição {u['ordem']} na fonte, seção '{u['secao']}')")
print(f"  <- fonte {f['fonte']}: {f['nome']}")
print(f"  <- arquivo {f['arquivo']}  SHA-256 {f['sha256'][:16]}...")
print(f"  <- endereço {f['url']}  (vigência conferida em {f['vigencia_conferida_em']})")

# %% [markdown]
# ## C3. "b) elaborar gabarito de perguntas de resposta curta..."
#
# **Gabarito** é a lista de perguntas com a resposta certa conferida, como o gabarito de uma prova. **Resposta curta** é
# um valor só: um percentual, um valor em reais, um prazo, um horário, um número ou sim/não. Com resposta curta, corrigir
# é **comparar valores normalizados** ("17,5%" = "17.5 %"), sem precisar de outro LLM como juiz. O **estrato C** são
# as perguntas cuja resposta **não** está na base: nelas, o certo é abster-se.

# %%
q = PERG["p076"]
for campo in ("id", "estrato", "tipo", "pergunta", "gabarito", "gabarito_valor", "evidencias", "conjunto"):
    print(f"{campo:15} {q[campo]}")
contagem = {}
for q in LIN["perguntas"]:
    chave = (q["estrato"], q["tipo"])
    contagem[chave] = contagem.get(chave, 0) + 1
print("\nperguntas do gabarito por estrato e tipo:")
for (estrato, tipo), n in sorted(contagem.items()):
    print(f"  estrato {estrato}  {tipo:10} {n:3d}")

# %% [markdown]
# ## C4. "d) avaliar risco, revocação e poder discriminativo da consistência contra configurações que isolam cada controle, com limiar calibrado em subconjunto disjunto do de teste"
#
# A frase tem quatro partes:
#
# 1. **"avaliar risco, revocação"** — as duas métricas dos itens A7 e A9 (fórmulas no Estudo 5, Parte A).
# 2. **"poder discriminativo da consistência"** — o quanto o escore *s* separa respostas certas de erradas: o *G* do
#    item A10 (Estudo 5, Parte B).
# 3. **"contra configurações que isolam cada controle"** — como num experimento com grupo de controle, liga-se um
#    controle de cada vez, para saber de qual veio o efeito (tabela abaixo). Todas saem do **mesmo registro de
#    respostas**: a diferença entre elas só pode vir dos controles.
# 4. **"com limiar calibrado em subconjunto disjunto do de teste"** — o τ foi escolhido nas 32 perguntas da
#    **validação** e usado, congelado, nas 74 do **teste**. **Disjunto** = sem nenhuma pergunta em comum. Calibrar no
#    próprio teste seria como estudar pela prova que vai ser corrigida: o resultado sairia otimista. A escolha de τ, com
#    as contas, está no **Estudo 5, Parte D**.
#
# | Configuração | Base | C2 validação | C1 consistência | Serve para |
# |---|---|---|---|---|
# | B0 | não | — | — | medir o modelo sozinho |
# | G0 | sim | não | não | o RAG comum, sem controle |
# | G1 | sim | sim | não | o efeito só da validação |
# | A1 | sim | não | sim | o efeito só da consistência |
# | A3 | sim | sim | sim | o artefato completo |

# %%
val = {q["id"] for q in LIN["perguntas"] if q["conjunto"] == "validacao"}
tes = {q["id"] for q in LIN["perguntas"] if q["conjunto"] == "teste"}
print(len(val), "perguntas na validação,", len(tes), "no teste; em comum:", len(val & tes), "(0 = disjuntos)")
assert (len(val), len(tes), len(val & tes)) == (32, 74, 0)                     # conferência: Seção 3.1
