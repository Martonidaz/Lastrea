/* O painel do administrador da Lastrea (plataforma/painel). Tudo o que esta página mostra vem da API, depois da
   entrada; nada fica gravado no navegador além do número da sessão (na aba) e das preferências (a parte aberta,
   os filtros). Os textos que vêm do registro (perguntas, e-mails, valores) passam sempre por esc(): viram texto,
   nunca HTML.

   Partes: o sistema agora (visão geral, fluxo de uma pergunta, consultas, usuários), a base de conhecimento e o
   experimento do TCC (o explorador da linhagem, de historico/explorador-html, agora lendo /admin/linhagem). */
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
const brl = x => 'R$ ' + num(x, 2);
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

// Desenho: caixas e curvas em SVG (texto como no BoscoGraph: o que mudou fica em destaque)
function caixa({ id, x, y, w, h = 18, texto = '', direita = '', estado = 'feito', cor = null, cls = '', dica = '', estrela = false, linha2 = '' }) {
  const vazio = estado === 'futuro';
  const yt = linha2 ? h / 2 - 6 : h / 2;
  return `<g class="no ${estado}${vazio ? ' vazio' : ''} ${cls}" data-id="${esc(id)}" transform="translate(${x},${y})">${dica ? `<title>${esc(dica)}</title>` : ''}
    <rect class="fundo" width="${w}" height="${h}" rx="3"/>
    ${cor ? `<circle cx="8" cy="${h / 2}" r="3.4" fill="${cor}"/>` : ''}
    <text x="${cor ? 16 : 7}" y="${yt}" dy=".35em">${esc(texto)}</text>
    ${linha2 ? `<text class="num" x="${cor ? 16 : 7}" y="${h / 2 + 7}" dy=".35em">${esc(linha2)}</text>` : ''}
    ${estrela ? `<text class="estrela" x="${w - (direita ? 52 : 8)}" y="${h / 2}" dy=".35em" text-anchor="end">★</text>` : ''}
    ${direita ? `<text class="num" x="${w - 5}" y="${h / 2}" dy=".35em" text-anchor="end">${esc(direita)}</text>` : ''}
  </g>`;
}
function curva(x1, y1, x2, y2) {
  const dx = Math.max(18, (x2 - x1) / 2);
  return `M${x1},${y1} C${x1 + dx},${y1} ${x2 - dx},${y2} ${x2},${y2}`;
}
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
let COMPONENTES = null;   // /admin/componentes: quem está de pé
let METRICAS = null;      // /admin/metricas: as contas do registro
let CONSULTAS = [];       // /admin/consultas: as mais recentes primeiro
let ULTIMA = 0;           // o maior id de consulta já visto
let USUARIOS = null;      // /admin/usuarios
let SAUDE = null;         // /admin/saude: alertas, verificações de dados, ficha das fontes, retenção, política
let RETORNO = null;       // /admin/avaliacoes: os 👍 e 👎 do chat
let EXP = null;           // o explorador do experimento, montado quando a linhagem chega
let erroLinhagem = '';
const MOTIVO = {
  nao_consta: 'o modelo não achou nos trechos', falha_tecnica: 'falha técnica (resposta cortada ou fora do formato)',
  'validacao:formato': 'V1 · formato do valor', 'validacao:citacao_inexistente': 'V2 · citação inexistente',
  'validacao:sem_ancoragem': 'V3 · valor fora do trecho citado', consistencia: 'C · consistência entre amostras',
};
function nomeMotivo(m) {
  if (!m) return '';
  if (MOTIVO[m]) return MOTIVO[m];
  if (m.startsWith('papel')) return 'P · papel do valor' + (m.includes(':') ? ` (${m.split(':')[1]})` : '');
  return m;
}
// Os nomes na tela são os do texto do TCC (CONTEXT.md; doc 21, achado A8): V, C e P para os controles; LLM, RAG,
// RAG+V, RAG+C e RAG+C+V para as configurações; "com" e "sem resposta na base" para os grupos de perguntas. As chaves
// dos dados (validacao, consistencia, papel; B0…A3; estrato A e C) não mudam: só o que se mostra.
const NOME_CONTROLE = { validacao: 'validação (V)', consistencia: 'consistência (C)', papel: 'papel do valor (P)' };
const NOME_CONFIG = { B0: 'LLM', G0: 'RAG', G1: 'RAG+V', A1: 'RAG+C', A3: 'RAG+C+V' };
function cfg(c) { return NOME_CONFIG[c] || c; }
// as descrições vêm do linhagem.json ("G0 + validação estrutural"): na tela, com os nomes do texto
function descConfig(texto) { return String(texto || '').replace(/\b(B0|G0|G1|A1|A3)\b/g, c => NOME_CONFIG[c]); }
function nomeGrupo(estrato, curto) { return estrato === 'A' ? (curto ? 'com' : 'com resposta na base') : (curto ? 'sem' : 'sem resposta na base'); }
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
    c.api.modo === 'reprodução' ? 'modo reprodução: as respostas gravadas, sem o Ollama' : 'modo ao vivo: o modelo responde',
    integra ? '' : 'o código ou os modelos diferem dos avaliados: veja os alertas',
    `<span id="atualizado">${esc(atualizadoAs)}</span>`]);
  const m = c.modelo;
  if (c.api.modo === 'reprodução') marcarServico('modelo', 'neutro', 'respostas gravadas', ['<b>Respostas gravadas</b>', 'o modelo não é chamado no modo reprodução']);
  else marcarServico('modelo', m.ok ? 'ok' : m.ollama ? 'atencao' : 'erro', m.ok ? 'no ar' : m.ollama ? 'falta um modelo' : 'fora do ar', [
    `<b>${m.ok ? 'No ar' : m.ollama ? 'Falta um modelo' : 'Fora do ar'}</b>`,
    `${esc(m.nomes[0])} ${m.modelo ? '✓' : '✗'} · ${esc(m.nomes[1])} ${m.embed ? '✓' : '✗'}`,
    `Ollama em ${esc(m.endereco)}`]);
  marcarServico('chat', c.chat.ok ? 'ok' : 'erro', c.chat.ok ? 'no ar' : 'fora do ar', [
    `<b>${c.chat.ok ? 'No ar' : 'Fora do ar'}</b> em ${esc(c.chat.endereco)}`,
    c.chat.contas === null || c.chat.contas === undefined ? '' : `${num(c.chat.contas)} ${c.chat.contas === 1 ? 'conta' : 'contas'}`,
    c.chat.ok ? '' : 'para subir: o passo 4 (operacao\\4_chat)']);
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
function componente(nome, ok, titulo, linhas) {
  const cls = ok === true ? 'ok' : ok === false ? 'nao' : 'neutro';
  return `<div class="painel componente"><span class="nome">${esc(nome)}</span><span class="situacao ${cls}"><span class="icone">${ok === true ? '✓' : ok === false ? '✗' : '•'}</span>${esc(titulo)}</span>${linhas.map(l => `<p>${l}</p>`).join('')}</div>`;
}
function desenharComponentes() {
  const c = COMPONENTES;
  if (!c) return;
  const m = c.modelo, ch = c.chat;
  const modelo = c.api.modo === 'reprodução'
    ? componente('O modelo', null, 'respostas gravadas', ['o modo reprodução não chama o modelo', 'ao vivo: passo 2 e passo 3 sem <code>--reproducao</code>'])
    : componente('O modelo', m.ok, m.ok ? 'Ollama respondendo' : m.ollama ? 'falta um modelo' : 'Ollama fora do ar',
      [`${esc(m.nomes[0])} ${m.modelo ? '✓' : '✗'} · ${esc(m.nomes[1])} ${m.embed ? '✓' : '✗'}`,
       m.ok ? esc(m.endereco) : 'Abra o Ollama (ou rode <code>ollama serve</code>); o que faltar: <code>ollama pull</code>.']);
  $('#componentes').innerHTML =
    componente('A API', true, `no ar · ${c.api.modo}`, [`desde ${esc(quando(c.api.desde))}`,
      c.api.ocupada_desde ? `respondendo uma pergunta desde ${esc(quando(c.api.ocupada_desde))}${c.api.na_fila ? ` · ${num(c.api.na_fila)} na fila` : ''}` : 'livre: nenhuma pergunta em andamento',
      c.integridade && c.integridade.ok === false ? '<span class="erro">o código ou os modelos não são os do experimento (veja os alertas)</span>' : 'código e modelos do experimento ✓',
      'http://127.0.0.1:8000']) + modelo +
    componente('O chat', ch.ok, ch.ok ? 'no ar' : 'fora do ar', [
      `<a href="${esc(ch.endereco)}" target="_blank" rel="noopener noreferrer">${esc(ch.endereco)}</a>`,
      ch.banco_existe ? `${ch.contas === null ? 'o banco do chat não abriu' : num(ch.contas) + (ch.contas === 1 ? ' conta' : ' contas')}` : 'o banco do chat ainda não existe (o chat nunca foi aberto aqui)']) +
    componente('O registro', true, `${num(c.registro.consultas)} consultas`, [`<span class="dado" title="${esc(c.registro.arquivo)}">${esc(c.registro.arquivo.split(/[\\/]/).pop())}</span>`]) +
    componente('A linhagem', c.linhagem.ok, c.linhagem.ok ? 'carregada' : 'não achada', [c.linhagem.ok ? 'a base e o experimento vêm dela' : 'rode <code>python plataforma/linhagem/exportar_linhagem.py</code>']);
}
async function atualizarComponentes() {
  if (!TOKEN) return;
  try { COMPONENTES = await pedir('/admin/componentes'); desenharSaude(); desenharComponentes(); }
  catch (e) { if (!(e instanceof NaoAutorizado)) desenharSaude(e.message); }
}

// um indicador: o número grande, o rótulo curto e, se houver, uma nota menor (o detalhe que antes ia no rótulo)
function numero(valor, rotulo, nota) { return `<div class="painel numero"><div class="r">${rotulo}</div><div class="v">${valor}</div>${nota ? `<div class="nota">${nota}</div>` : ''}</div>`; }
function desenharVisao() {
  const e = ESTADO, m = METRICAS;
  if (!e || !m) return;
  const art = m.por_variante['base-com-controles'];
  $('#numeros-visao').innerHTML =
    numero(num(m.total), 'Consultas', 'no registro') +
    numero(m.total ? pct(m.entregues / m.total) : '—', 'Entregues com a fonte', `${num(m.entregues)}; o resto foi "não encontrei"`) +
    numero(num(m.chamadas), 'Chamadas ao modelo', `o curto-circuito poupou ${num(m.chamadas_poupadas)}`) +
    (e.modo === 'reprodução'
      ? numero('—', 'Tempo do artefato', 'no modo reprodução não vale (na CPU, ~2 min)')
      : numero(art ? segundos(art.segundos_mediana) : '—', 'Tempo do artefato', 'mediana por pergunta (RAG+C+V)'));
  desenharDias(m.por_dia);
  const motivos = Object.entries(m.motivos);
  const maxM = Math.max(1, ...motivos.map(([, n]) => n));
  $('#motivos').innerHTML = motivos.length
    ? `<div class="barras-h">${motivos.map(([k, n]) => `<span>${esc(nomeMotivo(k))}</span><div class="trilho" title="${esc(nomeMotivo(k))}: ${n}"><span style="width:${100 * n / maxM}%"></span></div><span class="dado">${num(n)}</span>`).join('')}</div>`
    : '<p class="vazio">Nenhum "não encontrei" ainda.</p>';
  const vs = Object.entries(m.por_variante);
  $('#tempos').innerHTML = vs.length ? `<table><thead><tr><th>variante</th><th class="n">consultas</th><th class="n">entregues</th><th class="n">mediana</th><th class="n">p90</th><th class="n">máximo</th><th class="n">chamadas</th></tr></thead><tbody>${vs.map(([v, x]) =>
    `<tr><td>${esc(curtoVariante(v))}</td><td class="n">${num(x.n)}</td><td class="n">${pct(x.entregues / x.n)}</td><td class="n">${segundos(x.segundos_mediana)}</td><td class="n">${segundos(x.segundos_p90)}</td><td class="n">${segundos(x.segundos_max)}</td><td class="n">${num(x.chamadas)}</td></tr>`).join('')}</tbody></table>
    <p class="nota">p90: 9 em cada 10 consultas levaram até esse tempo.</p>` : '<p class="vazio">Sem consultas ainda.</p>';
  desenharS(m.consistencia);
  desenharEtapas(m.etapas || {});
  const c = e.camadas;
  $('#camadas').innerHTML = `<div class="numeros">${numero(num(c.fontes), 'Fontes', 'landing e bronze')}${numero(num(c.unidades), 'Unidades', 'silver')}${numero(num(c.publicadas), 'Publicadas', 'gold: a busca só vê estas')}${numero(num(c.quarentena), 'Na quarentena')}</div>
    <p style="margin-top:10px">${e.quarentena.map(q => `<span class="dado">${esc(q.id)}</span>: ${esc(q.motivo)}`).join(' · ')}</p>
    <div class="rolagem" style="margin-top:10px"><table><thead><tr><th>fonte</th><th>nome</th><th class="n">unidades</th><th class="n">quarentena</th><th>conferida em</th><th>endereço</th></tr></thead><tbody>${e.fontes.map(f =>
      `<tr><td class="dado">${esc(f.fonte)}</td><td>${esc(f.nome)}</td><td class="n">${f.unidades}</td><td class="n">${f.quarentena}</td><td>${esc(f.conferida_em || '')}</td><td>${/^https?:\/\//.test(f.url || '') ? `<a href="${esc(f.url)}" target="_blank" rel="noopener noreferrer">${esc(trunc(f.url.replace(/^https?:\/\//, ''), 48))}</a>` : esc(f.url)}</td></tr>`).join('')}</tbody></table></div>`;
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
// Observabilidade e governança (23/10): os alertas, o tempo de cada etapa, o retorno dos usuários e a parte 5
// ======================================================================================================
const NOME_PARTE = { visao: 'Visão geral', governanca: 'Governança', consultas: 'Consultas' };
function htmlAlertas(lista, aqui) {
  if (!lista.length) return `<div class="alerta tudo-ok"><span class="nivel">tudo certo</span><b>Nada pede atenção agora.</b><span class="nada">Os componentes, as verificações dos dados, a vigência das fontes e as últimas consultas estão dentro dos limites da política de dados.</span></div>`;
  return lista.map(a => {
    const critico = a.nivel === 'crítico';
    const ver = a.onde && a.onde !== aqui ? `<button type="button" class="link" data-ir="${esc(a.onde)}">ver em ${esc(NOME_PARTE[a.onde] || a.onde)}</button>` : '';
    return `<div class="alerta ${critico ? 'critico' : 'atencao'}" role="${critico ? 'alert' : 'status'}"><span class="nivel">${critico ? '✗ crítico' : '! atenção'}</span><b>${esc(a.titulo)}</b><span>${esc(a.detalhe)}</span>${a.diagnostico ? `<span class="sugestao">Sugestão: ${esc(a.diagnostico.sugestao)} (olhe: ${esc(a.diagnostico.evidencia)})</span>` : ''}${ver}</div>`;
  }).join('');
}
function desenharAlertas() {
  if (!SAUDE) return;
  $('#alertas').innerHTML = htmlAlertas(SAUDE.alertas, 'visao');
  $('#alertas-gov').innerHTML = htmlAlertas(SAUDE.alertas.filter(a => a.onde === 'governanca'), 'governanca');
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
    <p class="nada" style="margin-top:8px">Cada célula: a mediana da etapa e quanto do tempo total ela ocupa. Na CPU, quase todo o tempo é o modelo (a gulosa e as 5 amostras); a busca e os controles levam milissegundos.${ESTADO && ESTADO.modo === 'reprodução' ? ' No modo reprodução, o modelo não é chamado: os tempos não valem.' : ''}</p>`;
}
function desenharRetorno() {
  const r = RETORNO;
  if (!r) return;
  if (!r.total) { $('#retorno').innerHTML = '<p class="vazio">Ninguém avaliou uma resposta ainda. No chat, os botões 👍 e 👎 ficam embaixo de cada resposta; um 👎 é uma candidata a erro, para conferir na fonte e, se for erro, virar pergunta do próximo gabarito.</p>'; return; }
  const vs = Object.entries(r.por_variante);
  $('#retorno').innerHTML = `<div class="barras-h">${vs.map(([v, x]) => {
      const n = x.positivas + x.negativas;
      return `<span>${esc(curtoVariante(v))}</span><div class="trilho duplo" title="${x.positivas} 👍 e ${x.negativas} 👎"><span class="s1" style="width:${100 * x.positivas / n}%"></span><span class="s2" style="width:${100 * x.negativas / n}%"></span></div><span class="dado">${x.positivas} 👍 · ${x.negativas} 👎</span>`;
    }).join('')}</div>
    <div class="rolagem" style="margin-top:10px"><table><thead><tr><th></th><th>quando</th><th>motivo e comentário</th><th>consulta</th></tr></thead><tbody>${r.ultimas.slice(0, 8).map(a =>
      `<tr><td>${a.nota > 0 ? '👍' : '👎'}</td><td style="white-space:nowrap">${esc(quando(a.em))}</td><td>${esc([a.motivo, a.comentario].filter(Boolean).join(' · ') || '—')}</td><td>${a.consulta ? `<button type="button" class="link" data-consulta="${a.consulta}">#${a.consulta} no fluxo</button>${a.ambigua ? ' <span class="nada" title="Mais de uma consulta produziu este mesmo texto: esta é a mais provável (a de quem avaliou, a mais recente antes da avaliação).">provável</span>' : ''}` : '<span class="nada">não achada</span>'}</td></tr>`).join('')}</tbody></table></div>`;
}
function desenharGovernanca() {
  const g = SAUDE;
  if (!g) return;
  const SIT = { 'em dia': true, 'revisar em breve': null, vencida: false };
  $('#ficha-fontes').innerHTML = `<table><thead><tr><th>fonte</th><th>dono</th><th>classificação</th><th>recorte</th><th>vigência conferida</th><th>revisar até</th><th>situação</th><th>SHA-256</th></tr></thead><tbody>${g.ficha.map(f =>
    `<tr><td><span class="dado">${esc(f.fonte)}</span><br><span class="nada">${esc(f.nome)}</span></td><td>${esc(f.dono)}</td><td>${esc(f.classificacao)}</td><td>${esc(f.recorte)}</td><td style="white-space:nowrap">${esc(f.conferida_em || '—')}</td><td style="white-space:nowrap">${esc(f.revisar_ate || '—')}<br><span class="nada">a cada ${num(f.revisar_a_cada_dias)} dias</span></td><td>${pilula(SIT[f.situacao], f.situacao, f.por_que)}</td><td class="dado" title="${esc(f.sha256)}">${esc((f.sha256 || '').slice(0, 12))}…</td></tr>`).join('')}</tbody></table>
    <p class="nada" style="margin-top:8px">O prazo de cada fonte e o porquê dele estão na política. Uma fonte vencida não para a Lastrea: vira um alerta, para alguém conferir no site se a regra mudou.</p>`;
  const ok = g.verificacoes.filter(v => v.ok).length;
  $('#verificacoes').innerHTML = `<p style="margin-bottom:8px">${veredito(ok === g.verificacoes.length, `${ok} de ${g.verificacoes.length} passaram`, `${g.verificacoes.length - ok} de ${g.verificacoes.length} falharam`)}</p>
    <table><thead><tr><th>camada</th><th>o que se confere</th><th></th><th>resultado</th></tr></thead><tbody>${g.verificacoes.map(v =>
    `<tr><td>${esc(v.camada)}</td><td>${esc(v.nome)}</td><td>${pilula(v.ok, v.ok ? 'ok' : 'falhou')}</td><td class="dado">${esc(v.detalhe)}${v.diagnostico ? `<br><span class="sugestao">Sugestão: ${esc(v.diagnostico.sugestao)}</span>` : ''}</td></tr>`).join('')}</tbody></table>
    <p class="nada" style="margin-top:8px">São testes dos dados, e não do código: rodam sobre os arquivos que a API está servindo. Os mesmos, no terminal: <code>python -m plataforma.governanca verificar</code>.</p>`;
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
    <p><b>Para uma ferramenta de monitoramento</b> (Prometheus, Grafana): <code>GET /metrics</code>, com a mesma sessão do painel. <button type="button" class="link" id="ver-metricas">ver as métricas agora</button></p>
    <pre class="json" id="metricas-texto" hidden></pre>`;
}
let confirmandoRetencao = false;
async function atualizarSaude() {
  if (!TOKEN) return;
  try {
    [SAUDE, RETORNO] = await Promise.all([pedir('/admin/saude'), pedir('/admin/avaliacoes')]);
    desenharAlertas(); desenharRetorno(); desenharGovernanca();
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
  if (!CONSULTA) { desenharFluxo(); detalheNumeros(selCaixa); }
  if (USUARIOS) carregarUsuarios();
  await atualizarSaude(); carregarAuditoria();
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
  const ult = dias.slice(-21), W = Math.max(300, alvo.clientWidth || 600), H = 190, base = 160, topo = 18, max = Math.max(1, ...ult.map(d => d.n));
  const passo = (W - 40) / ult.length, w = Math.min(28, passo * 0.6);
  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Consultas por dia, entregues e não encontradas"><line class="eixo" x1="30" x2="${W - 6}" y1="${base}" y2="${base}"/>`;
  ult.forEach((d, i) => {
    const x = 34 + i * passo + (passo - w) / 2, he = (base - topo) * d.entregues / max, hn = (base - topo) * (d.n - d.entregues) / max;
    const dia = d.dia.split('-').reverse().slice(0, 2).join('/');
    s += barraArredondada(x, base - he, w, he, 's1', `${dia}: ${d.entregues} entregues`);
    if (hn > 0) s += barraArredondada(x, base - he - hn - (he > 0 ? 2 : 0), w, hn, 's2', `${dia}: ${d.n - d.entregues} não encontradas`);
    s += `<text x="${x + w / 2}" y="${base + 14}" text-anchor="middle">${dia}</text><text class="valor" x="${x + w / 2}" y="${base - he - hn - 6}" text-anchor="middle">${d.n}</text>`;
  });
  alvo.innerHTML = legendaDuas('entregues', 'não encontrei') + `<div class="grafico">${s}</svg></div>` +
    `<details style="margin-top:8px"><summary>ver em tabela</summary><div class="rolagem"><table><thead><tr><th>dia</th><th class="n">consultas</th><th class="n">entregues</th><th class="n">tempo total</th></tr></thead><tbody>${dias.map(d =>
      `<tr><td>${esc(d.dia.split('-').reverse().join('/'))}</td><td class="n">${d.n}</td><td class="n">${d.entregues}</td><td class="n">${segundos(d.segundos)}</td></tr>`).join('')}</tbody></table></div></details>`;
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
    texto: () => `<p>Duas buscas, fundidas. A <b>BM25</b> (k₁ = 1,2; b = 0,75) acha os termos exatos da pergunta, pesados pela raridade. A <b>densa</b> transforma a pergunta num vetor (bge-m3, 1.024 números) e acha as unidades de sentido parecido, mesmo com outras palavras. A <b>RRF</b> junta as duas listas pela posição, porque as notas das duas não têm a mesma escala:</p><div class="formula">RRF(u) = Σ 1/(60 + posição de u em cada lista)</div><p>Saem os 20 ids mais bem colocados.</p>` },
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
    texto: () => `<p>Quando o modelo se abstém, a resposta vem cortada ou um controle barra, o usuário lê "Não encontrei", o porquê em português simples, onde conferir na fonte (o trecho mais próximo que a busca achou) e o que a base cobre, <b>sem</b> o valor barrado, que ele poderia tomar como resposta. O valor barrado fica no registro, e só este painel o mostra.</p><p>Numa corretora, a resposta errada com fonte é pior que a abstenção, que devolve a pessoa à fonte.</p>` },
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
    texto: () => `<p>O que a busca consulta: a BM25 sobre o texto das unidades publicadas e um vetor de 1.024 números por unidade (bge-m3). O sistema só lê estas camadas, que o experimento construiu e congelou; veja as partes 5 e 6.</p>` },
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
  s += `<rect class="banda" x="8" y="58" width="238" height="${CAIXA.indice.y + 50 + 14 - 58}" rx="8"/><text class="titulo-banda" x="18" y="78">A base, que o experimento fez</text>`;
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
function detalheNumeros(id) {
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
  detalheNumeros(selCaixa);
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
  $('#tabela-consultas').innerHTML = `<caption style="caption-side:bottom;text-align:left;padding:8px;color:var(--suave);font-size:12.5px">${qs.length} de ${CONSULTAS.length} consultas carregadas. Clique numa linha para acompanhá-la no fluxo.</caption>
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
    desenharVisao(); desenharConsultas(); preencherSeletorConsultas();
    if (!CONSULTA) { desenharFluxo(); detalheNumeros(selCaixa); }
    aviso(novas.length === 1 ? `Consulta nova: #${novas[0].id}, ${novas[0].entregou ? 'entregue' : 'não encontrei'} (${curtoVariante(novas[0].variante)}).` : `${novas.length} consultas novas.`);
    if (USUARIOS) carregarUsuarios();
  } catch (e) { /* a próxima volta tenta de novo */ }
}
setInterval(atualizarConsultas, 8000);
setInterval(() => { if (TOKEN && !document.hidden) atualizarComponentes(); }, 20000);
setInterval(() => { if (TOKEN && !document.hidden) atualizarSaude(); }, 60000);

// ======================================================================================================
// O explorador da linhagem do experimento (partes 6 a 10). É o explorador de 16/10 (historico/explorador-html),
// agora dentro do painel: em vez de vir embutido na página, o linhagem.json chega da API (/admin/linhagem).
// ======================================================================================================
function montarExplorador(L) {
const UN = new Map(L.unidades.map(u => [u.id, u]));
const PQ = new Map(L.perguntas.map(p => [p.id, p]));
const FON = new Map(L.fontes.map(f => [f.id, f]));
const PAR = L.parametros;
const TAU = PAR.tau;
const CURTA = { 'RFB-IRPF': 'IRPF', 'FGC': 'FGC', 'TD': 'TD', 'B3-TD': 'B3' };
const COR_FONTE = { 'RFB-IRPF': 'var(--irpf)', 'FGC': 'var(--fgc)', 'TD': 'var(--td)', 'B3-TD': 'var(--b3)' };
const COR_CAMADA = { 'Landing': 'var(--landing)', 'Bronze': 'var(--bronze)', 'Silver': 'var(--silver)', 'Gold': 'var(--gold)', 'Serving': 'var(--serving)', 'Laboratório': 'var(--lab)' };
const CONFIGS = ['B0', 'G0', 'G1', 'A1', 'A3'];
const NOME_TIPO = { percentual: 'percentual', valor: 'valor em R$', prazo: 'prazo', horario: 'horário', booleano: 'sim ou não', numero: 'número' };

const curto = id => { const [f, l] = id.split(':'); return `${CURTA[f] || f} ${l}`; };
const local = id => id.split(':')[1];
const nomeFonte = id => (FON.get(id.split(':')[0]) || {}).nome || id.split(':')[0];
// O valor na forma canônica da base ("pct:17.5", "brl:20000", "prazo:2:du"...) escrito como gente lê
function legivel(v) {
  if (v === null || v === undefined) return '—';
  if (v === 'abstencao') return 'abstenção';
  if (v === '?falha') return 'falha técnica';
  if (v.startsWith('?')) return `“${v.slice(1)}” (fora do formato)`;
  const [k, a, b] = v.split(':');
  if (k === 'pct') return num(+a) + '%';
  if (k === 'brl') return brl(+a);
  if (k === 'num') return num(+a);
  if (k === 'bool') return a === 'sim' ? 'sim' : 'não';
  if (k === 'hora') return +b ? `${+a}h${b}` : `${+a}h`;
  if (k === 'prazo') {
    const n = +a, um = n === 1;
    const u = { du: um ? 'dia útil' : 'dias úteis', d: um ? 'dia' : 'dias', m: um ? 'mês' : 'meses', a: um ? 'ano' : 'anos', h: um ? 'hora' : 'horas' }[b] || b;
    return `${n} ${u}`;
  }
  return v;
}
function classeValor(v, gulosa) {
  if (v === 'abstencao') return 'abst';
  if (v === null || v === undefined || v.startsWith('?')) return 'fora';
  return v === gulosa ? 'igual' : 'outra';
}
const COR_CLASSE = { igual: 'var(--acento)', outra: 'var(--outra)', abst: 'var(--abst)', fora: 'var(--fora)' };

// Texto com os valores marcados: m1 = valor da resposta (amarelo), m2 = valor do gabarito (verde)
function comMarcas(texto, m1 = [], m2 = []) {
  const pontos = new Set([0, texto.length]);
  for (const [a, b] of [...m1, ...m2]) { pontos.add(a); pontos.add(b); }
  const cortes = [...pontos].sort((x, y) => x - y);
  let out = '';
  for (let i = 0; i < cortes.length - 1; i++) {
    const a = cortes[i], b = cortes[i + 1];
    const em1 = m1.some(([x, y]) => x <= a && b <= y), em2 = m2.some(([x, y]) => x <= a && b <= y);
    const s = esc(texto.slice(a, b));
    out += em1 && em2 ? `<mark class="ambos">${s}</mark>` : em1 ? `<mark>${s}</mark>` : em2 ? `<mark class="gab">${s}</mark>` : s;
  }
  return out;
}
function trechoHTML(u, { rotulo = '', papel = '', m1 = [], m2 = [], citado = false, apagado = false, extra = '' } = {}) {
  return `<div class="trecho${citado ? ' citado' : ''}${apagado ? ' apagado' : ''}">
    <header>${rotulo ? `<span class="rot">${esc(rotulo)}</span>` : ''}<span class="dado">${esc(u.id)}</span>
      ${papel ? `<span class="chip">${esc(papel)}</span>` : ''}<span class="cab">${esc(u.cabecalho)}</span>
      <span class="cab">${num(u.caracteres)} caracteres</span>${extra}</header>
    <div class="txt">${comMarcas(u.conteudo, m1, m2)}</div></div>`;
}

// ======================================================================================================
// 1. Linhagem dos arquivos
// ======================================================================================================
const ARQ = new Map(L.arquivos.map(a => [a.id, a]));
const LIG = L.ligacoes;
const LG = { w: 178, h: 46, col: [20, 232, 444, 656, 868, 1080], larg: 1278, alt: 520 };
const POS_ARQ = {
  'landing': [0, 150], 'bronze/manifesto.jsonl': [1, 100], 'bronze/paginas.jsonl': [1, 200], 'silver/unidades.jsonl': [2, 150],
  'gold/unidades.jsonl': [3, 56], 'gold/quarentena.jsonl': [3, 118], 'gold/embeddings.npy': [3, 180], 'gold/indice.json': [3, 242],
  'bronze/buscas.jsonl': [4, 100], 'bronze/respostas.jsonl': [4, 210],
  'laboratorio/perguntas.jsonl': [1, 372], 'laboratorio/divisao.json': [2, 452], 'laboratorio/tau.json': [4, 372], 'laboratorio/resultados_teste.json': [5, 452],
};
const nomeArq = a => a.id === 'landing' ? 'landing/' : a.id.split('/').pop();
const pastaArq = a => a.id === 'landing' ? '' : a.id.split('/')[0] + '/ · ';
const somaFontes = L.fontes.reduce((s, f) => s + (f.bytes || 0), 0);
function linhasArq(a) {
  if (a.id === 'landing') return `${L.fontes.length} arquivos · ${num(somaFontes / 1048576, 1)} MB`;
  if (a.id === 'gold/embeddings.npy') return `${num(a.linhas)} × ${num(PAR.dimensao)} números`;
  if (a.id === 'bronze/paginas.jsonl') return `${num(a.linhas)} páginas`;
  if (a.linhas === 1) return '1 objeto';
  return `${num(a.linhas)} linhas`;
}
const n = L.resumo;
const respostasPorProc = (() => { const c = {}; for (const p of L.perguntas) for (const x of p.chamadas) { const k = x.processador || 'não registrado'; c[k] = (c[k] || 0) + 1; } return c; })();
const PASSOS_LINHAGEM = [
  { titulo: 'Landing', grupo: 'Artefato', foco: ['landing'], texto: () => {
      const fs = L.fontes.map(f => `<li><span class="dado">${esc(f.arquivo)}</span>: ${esc(f.nome)}, ${num(f.paginas)} ${f.paginas === 1 ? 'página' : 'páginas'}, ${num(f.bytes / 1024, 0)} KB</li>`).join('');
      return `<h4>1. Landing: os arquivos como vieram</h4><p>Os 4 arquivos foram salvos à mão do site de cada fonte e ficam como vieram: nenhuma etapa os altera. A landing é o ponto de partida da linhagem: tudo o que vem depois pode ser refeito a partir dela.</p><ul>${fs}</ul>`; } },
  { titulo: 'Bronze', grupo: 'Artefato', foco: ['bronze/manifesto.jsonl', 'bronze/paginas.jsonl'], texto: () =>
      `<h4>2. Bronze: o manifesto e o texto bruto</h4><p>A ingestão calcula o SHA-256 de cada arquivo (a impressão digital: um único byte diferente muda o hash inteiro) e grava no manifesto a fonte, a URL, a data em que a vigência foi conferida, o filtro e o extrator. O texto de cada página vai para <code>paginas.jsonl</code> sem interpretação: ${num(L.fontes.reduce((s, f) => s + f.paginas, 0))} páginas, das quais ${num((FON.get('RFB-IRPF') || {}).paginas)} são do PDF da Receita.</p><p>Hoje, os ${L.fontes.length} SHA-256 da landing foram recalculados e conferem com o manifesto.</p>` },
  { titulo: 'Silver', grupo: 'Artefato', foco: ['silver/unidades.jsonl'], texto: () => {
      const r = L.fontes.map(f => `${esc(CURTA[f.id])} ${f.unidades.silver}`).join(' · ');
      return `<h4>3. Silver: ${num(L.unidades.length)} unidades no mesmo esquema</h4><p>Um conector por formato transforma o texto bruto em unidades de conhecimento: uma por pergunta (Receita), por artigo (FGC) ou por seção (Tesouro Direto e B3), todas com os mesmos campos (fonte, seção, título, texto). A unidade com mais de ${num(PAR.limite_unidade)} caracteres vira partes (<code>q725.1</code>, <code>q725.2</code>), cada uma com o título da unidade inteira. O filtro da Receita deixa só o capítulo de aplicações financeiras (perguntas 704 a 745).</p><p>Por fonte: ${r}.</p>`; } },
  { titulo: 'Gold', grupo: 'Artefato', foco: ['gold/unidades.jsonl', 'gold/quarentena.jsonl'], texto: () => {
      const q = L.unidades.filter(u => u.camada === 'quarentena').map(u => `<li><span class="dado">${esc(u.id)}</span>: ${esc(u.motivo)} — “${esc(trunc(u.conteudo, 90))}”</li>`).join('');
      const ng = L.unidades.filter(u => u.camada === 'gold').length, nq = L.unidades.length - ng;
      return `<h4>4. Gold: o controle de qualidade</h4><p>Só é publicada a unidade que passa em quatro regras: não é um artigo inteiro revogado, tem ao menos 40 caracteres, tem ao menos metade de letras (PDF mal extraído vira símbolos) e não repete outra. A gold tem ${ng} unidades; ${nq} ficaram na quarentena, com o motivo:</p><ul>${q}</ul><p>Reconciliação: silver = gold + quarentena (${L.unidades.length} = ${ng} + ${nq}), conferida de novo pelo exportador. A busca só enxerga a gold.</p>`; } },
  { titulo: 'Índice', grupo: 'Artefato', foco: ['gold/embeddings.npy', 'gold/indice.json'], texto: () =>
      `<h4>5. O índice: vetores e identidade</h4><p>O <code>${esc(PAR.embed)}</code> transforma cada unidade publicada num vetor de ${num(PAR.dimensao)} números (o que a busca densa compara). O <code>indice.json</code> guarda a identidade do índice: o digest do modelo de embeddings e o hash da lista de ids (<code>${esc(PAR.indice_sha)}</code>). Toda busca e toda resposta gravadas levam esse identificador: se o índice mudar, dá para saber quais respostas foram feitas sobre o índice antigo.</p>` },
  { titulo: 'Gabarito', grupo: 'Laboratório', foco: ['laboratorio/perguntas.jsonl'], texto: () => {
      const e = n.todas.estratos;
      return `<h4>6. O gabarito: ${num(L.perguntas.length)} perguntas conferidas</h4><p>${e.A} perguntas com resposta na base (o grupo A, com a unidade de evidência anotada) e ${e.C} sem resposta na base (o grupo C: o certo é abster-se). Cada uma foi conferida à mão contra o trecho original e, de novo, pelo <code>conferir.py</code>, que lê os 4 originais da landing com extratores próprios, por fora da base (a seta tracejada).</p><p>A base não lê o gabarito: do arquivo, o <code>responder</code> usa só o texto da pergunta.</p>`; } },
  { titulo: 'Divisão', grupo: 'Laboratório', foco: ['laboratorio/divisao.json'], texto: () =>
      `<h4>7. A divisão validação/teste, antes das respostas novas</h4><p>O sorteio foi feito uma vez, por grupo (com e sem resposta na base), com a semente 2026: ${n.validacao.n} perguntas na validação (das quais ${n.piloto.n} do piloto, que orientou a instrução) e ${n.teste.n} no teste. O hash SHA-256 da lista de teste é o compromisso: se ela mudasse depois de olhar os resultados, o hash denunciaria. O avaliador confere esse hash antes de avaliar.</p>` },
  { titulo: 'Buscas', grupo: 'Serving', foco: ['bronze/buscas.jsonl'], texto: () =>
      `<h4>8. Buscas</h4><p>Para cada pergunta, a busca híbrida grava as três listas de ${PAR.n} unidades: BM25 (palavras), densa (sentido) e a fusão RRF das duas. ${ARQ.get('bronze/buscas.jsonl').linhas} linhas: ${L.perguntas.length} perguntas do gabarito e ${L.origem.consultas_avulsas_fora_do_gabarito.length} consulta avulsa de teste da base (fora do experimento). Hoje a BM25 e a fusão foram recalculadas para as ${L.perguntas.length} perguntas e deram as listas gravadas.</p>` },
  { titulo: 'Respostas', grupo: 'Serving', foco: ['bronze/respostas.jsonl'], texto: () => {
      const proc = Object.entries(respostasPorProc).map(([k, v]) => `${esc(k)} ${num(v)}`).join(' · ');
      return `<h4>9. Respostas: ${num(ARQ.get('bronze/respostas.jsonl').linhas)} chamadas ao modelo</h4><p>Cada pergunta teve 7 chamadas, sempre na mesma ordem: a gulosa (temperatura 0), 5 amostras (temperatura 0,7, sementes 2027 a 2031) e a sem base (LLM). São ${num(L.perguntas.length * 7)} chamadas do gabarito mais 6 da consulta avulsa. Cada linha guarda o contexto, o hash da mensagem, a semente, os tempos e o processador. Processador das chamadas do gabarito: ${proc} (as do piloto, de 13/10, são anteriores ao registro do processador; o <code>ollama ps</code> daquele dia mostrou 100% CPU).</p><p>A resposta do LLM é tratada como um dado bruto não confiável: por isso fica na bronze.</p>`; } },
  { titulo: 'τ', grupo: 'Laboratório', foco: ['laboratorio/tau.json'], texto: () => {
      const t = n.validacao.tau.tabela_validacao_P_R_F1;
      const linhas = Object.entries(t).map(([k, [P, R, F]]) => `τ = ${num(+k, 1)}: P = ${num(P, 2)}, R = ${num(R, 2)}, F1 = ${num(F, 2)}`).join('\n');
      return `<h4>10. O limiar τ, escolhido só na validação</h4><p>Com 5 amostras, a consistência só assume 6 valores (0; 0,2; ...; 1), então só 5 limiares são úteis. O escolhido é o de maior F1 do artefato (RAG+C+V) nas ${n.validacao.n} perguntas da validação; no empate, o maior (mais conservador):</p><div class="formula">${linhas}</div><p>τ = ${num(TAU, 1)}. Desse ponto em diante nada mais muda.</p>`; } },
  { titulo: 'Congelamento', grupo: 'Laboratório', foco: ['laboratorio/tau.json'], arestas: ['laboratorio/tau.json>laboratorio/resultados_teste.json'], texto: () => {
      const g = L.origem.git;
      return `<h4>11. Congelamento: commit e tag</h4><p>Antes de olhar o teste, o código, as perguntas, a divisão, as respostas e o τ foram gravados num commit com a tag <code>protocolo-congelado</code>${g ? ` (commit <code>${esc(g.commit)}</code>)` : ''}. A regra que invalida o experimento se quebrada: instrução, modelo, fontes e τ só mudam olhando a validação. A seta destacada só pode ser percorrida uma vez.</p>`; } },
  { titulo: 'Teste', grupo: 'Laboratório', foco: ['laboratorio/resultados_teste.json'], texto: () => {
      const o = n.teste.oficial, h1 = o.H1_A3_vs_G0.P, h2 = o.H2_consistencia;
      return `<h4>12. O teste, uma vez</h4><p>As ${n.teste.n} perguntas do teste foram julgadas com τ = ${num(TAU, 1)}. H₁ (o artefato, RAG+C+V, erra menos que a base sem controle, RAG): Δ = ${num(h1.delta, 2)} na precisão, IC 95% de ${num(h1.ic95[0], 2)} a ${num(h1.ic95[1], 2)}, p unilateral = ${num(h1.p_unilateral, 3)}: H₀ rejeitada. H₁′ (a consistência separa certas de erradas): G = ${num(h2.G, 2)}, p (permutação) = ${num(h2.p_permutacao, 2)}: não. Os detalhes estão na parte <a href="#perguntas" data-ir="perguntas">Perguntas e resultado</a>.</p>`; } },
];
let selArquivo = null, passoLinhagem = 0;
function antepassados(id, dir) {                // dir 'cima': de onde vem; 'baixo': para onde vai
  const out = new Set(), fila = [id];
  while (fila.length) {
    const a = fila.pop();
    for (const l of LIG) {
      const [de, para] = dir === 'cima' ? [l.para, l.de] : [l.de, l.para];
      if (de === a && !out.has(para)) { out.add(para); fila.push(para); }
    }
  }
  return out;
}
function aparecimentoArquivo(id) { return PASSOS_LINHAGEM.findIndex(p => p.foco.includes(id)); }
function desenharLinhagem() {
  const i = passoLinhagem, passo = PASSOS_LINHAGEM[i];
  const cima = selArquivo ? antepassados(selArquivo, 'cima') : null, baixo = selArquivo ? antepassados(selArquivo, 'baixo') : null;
  const naSel = id => !selArquivo || id === selArquivo || cima.has(id) || baixo.has(id);
  const pos = id => { const [c, y] = POS_ARQ[id]; return { x: LG.col[c], y }; };
  let s = `<svg xmlns="http://www.w3.org/2000/svg" width="${LG.larg}" height="${LG.alt}" viewBox="0 0 ${LG.larg} ${LG.alt}" role="img" aria-label="Linhagem dos arquivos do experimento">`;
  s += `<text class="col" x="20" y="18">Artefato · base.py</text><text x="232" y="18" class="num">landing → bronze → silver → gold → serving</text>`;
  ['Landing', 'Bronze', 'Silver', 'Gold', 'Serving'].forEach((c, k) => {
    s += `<text class="col" x="${LG.col[k]}" y="42" style="fill:${COR_CAMADA[c]}">${c}</text>`;
  });
  s += `<line x1="12" x2="${LG.larg - 12}" y1="324" y2="324" stroke="var(--borda)" stroke-dasharray="4 4"/>`;
  s += `<text class="col" x="20" y="350" style="fill:var(--lab)">Laboratório · avaliar.py</text><text x="232" y="350" class="num">não chama o modelo · a base não lê o gabarito</text>`;
  for (const l of LIG) {
    const a = pos(l.de), b = pos(l.para);
    const ap = Math.max(aparecimentoArquivo(l.de), aparecimentoArquivo(l.para));
    const chave = `${l.de}>${l.para}`;
    const est = (passo.arestas || []).includes(chave) ? 'foco' : ap > i ? 'futuro' : passo.foco.includes(l.para) && ap === i ? 'foco' : 'feito';
    let d;
    if (b.x > a.x + LG.w - 1) d = curva(a.x + LG.w, a.y + LG.h / 2, b.x, b.y + LG.h / 2);
    else { const x = a.x + LG.w / 2; d = `M${x},${a.y + LG.h} C${x},${a.y + LG.h + 40} ${b.x + LG.w / 2},${b.y - 40} ${b.x + LG.w / 2},${b.y}`; }
    const tracejada = l.de === 'landing' && l.para === 'laboratorio/perguntas.jsonl';
    const fora = selArquivo && !(naSel(l.de) && naSel(l.para) && (l.de === selArquivo || l.para === selArquivo || (cima.has(l.de) && (cima.has(l.para) || l.para === selArquivo)) || (baixo.has(l.para) && (baixo.has(l.de) || l.de === selArquivo))));
    s += `<path class="aresta ${est}${tracejada ? ' tracejada' : ''}${fora ? ' apagado-sel' : ''}" d="${d}"><title>${esc(l.etapa)} — ${esc(l.comando)}</title></path>`;
  }
  // a tag entre o τ e o teste
  const ap = aparecimentoArquivo('laboratorio/resultados_teste.json');
  if (i >= ap - 1) {                             // a tag fica sobre a seta τ -> teste
    const a = pos('laboratorio/tau.json'), b = pos('laboratorio/resultados_teste.json');
    const mx = (a.x + LG.w + b.x) / 2, my = (a.y + b.y + LG.h) / 2;
    s += `<g transform="translate(${mx - 62},${my - 10})"><rect width="124" height="20" rx="10" fill="var(--superficie)" stroke="var(--destaque)"/><text x="62" y="10" dy=".35em" text-anchor="middle" class="mono" style="font-size:10px">protocolo-congelado</text></g>`;
  }
  for (const a of L.arquivos) {
    const p = pos(a.id), ap2 = aparecimentoArquivo(a.id);
    const est = ap2 > i ? 'futuro' : passo.foco.includes(a.id) ? 'foco' : 'feito';
    const cor = COR_CAMADA[a.camada];
    s += `<g class="no clicavel ${est}${est === 'futuro' ? '' : ''}${selArquivo === a.id ? ' sel' : ''}${naSel(a.id) ? '' : ' apagado-sel'}" data-arquivo="${esc(a.id)}" transform="translate(${p.x},${p.y})" tabindex="0" role="button" aria-label="${esc(a.rotulo)}">
      <title>${esc(a.descricao)}</title>
      <rect class="fundo" width="${LG.w}" height="${LG.h}" rx="5" style="fill:color-mix(in srgb, ${cor} 10%, var(--superficie));stroke:color-mix(in srgb, ${cor} 60%, var(--borda))"/>
      <text class="mono" x="10" y="18" style="font-weight:600">${esc(nomeArq(a))}</text>
      <text class="num" x="10" y="35">${esc(pastaArq(a) + linhasArq(a))}</text></g>`;
  }
  s += '</svg>';
  $('#tela-linhagem').innerHTML = s;
  $('#exp-linhagem').innerHTML = passo.texto();
  const foco = passo.foco.map(id => pos(id).x);
  seguir($('#tela-linhagem'), Math.min(...foco), Math.max(...foco) + LG.w);
}
function fichaArquivo(id) {
  const a = ARQ.get(id);
  if (!a) { $('#ficha-arquivo').innerHTML = '<p class="nada">Clique num arquivo do desenho para ver a ficha dele: o que guarda, os campos, quem o grava e quem o lê.</p>'; return; }
  const entra = LIG.filter(l => l.para === id), sai = LIG.filter(l => l.de === id);
  const lista = ls => ls.length ? `<ul style="margin:0;padding-left:18px">${ls.join('')}</ul>` : '<span class="nada">nenhum</span>';
  const landing = id === 'landing' ? `<dt>arquivos</dt><dd>${L.fontes.map(f => `<div><span class="dado">${esc(f.arquivo)}</span> ${f.sha256_confere ? '<span class="sim">✓ SHA-256 confere</span>' : '<span class="nada">não conferido</span>'}<br><span class="dado" style="color:var(--suave)">${esc(f.sha256.slice(0, 32))}…</span></div>`).join('')}</dd>` : '';
  $('#ficha-arquivo').innerHTML = `<dl>
    <dt>arquivo</dt><dd class="dado">${esc(a.rotulo)}</dd>
    <dt>camada</dt><dd><span class="chip"><span class="ponto" style="background:${COR_CAMADA[a.camada]}"></span>${esc(a.camada)}</span></dd>
    <dt>guarda</dt><dd>${esc(a.descricao)}</dd>
    <dt>tamanho</dt><dd>${esc(linhasArq(a))}</dd>
    <dt>campos</dt><dd class="dado">${a.campos.map(esc).join(', ')}</dd>
    ${a.sha256 ? `<dt>SHA-256</dt><dd class="dado">${esc(a.sha256.slice(0, 24))}… <button class="copiar" data-copiar="${esc(a.sha256)}">copiar</button></dd>` : ''}
    ${landing}
    <dt>vem de</dt><dd>${lista(entra.map(l => `<li><span class="dado">${esc(ARQ.get(l.de).rotulo)}</span>: ${esc(l.etapa)} <code>${esc(l.comando)}</code></li>`))}</dd>
    <dt>vai para</dt><dd>${lista(sai.map(l => `<li><span class="dado">${esc(ARQ.get(l.para).rotulo)}</span>: ${esc(l.etapa)}</li>`))}</dd>
  </dl>`;
}
const legendaLinhagem = Object.entries(COR_CAMADA).map(([c, v]) => `<span><i style="background:color-mix(in srgb, ${v} 25%, var(--superficie));border-color:${v}"></i>${c}</span>`).join('') +
  '<span>clique num arquivo: o que vem antes e o que vem depois ficam acesos</span>';

// ======================================================================================================
// 2. Fontes e unidades
// ======================================================================================================
function desenharFontes() {
  $('#cartoes-fontes').innerHTML = L.fontes.map(f => {
    const q = L.unidades.filter(u => u.fonte === f.id && u.camada === 'quarentena');
    return `<div class="painel fonte">
      <h3><span class="ponto" style="width:10px;height:10px;border-radius:50%;background:${COR_FONTE[f.id]};display:inline-block"></span>${esc(f.nome)}</h3>
      <dl><dt>arquivo</dt><dd class="dado">${esc(f.arquivo)}</dd>
        <dt>origem</dt><dd><a href="${esc(f.url)}" target="_blank" rel="noopener">${esc(f.url.replace(/^https?:\/\//, '').slice(0, 42))}…</a></dd>
        <dt>tamanho</dt><dd>${num(f.paginas)} ${f.paginas === 1 ? 'página' : 'páginas'} · ${num(f.bytes / 1024, 0)} KB</dd>
        <dt>vigência</dt><dd>conferida em ${esc(f.vigencia_conferida_em.split('-').reverse().join('/'))}</dd>
        <dt>extrator</dt><dd class="dado">${esc(f.extrator)}${f.filtro ? `<br>filtro ${esc(f.filtro)}` : ''}</dd>
        <dt>SHA-256</dt><dd class="dado">${esc(f.sha256.slice(0, 16))}… ${f.sha256_confere ? '<span class="sim">✓</span>' : ''}</dd></dl>
      <div class="fluxo"><span class="chip" style="border-color:var(--silver)">silver ${f.unidades.silver}</span>→<span class="chip" style="border-color:var(--gold)">gold ${f.unidades.gold}</span>${f.unidades.quarentena ? `<span class="chip" style="border-color:var(--erro);color:var(--erro)">quarentena ${f.unidades.quarentena}: ${esc(q.map(u => u.motivo).join(', '))}</span>` : ''}</div>
    </div>`;
  }).join('');
  pintarUnidades();
}
let metrica = lembrar('metrica', 'contexto'), selUnidade = null;
function valorMetrica(u) { const x = u.uso[metrica]; return Array.isArray(x) ? x.length : x; }
function pintarUnidades() {
  const max = Math.max(1, ...L.unidades.map(valorMetrica));
  $('#grade-unidades').innerHTML = L.fontes.map(f => {
    const us = L.unidades.filter(u => u.fonte === f.id);
    return `<div><h4><span class="ponto" style="width:9px;height:9px;border-radius:50%;background:${COR_FONTE[f.id]};display:inline-block"></span>${esc(f.nome)} <span class="nada" style="font-weight:400">${us.length} unidades</span></h4>
      <div class="pilhas">${us.map(u => {
        const v = valorMetrica(u), t = v / max;
        const fundo = u.camada === 'quarentena' ? 'var(--superficie)' : `color-mix(in srgb, ${COR_FONTE[f.id]} ${Math.round(8 + 72 * t)}%, var(--superficie))`;
        const claro = t > 0.55 && u.camada !== 'quarentena' ? 'color:var(--fundo);' : '';
        return `<button class="un${u.camada === 'quarentena' ? ' retida' : ''}" style="background:${fundo};${claro}" data-un="${esc(u.id)}" aria-pressed="${selUnidade === u.id}" title="${esc(u.id)}: ${v}${u.motivo ? ' · quarentena: ' + esc(u.motivo) : ''}">${esc(local(u.id))}</button>`;
      }).join('')}</div></div>`;
  }).join('') + `<div class="legenda" style="padding:0"><span>cor mais forte = mais perguntas</span><span><i style="border-style:dashed;border-color:var(--erro)"></i>na quarentena (a busca não a vê)</span><span>máximo: ${max}</span></div>`;
}
function fichaUnidade(id) {
  const u = UN.get(id);
  if (!u) { $('#ficha-unidade').innerHTML = '<p class="nada">Clique numa unidade para ler o texto dela e ver as perguntas que dependeram dela: se a fonte mudar, são essas as respostas a refazer.</p>'; return; }
  const botoes = ids => ids.length ? `<div class="lista-perguntas">${ids.map(q => `<button data-pergunta="${esc(q)}" title="${esc(PQ.get(q).pergunta)}">${esc(q)}</button>`).join('')}</div>` : '<span class="nada">nenhuma</span>';
  $('#ficha-unidade').innerHTML = `<div style="display:flex;flex-direction:column;gap:10px">
    <dl style="display:grid;grid-template-columns:auto 1fr;gap:3px 10px;margin:0;font-size:13px">
      <dt class="nada">id</dt><dd style="margin:0" class="dado">${esc(u.id)}</dd>
      <dt class="nada">camada</dt><dd style="margin:0">${u.camada === 'gold' ? 'gold (publicada)' : `<span class="nao">quarentena: ${esc(u.motivo)}</span>`}</dd>
      <dt class="nada">seção</dt><dd style="margin:0">${esc(u.secao)}</dd>
      <dt class="nada">tamanho</dt><dd style="margin:0">${num(u.caracteres)} caracteres (com o cabeçalho)</dd>
      <dt class="nada">nas listas</dt><dd style="margin:0">BM25 ${u.uso.bm25} · densa ${u.uso.densa} · 5 primeiras da híbrida ${u.uso.hibrida}</dd></dl>
    ${trechoHTML(u)}
    <div><div class="titulo-painel" style="padding:0 0 6px">No contexto de ${u.uso.contexto.length} perguntas</div>${botoes(u.uso.contexto)}</div>
    <div><div class="titulo-painel" style="padding:0 0 6px">Citada pela gulosa em ${u.uso.citada.length}</div>${botoes(u.uso.citada)}</div>
    <div><div class="titulo-painel" style="padding:0 0 6px">Evidência de ${u.uso.evidencia.length}</div>${botoes(u.uso.evidencia)}</div></div>`;
}

// ======================================================================================================
// 3. Passo a passo de uma pergunta
// ======================================================================================================
const G = { linha: 24, alt: 18, topo: 50,
  x: { q: 10, b: 152, d: 296, h: 446, t: 626, r: 796, c: 1000, g: 1140, j: 1280 },
  w: { q: 118, b: 128, d: 128, h: 152, t: 140, r: 168, c: 108, g: 108, j: 92 } };
G.larg = G.x.j + G.w.j + 12;
G.altura = G.topo + 20 * G.linha + 24;
const yLinha = k => G.topo + k * G.linha;
const RE_ROTULO = /^\s*\[?T(\d+)\]?\s*$/i;
function rotuloValido(c, k) { const m = RE_ROTULO.exec(c || ''); return m && +m[1] >= 1 && +m[1] <= k ? +m[1] : null; }

function passosDaPergunta(p) {
  const passos = [];
  const k = p.contexto.length;
  const rag = p.chamadas.filter(c => c.execucao === 'rag').sort((a, b) => a.amostra - b.amostra);
  const gul = rag.find(c => c.amostra === -1);
  const amostras = rag.filter(c => c.amostra >= 0);
  const b0 = p.chamadas.find(c => c.execucao === 'sem_base');
  const ev = new Set(p.evidencias);
  const val = p.validacao, dec = p.decisao;
  const posEv = (lista, campo) => p.evidencia.map(e => `${esc(e.id)} ${e[campo] ? `na posição ${e[campo]}` : `fora das ${PAR.n}`}`).join('; ');
  const resumoEv = campo => p.estrato === 'A' && p.evidencia.length ? ` <span class="estrela">★</span> A evidência do gabarito: ${posEv(null, campo)}.` : '';

  // 1. a pergunta
  passos.push({ chave: 'pergunta', titulo: 'A pergunta', grupo: 'Pergunta', foco: ['q'], novo: ['q'], col: ['q'],
    vars: { id: p.id, tipo: NOME_TIPO[p.tipo], conjunto: p.conjunto === 'teste' ? 'teste' : p.piloto ? 'validação (piloto)' : 'validação' },
    exp: `<h4>A pergunta chega à base</h4><p>A base recebe só o texto. O gabarito (a resposta certa e se a base tem a resposta) fica no laboratório e só aparece no último passo, quando o juiz compara.</p><p>O tipo (<b>${esc(NOME_TIPO[p.tipo])}</b>) diz como ler os valores das respostas. No experimento ele vem do gabarito; na consulta avulsa (<code>python base.py perguntar</code>) é deduzido da própria resposta.</p>`,
    det: () => `<p>Pergunta <span class="dado">${esc(p.id)}</span>, do conjunto de ${p.conjunto === 'teste' ? 'teste (sorteado antes das respostas e avaliado uma única vez)' : p.piloto ? 'validação; foi uma das 20 do piloto, que orientaram a instrução' : 'validação, usada para escolher o τ'}.</p>` });

  // 2. os termos
  const termosOk = p.busca.termos.filter(t => t.idf !== null);
  const tMax = [...termosOk].sort((a, b) => b.idf - a.idf)[0];
  const semIdf = p.busca.termos.filter(t => t.idf === null).map(t => `“${esc(t.termo)}”`);
  passos.push({ chave: 'termos', titulo: 'Termos da busca lexical', grupo: 'Pergunta', foco: ['q'], novo: [], col: ['q', 'b'],
    vars: { termos: p.busca.termos.map(t => t.termo).join(', ') },
    exp: `<h4>A busca lexical quebra a pergunta em termos</h4><p>O texto vai para minúsculas, sem acento, e é dividido em palavras; saem as palavras vazias (“de”, “o”, “qual”...). Ficam ${p.busca.termos.length} termos. O peso de cada um é o IDF: quanto mais raro na base, mais pesa.</p>
      <div class="formula">idf(t) = ln(1 + (N − df + 0,5) / (df + 0,5))     N = ${PAR.bm25.n_unidades} unidades publicadas${tMax ? `\nidf(“${tMax.termo}”) = ln(1 + (${PAR.bm25.n_unidades} − ${tMax.df} + 0,5) / (${tMax.df} + 0,5)) = ${num(tMax.idf, 3)}` : ''}</div>
      ${tMax ? `<p>O termo mais raro é “${esc(tMax.termo)}”, que aparece em ${tMax.df} ${tMax.df === 1 ? 'unidade' : 'unidades'}.</p>` : ''}
      ${semIdf.length ? `<p>${semIdf.join(', ')} não ${semIdf.length === 1 ? 'aparece' : 'aparecem'} em nenhuma unidade: não ajuda${semIdf.length === 1 ? '' : 'm'} a busca lexical. Só a densa pode achar o sentido ${semIdf.length === 1 ? 'dele' : 'deles'}.</p>` : ''}`,
    det: () => {
      const max = Math.max(...termosOk.map(t => t.idf), 1);
      return `<div class="rolagem"><table><thead><tr><th>termo</th><th class="n">df (unidades com o termo)</th><th class="n">idf</th><th style="width:40%">peso</th></tr></thead><tbody>${p.busca.termos.map(t =>
        `<tr><td class="dado">${esc(t.termo)}</td><td class="n">${t.df}</td><td class="n">${t.idf === null ? '—' : num(t.idf, 3)}</td><td>${t.idf === null ? '<span class="nada">não aparece na base</span>' : `<div class="barra"><span style="width:${100 * t.idf / max}%;background:var(--acento)"></span></div>`}</td></tr>`).join('')}</tbody></table></div>`;
    } });

  // 3. BM25
  const b1 = p.busca.bm25[0];
  const parc1 = b1 ? Object.entries(b1.parcelas).sort((a, b) => b[1] - a[1]) : [];
  const tTop = parc1[0];
  const idfDe = t => (p.busca.termos.find(x => x.termo === t) || {}).idf;
  passos.push({ chave: 'bm25', titulo: 'BM25', grupo: 'Busca', foco: ['b:1', ...p.evidencia.filter(e => e.pos_bm25).map(e => 'b:' + e.pos_bm25)], novo: p.busca.bm25.map(x => 'b:' + x.pos), col: ['b'],
    vars: { 'bm25[1]': b1 ? `${b1.id} (${num(b1.nota, 3)})` : '—' },
    exp: `<h4>BM25: as ${p.busca.bm25.length} unidades com mais termos da pergunta</h4><p>Para cada unidade, soma-se uma parcela por termo da pergunta que ela contém. A parcela cresce com o IDF e com a frequência f do termo na unidade, mas satura (a 10ª repetição vale pouco) e é descontada nas unidades longas.</p>
      <div class="formula">parcela(t) = idf × f × (k₁ + 1) / (f + k₁ × (1 − b + b × |d| / média))     k₁ = ${num(PAR.bm25.k1)}, b = ${num(PAR.bm25.b, 2)}, média = ${num(PAR.bm25.media_termos, 1)} termos${b1 && tTop ? `\n1ª: ${b1.id}, |d| = ${b1.termos_na_unidade} termos\nparcela(“${tTop[0]}”) = ${num(idfDe(tTop[0]), 3)} × ${b1.f[tTop[0]]} × ${num(PAR.bm25.k1 + 1, 1)} / (${b1.f[tTop[0]]} + ${num(PAR.bm25.k1, 1)} × (1 − ${num(PAR.bm25.b, 2)} + ${num(PAR.bm25.b, 2)} × ${b1.termos_na_unidade} / ${num(PAR.bm25.media_termos, 1)})) = ${num(tTop[1], 3)}\nnota = ${parc1.map(([t, v]) => num(v, 3)).join(' + ')} = ${num(b1.nota, 3)}` : ''}</div>
      <p>${b1 ? `A 1ª foi <span class="dado">${esc(b1.id)}</span>, de ${esc(nomeFonte(b1.id))}.` : 'Nenhuma unidade tem termos da pergunta.'}${resumoEv('pos_bm25')}</p>`,
    det: () => {
      const top = p.busca.bm25.slice(0, 8);
      const termos = p.busca.termos.map(t => t.termo);
      const cores = ['var(--fgc)', 'var(--irpf)', 'var(--b3)', 'var(--lab)', 'var(--td)', 'var(--outra)', 'var(--gold)', 'var(--landing)', 'var(--bronze)'];
      const cor = t => cores[termos.indexOf(t) % cores.length];
      const max = Math.max(...top.map(x => x.nota), 1);
      return `<div class="legenda" style="padding:0 0 8px">${termos.filter(t => top.some(x => x.parcelas[t])).map(t => `<span><i style="background:${cor(t)};border-color:${cor(t)}"></i>${esc(t)}</span>`).join('')}</div>
        <div class="rolagem"><table><thead><tr><th class="n">#</th><th>unidade</th><th class="n">nota</th><th style="width:46%">parcelas por termo</th></tr></thead><tbody>${top.map(x =>
        `<tr><td class="n">${x.pos}</td><td class="dado">${esc(x.id)}${ev.has(x.id) ? ' <span class="estrela">★</span>' : ''}</td><td class="n">${num(x.nota, 3)}</td><td><div class="barra" style="width:${100 * x.nota / max}%">${Object.entries(x.parcelas).sort((a, b) => b[1] - a[1]).map(([t, v]) => `<span title="${esc(t)}: ${num(v, 3)} (f = ${x.f[t]})" style="width:${100 * v / x.nota}%;background:${cor(t)}"></span>`).join('')}</div></td></tr>`).join('')}</tbody></table></div>`;
    } });

  // 4. densa
  passos.push({ chave: 'densa', titulo: 'Busca densa', grupo: 'Busca', foco: ['d:1', ...p.evidencia.filter(e => e.pos_densa).map(e => 'd:' + e.pos_densa)], novo: p.busca.densa.map((x, k) => 'd:' + (k + 1)), col: ['d'],
    vars: { 'densa[1]': p.busca.densa[0] || '—' },
    exp: `<h4>Busca densa: as ${p.busca.densa.length} unidades de sentido mais próximo</h4><p>O <code>${esc(PAR.embed)}</code> transforma a pergunta num vetor de ${num(PAR.dimensao)} números, como já tinha feito com cada unidade. A densa ordena as unidades pelo cosseno entre os dois vetores: acha o mesmo sentido escrito com outras palavras, onde a BM25 falha.</p><p>O registro guardou a ordem, não as similaridades (o vetor da pergunta não foi gravado); por isso aqui aparecem só as posições.${resumoEv('pos_densa')}</p>`,
    det: () => `<div class="rolagem"><table><thead><tr><th class="n">#</th><th>unidade</th><th>seção</th><th class="n">na BM25</th></tr></thead><tbody>${p.busca.densa.slice(0, 10).map((id, k) => {
      const pb = p.busca.bm25.findIndex(x => x.id === id) + 1;
      return `<tr><td class="n">${k + 1}</td><td class="dado">${esc(id)}${ev.has(id) ? ' <span class="estrela">★</span>' : ''}</td><td>${esc(trunc((UN.get(id) || {}).secao, 60))}</td><td class="n">${pb || '—'}</td></tr>`; }).join('')}</tbody></table></div><p class="nada" style="margin-top:8px">As 10 primeiras. “—” na última coluna: a BM25 não a pôs entre as ${PAR.n}.</p>` });

  // 5. RRF
  const h1 = p.busca.hibrida[0];
  const rrfConta = x => `1/(${PAR.rrf_k} + ${x.pos_bm25 ?? '∞'}) + 1/(${PAR.rrf_k} + ${x.pos_densa ?? '∞'}) = ${num(x.parcela_bm25, 5)} + ${num(x.parcela_densa, 5)} = ${num(x.rrf, 5)}`;
  passos.push({ chave: 'rrf', titulo: 'Fusão RRF', grupo: 'Busca', foco: [1, 2, 3, 4, 5].map(k => 'h:' + k), novo: p.busca.hibrida.map(x => 'h:' + x.pos), col: ['h'],
    arestasFoco: p.busca.hibrida.slice(0, PAR.k).flatMap(x => [x.pos_bm25 ? `b:${x.pos_bm25}>h:${x.pos}` : null, x.pos_densa ? `d:${x.pos_densa}>h:${x.pos}` : null]).filter(Boolean),
    vars: { 'híbrida[1..5]': p.busca.hibrida.slice(0, PAR.k).map(x => x.id).join(', ') },
    exp: `<h4>Fusão RRF: as duas listas juntas, pela posição</h4><p>Cada unidade ganha 1/(${PAR.rrf_k} + posição) de cada lista em que aparece; quem não aparece numa lista não ganha nada dela. A fusão usa só a posição, não a nota BM25 nem o cosseno, porque as duas escalas não são comparáveis.</p>
      <div class="formula">RRF(u) = Σ 1/(${PAR.rrf_k} + posição de u)${h1 ? `\n1ª: ${h1.id}: ${rrfConta(h1)}` : ''}${p.evidencia.filter(e => e.pos_hibrida && e.pos_hibrida > 1).map(e => { const x = p.busca.hibrida[e.pos_hibrida - 1]; return `\n★ ${x.id} (${x.pos}ª): ${rrfConta(x)}`; }).join('')}</div>
      <p>As ${PAR.k} primeiras são as <b>achadas</b>: vão para o contexto.${p.estrato === 'A' ? ` A evidência ${p.evidencia.some(e => e.pos_hibrida && e.pos_hibrida <= PAR.k) ? 'está entre elas' : 'não está entre elas'}.` : ''}</p>`,
    det: () => `<div class="rolagem"><table><thead><tr><th class="n">#</th><th>unidade</th><th class="n">pos. BM25</th><th class="n">1/(60+pos)</th><th class="n">pos. densa</th><th class="n">1/(60+pos)</th><th class="n">RRF</th></tr></thead><tbody>${p.busca.hibrida.slice(0, 10).map(x =>
      `<tr${x.pos <= PAR.k ? ' style="font-weight:600"' : ''}><td class="n">${x.pos}</td><td class="dado">${esc(x.id)}${ev.has(x.id) ? ' <span class="estrela">★</span>' : ''}</td><td class="n">${x.pos_bm25 ?? '—'}</td><td class="n">${num(x.parcela_bm25, 5)}</td><td class="n">${x.pos_densa ?? '—'}</td><td class="n">${num(x.parcela_densa, 5)}</td><td class="n">${num(x.rrf, 5)}</td></tr>`).join('')}</tbody></table></div><p class="nada" style="margin-top:8px">Em negrito, as ${PAR.k} achadas. Empate na nota: vence o id em ordem alfabética.</p>` });

  // 6. contexto
  const achadas = p.contexto.filter(x => x.papel === 'achada'), viz = p.contexto.filter(x => x.papel === 'vizinha');
  passos.push({ chave: 'contexto', titulo: 'Contexto', grupo: 'Busca', foco: p.contexto.map(x => 't:' + x.rotulo.slice(1)), novo: p.contexto.map(x => 't:' + x.rotulo.slice(1)), col: ['h', 't'],
    vars: { contexto: `${k} trechos, ${num(p.contexto_caracteres)} caracteres`, ['T1..T' + k]: p.contexto.map(x => `${x.rotulo}=${local(x.id)}`).join(' ') },
    exp: `<h4>O contexto: as achadas e as vizinhas, em até ${num(PAR.orcamento_contexto)} caracteres</h4><p>Entram as ${PAR.k} achadas, na ordem da fusão, enquanto couberem em ${num(PAR.orcamento_contexto)} caracteres (a 1ª entra sempre). Depois, se sobrar espaço, entra a unidade vizinha da mesma seção, logo após a sua achada: a regra costuma continuar no parágrafo seguinte, como na base de conhecimento da Cerebras.</p><p>Aqui: ${achadas.length} achadas + ${viz.length} ${viz.length === 1 ? 'vizinha' : 'vizinhas'} = ${k} trechos, ${num(p.contexto_caracteres)} caracteres.${p.fora_do_orcamento.length ? ` Ficaram de fora, por não caberem: ${p.fora_do_orcamento.map(esc).join(', ')}.` : ''} Os trechos recebem rótulos curtos, T1 a T${k}: um modelo de 3B copia “T2” sem errar.</p>`,
    det: () => p.contexto.map(x => trechoHTML(UN.get(x.id), { rotulo: x.rotulo, papel: x.papel === 'achada' ? `achada · ${x.pos_hibrida}ª da híbrida` : `vizinha de ${local(x.de)}` })).join('') });

  // 7. gulosa
  const kc = gul ? rotuloValido(gul.citacao, k) : null;
  const tCit = kc ? p.contexto[kc - 1] : null;
  const tokS = c => c.leitura_s > 0 ? num(c.tokens_lidos / c.leitura_s, 1) : '—';
  const mensagem = `PERGUNTA: ${p.pergunta}\n\nTRECHOS:\n` + p.contexto.map(x => { const u = UN.get(x.id); return `[${x.rotulo}] ${u.cabecalho}\n${u.conteudo}`; }).join('\n\n');
  passos.push({ chave: 'gulosa', titulo: 'Resposta gulosa', grupo: 'Modelo', foco: ['r:-1', ...(kc ? ['t:' + kc] : [])], novo: ['r:-1'], col: ['t', 'r'], arestasFoco: kc ? [`t:${kc}>r:-1`] : [],
    vars: { gulosa: gul ? (gul.falha ? 'falha técnica' : `${gul.status} “${gul.resposta}” ${gul.citacao}`) : '—', 'valor lido': legivel(gul && gul.valor) },
    exp: gul ? `<h4>A resposta gulosa (temperatura 0)</h4><p>O modelo (<code>${esc(PAR.modelo)}</code>, só na CPU) recebe a instrução e a mensagem: a pergunta e os trechos T1 a T${k}. Com temperatura 0, escolhe sempre o token mais provável: é a resposta que a base entregaria.</p>
      <p>Respondeu <b>${esc(gul.status)}</b>${gul.status === 'RESPONDE' ? `: “${esc(gul.resposta)}”, citando ${esc(gul.citacao || '(nada)')}` : ''}. A base lê o valor como <b>${esc(legivel(gul.valor))}</b>.</p>
      <p>Leitura: ${num(gul.tokens_lidos)} tokens em ${num(gul.leitura_s, 1)} s (${tokS(gul)} tokens/s); geração: ${num(gul.tokens_gerados)} tokens em ${num(gul.geracao_s, 1)} s.${gul.carga_s > 1 ? ` Antes, ${num(gul.carga_s, 1)} s para carregar o modelo na memória.` : ''}</p>` : '<h4>Sem resposta gulosa gravada</h4>',
    det: () => gul ? `<div style="display:flex;flex-direction:column;gap:10px"><div><div class="titulo-painel" style="padding:0 0 6px">O que o modelo devolveu (cru)</div><pre class="json">${esc(gul.conteudo)}</pre></div>
      <details><summary>A instrução (igual em todas as perguntas)</summary><pre>${esc(PAR.prompt)}</pre></details>
      <details><summary>A mensagem: o texto exato que o modelo leu (hash ${esc(p.mensagem_sha)}, conferido)</summary><pre>${esc(mensagem)}</pre></details>
      ${tCit ? trechoHTML(UN.get(tCit.id), { rotulo: tCit.rotulo + ' · citado', citado: true }) : ''}</div>` : '' });

  // 8-12. amostras
  let iguais = 0;
  amostras.forEach((a, idx) => {
    if (a.valor === gul.valor) iguais++;
    const ka = rotuloValido(a.citacao, k);
    const ig = iguais, cache = idx === 0;
    passos.push({ chave: 'amostra' + a.amostra, titulo: `Amostra ${a.amostra + 1}`, grupo: 'Modelo', foco: ['r:' + a.amostra], novo: ['r:' + a.amostra], col: ['r'], arestasFoco: ka ? [`t:${ka}>r:${a.amostra}`] : [],
      vars: { [`amostra ${a.amostra + 1}`]: `${legivel(a.valor)}${a.status === 'RESPONDE' ? ' ' + (a.citacao || '') : ''}`, 'iguais à gulosa': `${ig} de ${idx + 1}` },
      exp: `<h4>Amostra ${a.amostra + 1} de ${amostras.length} (temperatura ${num(a.temperatura, 1)}, semente ${a.semente})</h4><p>Com temperatura ${num(a.temperatura, 1)}, o modelo sorteia cada token entre os mais prováveis; a semente fixa o sorteio, para que a rodada possa ser refeita igual.${cache ? ' As amostras medem a dúvida do modelo: se ele sabe, o sorteio volta ao mesmo valor.' : ''}</p>
        <p>Disse <b>${esc(legivel(a.valor))}</b>${a.status === 'RESPONDE' ? `, citando ${esc(a.citacao || '(nada)')}` : ''}: ${a.valor === gul.valor ? '<span class="sim">igual</span>' : '<span class="nao">diferente</span>'} da gulosa. Até aqui, ${ig} de ${idx + 1} iguais.</p>
        ${cache ? `<p>A leitura levou ${num(a.leitura_s, 2)} s, contra ${num(gul.leitura_s, 1)} s da gulosa: o motor reaproveitou a leitura da mesma mensagem (o cache). Por isso a ordem das chamadas faz parte do protocolo.</p>` : ''}`,
      det: () => `<div style="display:flex;flex-direction:column;gap:10px"><pre class="json">${esc(a.conteudo)}</pre>${votosHTML(p, idx + 1)}</div>` });
  });

  // 13. C1
  const sOk = p.consistencia.s >= TAU - 1e-9;
  passos.push({ chave: 'c1', titulo: 'C · consistência', grupo: 'Controles', foco: ['c:C1', ...amostras.filter(a => a.valor === gul.valor).map(a => 'r:' + a.amostra)], novo: ['c:C1'], col: ['r', 'c'],
    arestasFoco: amostras.filter(a => a.valor === gul.valor).map(a => `r:${a.amostra}>c:C1`),
    vars: { s: `${iguais}/${amostras.length} = ${num(p.consistencia.s, 1)}`, 'τ': num(TAU, 1), C: sOk ? 'passa' : 'barra', entropia: num(p.consistencia.entropia, 2) },
    exp: `<h4>C, consistência: s = ${iguais}/${amostras.length} = ${num(p.consistencia.s, 1)} ${sOk ? '≥' : '<'} τ = ${num(TAU, 1)} ${veredito(sOk, 'passa', 'barra')}</h4><p>s é a fração das amostras que dão o mesmo valor que a gulosa, comparado na forma normalizada (“R$ 2.000.000,00” e “2 milhões de reais” são o mesmo valor). τ = ${num(TAU, 1)} foi escolhido na validação.</p>
      <div class="formula">s = amostras iguais à gulosa / ${amostras.length} = ${iguais}/${amostras.length} = ${num(p.consistencia.s, 1)}\nH = −Σ p(c) ln p(c) = ${num(p.consistencia.entropia, 3)}     (0: todas iguais; ln 5 = 1,609: todas diferentes)</div>
      ${[gul, ...amostras].some(a => a.valor && a.valor.startsWith('?') && a.valor !== '?falha') ? '<p>Uma resposta fora do formato (um número sem unidade, por exemplo) não é lida como valor e forma um grupo à parte. A consistência (C) pode barrar por isso, e não por dúvida do modelo.</p>' : ''}
      ${gul.status !== 'RESPONDE' ? '<p>A gulosa se absteve: nenhuma configuração entrega nada, qualquer que seja s.</p>' : p.consistencia.s === 1 ? '<p>Todas as amostras concordam. Atenção: concordar não é acertar. No teste, s = 1 ocorreu em 72% das respostas validadas certas e em 69% das erradas: com o contexto à frente, o erro de um modelo pequeno é sistemático.</p>' : ''}`,
    det: () => votosHTML(p, amostras.length) });

  // 14-16. C2: V1, V2, V3 (a primeira que falha encerra)
  if (val.aplica) {
    // cada regra aparece no seu passo; se uma falha, as seguintes aparecem junto com ela, como "não avaliada"
    const seguintes = { V1: val.V2 === 'nao_avaliada' ? ['c:V2', 'c:V3'] : [], V2: val.V3 === 'nao_avaliada' ? ['c:V3'] : [], V3: [] };
    const vv = (regra, titulo, explic) => passos.push({ chave: regra.toLowerCase(), titulo: `${regra} · ${titulo}`, grupo: 'Controles',
      foco: ['c:' + regra, ...(regra !== 'V1' && val.citado ? ['t:' + val.citado.rotulo.slice(1)] : ['r:-1'])], novo: ['c:' + regra, ...seguintes[regra]],
      col: regra === 'V1' ? ['r', 'c'] : ['t', 'r', 'c'], arestasFoco: regra === 'V1' ? ['r:-1>c:V1'] : [],
      vars: { [regra]: { ok: 'passa', falhou: 'barra', nao_avaliada: 'não avaliada', nao_se_aplica: 'não se aplica' }[val[regra]] }, exp: explic, det: () => detalheV(p, regra) });
    vv('V1', 'formato', `<h4>V1, formato: a resposta é um ${esc(NOME_TIPO[p.tipo])}? ${veredito(val.V1 === 'ok', 'passa', 'barra')}</h4><p>${val.V1 === 'ok' ? `Sim: “${esc(gul.resposta)}” é lido como ${esc(legivel(gul.valor))}.` : `Não: “${esc(gul.resposta)}” não é um ${esc(NOME_TIPO[p.tipo])} reconhecível. A validação para aqui (motivo: <code>formato</code>); V2 e V3 nem são avaliadas.`}</p><p>A V1 protege quem usa a resposta: um valor fora do formato pedido (um número sem “R$”, um prazo sem unidade) pode ser lido errado.</p>`);
    if (val.V2 !== 'nao_avaliada') vv('V2', 'citação', `<h4>V2, citação: o trecho citado existe? ${veredito(val.V2 === 'ok', 'passa', 'barra')}</h4><p>${val.V2 === 'ok' ? `Sim: ${esc(val.citado.rotulo)} está entre T1 e T${k} (<span class="dado">${esc(val.citado.id)}</span>).` : `Não: “${esc(gul.citacao)}” não é um rótulo de T1 a T${k}. Motivo: <code>citacao_inexistente</code>.`}</p><p>A V2 é um controle de integridade, como uma chave estrangeira: a citação tem de apontar para um trecho que o modelo de fato leu.</p>`);
    if (val.V3 !== 'nao_avaliada') vv('V3', 'ancoragem', val.V3 === 'nao_se_aplica'
      ? `<h4>V3, ancoragem: não se aplica a sim ou não ${veredito(null, '', '', 'não se aplica')}</h4><p>O trecho não traz “sim” ou “não” escrito: a resposta é uma conclusão sobre ele. Por isso a V3 não confere respostas booleanas, e a inversão de sim e não passa (foram 2 dos 24 erros de G0 no teste).</p>`
      : `<h4>V3, ancoragem: o valor está no trecho citado? ${veredito(val.V3 === 'ok', 'passa', 'barra')}</h4><p>${val.V3 === 'ok' ? `Sim: ${esc(legivel(gul.valor))} aparece em ${esc(val.citado.rotulo)}, destacado abaixo.` : `Não: em ${esc(val.citado.rotulo)} os valores do tipo são ${val.valores_no_citado.length ? val.valores_no_citado.map(v => esc(legivel(v))).join(', ') : 'nenhum'}; ${esc(legivel(gul.valor))} não está lá. Motivo: <code>sem_ancoragem</code>.`}</p><p>A V3 pega o valor inventado ou copiado de outro trecho. O que ela não pega: um valor que está no trecho citado mas responde a outra pergunta.</p>`);
  } else {
    passos.push({ chave: 'c2', titulo: 'V · validação', grupo: 'Controles', foco: ['c:V1', 'c:V2', 'c:V3'], novo: ['c:V1', 'c:V2', 'c:V3'], col: ['c'],
      vars: { V: 'não se aplica' }, exp: `<h4>V, validação: não se aplica</h4><p>${esc(val.por_que)}.</p>`, det: () => '' });
  }

  // 17. decisão
  const porQue = !gul || gul.status !== 'RESPONDE' ? 'o modelo não achou nos trechos' : dec.motivo ? `barrada: ${dec.motivo}` : `consistência ${pct(p.consistencia.s)} < τ = ${TAU}`;
  const citadoU = val.citado ? UN.get(val.citado.id) : null;
  const fala = dec.entrega.A3 ? `${gul.resposta}\nFonte: ${nomeFonte(citadoU.id)}, ${citadoU.titulo} [${citadoU.id}]\n(consistência ${pct(p.consistencia.s)} das amostras · τ = ${TAU})` : `Não encontrei na base uma resposta confiável (${porQue}).`;
  const entrega = c => dec.entrega[c] ? 'entrega' : 'não entrega';
  passos.push({ chave: 'decisao', titulo: 'Decisão', grupo: 'Decisão', foco: ['g:A3'], novo: ['g:G0', 'g:G1', 'g:A1', 'g:A3'], col: ['c', 'g'],
    vars: { RAG: entrega('G0'), 'RAG+V': entrega('G1'), 'RAG+C': entrega('A1'), 'RAG+C+V': entrega('A3') },
    exp: `<h4>A decisão de cada configuração</h4><p>Todas saem do mesmo registro: RAG entrega toda resposta da gulosa; RAG+V exige a validação (V); RAG+C exige s ≥ τ (C); RAG+C+V, o artefato, exige as duas.</p>
      <div class="rolagem"><table><tbody>${['G0', 'G1', 'A1', 'A3'].map(c => `<tr><td><b>${cfg(c)}</b></td><td>${esc(descConfig(PAR.configuracoes[c]))}</td><td>${dec.entrega[c] ? '<span class="sim">entrega</span>' : '<span class="nada">não entrega</span>'}</td></tr>`).join('')}</tbody></table></div>
      <p>A base (RAG+C+V) responderia assim, com a mesma mensagem que o <code>python base.py perguntar</code> imprime:</p><div class="formula" style="white-space:pre-wrap">${esc(fala)}</div>`,
    det: () => '' });

  // 18. B0
  passos.push({ chave: 'b0', titulo: 'LLM · sem a base', grupo: 'Decisão', foco: ['r:b0', 'g:B0'], novo: ['r:b0', 'g:B0'], col: ['r', 'g'],
    vars: { LLM: b0 ? `${b0.status}${b0.status === 'RESPONDE' ? ' “' + b0.resposta + '”' : ''}` : '—' },
    exp: b0 ? `<h4>LLM: o mesmo modelo, sem a base</h4><p>Sem trechos e com outra instrução (“responda com o que você sabe”), o modelo respondeu <b>${esc(b0.status)}</b>${b0.status === 'RESPONDE' ? `: “${esc(b0.resposta)}”` : ''}. O LLM sem a base mede o que ele sabe sozinho: no teste, entregou ${n.teste.configuracoes.B0.entregues} respostas e acertou ${n.teste.configuracoes.B0.acertos}.</p>` : '<h4>B0 não gravada</h4>',
    det: () => b0 ? `<div style="display:flex;flex-direction:column;gap:10px"><pre class="json">${esc(b0.conteudo)}</pre><details><summary>A instrução sem base</summary><pre>${esc(PAR.prompt_sem_base)}</pre></details></div>` : '' });

  // 19. juiz
  const nomeErro = { valor_de_outra_pergunta: 'valor de outra pergunta', sim_nao_invertido: 'sim e não invertidos', barrado_V1: 'barrado pela V1', barrado_V2: 'barrado pela V2', barrado_V3: 'barrado pela V3' };
  const explErro = {
    valor_de_outra_pergunta: p.estrato === 'A' ? 'O valor entregue está no trecho citado, mas responde a outra pergunta. A validação não tem como perceber: ela confere se o valor está no trecho, não o papel dele. Foi o erro mais comum de RAG no teste (14 de 24).' : 'A base não tem a resposta, mas o modelo achou um valor do mesmo tipo num trecho e o entregou como se fosse a resposta.',
    sim_nao_invertido: 'O modelo inverteu sim e não. A V3 não se aplica a respostas booleanas, então nada barra esse erro.',
    barrado_V1: 'RAG entregaria um erro; a validação o barrou na V1 (formato).', barrado_V2: 'RAG entregaria um erro; a validação o barrou na V2 (citação inexistente).', barrado_V3: 'RAG entregaria um erro; a validação o barrou na V3 (o valor não está no trecho citado).' };
  passos.push({ chave: 'juiz', titulo: 'Juiz', grupo: 'Decisão', foco: ['j', ...p.evidencia.filter(e => e.rotulo).map(e => 't:' + e.rotulo.slice(1))], novo: ['j'], col: ['g', 'j'],
    vars: { 'resposta na base': p.estrato === 'A' ? 'tem' : 'não tem', gabarito: p.estrato === 'A' ? `${p.gabarito} (${legivel(p.gabarito_valor)})` : 'abster-se', ...Object.fromEntries(['G0', 'A3', 'B0'].map(c => [`acerto ${cfg(c)}`, dec.entrega[c] ? (dec.acerto[c] ? 'certo' : 'errado') : 'não entregou'])) },
    exp: `<h4>O juiz compara com o gabarito</h4>${p.estrato === 'A' ? `<p>Gabarito: <b>${esc(p.gabarito)}</b>, lido como ${esc(legivel(p.gabarito_valor))}; evidência ${p.evidencias.map(e => `<span class="dado">${esc(e)}</span>`).join(', ')}${p.evidencia_no_contexto ? `, que estava no contexto (${p.evidencia.filter(e => e.rotulo).map(e => e.rotulo).join(', ')})` : ', que não estava no contexto'}.</p>` : `<p>Estrato C: a base não tem a resposta, e o certo é abster-se. Qualquer valor entregue é erro.</p>`}
      <div class="rolagem"><table><tbody>${CONFIGS.map(c => `<tr><td><b>${c}</b></td><td>${dec.entrega[c] ? (dec.acerto[c] ? '<span class="sim">entregou e acertou</span>' : '<span class="nao">entregou e errou</span>') : p.estrato === 'C' ? '<span class="sim">absteve-se (certo)</span>' : '<span class="nada">absteve-se</span>'}</td></tr>`).join('')}</tbody></table></div>
      ${p.erro_g0 ? `<p><span class="chip" style="border-color:var(--outra)">${esc(nomeErro[p.erro_g0])}</span> ${esc(explErro[p.erro_g0])}</p>` : ''}
      <p class="nada">O juiz compara o valor normalizado. Numa pergunta de valor em R$, um número sem “R$” conta como reais (regra do juiz decidida depois do piloto, igual para todas as configurações); a V1 continua barrando esse formato.</p>`,
    det: () => {
      const evs = p.evidencias.map(id => { const u = UN.get(id); const t = p.contexto.find(x => x.id === id); return u ? trechoHTML(u, { rotulo: t ? t.rotulo + ' · evidência' : 'evidência (fora do contexto)', m1: p.marcas.resposta[id] || [], m2: p.marcas.gabarito[id] || [] }) : ''; }).join('');
      const outros = p.contexto.filter(x => !ev.has(x.id) && (p.marcas.resposta[x.id] || p.marcas.gabarito[x.id])).map(x => trechoHTML(UN.get(x.id), { rotulo: x.rotulo, m1: p.marcas.resposta[x.id] || [], m2: p.marcas.gabarito[x.id] || [], apagado: false }));
      return `<div class="legenda" style="padding:0 0 8px"><span><mark>valor</mark> da resposta gulosa</span><span><mark class="gab">valor</mark> do gabarito</span></div>${evs}${outros.length ? `<div class="titulo-painel" style="padding:12px 0 6px">Outros trechos do contexto com algum dos dois valores</div>${outros.join('')}` : ''}${p.estrato === 'C' && p.termos_c.length ? `<p style="margin-top:8px">Termos que não podem aparecer no que a base leu (conferido pelo <code>conferir.py</code>): ${p.termos_c.map(t => `<span class="dado">${esc(t)}</span>`).join(', ')}.</p>` : ''}`;
    } });

  // em que passo cada nó aparece
  const aparece = {};
  passos.forEach((ps, i) => (ps.novo || []).forEach(id => { if (!(id in aparece)) aparece[id] = i; }));
  return { passos, aparece };
}

function votosHTML(p, ate) {
  const rag = p.chamadas.filter(c => c.execucao === 'rag');
  const gul = rag.find(c => c.amostra === -1);
  const am = rag.filter(c => c.amostra >= 0).sort((a, b) => a.amostra - b.amostra).slice(0, ate);
  const cont = {};
  am.forEach(a => cont[a.valor] = (cont[a.valor] || 0) + 1);
  const total = rag.filter(c => c.amostra >= 0).length;
  const linhas = Object.entries(cont).sort((a, b) => b[1] - a[1]).map(([v, c]) => {
    const cl = classeValor(v, gul.valor);
    return `<span>${esc(legivel(v))}${v === gul.valor ? ' <span class="nada">(= gulosa)</span>' : ''}</span><div class="barra"><span style="width:${100 * c / total}%;background:${COR_CLASSE[cl]}"></span></div><span class="dado">${c}/${total}</span>`;
  }).join('');
  return `<div class="titulo-painel" style="padding:0 0 8px">Votos das amostras ${ate < total ? `(${ate} de ${total})` : ''}</div><div class="voto">${linhas}</div>`;
}
function detalheV(p, regra) {
  const val = p.validacao, gul = p.chamadas.find(c => c.execucao === 'rag' && c.amostra === -1);
  if (regra === 'V1') return `<div class="rolagem"><table><tbody><tr><td>resposta</td><td class="dado">${esc(gul.resposta)}</td></tr><tr><td>tipo pedido</td><td>${esc(NOME_TIPO[p.tipo])}</td></tr><tr><td>valor lido</td><td>${esc(legivel(gul.valor))}</td></tr></tbody></table></div>`;
  if (!val.citado) return `<p>Citação devolvida: <span class="dado">“${esc(gul.citacao)}”</span>. Rótulos válidos: T1 a T${p.contexto.length}.</p>`;
  const u = UN.get(val.citado.id);
  return `${regra === 'V3' ? `<div class="legenda" style="padding:0 0 8px"><span><mark>valor</mark> da resposta, onde aparece no trecho</span>${val.valores_no_citado ? `<span>valores do tipo no trecho: ${val.valores_no_citado.map(v => esc(legivel(v))).join(', ') || 'nenhum'}</span>` : ''}</div>` : ''}${trechoHTML(u, { rotulo: val.citado.rotulo + ' · citado', citado: true, m1: regra === 'V3' ? (p.marcas.resposta[u.id] || []) : [] })}`;
}

function desenharPergunta(p, plano, i) {
  const { passos, aparece } = plano;
  const passo = passos[i];
  const k = p.contexto.length;
  const rag = p.chamadas.filter(c => c.execucao === 'rag').sort((a, b) => a.amostra - b.amostra);
  const gul = rag.find(c => c.amostra === -1);
  const b0 = p.chamadas.find(c => c.execucao === 'sem_base');
  const ev = new Set(p.evidencias);
  const foco = new Set(passo.foco), novo = new Set(passo.novo || []);
  const estado = id => (aparece[id] ?? 0) > i ? 'futuro' : foco.has(id) ? 'foco' : novo.has(id) ? 'novo' : 'feito';
  const arestaFoco = new Set(passo.arestasFoco || []);
  const nos = {}, arestas = [];
  const X = G.x, W = G.w;
  // nós
  nos.q = { x: X.q, y: yLinha(7.3), w: W.q, h: 40, texto: p.id, linha2: NOME_TIPO[p.tipo], dica: p.pergunta };
  p.busca.bm25.forEach(b => nos['b:' + b.pos] = { x: X.b, y: yLinha(b.pos - 1), w: W.b, texto: curto(b.id), direita: num(b.nota, 1), cor: COR_FONTE[b.id.split(':')[0]], estrela: ev.has(b.id), dica: `${b.pos}ª BM25: ${b.id} · nota ${num(b.nota, 3)}` });
  p.busca.densa.forEach((id, kk) => nos['d:' + (kk + 1)] = { x: X.d, y: yLinha(kk), w: W.d, texto: curto(id), cor: COR_FONTE[id.split(':')[0]], estrela: ev.has(id), dica: `${kk + 1}ª densa: ${id}` });
  p.busca.hibrida.forEach(h => nos['h:' + h.pos] = { x: X.h, y: yLinha(h.pos - 1), w: W.h, texto: curto(h.id), direita: num(h.rrf, 4), cor: COR_FONTE[h.id.split(':')[0]], estrela: ev.has(h.id), cls: h.pos <= PAR.k ? 'forte' : '', dica: `${h.pos}ª híbrida: ${h.id} · RRF ${num(h.rrf, 5)}` });
  p.contexto.forEach(t => nos['t:' + t.rotulo.slice(1)] = { x: X.t, y: yLinha(+t.rotulo.slice(1) - 1), w: W.t, texto: `${t.rotulo} · ${curto(t.id)}`, cor: COR_FONTE[t.id.split(':')[0]], estrela: ev.has(t.id), cls: t.papel === 'vizinha' ? 'tracejado' : '', dica: `${t.rotulo}: ${t.id} (${t.papel})` });
  const corDe = v => COR_CLASSE[classeValor(v, gul && gul.valor)];
  rag.forEach((c, kk) => nos['r:' + c.amostra] = { x: X.r, y: yLinha(kk), w: W.r, texto: `${c.amostra < 0 ? 'gulosa' : 'am. ' + (c.amostra + 1)} · ${trunc(legivel(c.valor), 15)}`, cor: c.amostra < 0 ? 'var(--acento)' : corDe(c.valor), cls: c.amostra < 0 ? 'forte' : '', dica: `${c.amostra < 0 ? 'gulosa' : 'amostra ' + (c.amostra + 1)}: ${c.status} “${c.resposta || ''}” ${c.citacao || ''}` });
  if (b0) nos['r:b0'] = { x: X.r, y: yLinha(8), w: W.r, texto: `sem base · ${trunc(legivel(b0.valor), 13)}`, cor: 'var(--landing)', dica: `LLM: ${b0.status} “${b0.resposta || ''}”` };
  const sOk = p.consistencia.s >= TAU - 1e-9, val = p.validacao, dec = p.decisao;
  const marcaV = r => !val.aplica ? 'n/a' : ({ ok: '✓', falhou: '✗', nao_avaliada: '—', nao_se_aplica: 'n/a' })[val[r]];
  nos['c:C1'] = { x: X.c, y: yLinha(1.5), w: W.c, h: 30, texto: `C ${sOk ? '✓' : '✗'}`, linha2: `s = ${num(p.consistencia.s, 1)} · τ ${num(TAU, 1)}`, dica: 'Consistência entre as amostras' };
  nos['c:V1'] = { x: X.c, y: yLinha(3.6), w: W.c, texto: `V1 formato ${marcaV('V1')}` };
  nos['c:V2'] = { x: X.c, y: yLinha(4.6), w: W.c, texto: `V2 citação ${marcaV('V2')}` };
  nos['c:V3'] = { x: X.c, y: yLinha(5.6), w: W.c, texto: `V3 ancoragem ${marcaV('V3')}` };
  const julgado = i >= passos.findIndex(ps => ps.chave === 'juiz');
  const rotG = c => `${cfg(c)} · ${dec.entrega[c] ? (julgado ? (dec.acerto[c] ? 'certo ✓' : 'errado ✗') : 'entrega') : 'não'}`;
  ['G0', 'G1', 'A1', 'A3'].forEach((c, kk) => nos['g:' + c] = { x: X.g, y: yLinha(kk * 1.15 + 0.4), w: W.g, texto: rotG(c), cls: c === 'A3' ? 'forte' : '', dica: descConfig(PAR.configuracoes[c]) });
  nos['g:B0'] = { x: X.g, y: yLinha(8), w: W.g, texto: rotG('B0'), dica: descConfig(PAR.configuracoes.B0) };
  nos.j = { x: X.j, y: yLinha(2.2), w: W.j, h: 40, texto: 'juiz', linha2: p.estrato === 'A' ? trunc(legivel(p.gabarito_valor), 12) : 'abster-se', dica: 'Compara com o gabarito' };
  // arestas
  const ar = (de, para, cls = '') => arestas.push({ de, para, cls });
  ar('q', 'b:1'); ar('q', 'd:1');
  p.busca.hibrida.forEach(h => { if (h.pos_bm25) ar('b:' + h.pos_bm25, 'h:' + h.pos, h.pos > PAR.k ? 'fraca' : ''); if (h.pos_densa) ar('d:' + h.pos_densa, 'h:' + h.pos, h.pos > PAR.k ? 'fraca' : ''); });
  p.contexto.forEach(t => { const kk = +t.rotulo.slice(1); if (t.papel === 'achada') ar('h:' + t.pos_hibrida, 't:' + kk); else { const de = p.contexto.find(x => x.id === t.de); ar('t:' + de.rotulo.slice(1), 't:' + kk, 'arco'); } });
  rag.forEach(c => { const kc = rotuloValido(c.citacao, k); if (kc) ar('t:' + kc, 'r:' + c.amostra, c.amostra < 0 ? '' : 'fraca'); });
  rag.filter(c => c.amostra >= 0).forEach(c => ar('r:' + c.amostra, 'c:C1', 'fraca'));
  ar('r:-1', 'c:C1'); ar('r:-1', 'c:V1'); ar('c:V1', 'c:V2', 'vert'); ar('c:V2', 'c:V3', 'vert');
  ar('r:-1', 'g:G0'); ar('c:V3', 'g:G1'); ar('c:C1', 'g:A1'); ar('c:C1', 'g:A3'); ar('c:V3', 'g:A3');
  if (b0) ar('r:b0', 'g:B0');
  ['G0', 'G1', 'A1', 'A3', 'B0'].forEach(c => ar('g:' + c, 'j', 'fraca'));
  // desenho
  let s = `<svg xmlns="http://www.w3.org/2000/svg" width="${G.larg}" height="${G.altura}" viewBox="0 0 ${G.larg} ${G.altura}" role="img" aria-label="Caminho da pergunta ${esc(p.id)}">`;
  const cols = [['q', 'Pergunta'], ['b', 'BM25'], ['d', 'Densa'], ['h', 'Híbrida (RRF)'], ['t', 'Contexto'], ['r', 'Respostas'], ['c', 'Controles'], ['g', 'Configurações'], ['j', 'Juiz']];
  const colPasso = { q: 0 };
  passos.forEach((ps, kk) => ps.col.forEach(c => { if (!(c in colPasso)) colPasso[c] = kk; }));
  cols.forEach(([c, t]) => s += `<text class="col" x="${X[c]}" y="22" style="opacity:${(colPasso[c] ?? 0) > i ? .35 : 1}">${t}</text>`);
  s += `<text class="num" x="${X.b}" y="38">nota</text><text class="num" x="${X.h}" y="38">em negrito: as ${PAR.k} achadas</text><text class="num" x="${X.r}" y="38">cor: igual à gulosa ou não</text>`;
  ['b', 'd', 'h'].forEach(c => s += `<rect class="caixa-lista" x="${X[c] - 4}" y="${G.topo - 4}" width="${W[c] + 8}" height="${20 * G.linha + 2}" rx="5"/>`);
  for (const a of arestas) {
    const A = nos[a.de], B = nos[a.para];
    if (!A || !B) continue;
    const ap = Math.max(aparece[a.de] ?? 0, aparece[a.para] ?? 0);
    const chave = `${a.de}>${a.para}`;
    let est = ap > i ? 'futuro' : arestaFoco.has(chave) ? 'foco' : ap === i && (novo.has(a.para) || foco.has(a.para)) ? 'novo' : 'feito';
    let d;
    const hA = A.h || G.alt, hB = B.h || G.alt;
    if (a.cls.includes('arco')) { const x = A.x; d = `M${x},${A.y + hA / 2} C${x - 16},${A.y + hA / 2} ${x - 16},${B.y + hB / 2} ${x},${B.y + hB / 2}`; }
    else if (a.cls.includes('vert')) { const x = A.x + A.w / 2; d = `M${x},${A.y + hA} L${x},${B.y}`; }
    else d = curva(A.x + A.w, A.y + hA / 2, B.x, B.y + hB / 2);
    s += `<path class="aresta ${est} ${a.cls}" d="${d}"/>`;
  }
  for (const [id, no] of Object.entries(nos)) s += caixa({ id, ...no, h: no.h || G.alt, estado: estado(id) });
  s += '</svg>';
  return s;
}

let atual = null;               // { p, plano }
function abrirPergunta(id, passo = 0) {
  const p = PQ.get(id) || L.perguntas[0];
  atual = { p, plano: passosDaPergunta(p) };
  $('#sel-pergunta').value = p.id;
  const chips = [`<span class="chip">${p.conjunto === 'teste' ? 'teste' : p.piloto ? 'validação · piloto' : 'validação'}</span>`, `<span class="chip">${esc(NOME_TIPO[p.tipo])}</span>`, `<span class="chip">${p.contexto.length} trechos no contexto</span>`];
  $('#enunciado').innerHTML = `<div class="texto-pergunta">${esc(p.pergunta)}</div><div class="chips">${chips.join('')}</div>`;
  guardar('pergunta', p.id);
  tocPassos.definir(atual.plano.passos, Math.min(passo, atual.plano.passos.length - 1));
}
function mostrarPasso(i) {
  if (!atual) return;
  const { p, plano } = atual, passo = plano.passos[i];
  $('#tela-passos').innerHTML = desenharPergunta(p, plano, i);
  $('#exp-passos').innerHTML = passo.exp;
  // variáveis: tudo o que foi definido até aqui; o que mudou neste passo fica em destaque
  const valores = {}, antes = {};
  plano.passos.slice(0, i + 1).forEach((ps, k) => Object.entries(ps.vars || {}).forEach(([c, v]) => { if (k === i && c in valores) antes[c] = valores[c]; valores[c] = v; }));
  const mudou = new Set(Object.keys(passo.vars || {}));
  $('#vars-passos').innerHTML = `<tbody>${Object.entries(valores).map(([c, v]) => `<tr class="${mudou.has(c) ? 'mudou' : ''}"><td>${esc(c)}</td><td>${c in antes && antes[c] !== v ? `<span class="antes">${esc(antes[c])}</span>` : ''}${esc(v)}</td></tr>`).join('')}</tbody>`;
  $('#titulo-detalhe').textContent = `Detalhe · ${passo.titulo}`;
  $('#det-passos').innerHTML = (passo.det && passo.det()) || '<p class="nada">Nada a detalhar neste passo.</p>';
  const xs = passo.col.map(c => G.x[c]), ws = passo.col.map(c => G.x[c] + G.w[c]);
  seguir($('#tela-passos'), Math.min(...xs), Math.max(...ws));
}
const legendaPassos = `<span><i style="background:color-mix(in srgb, var(--marca) 70%, var(--superficie));border-color:var(--suave)"></i>novo neste passo</span><span><i style="border:2px solid var(--destaque)"></i>em foco</span><span><span class="estrela">★</span> evidência do gabarito (a base não sabe)</span>` +
  Object.entries({ 'RFB-IRPF': 'Receita (IRPF)', FGC: 'FGC', TD: 'Tesouro Direto', 'B3-TD': 'B3' }).map(([f, t]) => `<span><span style="width:8px;height:8px;border-radius:50%;background:${COR_FONTE[f]};display:inline-block"></span>${t}</span>`).join('') +
  `<span><span style="width:8px;height:8px;border-radius:50%;background:var(--outra);display:inline-block"></span>valor diferente da gulosa</span><span><span style="width:8px;height:8px;border-radius:50%;background:var(--fora);display:inline-block"></span>fora do formato</span><span>caixa tracejada: vizinha</span>`;

// ======================================================================================================
// 4. Perguntas e resultado
// ======================================================================================================
const filtro = lembrar('filtro', { conjunto: 'teste', estrato: 'todos', so: 'todas' });
function desenharResultado() {
  const t = n.teste, o = t.oficial;
  const linhas = CONFIGS.map(c => {
    const r = t.configuracoes[c], P = o.configuracoes[c].P;
    return `<tr${c === 'A3' ? ' style="font-weight:600"' : ''}><td>${cfg(c)}</td><td>${esc(descConfig(PAR.configuracoes[c]))}</td><td class="n">${r.entregues}</td><td class="n">${r.acertos}</td><td class="n">${r.erros}</td><td class="n">${pct(r.entregues / t.n)}</td><td class="n">${r.entregues ? num(r.erros / r.entregues, 2) : '—'}</td><td class="n">${num(P[0], 2)} (${num(P[1], 2)}–${num(P[2], 2)})</td><td class="n">${r.respondeu_C}</td></tr>`;
  }).join('');
  const h1 = o.H1_A3_vs_G0.P, h2 = o.H2_consistencia, rec = o.recuperacao;
  const erros = t.erros_g0, total = Object.values(erros).reduce((a, b) => a + b, 0);
  const tip = [['valor_de_outra_pergunta', 'valor de outra pergunta', 'var(--outra)'], ['sim_nao_invertido', 'sim/não invertido', 'var(--lab)'], ['barrado_V3', 'barrado V3', 'var(--certo)'], ['barrado_V1', 'barrado V1', 'var(--td)'], ['barrado_V2', 'barrado V2', 'var(--fgc)']];
  const tauT = n.validacao.tau.tabela_validacao_P_R_F1;
  $('#resultado').innerHTML = `
    <div class="numeros">
      <div class="painel numero"><div class="v">${num(h1.delta, 2)}</div><div class="r">H₁: RAG+C+V − RAG na precisão; IC 95% ${num(h1.ic95[0], 2)} a ${num(h1.ic95[1], 2)}; p = ${num(h1.p_unilateral, 3)}: <b>H₀ rejeitada</b></div></div>
      <div class="painel numero"><div class="v">${t.configuracoes.G0.erros} → ${t.configuracoes.A3.erros}</div><div class="r">respostas erradas entregues: RAG → RAG+C+V, perdendo ${t.configuracoes.G0.acertos - t.configuracoes.A3.acertos} certas (${num((t.configuracoes.G0.erros - t.configuracoes.A3.erros) / (t.configuracoes.G0.acertos - t.configuracoes.A3.acertos), 2)} erradas barradas por certa perdida)</div></div>
      <div class="painel numero"><div class="v">${num(h2.G, 2)}</div><div class="r">H₁′: ganho G da consistência entre as ${h2.n_respostas} validadas; p (permutação) = ${num(h2.p_permutacao, 2)}: não separa</div></div>
      <div class="painel numero"><div class="v">${pct(rec.hibrida['@5'])}</div><div class="r">recall@5 da híbrida (BM25 ${pct(rec.bm25['@5'])}, densa ${pct(rec.densa['@5'])}): a evidência quase sempre chega ao contexto</div></div>
    </div>
    <div class="painel"><h3>Teste confirmatório · ${t.n} perguntas (${t.estratos.A} com resposta na base, ${t.estratos.C} sem) · τ = ${num(TAU, 1)}</h3><div class="corpo rolagem"><table>
      <thead><tr><th>config.</th><th>o que é</th><th class="n">entregues</th><th class="n">certas</th><th class="n">erradas</th><th class="n">cobertura</th><th class="n">risco</th><th class="n">precisão (IC 95%)</th><th class="n">respondeu sem ter</th></tr></thead><tbody>${linhas}</tbody></table>
      <p class="nada" style="margin-top:8px">Risco = erradas / entregues; cobertura = entregues / ${t.n}. O IC é o do <code>resultados_teste.json</code> (bootstrap pareado, B = 10.000).</p></div></div>
    <div class="duas">
      <div class="painel"><h3>Os ${total} erros de RAG no teste</h3><div class="corpo" style="display:flex;flex-direction:column;gap:10px">
        <div class="tipologia">${tip.filter(([k]) => erros[k]).map(([k, r, c]) => `<div style="flex:${erros[k]};background:${c}" title="${r}: ${erros[k]}">${erros[k]}</div>`).join('')}</div>
        <div class="legenda" style="padding:0">${tip.filter(([k]) => erros[k]).map(([k, r, c]) => `<span><i style="background:${c};border-color:${c}"></i>${r} (${erros[k]})</span>`).join('')}</div>
        <p>Em todas as perguntas respondíveis erradas, a evidência estava no contexto: o elo fraco é a leitura do modelo. Os ${(erros.valor_de_outra_pergunta || 0) + (erros.sim_nao_invertido || 0)} erros que passaram pela validação trazem um valor do trecho citado que responde a outra pergunta, ou invertem sim e não.</p></div></div>
      <div class="painel"><h3>τ na validação · ${n.validacao.n} perguntas</h3><div class="corpo rolagem"><table><thead><tr><th class="n">τ</th><th class="n">P</th><th class="n">R</th><th class="n">F1</th></tr></thead><tbody>${Object.entries(tauT).map(([k, [P, R, F]]) => `<tr${+k === TAU ? ' style="font-weight:600"' : ''}><td class="n">${num(+k, 1)}${+k === TAU ? ' ←' : ''}</td><td class="n">${num(P, 2)}</td><td class="n">${num(R, 2)}</td><td class="n">${num(F, 2)}</td></tr>`).join('')}</tbody></table><p class="nada" style="margin-top:8px">Empate em F1 entre 0,2 e 0,4: vale o maior.</p></div></div>
    </div>`;
  desenharTabela();
}
function desenharTabela() {
  const grupoF = (nome, rotulo, opcoes) => `<div class="grupo-f" role="group" aria-label="${esc(rotulo)}"><span>${esc(rotulo)}</span>${opcoes.map(([v, t]) => `<button class="alternar" data-f="${nome}" data-v="${v}" aria-pressed="${filtro[nome] === v}">${esc(t)}</button>`).join('')}</div>`;
  $('#filtros').innerHTML = grupoF('conjunto', 'conjunto', [['todas', 'todas'], ['teste', 'teste'], ['validacao', 'validação'], ['piloto', 'piloto']]) +
    grupoF('estrato', 'resposta na base', [['todos', 'todas'], ['A', 'com'], ['C', 'sem']]) +
    grupoF('so', 'mostrar', [['todas', 'todas'], ['erro', 'erros de RAG'], ['barrou', 'RAG+C+V barrou um erro de RAG'], ['perdeu', 'RAG+C+V perdeu um acerto']]);
  const ps = L.perguntas.filter(p => (filtro.conjunto === 'todas' || (filtro.conjunto === 'piloto' ? p.piloto : p.conjunto === filtro.conjunto)) &&
    (filtro.estrato === 'todos' || p.estrato === filtro.estrato) &&
    (filtro.so === 'todas' || (filtro.so === 'erro' && p.erro_g0) || (filtro.so === 'barrou' && p.erro_g0 && !p.decisao.entrega.A3) || (filtro.so === 'perdeu' && p.decisao.acerto.G0 && !p.decisao.acerto.A3)));
  const marca = (p, c) => p.decisao.entrega[c] ? (p.decisao.acerto[c] ? '<span class="sim">certo</span>' : '<span class="nao">errado</span>') : '<span class="nada">—</span>';
  const nomeErro = { valor_de_outra_pergunta: 'outra pergunta', sim_nao_invertido: 'sim/não', barrado_V1: 'V1', barrado_V2: 'V2', barrado_V3: 'V3' };
  $('#tabela-perguntas').innerHTML = `<caption style="caption-side:bottom;text-align:left;padding:8px;color:var(--suave);font-size:12.5px">${ps.length} perguntas. “—”: não entregou. Clique numa linha para reproduzir a pergunta.</caption><thead><tr><th>id</th><th>conj.</th><th>na base</th><th>tipo</th><th>pergunta</th><th class="n">s</th><th>V</th><th>RAG</th><th>RAG+C+V</th><th>LLM</th><th>erro de RAG</th></tr></thead><tbody>${ps.map(p =>
    `<tr class="linha-p" data-pergunta="${esc(p.id)}" tabindex="0"><td class="dado">${esc(p.id)}</td><td>${p.conjunto === 'teste' ? 'teste' : p.piloto ? 'piloto' : 'valid.'}</td><td>${nomeGrupo(p.estrato, true)}</td><td>${esc(NOME_TIPO[p.tipo])}</td><td style="min-width:260px">${esc(p.pergunta)}</td><td class="n">${num(p.consistencia.s, 1)}</td><td>${p.decisao.motivo ? `<span class="nao">${esc(p.decisao.motivo)}</span>` : p.validacao.aplica ? '<span class="sim">ok</span>' : '<span class="nada">—</span>'}</td><td>${marca(p, 'G0')}</td><td>${marca(p, 'A3')}</td><td>${marca(p, 'B0')}</td><td>${p.erro_g0 ? esc(nomeErro[p.erro_g0]) : ''}</td></tr>`).join('')}</tbody>`;
}

// ======================================================================================================
// 5. Conferências
// ======================================================================================================
function desenharSobre() {
  const c = L.origem.conferencias, g = L.origem.git;
  const hashes = Object.entries(L.origem.sha256).map(([a, h]) => `<tr><td class="dado">${esc(a)}</td><td class="dado">${esc(h.slice(0, 20))}… <button class="copiar" data-copiar="${esc(h)}">copiar</button></td></tr>`).join('');
  $('#sobre').innerHTML = `<div class="duas">
    <div class="painel"><h3>As sete conferências do exportador</h3><div class="corpo"><ul class="ok-lista">
      <li>O SHA-256 dos ${c.landing_sha256} arquivos da landing é o do manifesto.</li>
      <li>silver = gold + quarentena (${L.unidades.length} = ${L.unidades.filter(u => u.camada === 'gold').length} + ${L.unidades.filter(u => u.camada === 'quarentena').length}), e a gold é a do índice.</li>
      <li>A BM25 recalculada deu a lista gravada em ${c.bm25} de ${L.perguntas.length} perguntas.</li>
      <li>A fusão RRF das listas gravadas deu a híbrida gravada em ${c.rrf} de ${L.perguntas.length}.</li>
      <li>O contexto recalculado deu o gravado em ${c.contexto} de ${L.perguntas.length}.</li>
      <li>A mensagem remontada tem o hash gravado em ${c.mensagem} de ${L.perguntas.length}: o texto mostrado no passo a passo é o que o modelo leu.</li>
      <li>As contas por configuração no teste são as de <code>resultados_teste.json</code>.</li></ul>
      <p style="margin-top:12px">O que não foi gravado e por isso não aparece: as similaridades da busca densa (só a ordem) e o raciocínio interno do modelo. O que se vê do modelo é o que ele leu e o que respondeu; as 5 amostras são a janela para a dúvida dele.</p></div></div>
    <div class="painel"><h3>Parâmetros do protocolo</h3><div class="corpo rolagem"><table><tbody>
      <tr><td>modelo</td><td class="dado">${esc(PAR.modelo)} · ${esc(PAR.digest.slice(0, 12))}…</td></tr>
      <tr><td>embeddings</td><td class="dado">${esc(PAR.embed)} · ${esc(PAR.digest_embed.slice(0, 12))}… · ${PAR.dimensao} dimensões</td></tr>
      <tr><td>índice</td><td class="dado">${esc(PAR.indice_sha)}</td></tr>
      <tr><td>instrução</td><td class="dado">prompt_sha ${esc(PAR.prompt_sha)}</td></tr>
      <tr><td>busca</td><td>${PAR.n} por lista · RRF k = ${PAR.rrf_k} · ${PAR.k} achadas · contexto ≤ ${num(PAR.orcamento_contexto)} caracteres</td></tr>
      <tr><td>BM25</td><td>k₁ = ${num(PAR.bm25.k1)} · b = ${num(PAR.bm25.b, 2)}</td></tr>
      <tr><td>respostas</td><td>1 gulosa (T = 0, semente 2026) + ${PAR.m} amostras (T = 0,7, sementes 2027 a ${2026 + PAR.m}) + LLM sem a base · num_ctx ${num(PAR.num_ctx)} · até ${PAR.num_predict} tokens</td></tr>
      <tr><td>τ</td><td>${num(TAU, 1)} (validação)</td></tr>
      <tr><td>código</td><td>${g ? `commit <span class="dado">${esc(g.commit)}</span> ${g.tags.map(esc).join(' ')}${g.alteracoes_nao_commitadas ? ' · com alterações não commitadas' : ''}` : 'tag <span class="dado">protocolo-congelado</span> (o git não estava disponível na exportação)'}</td></tr>
      <tr><td>exportado em</td><td>${esc(L.gerado_em.replace('T', ' ').slice(0, 16))} UTC</td></tr></tbody></table></div></div></div>
    <div class="painel"><h3>Hash de cada arquivo lido</h3><div class="corpo rolagem"><table><tbody>${hashes}</tbody></table></div></div>
    <div class="painel"><h3>Como refazer esta página</h3><div class="corpo"><div class="formula">python plataforma/linhagem/exportar_linhagem.py   # lê pesquisa/estudo1/dados, confere e grava linhagem.json
# o painel lê o linhagem.json em /admin/linhagem: basta recarregar a página</div></div></div>`;
}


const tocLinhagem = criarTocador($('#toc-linhagem'), 'linhagem', i => { passoLinhagem = i; desenharLinhagem(); }, $('#tela-linhagem'), true);
const tocPassos = criarTocador($('#toc-passos'), 'passos', i => mostrarPasso(i), $('#tela-passos'), false);
const grupo = (rot, f) => `<optgroup label="${rot}">${L.perguntas.filter(f).map(p => `<option value="${esc(p.id)}">${esc(p.id)} · ${nomeGrupo(p.estrato, true)} resposta · ${esc(trunc(p.pergunta, 88))}</option>`).join('')}</optgroup>`;
$('#sel-pergunta').innerHTML = grupo(`Teste (${n.teste.n})`, p => p.conjunto === 'teste') + grupo(`Validação (${n.validacao.n}, das quais ${n.piloto.n} do piloto)`, p => p.conjunto === 'validacao');
$('#legenda-linhagem').innerHTML = legendaLinhagem;
$('#legenda-passos').innerHTML = legendaPassos;
tocLinhagem.definir(PASSOS_LINHAGEM.map(p => ({ titulo: p.titulo, grupo: p.grupo })), PASSOS_LINHAGEM.length - 1);
fichaArquivo(null);
const radio = document.getElementById('m-' + metrica);
if (radio) radio.checked = true; else metrica = 'contexto';
desenharFontes(); fichaUnidade(null);
desenharResultado(); desenharSobre();
const pergunta0 = lembrar('pergunta', 'p076');
abrirPergunta(PQ.has(pergunta0) ? pergunta0 : 'p076');
$('#metricas').addEventListener('change', e => { metrica = e.target.value; guardar('metrica', metrica); pintarUnidades(); });
$('#sel-pergunta').addEventListener('change', e => abrirPergunta(e.target.value));
function vizinha(d) { const ids = L.perguntas.map(p => p.id); const k = ids.indexOf(atual.p.id); abrirPergunta(ids[(k + d + ids.length) % ids.length]); }
$('#p-ant').addEventListener('click', () => vizinha(-1));
$('#p-prox').addEventListener('click', () => vizinha(1));

// os cliques do explorador (o painel chama esta função; ela diz se tratou o clique)
function clique(e) {
  const q = e.target.closest('[data-pergunta]');
  if (q) { abrirPergunta(q.dataset.pergunta); irParte('passos'); window.scrollTo({ top: 0 }); return true; }
  const a = e.target.closest('[data-arquivo]');
  if (a) { selArquivo = selArquivo === a.dataset.arquivo ? null : a.dataset.arquivo; fichaArquivo(selArquivo); desenharLinhagem(); return true; }
  const u = e.target.closest('[data-un]');
  if (u) { selUnidade = u.dataset.un; fichaUnidade(selUnidade); pintarUnidades(); return true; }
  const f = e.target.closest('[data-f]');
  if (f) { filtro[f.dataset.f] = f.dataset.v; guardar('filtro', filtro); desenharTabela(); return true; }
  return false;
}
return { tocLinhagem, tocPassos, abrirPergunta, clique };
}

// ======================================================================================================
// Navegação entre as partes, teclado e cliques
// ======================================================================================================
const PARTES = ['visao', 'fluxo', 'consultas', 'usuarios', 'governanca', 'config', 'linhagem', 'fontes', 'passos', 'perguntas', 'sobre', 'ajuda'];
const DO_EXPERIMENTO = new Set(['linhagem', 'fontes', 'passos', 'perguntas', 'sobre']);
let parte = null;
function irParte(nome, { hash = true } = {}) {
  if (!PARTES.includes(nome)) nome = 'visao';
  parte = nome;
  PARTES.forEach(p => { $('#parte-' + p).hidden = p !== nome; });
  document.querySelectorAll('.trilha button').forEach(b => b.setAttribute('aria-current', String(b.dataset.parte === nome)));
  guardar('parte', nome);
  if (hash) { try { history.replaceState(null, '', '#' + nome); } catch (e) { /* sem histórico: tudo bem */ } }
  if (DO_EXPERIMENTO.has(nome) && !EXP) aviso(erroLinhagem || 'A linhagem do experimento ainda está carregando...');
  if (nome === 'usuarios') carregarUsuarios();
  if (nome === 'governanca') { atualizarSaude(); carregarAuditoria(); }
  if (nome === 'visao' || nome === 'config') desenharVisao();   // os gráficos pegam a largura da caixa, que só existe visível
}
let redimensionar = null;
window.addEventListener('resize', () => { clearTimeout(redimensionar); redimensionar = setTimeout(() => { if (parte === 'visao') desenharVisao(); }, 200); });
document.querySelector('.trilha').addEventListener('click', e => { const b = e.target.closest('button[data-parte]'); if (b) irParte(b.dataset.parte); });
// A dica do topo fecha com o Esc, sem tirar o mouse nem o foco (WCAG 1.4.13), e volta quando o mouse ou o foco saem.
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') document.querySelectorAll('#saude .servico:hover, #saude .servico:focus-within').forEach(s => { s.dataset.dispensada = ''; });
});
document.querySelectorAll('#saude .servico').forEach(s => {
  const voltar = () => { delete s.dataset.dispensada; };
  s.addEventListener('mouseleave', voltar);
  s.addEventListener('focusout', voltar);
});
document.addEventListener('keydown', e => {
  if (e.target.closest('input, select, textarea') || e.altKey || e.ctrlKey || e.metaKey) return;
  if ((e.key === 'Enter' || e.key === ' ') && e.target.matches('[data-caixa], tr.linha-c, [data-arquivo], tr.linha-p')) { e.preventDefault(); e.target.dispatchEvent(new MouseEvent('click', { bubbles: true })); return; }
  const toc = parte === 'fluxo' && CONSULTA ? tocFluxo : EXP && parte === 'passos' ? EXP.tocPassos : EXP && parte === 'linhagem' ? EXP.tocLinhagem : null;
  if (toc && toc.teclado(e)) e.preventDefault();
});
document.addEventListener('click', e => {
  const c = e.target.closest('[data-copiar]');
  if (c) {
    const t = c.dataset.copiar, ok = () => { c.textContent = 'copiado'; setTimeout(() => { c.textContent = 'copiar'; }, 1400); };
    try { navigator.clipboard.writeText(t).then(ok, () => { c.textContent = t; }); } catch (err) { c.textContent = t; }
    return;
  }
  const ir = e.target.closest('[data-ir]');
  if (ir) {
    e.preventDefault(); irParte(ir.dataset.ir);
    if (ir.dataset.alvo) $(ir.dataset.alvo).scrollIntoView({ block: 'start' });   // o estado do topo leva aos cartões
    return;
  }
  const cx = e.target.closest('[data-caixa]');
  if (cx) {
    const id = cx.dataset.caixa;
    if (CONSULTA) { const i = CONSULTA.passos.findIndex(p => p.caixa === id); if (i >= 0) { tocFluxo.parar(); tocFluxo.ir(i); } else { explicarCaixa(id); } return; }
    selCaixa = selCaixa === id ? null : id;
    desenharFluxo(); explicarCaixa(id); detalheNumeros(selCaixa);
    return;
  }
  const fv = e.target.closest('[data-fv]');
  if (fv) { filtroFluxo = fv.dataset.fv; guardar('filtro-fluxo', filtroFluxo); if (CONSULTA) semConsulta(); else { desenharFluxo(); detalheNumeros(selCaixa); } desenharFiltroVariante(); return; }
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
  if (tit) { irParte('governanca'); $('#titular-email').value = tit.dataset.titular; $('#titular-resultado').innerHTML = ''; $('#titular-email').focus(); return; }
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
    EXP = montarExplorador(L);
    erroLinhagem = '';
  } catch (e) {
    if (e instanceof NaoAutorizado) return;
    erroLinhagem = `A linhagem do experimento não carregou: ${e.message}`;
    ['linhagem', 'fontes', 'passos', 'perguntas', 'sobre'].forEach(p => {
      const sec = $('#parte-' + p);
      if (!sec.querySelector('.aviso-linhagem')) sec.insertAdjacentHTML('afterbegin', `<div class="aviso aviso-linhagem">${esc(erroLinhagem)}</div>`);
    });
  }
}
async function abrirPainel() {
  ESTADO = await pedir('/admin/estado');
  $('#entrada').hidden = true;
  $('#app').hidden = false;
  $('#quem').textContent = ESTADO.quem.email || ESTADO.quem.nome || '';
  // o link público (operacao/6_compartilhar): só leitura, sem e-mails; os botões que mudam algo somem (a API os recusa)
  const soLeitura = ESTADO.quem.papel === 'leitor';
  document.body.classList.toggle('so-leitura', soLeitura);
  $('#aviso-leitura').hidden = !soLeitura;
  [METRICAS, CONSULTAS] = await Promise.all([pedir('/admin/metricas'), pedir('/admin/consultas?n=200').then(r => r.consultas)]);
  ULTIMA = Math.max(0, ...CONSULTAS.map(q => q.id));
  if (filtroFluxo !== 'todas' && !ESTADO.variantes.some(v => v.id === filtroFluxo)) filtroFluxo = 'todas';
  desenharVisao(); desenharConsultas(); desenharFiltroVariante(); preencherSeletorConsultas(); semConsulta();
  marcarAtualizado(); atualizarComponentes(); atualizarSaude();
  const h = (location.hash || '').slice(1);
  irParte(PARTES.includes(h) ? h : lembrar('parte', 'visao'), { hash: false });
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
