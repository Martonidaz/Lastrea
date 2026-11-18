"""O painel do administrador, em http://127.0.0.1:8000/admin (o mesmo endereço da API).

O administrador entra com a conta de administrador do chat (ou com a chave da API) e vê a Lastrea por dentro:

  o sistema agora      o que está em execução (API, modelo, chat), os números do registro, o fluxo de uma pergunta com
                       as consultas reais passando por ele (passo a passo), as consultas e as contas do chat;
  a base               a linhagem dos arquivos (landing, bronze, silver, gold) e as fontes e unidades;
  o experimento        o passo a passo das 106 perguntas do gabarito, o resultado do teste e as conferências.

  rotas.py      as rotas: a página, a entrada, os dados (estado, componentes, métricas, consultas, usuários,
                linhagem) e a senha provisória
  sessoes.py    quem entra e por quanto tempo: conta do chat, chave ou link de uso único; 5 erros travam 1 minuto
  metricas.py   as contas sobre o registro: o fluxo ao vivo, os motivos, os tempos, os dias e os usuários
  estatico/     a página: painel.html, painel.css e painel.js (o explorador da linhagem mora dentro dele)"""
