// O tema claro (28/11, pedido do Daniel). O escuro continua o padrão (a identidade de 07/11, doc 27, seção 6.1); o
// claro é uma escolha de quem usa, guardada neste navegador (localStorage), e vale para o painel e para a Linhagem.
// Este arquivo é um script comum, carregado no <head> antes do CSS ser usado: a página já nasce no tema escolhido,
// sem piscar no escuro. As cores do claro estão no panel.css e no flow_3d.css, em :root[data-tema="claro"].
// Os botões de tema são os elementos com data-tema-botao: cada um diz para qual tema vai ("Tema claro" ou "Tema
// escuro"). Quem desenha com as cores (a cena 3D) ouve o evento "lastrea-tema" e redesenha.
(() => {
  const CHAVE = 'lastrea-tema';
  const raiz = document.documentElement;
  const ler = () => {
    try { return localStorage.getItem(CHAVE) === 'claro' ? 'claro' : 'escuro'; } catch (e) { return 'escuro'; }
  };
  const aplicar = tema => { if (tema === 'claro') raiz.dataset.tema = 'claro'; else delete raiz.dataset.tema; };
  const rotular = botao => {
    const claro = raiz.dataset.tema === 'claro';
    botao.textContent = claro ? 'Tema escuro' : 'Tema claro';
    botao.title = claro ? 'Voltar ao tema escuro' : 'Usar o tema claro';
  };
  function alternar() {
    const tema = raiz.dataset.tema === 'claro' ? 'escuro' : 'claro';
    try { localStorage.setItem(CHAVE, tema); } catch (e) { /* sem armazenamento: vale só nesta página */ }
    aplicar(tema);
    document.querySelectorAll('[data-tema-botao]').forEach(rotular);
    document.dispatchEvent(new CustomEvent('lastrea-tema', { detail: tema }));
  }
  aplicar(ler());
  const ligar = () => document.querySelectorAll('[data-tema-botao]').forEach(b => {
    rotular(b);
    b.addEventListener('click', alternar);
  });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', ligar); else ligar();
})();
