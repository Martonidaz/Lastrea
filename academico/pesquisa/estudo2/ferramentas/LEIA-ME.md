# academico/pesquisa/estudo2/ferramentas: o que cerca a rodada do estudo 2

O estudo 2 mora em `academico/pesquisa/estudo2/` (o protocolo, o gerador e o avaliador congelado). Aqui fica o que **não pode** morar
lá, porque `academico/pesquisa/estudo2/congelamento.json` e `avaliar2.py` não mudam:

| Arquivo | O que é | Quando |
|---|---|---|
| `conferir_janela.py` | a sua conferência das 214 candidatas numa janela (tkinter, Python puro): a pergunta, a resposta proposta, o original inteiro com o valor marcado, a busca nas 4 fontes e um botão por decisão e motivo. Grava no `academico/pesquisa/estudo2/conferencia.jsonl`, no formato do `estudo2.py conferir`. O 2º conferente fica oculto até a sua 1ª decisão de cada candidata. Com `--estudo1`, as 13 divergências do 2º conferente no gabarito do estudo 1 (em `academico/pesquisa/estudo2/conferencia_estudo1.jsonl`); com `--resumo`, só a contagem | **agora**, até 01/11: `python academico\pesquisa\estudo2\ferramentas\conferir_janela.py` |
| `preparar_rodada.py` | a conferência antes da rodada única (configuração efetiva, digests dos modelos iguais aos do estudo 1, nada na memória do Ollama, porta 8000 livre, nada sem commit nos arquivos da rodada) e o registro do ambiente em `academico/pesquisa/estudo2/ambiente_rodada.json` (versão do Ollama, digests, Python, NumPy, commit e o SHA-256 dos 21 arquivos do fecho) | **logo antes** de `python academico\pesquisa\estudo2\avaliar2.py responder` |
| `scripts/_rodar_estudo2*.ps1` | os scripts PowerShell que rodaram a geração no notebook, de 24 a 26/10 (partes 1 a 5), guardados como registro do que foi executado (academico/docs/21, E5) | só leitura; não rode de novo (o `gerar` regravaria as candidatas) |

Testes: `testes/test_conferir_janela.py` (a lógica da janela, sem abri-la: o formato, as recusas e o selo de ponta a
ponta numa pasta temporária), `testes/test_preparar_rodada.py` (com um Ollama falso) e `testes/test_fecho_estudo2.py` (o fecho da rodada e o
`testes/congelamento_fecho_estudo2.json`), os dois no nível 4 do `verificar.py`.
