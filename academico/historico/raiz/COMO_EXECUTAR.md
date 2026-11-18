# Como executar a Lastrea, do zero

Este é o guia único para pôr a Lastrea de pé no Windows: o ambiente Python, o Ollama, o chat, o painel, a senha e os
testes. Cada passo diz **o comando**, **o que ele faz** e **por que é assim**. No fim, os comandos que não se usam
mais e os problemas comuns. Vale para a pasta oficial do repositório, **`C:\Lastrea`**, com o ambiente Python dentro
dela, em `C:\Lastrea\venv` (desde 30/10; antes, a pasta ficava no OneDrive e o ambiente em `C:\venvs\tcc`: a seção 1
diz como mudar).

Resumo, para quem já fez a primeira vez:

```powershell
cd C:\Lastrea
venv\Scripts\Activate.ps1              # o ambiente do TCC: o terminal mostra (lastrea)
git pull                                 # o que o chat do Claude enviou
python operacao\1_preparar\preparar.py           # 1. bibliotecas e chaves
python operacao\2_ollama\conferir_ollama.py       # 2. o Ollama e os dois modelos
python operacao\3_api\subir_api.py                # 3. a API (fica aberta: terminal 2)
python operacao\4_chat\subir_chat.py              # 4. o chat (fica aberto: terminal 3)
python operacao\5_abrir\abrir_navegador.py        # 5. o navegador no chat e no painel
```

Para o chat abrir também em celulares e computadores da mesma rede (sem internet), troque o passo 4 por
`python operacao\4_chat\subir_chat.py --rede` (seção 4.1).

## 0. O que precisa estar instalado

| Programa | Para quê | Onde |
|---|---|---|
| Python 3.13 | o ambiente do TCC (o experimento, o sistema, os testes, os cadernos) | python.org; na instalação, marque "Add python.exe to PATH" e o "py launcher" |
| Git | puxar e enviar o repositório | git-scm.com |
| Ollama | rodar os modelos neste computador: o que responde (qwen2.5:3b) e o dos embeddings (bge-m3); no estudo 2, mais dois (llama3.1:8b e gemma2:9b, seção 3) | ollama.com/download |
| uns 12 GB livres | os dois modelos da Lastrea (~3 GB), o ambiente do chat (~4 GB) e o do TCC (~1 GB); mais ~10 GB se quiser os dois do estudo 2 | — |

Opcionais: o VS Code com as extensões Python e Jupyter (os cadernos), o LibreOffice (contar as 25 páginas do texto),
uma distribuição LaTeX com `pdflatex` e o `pdftoppm` (só para refazer as imagens das equações), o Neo4j Desktop (a
linhagem em grafo) e o Docker Desktop (outro jeito de subir o chat).

## 1. O repositório

Na primeira vez, num computador novo: `git clone -b tcc16-objetividade https://github.com/Martonidaz/Lastrea.git C:\Lastrea`
e a seção 2. Depois, sempre:

```powershell
cd C:\Lastrea
git pull
```

**Mudar de pasta (feito em 01/11), o jeito simples.** Se um dia precisar de novo, em outro lugar ou outro computador:

```powershell
git clone -b tcc16-objetividade https://github.com/Martonidaz/Lastrea.git C:\Lastrea
copy <pasta antiga>\sistema\.env C:\Lastrea\sistema\.env
copy <pasta antiga>\sistema\chat\.env C:\Lastrea\sistema\chat\.env
robocopy <pasta antiga>\sistema\dados C:\Lastrea\sistema\dados /E
cd C:\Lastrea
python -m venv --prompt lastrea venv
venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python testes\verificar.py
```

São só três coisas fora do Git: os dois `.env` (a chave da API e o segredo das sessões do chat) e `plataforma\dados`
(o registro de consultas e os logs). Depois: GitHub Desktop, *File › Add local repository › C:\Lastrea*; no app do
Claude, conecte a pasta `C:\Lastrea`.

**Por que sair do OneDrive:** o OneDrive prende arquivos da pasta `.git` enquanto sincroniza (o Git pergunta
`Unlink of file ... failed`), leva para a nuvem o banco de consultas (com e-mails e perguntas) e a chave da API, e
pode corromper um SQLite ou uma tabela Delta sincronizados no meio de uma escrita (doc 21, A11). Na pasta antiga,
pause o OneDrive na rodada do estudo 2 e na defesa.

**Por que `git pull` antes de mexer:** o chat do Claude também envia commits para o GitHub. Puxar antes evita que as
duas cópias andem para lados diferentes. Depois de mudar alguma coisa: `python testes\verificar.py` em "tudo ok",
`git add`, `git commit` e `git push`.

## 2. O ambiente Python (uma vez)

```powershell
cd C:\Lastrea
python -m venv --prompt lastrea venv           # só se ele ainda não existir (Python 3.13: confira com python --version)
venv\Scripts\Activate.ps1                      # o terminal passa a mostrar (lastrea) no começo da linha
python -m pip install --upgrade pip
python -m pip install -r requirements.txt        # tudo: experimento, sistema, cadernos, texto e Neo4j
```

- **Por que o ambiente fica dentro do repositório, em `venv`:** fora do OneDrive, nada o sincroniza; ao lado do
  código, é achado sozinho pelo VS Code; e o `.gitignore` o deixa fora do Git. Ele guarda caminhos absolutos: se a
  pasta `C:\Lastrea` mudar de lugar, apague o `venv` e crie de novo (dois comandos acima).
- **Por que `python -m pip` e não só `pip`:** garante o pip do Python que está ativo (o do ambiente). Um `pip` solto
  pode ser o de outro Python do computador e instalar no lugar errado.
- **Ativar a cada terminal novo:** `cd C:\Lastrea` e `venv\Scripts\Activate.ps1`. Sem o `(lastrea)` no começo da linha, o
  `python` é o do sistema, que não tem as bibliotecas.
- **Se o Windows recusar o `Activate.ps1`** ("a execução de scripts foi desabilitada neste sistema"), rode uma vez:
  `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. Vale só para o seu usuário e continua barrando scripts
  baixados sem assinatura; por isso não use `Unrestricted`, nem para a máquina toda.
- **Se o pip disser `from versions: none`:** ele não está enxergando o PyPI. Um `pip.ini` (de outro trabalho, por
  exemplo) pode apontar para outro índice. `python -m pip config debug` mostra qual vale; para ignorá-lo:
  `python -m pip install --isolated --index-url https://pypi.org/simple -r requirements.txt`.
- **Sem internet:** num computador com internet, `python -m pip download -r requirements.txt -d pacotes`; leve a
  pasta `pacotes` e rode `python -m pip install --no-index --find-links pacotes -r requirements.txt`. A pasta
  `pacotes` fica fora do Git.

## 3. O Ollama e os dois modelos (uma vez)

```powershell
ollama pull qwen2.5:3b       # o modelo que responde (~1,9 GB)
ollama pull bge-m3           # o modelo de embeddings da busca densa (~1,2 GB)
ollama list                  # confere: os dois aparecem
```

- **Por que esses dois e nenhum outro:** são os do experimento congelado. Outro modelo daria outras respostas, e o
  sistema deixaria de ser o que o TCC mediu.
- **Os outros dois modelos, os do estudo 2** (`pesquisa\estudo2\PROTOCOLO.md`). Não respondem na Lastrea; trabalharam
  na preparação das perguntas novas, e de propósito são de famílias diferentes da do qwen (Alibaba), para que quem
  escreve e quem confere as perguntas não "pense" como quem responde:

  | Modelo | Família | Papel no estudo 2 | Tamanho | Precisa agora? |
  |---|---|---|---|---|
  | `llama3.1:8b` | Llama (Meta) | o **gerador**: escreveu as 244 candidatas (`estudo2.py gerar`, 26/10) | ~4,9 GB | não: a geração está feita e não se repete |
  | `gemma2:9b` | Gemma (Google) | o **2º conferente**: respondeu às candidatas lendo o original, sem ver a resposta proposta (`estudo2.py segundo`) | ~5,4 GB | não: as respostas estão gravadas em `pesquisa\estudo2\segundo_*.jsonl` |

  O digest (a impressão digital dos pesos) de cada um está gravado em cada candidata e no cabeçalho do
  `segundo_estudo2.jsonl`; o passo 2 mostra se estão baixados, sem exigir. Só baixe (`ollama pull llama3.1:8b`,
  `ollama pull gemma2:9b`) para refazer ou auditar a preparação.
- **Precisa de `ollama serve`?** Em geral, não. Depois de instalado, o Ollama roda sozinho em segundo plano (o ícone
  da lhama perto do relógio) e atende em `http://127.0.0.1:11434`. Se ele estiver fechado, o passo 2
  (`operacao\2_ollama`) roda o `ollama serve` sozinho, sem janela. **Abrir o Ollama à mão (pelo menu Iniciar)
  antes do passo 2 dá no mesmo:** o passo vê que ele responde e só confere os modelos. Se você rodar `ollama serve` com ele já aberto, aparece
  `bind: Only one usage of each socket address`: quer dizer que ele já estava de pé, e nada quebrou.
- **Só na CPU:** o sistema pede, em cada chamada, que nenhuma camada do modelo vá para a GPU (como no experimento,
  seção 3.3 do TCC). Não há nada a configurar no Ollama.

## 4. Subir a Lastrea, em cinco passos

Cada passo tem a sua pasta em `operacao\`, com um script e um LEIA-ME curto (o mapa dos cinco:
`operacao\LEIA-ME.md`). Rode na raiz do repositório, com o ambiente do TCC ativo, na ordem. Cada passo confere o
anterior e, se faltar algo, diz qual passo resolve; ao terminar, mostra o próximo comando.

```powershell
python operacao\1_preparar\preparar.py           # 1. bibliotecas e chaves (cria os dois .env na 1ª vez)
python operacao\2_ollama\conferir_ollama.py       # 2. o Ollama e os dois modelos (abre o Ollama; pergunta antes de baixar)
python operacao\3_api\subir_api.py                # 3. a API em http://127.0.0.1:8000 — FICA ABERTA (terminal 2)
python operacao\4_chat\subir_chat.py              # 4. o chat em http://127.0.0.1:3000 — FICA ABERTO (terminal 3)
python operacao\5_abrir\abrir_navegador.py        # 5. abre o navegador no chat e no painel do administrador
```

1. **Preparar** confere as bibliotecas e, na primeira vez, cria a chave da API e os dois arquivos de configuração
   (`plataforma\.env` e `plataforma\chat\.env`, fora do Git). Termina na hora.
2. **O Ollama** confere se ele responde (se não, abre o `ollama serve`) e se os dois modelos estão baixados (se
   falta um, pergunta antes de baixar). Termina na hora; o Ollama continua aberto.
3. **A API** sobe e avisa "API no ar" quando o índice carregou. **Este terminal fica aberto.**
4. **O chat** sobe o Open WebUI. **Na primeira vez**, instala-o num ambiente próprio, com o Python 3.12, em
   `%LOCALAPPDATA%\tcc-open-webui` (alguns minutos e alguns GB, uma vez só), e o Open WebUI prepara o banco dele
   (mais um ou dois minutos). Avisa "Chat no ar". **Este terminal fica aberto.**
5. **O navegador** abre o chat e o painel. Termina na hora.

Depois:

- **No chat** (`http://127.0.0.1:3000`): a **primeira conta criada vira a do administrador**. Crie a sua logo. As
  quatro variantes da base aparecem no seletor de modelos (a quarta, a do papel do valor, é experimental, fora do
  protocolo). Na tela vazia, um aviso diz do que a base trata, e há quatro perguntas de exemplo: os casos da
  demonstração.
- **No painel** (`http://127.0.0.1:8000/admin`): na primeira vez depois do passo 3, abre já dentro, por um link que
  vale uma vez, por 10 minutos. Depois, entre com a mesma conta de administrador do chat. O painel mostra o sistema
  agora (os alertas, o que está de pé, o fluxo de cada pergunta, as consultas, os usuários, a governança dos dados
  e a configuração), a base de conhecimento e o experimento do TCC. **Depois de um `git pull` que mudou o painel,
  aperte Ctrl+F5 uma vez**: o navegador guarda o visual antigo e só o troca ao recarregar sem o que guardou.
- **Para fechar:** Ctrl+C no terminal da API e no do chat. O Ollama que o passo 2 abriu fecha com
  `python operacao\2_ollama\conferir_ollama.py --parar`.
- O que a API, o chat e o Ollama escrevem fica em `plataforma\dados\api.log`, `chat.log` e `ollama.log`; uma linha
  JSON por consulta (sem e-mail nem pergunta), em `plataforma\dados\eventos.jsonl`.
- **A governança, no terminal:** `python -m plataforma.governanca verificar` (as 10 verificações de dados) e
  `python -m plataforma.governanca ficha` (a vigência das fontes). O resto (exportar e apagar os dados de uma pessoa,
  a retenção) está no painel, em Governança, e no `plataforma\LEIA-ME.md`, seção 7.

Outros jeitos:

| Para... | Rode | Pule |
|---|---|---|
| sem o Ollama (as 106 perguntas do gabarito, com as respostas gravadas; o plano B da defesa) | 1, `subir_api.py --reproducao`, 4, 5 | o 2 |
| só o painel, para estudar a linhagem e o experimento | 1, `subir_api.py --reproducao`, 5 | o 2 e o 4 |
| o chat também para outros aparelhos da mesma rede, sem internet (seção 4.1) | 1, 2, 3, `subir_chat.py --rede`, 5 | nada |

**Por que o chat tem um ambiente próprio:** o Open WebUI 0.12.3 ainda não roda no Python 3.13 e traz centenas de
dependências com versões fixas, que brigariam com as do TCC. Quem cria esse ambiente é o `uv` (ele vem no
`requirements.txt`): baixa um Python 3.12 só para o chat, sem instalar nada no sistema. As contas e as conversas
ficam em `%LOCALAPPDATA%\tcc-open-webui\dados\webui.db`, fora do OneDrive e fora do Git, porque têm os hashes das
senhas.

### 4.1 O chat na rede local, sem internet

```powershell
python operacao\4_chat\subir_chat.py --rede     # no lugar do passo 4; a API (passo 3) já aberta
```

O chat passa a escutar também no endereço do notebook na rede, e o passo mostra esse endereço (por exemplo,
`Chat no ar em http://127.0.0.1:3000 e em http://192.168.0.10:3000`). Qualquer aparelho no mesmo roteador o abre
pelo navegador. **Não precisa de internet:** um roteador sem internet basta, ou o roteador do celular com os dados
móveis desligados.

**Uma vez só, o que só você pode fazer:**

1. **Liberar a porta 3000 no firewall do Windows, só em rede privada.** Abra o PowerShell **como administrador**
   (menu Iniciar, PowerShell, botão direito, "Executar como administrador") e rode:

   ```powershell
   New-NetFirewallRule -DisplayName "Lastrea chat" -Direction Inbound -Protocol TCP -LocalPort 3000 -Profile Private -Action Allow
   ```

   Para desfazer: `Remove-NetFirewallRule -DisplayName "Lastrea chat"`.
2. **Deixar a rede do Wi-Fi como privada:** Configurações > Rede e Internet > Wi-Fi > a rede > Tipo de perfil de
   rede > Privada. Numa rede marcada como pública, a regra acima não vale, de propósito.
3. **Criar as contas** de quem vai usar: no chat, Painel de administração > Usuários > **+**. Quem se cadastra pelo
   Google ou pela Microsoft chega pendente, até você aprovar.

**Observações:**

- **O que fica só no notebook:** a API e o painel do administrador. Na rede, eles passariam em HTTP, sem
  criptografia, com a sua senha de administrador à vista de quem estiver na mesma rede (`docs\23`, seção 3.3). O
  chat também é HTTP: use o `--rede` só em rede confiável (a sua, ou o roteador do celular).
- **O endereço muda de rede para rede** (e às vezes de um dia para o outro, quando o roteador distribui os
  endereços de novo): leia sempre o que o passo mostra ao subir. Para conferir à mão: `ipconfig`, linha
  "Endereço IPv4" do Wi-Fi.
- **Na rede da faculdade, teste antes:** muitas redes isolam os aparelhos uns dos outros (cada um vê a internet,
  mas não os vizinhos). O plano B é o roteador do celular.
- **Sem o `--rede`** (o passo 4 como sempre), o chat volta a escutar só no notebook; a regra do firewall pode ficar,
  porque sem o chat na rede não há nada escutando na porta.


### 4.2 O chat e o painel pela internet, para o orientador e os colegas

Sem hospedar nada e sem custo: um túnel gratuito da Cloudflare dá um endereço `https://...trycloudflare.com` para o
chat e outro para o painel **só de leitura**. Quem recebe só abre o link. Uma vez: `winget install --id
Cloudflare.cloudflared`. Depois, com a API (passo 3) aberta:

```powershell
python operacao\4_chat\subir_chat.py --publico                  # no lugar do passo 4: mostra o link do chat
python operacao\6_compartilhar\compartilhar_painel.py            # noutro terminal: o link do painel só de leitura
```

As contas criadas pelo link do chat ficam pendentes até você aprovar. O painel público não muda nada e não mostra
e-mails. Os links valem enquanto os terminais estiverem abertos e mudam a cada vez. **Nunca durante a rodada do
estudo 2.** O porquê de cada trava está em `operacao\6_compartilhar\LEIA-ME.md`.

## 5. Esqueci a senha do chat

| Quem esqueceu | Como |
|---|---|
| um usuário comum | no painel da Lastrea › Usuários › **Senha provisória**; ou no painel do chat › Usuários › editar a conta › Senha |
| o administrador (os dois painéis ficam trancados) | `python -m plataforma.governanca.acesso.senha`, num terminal, na raiz do repositório |

O comando lista as contas, pergunta qual e pede a senha nova duas vezes, sem mostrá-la. Ele copia o banco do chat
antes, grava o hash bcrypt da senha nova e derruba as sessões abertas daquela conta. Funciona com o chat aberto ou
fechado. Detalhes, inclusive com o Docker: `plataforma\chat\LEIA-ME.md`, seção 5.

## 6. Conferir que tudo está de pé

```powershell
python testes\verificar.py       # 3 a 5 minutos, sem o Ollama: tem de terminar em "tudo ok"
```

Ele roda, em ordem: o congelamento (a pasta `experimento` igual à da tag `protocolo-congelado`), o artefato com
dublês, os dados reais, as contas de cada caderno de estudo, o sistema (a equivalência com o experimento, a API e o
painel), o controle do papel do valor, o estudo 2 (os filtros, o avaliador congelado, o fecho da rodada, a
conferência antes da rodada e a janela de conferência), o lakehouse, a recaptura, a Selic, o "esqueci a senha", os
cinco passos de `operacao\`, o texto do TCC e, se o Playwright estiver instalado, o painel num navegador. O que cada
um confere: `testes\LEIA-ME.md`. Quase metade do tempo é o PDF da Receita, lido nos testes da recaptura.

## 7. Estudar

- **Os cadernos** (`pesquisa\contas\*.ipynb`): abra no VS Code, escolha o ambiente `C:\Lastrea\venv` como *kernel* (canto de
  cima, à direita) e clique em *Run All*. Sem o VS Code: `python testes\rodar_caderno.py pesquisa\contas\05_metricas.ipynb`.
- **As equações, para lápis e papel:** `pesquisa\contas\EQUACOES.md`, com exemplos resolvidos e exercícios.
- **O caminho de cada pergunta:** o painel (parte "Passo a passo") ou, no terminal,
  `python plataforma\linhagem\explorar.py pergunta p076`.

## 8. O texto do TCC

```powershell
cd texto\fonte
python build.py                  # conteudo.txt -> build\TCC_17_artigo.docx e a cópia texto\TCC_17.docx
python medir.py                  # o PDF pelo LibreOffice e quanto cada página ocupa (limite: 25, sem o glossário)
python conferir_citacoes.py      # toda citação tem referência, e toda referência é citada
python build.py --glossario       # o documento de entrega: texto\TCC_17_com_glossario.docx
python medir.py --glossario      # e o PDF dele
cd ..\..
```

Edite só o `texto\fonte\conteudo.txt` (a marcação está na primeira linha dele) e gere de novo. **Nunca edite o .docx
à mão**: a próxima geração apaga a mudança. Para entregar, exporte o PDF do `TCC_17_com_glossario.docx` pelo Word e
confira as 25 páginas (o glossário vem depois e não conta). O passo a passo completo está em `texto\LEIA-ME.md`.

## 9. Ferramentas opcionais

O explorador e a conferência do gabarito no terminal, a linhagem no Neo4j e a medição da GPU:
`operacao\ferramentas\LEIA-ME.md`.

**O lakehouse local (L1)**, as camadas como tabelas Delta com SQL pelo DuckDB (`plataforma\camadas\lakehouse\LEIA-ME.md`):

```powershell
python plataforma\camadas\lakehouse\lakehouse.py exportar     # as 10 tabelas; cada execução é uma versão nova
python plataforma\camadas\lakehouse\lakehouse.py conferir     # as 8 restrições de qualidade em SQL, todas vazias
```

**O estudo 2** (`pesquisa\estudo2\PROTOCOLO.md`; os comandos com os commits, no `pesquisa\estudo2\LEIA-ME.md`). Ele testa
um controle novo, o **papel do valor** (P), que o estudo 1 deixou como continuidade. A pergunta (H2): com P, a
fração de respostas erradas entre as entregues (o risco) cai? Para isso, um gabarito **novo**, já que o do estudo 1
foi usado para calibrar e testar. A geração, as paráfrases e o 2º conferente foram feitos até 26/10 (214
candidatas, já no Git). O que falta, passo a passo:

**1. A conferência das 214 candidatas** (só você; retoma de onde parou):

```powershell
python pesquisa\estudo2\ferramentas\conferir_janela.py
```

- *O que faz:* mostra cada pergunta que o `llama3.1:8b` propôs, com a resposta proposta, o documento original
  inteiro (o valor marcado em amarelo) e uma busca nas 4 fontes. Você aprova, corrige ou descarta, e cada decisão é
  gravada na hora em `pesquisa\estudo2\conferencia.jsonl`.
- *Por quê:* um gabarito errado mede errado. Um LLM escreveu as perguntas e pode ter errado a resposta, feito uma
  pergunta ambígua ou uma que a base, na verdade, responde. Só uma pessoa conferindo no **original** (e não no texto
  da base, o que seria circular) garante o gabarito, como no estudo 1. A resposta do 2º conferente (`gemma2:9b`) só
  aparece depois da sua 1ª decisão: assim as duas conferências são independentes, e a concordância entre elas mede a
  confiabilidade do gabarito.

**2. As 13 divergências do estudo 1** (só você; uns 20 a 30 minutos):

```powershell
python pesquisa\estudo2\ferramentas\conferir_janela.py --estudo1
```

- *O que faz:* mostra as 13 perguntas do gabarito do **estudo 1** em que o 2º conferente discordou de você (ele
  concordou em 65 das 78 com resposta na base). Você confere no original quem tinha razão; grava em
  `pesquisa\estudo2\conferencia_estudo1.jsonl`.
- *Por quê:* o gabarito do estudo 1 está congelado e **não muda** (os resultados do TCC já foram medidos com ele).
  A revisão só diz o quanto ele é confiável, para o texto relatar: "um 2º conferente independente concordou em
  65 de 78; nas 13 divergências, o original mostrou que…". É a resposta a "um só conferente", um limite declarado no
  TCC.

**3. O selo**:

```powershell
python pesquisa\estudo2\estudo2.py selar
git add pesquisa\estudo2\perguntas.jsonl pesquisa\estudo2\selo.json ; git commit -m "estudo 2: selo" ; git push
```

- *O que faz:* das candidatas aprovadas (ou corrigidas), sorteia **88 com resposta na base e 32 sem**, com a semente
  2026, numera de `e2-001` em diante, grava em `pesquisa\estudo2\perguntas.jsonl` e grava o SHA-256 desse arquivo em
  `selo.json`. Imprime quantas de cada grupo: tem de dizer 88 e 32.
- *Por quê:* o **sorteio** faz uma amostra justa (sem escolher as "boas"); a semente o torna repetível. O **SHA-256
  no Git antes de qualquer resposta** é o pré-registro: prova, com data, que a lista estava fixa antes de o modelo
  responder, e o `avaliar2.py` se recusa a rodar se o arquivo mudar um único byte. Por que 120 (88 + 32): o protocolo
  calculou, com o *bootstrap* sobre o teste do estudo 1, que 120 perguntas dão 80% de poder (a chance de enxergar o
  efeito, se ele existir) para metade do efeito visto na exploração; a proporção 88/32 é a do estudo 1. Se menos de
  100 forem aprovadas, roda-se com as aprovadas e relata-se o poder real (a regra de parada do protocolo).

**4. A conferência do ambiente** (com o Ollama aberto; a API e o chat fechados):

```powershell
python pesquisa\estudo2\ferramentas\preparar_rodada.py
```

- *O que faz:* confere, sem chamar o modelo para responder: `qwen2.5:3b` e `bge-m3` com os **mesmos digests** do
  estudo 1 (a identidade exata dos pesos), só CPU, nenhum modelo já carregado na memória, a porta 8000 livre, nada
  sem commit nos arquivos da rodada e o fecho de `plataforma\` intacto. Se tudo bater, diz "Tudo conferido" e grava
  `pesquisa\estudo2\ambiente_rodada.json` (versões do Ollama, do Python e do NumPy, os digests, o SHA-256 do fecho).
- *Por quê:* a rodada é **única** (não se repete para "dar melhor"), então ela tem de acontecer nas condições que o
  protocolo fixou, e isso tem de ficar registrado. Um modelo trocado por um `ollama pull`, a GPU ligada ou outro
  programa chamando o Ollama no meio mudariam as respostas (a ordem das chamadas faz parte do experimento, seção 3.3
  do TCC).

**5. A rodada única** (1 a 2 h, só CPU; não use o computador pesado nem rode a Lastrea enquanto isso):

```powershell
python pesquisa\estudo2\avaliar2.py responder
git add pesquisa\estudo2\ambiente_rodada.json pesquisa\estudo2\respostas.jsonl ; git commit -m "estudo 2: a rodada" ; git push
```

- *O que faz:* para cada uma das 120 perguntas seladas, faz a busca híbrida, monta o contexto e pede ao modelo **a
  resposta gulosa** (temperatura 0, semente 2026): uma chamada por pergunta, gravada em `respostas.jsonl` assim que
  sai. Se cair, rodar de novo retoma de onde parou, e a retomada fica marcada.
- *Por quê:* as três configurações comparadas (RAG, RAG+V e RAG+V+P) julgam **a mesma** resposta gulosa: só os
  controles mudam. Assim, qualquer diferença entre elas vem do controle, e não do acaso de outra resposta. É também
  por isso que basta uma chamada por pergunta (no estudo 1 eram sete, por causa das amostras da consistência).

**6. A avaliação**:

```powershell
python pesquisa\estudo2\avaliar2.py avaliar
git add pesquisa\estudo2\resultados.json pesquisa\estudo2\linhas.jsonl ; git commit -m "estudo 2: avaliação" ; git push
```

- *O que faz:* julga cada resposta contra o gabarito selado com o **mesmo juiz** do estudo 1 (`pesquisa\estudo1\avaliar.py`),
  aplica os controles de cada configuração (RAG: nenhum; RAG+V: V1 a V3; RAG+V+P: V1 a V3 e R1 a R3) e calcula risco
  e revocação com intervalos de confiança por *bootstrap* (B = 10.000). Testa a H2: o risco de RAG+V+P é menor que o
  de RAG+V? Grava `resultados.json` e uma linha por pergunta em `linhas.jsonl`.
- *Por quê:* o mesmo juiz e a mesma estatística do estudo 1 tornam os dois estudos comparáveis, e o teste foi
  decidido antes (no protocolo), e não depois de ver os números. Se a H2 não for rejeitada, o resultado entra no
  texto do mesmo jeito: um controle que não funciona também é um achado.

Na conferência, use sempre os mesmos motivos curtos (eles viram a contagem de descartes no texto). Na janela, cada
um é um botão (as teclas entre colchetes); no terminal (`python pesquisa\estudo2\estudo2.py conferir`, que grava no mesmo
arquivo), são as letras abaixo:

| Tecla | Quando | Motivo |
|---|---|---|
| `a` | a pergunta é clara, se entende sem o trecho, e a resposta proposta está no original e responde exatamente ao que foi perguntado | — |
| `c` | a pergunta é boa, mas a resposta está errada e a certa está no original (digite no mesmo formato: `0,10%`, `20 anos`, `R$ 1.000,00`, `5h`, `sim`) | `resposta errada` |
| `d` | duas leituras possíveis, com respostas diferentes | `ambígua` |
| `d` | não se entende sem o trecho ("Quantos meses consecutivos?") | `não se sustenta sozinha` |
| `d` | a resposta não está no original | `resposta fora do original` |
| `d` | não pede um valor curto ("Quais são as taxas…?", "Como funciona…?") | `não pede valor curto` |
| `d` | (sem resposta na base) a resposta está, sim, numa das quatro fontes | `a base responde` |

Confira todas, e não só até bater a meta: a fila segue a ordem das fontes, e parar no meio favoreceria umas sobre as
outras; o sorteio do selo é que garante a amostra justa.

**R1, a recaptura diária das fontes**, e **R2, a Selic sem LLM** (`plataforma\camadas\recaptura\LEIA-ME.md` e
`dominio\corretora\selic\LEIA-ME.md`):

```powershell
python plataforma\camadas\recaptura\recapturar.py      # baixa as 4 fontes, compara o SHA-256, quarentena do que mudou
python dominio\corretora\selic\selic.py atualizar      # a meta Selic (SGS 432) na tabela Delta fonte_selic
python dominio\corretora\selic\selic.py consultar      # a resposta, com a citação da série e da data
powershell -ExecutionPolicy Bypass -File plataforma\camadas\recaptura\agendar.ps1   # agendar todo dia (decisão sua)
```

O que os dois acumulam fica em `plataforma\camadas\lakehouse\historico\` e em `plataforma\camadas\recaptura\capturas\`: fora do
Git e **sem como regenerar** (o site de ontem já mudou). Não apague essas pastas; como saíram do OneDrive, faça uma cópia de segurança de vez em quando (um pendrive ou uma pasta na nuvem).

## 10. O que não usar, e por quê

| Não use | Por quê | Use |
|---|---|---|
| `pip install open-webui` no ambiente do TCC | o Open WebUI não roda no Python 3.13 e quebraria as versões do TCC | o passo 4 (`operacao\4_chat`), que cria o ambiente do chat |
| `uv venv ...` e `uv pip install open-webui` à mão | o passo 4 faz isso no lugar e na versão certos (0.12.3, em `plataforma\chat\open_webui.py`); feito à mão, pode ir para outro lugar ou outra versão | o passo 4 |
| `ollama run qwen2.5:3b` | abre um chat no terminal, com as opções padrão do Ollama (inclusive a GPU), que não são as do sistema; não serve para nada aqui | nada: o sistema chama o modelo sozinho |
| `ollama serve` com o Ollama já aberto | dá erro de porta ocupada (inofensivo, mas confunde) | nada, ou `ollama list` para ver se ele responde |
| `python base.py responder` (na pasta experimento) | refaria o experimento e acrescentaria respostas novas à bronze: o protocolo está congelado | a Lastrea (`operacao\`) para perguntar; os resultados do TCC já estão gravados |
| editar o `.docx` ou o `.pdf` do TCC | a próxima geração apaga a mudança | `texto\fonte\conteudo.txt` e `python build.py` |
| `git push --tags` no repositório Faculdade | a tag `protocolo-congelado` mora só no disco: o GitHub recusa o histórico dela | nada; ela já está conferida no Lastrea (`testes\congelamento.json`) |
| `Set-ExecutionPolicy Unrestricted` | libera qualquer script, inclusive baixado e sem assinatura | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| o repositório ou o ambiente dentro do OneDrive | milhares de arquivos sincronizando, `.git` preso, dados pessoais na nuvem | `C:\Lastrea` e `C:\Lastrea\venv` (seção 1) |

**Os comandos antigos**, para quem tiver anotações:

| Antes | Agora |
|---|---|
| `python -m plataforma.servico` | o passo 3: `python operacao\3_api\subir_api.py` |
| `python -m plataforma.autenticacao` | o passo 1: `python operacao\1_preparar\preparar.py` (para trocar a chave: `python -m plataforma.governanca.acesso`) |
| `powershell -ExecutionPolicy Bypass -File .\iniciar_webui.ps1` | o passo 4: `python operacao\4_chat\subir_chat.py` |
| `python -m plataforma.iniciar` (o comando único, até 28/10) | os cinco passos de `operacao\` (seção 4) |
| `python -m plataforma.chat.iniciar_chat` | o passo 4 |
| `python verificar.py` | `python testes\verificar.py` |
| `cd extras` e `python explorar.py ...` | `python plataforma\linhagem\explorar.py ...` |
| `cd codigo-base` e `python test_base.py` | `python pesquisa\estudo1\test_base.py` |
| `cd tcc14-fonte` e `python build.py` | `cd texto\fonte` e `python build.py` |
| as anotações de `docs\Comandos` | os passos 2 (ativar o ambiente) e 3 (o Ollama) deste guia |

## 11. Problemas comuns

| O que aparece | Por quê | O que fazer |
|---|---|---|
| `No module named fastapi` (ou numpy, bcrypt...) | o ambiente do TCC não está ativo, ou faltou o passo 2 | `C:\Lastrea\venv\Scripts\Activate.ps1` e `python -m pip install -r requirements.txt` |
| `No module named sistema` | o terminal não está na raiz do repositório | `cd C:\Lastrea` |
| "o Ollama não respondeu" | o Ollama está fechado | o passo 2 (`operacao\2_ollama`) o abre; ou suba a API com `--reproducao` |
| o passo 2 abre várias janelas de cmd, ou o passo 3 fica em "ainda subindo" | a versão anterior a 29/10 dos passos (o Ollama sem console; o `localhost`, que no Windows tenta o IPv6 antes e perde ~2 s por conexão) | `git pull`; o Ollama também pode ser aberto à mão, pelo menu Iniciar, antes do passo 2 |
| "faltam modelos no Ollama" | um dos dois modelos não foi baixado | o passo 2 pergunta e baixa; ou `ollama pull qwen2.5:3b` e `ollama pull bge-m3` |
| "a porta 8000 (ou 3000) já está ocupada" | a API (ou o chat) já está aberta em outro terminal | use a que está aberta, ou feche-a lá (Ctrl+C) e rode o passo de novo |
| o chat não mostra nenhum modelo | a API não está no ar, ou a chave mudou | o passo 3 tem de estar aberto; se a chave foi trocada (`python -m plataforma.governanca.acesso`), feche e abra de novo a API e o chat |
| "A base não conseguiu consultar o modelo" | o Ollama foi fechado depois de a API subir | abra o Ollama de novo |
| a resposta do artefato demora ~2 min | é a CPU: 6 chamadas ao modelo | normal; a variante só com validação leva ~20 s |
| o painel com o visual antigo, depois de um `git pull` | o navegador guardou os arquivos da versão anterior | Ctrl+F5 na página do painel |
| `--rede: este computador não está em nenhuma rede` | o Wi-Fi (ou o cabo) está desligado | conecte o notebook ao roteador (sem internet serve) e rode o passo 4 de novo |
| o celular não abre o endereço do `--rede` | a porta não foi liberada, a rede está como pública, o endereço mudou ou a rede isola os aparelhos | confira os três itens da seção 4.1, o endereço que o passo mostrou e, no celular, se ele está no mesmo Wi-Fi |
| o painel diz "a sessão terminou" | a API foi reiniciada, ou passaram 12 horas | entre de novo, com a conta de administrador do chat |
| o painel diz "muitas tentativas erradas" | 5 senhas erradas em um minuto | espere o tempo que ele mostra; esqueceu a senha: passo 5 |
| `Should I try again? (y/n)` no Git | o OneDrive prendeu um arquivo da `.git` | `n`, pause o OneDrive e repita o comando |
| o `verificar` falha no nível 0 (congelamento) | um arquivo da pasta `experimento` mudou | `git status` mostra qual; `git restore experimento` desfaz |
