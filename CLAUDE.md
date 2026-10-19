# CLAUDE.md: a Lastrea, o TCC do Daniel (Engenharia de Computação, entrega até 30/11/2026)

A **Lastrea** é uma base de conhecimento de uma corretora (organização fictícia), consultada por um LLM local, com
controles de alucinação medidos contra um gabarito: cada resposta entregue tem lastro numa fonte citada. O mapa
completo da pasta está no `README.md`; o histórico e as decisões, em `docs\11_PIVO_BASE_DE_CONHECIMENTO.md`. O Git
é o github.com/Martonidaz/Lastrea (privado, ramo `main`; README, seção 8).

## Regras que não mudam

- **O protocolo está congelado** (tag `protocolo-congelado`, commit `d14863c` do repositório Faculdade; o nível 0
  do `verificar.py` confere cada arquivo contra o `extras\congelamento.json`): nunca altere `codigo-base\`
  (código, instrução, modelo, busca, τ) nem `codigo-base\dados\`, e não rode o experimento de novo.
- Os números do texto vêm de `codigo-base\dados\laboratorio\resultados_teste.json` (teste) e do doc 12 (piloto).
- O texto tem no máximo 15 páginas, do título às referências. Edite só `tcc14-fonte\conteudo.txt` (a marcação
  está na 1ª linha; os sinais matemáticos têm espaço não separável em volta) e regenere. Nunca edite o .docx à mão.
- A organização é fictícia: nenhum dado de empresa. Nada vai para o Google Drive. Databricks, se um dia, só num
  workspace pessoal (Free Edition).
- Explique em português e em detalhe, linha a linha: o Daniel quer aprender, e a base de matemática é fraca.
- Antes de dizer que terminou, rode `python verificar.py`: tem de terminar em "tudo ok".

## Comandos (na pasta TCC, com o ambiente `C:\venvs\tcc` ativo, Python 3.13)

```powershell
python verificar.py                                          # o congelamento e os quatro níveis, ~1 min, sem Ollama
python -m plataforma.servico --reproducao                     # a API sem Ollama (respostas gravadas)
python -m plataforma.servico                                  # com o Ollama aberto (qwen2.5:3b e bge-m3)
powershell -ExecutionPolicy Bypass -File plataforma\interface_usuario\iniciar_webui.ps1   # o chat, porta 3000
cd tcc14-fonte; python build.py; python medir.py; python conferir_citacoes.py            # o texto (LEIA-ME de lá)
```

## Quem faz o quê

O Claude Code roda neste computador; o chat do Claude roda na nuvem e grava na pasta pela ponte com o app.
Aqui ficam as tarefas que precisam do Windows, do Ollama, da GPU, do Neo4j Desktop ou do Git:

1. **GPU** (pendência 16): `python extras\gpu\comparar_processadores.py medir` (~35 a 50 min) e depois
   `... comparar extras\gpu\medicoes\gpu_AAAAMMDD-HHMM.jsonl`. Só mede; o TCC continua com os números da CPU.
2. **Neo4j** (pendência 16): instância local no Neo4j Desktop, `pip install neo4j`, depois
   `python extras\neo4j\carregar.py --senha SUA_SENHA` e as consultas de `extras\neo4j\consultas.cypher`.
3. **A plataforma com o modelo de verdade e o chat** (pendência 21): `plataforma\interface_usuario\LEIA-ME.md`.
4. **A interface do administrador** (pendência 22): a primeira parte, só leitura, já está em
   `plataforma\servico\admin.py` (`http://127.0.0.1:8000/admin`). O resto (linhagem, grafo, OIDC) está no
   `plataforma\README.md`, seção 7. Testes primeiro, como o `plataforma\testes\test_papel.py`; o pipeline não
   pode mudar de decisão (o `test_plataforma.py` confere).
5. **Git** (github.com/Martonidaz/Lastrea): commits pequenos, com mensagem em português, e `python verificar.py`
   em "tudo ok" antes de cada push. Nunca commitar `.env`, `plataforma\dados\` nem `plataforma\pacotes\` (o
   `.gitignore` já os ignora; confira o `git status` antes do commit). Nunca mover nem reescrever a tag
   `protocolo-congelado`, que fica só no repositório Faculdade do disco: o GitHub recusa o histórico dela (.zip
   de outra disciplina acima de 100 MB), então nunca rode `git push --tags` no Faculdade. O chat do Claude também
   faz commits no GitHub: comece cada sessão com `git pull` e termine com `git push`, para os dois lados não
   divergirem.

O texto do TCC, a estatística, as análises e os documentos (`docs\`) ficam com o chat do Claude. Ao terminar
uma tarefa aqui, registre no doc 11 uma entrada "Andamento de <data> (Claude Code)", com o que mudou e os
resultados, para o outro lado saber.
