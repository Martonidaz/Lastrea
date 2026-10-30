# 16 — O roteiro da demonstração (a Lastrea em uso, ~5 min)

**Data:** 23/10/2026 · **Para:** a defesa, no slide da demonstração ("A Lastrea em uso"; os slides ainda serão feitos) ou nas perguntas da banca.
Cada passo diz o que fazer, o que vai aparecer e o que falar. As respostas abaixo foram conferidas em 23/10 no modo
reprodução, que dá **sempre** o mesmo resultado; com o Ollama ao vivo, o texto pode mudar (doc 12, nota 1).

## Antes de entrar na sala (15 min antes)

```powershell
cd C:\Users\zakin\OneDrive\Documentos\GitHub\Lastrea
C:\venvs\tcc\Scripts\Activate.ps1
python testes\verificar.py                           # tem de terminar em "tudo ok"
python executar\1_preparar\preparar.py               # 1. bibliotecas e chaves
python executar\3_api\subir_api.py --reproducao      # 3. a API, sem depender do Ollama (terminal 2; fica aberto)
python executar\4_chat\subir_chat.py                 # 4. o chat (terminal 3; fica aberto)
python executar\5_abrir\abrir_navegador.py           # 5. o chat e o painel no navegador
```

- **Por que `--reproducao`:** as respostas saem na hora (o artefato leva ~2 min na CPU) e são exatamente as que o
  experimento mediu. **Limite:** só as 106 perguntas do gabarito, escritas como estão; uma pergunta da banca fora delas
  recebe um aviso. Se a banca quiser uma pergunta nova, diga que ao vivo ela leva ~2 min e, se der tempo, feche a API (Ctrl+C) e
  suba-a ao vivo: o passo 2 (o Ollama) e o passo 3 sem `--reproducao`.
- Entre no chat (`http://127.0.0.1:3000`) com a sua conta e deixe uma conversa nova aberta. Deixe o painel
  (`http://127.0.0.1:8000/admin`) aberto em outra aba, na Visão geral.
- Copie as quatro perguntas abaixo num bloco de notas, para colar sem erro de digitação.

| Id | A pergunta (cole exatamente assim) | Gabarito |
|---|---|---|
| p016 | Qual a taxa de custódia anual cobrada pela B3 no Tesouro Direto? | 0,20% |
| p076 | Aplicação feita às 10h de um dia útil: a partir de que horas do dia útil seguinte ela aparece no extrato? | 18h |
| p074 | Quantos dias úteis antes do pagamento de juros semestrais o título sai da lista de títulos disponíveis para compra? | 4 dias úteis |
| p104 | Qual a alíquota de IR sobre um título do Tesouro Direto resgatado com 200 dias de aplicação? | 20% |

## O roteiro

| # | Faça | Vai aparecer | Fale |
|---|---|---|---|
| 1 | Mostre a tela vazia do chat | o aviso do escopo e quatro perguntas de exemplo: os casos desta demonstração (p016, p074, p076 e p007) | "Quem usa sabe do que a base trata antes de perguntar." |
| 2 | Clique na sugestão "Taxa de custódia da B3 no Tesouro Direto" (é a p016), na variante **Base com controles** | **0,20%**, a fonte (B3) com o link, a frase citada e a linha "Conferido antes de entregar" | "Toda resposta entregue tem lastro: o valor, de onde veio e a frase. Dá para conferir com um clique." |
| 3 | Selecione **duas** variantes no seletor (Base sem controle e Base com controles) e clique na sugestão "Extrato do Tesouro" (a **p076**) | sem controle: **9h30** (errado; o certo é 18h). Com controles: **Não encontrei**, porque o valor não aparece no trecho citado, e o trecho mais próximo | "É a alucinação do TCC: a resposta parece certa e está errada. A validação (V3) barrou; o usuário não vê o valor, vê o porquê e onde conferir." |
| 4 | Ainda com as duas, clique na sugestão "Juros semestrais" (a **p074**) | sem controle: **2 dias úteis** (errado; são 4). Com controles: **Não encontrei**, pela consistência | "Esta passou na validação: o valor está no trecho. Quem barrou foi a consistência, mas por formato, e não por acaso: as 5 amostras escreveram só '2', sem 'dias úteis', e a comparação tratou como outro valor. O modelo repetiu o mesmo erro; a consistência não enxerga erro sistemático (4.3)." |
| 5 | Troque para Base com controles e **Base com controles e papel do valor (experimental)** e cole a **p104** | com controles: **17,5%** (errado; o certo é 20%). Com o papel: **Não encontrei** (regra R2, faixa de prazo) | "Este é o limite do TCC: o valor está no trecho e o modelo o repete. Não é aleatório; é sistemático, e a consistência não pega. O próximo passo é conferir o papel do valor na frase; está aqui como variante experimental, fora do protocolo." |
| 6 | Na resposta errada da p104 (a de 17,5%), clique em 👎 | o chat registra a avaliação | "Em uso, sem gabarito, o sinal de qualidade é o de quem pergunta." |
| 7 | Vá ao painel, **Visão geral** (atualize a página se precisar) | os alertas no alto, as consultas que acabou de fazer e, em "O que os usuários acharam", o 👎 com o link para a consulta | "O administrador vê o que pede atenção, e o 👎 leva à consulta." |
| 8 | Clique em "#… no fluxo" ao lado do 👎 | a consulta da p104 passo a passo: a busca, os trechos, a gulosa, cada controle e o texto que o usuário leu | "Um 👎 conferido na fonte vira pergunta do próximo gabarito. É assim que se mede a melhoria." |
| 9 | Parte **5. Governança** | a ficha das fontes (dono, vigência), "9 de 9 passaram", a trilha de auditoria | "As regras de dados estão num arquivo; as verificações rodam sobre os arquivos servidos; e os dados das pessoas têm prazo e podem ser exportados ou apagados." |

**Se o tempo for curto:** os passos 2, 3 e 7 (2 min).

## Se algo der errado

| O quê | O que fazer |
|---|---|
| O chat não abre | Mostre só o painel: com a API aberta (passo 3), rode o passo 5, que abre só o painel quando o chat não está no ar. Na parte 2 (Fluxo), "Acompanhar uma consulta" mostra o mesmo caminho; na parte 8 (Passo a passo), qualquer uma das 106 perguntas, como o experimento a respondeu. |
| A pergunta dá "fora da gravação" | Foi escrita diferente: cole de novo, do bloco de notas. |
| O painel pede a senha | A da conta de administrador do chat; sem o chat, a chave da API (`OPENAI_API_KEY` de `sistema\chat\.env`). |
| Nada funciona | O slide da demonstração e o fluxograma publicado contam a mesma história; as telas estão em `sistema\chat\telas\`. |

## Depois da defesa

Os 👎 e as consultas da demonstração ficam no registro. Para limpar: painel › Usuários › **Dados** › Apagar as
consultas (da sua conta), ou apague `sistema\dados\consultas.sqlite` com tudo fechado.
