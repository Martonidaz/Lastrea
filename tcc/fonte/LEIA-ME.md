# tcc14-fonte: como regenerar o TCC 14

O texto fica em `conteudo.txt` (marcação na 1ª linha do arquivo). O `build.py` monta o .docx sobre o modelo do TCC 11 (`modelo/`), com a mesma formatação.

```powershell
python fig\figura1.py          # Figura 1 (arquitetura) -> fig\fig1.png e fig1.pdf
python fig\figura2.py          # Figura 2 (risco x cobertura do piloto) -> fig\fig2.png e fig2.pdf
python equacoes.py             # equações 1 a 6 (precisa de LaTeX: pdflatex e pdftoppm)
python build.py                # -> build\TCC_14_artigo.docx
python medir.py                # PDF pelo LibreOffice + quanto cada página ocupa (limite: 15)
python conferir_citacoes.py    # toda citação tem referência, e toda referência é citada
python glossario_fonte.py      # glossario.txt: os 75 termos, em ordem alfabética (edite os termos neste .py)
python build.py --glossario    # -> build\TCC_14_com_glossario.docx: o TCC com o GLOSSÁRIO depois das referências
```

O glossário é elemento pós-textual (NBR 14724). Se o orientador disser que ele não entra nas 15 páginas, imprima o `TCC_14_com_glossario`; se entrar, imprima o TCC de 15 páginas e o glossário (páginas 16 a 19 do outro arquivo) como material de apoio. As citações do glossário usam só obras que já estão nas referências.

Situação (16/10): os valores do teste já estão no texto, tirados de `codigo-base\dados\laboratorio\resultados_teste.json` (gerado uma vez, depois da tag `protocolo-congelado`). A Figura 2 tem dois painéis, o piloto e o teste.

Revisão de 17/10: as configurações passaram a se chamar LLM, RAG, RAG+V, RAG+C e RAG+C+V (B0, G0, G1, A1 e A3 no código; tabela no README da raiz, seção 3); a Tabela 1 mostra, por configuração, as entregues certas e erradas e as abstenções corretas e indevidas; τ, *s* e *G* são explicados onde aparecem; a referência da OpenAI ganhou a data (3 dez. 2024).

Revisão de 18/10 (PO e computabilidade): na 4.2, a análise de sensibilidade do τ (minimizando o custo esperado, com a resposta errada valendo de 1 a 10 abstenções, o limiar seria o mesmo); na 4.3, por que regras não bastam em geral (Church, 1936; Turing, 1937: o problema da decisão é indecidível; Xu, Jain e Kankanhalli, 2024: a alucinação não pode ser eliminada) e daí as respostas curtas, de conferência decidível. Para caber, a Figura 1 passou a 15,2 cm, a Figura 2 a 13,5 cm, e algumas frases foram enxugadas (a revocação@5 de cada busca saiu da 4.2). Três termos novos no glossário: análise de sensibilidade, cálculo lambda e problema da decisão.

Revisão de 19/10 (referências): a WANG et al. (2025) estava com os prenomes errados. Os autores são Rui Wang, Zhiyong Gao, Liuyang Zhang, Shuaibing Yue e Ziyi Gao (conferidos na prévia do ChinaXiv, 202411.00258, na página do primeiro autor na USTB e nos registros do periódico); as notas de 13/10 tinham só as iniciais, e os prenomes por extenso foram completados errado depois. As outras referências com prenome por extenso pouco conhecido foram conferidas também (Giebler et al., 2020; Alansari e Luqman, 2026; Cerebras, já em 16/10). Continuam 15 páginas, a última com 92%, e 43 citações para 43 referências.

Antes de entregar: exporte o PDF pelo Word e confira as 15 páginas. No LibreOffice, a última ocupa 92% (sobra menos de 0,1 página); se o Word passar de 15, o `medir.py` mostra onde cada página termina, e o ajuste mais barato é a largura da Figura 2 (hoje 13,5 cm: o 4º campo da linha que começa com `2 | Risco e cobertura` no `conteudo.txt`). A referência da Cerebras foi conferida no post original em 16/10 (autores, data de 15/07/2026 e as 15 mil perguntas por dia).
