/* O painel do administrador da Lastrea (plataforma/painel). Tudo o que esta página mostra vem da API, depois da
   entrada; nada fica gravado no navegador além do número da sessão (na aba) e das preferências (a parte aberta,
   os filtros). Os textos que vêm do registro (perguntas, e-mails, valores) passam sempre por esc(): viram texto,
   nunca HTML.

   As abas (doc 27, seção 6.4): Visão geral, Dados, Consultas, Operação, Governança e Ajuda; cada parte (#parte-*)
   é uma sub-aba. O mapa está em ABAS, na navegação, no fim do arquivo. */
(() => {
'use strict';

// ======================================================================================================
// Utilidades
// ======================================================================================================
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
function num(x, casas) {                       // 1234.5 -> "1.234,5" (pt-BR), com casas fixas se pedidas
  if (x === null || x === undefined || Number.isNaN(+x)) return '—';
  let s = casas === undefined ? String(+(+x).toPrecision(12)) : (+x).toFixed(casas);
  const neg = s.startsWith('-'); if (neg) s = s.slice(1);
  let [int, dec] = s.split('.');
  int = int.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  return (neg ? '−' : '') + int + (dec ? ',' + dec : '');
}
const pct = (x, casas = 0) => num(100 * x, casas) + '%';
// As partes de um todo em percentuais inteiros que somam 100 (o método dos maiores restos): arredonda cada parte
// para baixo e dá o ponto que falta às de maior sobra. 2, 2 e 1 de 5: 40, 40 e 20 (e não 40, 40 e 20,000…1).
function porcentagens(partes) {
  const total = partes.reduce((a, b) => a + b, 0);
  if (!total) return partes.map(() => 0);
  const exatos = partes.map(n => 100 * n / total), saida = exatos.map(Math.floor);
  let falta = 100 - saida.reduce((a, b) => a + b, 0);
  exatos.map((x, i) => [x - saida[i], i]).sort((a, b) => b[0] - a[0]).forEach(([, i]) => { if (falta > 0) { saida[i] += 1; falta -= 1; } });
  return saida;
}
const minuscula = s => String(s).charAt(0).toLowerCase() + String(s).slice(1);
// O endereço com o rótulo; os serviços desta máquina rodam em http, e o cartão diz isso (o https é uma etapa própria).
const endereco = url => `Endereço: <a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(url)}</a>${/\/\/(127\.0\.0\.1|localhost)\b/.test(url) ? ' (só nesta máquina)' : ''}`;
function trunc(s, n) { s = String(s ?? ''); return s.length > n ? s.slice(0, n - 1) + '…' : s; }
function guardar(chave, valor) { try { localStorage.setItem('lastrea:' + chave, JSON.stringify(valor)); } catch (e) { /* sem armazenamento: tudo bem */ } }
function lembrar(chave, padrao) { try { const v = localStorage.getItem('lastrea:' + chave); return v === null ? padrao : JSON.parse(v); } catch (e) { return padrao; } }
const DATA = { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' };
function quando(iso) { if (!iso) return '—'; const d = new Date(iso); return Number.isNaN(+d) ? String(iso) : d.toLocaleString('pt-BR', DATA); }
function quandoSeg(s) { return s ? new Date(s * 1000).toLocaleString('pt-BR', DATA) : '—'; }
function segundos(s) { if (s === null || s === undefined) return '—'; return s >= 90 ? `${num(s / 60, 1)} min` : `${num(s, s < 10 ? 1 : 0)} s`; }
const ICONES = {
  inicio: '<svg viewBox="0 0 16 16"><path d="M3 2h2v12H3zM13.5 2 6.5 8l7 6z"/></svg>',
  ant: '<svg viewBox="0 0 16 16"><path d="M11 2 4 8l7 6z"/></svg>',
  prox: '<svg viewBox="0 0 16 16"><path d="m5 2 7 6-7 6z"/></svg>',
  fim: '<svg viewBox="0 0 16 16"><path d="M11 2h2v12h-2zM2.5 2l7 6-7 6z"/></svg>',
  play: '<svg viewBox="0 0 16 16"><path d="m4 2 10 6-10 6z"/></svg>',
  pausa: '<svg viewBox="0 0 16 16"><path d="M4 2h3v12H4zm5 0h3v12H9z"/></svg>',
};
function veredito(ok, sim, nao, neutro) {
  if (ok === null || ok === undefined) return `<span class="veredito neutro">${esc(neutro || '—')}</span>`;
  return ok ? `<span class="veredito ok">✓ ${esc(sim)}</span>` : `<span class="veredito nao">✗ ${esc(nao)}</span>`;
}

// ======================================================================================================
// O tocador: reproduz uma lista de passos, um de cada vez (como a janela do BoscoGraph)
// ======================================================================================================
function criarTocador(raiz, nome, aoMudar, tela, ajustar0) {
  const st = { i: 0, n: 1, tocando: false, timer: null, passos: [] };
  const vel0 = lembrar('vel', 1), ajustar = lembrar('ajustar-' + nome, ajustar0);
  tela.classList.toggle('ajustada', ajustar);
  raiz.innerHTML = `
    <div class="botoes">
      <button class="b" data-a="inicio" aria-label="Primeiro passo (Home)">${ICONES.inicio}</button>
      <button class="b" data-a="ant" aria-label="Passo anterior (seta para a esquerda)">${ICONES.ant}</button>
      <button class="b principal" data-a="play" aria-label="Reproduzir ou pausar (espaço)">${ICONES.play}<span>Reproduzir</span></button>
      <button class="b" data-a="prox" aria-label="Próximo passo (seta para a direita)">${ICONES.prox}</button>
      <button class="b" data-a="fim" aria-label="Último passo (End)">${ICONES.fim}</button>
    </div>
    <div class="contador" aria-live="polite"></div>
    <label class="vel" for="vel-${nome}">velocidade <input type="range" id="vel-${nome}" min="0.5" max="3" step="0.5" value="${vel0}"></label>
    <button class="alternar" data-a="ajustar" aria-pressed="${ajustar}" title="Encolhe o desenho para caber sem rolar de lado">ajustar à largura</button>
    <div class="faixa" role="group" aria-label="Passos"></div>
    <div class="grupos-faixa"></div>`;
  const cont = $('.contador', raiz), faixa = $('.faixa', raiz), grupos = $('.grupos-faixa', raiz), vel = $('input', raiz);
  const bPlay = $('[data-a="play"]', raiz);
  function pintar() {
    const p = st.passos[st.i] || {};
    cont.innerHTML = `Passo <b>${st.i + 1}</b> de <b>${st.n}</b> · <span class="nome">${esc(p.titulo || '')}</span>`;
    [...faixa.children].forEach((b, k) => { b.className = k < st.i ? 'feito' : k === st.i ? 'agora' : ''; b.setAttribute('aria-current', k === st.i ? 'step' : 'false'); });
    $('[data-a="inicio"]', raiz).disabled = $('[data-a="ant"]', raiz).disabled = st.i === 0;
    $('[data-a="fim"]', raiz).disabled = $('[data-a="prox"]', raiz).disabled = st.i >= st.n - 1;
    bPlay.innerHTML = st.tocando ? `${ICONES.pausa}<span>Pausar</span>` : `${ICONES.play}<span>${st.i >= st.n - 1 ? 'Do início' : 'Reproduzir'}</span>`;
  }
  function ir(i, origem) {
    st.i = Math.max(0, Math.min(st.n - 1, i));
    if (st.i >= st.n - 1) parar();
    pintar();
    aoMudar(st.i, origem);
  }
  function parar() { st.tocando = false; clearTimeout(st.timer); }
  function tique() {
    if (!st.tocando) return;
    if (st.i >= st.n - 1) { parar(); pintar(); return; }
    ir(st.i + 1, 'play');
    st.timer = setTimeout(tique, 1700 / +vel.value);
  }
  function alternar() {
    if (st.tocando) { parar(); pintar(); return; }
    if (st.i >= st.n - 1) ir(0);
    st.tocando = true; pintar();
    st.timer = setTimeout(tique, 900 / +vel.value);
  }
  raiz.addEventListener('click', e => {
    const b = e.target.closest('[data-a]'); if (!b) return;
    const a = b.dataset.a;
    if (a === 'play') return alternar();
    if (a === 'ajustar') {
      const on = !tela.classList.contains('ajustada');
      tela.classList.toggle('ajustada', on); b.setAttribute('aria-pressed', String(on)); guardar('ajustar-' + nome, on);
      if (!on) aoMudar(st.i, 'ajustar');
      return;
    }
    parar();
    if (a === 'inicio') ir(0); else if (a === 'fim') ir(st.n - 1); else if (a === 'ant') ir(st.i - 1); else if (a === 'prox') ir(st.i + 1);
  });
  faixa.addEventListener('click', e => { const b = e.target.closest('button'); if (b) { parar(); ir(+b.dataset.i); } });
  vel.addEventListener('input', () => guardar('vel', +vel.value));
  return {
    definir(passos, i = 0) {
      parar(); st.passos = passos; st.n = passos.length;
      faixa.innerHTML = passos.map((p, k) => `<button data-i="${k}" title="${k + 1}. ${esc(p.titulo)}" aria-label="Passo ${k + 1}: ${esc(p.titulo)}"></button>`).join('');
      const blocos = []; passos.forEach(p => { const g = p.grupo || ''; if (blocos.length && blocos[blocos.length - 1][0] === g) blocos[blocos.length - 1][1]++; else blocos.push([g, 1]); });
      grupos.innerHTML = blocos.map(([g, n]) => `<span style="flex:${n}">${esc(g)}</span>`).join('');
      ir(i, 'definir');
    },
    ir, alternar, parar,
    teclado(e) {
      if (e.key === 'ArrowRight') { parar(); ir(st.i + 1); }
      else if (e.key === 'ArrowLeft') { parar(); ir(st.i - 1); }
      else if (e.key === 'Home') { parar(); ir(0); }
      else if (e.key === 'End') { parar(); ir(st.n - 1); }
      else if (e.key === ' ') alternar();
      else return false;
      return true;
    },
    get i() { return st.i; },
  };
}

// Desenho
function seguir(tela, x0, x1) {                 // rola o desenho para mostrar a coluna do passo atual
  if (tela.classList.contains('ajustada') || !tela.clientWidth) return;
  const esq = tela.scrollLeft, largura = tela.clientWidth;
  if (x0 >= esq && x1 <= esq + largura) return;
  const min = x1 - largura + 30, max = x0 - 30;          // qualquer rolagem entre min e max mostra [x0, x1]
  const alvo = min > max ? max : Math.min(Math.max(esq, min), max);
  const suave = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  tela.scrollTo({ left: Math.max(0, alvo), behavior: suave ? 'smooth' : 'auto' });
}


// ======================================================================================================
// A sessão: o número que a API deu na entrada vai em cada pedido (Authorization: Bearer ...)
// ======================================================================================================
let TOKEN = null;
try { TOKEN = sessionStorage.getItem('lastrea-sessao'); } catch (e) { /* sem armazenamento: entra a cada recarga */ }
function guardarSessao(t) {
  TOKEN = t;
  try { if (t) sessionStorage.setItem('lastrea-sessao', t); else sessionStorage.removeItem('lastrea-sessao'); } catch (e) { /* tudo bem */ }
}
class NaoAutorizado extends Error {}
async function pedir(caminho, { metodo = 'GET', corpo } = {}) {
  const cabecalhos = {};
  if (TOKEN) cabecalhos.Authorization = 'Bearer ' + TOKEN;
  if (corpo) cabecalhos['Content-Type'] = 'application/json';
  const r = await fetch(caminho, { method: metodo, headers: cabecalhos, body: corpo ? JSON.stringify(corpo) : undefined, cache: 'no-store' });
  let dados = null;
  try { dados = await r.json(); } catch (e) { /* sem corpo JSON */ }
  if (r.status === 401 && caminho !== '/admin/entrar') { sairLocal('A sessão terminou (a API foi reiniciada, ou passaram 12 horas): entre de novo.'); throw new NaoAutorizado(); }
  if (!r.ok) throw new Error((dados && (dados.erro || (dados.error && dados.error.message))) || `A API respondeu ${r.status}.`);
  return dados;
}

// ======================================================================================================
// A entrada
// ======================================================================================================
function mostrarEntrada(mensagem = '') {
  $('#app').hidden = true;
  $('#entrada').hidden = false;
  $('#erro-entrada').textContent = mensagem;
  (($('#form-conta').hidden ? $('#chave') : $('#email'))).focus();
}
async function entrarCom(corpo) {
  $('#erro-entrada').textContent = '';
  try {
    const s = await pedir('/admin/entrar', { metodo: 'POST', corpo });
    guardarSessao(s.token);
    $('#senha').value = ''; $('#chave').value = '';
    await abrirPainel();
  } catch (e) { $('#erro-entrada').textContent = e.message; }
}
$('#form-conta').addEventListener('submit', ev => { ev.preventDefault(); entrarCom({ email: $('#email').value.trim(), senha: $('#senha').value }); });
$('#form-chave').addEventListener('submit', ev => { ev.preventDefault(); entrarCom({ chave: $('#chave').value.trim() }); });
$('#alternar-entrada').addEventListener('click', () => {
  const comChave = $('#form-chave').hidden;
  $('#form-chave').hidden = !comChave; $('#form-conta').hidden = comChave;
  $('#alternar-entrada').textContent = comChave ? 'Entrar com a conta do chat' : 'Entrar com a chave da API';
  $('#erro-entrada').textContent = '';
  (comChave ? $('#chave') : $('#email')).focus();
});
function sairLocal(mensagem) {
  guardarSessao(null);
  mostrarEntrada(mensagem);
}
$('#sair').addEventListener('click', async () => {
  try { await pedir('/admin/sair', { metodo: 'POST' }); } catch (e) { /* já tinha saído */ }
  sairLocal('');
});

// ======================================================================================================
// O estado do painel
// ======================================================================================================
let ESTADO = null;        // /admin/estado: parâmetros, variantes, algoritmos, camadas, fontes
let COMPONENTES = null;   // /admin/componentes: o que está em execução
let LIN = null;           // /admin/linhagem, quando chega (as camadas leem as páginas da bronze e a dimensão dos vetores)
let METRICAS = null;      // /admin/metricas: as contas do registro
let CONSULTAS = [];       // /admin/consultas: as mais recentes primeiro
let ULTIMA = 0;           // o maior id de consulta já visto
let USUARIOS = null;      // /admin/usuarios
let SAUDE = null;         // /admin/saude: alertas, verificações de dados, ficha das fontes, retenção, política
let RETORNO = null;       // /admin/avaliacoes: os 👍 e 👎 do chat
let EXP = null;           // as fontes, as unidades e os arquivos das camadas, montados quando a linhagem chega
let erroLinhagem = '';
// Cada motivo diz o que aconteceu e em que portão (08/11: "C · consistência entre amostras" parecia dizer que a
// consistência era o problema, quando o problema é a falta dela).
const MOTIVO = {
  nao_consta: 'Sem base: o modelo não achou a resposta nos trechos', falha_tecnica: 'Falha técnica: a resposta veio cortada ou fora do formato',
  'validacao:formato': 'Barrada na validação (V1): o valor não está no formato pedido',
  'validacao:citacao_inexistente': 'Barrada na validação (V2): citou um trecho que não existe',
  'validacao:sem_ancoragem': 'Barrada na validação (V3): o valor não está no trecho citado',
  'validacao:nao_conferida': 'Barrada na validação (V3): não deu para conferir o valor no trecho',
  consistencia: 'Barrada na consistência (C): as amostras discordaram da resposta',
};
function nomeMotivo(m) {
  if (!m) return '';
  if (MOTIVO[m]) return MOTIVO[m];
  if (m.startsWith('papel')) return 'Barrada no papel do valor (P)' + (m.includes(':') ? `: ${m.split(':')[1].replace(/_/g, ' ')}` : '');
  return m;
}
// Os nomes na tela são os do texto do TCC (CONTEXT.md; doc 21, achado A8): V, C e P para os controles; LLM, RAG,
// RAG+V, RAG+C e RAG+C+V para as configurações; "com" e "sem resposta na base" para os grupos de perguntas. As chaves
// dos dados (validacao, consistencia, papel; B0…A3; estrato A e C) não mudam: só o que se mostra.
const NOME_CONTROLE = { validacao: 'validação (V)', consistencia: 'consistência (C)', papel: 'papel do valor (P)' };
function nomeControle(id) { return NOME_CONTROLE[id] || id; }
function variante(id) { return (ESTADO && ESTADO.variantes.find(v => v.id === id)) || { id, nome: id, controles: [] }; }
function curtoVariante(id) { const m = /\(([^)]+)\)\s*$/.exec(variante(id).nome); return m ? m[1] : id; }
function aviso(texto) {
  const a = $('#aviso');
  a.textContent = texto; a.hidden = !texto;
  clearTimeout(aviso.t);
  if (texto) aviso.t = setTimeout(() => { a.hidden = true; }, 6000);
}

// ======================================================================================================
// O topo e a visão geral
// ======================================================================================================
function pilula(ok, texto, dica) {
  const cls = ok === true ? 'ok' : ok === false ? 'nao' : 'neutro';
  return `<span class="pilula ${cls}" title="${esc(dica || '')}"><span class="icone">${ok === true ? '✓' : ok === false ? '✗' : '•'}</span>${esc(texto)}</span>`;
}
// O cabeçalho: um estado por serviço. A situação vira a classe (a cor do ponto), o ícone e a palavra que o leitor de
// tela lê; a dica guarda o detalhe. Os botões estão no painel.html: aqui só se troca o conteúdo deles.
const ICONE = { ok: '✓', erro: '✗', atencao: '!', neutro: '–' };   // neutro: não se aplica (gravado, desligada)
let atualizadoAs = '';          // "atualizado às 16:45:10": vai na dica da API (marcarAtualizado)
function marcarServico(id, situacao, palavra, linhas) {
  const b = $(`#saude [data-servico="${id}"]`);
  b.className = `estado ${situacao}`;
  $('.icone', b).textContent = ICONE[situacao];
  $('.sr', b).textContent = palavra;
  $('#dica-' + id).innerHTML = linhas.filter(Boolean).map(l => `<span>${l}</span>`).join('');
}
function desenharSaude(erro) {
  if (erro) {                   // a API não respondeu: dos outros três, não se sabe nada
    marcarServico('api', 'erro', 'fora do ar', ['<b>Fora do ar</b>', esc(erro)]);
    ['modelo', 'chat', 'fila'].forEach(id => marcarServico(id, 'neutro', 'sem notícia', ['Sem notícia: a API não respondeu.']));
    return;
  }
  const c = COMPONENTES;
  if (!c) return;
  const integra = !(c.integridade && c.integridade.ok === false);
  marcarServico('api', integra ? 'ok' : 'atencao', integra ? 'no ar' : 'no ar, com aviso', [
    `<b>No ar</b> desde ${esc(quando(c.api.desde))}`,
    c.api.modo === 'reprodução' ? 'modo de demonstração: respostas gravadas, sem chamar o modelo' : 'modo ao vivo: o modelo responde cada pergunta',
    integra ? '' : 'o código ou os modelos diferem dos avaliados: veja os alertas',
    `<span id="atualizado">${esc(atualizadoAs)}</span>`]);
  const m = c.modelo;
  if (c.api.modo === 'reprodução') marcarServico('modelo', 'neutro', 'não usado', ['<b>Não usado neste modo</b>', 'no modo de demonstração, as respostas vêm gravadas']);
  else marcarServico('modelo', m.ok ? 'ok' : m.ollama ? 'atencao' : 'erro', m.ok ? 'no ar' : m.ollama ? 'falta um modelo' : 'fora do ar', [
    `<b>${m.ok ? 'No ar' : m.ollama ? 'Falta um modelo' : 'Fora do ar'}</b>`,
    `${esc(m.nomes[0])} ${m.modelo ? '✓' : '✗'} · ${esc(m.nomes[1])} ${m.embed ? '✓' : '✗'}`,
    `Ollama em ${esc(m.endereco)}`]);
  marcarServico('chat', c.chat.ok ? 'ok' : 'erro', c.chat.ok ? 'no ar' : 'fora do ar', [
    `<b>${c.chat.ok ? 'No ar' : 'Fora do ar'}</b> em ${esc(c.chat.endereco)}`,
    c.chat.contas === null || c.chat.contas === undefined ? '' : `${num(c.chat.contas)} ${c.chat.contas === 1 ? 'conta cadastrada' : 'contas cadastradas'}`,
    c.chat.ok ? '' : 'o diagnóstico está em Operação › Serviços']);
  // A fila (plataforma/servico/fila.py): quantos esperam e quanto falta para ela esvaziar, somando o que resta da
  // consulta em andamento e o custo estimado de cada uma na fila. É uma estimativa, e a dica diz isso.
  const f = c.api.fila;
  if (!f) { marcarServico('fila', 'neutro', 'desligada', ['A fila não está ligada nesta API.']); return; }
  const esperam = f.na_fila, esvazia = f.restante_da_atual_s + f.custos_estimados_s.reduce((a, b) => a + b, 0);
  const cheia = esperam >= f.limite;
  marcarServico('fila', cheia ? 'erro' : esperam ? 'atencao' : 'ok', cheia ? 'cheia' : esperam ? `${esperam} esperando` : 'vazia', [
    cheia ? '<b>Cheia</b>' : esperam ? `<b>${num(esperam)} esperando</b>` : '<b>Vazia</b>: ninguém esperando',
    c.api.ocupada_desde ? `respondendo uma consulta desde ${esc(quando(c.api.ocupada_desde))}` : 'nenhuma consulta em andamento',
    esvazia ? `a fila esvazia em ~${segundos(esvazia)} (estimativa)` : '',
    cheia ? `com ${num(f.limite)} na fila, a próxima é recusada na hora` : '']);
}
function desenharFilaAgora() {
  const c = COMPONENTES;
  if (!c) return;
  const f = c.api.fila;
  if (!f) { $('#fila-agora').innerHTML = '<p class="vazio">A fila não está ligada nesta API.</p>'; return; }
  const esvazia = f.restante_da_atual_s + f.custos_estimados_s.reduce((a, b) => a + b, 0);
  $('#fila-agora').innerHTML = `<div class="numeros">${numero(num(f.na_fila), 'Consultas na fila', f.na_fila >= f.limite ? 'cheia: a próxima é recusada na hora' : `cabem até ${num(f.limite)}`)}${
    numero(c.api.ocupada_desde ? 'sim' : 'não', 'Respondendo agora', c.api.ocupada_desde ? `desde ${esc(quando(c.api.ocupada_desde))}` : 'nenhuma consulta em andamento')}${
    numero(esvazia ? `~${segundos(esvazia)}` : '—', 'Para a fila esvaziar', 'estimativa: o que resta da atual e o custo de cada uma na fila')}</div>
    <p class="nada" style="margin-top:10px">A fila atende uma consulta por vez, porque o modelo roda no processador desta máquina. Os recursos da máquina por consulta (processador e memória) entram aqui na etapa 4.</p>`;
}
function componente(nome, ok, titulo, linhas) {
  const cls = ok === true ? 'ok' : ok === false ? 'nao' : 'neutro';
  return `<div class="painel componente"><span class="nome">${esc(nome)}</span><span class="situacao ${cls}"><span class="icone">${ok === true ? '✓' : ok === false ? '✗' : '•'}</span>${esc(titulo)}</span>${linhas.map(l => `<p>${l}</p>`).join('')}</div>`;
}
function desenharComponentes() {
  const c = COMPONENTES;
  if (!c) return;
  const m = c.modelo, ch = c.chat, demo = c.api.modo === 'reprodução';
  const api = componente('A API', true, 'em execução', [
    demo ? 'Modo: demonstração (as respostas vêm gravadas, sem chamar o modelo)' : 'Modo: ao vivo (o modelo responde cada pergunta)',
    `Em execução desde ${esc(quando(c.api.desde))}`,
    c.api.ocupada_desde ? `Respondendo uma consulta desde ${esc(quando(c.api.ocupada_desde))}${c.api.na_fila ? ` · ${num(c.api.na_fila)} na fila` : ''}` : 'Livre: nenhuma consulta em andamento',
    c.integridade && c.integridade.ok === false ? '<span class="erro">O código ou os modelos diferem da versão congelada (veja os alertas)</span>' : 'Código e modelos conferidos ✓',
    endereco('http://127.0.0.1:8000')]);
  const modelo = demo
    ? componente('O modelo', null, 'não usado neste modo', ['No modo de demonstração, as respostas vêm gravadas e o modelo não é chamado.',
      'Para usar o modelo, inicie a API no modo ao vivo.'])
    : componente('O modelo', m.ok, m.ok ? 'em execução' : m.ollama ? 'falta um modelo' : 'sem resposta', [
      `${esc(m.nomes[0])} ${m.modelo ? '✓' : '✗'} · ${esc(m.nomes[1])} ${m.embed ? '✓' : '✗'}`, endereco(m.endereco),
      ...(m.ok ? [] : ['Diagnóstico: o Ollama está fechado ou falta um dos modelos; as perguntas recebem uma mensagem de erro.', 'Correção: iniciar o Ollama e conferir os dois modelos.'])]);
  const contas = !ch.banco_existe ? 'O banco do chat ainda não foi criado: o chat nunca foi iniciado nesta máquina.'
    : ch.contas === null ? 'O banco do chat não abriu.' : `${num(ch.contas)} ${ch.contas === 1 ? 'conta cadastrada' : 'contas cadastradas'} no chat`;
  const chat = componente('O chat', ch.ok, ch.ok ? 'em execução' : 'sem resposta', [endereco(ch.endereco), contas,
    ...(ch.ok ? [] : ['Diagnóstico: o Open WebUI não está em execução; os usuários não conseguem enviar perguntas.', 'Correção: iniciar o chat e conferir de novo com "Verificar novamente" no alerta.'])]);
  const nomeBanco = c.registro.arquivo.split(/[\\/]/).pop().replace(/\.(sqlite3?|db)$/i, '');
  const registro = componente('O registro', true, `${num(c.registro.consultas)} consultas gravadas`, [
    'Armazenamento: local (nesta máquina)', 'Banco: SQLite',
    `Nome do banco: <span class="dado" title="${esc(c.registro.arquivo)}">${esc(nomeBanco)}</span>`]);
  const linhagem = componente('A linhagem', c.linhagem.ok, c.linhagem.ok ? 'carregada corretamente' : 'não encontrada', c.linhagem.ok
    ? ['As fontes, as camadas e os arquivos da base foram lidos e conferidos.']
    : ['O arquivo da linhagem não foi encontrado: é preciso exportá-lo de novo a partir da base.']);
  $('#componentes').innerHTML = api + modelo + chat + registro + linhagem;
}
async function atualizarComponentes() {
  if (!TOKEN) return;
  try { COMPONENTES = await pedir('/admin/componentes'); desenharSaude(); desenharComponentes(); desenharFilaAgora(); desenharInicio(); }
  catch (e) { if (!(e instanceof NaoAutorizado)) desenharSaude(e.message); }
}

// um indicador: o número grande, o rótulo curto e, se houver, uma nota menor (o detalhe que antes ia no rótulo)
function numero(valor, rotulo, nota) { return `<div class="painel numero"><div class="r">${rotulo}</div><div class="v">${valor}</div>${nota ? `<div class="nota">${nota}</div>` : ''}</div>`; }
// Por que uma unidade fica em quarentena (pesquisa/estudo1/base.py, motivo_quarentena), em uma frase.
const RETIDA = { revogada: 'revogado: o artigo existe, mas não vale mais', curta: 'curto demais para responder sozinho (um título ou uma linha de menu)',
  texto_quebrado: 'texto ilegível: a extração do PDF virou símbolos', duplicada: 'duplicado: a mesma regra já está em outra unidade' };
// Dentro da serving (08/11): o que acontece com uma pergunta, etapa por etapa, até um dos dois destinos (entregue com
// a fonte ou retida com o motivo); as duas terminam no registro. A tela interativa vem na Linhagem dos dados (2f).
function desenharServing(e) {
  const p = e.parametros;
  const ETAPAS_SERVING = [
    ['pergunta', 'A pergunta', 'chat', 'O usuário escreve no chat (Open WebUI) e escolhe a variante no seletor.', 'É a porta de entrada: quem pergunta não precisa saber nada da base.'],
    ['api', 'A API da Lastrea', 'entrada', 'Confere a chave do chat, identifica a variante e põe a pergunta na fila (uma por vez, porque o modelo roda na CPU).', 'Para que só o chat autorizado pergunte e para que as respostas não disputem o processador.'],
    ['busca', 'A busca híbrida', 'recuperação', `Procura os trechos por palavras (BM25) e por significado (vetores) e funde as duas listas pela posição (RRF), ficando com os ${p.trechos} melhores.`, 'Uma busca sozinha erra: a de palavras perde sinônimos, e a de significado perde números e siglas.'],
    ['contexto', 'O contexto', 'montagem', `Junta os ${p.trechos} trechos achados e, se couberem em 6.000 caracteres, o trecho seguinte de cada um, com um rótulo (T1, T2…).`, 'A regra costuma continuar no parágrafo seguinte; o rótulo permite citar sem erro.'],
    ['resposta', 'A resposta do modelo', 'geração', `O modelo (${esc(p.modelo)}, temperatura 0) responde só com o valor e o rótulo do trecho citado, ou diz que não encontrou.`, 'Temperatura 0 dá sempre a mesma resposta para a mesma pergunta; o rótulo liga o valor à fonte.'],
    ['validacao', 'A validação (V)', 'portão', 'Confere o formato do valor (V1), se o trecho citado existe (V2) e se o valor está dentro dele (V3).', 'Para barrar o valor inventado antes de chegar a quem perguntou.'],
    ['consistencia', 'A consistência (C)', 'portão', `Pede ${p.amostras} respostas a mais (temperatura 0,7) e conta quantas repetem o valor: passa se a fração for pelo menos τ = ${num(p.tau)}.`, 'Um valor que muda a cada tentativa é um palpite; o que se repete é mais confiável (mas não prova que está certo).'],
    ['entregue', 'Entregue com a fonte', 'destino', 'A resposta chega ao chat com o valor, o link da fonte e a frase do trecho.', 'É o caminho de sucesso: quem pergunta pode conferir na fonte.'],
    ['retida', 'Retida com o motivo', 'destino', 'Quando um portão barra, ou o modelo não acha, o chat recebe "não encontrei", e o motivo e o valor barrado ficam guardados.', 'Para corrigir depois: o valor barrado e o motivo mostram o que faltou na base ou no modelo.'],
    ['registro', 'O registro', 'armazenamento', 'Cada consulta, entregue ou retida, é gravada com a decisão, o motivo e o tempo de cada etapa.', 'Para auditar cada resposta e medir a Lastrea ao longo do tempo.'],
  ];
  $('#serving-etapas').innerHTML = `<ol class="etapas-serving">${ETAPAS_SERVING.map(([id, nome, papel, faz, para]) =>
    `<li class="etapa-serving" data-etapa="${id}"><span class="funcao">${papel}</span><h4>${nome}</h4><p class="faz">${faz}</p><p class="para">${para}</p></li>`).join('')}</ol>`;
}
// As camadas abertas (08/11): começam recolhidas; o engenheiro abre as que quiser, e a escolha fica guardada.
const CAMADAS_ABERTAS = new Set((() => { const x = lembrar('camadas-abertas', []); return Array.isArray(x) ? x : []; })());
function pintarBotaoCamadas() {
  const todas = $('#camadas').querySelectorAll('details'), abertas = [...todas].filter(d => d.open).length;
  const tudo = todas.length && abertas === todas.length;
  $('#camadas-todas').textContent = tudo ? 'Recolher todas' : 'Expandir todas';
  $('#camadas-todas').setAttribute('aria-pressed', String(tudo));
}
$('#camadas').addEventListener('toggle', e => {      // o "toggle" não sobe: escuta na captura
  const li = e.target.closest('[data-camada]');
  if (!li) return;
  if (e.target.open) CAMADAS_ABERTAS.add(li.dataset.camada); else CAMADAS_ABERTAS.delete(li.dataset.camada);
  guardar('camadas-abertas', [...CAMADAS_ABERTAS]);
  pintarBotaoCamadas();
}, true);
$('#camadas-todas').addEventListener('click', () => {
  const abrir = $('#camadas-todas').getAttribute('aria-pressed') !== 'true';
  $('#camadas').querySelectorAll('details').forEach(d => { d.open = abrir; });
});
function desenharVisao() {
  const e = ESTADO, m = METRICAS;
  if (!e || !m) return;
  // Entregues, barradas e sem base: as três partes do total, em percentuais que somam 100
  const semBase = m.motivos.nao_consta || 0, barradas = m.nao_encontrei - semBase;
  const [pe, pb, ps] = porcentagens([m.entregues, barradas, semBase]);
  $('#numeros-visao').innerHTML =
    numero(num(m.total), 'Consultas') +
    numero(m.total ? `${pe}%` : '—', 'Respostas entregues com a fonte', m.total
      ? `${num(m.entregues)} de ${num(m.total)} consultas · barradas por um portão: ${pb}% · sem base na fonte: ${ps}%` : 'nenhuma consulta ainda') +
    numero(num(m.chamadas), 'Chamadas ao modelo', `média de ${num(m.total ? Math.round(m.chamadas / m.total) : 0)} por consulta · ${num(m.chamadas_poupadas)} evitadas: as ${e.parametros.amostras} amostras da consistência só são pedidas quando a resposta passou na validação`) +
    numero(duracao(m.segundos_mediana), 'Tempo por consulta, a mediana', e.modo === 'reprodução'
      ? 'no modo de demonstração as respostas vêm gravadas: o tempo não representa o modelo' : 'metade das consultas levou até esse tempo');
  desenharDias(m.por_dia);
  const motivos = Object.entries(m.motivos);
  const maxM = Math.max(1, ...motivos.map(([, n]) => n));
  $('#motivos').innerHTML = motivos.length
    ? `<div class="barras-h">${motivos.map(([k, n]) => `<span>${esc(nomeMotivo(k))}</span><div class="trilho" title="${esc(nomeMotivo(k))}: ${n}"><span style="width:${100 * n / maxM}%"></span></div><span class="dado">${num(n)}</span>`).join('')}</div>`
    : '<p class="vazio">Todas as consultas foram entregues até agora.</p>';
  const vs = Object.entries(m.por_variante);
  $('#tempos').innerHTML = vs.length ? `<table><thead><tr><th>variante</th><th class="n">consultas</th><th class="n">entregues</th><th class="n">mediana</th><th class="n">p90</th><th class="n">máximo</th><th class="n">chamadas</th></tr></thead><tbody>${vs.map(([v, x]) =>
    `<tr><td>${esc(curtoVariante(v))}</td><td class="n">${num(x.n)}</td><td class="n">${pct(x.entregues / x.n)}</td><td class="n">${segundos(x.segundos_mediana)}</td><td class="n">${segundos(x.segundos_p90)}</td><td class="n">${segundos(x.segundos_max)}</td><td class="n">${num(x.chamadas)}</td></tr>`).join('')}</tbody></table>
    <p class="nota">p90: 9 em cada 10 consultas levaram até esse tempo.</p>` : '<p class="vazio">Sem consultas ainda.</p>';
  desenharS(m.consistencia);
  desenharEtapas(m.etapas || {});
  const c = e.camadas;
  const paginas = LIN ? (LIN.arquivos.find(a => a.id === 'bronze/paginas.jsonl') || {}).linhas : null;
  const porArquivo = LIN ? LIN.fontes.map(f => `${esc(f.nome)}: ${num(f.paginas)}`).join(' · ') : '';
  const dimensao = LIN && LIN.parametros ? LIN.parametros.dimensao : null;
  const etapa = (id, nome, papel, valor, faz, para, extra = '') =>
    `<li class="etapa-camada" data-camada="${id}"><details${CAMADAS_ABERTAS.has(id) ? ' open' : ''}><summary><span class="funcao">${papel}</span><h4>${nome}</h4><span class="v">${valor}</span></summary><p class="faz">${faz}</p><p class="para">${para}</p>${extra}</details></li>`;
  $('#camadas').innerHTML = `<ol class="fluxo-camadas">
    ${etapa('landing', 'Landing', 'Captura', `${num(c.fontes)} arquivos`, 'Guarda cada arquivo exatamente como a fonte o publicou (PDF ou página HTML), sem nenhuma alteração.', 'Para provar o que foi lido: se a fonte mudar, a versão usada continua aqui.')}
    ${etapa('bronze', 'Bronze', 'Extração', paginas ? `${num(paginas)} páginas no total, somando os ${num(c.fontes)} arquivos` : `${num(c.fontes)} textos`, 'Extrai o texto de cada arquivo, página por página, e registra a procedência: de onde veio, quando foi conferido e a impressão digital do arquivo (o SHA-256).', 'Para ligar cada resposta ao arquivo exato de onde ela saiu.', porArquivo ? `<p class="por-arquivo">${porArquivo}</p>` : '')}
    ${etapa('silver', 'Silver', 'Padronização', `${num(c.unidades)} unidades`, 'Divide o texto em unidades (um artigo, uma pergunta e a resposta, uma seção), todas com os mesmos campos: fonte, título, texto e vigência.', 'Para que a busca compare trechos comparáveis.')}
    ${etapa('quarentena', 'Em quarentena', 'Portão de publicação', `${num(c.quarentena)} ${c.quarentena === 1 ? 'retida' : 'retidas'}`, `Retém as unidades que não podem servir de resposta: ${num(c.unidades)} − ${num(c.quarentena)} = ${num(c.publicadas)} seguem para a gold.`, 'Para que a busca nunca encontre um trecho revogado, ilegível, duplicado ou curto demais.',
      `<ul class="retidas">${e.quarentena.map(q => `<li><b>${esc(q.nome_fonte || q.id)}${q.titulo ? `, ${esc(q.titulo)}` : ''}</b>: ${esc(RETIDA[q.motivo] || q.motivo)}</li>`).join('')}</ul>`)}
    ${etapa('gold', 'Gold', 'Publicação', `${num(c.publicadas)} publicadas`, 'As unidades aprovadas, cada uma com a vigência e a procedência.', 'É o que a Lastrea pode citar: a busca só enxerga estas.')}
    ${etapa('serving', 'Serving', 'Consulta', `${num(c.publicadas)} indexadas`, `O índice de busca sobre as publicadas: por palavras (BM25) e por significado (vetores${dimensao ? ` de ${num(dimensao)} números` : ''}, do modelo ${esc(e.parametros.embeddings)}).`, 'Para achar, em milissegundos, os trechos que respondem a cada pergunta.')}
  </ol>`;
  pintarBotaoCamadas();
  desenharServing(e);
  const p = e.parametros;
  $('#parametros').innerHTML = `<table><tbody>
    <tr><td>modo</td><td>${esc(e.modo)}</td></tr><tr><td>modelo</td><td class="dado">${esc(p.modelo)}</td></tr>
    <tr><td>embeddings</td><td class="dado">${esc(p.embeddings)}</td></tr><tr><td>τ (limiar da consistência)</td><td>${num(p.tau)}</td></tr>
    <tr><td>amostras (M)</td><td>${p.amostras}</td></tr><tr><td>trechos achados (k)</td><td>${p.trechos}</td></tr><tr><td>só CPU</td><td>${p.so_cpu ? 'sim' : 'não'}</td></tr></tbody></table>`;
  $('#variantes').innerHTML = `<table><thead><tr><th>no seletor do chat</th><th>busca</th><th>controles</th></tr></thead><tbody>${e.variantes.map(v =>
    `<tr><td>${esc(v.nome)}<br><span class="nada">${esc(v.descricao)}</span></td><td class="dado">${esc(v.busca)}</td><td>${v.controles.length ? v.controles.map(c => esc(nomeControle(c))).join(', ') : 'nenhum'}</td></tr>`).join('')}</tbody></table>`;
  $('#algoritmos').innerHTML = `<table><thead><tr><th>tipo</th><th>nome</th><th>o que faz</th></tr></thead><tbody>${[
    ...Object.entries(e.buscas).map(([n, d]) => ['busca', n, d]), ...Object.entries(e.controles).map(([n, d]) => ['controle', n, d])].map(([t, n, d]) =>
    `<tr><td>${t}</td><td class="dado">${esc(n)}</td><td>${esc(d)}</td></tr>`).join('')}</tbody></table>`;
}

// ======================================================================================================
// O Início (doc 27, seção 6.2): a página de relatório. "Hoje" é o dia de quem olha: a 0h00 no fuso do navegador,
// mandada à API com o fuso (o registro grava em UTC; sem o fuso, às 22h em Brasília já seria amanhã em UTC).
// ======================================================================================================
let HOJE = null;            // /admin/metricas?desde=<a 0h00 de hoje, com o fuso>
const dois = n => String(n).padStart(2, '0');
const DIAS = ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'];
function inicioDoDia(agora = new Date()) {
  const meia = new Date(agora.getFullYear(), agora.getMonth(), agora.getDate());   // a 0h00 de hoje, no fuso local
  const fuso = -meia.getTimezoneOffset(), a = Math.abs(fuso);                      // em minutos: Brasília = −180
  return `${meia.getFullYear()}-${dois(meia.getMonth() + 1)}-${dois(meia.getDate())}T00:00:00${fuso >= 0 ? '+' : '-'}${dois(Math.floor(a / 60))}:${dois(a % 60)}`;
}
const horaCurta = d => `${dois(d.getHours())}h${dois(d.getMinutes())}`;                     // 14h31
const diaCurto = d => `${DIAS[d.getDay()]} ${dois(d.getDate())}/${dois(d.getMonth() + 1)}`;   // sáb 07/11
function dataSo(iso) { const [a, m, d] = String(iso).split('-').map(Number); return new Date(a, m - 1, d); }   // "2026-11-25", no fuso local
function duracao(s) {                                       // 112 -> "1 min 52 s"; 8.4 -> "8,4 s"
  if (s === null || s === undefined) return '—';
  if (s < 59.5) return `${num(s, s < 10 ? 1 : 0)} s`;
  const t = Math.round(s);
  return `${Math.floor(t / 60)} min ${t % 60} s`;
}
const vezes = (n, um, varios) => n === 1 ? um : varios.replace('#', num(n));
const ORDEM_ONDE = ['fontes', 'portoes', 'camadas', 'servicos', 'visao', 'consultas'];   // da origem para a entrega
const posicao = onde => { const i = ORDEM_ONDE.indexOf(onde); return i < 0 ? ORDEM_ONDE.length : i; };
const COR_LIVRO = { 'RFB-IRPF': '#2C5638', FGC: '#22477A', TD: '#145450', 'B3-TD': '#463772' };   // a lombada de cada fonte
const DONO_CURTO = { 'RFB-IRPF': 'Receita Federal', FGC: 'FGC', TD: 'Tesouro Nacional', 'B3-TD': 'B3' };   // o nome inteiro fica na dica
const maiuscula = s => String(s).charAt(0).toUpperCase() + String(s).slice(1);
async function atualizarHoje() {
  if (!TOKEN) return;
  try { HOJE = await pedir('/admin/metricas?desde=' + encodeURIComponent(inicioDoDia())); desenharInicio(); }
  catch (e) { /* a próxima volta tenta de novo */ }
}
function desenharInicio() {
  const agora = new Date(), h = HOJE, s = SAUDE;
  $('#inicio-quando').textContent = `${agora.toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}, às ${horaCurta(agora)}`;
  if (!h || !s) return;                                     // o título espera as consultas de hoje e os alertas
  const alertas = [...s.alertas].sort((a, b) => posicao(a.onde) - posicao(b.onde) || (b.nivel === 'crítico') - (a.nivel === 'crítico'));
  const consultas = h.total === 0 ? 'Nenhuma consulta hoje' : vezes(h.total, '1 consulta hoje', '# consultas hoje');
  const coisas = alertas.length === 0 ? 'nada para conferir' : vezes(alertas.length, 'uma coisa para você conferir', '# coisas para você conferir');
  $('#inicio-titulo').textContent = `${consultas}, e ${coisas}.`;
  // o resumo em prosa: as que saíram, as que a base não cobre, as barradas; e se os dados estão em ordem
  const semBase = h.motivos.nao_consta || 0, falhas = h.motivos.falha_tecnica || 0, barradas = h.nao_encontrei - semBase;
  const resumo = [];
  if (h.total === 0) resumo.push('Ninguém perguntou ainda hoje. Os dias anteriores estão na visão geral.');
  else {
    resumo.push(`${h.entregues === 0 ? 'Nenhuma resposta saiu com a fonte' : vezes(h.entregues, '1 resposta saiu com a fonte', '# respostas saíram com a fonte')}${semBase ? `, e ${vezes(semBase, '1 disse, como devia, que a base não trata do assunto', '# disseram, como deviam, que a base não trata do assunto')}` : ''}.`);
    if (barradas) resumo.push(vezes(barradas, 'Outra não chegou a quem perguntou', 'Outras # não chegaram a quem perguntou') + (falhas ? ` (${vezes(falhas, '1 por uma falha técnica', '# por falha técnica')}; as demais, barradas por um portão).` : ', barradas por um portão antes da entrega.'));
  }
  const falhouVerificacao = s.verificacoes.filter(v => !v.ok).length, fontesPedem = s.ficha.filter(f => f.situacao !== 'em dia').length;
  resumo.push(falhouVerificacao ? vezes(falhouVerificacao, 'Uma verificação dos dados falhou.', '# verificações dos dados falharam.')
    : fontesPedem ? `Os dados passaram nas verificações, e ${vezes(fontesPedem, 'uma fonte pede', '# fontes pedem')} revisão.`
    : 'Da captura à publicação, os dados estão em ordem.');
  $('#inicio-resumo').textContent = resumo.join(' ');
  // o que fazer, em ordem: cada alerta com a ação e os detalhes técnicos (recolhidos)
  $('#inicio-nada').hidden = alertas.length > 0;
  $('#inicio-fazer').innerHTML = alertas.map((a, i) => {
    const critico = a.nivel === 'crítico', d = a.diagnostico;
    const ver = `<div class="acoes">${a.onde && NOME_PARTE[a.onde] ? `<button type="button" class="b principal" data-ir="${esc(a.onde)}">Ver em ${esc(NOME_PARTE[a.onde])}</button>` : ''}<button type="button" class="b" data-verificar>Verificar novamente</button></div>`;
    return `<li data-onde="${esc(a.onde)}" class="${critico ? 'critico' : 'atencao'}"><span class="ordem" aria-hidden="true">${i + 1}</span><div>
      <h3>${esc(maiuscula(a.titulo))} <span class="nivel">${critico ? '✗ crítico' : '! atenção'}</span></h3>
      <p>${esc(maiuscula(a.detalhe))}</p>${a.impacto ? `<p class="impacto">Impacto: ${esc(minuscula(a.impacto))}</p>` : ''}${ver}
      <details><summary>Detalhes técnicos</summary><dl>
        ${d ? `<dt>Causa provável</dt><dd>${esc(maiuscula(d.causa))}</dd><dt>O que fazer</dt><dd>${esc(maiuscula(d.sugestao))}</dd><dt>Como confirmar</dt><dd>${esc(maiuscula(d.evidencia))}</dd>` : ''}
        <dt>Onde olhar</dt><dd>${esc(NOME_PARTE[a.onde] || a.onde || '—')}</dd><dt>Gravidade</dt><dd>${critico ? 'crítico: algo deixou de funcionar' : 'atenção: funciona, mas pede um olhar'}</dd>
      </dl></details></div></li>`;
  }).join('');
  // a estante: cada fonte é um livro; a que pede atenção sobe e ganha uma etiqueta (sem contorno vermelho)
  $('#estante').innerHTML = s.ficha.map(f => {
    const ate = f.revisar_ate ? diaCurto(dataSo(f.revisar_ate)) : '';
    const [etiqueta, classe, rodape] = {
      'vencida': [`✗ vencida desde ${ate}`, 'vencida', 'conferir a vigência no site'],
      'revisar em breve': [`! revisar até ${ate}`, 'revisar', vezes(f.faltam_dias, 'falta 1 dia', 'faltam # dias')],
      'sem regra': ['– sem prazo de revisão', 'sem-regra', 'a política não diz quando revisar'],
    }[f.situacao] || ['', '', `✓ em dia até ${ate}`];
    return `<div class="lugar">${etiqueta ? `<span class="etiqueta ${classe}">${esc(etiqueta)}</span>` : ''}<button type="button" class="livro${etiqueta ? ' alto' : ''}" data-ir="fontes" style="--cor-livro:${COR_LIVRO[f.fonte] || '#2A3442'}" title="${esc(f.nome)}, de ${esc(f.dono || f.fonte)}: ${esc(f.situacao)}${f.revisar_ate ? ` (revisar até ${ate}, 23h59)` : ''}"><span class="dono">${esc(DONO_CURTO[f.fonte] || f.dono || f.fonte)}</span><span class="titulo-livro">${esc(f.nome)}</span><span class="rodape">${esc(rodape)}</span></button></div>`;
  }).join('');
  // os números do dia (a janela: da 0h00 até agora, com a data)
  $('#inicio-janela').textContent = `${diaCurto(agora)}, das 00h00 às ${horaCurta(agora)}`;
  $('#inicio-numeros tbody').innerHTML = [
    [`Consultas, de ${vezes(h.pessoas, '1 pessoa', '# pessoas')}`, num(h.total)],
    ['Entregues com a fonte', num(h.entregues)],
    [falhas ? 'Barradas ou com falha técnica' : 'Barradas antes de chegar', num(barradas)],
    ['Sem base na fonte', num(semBase)],
    ['Tempo por consulta, a mediana', duracao(h.segundos_mediana)],
  ].map(([r, v]) => `<tr><td>${esc(r)}</td><td class="n">${esc(v)}</td></tr>`).join('');
  const chat = COMPONENTES && COMPONENTES.chat && COMPONENTES.chat.endereco;
  $('#abrir-chat').hidden = !chat;
  if (chat) $('#abrir-chat').href = chat;
}

// ======================================================================================================
// Observabilidade e governança (23/10): os alertas, o tempo de cada etapa, o retorno dos usuários e a parte 5
// ======================================================================================================
function htmlAlertas(lista, aqui) {
  if (!lista.length) return `<div class="alerta tudo-ok"><span class="nivel">tudo certo</span><b>Nada pede atenção agora.</b><span class="nada">Os componentes, as verificações dos dados, a vigência das fontes e as últimas consultas estão dentro dos limites da política de dados.</span></div>`;
  return lista.map(a => {
    const critico = a.nivel === 'crítico';
    const ver = a.onde && a.onde !== aqui ? `<button type="button" class="link" data-ir="${esc(a.onde)}">ver em ${esc(NOME_PARTE[a.onde] || a.onde)}</button>` : '';
    return `<div class="alerta ${critico ? 'critico' : 'atencao'}" role="${critico ? 'alert' : 'status'}"><span class="nivel">${critico ? '✗ crítico' : '! atenção'}</span><b>${esc(maiuscula(a.titulo))}</b><span>${esc(a.detalhe)}</span>${a.impacto ? `<span class="impacto">Impacto: ${esc(minuscula(a.impacto))}</span>` : ''}${a.diagnostico ? `<span class="sugestao">Sugestão: ${esc(a.diagnostico.sugestao)} (evidência: ${esc(a.diagnostico.evidencia)}).</span>` : ''}<span class="resolver"><button type="button" class="b pequeno" data-verificar>Verificar novamente</button>${ver}</span></div>`;
  }).join('');
}
function desenharAlertas() {
  if (!SAUDE) return;
  $('#alertas').innerHTML = htmlAlertas(SAUDE.alertas, 'visao');
}
const ETAPAS = [['busca', 'busca dos trechos'], ['gulosa', 'resposta gulosa'], ['amostras', 'amostras (C)'], ['controles', 'controles']];
function desenharEtapas(etapas) {
  const vs = Object.keys(etapas);
  if (!vs.length) { $('#etapas').innerHTML = '<p class="vazio">As consultas gravadas a partir de 23/10/2026 trazem o tempo de cada etapa; ainda não há nenhuma.</p>'; return; }
  const legenda = `<div class="legenda" style="padding:0 0 8px">${ETAPAS.map(([, rot], i) => `<span><i class="e${i + 1}"></i>${esc(rot)}</span>`).join('')}</div>`;
  const linhas = vs.map(v => {
    const x = etapas[v];
    const pilha = ETAPAS.filter(([k]) => x[k] && x[k].fracao > 0).map(([k, rot]) => {
      const i = ETAPAS.findIndex(e => e[0] === k) + 1;
      return `<span class="e${i}" style="width:${100 * x[k].fracao}%" title="${esc(rot)}: ${pct(x[k].fracao)} do tempo"></span>`;
    }).join('');
    const celulas = ETAPAS.map(([k]) => x[k] ? `<td class="n">${segundos(x[k].mediana)}<br><span class="nada">${pct(x[k].fracao)}</span></td>` : '<td class="n nada">—</td>').join('');
    return `<tr><td>${esc(curtoVariante(v))}</td><td style="min-width:140px"><div class="pilha-etapas">${pilha}</div></td>${celulas}</tr>`;
  }).join('');
  $('#etapas').innerHTML = legenda + `<table><thead><tr><th>variante</th><th>parte do tempo</th>${ETAPAS.map(([, r]) => `<th class="n">${esc(r)}</th>`).join('')}</tr></thead><tbody>${linhas}</tbody></table>
    <p class="nada" style="margin-top:8px">Cada célula: a mediana da etapa e quanto do tempo total ela ocupa. Na CPU, quase todo o tempo é o modelo (a gulosa e as 5 amostras); a busca e os controles levam milissegundos.${ESTADO && ESTADO.modo === 'reprodução' ? ' No modo de demonstração, o modelo não é chamado: os tempos não valem.' : ''}</p>`;
}
function desenharRetorno() {
  const r = RETORNO;
  if (!r) return;
  if (!r.total) { $('#retorno').innerHTML = '<p class="vazio">Ninguém avaliou uma resposta ainda. No chat, cada resposta tem os botões de avaliação positiva e negativa; uma negativa é uma candidata a erro: confira a resposta na fonte e, se for erro, corrija a base.</p>'; return; }
  const vs = Object.entries(r.por_variante);
  $('#retorno').innerHTML = `<div class="barras-h">${vs.map(([v, x]) => {
      const n = x.positivas + x.negativas;
      return `<span>${esc(curtoVariante(v))}</span><div class="trilho duplo" title="${x.positivas} positivas e ${x.negativas} negativas"><span class="s1" style="width:${100 * x.positivas / n}%"></span><span class="s2" style="width:${100 * x.negativas / n}%"></span></div><span class="dado">${x.positivas} positivas · ${x.negativas} negativas</span>`;
    }).join('')}</div>
    <div class="rolagem" style="margin-top:10px"><table><thead><tr><th>avaliação</th><th>quando</th><th>motivo e comentário</th><th>consulta</th></tr></thead><tbody>${r.ultimas.slice(0, 8).map(a =>
      `<tr><td>${a.nota > 0 ? 'positiva' : 'negativa'}</td><td style="white-space:nowrap">${esc(quando(a.em))}</td><td>${esc([a.motivo, a.comentario].filter(Boolean).join(' · ') || '—')}</td><td>${a.consulta ? `<button type="button" class="link" data-consulta="${a.consulta}">#${a.consulta} na linhagem</button>${a.ambigua ? ' <span class="nada" title="Mais de uma consulta produziu este mesmo texto: esta é a mais provável (a de quem avaliou, a mais recente antes da avaliação).">provável</span>' : ''}` : '<span class="nada">não achada</span>'}</td></tr>`).join('')}</tbody></table></div>`;
}
function desenharGovernanca() {
  const g = SAUDE;
  if (!g) return;
  const SIT = { 'em dia': true, 'revisar em breve': null, vencida: false };
  $('#ficha-fontes').innerHTML = `<table><thead><tr><th>fonte</th><th>dono</th><th>classificação</th><th>recorte</th><th>vigência conferida</th><th>revisar até</th><th>situação</th><th>SHA-256</th></tr></thead><tbody>${g.ficha.map(f =>
    `<tr><td><span class="dado">${esc(f.fonte)}</span><br><span class="nada">${esc(f.nome)}</span></td><td>${esc(f.dono)}</td><td>${esc(f.classificacao)}</td><td>${esc(f.recorte)}</td><td style="white-space:nowrap">${esc(f.conferida_em || '—')}</td><td style="white-space:nowrap">${esc(f.revisar_ate || '—')}<br><span class="nada">a cada ${num(f.revisar_a_cada_dias)} dias</span></td><td>${pilula(SIT[f.situacao], f.situacao, f.por_que)}</td><td class="dado" title="${esc(f.sha256)}">${esc((f.sha256 || '').slice(0, 12))}…</td></tr>`).join('')}</tbody></table>`;
  const ok = g.verificacoes.filter(v => v.ok).length;
  const nv = g.verificacoes.length;
  $('#verificacoes').innerHTML = `<p class="contexto">Os portões são testes automáticos que conferem cada camada inteira antes de ela ser servida: por exemplo, se o SHA-256 de cada arquivo é o registrado e se as publicadas somadas às retidas dão a silver. São diferentes da quarentena: a quarentena retém unidades uma a uma; os portões aprovam ou reprovam a camada toda.</p>
    <p style="margin-bottom:8px">${veredito(ok === nv, `${ok} de ${nv} verificações aprovadas`, `${nv - ok} de ${nv} verificações reprovadas`)}</p>
    <table><thead><tr><th>camada</th><th>o que se confere</th><th></th><th>resultado</th></tr></thead><tbody>${g.verificacoes.map(v =>
    `<tr><td>${esc(v.camada)}</td><td>${esc(v.nome)}</td><td>${pilula(v.ok, v.ok ? 'ok' : 'falhou')}</td><td class="dado">${esc(v.detalhe)}${v.diagnostico ? `<br><span class="sugestao">Sugestão: ${esc(v.diagnostico.sugestao)}</span>` : ''}</td></tr>`).join('')}</tbody></table>`;
  const r = g.retencao;
  $('#retencao').innerHTML = `<p>O registro guarda cada consulta por <b>${num(r.dias)} dias</b> (a política diz para quê: auditar cada resposta e melhorar a base). Hoje, <b>${num(r.passaram)}</b> de ${num(r.total)} passaram do prazo (feitas antes de ${esc(r.antes_de.slice(0, 10))}).</p>
    ${r.passaram ? (confirmandoRetencao
      ? `<p class="confirmar">Apagar as ${num(r.passaram)} consultas antigas? Não se desfaz. <button type="button" class="b pequeno perigo" data-retencao-sim>Apagar</button><button type="button" class="b pequeno" data-retencao-nao>Cancelar</button></p>`
      : `<p><button type="button" class="b perigo" data-retencao>Aplicar a retenção…</button></p>`) : '<p class="nada">Nada a apagar.</p>'}
    <p class="nada">Nada é apagado sozinho: o administrador aplica, e a trilha de auditoria guarda quando e quantas.</p>`;
  const pol = g.politica, lim = pol.alertas;
  $('#politica').innerHTML = `<p>Versão ${esc(pol.versao)}, de ${esc(pol.atualizada_em)}. Curadoria: <b>${esc(pol.curadoria.responsavel)}</b>, ${esc(pol.curadoria.papel)}.</p>
    <p><b>O log estruturado</b>, um evento JSON por consulta: <span class="dado">${esc(g.eventos.arquivo)}</span>${g.eventos.existe ? '' : ' <span class="nada">(ainda vazio)</span>'}. Quem perguntou: ${esc(pol.eventos.pessoa)}.</p>
    <p><b>Os limites dos alertas</b> (nas últimas ${num(lim.ultimas_consultas)} consultas): "não encontrei" acima de ${pct(lim.nao_encontrei_max)}; p90 do artefato acima de ${num(lim.p90_artefato_s)} s; ${num(lim.falhas_tecnicas_critico)} falhas técnicas é crítico; avaliações negativas acima de ${pct(lim.avaliacoes_negativas_max)}; aviso ${num(lim.fonte_revisar_aviso_dias)} dias antes de uma fonte vencer.</p>
    <p>As métricas para uma ferramenta de monitoramento estão em <b>Operação › Serviços</b>.</p>`;
}
let confirmandoRetencao = false;
async function atualizarSaude() {
  if (!TOKEN) return;
  try {
    [SAUDE, RETORNO] = await Promise.all([pedir('/admin/saude'), pedir('/admin/avaliacoes')]);
    desenharAlertas(); desenharRetorno(); desenharGovernanca(); desenharInicio();
  } catch (e) { if (!(e instanceof NaoAutorizado)) $('#alertas').innerHTML = `<p class="erro">Os alertas não carregaram: ${esc(e.message)}</p>`; }
}
async function carregarAuditoria() {
  try {
    const acoes = (await pedir('/admin/auditoria?n=50')).acoes;
    const NOME = { entrada: 'entrou no painel', entrada_recusada: 'entrada recusada', senha_provisoria: 'gerou senha provisória', exportar: 'exportou os dados', apagar: 'apagou os dados', retencao: 'aplicou a retenção' };
    $('#auditoria').innerHTML = acoes.length ? `<table><thead><tr><th>quando</th><th>quem</th><th>o quê</th><th>de quem</th><th>detalhe</th></tr></thead><tbody>${acoes.map(a =>
      `<tr><td style="white-space:nowrap">${esc(quando(a.em))}</td><td class="dado">${esc(a.quem)}</td><td>${a.acao === 'entrada_recusada' ? '<span class="nao">entrada recusada</span>' : esc(NOME[a.acao] || a.acao)}</td><td class="dado">${esc(a.alvo || '')}</td><td class="nada">${esc(Object.entries(a.detalhe || {}).map(([k, v]) => `${k}: ${v}`).join(', '))}</td></tr>`).join('')}</tbody></table>
      <p class="nada" style="margin-top:8px">As 50 mais recentes. A trilha não é apagada pela retenção; quem teve os dados apagados aparece só pelo pseudônimo (<span class="dado">pessoa:…</span>).</p>` : '<p class="vazio">Nada registrado ainda.</p>';
  } catch (e) { if (!(e instanceof NaoAutorizado)) $('#auditoria').innerHTML = `<p class="erro">${esc(e.message)}</p>`; }
}
function baixar(nome, texto) {
  const url = URL.createObjectURL(new Blob([texto], { type: 'application/json' }));
  const a = document.createElement('a');
  a.href = url; a.download = nome; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}
function emailTitular() {
  const email = $('#titular-email').value.trim().toLowerCase();
  if (!/^[^@\s]+@[^@\s]+$/.test(email)) { $('#titular-resultado').innerHTML = '<p class="erro">Escreva um e-mail, como nome@exemplo.com.</p>'; $('#titular-email').focus(); return null; }
  return email;
}
$('#titular-exportar').addEventListener('click', async () => {
  const email = emailTitular(); if (!email) return;
  try {
    const r = await pedir('/admin/usuarios/exportar', { metodo: 'POST', corpo: { email } });
    baixar(`lastrea-dados-${email.replace(/[^a-z0-9]+/g, '-')}.json`, JSON.stringify(r, null, 2));
    $('#titular-resultado').innerHTML = `<p>${veredito(true, 'exportado')} ${num(r.consultas.length)} ${r.consultas.length === 1 ? 'consulta' : 'consultas'} de ${esc(email)}, no arquivo baixado. Entregue-o à pessoa por um canal seguro.</p>`;
    carregarAuditoria();
  } catch (e) { if (!(e instanceof NaoAutorizado)) $('#titular-resultado').innerHTML = `<p class="erro">${esc(e.message)}</p>`; }
});
$('#titular-apagar').addEventListener('click', async () => {
  const email = emailTitular(); if (!email) return;
  try {
    const r = await pedir('/admin/usuarios/apagar', { metodo: 'POST', corpo: { email } });     // sem confirmar: só conta
    $('#titular-resultado').innerHTML = r.seriam_apagadas
      ? `<p class="confirmar">Apagar as ${num(r.seriam_apagadas)} ${r.seriam_apagadas === 1 ? 'consulta' : 'consultas'} de <b>${esc(email)}</b>? Não se desfaz (exporte antes, se a pessoa pediu uma cópia). <button type="button" class="b pequeno perigo" data-apagar-sim="${esc(email)}">Apagar</button><button type="button" class="b pequeno" data-apagar-nao>Cancelar</button></p>`
      : `<p class="nada">Nenhuma consulta de ${esc(email)} no registro: nada a apagar.</p>`;
  } catch (e) { if (!(e instanceof NaoAutorizado)) $('#titular-resultado').innerHTML = `<p class="erro">${esc(e.message)}</p>`; }
});
$('#form-titular').addEventListener('submit', ev => ev.preventDefault());
async function apagarTitular(email) {
  try {
    const r = await pedir('/admin/usuarios/apagar', { metodo: 'POST', corpo: { email, confirmar: true } });
    $('#titular-resultado').innerHTML = `<p>${veredito(true, 'apagado')} ${num(r.apagadas)} ${r.apagadas === 1 ? 'consulta' : 'consultas'} de ${esc(email)}. Na trilha de auditoria, a pessoa agora aparece só pelo pseudônimo.</p>${r.aviso ? `<p class="nada">${esc(r.aviso)}</p>` : ''}`;
    await recarregarDados();
  } catch (e) { if (!(e instanceof NaoAutorizado)) $('#titular-resultado').innerHTML = `<p class="erro">${esc(e.message)}</p>`; }
}
async function aplicarRetencao() {
  try {
    const r = await pedir('/admin/retencao', { metodo: 'POST', corpo: { aplicar: true } });
    aviso(`Retenção aplicada: ${r.apagadas} ${r.apagadas === 1 ? 'consulta apagada' : 'consultas apagadas'}.`);
    await recarregarDados();
  } catch (e) { if (!(e instanceof NaoAutorizado)) aviso(e.message); }
}
async function recarregarDados() {         // depois de apagar: o registro mudou, então tudo o que vem dele é refeito
  [METRICAS, CONSULTAS] = await Promise.all([pedir('/admin/metricas'), pedir('/admin/consultas?n=200').then(r => r.consultas)]);
  desenharVisao(); desenharConsultas(); preencherSeletorConsultas();
  if (!CONSULTA) { desenharFluxo(); detalheCaixa(selCaixa); }
  if (USUARIOS) carregarUsuarios();
  await atualizarSaude(); carregarAuditoria(); atualizarHoje();
}

// Gráficos pequenos em SVG: barras finas com o fim arredondado, uma folga de 2 px entre as partes de uma pilha,
// legenda sempre que há duas séries, a dica de cada barra ao passar o mouse e a tabela logo abaixo.
function legendaDuas(a, b) { return `<div class="legenda" style="padding:0 0 6px"><span><i class="s1"></i>${esc(a)}</span><span><i class="s2"></i>${esc(b)}</span></div>`; }
function barraArredondada(x, y, w, h, cls, dica) {
  if (h <= 0) return '';
  const r = Math.min(4, h, w / 2);                         // só a ponta de cima é arredondada; a base fica reta, no eixo
  return `<path class="${cls}" d="M${x},${y + h} V${y + r} Q${x},${y} ${x + r},${y} H${x + w - r} Q${x + w},${y} ${x + w},${y + r} V${y + h} Z"><title>${esc(dica)}</title></path>`;
}
function desenharDias(dias) {
  const alvo = $('#grafico-dias');
  if (!dias.length) { alvo.innerHTML = '<p class="vazio">Sem consultas ainda.</p>'; return; }
  // as duas barras de cada dia lado a lado (e não empilhadas), para comparar as entregues com as não entregues
  const ult = dias.slice(-21), W = Math.max(300, alvo.clientWidth || 600), H = 190, base = 160, topo = 18;
  const max = Math.max(1, ...ult.map(d => Math.max(d.entregues, d.n - d.entregues)));
  const passo = (W - 40) / ult.length, w = Math.min(22, passo * 0.32);
  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Consultas por dia: entregues e não entregues, lado a lado"><line class="eixo" x1="30" x2="${W - 6}" y1="${base}" y2="${base}"/>`;
  ult.forEach((d, i) => {
    const nao = d.n - d.entregues, x0 = 34 + i * passo + passo / 2 - w - 1, he = (base - topo) * d.entregues / max, hn = (base - topo) * nao / max;
    const dia = d.dia.split('-').reverse().slice(0, 2).join('/');
    if (he > 0) s += barraArredondada(x0, base - he, w, he, 's1', `${dia}: ${d.entregues} entregues`);
    if (hn > 0) s += barraArredondada(x0 + w + 2, base - hn, w, hn, 's2', `${dia}: ${nao} não entregues`);
    s += `<text x="${x0 + w + 1}" y="${base + 14}" text-anchor="middle">${dia}</text>`;
    if (d.entregues) s += `<text class="valor" x="${x0 + w / 2}" y="${base - he - 5}" text-anchor="middle">${d.entregues}</text>`;
    if (nao) s += `<text class="valor" x="${x0 + w * 1.5 + 2}" y="${base - hn - 5}" text-anchor="middle">${nao}</text>`;
  });
  alvo.innerHTML = legendaDuas('entregues', 'não entregues (barradas ou sem base)') + `<div class="grafico">${s}</svg></div>` +
    `<details style="margin-top:8px"><summary>ver em tabela</summary><div class="rolagem"><table><thead><tr><th>dia</th><th class="n">consultas</th><th class="n">entregues</th><th class="n">não entregues</th><th class="n">tempo total</th></tr></thead><tbody>${dias.map(d =>
      `<tr><td>${esc(d.dia.split('-').reverse().join('/'))}</td><td class="n">${d.n}</td><td class="n">${d.entregues}</td><td class="n">${d.n - d.entregues}</td><td class="n">${segundos(d.segundos)}</td></tr>`).join('')}</tbody></table></div></details>`;
}
function desenharS(linhas) {
  const alvo = $('#grafico-s');
  if (!linhas.length) { alvo.innerHTML = '<p class="vazio">Nenhuma consulta calculou a consistência ainda (só as variantes com a consistência, C, calculam).</p>'; return; }
  const valores = [0, 0.2, 0.4, 0.6, 0.8, 1].map(s => linhas.find(l => Math.abs(l.s - s) < 1e-9) || { s, entregues: 0, barradas: 0 });
  const W = Math.max(300, alvo.clientWidth || 420), H = 190, base = 160, topo = 18, max = Math.max(1, ...valores.map(v => Math.max(v.entregues, v.barradas)));
  const passo = (W - 40) / valores.length, w = Math.min(22, passo * 0.3);
  const tau = ESTADO ? ESTADO.parametros.tau : 0.4;
  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Distribuição da consistência s"><line class="eixo" x1="30" x2="${W - 6}" y1="${base}" y2="${base}"/>`;
  valores.forEach((v, i) => {
    const x0 = 34 + i * passo + passo / 2 - w - 1, he = (base - topo) * v.entregues / max, hb = (base - topo) * v.barradas / max;
    s += barraArredondada(x0, base - he, w, he, 's1', `s = ${num(v.s)}: ${v.entregues} entregues`);
    s += barraArredondada(x0 + w + 2, base - hb, w, hb, 's2', `s = ${num(v.s)}: ${v.barradas} barradas`);
    s += `<text x="${x0 + w + 1}" y="${base + 14}" text-anchor="middle">${num(v.s)}${Math.abs(v.s - tau) < 1e-9 ? ' = τ' : ''}</text>`;
    if (v.entregues) s += `<text class="valor" x="${x0 + w / 2}" y="${base - he - 5}" text-anchor="middle">${v.entregues}</text>`;
    if (v.barradas) s += `<text class="valor" x="${x0 + w + 2 + w / 2}" y="${base - hb - 5}" text-anchor="middle">${v.barradas}</text>`;
  });
  alvo.innerHTML = legendaDuas('entregues', 'barradas') + `<div class="grafico">${s}</svg></div>
    <p class="nada" style="margin-top:6px">s = fração das 5 amostras que repetem o valor da gulosa; passa se s ≥ τ = ${num(tau)}. Concordar não é acertar: um erro que se repete nas 5 amostras também tem s = 1.</p>`;
}

// ======================================================================================================
// O fluxo de uma pergunta: o fluxograma com os números do registro, e o passo a passo de uma consulta
// ======================================================================================================
const FL = { larg: 1010, alt: 846, x: 272, w: 392, h: 64, passo: 92 };
const ORDEM = ['chat', 'api', 'busca', 'contexto', 'gulosa', 'validacao', 'consistencia', 'entrega', 'registro'];
const CAIXA = {};
ORDEM.forEach((id, i) => { CAIXA[id] = { x: FL.x, y: 16 + i * FL.passo, w: FL.w, h: FL.h }; });
CAIXA.naoencontrei = { x: 744, y: CAIXA.gulosa.y, w: 252, h: CAIXA.consistencia.y + FL.h - CAIXA.gulosa.y };
['landing', 'bronze', 'silver', 'gold', 'indice'].forEach((id, i) => { CAIXA[id] = { x: 18, y: 92 + i * 66, w: 218, h: 50 }; });
const TEXTO = {
  chat: ['1. A pergunta, no chat', 'o usuário comum, no Open WebUI (127.0.0.1:3000)'],
  api: ['2. A API da Lastrea', 'confere a chave e usa a variante escolhida no seletor'],
  busca: ['3. Busca híbrida', 'BM25 + densa (bge-m3), fundidas pela posição (RRF)'],
  contexto: ['4. Contexto', '5 achadas + vizinhas da seção, até 6.000 caracteres'],
  gulosa: ['5. Resposta gulosa', 'qwen2.5:3b, temperatura 0: o valor e o trecho citado'],
  validacao: ['6. Validação (V)', 'V1 formato · V2 citação existe · V3 valor no trecho'],
  consistencia: ['7. Consistência (C)', '5 amostras (T = 0,7); passa se s ≥ τ'],
  entrega: ['8. Entrega, com a fonte', 'o valor, a fonte com o link e a frase do trecho'],
  registro: ['9. Registro', 'cada consulta no SQLite, com o valor barrado'],
  naoencontrei: ['Não encontrei', 'o motivo, sem o valor barrado'],
  landing: ['Landing', '4 arquivos, como vieram'],
  bronze: ['Bronze', 'manifesto (SHA-256) e texto'],
  silver: ['Silver', '112 unidades, esquema único'],
  gold: ['Gold', '110 publicadas · 2 na quarentena'],
  indice: ['Serving: o índice', 'BM25 e vetores (1.024)'],
};
const EXPLICA = {
  chat: { codigo: 'plataforma/chat/ (configuração) · plataforma/api/app.py (POST /v1/chat/completions)',
    texto: () => `<p>O usuário comum pergunta no Open WebUI. Cada variante da base aparece como um "modelo" no seletor; escolher dois põe as respostas lado a lado. O chat manda a pergunta à API no padrão da OpenAI, com a chave da API e o e-mail de quem perguntou (é assim que o registro sabe quem foi).</p><p>A base responde só à última mensagem: cada pergunta é independente.</p>` },
  api: { codigo: 'plataforma/api/app.py, consultar()',
    texto: () => `<p>A API confere a chave (ela guarda só o hash SHA-256), pega a última mensagem do usuário, responde sem chamar o modelo às tarefas de fundo do Open WebUI (as perguntas que começam por "### Task") e passa a pergunta ao caminho de resposta da variante escolhida.</p><p>Uma consulta por vez: o Ollama na CPU atende uma chamada por vez, e duas consultas intercaladas atrasariam as duas.</p>` },
  busca: { codigo: 'plataforma/servico/busca/hibrida_rrf.py → pesquisa/estudo1/base.py, Indice.buscar',
    texto: () => `<p>Duas buscas, fundidas. A <b>BM25</b> (k₁ = 1,2; b = 0,75) acha os termos exatos da pergunta, pesados pela raridade. A <b>densa</b> transforma a pergunta em um vetor (bge-m3, 1.024 números) e acha as unidades de sentido parecido, mesmo com outras palavras. A <b>RRF</b> junta as duas listas pela posição, porque as notas das duas não têm a mesma escala:</p><div class="formula">RRF(u) = Σ 1/(60 + posição de u em cada lista)</div><p>Saem os 20 ids mais bem colocados.</p>` },
  contexto: { codigo: 'plataforma/servico/resposta/responder.py (passo 2) → Indice.expandir',
    texto: () => `<p>Entram as ${ESTADO ? ESTADO.parametros.trechos : 5} primeiras da busca (as <b>achadas</b>) e, se couber em 6.000 caracteres, a <b>vizinha</b> de cada uma, a unidade seguinte da mesma seção: a regra costuma continuar no parágrafo seguinte.</p><p>Os trechos recebem rótulos curtos, T1, T2…: o modelo cita o rótulo, e um modelo de 3 bilhões de parâmetros copia "T2" sem errar.</p>` },
  gulosa: { codigo: 'plataforma/servico/resposta/responder.py (passo 3) → base.montar_chamada',
    texto: () => `<p>O modelo (${esc(ESTADO ? ESTADO.parametros.modelo : 'qwen2.5:3b')}, só na CPU) lê a instrução, a pergunta e os trechos e devolve um JSON que o motor obriga: o estado (RESPONDE ou NAO_CONSTA), a resposta (até 60 caracteres) e o rótulo do trecho citado.</p><p>Temperatura 0 e semente 2026: ele escolhe sempre o token mais provável. É a resposta que o usuário recebe, se passar nos controles. Se ele se abstém, a decisão está tomada: "não encontrei".</p>` },
  validacao: { codigo: 'plataforma/portoes/entrega/validacao.py → base.validar',
    texto: () => `<p>V, a validação estrutural. Reprova pela primeira regra violada:</p><ul><li><b>V1, formato:</b> o valor é do tipo que a pergunta pede (percentual, valor em reais, prazo, horário, número ou sim/não)? "1.000.000,00" sem "R$" não vale como reais.</li><li><b>V2, integridade:</b> o rótulo citado está entre T1 e Tk? É como uma chave estrangeira: tem de apontar para um trecho que o modelo leu.</li><li><b>V3, ancoragem:</b> o valor aparece no trecho citado? Não se aplica a sim ou não.</li></ul><p>Olha só a gulosa: decide antes de qualquer amostra. O que ela não pega: um valor que está no trecho, mas responde a outra pergunta (o erro mais comum nas respostas avaliadas).</p>` },
  consistencia: { codigo: 'plataforma/portoes/entrega/consistencia.py → base.consistencia',
    texto: () => `<p>C, a consistência entre amostras. O modelo responde de novo ${ESTADO ? ESTADO.parametros.amostras : 5} vezes, com temperatura 0,7 (sementes 2027 a 2031), e conta quantas amostras repetem o valor da gulosa:</p><div class="formula">s = amostras iguais à gulosa / ${ESTADO ? ESTADO.parametros.amostras : 5}        passa se s ≥ τ = ${ESTADO ? num(ESTADO.parametros.tau) : '0,4'}</div><p>Só roda se a validação aprovou: é o curto-circuito, que poupa 5 chamadas (cerca de 1,5 min na CPU) nas que já pararam. A consistência mede estabilidade, não verdade: o erro que se repete em todas as amostras passa.</p>` },
  entrega: { codigo: 'plataforma/api/formato.py',
    texto: () => `<p>O usuário lê o valor em negrito, a fonte com o link oficial, a frase do trecho citado em que o valor aparece (a prova que ele pode conferir) e, em itálico, o que os controles conferiram.</p>` },
  naoencontrei: { codigo: 'plataforma/api/formato.py',
    texto: () => `<p>Quando o modelo se abstém, a resposta vem cortada ou um controle barra, o usuário lê "Não encontrei", o porquê em português simples, onde conferir na fonte (o trecho mais próximo que a busca achou) e o que a base cobre, <b>sem</b> o valor barrado, que ele poderia tomar como resposta. O valor barrado fica no registro, e só este painel o mostra.</p><p>Em uma corretora, a resposta errada com fonte é pior que a abstenção, que devolve a pessoa à fonte.</p>` },
  registro: { codigo: 'plataforma/linhagem/registro.py → plataforma/dados/consultas.sqlite',
    texto: () => `<p>Cada consulta vira uma linha no SQLite (fora do Git, porque tem e-mails e perguntas): quando, quem, a variante, a pergunta, a decisão, o valor entregue ou o barrado, a consistência, as chamadas e o tempo. É daqui que este painel tira os números.</p>` },
  landing: { codigo: 'pesquisa/estudo1/dados/landing/', camada: true,
    texto: () => `<p>Os 4 arquivos salvos dos sites (Receita, FGC, Tesouro Direto e B3), como vieram. Nenhuma etapa os altera: tudo o que vem depois pode ser refeito a partir deles.</p>` },
  bronze: { codigo: 'pesquisa/estudo1/dados/bronze/ · python base.py bronze', camada: true,
    texto: () => `<p>O manifesto de cada ingestão (a fonte, a URL, a data da vigência e o SHA-256 do arquivo, a impressão digital que prova qual versão foi lida) e o texto bruto, página por página.</p>` },
  silver: { codigo: 'pesquisa/estudo1/dados/silver/ · python base.py silver', camada: true,
    texto: () => `<p>Um conector por formato transforma o texto bruto em unidades de conhecimento, todas com os mesmos campos: uma por pergunta da Receita, por artigo do FGC e por seção do Tesouro e da B3.</p>` },
  gold: { codigo: 'pesquisa/estudo1/dados/gold/ · python base.py gold', camada: true,
    texto: () => `<p>O controle de qualidade da base: só é publicada a unidade que passa nas regras (não revogada, com texto suficiente e legível, sem repetir outra). As outras ficam na quarentena, com o motivo, e a reconciliação confere que silver = gold + quarentena.</p>` },
  indice: { codigo: 'pesquisa/estudo1/dados/gold/ (embeddings.npy, indice.json) · plataforma/camadas/__init__.py', camada: true,
    texto: () => `<p>O que a busca consulta: a BM25 sobre o texto das unidades publicadas e um vetor de 1.024 números por unidade (bge-m3). A Lastrea só lê estas camadas: nenhuma consulta as altera. Os arquivos de cada camada estão no painel ao lado.</p>` },
};

let filtroFluxo = lembrar('filtro-fluxo', 'base-com-controles');
let selCaixa = null;          // a caixa clicada (sem consulta escolhida)
let CONSULTA = null;          // a consulta escolhida: { d: detalhe, passos }
let passoFluxo = 0;
const tocFluxo = criarTocador($('#toc-fluxo'), 'fluxo', i => { passoFluxo = i; desenharFluxo(); mostrarPassoFluxo(); }, $('#tela-fluxo'), window.innerWidth > 900);

function contasFluxo() {
  const f = METRICAS && METRICAS.fluxo;
  return (f && f[filtroFluxo]) || { perguntas: 0, absteve: 0, falha: 0, respondeu: 0, validacao: 0, barrou_V1: 0, barrou_V2: 0, barrou_V3: 0, barrou_papel: 0, amostras: 0, barrou_consistencia: 0, entregues: 0 };
}
function ligados() {
  if (CONSULTA) return new Set(variante(CONSULTA.d.variante).controles);
  if (filtroFluxo === 'todas') return new Set(['validacao', 'consistencia']);
  return new Set(variante(filtroFluxo).controles);
}
function numerosDasCaixas() {
  const c = contasFluxo(), bv = c.barrou_V1 + c.barrou_V2 + c.barrou_V3;
  return {
    chat: `${num(c.perguntas)}`, api: `${num(c.perguntas)}`, busca: `${num(c.perguntas)}`, contexto: `${num(c.perguntas)}`,
    gulosa: `respondeu ${num(c.respondeu)}`, validacao: `barrou ${num(bv)} de ${num(c.validacao)}`,
    consistencia: `barrou ${num(c.barrou_consistencia)} de ${num(c.amostras)}`, entrega: `${num(c.entregues)}`, registro: `${num(c.perguntas)}`,
    naoencontrei: `${num(c.perguntas - c.entregues)}`,
  };
}
function caminhoDaConsulta(d) {
  const lig = new Set(variante(d.variante).controles), ctrl = d.controles || {};
  const caixas = ['chat', 'api', 'busca', 'contexto', 'gulosa'];
  if (d.motivo !== 'nao_consta' && d.motivo !== 'falha_tecnica') {
    if (lig.has('validacao') && ctrl.validacao) caixas.push('validacao');
    if (lig.has('consistencia') && ctrl.consistencia) caixas.push('consistencia');
  }
  caixas.push(d.entregou ? 'entrega' : 'naoencontrei', 'registro');
  return caixas;
}

function desenharFluxo() {
  const W = FL.larg, H = FL.alt, lig = ligados(), nums = numerosDasCaixas(), c = contasFluxo();
  const caminho = CONSULTA ? CONSULTA.passos.map(p => p.caixa) : null;
  const atualCx = caminho ? caminho[passoFluxo] : null;
  const vistas = caminho ? new Set(caminho.slice(0, passoFluxo + 1)) : null;
  let s = `<svg class="fluxo-svg" xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="Fluxo de uma pergunta na Lastrea">
    <defs><marker id="ponta" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="ponta" d="M0,0 L10,5 L0,10 z"/></marker>
    <marker id="ponta-caminho" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="ponta-caminho" d="M0,0 L10,5 L0,10 z"/></marker></defs>`;
  // a faixa da base de conhecimento, à esquerda
  s += `<rect class="banda" x="8" y="58" width="238" height="${CAIXA.indice.y + 50 + 14 - 58}" rx="8"/><text class="titulo-banda" x="18" y="78">A base de conhecimento</text>`;
  const seta = (de, para, d, rotulo = '', opc = {}) => {
    const naRota = caminho && caminho.includes(de) && caminho.includes(para) && caminho.indexOf(para) === caminho.indexOf(de) + 1 && vistas.has(para);
    const fora = caminho && !naRota;
    const cls = `seta${naRota ? ' caminho' : ''}${fora ? ' fora' : ''}${opc.desvio ? ' desvio' : ''}`;
    let t = `<path class="${cls}" d="${d}" marker-end="url(#${naRota ? 'ponta-caminho' : 'ponta'})"/>`;
    if (rotulo && !fora) t += `<text class="rot${opc.forte ? ' forte' : ''}" x="${opc.x}" y="${opc.y}"${opc.ancora ? ` text-anchor="${opc.ancora}"` : ''}>${esc(rotulo)}</text>`;
    return t;
  };
  const cx = id => CAIXA[id], meio = id => cx(id).x + cx(id).w / 2;
  const desce = (a, b) => `M${meio(a)},${cx(a).y + cx(a).h} L${meio(b)},${cx(b).y - 2}`;
  const umaVariante = filtroFluxo !== 'todas' && !CONSULTA;
  ['landing', 'bronze', 'silver', 'gold'].forEach((id, i, l) => { const prox = ['bronze', 'silver', 'gold', 'indice'][i]; s += seta(id, prox, desce(id, prox)); });
  s += seta('indice', 'busca', `M${cx('indice').x + cx('indice').w},${cx('indice').y + 25} C${FL.x - 12},${cx('indice').y + 25} ${FL.x - 40},${cx('busca').y + 32} ${FL.x - 2},${cx('busca').y + 32}`);
  s += seta('chat', 'api', desce('chat', 'api')) + seta('api', 'busca', desce('api', 'busca')) + seta('busca', 'contexto', desce('busca', 'contexto')) + seta('contexto', 'gulosa', desce('contexto', 'gulosa'));
  const xr = meio('gulosa') + 8, bv = c.barrou_V1 + c.barrou_V2 + c.barrou_V3;
  if (lig.has('validacao')) s += seta('gulosa', 'validacao', desce('gulosa', 'validacao'), umaVariante ? `respondeu ${c.respondeu}` : '', { x: xr, y: cx('validacao').y - 10 });
  if (lig.has('consistencia')) s += seta(lig.has('validacao') ? 'validacao' : 'gulosa', 'consistencia', lig.has('validacao') ? desce('validacao', 'consistencia') : `M${FL.x},${cx('gulosa').y + 46} C${FL.x - 36},${cx('gulosa').y + 46} ${FL.x - 36},${cx('consistencia').y + 18} ${FL.x - 2},${cx('consistencia').y + 18}`, umaVariante ? `passou ${c.amostras}` : '', { x: xr, y: cx('consistencia').y - 10, desvio: !lig.has('validacao') });
  // até a entrega: da última caixa ligada
  const ultima = lig.has('consistencia') ? 'consistencia' : lig.has('validacao') ? 'validacao' : 'gulosa';
  const dEntrega = ultima === 'consistencia' ? desce('consistencia', 'entrega') : `M${FL.x},${cx(ultima).y + 46} C${FL.x - 40},${cx(ultima).y + 46} ${FL.x - 40},${cx('entrega').y + 20} ${FL.x - 2},${cx('entrega').y + 20}`;
  s += seta(ultima, 'entrega', dEntrega, umaVariante ? `entregou ${c.entregues}` : '', { x: ultima === 'consistencia' ? xr : FL.x - 46, y: ultima === 'consistencia' ? cx('entrega').y - 10 : cx('entrega').y - 6, ancora: ultima === 'consistencia' ? null : 'end', desvio: ultima !== 'consistencia' });
  s += seta('entrega', 'registro', desce('entrega', 'registro'));
  // para o "não encontrei"
  const lado = (id, rot) => seta(id, 'naoencontrei', `M${cx(id).x + cx(id).w},${cx(id).y + 32} L${CAIXA.naoencontrei.x - 2},${cx(id).y + 32}`, rot, { x: (cx(id).x + cx(id).w + CAIXA.naoencontrei.x) / 2, y: cx(id).y + 25, ancora: 'middle' });
  s += lado('gulosa', umaVariante ? `absteve ${c.absteve + c.falha}` : 'absteve');
  if (lig.has('validacao')) s += lado('validacao', umaVariante ? `barrou ${bv}` : 'barrou');
  if (lig.has('consistencia')) s += lado('consistencia', umaVariante ? `barrou ${c.barrou_consistencia}` : 'barrou');
  const ne = CAIXA.naoencontrei;
  s += seta('naoencontrei', 'registro', `M${ne.x + ne.w / 2},${ne.y + ne.h} L${ne.x + ne.w / 2},${cx('registro').y + 32} L${FL.x + FL.w + 2},${cx('registro').y + 32}`);
  // as caixas
  const estadoCx = id => {
    if (!caminho) return (selCaixa === id ? 'sel' : '') + ((id === 'validacao' || id === 'consistencia') && !lig.has(id) ? ' desligada' : '');
    if (!caminho.includes(id)) return 'fora';
    if (!vistas.has(id)) return 'futuro fora';
    if (id === atualCx) return (id === 'entrega' ? 'ok ' : id === 'naoencontrei' ? 'nao ' : '') + 'foco';
    if (id === 'entrega') return 'ok';
    if (id === 'naoencontrei') return 'nao';
    const p = CONSULTA.passos.find(x => x.caixa === id);
    return p && p.barrou ? 'nao' : 'feito';
  };
  const desenharCaixa = id => {
    const b = CAIXA[id], [titulo, sub] = TEXTO[id], camada = !!(EXPLICA[id] && EXPLICA[id].camada);
    let numero = camada ? '' : nums[id] || '';
    if (CONSULTA) numero = id === 'naoencontrei' ? '' : (CONSULTA.passos.find(p => p.caixa === id) || {}).resumo || '';
    if ((id === 'validacao' || id === 'consistencia') && !lig.has(id)) numero = 'não ligada';
    let t = `<g class="cx${camada ? ' camada' : ''} ${estadoCx(id)}" data-caixa="${id}" transform="translate(${b.x},${b.y})" tabindex="0" role="button" aria-label="${esc(titulo)}">
      <title>${esc(titulo + ': ' + sub)}</title><rect class="fundo" width="${b.w}" height="${b.h}" rx="7"/>
      <text class="t" x="12" y="${camada ? 20 : 24}">${esc(titulo)}</text><text class="s" x="12" y="${camada ? 38 : 44}">${esc(sub)}</text>`;
    if (numero) t += `<text class="n" x="${b.w - 12}" y="${camada ? 20 : 24}" text-anchor="end">${esc(numero)}</text>`;
    if (id === 'naoencontrei' && !CONSULTA) {
      const linhas = [['o modelo se absteve', c.absteve], ['falha técnica', c.falha], ['V1 · formato', c.barrou_V1], ['V2 · citação', c.barrou_V2], ['V3 · ancoragem', c.barrou_V3], ['P · papel do valor', c.barrou_papel], ['C · consistência', c.barrou_consistencia]];
      linhas.filter(([, n], k) => n || k < 1 || (k >= 2 && k <= 4 && lig.has('validacao')) || (k === 6 && lig.has('consistencia'))).forEach(([r, n], k) => {
        t += `<text class="s" x="14" y="${74 + k * 22}">${esc(r)}</text><text class="n" x="${b.w - 14}" y="${74 + k * 22}" text-anchor="end">${num(n)}</text>`;
      });
    }
    if (id === 'naoencontrei' && CONSULTA && !CONSULTA.d.entregou) {
      t += `<text class="s" x="14" y="76">motivo:</text><text class="t" x="14" y="98">${esc(trunc(nomeMotivo(CONSULTA.d.motivo), 34))}</text>`;
      if (CONSULTA.d.barrado) t += `<text class="s" x="14" y="124">valor barrado (só aqui):</text><text class="t" x="14" y="146">${esc(trunc(CONSULTA.d.barrado, 30))}</text>`;
    }
    return t + '</g>';
  };
  [...ORDEM, 'naoencontrei', 'landing', 'bronze', 'silver', 'gold', 'indice'].forEach(id => { s += desenharCaixa(id); });
  s += '</svg>';
  $('#tela-fluxo').innerHTML = s;
  if (caminho && atualCx) { const b = CAIXA[atualCx]; seguir($('#tela-fluxo'), b.x, b.x + b.w); }
}

function explicarCaixa(id) {
  const e = EXPLICA[id], [titulo] = TEXTO[id];
  $('#titulo-exp-fluxo').textContent = `Explicação · ${titulo}`;
  $('#exp-fluxo').innerHTML = `${e.texto()}<p class="nada">No código: <code>${esc(e.codigo)}</code>.</p>`;
}
function detalheCaixa(id) {          // o painel "Detalhe": os arquivos da camada clicada, ou os números da variante
  if (!(EXPLICA[id] && EXPLICA[id].camada)) { detalheNumeros(); return; }
  $('#titulo-det-fluxo').textContent = `Os arquivos · ${TEXTO[id][0]}`;
  $('#det-fluxo').innerHTML = EXP ? EXP.arquivos(id) : `<p class="nada">${esc(erroLinhagem || 'A linhagem ainda está carregando...')}</p>`;
}
function detalheNumeros() {
  const c = contasFluxo(), bv = c.barrou_V1 + c.barrou_V2 + c.barrou_V3, nomeF = filtroFluxo === 'todas' ? 'todas as variantes' : variante(filtroFluxo).nome;
  $('#titulo-det-fluxo').textContent = `Os números · ${nomeF}`;
  if (!c.perguntas) { $('#det-fluxo').innerHTML = '<p class="nada">Nenhuma consulta desta variante no registro ainda. Pergunte alguma coisa no chat.</p>'; return; }
  $('#det-fluxo').innerHTML = `<div class="rolagem"><table><tbody>
    <tr><td>perguntas</td><td class="n">${num(c.perguntas)}</td></tr>
    <tr><td>a gulosa respondeu</td><td class="n">${num(c.respondeu)}</td></tr>
    <tr><td>o modelo se absteve ("não consta")</td><td class="n">${num(c.absteve)}</td></tr>
    <tr><td>falha técnica</td><td class="n">${num(c.falha)}</td></tr>
    <tr><td>conferidas pela validação</td><td class="n">${num(c.validacao)}</td></tr>
    <tr><td>barradas pela V1 · V2 · V3</td><td class="n">${num(c.barrou_V1)} · ${num(c.barrou_V2)} · ${num(c.barrou_V3)} (${num(bv)})</td></tr>
    <tr><td>chegaram às amostras</td><td class="n">${num(c.amostras)}</td></tr>
    <tr><td>barradas pela consistência</td><td class="n">${num(c.barrou_consistencia)}</td></tr>
    <tr><td><b>entregues com a fonte</b></td><td class="n"><b>${num(c.entregues)}</b> (${pct(c.entregues / c.perguntas)})</td></tr></tbody></table></div>
    ${filtroFluxo === 'todas' ? '<p class="nada" style="margin-top:8px">Com todas as variantes juntas, cada caixa de controle conta só as consultas das variantes que a ligam.</p>' : ''}`;
}
function semConsulta() {
  CONSULTA = null;
  $('#toc-fluxo').hidden = true;
  $('#sel-consulta').value = '';
  desenharFluxo();
  explicarCaixa(selCaixa || 'gulosa');
  detalheCaixa(selCaixa);
}

// O passo a passo de uma consulta do registro, montado a partir de /admin/consultas/{id}
function trechoConsulta(t, { citado = false, frase = null } = {}) {
  if (t.ausente) return `<div class="trecho"><header><span class="rot">${esc(t.rotulo)}</span><span class="dado">${esc(t.id)}</span><span class="cab">não está mais na gold</span></header></div>`;
  let txt = esc(t.conteudo);
  if (frase) { const f = esc(frase.replace(/…$/, '')); const i = txt.indexOf(f); if (i >= 0) txt = txt.slice(0, i) + `<mark>${f}</mark>` + txt.slice(i + f.length); }
  const papel = t.papel === 'achada' ? `achada · ${t.pos_busca}ª da busca` : t.papel === 'vizinha' ? 'vizinha' : '';
  return `<div class="trecho${citado ? ' citado' : ''}"><header><span class="rot">${esc(t.rotulo)}${citado ? ' · citado' : ''}</span><span class="dado">${esc(t.id)}</span>${papel ? `<span class="chip">${esc(papel)}</span>` : ''}<span class="cab">${esc(t.nome_fonte)} · ${esc(t.secao)}</span></header><div class="txt">${txt}</div></div>`;
}
function passosDaConsulta(d) {
  const v = variante(d.variante), lig = new Set(v.controles), ctrl = d.controles || {}, g = d.gulosa || {};
  const caixas = caminhoDaConsulta(d);
  const P = {};
  P.chat = { titulo: 'A pergunta', resumo: quando(d.em).slice(0, 10),
    exp: `<h4>A pergunta chega pelo chat</h4><p>${d.usuario ? `Quem perguntou: <b>${esc(d.usuario)}</b>.` : 'Sem e-mail: a pergunta veio direto pela API (ou o chat não repassou quem era).'} Quando: ${esc(quando(d.em))}.</p>`,
    det: () => `<div class="formula" style="white-space:pre-wrap">${esc(d.pergunta)}</div>` };
  P.api = { titulo: 'A API e a variante', resumo: curtoVariante(d.variante),
    exp: `<h4>${esc(v.nome)}</h4><p>${esc(v.descricao || '')}</p><p>Controles ligados: ${v.controles.length ? v.controles.map(c => esc(nomeControle(c))).join(' e ') : 'nenhum'}. Busca: <span class="dado">${esc(v.busca || 'hibrida')}</span>.</p>`,
    det: () => '<p class="nada">A API conferiu a chave do chat e passou a pergunta ao caminho de resposta (plataforma/servico/resposta/responder.py).</p>' };
  const k = ESTADO ? ESTADO.parametros.trechos : 5;
  P.busca = { titulo: 'A busca', resumo: d.busca.length ? `${d.busca.length} ids` : '',
    exp: `<h4>A busca híbrida devolveu ${d.busca.length ? d.busca.length : 'a lista de'} ids</h4><p>As ${k} primeiras são as <b>achadas</b>: vão para o contexto.</p>`,
    det: () => d.busca.length ? `<div class="rolagem"><table><thead><tr><th class="n">#</th><th>unidade</th><th>no contexto</th></tr></thead><tbody>${d.busca.slice(0, 10).map((id, i) => {
      const t = d.contexto.find(x => x.id === id);
      return `<tr${i < k ? ' style="font-weight:600"' : ''}><td class="n">${i + 1}</td><td class="dado">${esc(id)}</td><td>${t ? esc(t.rotulo) : '—'}</td></tr>`; }).join('')}</tbody></table></div><p class="nada" style="margin-top:8px">As 10 primeiras; em negrito, as achadas.</p>`
      : '<p class="nada">Esta consulta é anterior a 22/10/2026: o registro ainda não guardava a lista da busca.</p>' };
  P.contexto = { titulo: 'O contexto', resumo: `${d.contexto.length} trechos`,
    exp: `<h4>O contexto: ${d.contexto.length} trechos, T1 a T${d.contexto.length}</h4><p>${d.contexto.filter(t => t.papel === 'achada').length || '—'} achadas e ${d.contexto.filter(t => t.papel === 'vizinha').length || '—'} vizinhas. É exatamente o que o modelo leu.</p>`,
    det: () => d.contexto.map(t => trechoConsulta(t, { citado: d.citado && d.citado.rotulo === t.rotulo })).join('') };
  const respondeu = g.status === 'RESPONDE';
  P.gulosa = { titulo: 'A resposta gulosa', resumo: respondeu ? `“${trunc(g.resposta, 18)}” ${g.citacao || ''}` : (d.motivo === 'falha_tecnica' ? 'falha' : 'absteve'),
    exp: `<h4>A gulosa (temperatura 0) ${respondeu ? 'respondeu' : d.motivo === 'falha_tecnica' ? 'veio cortada' : 'se absteve'}</h4>${respondeu ? `<p>Valor: <b>${esc(g.resposta)}</b>, citando <b>${esc(g.citacao || '(nada)')}</b>. Tipo pedido: ${esc(d.tipo || '—')}.</p>` : `<p>${d.motivo === 'falha_tecnica' ? 'A saída do modelo veio cortada ou fora do esquema JSON.' : 'O modelo disse que a resposta não consta nos trechos: a decisão está tomada, sem chamar os controles.'}</p>`}`,
    det: () => `<pre class="json">${esc(JSON.stringify(g, null, 1))}</pre>${d.citado ? trechoConsulta(d.citado, { citado: true, frase: d.citado.frase }) : ''}`, barrou: !respondeu };
  if (ctrl.validacao) {
    const val = ctrl.validacao;
    P.validacao = { titulo: 'A validação', resumo: val.aprovou ? 'passou' : `barrou (${({ formato: 'V1', citacao_inexistente: 'V2', sem_ancoragem: 'V3' })[val.motivo] || val.motivo})`, barrou: !val.aprovou,
      exp: `<h4>V, validação ${veredito(val.aprovou, 'passou', 'barrou')}</h4><p>${esc(val.explicacao || '')}.</p>`,
      det: () => d.citado ? trechoConsulta(d.citado, { citado: true, frase: d.citado.frase }) : '<p class="nada">A citação não aponta para nenhum trecho lido.</p>' };
  }
  if (ctrl.consistencia) {
    const cs = ctrl.consistencia;
    P.consistencia = { titulo: 'A consistência', resumo: `s = ${num(cs.s, 1)}`, barrou: !cs.aprovou,
      exp: `<h4>C, consistência ${veredito(cs.aprovou, 'passou', 'barrou')}</h4><p>${esc(cs.explicacao || '')}.</p><div class="formula">s = ${cs.iguais}/${cs.m} = ${num(cs.s, 1)}    τ = ${ESTADO ? num(ESTADO.parametros.tau) : '0,4'}\nentropia das amostras: ${num(cs.entropia, 3)} (0: todas iguais)</div>`,
      det: () => '<p class="nada">O registro guarda quantas amostras repetiram o valor da gulosa, não o texto de cada amostra.</p>' };
  }
  P.entrega = { titulo: 'Entregue', resumo: 'entregou',
    exp: `<h4>Entregue, com a fonte ${veredito(true, 'entregou')}</h4><p>${esc(d.explicacao || '')}.</p>`,
    det: () => d.texto ? `<div class="titulo-painel" style="padding:0 0 6px">O que o usuário leu (Markdown)</div><pre class="json">${esc(d.texto)}</pre>` : '<p class="nada">Consulta anterior a 22/10/2026: o registro não guardava o texto entregue.</p>' };
  P.naoencontrei = { titulo: 'Não encontrei', resumo: nomeMotivo(d.motivo),
    exp: `<h4>Não encontrei ${veredito(false, '', 'barrada')}</h4><p>Motivo: <b>${esc(nomeMotivo(d.motivo))}</b>. ${d.explicacao ? esc(d.explicacao.charAt(0).toUpperCase() + d.explicacao.slice(1)) + '.' : ''}</p>${d.barrado ? `<p>Valor barrado (o usuário não o viu): <b>${esc(d.barrado)}</b>.</p>` : ''}${d.diagnostico ? `<p class="sugestao"><b>Diagnóstico</b> · ${esc(d.diagnostico.onde)}. Causa provável: ${esc(d.diagnostico.causa)}. Sugestão: ${esc(d.diagnostico.sugestao)}. Olhe na linhagem: ${esc(d.diagnostico.evidencia)}.</p>` : ''}${(d.diagnosticos || []).length > 1 ? `<p class="sugestao"><b>Todas as violações</b>, na ordem de correção: ${d.diagnosticos.map(x => `${esc(x.regra)} (${esc(x.sugestao)}${x.depende_de.length ? `; depende de ${esc(x.depende_de.join(' e '))}` : ''})`).join(' · ')}.</p>` : ''}`,
    det: () => d.texto ? `<div class="titulo-painel" style="padding:0 0 6px">O que o usuário leu (Markdown)</div><pre class="json">${esc(d.texto)}</pre>` : '<p class="nada">Consulta anterior a 22/10/2026: o registro não guardava o texto entregue.</p>' };
  const ehArtefato = lig.has('consistencia');
  P.registro = { titulo: 'O registro', resumo: `#${d.id}`,
    exp: `<h4>Gravada no registro, linha ${d.id}</h4><p>${d.chamadas} ${d.chamadas === 1 ? 'chamada' : 'chamadas'} ao modelo em ${esc(segundos(d.segundos))}.${ehArtefato && d.chamadas < 6 ? ` O curto-circuito poupou ${6 - d.chamadas} chamadas: a consulta parou antes das amostras.` : ''}</p>`,
    det: () => `<div class="rolagem"><table><tbody>${[['id', d.id], ['quando', quando(d.em)], ['usuário', d.usuario || '—'], ['variante', d.variante], ['entregou', d.entregou ? 'sim' : 'não'], ['resposta', d.resposta || '—'], ['citação', d.citacao || '—'], ['motivo', d.motivo || '—'], ['s', d.s === null ? '—' : num(d.s, 1)], ['chamadas', d.chamadas], ['segundos', num(d.segundos, 1)]].map(([a, b]) => `<tr><td>${esc(a)}</td><td>${esc(b)}</td></tr>`).join('')}</tbody></table></div>` };
  return caixas.map(cx => ({ caixa: cx, ...P[cx] }));
}
function mostrarPassoFluxo() {
  if (!CONSULTA) return;
  const p = CONSULTA.passos[passoFluxo];
  $('#titulo-exp-fluxo').textContent = `Passo ${passoFluxo + 1} · ${p.titulo}`;
  $('#exp-fluxo').innerHTML = p.exp + `<p class="nada">No código: <code>${esc(EXPLICA[p.caixa].codigo)}</code>.</p>`;
  $('#titulo-det-fluxo').textContent = `Detalhe · ${p.titulo}`;
  $('#det-fluxo').innerHTML = p.det() || '';
}
async function abrirConsulta(id, passo = 0) {
  try {
    const d = await pedir(`/admin/consultas/${encodeURIComponent(id)}`);
    CONSULTA = { d, passos: passosDaConsulta(d) };
    $('#toc-fluxo').hidden = false;
    preencherSeletorConsultas();
    $('#sel-consulta').value = String(d.id);
    tocFluxo.definir(CONSULTA.passos.map(p => ({ titulo: p.titulo, grupo: p.caixa === 'chat' || p.caixa === 'api' ? 'Chegada' : ['busca', 'contexto'].includes(p.caixa) ? 'Busca' : p.caixa === 'gulosa' ? 'Modelo' : ['validacao', 'consistencia'].includes(p.caixa) ? 'Controles' : 'Decisão' })), passo);
  } catch (e) { if (!(e instanceof NaoAutorizado)) aviso(e.message); }
}
function preencherSeletorConsultas() {
  const sel = $('#sel-consulta'), atual = CONSULTA ? String(CONSULTA.d.id) : '';
  const lista = CONSULTAS.slice(0, 100);
  const ids = new Set(lista.map(q => String(q.id)));
  const extra = CONSULTA && !ids.has(atual) ? [CONSULTA.d] : [];
  sel.innerHTML = `<option value="">— nenhuma: só os números do registro —</option>` + [...extra, ...lista].map(q =>
    `<option value="${q.id}">#${q.id} · ${esc(quando(q.em))} · ${esc(curtoVariante(q.variante))} · ${q.entregou ? 'entregou' : 'não encontrei'} · ${esc(trunc(q.pergunta, 70))}</option>`).join('');
  sel.value = atual;
}
function desenharFiltroVariante() {
  const ops = [['todas', 'todas as variantes'], ...(ESTADO ? ESTADO.variantes.map(v => [v.id, v.nome]) : [])];
  $('#filtro-variante').innerHTML = `<div class="grupo-f" role="group" aria-label="Variante"><span>variante</span>${ops.map(([v, t]) =>
    `<button class="alternar" data-fv="${esc(v)}" aria-pressed="${filtroFluxo === v && !CONSULTA}">${esc(t)}</button>`).join('')}</div>`;
}
$('#sel-consulta').addEventListener('change', e => { if (e.target.value) abrirConsulta(e.target.value); else semConsulta(); });
$('#limpar-consulta').addEventListener('click', () => { semConsulta(); desenharFiltroVariante(); });
$('#legenda-fluxo').innerHTML = '<span><i style="border:2px solid var(--destaque)"></i>o passo atual</span><span><i style="border:2px solid var(--acento)"></i>o caminho da consulta</span><span><i style="border:2px solid var(--certo)"></i>entregue</span><span><i style="border:2px solid var(--erro)"></i>barrada / não encontrei</span><span>caixa apagada: a variante não liga esse controle</span><span>seta tracejada: o atalho de uma variante sem um controle</span>';

// ======================================================================================================
// As consultas
// ======================================================================================================
const filtroC = lembrar('filtro-consultas', { variante: 'todas', decisao: 'todas', usuario: '' });
let mostrarN = 100, novasIds = new Set();
function desenharConsultas() {
  const usuarios = [...new Set(CONSULTAS.map(q => q.usuario || ''))].sort();
  const grupo = (nome, rotulo, opcoes) => `<div class="grupo-f" role="group" aria-label="${esc(rotulo)}"><span>${esc(rotulo)}</span>${opcoes.map(([v, t]) => `<button class="alternar" data-fc="${nome}" data-v="${esc(v)}" aria-pressed="${filtroC[nome] === v}">${esc(t)}</button>`).join('')}</div>`;
  $('#filtros-consultas').innerHTML = grupo('variante', 'variante', [['todas', 'todas'], ...(ESTADO ? ESTADO.variantes.map(v => [v.id, curtoVariante(v.id)]) : [])]) +
    grupo('decisao', 'decisão', [['todas', 'todas'], ['entregou', 'entregou'], ['nao', 'não encontrei']]) +
    `<div class="grupo-f"><span>usuário</span><select id="filtro-usuario" aria-label="usuário"><option value="">todos</option>${usuarios.map(u => `<option value="${esc(u || '(sem e-mail)')}"${filtroC.usuario === (u || '(sem e-mail)') ? ' selected' : ''}>${esc(u || '(sem e-mail)')}</option>`).join('')}</select></div>`;
  $('#filtro-usuario').addEventListener('change', e => { filtroC.usuario = e.target.value; guardar('filtro-consultas', filtroC); desenharConsultas(); });
  const qs = CONSULTAS.filter(q => (filtroC.variante === 'todas' || q.variante === filtroC.variante) && (filtroC.decisao === 'todas' || (filtroC.decisao === 'entregou') === !!q.entregou) && (!filtroC.usuario || (q.usuario || '(sem e-mail)') === filtroC.usuario));
  if (!CONSULTAS.length) { $('#tabela-consultas').innerHTML = '<caption class="vazio" style="caption-side:top;text-align:left;padding:12px 14px">Nenhuma consulta no registro ainda. Pergunte alguma coisa no chat (http://127.0.0.1:3000): ela aparece aqui sozinha.</caption>'; return; }
  $('#tabela-consultas').innerHTML = `<caption style="caption-side:bottom;text-align:left;padding:8px;color:var(--suave);font-size:12.5px">${qs.length} de ${CONSULTAS.length} consultas carregadas. Clique em uma linha para acompanhá-la no fluxo.</caption>
    <thead><tr><th class="n">#</th><th>quando</th><th>usuário</th><th>variante</th><th>pergunta</th><th>decisão</th><th>valor</th><th>motivo</th><th class="n">s</th><th class="n">chamadas</th><th class="n">tempo</th></tr></thead><tbody>${qs.map(q =>
    `<tr class="linha-c${novasIds.has(q.id) ? ' nova' : ''}" data-consulta="${q.id}" tabindex="0"><td class="n">${q.id}</td><td style="white-space:nowrap">${esc(quando(q.em))}</td><td>${esc(q.usuario || '—')}</td><td>${esc(curtoVariante(q.variante))}</td><td style="min-width:260px">${esc(q.pergunta)}</td><td>${q.entregou ? '<span class="sim">entregou</span>' : '<span class="nao">não encontrei</span>'}</td><td>${q.entregou ? esc(q.resposta || '') : q.barrado ? `<span class="nada">barrado:</span> ${esc(q.barrado)}` : ''}</td><td>${esc(nomeMotivo(q.motivo))}</td><td class="n">${q.s === null ? '—' : num(q.s, 1)}</td><td class="n">${q.chamadas}</td><td class="n">${esc(segundos(q.segundos))}</td></tr>`).join('')}</tbody>`;
  novasIds = new Set();
}

// ======================================================================================================
// Os usuários
// ======================================================================================================
let confirmando = null;
function desenharUsuarios() {
  const u = USUARIOS;
  if (!u) return;
  $('#aviso-usuarios').innerHTML = u.acessivel ? '' : `<div class="painel corpo" style="border-left:4px solid var(--erro)"><p><b>O banco do chat não abriu.</b> ${esc(u.erro || '')}</p><p class="nada">Com o chat no Docker, o banco fica dentro do contêiner: as contas se veem no próprio chat (Painel do administrador › Usuários).</p></div>`;
  const linhas = u.contas.map(c => {
    const acao = confirmando === c.email
      ? `<span class="confirmar">trocar a senha de ${esc(c.email)}? a atual deixa de valer e as sessões caem <button class="b pequeno perigo" data-senha-sim="${esc(c.email)}" type="button">Gerar</button><button class="b pequeno" data-senha-nao type="button">Cancelar</button></span>`
      : `<button class="b pequeno" data-senha="${esc(c.email)}" type="button" title="Gerar uma senha provisória para esta conta">Senha provisória</button> <button class="b pequeno" data-titular="${esc(c.email)}" type="button" title="Exportar ou apagar as consultas desta pessoa (LGPD)">Dados</button>`;
    return `<tr><td class="corta" title="${esc(c.nome)}">${esc(c.nome)}</td><td class="dado">${esc(c.email)}</td><td><span class="papel ${esc(c.papel)}">${esc(c.papel)}</span>${c.ativa ? '' : ' <span class="nao">desativada</span>'}</td><td style="white-space:nowrap">${esc(quandoSeg(c.criada_em).slice(0, 10))}</td><td style="white-space:nowrap">${esc(quandoSeg(c.ativa_em))}</td><td class="n">${num(c.perguntas)}</td><td class="n">${c.perguntas ? pct(c.entregues / c.perguntas) : '—'}</td><td style="white-space:nowrap">${esc(quando(c.ultima_pergunta))}</td><td style="white-space:nowrap">${acao}</td></tr>`;
  }).join('');
  const sem = u.sem_conta.filter(x => x.n);
  $('#tabela-usuarios').innerHTML = u.contas.length || sem.length
    ? `<thead><tr><th>nome</th><th>e-mail</th><th>papel</th><th>criada em</th><th>última atividade</th><th class="n">perguntas</th><th class="n">entregues</th><th>última pergunta</th><th></th></tr></thead><tbody>${linhas}${sem.map(x =>
      `<tr><td class="nada">${x.usuario ? 'sem conta no chat' : 'sem e-mail'}</td><td class="dado">${esc(x.usuario || '—')}</td><td colspan="3" class="nada">${x.usuario ? 'o e-mail não está mais no banco do chat' : 'perguntas feitas direto pela API (o teste, o /perguntar)'}</td><td class="n">${num(x.n)}</td><td class="n">${pct(x.entregues / x.n)}</td><td>${esc(quando(x.ultima))}</td><td>${x.usuario ? `<button class="b pequeno" data-titular="${esc(x.usuario)}" type="button" title="Exportar ou apagar as consultas desta pessoa (LGPD)">Dados</button>` : ''}</td></tr>`).join('')}</tbody>`
    : '<caption class="vazio" style="caption-side:top;text-align:left;padding:12px 14px">Nenhuma conta no chat ainda: a primeira criada em http://127.0.0.1:3000 vira a do administrador.</caption>';
}
async function carregarUsuarios() {
  try { USUARIOS = await pedir('/admin/usuarios'); desenharUsuarios(); }
  catch (e) { if (!(e instanceof NaoAutorizado)) $('#aviso-usuarios').innerHTML = `<p class="erro">${esc(e.message)}</p>`; }
}
async function gerarSenha(email) {
  try {
    const r = await pedir('/admin/usuarios/senha-provisoria', { metodo: 'POST', corpo: { email } });
    $('#senha-gerada').innerHTML = `<div class="painel senha-box"><div class="titulo-painel" style="padding:0">Senha provisória de ${esc(r.email)}</div>
      <div><code>${esc(r.senha)}</code> <button class="copiar" data-copiar="${esc(r.senha)}" type="button">copiar</button></div>
      <p>Mostrada só agora: passe-a à pessoa, que entra no chat com ela e a troca em Configurações › Conta. As sessões abertas dessa conta caíram.</p>
      <p class="nada">O banco do chat foi copiado antes, em <span class="dado">${esc(r.copia)}</span>.</p></div>`;
    carregarUsuarios();
  } catch (e) { if (!(e instanceof NaoAutorizado)) $('#senha-gerada').innerHTML = `<p class="erro">${esc(e.message)}</p>`; }
}

// ======================================================================================================
// Ao vivo: de tempos em tempos, o painel pergunta o que chegou de novo
// ======================================================================================================
// O painel está sempre ao vivo e para quando a aba fica escondida (document.hidden). A hora da última atualização
// fica na dica da API (heurística 1 de Nielsen: o usuário sabe se o que vê é de agora).
function marcarAtualizado() {
  atualizadoAs = 'atualizado às ' + new Date().toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  const span = $('#atualizado');
  if (span) span.textContent = atualizadoAs;
}
async function atualizarConsultas() {
  if (!TOKEN || document.hidden) return;
  try {
    const novas = (await pedir(`/admin/consultas?n=200&depois_de=${ULTIMA}`)).consultas;
    marcarAtualizado();
    if (!novas.length) return;
    novas.forEach(q => novasIds.add(q.id));
    CONSULTAS = [...novas, ...CONSULTAS].slice(0, 500);
    ULTIMA = Math.max(ULTIMA, ...novas.map(q => q.id));
    METRICAS = await pedir('/admin/metricas');
    atualizarHoje();
    desenharVisao(); desenharConsultas(); preencherSeletorConsultas();
    if (!CONSULTA) { desenharFluxo(); detalheCaixa(selCaixa); }
    aviso(novas.length === 1 ? `Consulta nova: #${novas[0].id}, ${novas[0].entregou ? 'entregue' : 'não encontrei'} (${curtoVariante(novas[0].variante)}).` : `${novas.length} consultas novas.`);
    if (USUARIOS) carregarUsuarios();
  } catch (e) { /* a próxima volta tenta de novo */ }
}
setInterval(atualizarConsultas, 8000);
setInterval(() => { if (TOKEN && !document.hidden) atualizarComponentes(); }, 20000);
setInterval(() => { if (TOKEN && !document.hidden) { atualizarSaude(); atualizarHoje(); } }, 60000);   // o Início vira o dia sozinho

// ======================================================================================================
// A base vista de perto: as fontes e os arquivos de cada camada. O linhagem.json chega da API
// (/admin/linhagem); era o explorador de 16/10 (historico/explorador-html).
// ======================================================================================================
function montarExplorador(L) {
const PAR = L.parametros;
const COR_FONTE = { 'RFB-IRPF': 'var(--irpf)', 'FGC': 'var(--fgc)', 'TD': 'var(--td)', 'B3-TD': 'var(--b3)' };

// ======================================================================================================
// Os arquivos de cada camada: em "O caminho", clicar em uma camada do fluxograma mostra estes arquivos (opção A do
// doc 27: a linhagem é o próprio fluxograma). Os arquivos do laboratório ficam em pesquisa/, fora do painel.
// ======================================================================================================
const ARQ = new Map(L.arquivos.map(a => [a.id, a]));
const DA_CAIXA = { landing: ['landing'], bronze: ['bronze/manifesto.jsonl', 'bronze/paginas.jsonl'], silver: ['silver/unidades.jsonl'],
  gold: ['gold/unidades.jsonl', 'gold/quarentena.jsonl'], indice: ['gold/embeddings.npy', 'gold/indice.json'] };
const somaFontes = L.fontes.reduce((s, f) => s + (f.bytes || 0), 0);
function linhasArq(a) {
  if (a.id === 'landing') return `${L.fontes.length} arquivos · ${num(somaFontes / 1048576, 1)} MB`;
  if (a.id === 'gold/embeddings.npy') return `${num(a.linhas)} × ${num(PAR.dimensao)} números`;
  if (a.id === 'bronze/paginas.jsonl') return `${num(a.linhas)} páginas`;
  if (a.linhas === 1) return '1 objeto';
  return `${num(a.linhas)} linhas`;
}
function fichaArquivo(a) {
  const entra = L.ligacoes.filter(l => l.para === a.id);
  const landing = a.id === 'landing' ? `<dt>arquivos</dt><dd>${L.fontes.map(f => `<div><span class="dado">${esc(f.arquivo)}</span> ${f.sha256_confere ? '<span class="sim">✓ SHA-256 confere</span>' : '<span class="nada">não conferido</span>'}<br><span class="dado nada">${esc(f.sha256.slice(0, 32))}…</span></div>`).join('')}</dd>` : '';
  return `<div class="arquivo"><h4 class="dado">${esc(a.rotulo)}</h4><dl>
    <dt>guarda</dt><dd>${esc(a.descricao)}</dd>
    <dt>tamanho</dt><dd>${esc(linhasArq(a))}</dd>
    <dt>campos</dt><dd class="dado">${a.campos.map(esc).join(', ')}</dd>
    ${a.sha256 ? `<dt>SHA-256</dt><dd class="dado">${esc(a.sha256.slice(0, 24))}… <button class="copiar" data-copiar="${esc(a.sha256)}">copiar</button></dd>` : ''}
    ${landing}
    ${entra.length ? `<dt>vem de</dt><dd>${entra.map(l => `<div><span class="dado">${esc(ARQ.get(l.de).rotulo)}</span>: ${esc(l.etapa)} <code>${esc(l.comando)}</code></div>`).join('')}</dd>` : ''}
  </dl></div>`;
}
function arquivos(caixa) { return (DA_CAIXA[caixa] || []).filter(id => ARQ.has(id)).map(id => fichaArquivo(ARQ.get(id))).join(''); }

// ======================================================================================================
// 2. Fontes e unidades
// ======================================================================================================
function desenharFontes() {
  // Por fonte (08/11): recolhida, cada fonte mostra o nome e as unidades (silver → gold, e as retidas); aberta, o
  // arquivo, a origem, o tamanho, a vigência, o extrator, o SHA-256 e o motivo de cada unidade retida.
  $('#cartoes-fontes').innerHTML = L.fontes.map(f => {
    const q = L.unidades.filter(u => u.fonte === f.id && u.camada === 'quarentena');
    return `<div class="fonte"><details><summary>
      <span class="nome-fonte"><span class="ponto" style="width:10px;height:10px;border-radius:50%;background:${COR_FONTE[f.id]};display:inline-block"></span>${esc(f.nome)}</span>
      <span class="fluxo"><span class="chip" style="border-color:var(--silver)">silver ${f.unidades.silver}</span>→<span class="chip" style="border-color:var(--gold)">gold ${f.unidades.gold}</span>${f.unidades.quarentena ? `<span class="chip" style="border-color:var(--atencao);color:var(--atencao)">${f.unidades.quarentena} em quarentena</span>` : ''}</span></summary>
      <dl><dt>arquivo</dt><dd class="dado">${esc(f.arquivo)}</dd>
        <dt>origem</dt><dd><a href="${esc(f.url)}" target="_blank" rel="noopener">${esc(f.url.replace(/^https?:\/\//, '').slice(0, 42))}…</a></dd>
        <dt>tamanho</dt><dd>${num(f.paginas)} ${f.paginas === 1 ? 'página' : 'páginas'} · ${num(f.bytes / 1024, 0)} KB</dd>
        <dt>vigência</dt><dd>conferida em ${esc(f.vigencia_conferida_em.split('-').reverse().join('/'))}</dd>
        <dt>extrator</dt><dd class="dado">${esc(f.extrator)}${f.filtro ? `<br>filtro ${esc(f.filtro)}` : ''}</dd>
        <dt>SHA-256</dt><dd class="dado">${esc(f.sha256.slice(0, 16))}… ${f.sha256_confere ? '<span class="sim">✓ confere</span>' : ''}</dd>
        ${q.length ? `<dt>em quarentena</dt><dd>${q.map(u => `<b>${esc(u.titulo || u.id)}</b> (${esc(u.secao)}): ${esc(RETIDA[u.motivo] || u.motivo)}`).join('<br>')}</dd>` : ''}</dl>
    </details></div>`;
  }).join('');
}
desenharFontes();

// os cliques do explorador (o painel chama esta função; ela diz se tratou o clique)
function clique() { return false; }
return { arquivos, clique };
}

// ======================================================================================================
// Navegação entre as partes, teclado e cliques
// ======================================================================================================
// As abas e as sub-abas (doc 27, seção 6.4): do geral ao detalhe. Cada parte (#parte-*) é uma sub-aba; as abas com
// uma parte só (Visão geral, Ajuda) não mostram a barra das sub-abas.
const ABAS = {
  inicio: [['inicio', 'Início']],
  visao: [['visao', 'Visão geral']],
  dados: [['fontes', 'Fontes e frescor'], ['camadas', 'Camadas'], ['portoes', 'Portões']],
  consultas: [['consultas', 'Todas'], ['fluxo-consulta', 'Fluxo da consulta'], ['fluxo', 'Linhagem dos dados']],
  operacao: [['servicos', 'Serviços'], ['fila', 'Fila e recursos'], ['config', 'Configuração']],
  governanca: [['usuarios', 'Usuários e acesso'], ['dados-pessoais', 'Dados pessoais'], ['auditoria', 'Auditoria']],
  ajuda: [['ajuda', 'Ajuda']],
};
const ABA_DA = {}, NOME_PARTE = {};          // de cada parte: a aba dela e o nome completo ("Dados › Fontes e frescor")
for (const [aba, subs] of Object.entries(ABAS)) {
  const nomeAba = $(`#abas [data-aba="${aba}"]`).title;
  subs.forEach(([p, nome]) => { ABA_DA[p] = aba; NOME_PARTE[p] = subs.length > 1 ? `${nomeAba} › ${nome}` : nome; });
}
const PARTES = Object.keys(ABA_DA);
const DA_LINHAGEM = new Set(['fontes']);   // as partes que só existem com o linhagem.json
const DA_SAUDE = new Set(['fontes', 'camadas', 'portoes', 'dados-pessoais', 'auditoria']);   // as que leem /admin/saude
const ultimaSub = lembrar('subabas', {});    // cada aba volta à última sub-aba aberta
let parte = null;
function irParte(nome, { hash = true } = {}) {
  if (!PARTES.includes(nome)) nome = 'inicio';
  parte = nome;
  const aba = ABA_DA[nome], subs = ABAS[aba], barra = $('#subabas');
  ultimaSub[aba] = nome; guardar('subabas', ultimaSub);
  PARTES.forEach(p => { $('#parte-' + p).hidden = p !== nome; });
  document.querySelectorAll('#abas [data-aba]').forEach(b => b.setAttribute('aria-current', String(b.dataset.aba === aba)));
  const faixa = $('#abas'), atual = $(`#abas [data-aba="${aba}"]`);   // no celular a barra rola: a aba atual fica no meio
  faixa.scrollLeft = atual.offsetLeft - (faixa.clientWidth - atual.offsetWidth) / 2;
  // a barra só é refeita quando a aba muda: trocar de sub-aba não tira o foco de quem está nela
  if (barra.dataset.aba !== aba) {
    barra.dataset.aba = aba;
    barra.hidden = subs.length < 2;
    barra.setAttribute('aria-label', `Partes de ${$(`#abas [data-aba="${aba}"]`).title}`);
    barra.innerHTML = subs.length < 2 ? '' : subs.map(([p, rot]) => `<button type="button" data-parte="${p}">${esc(rot)}</button>`).join('');
  }
  barra.querySelectorAll('button').forEach(b => b.setAttribute('aria-current', String(b.dataset.parte === nome)));
  if (hash) { try { history.replaceState(null, '', '#' + nome); } catch (e) { /* sem histórico: tudo bem */ } }
  if (DA_LINHAGEM.has(nome) && !EXP) aviso(erroLinhagem || 'A linhagem ainda está carregando...');
  pintarNomes();
  if (nome === 'inicio') desenharInicio();
  if (nome === 'usuarios') carregarUsuarios();
  if (DA_SAUDE.has(nome)) atualizarSaude();
  if (nome === 'auditoria') carregarAuditoria();
  if (['visao', 'camadas', 'config', 'consultas', 'fila', 'fluxo-consulta'].includes(nome)) desenharVisao();   // os gráficos pegam a largura da caixa, que só existe visível
}
$('#abas').addEventListener('click', e => {
  const b = e.target.closest('button[data-aba]');
  if (!b) return;
  const u = ultimaSub[b.dataset.aba];
  irParte(ABA_DA[u] === b.dataset.aba ? u : ABAS[b.dataset.aba][0][0]);
});
$('#subabas').addEventListener('click', e => { const b = e.target.closest('button[data-parte]'); if (b) irParte(b.dataset.parte); });
// Os nomes das abas (doc 27, seção 6.2): no Início, sempre à vista; nas outras partes, só os ícones (o nome fica no
// aria-label e no title), e o botão ao lado os mostra. A escolha fica guardada (chave nova: a de 07/11 nascia "mostrar").
let comNomes = lembrar('abas-com-nomes', false) === true;
function pintarNomes() {
  const noInicio = parte === 'inicio';
  $('#abas').classList.toggle('recolhidas', !(noInicio || comNomes));
  $('#nomes-abas').hidden = $('#abas .divisor').hidden = noInicio;
  $('#nomes-abas').setAttribute('aria-pressed', String(comNomes));
}
$('#nomes-abas').addEventListener('click', () => { comNomes = !comNomes; guardar('abas-com-nomes', comNomes); pintarNomes(); });
let redimensionar = null;
window.addEventListener('resize', () => { clearTimeout(redimensionar); redimensionar = setTimeout(() => { if (parte === 'visao') desenharVisao(); }, 200); });
// A dica do topo fecha com o Esc, sem tirar o mouse nem o foco (WCAG 1.4.13), e volta quando o mouse ou o foco saem.
// O cartão da conta também: o Esc o fecha e devolve o foco à inicial.
document.addEventListener('keydown', e => {
  if (e.key !== 'Escape') return;
  document.querySelectorAll('#saude .servico:hover, #saude .servico:focus-within').forEach(s => { s.dataset.dispensada = ''; });
  const caixa = $('#conta-box');
  if (caixa.classList.contains('aberta') || caixa.matches(':hover, :focus-within')) {
    abrirConta(false); caixa.dataset.dispensada = ''; $('#conta').focus();
  }
});
function abrirConta(abrir) {
  $('#conta-box').classList.toggle('aberta', abrir);
  $('#conta').setAttribute('aria-expanded', String(abrir));
}
$('#conta').addEventListener('click', () => { delete $('#conta-box').dataset.dispensada; abrirConta(!$('#conta-box').classList.contains('aberta')); });
$('#conta-box').addEventListener('mouseleave', () => { delete $('#conta-box').dataset.dispensada; });
document.addEventListener('click', e => { if (!e.target.closest('#conta-box')) abrirConta(false); });
document.querySelectorAll('#saude .servico').forEach(s => {
  const voltar = () => { delete s.dataset.dispensada; };
  s.addEventListener('mouseleave', voltar);
  s.addEventListener('focusout', voltar);
});
document.addEventListener('keydown', e => {
  if (e.target.closest('input, select, textarea') || e.altKey || e.ctrlKey || e.metaKey) return;
  if ((e.key === 'Enter' || e.key === ' ') && e.target.matches('[data-caixa], tr.linha-c')) { e.preventDefault(); e.target.dispatchEvent(new MouseEvent('click', { bubbles: true })); return; }
  const toc = parte === 'fluxo' && CONSULTA ? tocFluxo : null;
  if (toc && toc.teclado(e)) e.preventDefault();
});
document.addEventListener('click', e => {
  const c = e.target.closest('[data-copiar]');
  if (c) {
    const t = c.dataset.copiar, ok = () => { c.textContent = 'copiado'; setTimeout(() => { c.textContent = 'copiar'; }, 1400); };
    try { navigator.clipboard.writeText(t).then(ok, () => { c.textContent = t; }); } catch (err) { c.textContent = t; }
    return;
  }
  const vf = e.target.closest('[data-verificar]');               // verificar de novo: os componentes e os alertas
  if (vf) {
    vf.disabled = true; vf.textContent = 'Verificando…';
    Promise.all([atualizarComponentes(), atualizarSaude()]).finally(() => { vf.disabled = false; vf.textContent = 'Verificar novamente'; });
    return;
  }
  const ir = e.target.closest('[data-ir]');
  if (ir) {
    e.preventDefault(); irParte(ir.dataset.ir);
    return;
  }
  const cx = e.target.closest('[data-caixa]');
  if (cx) {
    const id = cx.dataset.caixa;
    if (CONSULTA) { const i = CONSULTA.passos.findIndex(p => p.caixa === id); if (i >= 0) { tocFluxo.parar(); tocFluxo.ir(i); } else { explicarCaixa(id); if (EXPLICA[id].camada) detalheCaixa(id); } return; }
    selCaixa = selCaixa === id ? null : id;
    desenharFluxo(); explicarCaixa(id); detalheCaixa(selCaixa);
    return;
  }
  const fv = e.target.closest('[data-fv]');
  if (fv) { filtroFluxo = fv.dataset.fv; guardar('filtro-fluxo', filtroFluxo); if (CONSULTA) semConsulta(); else { desenharFluxo(); detalheCaixa(selCaixa); } desenharFiltroVariante(); return; }
  const fc = e.target.closest('[data-fc]');
  if (fc) { filtroC[fc.dataset.fc] = fc.dataset.v; guardar('filtro-consultas', filtroC); desenharConsultas(); return; }
  const q = e.target.closest('[data-consulta]');
  if (q) { irParte('fluxo'); abrirConsulta(q.dataset.consulta); window.scrollTo({ top: 0 }); return; }
  const s = e.target.closest('[data-senha]');
  if (s) { confirmando = s.dataset.senha; desenharUsuarios(); return; }
  const sim = e.target.closest('[data-senha-sim]');
  if (sim) { confirmando = null; desenharUsuarios(); gerarSenha(sim.dataset.senhaSim); return; }
  if (e.target.closest('[data-senha-nao]')) { confirmando = null; desenharUsuarios(); return; }
  const tit = e.target.closest('[data-titular]');
  if (tit) { irParte('dados-pessoais'); $('#titular-email').value = tit.dataset.titular; $('#titular-resultado').innerHTML = ''; $('#titular-email').focus(); return; }
  const apS = e.target.closest('[data-apagar-sim]');
  if (apS) { apagarTitular(apS.dataset.apagarSim); return; }
  if (e.target.closest('[data-apagar-nao]')) { $('#titular-resultado').innerHTML = '<p class="nada">Cancelado: nada foi apagado.</p>'; return; }
  if (e.target.closest('[data-retencao]')) { confirmandoRetencao = true; desenharGovernanca(); return; }
  if (e.target.closest('[data-retencao-nao]')) { confirmandoRetencao = false; desenharGovernanca(); return; }
  if (e.target.closest('[data-retencao-sim]')) { confirmandoRetencao = false; aplicarRetencao(); return; }
  if (e.target.closest('#ver-metricas')) {
    const pre = $('#metricas-texto');
    if (!pre.hidden) { pre.hidden = true; return; }
    fetch('/metrics', { headers: { Authorization: 'Bearer ' + TOKEN }, cache: 'no-store' }).then(r => r.text())
      .then(t => { pre.textContent = t; pre.hidden = false; }, err => aviso(err.message));
    return;
  }
  if (EXP && EXP.clique(e)) return;
});

// ======================================================================================================
// O começo: a entrada (ou o link de uso único que o passo 3 cria e o passo 5 abre) e a primeira carga
// ======================================================================================================
async function carregarLinhagem() {
  try {
    const L = await pedir('/admin/linhagem');
    LIN = L;
    EXP = montarExplorador(L);
    desenharVisao();
    erroLinhagem = '';
    if (!CONSULTA && selCaixa) detalheCaixa(selCaixa);     // a camada clicada antes de a linhagem chegar
  } catch (e) {
    if (e instanceof NaoAutorizado) return;
    erroLinhagem = `A linhagem não carregou: ${e.message}`;
    [...DA_LINHAGEM].forEach(p => {
      const sec = $('#parte-' + p);
      if (!sec.querySelector('.aviso-linhagem')) sec.insertAdjacentHTML('afterbegin', `<div class="aviso aviso-linhagem">${esc(erroLinhagem)}</div>`);
    });
  }
}
async function abrirPainel() {
  ESTADO = await pedir('/admin/estado');
  $('#entrada').hidden = true;
  $('#app').hidden = false;
  const { nome = '', email = '' } = ESTADO.quem;            // a inicial do nome (ou do e-mail, sem nome)
  $('#conta').textContent = ((nome || email || '?').trim().charAt(0) || '?').toUpperCase();
  $('#conta').setAttribute('aria-label', `${nome && email ? `${nome} (${email})` : nome || email || 'sem nome'}: a sua conta`);
  $('#conta-nome').textContent = nome;
  $('#conta-email').textContent = email;
  // o link público (operacao/6_compartilhar): só leitura, sem e-mails; os botões que mudam algo somem (a API os recusa)
  const soLeitura = ESTADO.quem.papel === 'leitor';
  document.body.classList.toggle('so-leitura', soLeitura);
  $('#aviso-leitura').hidden = !soLeitura;
  $('#conta-papel').textContent = soLeitura ? 'só leitura (link público)' : 'administrador';
  [METRICAS, CONSULTAS, HOJE] = await Promise.all([pedir('/admin/metricas'), pedir('/admin/consultas?n=200').then(r => r.consultas),
    pedir('/admin/metricas?desde=' + encodeURIComponent(inicioDoDia()))]);
  ULTIMA = Math.max(0, ...CONSULTAS.map(q => q.id));
  if (filtroFluxo !== 'todas' && !ESTADO.variantes.some(v => v.id === filtroFluxo)) filtroFluxo = 'todas';
  desenharVisao(); desenharConsultas(); desenharFiltroVariante(); preencherSeletorConsultas(); semConsulta();
  marcarAtualizado(); atualizarComponentes(); atualizarSaude();
  const h = (location.hash || '').slice(1);
  irParte(PARTES.includes(h) ? h : 'inicio', { hash: false });     // depois da entrada, o Início (doc 27, seção 6.2)
  carregarLinhagem();
}
(async function iniciar() {
  const link = /(?:^|[#&])entrada=([^&]+)/.exec(location.hash || '');
  const leitura = /(?:^|[#&])leitura=([^&]+)/.exec(location.hash || '');     // o link público, só de leitura
  if (link || leitura) {
    try { history.replaceState(null, '', location.pathname); } catch (e) { /* tudo bem */ }
    const corpo = link ? { link: decodeURIComponent(link[1]) } : { leitura: decodeURIComponent(leitura[1]) };
    try {
      const s = await pedir('/admin/entrar', { metodo: 'POST', corpo });
      guardarSessao(s.token);
    } catch (e) { mostrarEntrada(e.message); return; }
  }
  if (!TOKEN) { mostrarEntrada(); return; }
  try { await abrirPainel(); } catch (e) { if (!(e instanceof NaoAutorizado)) mostrarEntrada(e.message); }
})();
})();
