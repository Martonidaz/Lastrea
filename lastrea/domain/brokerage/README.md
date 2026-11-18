# lastrea/domain/brokerage: o que é do domínio

A Lastrea é uma plataforma que não depende do domínio (TCC 18, seção 3.2). Esta pasta reúne o que é da corretora
(fictícia), o domínio em que ela foi instanciada e avaliada:

| Arquivo ou pasta | O que é | Quem lê |
|---|---|---|
| `data_policy.json` | a política de dados como dado: o dono, o recorte e a vigência de cada fonte, a retenção do registro (180 dias) e os limites dos alertas | `lastrea/governance`, `lastrea/observability`, o painel |
| `selic/` | a meta Selic (série 432 do Banco Central) numa tabela Delta, respondida por SQL, sem o LLM (R2) | você: `python lastrea/domain/brokerage/selic/selic.py atualizar` |

**O que mais é do domínio, e fica no estudo 1 congelado** (`lastrea/frozen_experiment/`, que não muda um byte): as quatro
fontes (`dados/landing/`), os conectores de cada formato (`base.py`: perguntas numeradas, artigos e páginas HTML), os
tipos de valor que a V1 confere e o gabarito de 106 perguntas (`dados/laboratorio/`).

**Para instanciar a Lastrea em outro domínio**, troca-se só isto (os pontos de extensão, TCC 18, seção 3.2): as
fontes e um conector por formato, a política de dados, os tipos de valor da V1 e um gabarito novo. As camadas, os
portões de dados, a V2, a V3, a consistência, a linhagem, a observabilidade, a governança e o painel não mudam.
