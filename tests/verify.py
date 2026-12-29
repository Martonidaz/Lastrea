"""Roda todas as verificações do repositório, em ordem, e para na primeira falha. Na raiz do repositório:

  python tests/verify.py                        o congelamento e os quatro níveis (3 a 7 minutos, sem Ollama)
  python tests/verify.py --neo4j-senha SENHA    o mesmo, conferindo as 16 consultas no Neo4j Desktop (iniciado)
  python tests/verify.py -m "not navegador"     qualquer outro argumento vai para o pytest (aqui: sem o Chromium)

Desde 23/11 (doc 38, E5) quem roda é o pytest (`pytest -q` faz o mesmo): o tests/conftest.py transforma cada
teste-script num item de teste, e o tests/test_levels.py tem os níveis 0, 1 e 3. Este arquivo continua sendo o
comando de sempre e termina em "tudo ok".

  0. tests/check_freeze.py   a pasta experimento igual à da tag protocolo-congelado (SHA-256 de cada arquivo)
  1. lastrea/frozen_experiment/test_base.py          o artefato com dublês: LLM e embeddings falsos, com alucinações plantadas
  2. tests/test_tools.py        os dados reais: o exportador da linhagem, os scripts, o Neo4j e a GPU simulada
  3. academic/research/notebooks/0*.ipynb                   as contas do texto refeitas com numpy e comparadas com os números oficiais
                                       (cada caderno roda pelo tests/run_notebook.py, sem precisar do Jupyter)
  4. tests/test_system.py            o sistema decide igual ao experimento; a chave, a API e os dados do painel
     (a API precisa de: pip install -r requirements.txt; sem isso, é pulada e avisada)
     tests/test_value_role.py              o controle experimental do papel do valor (escrito antes, TDD)
     tests/test_lakehouse.py          o lakehouse local (L1): restrições em SQL, a Tabela 1 e o time travel
     tests/test_study2.py            o estudo 2 com um LLM falso: filtros, selo e nada gravado em lastrea/frozen_experiment/
     tests/test_evaluate2.py           a avaliação do estudo 2 (congelada): perguntas plantadas e igual ao estudo 1
     tests/test_study2_closure.py      o fecho da rodada do estudo 2: os 17 arquivos de lastrea/ congelados e intactos
     tests/test_prepare_run.py    a conferência antes da rodada (Ollama falso): recusa GPU, outro modelo, digest
     tests/test_review_window.py    a janela da conferência do estudo 2, sem a janela: o formato, as recusas e o selo
     tests/test_recapture.py          o R1, recaptura diária: fonte igual, fonte alterada, site fora do ar, frescor
     tests/test_selic.py              o R2, a Selic numa tabela Delta: carga incremental, consulta sem LLM, time travel
     tests/test_password.py              o "esqueci a senha": a redefinição no banco do chat, com bcrypt
     tests/test_operations.py           o start.py e os serviços do painel: dublês do Ollama e do chat, e a API de ponta a ponta
     tests/test_panel_citation.py     o painel e o experimento leem a citação do mesmo jeito (8 formas de "T2")
     tests/test_robustness.py           os caminhos de falha (lote 6): dados corrompidos, LGPD, fila, Host, chave, digest
     tests/test_sharing.py       o painel só de leitura e o chat pela internet: a vitrine, a máscara, o túnel
     tests/test_text.py              o texto do TCC: citações, seções, figuras até 16 cm, numeração, glossário e Figura 3
     tests/test_source_review.py     o prazo de revisão de cada fonte, nas datas de borda
     tests/test_metrics.py           as contas do painel por dia, no fuso de quem olha (e UTC sem fuso)
     tests/test_script.py            o roteiro da apresentação (academic/docs/16) contra a API, o chat e o painel
     tests/test_conversation.py       a Lastrea (automático): as travas do TCC; sem a resposta, as fontes ou a internet
     tests/test_prov.py               o PROV de uma consulta: entidades, atividades e agentes, com as relações do W3C
     tests/test_samples.py            as 5 amostras de cada consulta e as contas do s e das entropias
     tests/test_analytics.py          o Analytics: a CPU e a memória de cada chamada, o tempo medido e o CSV/XLSX/PDF
     tests/test_sql_console.py        o console SQL: as tabelas Delta, só consultas, sem arquivos, 500 linhas e o tempo
     tests/test_model_roles.py        os modelos de cada papel: responder, gerar e conferir; a troca e a auditoria
     tests/test_estudo3.py            o estudo 3, com dublês: a exclusão, o selo, o 2º conferente, o avaliar3 e o congelamento
     tests/test_flow_3d.py            o Fluxo 3D (academic/docs/33): o andamento, o analítico e a página no navegador
     tests/test_panel_browser.py   o painel num Chromium de verdade (opcional: sem o Playwright, é pulado e avisado)

O --neo4j-senha vai para o tests/test_tools.py; o resto, para o pytest. Termina em "tudo ok".
"""

import os
import sys

import pytest


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    argumentos, para_o_pytest = sys.argv[1:], []
    while argumentos:
        a = argumentos.pop(0)
        if a == "--neo4j-senha" and argumentos:
            os.environ["LASTREA_ARGS_TEST_TOOLS"] = f"--neo4j-senha {argumentos.pop(0)}"
        else:
            para_o_pytest.append(a)
    codigo = pytest.main(["-x", "-v", "--tb=short", *para_o_pytest])
    if codigo == 0:
        print("tudo ok")
    return int(codigo)


if __name__ == "__main__":
    sys.exit(main())
