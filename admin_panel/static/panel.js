/* O painel do administrador da Lastrea (lastrea/admin_panel). Tudo o que esta página mostra vem da API, depois da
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
// tela lê; a dica guarda o detalhe. Os botões estão no panel.html: aqui só se troca o conteúdo deles.
const ICONE = { ok: '✓', erro: '✗', atencao: '!', neutro: '–' };   // neutro: não se aplica (gravado, desligada)
// Os dois modos da API (08/11, 20h47): "demonstração" (as respostas vêm gravadas, sem chamar o modelo) e "execução"
// (o modelo responde cada pergunta). A API chama a demonstração de "reprodução"; a tela usa só estes dois nomes.
const nomeModo = modo => modo === 'reprodução' ? 'demonstração' : 'execução';
let atualizadoAs = '';          // "atualizado às 16:45:10": vai na dica da API (marcarAtualizado)
function marcarServico(id, situacao, palavra, linhas) {
  const b = $(`#saude [data-servico="${id}"]`);
  b.className = `estado ${situacao}`;
  $('.icone', b).textContent = ICONE[situacao];
  $('.sr', b).textContent = palavra;
  $('#dica-' + id).innerHTML = linhas.filter(Boolean).map(l => `<span>${l}</span>`).join('');
}
function desenharSaude(erro) {
  const modo = $('#saude [data-servico="modelo"] .modo');
  if (erro) {                   // a API não respondeu: dos outros três, não se sabe nada
    modo.hidden = true;
    marcarServico('api', 'erro', 'fora do ar', ['<b>Fora do ar</b>', esc(erro)]);
    ['modelo', 'chat', 'fila'].forEach(id => marcarServico(id, 'neutro', 'sem notícia', ['Sem notícia: a API não respondeu.']));
    return;
  }
  const c = COMPONENTES;
  if (!c) return;
  const integra = !(c.integridade && c.integridade.ok === false);
  marcarServico('api', integra ? 'ok' : 'atencao', integra ? 'no ar' : 'no ar, com aviso', [
    `<b>No ar</b> desde ${esc(quando(c.api.desde))}`,
    c.api.modo === 'reprodução' ? 'modo demonstração: respostas gravadas, sem chamar o modelo' : 'modo execução: o modelo responde cada pergunta',
    integra ? '' : 'o código ou os modelos diferem dos avaliados: veja os alertas',
    `<span id="atualizado">${esc(atualizadoAs)}</span>`]);
  const m = c.modelo;
  // no modo demonstração, o próprio estado diz o modo (e não só a dica): "Modelo · demonstração"
  modo.hidden = c.api.modo !== 'reprodução';
  modo.textContent = 'demonstração';
  if (c.api.modo === 'reprodução') marcarServico('modelo', 'neutro', 'não usado: modo demonstração', ['<b>Não usado neste modo</b>', 'no modo demonstração, as respostas vêm gravadas']);
  else marcarServico('modelo', m.ok ? 'ok' : m.ollama ? 'atencao' : 'erro', m.ok ? 'no ar' : m.ollama ? 'falta um modelo' : 'fora do ar', [
    `<b>${m.ok ? 'No ar' : m.ollama ? 'Falta um modelo' : 'Fora do ar'}</b>`,
    `${esc(m.nomes[0])} ${m.modelo ? '✓' : '✗'} · ${esc(m.nomes[1])} ${m.embed ? '✓' : '✗'}`,
    `Ollama em ${esc(m.endereco)}`]);
  marcarServico('chat', c.chat.ok ? 'ok' : 'erro', c.chat.ok ? 'no ar' : 'fora do ar', [
    `<b>${c.chat.ok ? 'No ar' : 'Fora do ar'}</b> em ${esc(c.chat.endereco)}`,
    c.chat.contas === null || c.chat.contas === undefined ? '' : `${num(c.chat.contas)} ${c.chat.contas === 1 ? 'conta cadastrada' : 'contas cadastradas'}`,
    c.chat.ok ? '' : 'o diagnóstico está em Operação › Serviços']);
  // A fila (lastrea/serving/queue.py): quantos esperam e quanto falta para ela esvaziar, somando o que resta da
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
// ADR-0018 (18/11): os botões dos serviços, só quando a API foi subida pelo start.py (c.servicos); a sessão só de
// leitura não os vê (e a API os recusaria). Ligar volta na hora: o painel pergunta de novo a cada 2 s até ver "no ar".
const ROTULO_SERVICO = { 'ollama/ligar': 'Ligar o Ollama', 'ollama/desligar': 'Desligar o Ollama', 'chat/ligar': 'Ligar o chat',
  'chat/desligar': 'Desligar o chat', 'modo/execucao': 'Passar para o modo execução', 'modo/demonstracao': 'Voltar para o modo demonstração',
  'internet/ligar': 'Ligar a internet', 'internet/desligar': 'Desligar a internet' };
function botaoServico(chave) {
  const [nome, acao] = chave.split('/');
  return `<button class="b pequeno" type="button" data-servico="${nome}" data-acao="${acao}">${ROTULO_SERVICO[chave]}</button>`;
}
function linhasServico(s, nome) {
  if (!s) return [];
  const x = s[nome], linhas = [];
  if (nome === 'modo') linhas.push(x.estado === 'trocando' ? 'Trocando o modo: espera a consulta em andamento terminar…'
    : botaoServico(x.atual === 'demonstração' ? 'modo/execucao' : 'modo/demonstracao'));
  else if (nome === 'internet') linhas.push(`A internet (Lastrea automático): ${esc(x.estado)}`, botaoServico(x.estado === 'ligada' ? 'internet/desligar' : 'internet/ligar'));
  else if (x.estado === 'ligando') linhas.push(nome === 'chat' ? 'Ligando o chat (na primeira vez, ele se instala: alguns minutos)…' : 'Ligando o Ollama (até 3 minutos)…');
  else if (x.estado === 'desligado') linhas.push(botaoServico(`${nome}/ligar`));
  else linhas.push(x.nosso ? botaoServico(`${nome}/desligar`) : 'Aberto fora do painel: feche-o por onde foi aberto.');
  if (x.mensagem && x.estado !== 'ligando' && x.estado !== 'trocando') linhas.push(`Último pedido: ${esc(x.mensagem)}`);
  return linhas;
}
let TIMER_SERVICOS = null;
function desenharComponentes() {
  const c = COMPONENTES;
  if (!c) return;
  const m = c.modelo, ch = c.chat, demo = c.api.modo === 'reprodução', s = c.servicos;
  const olhar = s && ['ollama', 'chat'].some(n => s[n].estado === 'ligando') || (s && s.modo.estado === 'trocando');
  clearTimeout(TIMER_SERVICOS);
  if (olhar) TIMER_SERVICOS = setTimeout(atualizarComponentes, 2000);
  // a internet da Lastrea (automático), 21/11, fica no cartão do modelo: é o modelo que busca, e só quando a pessoa pede
  const ollama = s ? [`O Ollama: ${esc(s.ollama.estado)}`, ...linhasServico(s, 'ollama'), ...(s.internet ? linhasServico(s, 'internet') : [])] : [];
  const api = componente('A API', true, 'em execução', [
    demo ? 'Modo: demonstração (as respostas vêm gravadas, sem chamar o modelo)' : 'Modo: execução (o modelo responde cada pergunta)',
    `Em execução desde ${esc(quando(c.api.desde))}`,
    c.api.ocupada_desde ? `Respondendo uma consulta desde ${esc(quando(c.api.ocupada_desde))}${c.api.na_fila ? ` · ${num(c.api.na_fila)} na fila` : ''}` : 'Livre: nenhuma consulta em andamento',
    c.integridade && c.integridade.ok === false ? '<span class="erro">O código ou os modelos diferem da versão congelada (veja os alertas)</span>' : 'Código e modelos conferidos ✓',
    endereco('http://127.0.0.1:8000'), ...linhasServico(s, 'modo')]);
  const modelo = demo
    ? componente('O modelo', null, 'não usado neste modo', ['No modo demonstração, as respostas vêm gravadas e o modelo não é chamado.',
      s ? 'Para usar o modelo: ligue o Ollama e passe a API para o modo execução (no cartão da API).' : 'Para usar o modelo, inicie a API no modo execução.', ...ollama])
    : componente('O modelo', m.ok, m.ok ? 'em execução' : m.ollama ? 'falta um modelo' : 'sem resposta', [
      `${esc(m.nomes[0])} ${m.modelo ? '✓' : '✗'} · ${esc(m.nomes[1])} ${m.embed ? '✓' : '✗'}`, endereco(m.endereco),
      ...(m.ok ? [] : ['Diagnóstico: o Ollama está fechado ou falta um dos modelos; as perguntas recebem uma mensagem de erro.', 'Correção: iniciar o Ollama e conferir os dois modelos.']), ...ollama]);
  const contas = !ch.banco_existe ? 'O banco do chat ainda não foi criado: o chat nunca foi iniciado nesta máquina.'
    : ch.contas === null ? 'O banco do chat não abriu.' : `${num(ch.contas)} ${ch.contas === 1 ? 'conta cadastrada' : 'contas cadastradas'} no chat`;
  const chat = componente('O chat', ch.ok, ch.ok ? 'em execução' : 'sem resposta', [endereco(ch.endereco), contas,
    ...(ch.ok ? [] : ['Diagnóstico: o Open WebUI não está em execução; os usuários não conseguem enviar perguntas.', s ? 'Correção: ligar o chat aqui.' : 'Correção: iniciar o chat e conferir de novo com "Verificar novamente" no alerta.']),
    ...linhasServico(s, 'chat')]);
  const nomeBanco = c.registro.arquivo.split(/[\\/]/).pop().replace(/\.(sqlite3?|db)$/i, '');
  const registro = componente('O registro', true, `${num(c.registro.consultas)} consultas gravadas`, [
    'Armazenamento: local (nesta máquina)', 'Banco: SQLite',
    `Nome do banco: <span class="dado" title="${esc(c.registro.arquivo)}">${esc(nomeBanco)}</span>`]);
  const linhagem = componente('A linhagem', c.linhagem.ok, c.linhagem.ok ? 'carregada corretamente' : 'não encontrada', c.linhagem.ok
    ? ['As fontes, as camadas e os arquivos da base foram lidos e conferidos.']
    : ['O arquivo da linhagem não foi encontrado: é preciso exportá-lo de novo a partir da base.']);
  $('#componentes').innerHTML = api + modelo + chat + registro + linhagem;
}
$('#componentes').addEventListener('click', async e => {
  const b = e.target.closest('[data-servico]');
  if (!b) return;
  b.disabled = true;
  b.textContent = 'Pedindo…';
  try { await pedir(`/admin/servicos/${b.dataset.servico}/${b.dataset.acao}`, { metodo: 'POST' }); }
  catch (erro) { if (erro instanceof NaoAutorizado) return; b.insertAdjacentText('afterend', ` ${erro.message}`); }
  atualizarComponentes();
});
async function atualizarComponentes() {
  if (!TOKEN) return;
  try { COMPONENTES = await pedir('/admin/componentes'); desenharSaude(); desenharComponentes(); desenharFilaAgora(); desenharInicio(); }
  catch (e) { if (!(e instanceof NaoAutorizado)) desenharSaude(e.message); }
}

// um indicador: o número grande, o rótulo curto e, se houver, uma nota menor (o detalhe que antes ia no rótulo)
function numero(valor, rotulo, nota, dica) { return `<div class="painel numero"${dica ? ` title="${esc(dica)}"` : ''}><div class="r">${rotulo}</div><div class="v">${valor}</div>${nota ? `<div class="nota">${nota}</div>` : ''}</div>`; }
// Por que uma unidade fica em quarentena (lastrea/frozen_experiment/base.py, motivo_quarentena), em uma frase.
const RETIDA = { revogada: 'revogado: o artigo existe, mas não vale mais', curta: 'curto demais para responder sozinho (um título ou uma linha de menu)',
  texto_quebrado: 'texto ilegível: a extração do PDF virou símbolos', duplicada: 'duplicado: a mesma regra já está em outro trecho' };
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
    // 08/11, 20h47: só o necessário à vista; a diferença entre consulta e chamada, as evitadas e o que é a mediana
    // ficam na dica do cartão (e no Fluxo da consulta, na etapa da consistência)
    numero(num(m.chamadas), 'Chamadas ao modelo', `média de ${num(m.total ? Math.round(m.chamadas / m.total) : 0)} por consulta`,
      `Uma consulta é uma pergunta de um usuário; uma chamada é um pedido ao modelo. Cada consulta chama o modelo uma vez para responder e, nas variantes com a consistência, mais ${e.parametros.amostras} vezes para conferir. ${num(m.chamadas_poupadas)} ${m.chamadas_poupadas === 1 ? 'chamada foi evitada' : 'chamadas foram evitadas'}: as amostras só são pedidas quando a resposta passou nas validações.`) +
    numero(duracao(m.segundos_mediana), 'Tempo por consulta', `modo ${nomeModo(e.modo)}`,
      e.modo === 'reprodução' ? 'A mediana: metade das consultas levou até esse tempo. No modo demonstração, as respostas vêm gravadas: o tempo não representa o modelo.'
        : 'A mediana: metade das consultas levou até esse tempo.');
  desenharDias(m.por_dia);
  const motivos = Object.entries(m.motivos);
  const maxM = Math.max(1, ...motivos.map(([, n]) => n));
  $('#motivos').innerHTML = motivos.length
    ? `<div class="barras-h">${motivos.map(([k, n]) => `<span>${esc(nomeMotivo(k))}</span><div class="trilho" title="${esc(nomeMotivo(k))}: ${n}"><span style="width:${100 * n / maxM}%"></span></div><span class="dado">${num(n)}</span>`).join('')}</div>`
    : '<p class="vazio">Todas as consultas foram entregues até agora.</p>';
  const vs = Object.entries(m.por_variante);
  // 08/11, 20h47: sem o máximo (uma consulta só não diz nada da variante); o que a mediana e o p90 querem dizer fica
  // no próprio cabeçalho, e as chamadas viram a média por consulta (a mesma conta da visão geral)
  $('#tempos').innerHTML = vs.length ? `<table><thead><tr><th>variante</th><th class="n">consultas</th><th class="n">entregues</th><th class="n">mediana<span class="sub">metade levou até</span></th><th class="n">p90<span class="sub">9 em cada 10 levaram até</span></th><th class="n">chamadas ao modelo<span class="sub">média por consulta</span></th></tr></thead><tbody>${vs.map(([v, x]) =>
    `<tr><td>${esc(curtoVariante(v))}</td><td class="n">${num(x.n)}</td><td class="n">${pct(x.entregues / x.n)}</td><td class="n">${segundos(x.segundos_mediana)}</td><td class="n">${segundos(x.segundos_p90)}</td><td class="n">${num(Math.round(x.chamadas / x.n))}</td></tr>`).join('')}</tbody></table>`
    : '<p class="vazio">Sem consultas ainda.</p>';
  desenharEtapas(m.etapas || {});
  const c = e.camadas;
  const paginas = LIN ? (LIN.arquivos.find(a => a.id === 'bronze/paginas.jsonl') || {}).linhas : null;
  const porArquivo = LIN ? LIN.fontes.map(f => `${esc(f.nome)}: ${num(f.paginas)}`).join(' · ') : '';
  const dimensao = LIN && LIN.parametros ? LIN.parametros.dimensao : null;
  const etapa = (id, nome, papel, valor, faz, para, extra = '') =>
    `<li class="etapa-camada" data-camada="${id}"><details${CAMADAS_ABERTAS.has(id) ? ' open' : ''}><summary><span class="funcao">${papel}</span><h4>${nome}</h4><span class="v">${valor}</span></summary><p class="faz">${faz}</p><p class="para">${para}</p>${extra}</details></li>`;
  // 08/11, 20h47: a função de cada camada pelo que ela faz com o dado (Extração, Conversão, Padronização, Validação,
  // Consolidação, Disponibilização) e cada número com o que ele conta: "trechos", a mesma palavra do Fluxo da consulta
  const trechos = n => `${num(n)} ${n === 1 ? 'trecho' : 'trechos'}`;
  $('#camadas').innerHTML = `<ol class="fluxo-camadas">
    ${etapa('landing', 'Landing', 'Extração', `${num(c.fontes)} arquivos originais`, 'Guarda cada arquivo exatamente como a fonte o publicou (PDF ou página HTML), sem nenhuma alteração.', 'Para provar o que foi lido: se a fonte mudar, a versão usada continua aqui.')}
    ${etapa('bronze', 'Bronze', 'Conversão', paginas ? `${num(paginas)} páginas convertidas em texto` : `${num(c.fontes)} arquivos convertidos em texto`, 'Converte cada arquivo em texto, página por página, e registra a procedência: de onde veio, quando foi conferido e a impressão digital do arquivo (o SHA-256).', 'Para ligar cada resposta ao arquivo exato de onde ela saiu.', porArquivo ? `<p class="por-arquivo">Páginas por arquivo: ${porArquivo}</p>` : '')}
    ${etapa('silver', 'Silver', 'Padronização', `${trechos(c.unidades)} padronizados`, 'Divide o texto em trechos (um artigo, uma pergunta e a resposta, uma seção), todos com os mesmos campos: fonte, título, texto e vigência.', 'Para que a busca compare trechos comparáveis.')}
    ${etapa('quarentena', 'Em quarentena', 'Validação', `${trechos(c.quarentena)} ${c.quarentena === 1 ? 'retido' : 'retidos'}`, `Retém os trechos que não podem servir de resposta: ${num(c.unidades)} − ${num(c.quarentena)} = ${num(c.publicadas)} seguem para a gold.`, 'Para que a busca nunca encontre um trecho revogado, ilegível, duplicado ou curto demais.',
      `<ul class="retidas">${e.quarentena.map(q => `<li><b>${esc(q.nome_fonte || q.id)}${q.titulo ? `, ${esc(q.titulo)}` : ''}</b>: ${esc(RETIDA[q.motivo] || q.motivo)}</li>`).join('')}</ul>`)}
    ${etapa('gold', 'Gold', 'Consolidação', `${trechos(c.publicadas)} ${c.publicadas === 1 ? 'aprovado' : 'aprovados'}`, 'Reúne os trechos aprovados, cada um com a vigência e a procedência.', 'É o que a Lastrea pode citar: a busca só enxerga estes.')}
    ${etapa('serving', 'Serving', 'Disponibilização', `${trechos(c.publicadas)} ${c.publicadas === 1 ? 'pesquisável' : 'pesquisáveis'}`, `O índice de busca sobre os trechos aprovados: por palavras (BM25) e por significado (vetores${dimensao ? ` de ${num(dimensao)} números` : ''}, do modelo ${esc(e.parametros.embeddings)}).`, 'Para achar, em milissegundos, os trechos que respondem a cada pergunta.')}
  </ol>`;
  pintarBotaoCamadas();
  desenharFluxoConsulta();
  const p = e.parametros;
  $('#parametros').innerHTML = `<table><tbody>
    <tr><td>modo</td><td>${esc(nomeModo(e.modo))}</td></tr><tr><td>modelo</td><td class="dado">${esc(p.modelo)}</td></tr>
    <tr><td>embeddings</td><td class="dado">${esc(p.embeddings)}</td></tr><tr><td>τ (limiar da consistência)</td><td>${num(p.tau)}</td></tr>
    <tr><td>amostras (M)</td><td>${p.amostras}</td></tr><tr><td>trechos achados (k)</td><td>${p.trechos}</td></tr><tr><td>só CPU</td><td>${p.so_cpu ? 'sim' : 'não'}</td></tr></tbody></table>`;
  $('#variantes').innerHTML = `<table><thead><tr><th>no seletor do chat</th><th>busca</th><th>controles</th></tr></thead><tbody>${e.variantes.map(v =>
    `<tr><td>${esc(v.nome)}<br><span class="nada">${esc(v.descricao)}</span></td><td class="dado">${esc(v.busca)}</td><td>${v.controles.length ? v.controles.map(c => esc(nomeControle(c))).join(', ') : 'nenhum'}</td></tr>`).join('')}</tbody></table>`;
}

// ======================================================================================================
// O Início (doc 27, seção 6.2): a página de relatório. "Hoje" é o dia de quem olha: a 0h00 no fuso do navegador,
// mandada à API com o fuso (o registro grava em UTC; sem o fuso, às 22h em Brasília já seria amanhã em UTC).
// ======================================================================================================
let HOJE = null;            // /admin/metricas?desde=<a 0h00 de hoje, com o fuso>
const dois = n => String(n).padStart(2, '0');
const DIAS = ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'];
function fusoLocal(quando = new Date()) {                 // o fuso do navegador, como no fim de uma data ISO: "-03:00"
  const fuso = -quando.getTimezoneOffset(), a = Math.abs(fuso);                    // em minutos: Brasília = −180
  return `${fuso >= 0 ? '+' : '-'}${dois(Math.floor(a / 60))}:${dois(a % 60)}`;
}
function inicioDoDia(agora = new Date()) {
  const meia = new Date(agora.getFullYear(), agora.getMonth(), agora.getDate());   // a 0h00 de hoje, no fuso local
  return `${meia.getFullYear()}-${dois(meia.getMonth() + 1)}-${dois(meia.getDate())}T00:00:00${fusoLocal(meia)}`;
}
// o resumo da visão geral com "por dia" no dia de quem olha (13/11): o registro grava em UTC, e às 22h de Brasília
// já é o dia seguinte em UTC; a API converte cada consulta para este fuso antes de tirar o dia
const rotaMetricas = () => '/admin/metricas?fuso=' + encodeURIComponent(fusoLocal());
const horaCurta = d => `${dois(d.getHours())}h${dois(d.getMinutes())}`;                     // 14h31
const diaCurto = d => `${DIAS[d.getDay()]} ${dois(d.getDate())}/${dois(d.getMonth() + 1)}`;   // sáb 07/11
// 13/11 (P3): com o ano quando ele não é o de agora. Sem ele, o prazo do IRPF ("seg 11/10", de 2027) parecia passado
const diaAno = d => diaCurto(d) + (d.getFullYear() === new Date().getFullYear() ? '' : `/${d.getFullYear()}`);   // sáb 09/01/2027
const diaHora = iso => { const d = new Date(iso); return `${diaAno(d)}, ${horaCurta(d)}`; };   // sex 16/10, 00h59
function dataSo(iso) { const [a, m, d] = String(iso).split('-').map(Number); return new Date(a, m - 1, d); }   // "2026-11-25", no fuso local
function duracao(s) {                                       // 112 -> "1 min 52 s"; 8.4 -> "8,4 s"
  if (s === null || s === undefined) return '—';
  if (s < 59.5) return `${num(s, s < 10 ? 1 : 0)} s`;
  const t = Math.round(s);
  return `${Math.floor(t / 60)} min ${t % 60} s`;
}
const vezes = (n, um, varios) => n === 1 ? um : varios.replace('#', num(n));
const ORDEM_ONDE = ['fontes', 'fluxo', 'servicos', 'visao', 'consultas'];   // da origem para a entrega
const posicao = onde => { const i = ORDEM_ONDE.indexOf(onde); return i < 0 ? ORDEM_ONDE.length : i; };
// 13/11 (P3, decisão do Daniel): o livro inteiro na cor da situação, sempre com o ícone e a palavra no pé
const SITUACAO_LIVRO = { 'em dia': ['em-dia', '✓ em dia até'], 'revisar em breve': ['revisar', '! revisar até'],
  vencida: ['vencida', '✕ vencida desde'], 'sem regra': ['sem-regra', '– sem prazo de revisão'] };
// O domínio de cada fonte (13/11): um campo da política de dados (lastrea/domain/brokerage/data_policy.json) que a
// ficha traz. O filtro vale na estante do Início e em Dados › Fontes, e fica guardado no navegador.
let filtroDominio = lembrar('filtro-dominio', 'todos');
const dominios = ficha => [...new Set(ficha.map(f => f.dominio || 'Sem domínio'))].sort((a, b) => a.localeCompare(b, 'pt-BR'));
function desenharFiltrosDominio() {
  if (!SAUDE) return;
  const ds = dominios(SAUDE.ficha);
  if (filtroDominio !== 'todos' && !ds.includes(filtroDominio)) filtroDominio = 'todos';
  const chips = `<span>domínio</span>${[['todos', 'Todos'], ...ds.map(d => [d, d])].map(([v, r]) =>
    `<button type="button" class="alternar" data-filtro-dominio="${esc(v)}" aria-pressed="${filtroDominio === v}">${esc(r)}</button>`).join('')}`;
  ['#filtro-dominio', '#filtro-dominio-fontes'].forEach(s => { if ($(s)) $(s).innerHTML = chips; });
  aplicarDominio();
}
function aplicarDominio() {              // esconde o que é de outro domínio: os grupos da estante e as fontes das duas fichas
  const dominioDe = new Map((SAUDE ? SAUDE.ficha : []).map(f => [f.fonte, f.dominio || 'Sem domínio']));
  const fora = d => filtroDominio !== 'todos' && d !== filtroDominio;
  document.querySelectorAll('#estante .grupo-dominio').forEach(g => { g.hidden = fora(g.dataset.dominio); });
  document.querySelectorAll('#cartoes-fontes .fonte[data-fonte], #ficha-fontes tr[data-fonte]').forEach(e => { e.hidden = fora(dominioDe.get(e.dataset.fonte)); });
}
const formatoFonte = f => String(f || '').startsWith('pdf') ? 'PDF' : f === 'html' ? 'página da web' : f || '';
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
  // a estante: cada fonte é um livro na cor da sua situação; a que pede atenção sobe e ganha uma etiqueta (o que
  // fazer); os livros ficam agrupados por domínio (13/11), em ordem alfabética, e o filtro de domínio esconde os outros
  const livro = f => {
    const ate = f.revisar_ate ? diaAno(dataSo(f.revisar_ate)) : '';
    const [classe, rotulo] = SITUACAO_LIVRO[f.situacao] || SITUACAO_LIVRO['sem regra'];
    const etiqueta = { 'vencida': 'conferir a vigência no site', 'revisar em breve': vezes(f.faltam_dias, 'falta 1 dia', 'faltam # dias'),
      'sem regra': 'a política não diz quando revisar' }[f.situacao] || '';
    return `<div class="lugar">${etiqueta ? `<span class="etiqueta ${classe}">${esc(etiqueta)}</span>` : ''}<button type="button" class="livro estado-${classe}${etiqueta ? ' alto' : ''}" data-ir="fontes" data-situacao="${esc(f.situacao)}" title="${esc(f.nome)}, de ${esc(f.dono || f.fonte)}: ${esc(f.situacao)}${ate ? ` (revisar até ${ate}, 23h59)` : ''}"><span class="dono">${esc(DONO_CURTO[f.fonte] || f.dono || f.fonte)}<span class="formato">${esc(formatoFonte(f.formato))}</span></span><span class="titulo-livro">${esc(f.nome)}</span><span class="rodape">${esc(rotulo)}${ate && f.situacao !== 'sem regra' ? ` ${esc(ate)}` : ''}</span></button></div>`;
  };
  $('#estante').innerHTML = dominios(s.ficha).map(d => `<div class="grupo-dominio" data-dominio="${esc(d)}"><span class="nome-dominio">${esc(d)}</span><div class="livros">${s.ficha.filter(f => (f.dominio || 'Sem domínio') === d).map(livro).join('')}</div></div>`).join('');
  desenharFiltrosDominio();
  // os números do dia (a janela: da 0h00 até agora, com a data)
  $('#inicio-janela').textContent = `${diaCurto(agora)}, das 00h00 às ${horaCurta(agora)}`;
  $('#inicio-numeros tbody').innerHTML = [
    [`Consultas, de ${vezes(h.pessoas, '1 pessoa', '# pessoas')}`, num(h.total)],
    ['Entregues com a fonte', num(h.entregues)],
    [falhas ? 'Barradas ou com falha técnica' : 'Barradas antes de chegar', num(barradas)],
    ['Sem base na fonte', num(semBase)],
    ['Tempo por consulta', duracao(h.segundos_mediana)],                 // a mediana (sem o nome, desde 08/11)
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
// Onde o tempo vai (08/11, 20h47, refeito): uma barra por variante, do começo ao fim da consulta, com as etapas nomeadas
// como no Fluxo da consulta e na ordem em que acontecem. O registro mede o tempo em quatro partes (respond.py,
// medir): "busca" (a recuperação e a contextualização), "gulosa" (a geração), "controles" (as validações e a conta da
// consistência, que são só contas) e "amostras" (as respostas a mais que a consistência pede ao modelo).
const ETAPAS = [['busca', 'Recuperação e contextualização'], ['gulosa', 'Geração'], ['controles', 'Validações'], ['amostras', 'Consistência (as amostras)']];
function desenharEtapas(etapas) {
  const vs = Object.keys(etapas).sort((a, b) => ((METRICAS.por_variante[b] || {}).n || 0) - ((METRICAS.por_variante[a] || {}).n || 0));
  if (!vs.length) { $('#etapas').innerHTML = '<p class="vazio">As consultas gravadas a partir de 23/10/2026 trazem o tempo de cada etapa; ainda não há nenhuma.</p>'; return; }
  const demo = ESTADO && ESTADO.modo === 'reprodução';
  const legenda = `<div class="legenda" style="padding:0 0 10px">${ETAPAS.map(([, rot], i) => `<span><i class="e${i + 1}"></i>${esc(rot)}</span>`).join('')}</div>`;
  // a frase que resume (só no modo execução, em que os tempos valem): a etapa que mais pesa na variante mais usada
  const v0 = etapas[vs[0]], maior = ETAPAS.filter(([k]) => v0[k]).sort(([a], [b]) => v0[b].fracao - v0[a].fracao)[0];
  const resumo = demo
    ? `<p class="aviso-modo">No modo demonstração, as respostas vêm gravadas, sem chamar o modelo: o tempo de cada etapa só é medido no modo execução. Abaixo, as etapas por que cada variante passa.</p>`
    : maior ? `<p class="resumo-tempo">Em ${esc(curtoVariante(vs[0]))}, ${pct(v0[maior[0]].fracao)} do tempo vai para ${esc(minuscula(maior[1]))}. Quase todo o tempo é o modelo, que roda no processador; a busca e as validações levam milissegundos.</p>` : '';
  const linhas = vs.map(v => {
    const x = etapas[v], total = (METRICAS.por_variante[v] || {}).segundos_mediana;
    const partes = ETAPAS.map(([k, rot], i) => [k, rot, i + 1]).filter(([k]) => x[k]);
    // no modo demonstração, os tempos não são do modelo: a barra fica vazia e a lista mostra só as etapas, sem números
    const trilha = demo ? '<span class="vazia">medido no modo execução</span>' : partes.filter(([k]) => x[k].fracao > 0).map(([k, rot, i]) =>
      `<span class="e${i}" style="flex-grow:${x[k].fracao}" title="${esc(rot)}: ${pct(x[k].fracao)} do tempo, ${segundos(x[k].mediana)} na mediana"></span>`).join('');
    const lista = partes.map(([k, rot, i]) => `<li><i class="e${i}"></i>${esc(rot)}${demo ? '' : ` <b>${segundos(x[k].mediana)}</b> <span class="nada">${pct(x[k].fracao)}</span>`}</li>`).join('');
    return `<div class="tempo-variante"><div class="cab"><b>${esc(curtoVariante(v))}</b><span class="nada">${demo || total === null || total === undefined ? '' : `mediana do total: ${segundos(total)}`}</span></div>
      <div class="trilha-tempo" role="img" aria-label="${esc(curtoVariante(v))}: ${partes.map(([k, rot]) => `${rot} ${pct(x[k].fracao)}`).join(', ')}">${trilha}</div><ul class="partes-tempo">${lista}</ul></div>`;
  }).join('');
  $('#etapas').innerHTML = resumo + legenda + `<div class="tempos-variantes">${linhas}</div>`;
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
      `<tr><td>${a.nota > 0 ? 'positiva' : 'negativa'}</td><td style="white-space:nowrap">${esc(quando(a.em))}</td><td>${esc([a.motivo, a.comentario].filter(Boolean).join(' · ') || '—')}</td><td>${a.consulta ? `<button type="button" class="link" data-consulta="${a.consulta}">#${a.consulta} no fluxo</button>${a.ambigua ? ' <span class="nada" title="Mais de uma consulta produziu este mesmo texto: esta é a mais provável (a de quem avaliou, a mais recente antes da avaliação).">provável</span>' : ''}` : '<span class="nada">não achada</span>'}</td></tr>`).join('')}</tbody></table></div>`;
}
function desenharGovernanca() {
  const g = SAUDE;
  if (!g) return;
  const SIT = { 'em dia': true, 'revisar em breve': null, vencida: false };
  // 13/11 (P3): as datas por extenso (a vigência conferida é um dia; o registro não guarda a hora); cada linha diz de
  // que fonte é (o filtro de domínio) e cada célula, o rótulo dela, que vira o título do campo nos cartões do celular
  const dia = iso => iso ? diaAno(dataSo(iso)) : '—';
  const cel = (rotulo, html, extra = '') => `<td data-rotulo="${rotulo}"${extra}><span class="v">${html}</span></td>`;
  $('#ficha-fontes').innerHTML = `<table><thead><tr><th>fonte</th><th>dono</th><th>classificação</th><th>recorte</th><th>vigência conferida</th><th>revisar até</th><th>situação</th><th>SHA-256</th></tr></thead><tbody>${g.ficha.map(f =>
    `<tr data-fonte="${esc(f.fonte)}">${cel('fonte', `<span class="dado">${esc(f.fonte)}</span><br><span class="nada">${esc(f.nome)}</span>`)}${cel('dono', esc(f.dono))}${cel('classificação', esc(f.classificacao))}${cel('recorte', esc(f.recorte))}${cel('vigência conferida', esc(dia(f.conferida_em)), ' style="white-space:nowrap"')}${cel('revisar até', `${esc(dia(f.revisar_ate))}<br><span class="nada">a cada ${num(f.revisar_a_cada_dias)} dias</span>`, ' style="white-space:nowrap"')}${cel('situação', pilula(SIT[f.situacao], f.situacao, f.por_que))}${cel('SHA-256', `${esc((f.sha256 || '').slice(0, 12))}…`, ` class="dado" title="${esc(f.sha256)}"`)}</tr>`).join('')}</tbody></table>`;
  desenharFiltrosDominio();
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
    <p><b>Os limites dos alertas</b> (nas últimas ${num(lim.ultimas_consultas)} consultas): "não encontrei" acima de ${pct(lim.nao_encontrei_max)}; 9 em cada 10 respostas da RAG+C+V levando mais de ${num(lim.p90_artefato_s)} s; ${num(lim.falhas_tecnicas_critico)} falhas técnicas é crítico; avaliações negativas acima de ${pct(lim.avaliacoes_negativas_max)}; aviso ${num(lim.fonte_revisar_aviso_dias)} dias antes de uma fonte vencer.</p>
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
  [METRICAS, CONSULTAS] = await Promise.all([pedir(rotaMetricas()), pedir('/admin/consultas?n=200').then(r => r.consultas)]);
  desenharVisao(); desenharConsultas(); fcPreencher();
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
// O passo a passo de uma consulta do registro, montado a partir de /admin/consultas/{id}: o Fluxo da consulta usa
// estes blocos ao acompanhar uma consulta (fcAcompanhar).
function trechoConsulta(t, { citado = false, frase = null } = {}) {
  if (t.ausente) return `<div class="trecho"><header><span class="rot">${esc(t.rotulo)}</span><span class="dado">${esc(t.id)}</span><span class="cab">não está mais na gold</span></header></div>`;
  let txt = esc(t.conteudo);
  if (frase) { const f = esc(frase.replace(/…$/, '')); const i = txt.indexOf(f); if (i >= 0) txt = txt.slice(0, i) + `<mark>${f}</mark>` + txt.slice(i + f.length); }
  const papel = t.papel === 'achada' ? `achada · ${t.pos_busca}ª da busca` : t.papel === 'vizinha' ? 'vizinha' : '';
  return `<div class="trecho${citado ? ' citado' : ''}"><header><span class="rot">${esc(t.rotulo)}${citado ? ' · citado' : ''}</span><span class="dado">${esc(t.id)}</span>${papel ? `<span class="chip">${esc(papel)}</span>` : ''}<span class="cab">${esc(t.nome_fonte)} · ${esc(t.secao)}</span></header><div class="txt">${txt}</div></div>`;
}
function blocosDaConsulta(d) {          // os blocos de cada etapa de uma consulta (a explicação e o detalhe)
  const v = variante(d.variante), lig = new Set(v.controles), ctrl = d.controles || {}, g = d.gulosa || {};
  const P = {};
  P.chat = { titulo: 'A pergunta', resumo: quando(d.em).slice(0, 10),
    exp: `<h4>A pergunta chega pelo chat</h4><p>${d.usuario ? `Quem perguntou: <b>${esc(d.usuario)}</b>.` : 'Sem e-mail: a pergunta veio direto pela API (ou o chat não repassou quem era).'} Quando: ${esc(quando(d.em))}.</p>`,
    det: () => `<div class="formula" style="white-space:pre-wrap">${esc(d.pergunta)}</div>` };
  P.api = { titulo: 'A API e a variante', resumo: curtoVariante(d.variante),
    exp: `<h4>${esc(v.nome)}</h4><p>${esc(v.descricao || '')}</p><p>Controles ligados: ${v.controles.length ? v.controles.map(c => esc(nomeControle(c))).join(' e ') : 'nenhum'}. Busca: <span class="dado">${esc(v.busca || 'hibrida')}</span>.</p>`,
    det: () => '<p class="nada">A API conferiu a chave do chat e passou a pergunta ao caminho de resposta (lastrea/serving/answer/respond.py).</p>' };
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
  return P;
}
// ======================================================================================================
// Consultas › Fluxo da consulta (08/11, 20h47): o fluxograma de uma pergunta, da chegada ao destino.
//  - as etapas na ordem em que acontecem; a base de conhecimento fica ao lado da recuperação (é de onde ela lê) e o
//    destino se divide em dois: liberada (com a fonte) ou retida (com o motivo), cada uma com o seu registro;
//  - o que não existe nesta fase (várias máquinas na fila, a base externa) aparece tracejado, "desligado nesta fase";
//  - a variante acende o caminho: o modelo puro (LLM) não busca nada; a RAG não confere; a RAG+V só valida; a RAG+C
//    só pede as amostras; a RAG+C+V faz tudo. As que o chat não oferece aparecem para comparar, sem números;
//  - "Acompanhar uma consulta": o caminho de uma consulta do registro, onde ela passou e onde parou;
//  - a explicação de cada etapa fica ao lado (no celular, logo abaixo da etapa clicada), com os detalhes técnicos
//    recolhidos.
// ======================================================================================================
const REGRA_V = { formato: 'V1', citacao_inexistente: 'V2', sem_ancoragem: 'V3', nao_conferida: 'V3' };
const FC_ORDEM = ['pergunta', 'recepcao', 'fila', 'recuperacao', 'contextualizacao', 'geracao', 'validacoes', 'consistencia', 'destino'];
let fcVariante = lembrar('fc-variante', 'base-com-controles');
let fcNo = 'pergunta';        // a etapa aberta ao lado
let fcConsulta = null;        // a consulta acompanhada: { d (o detalhe), P (os blocos do passo a passo), est (o percurso) }
const fcEstreito = matchMedia('(max-width: 900px)');

// As variantes, na ordem do pedido: o modelo puro, a RAG, a RAG+V, a RAG+C, a RAG+C+V e as outras que o chat oferecer.
// 18/11 (Fluxo 3D, etapa 1; decisão 1 A do Daniel): o modelo puro e a RAG+C entraram no chat e vêm da API (o modelo puro
// é a variante sem busca, "busca": null); as de comparação, "fora do chat", só aparecem se a API não as tiver.
function fcCaminhos() {
  const chave = c => [...c].sort().join('+'), ordem = ['', 'validacao', 'consistencia', 'consistencia+validacao'];
  const pos = v => { if (v.semBase) return -1; const i = ordem.indexOf(chave(v.controles)); return i < 0 ? ordem.length : i; };
  const lista = ESTADO ? ESTADO.variantes.map(v => ({ id: v.id, nome: curtoVariante(v.id), controles: v.controles, semBase: v.busca === null, chat: true })) : [];
  if (!lista.some(v => chave(v.controles) === 'consistencia' && !v.semBase)) lista.push({ id: 'rag-c', nome: 'RAG+C', controles: ['consistencia'], chat: false });
  if (!lista.some(v => v.semBase)) lista.push({ id: 'llm', nome: 'Modelo puro (LLM)', controles: [], semBase: true, chat: false });
  lista.sort((a, b) => pos(a) - pos(b));
  return [{ id: 'todas', nome: 'todas', controles: ['validacao', 'papel', 'consistencia'], chat: true }, ...lista];
}
function fcCaminho(id) { return fcCaminhos().find(c => c.id === id) || fcCaminhos().find(c => c.id === 'base-com-controles') || fcCaminhos()[0]; }
function fcUsa(cam) {                    // as etapas que a variante percorre
  const u = new Set(['pergunta', 'recepcao', 'fila', 'geracao', 'destino', 'liberada', 'retida']);
  if (!cam.semBase) ['recuperacao', 'base', 'contextualizacao'].forEach(n => u.add(n));
  if (cam.controles.includes('validacao') || cam.controles.includes('papel')) u.add('validacoes');
  if (cam.controles.includes('consistencia')) u.add('consistencia');
  return u;
}
function fcContas(cam) { return cam.chat ? contasDe(cam.id) : null; }
function contasDe(id) {
  const f = METRICAS && METRICAS.fluxo;
  return (f && f[id]) || { perguntas: 0, absteve: 0, falha: 0, respondeu: 0, validacao: 0, barrou_V1: 0, barrou_V2: 0, barrou_V3: 0, barrou_papel: 0, amostras: 0, barrou_consistencia: 0, entregues: 0 };
}
// O percurso de uma consulta: em cada etapa, "passou", "parou" (onde ela saiu do caminho) ou "pulada" (a variante não
// usa a etapa, ou a consulta parou antes); no destino, qual dos dois ela tomou.
function fcPercurso(d) {
  const usa = fcUsa(fcCaminho(d.variante)), motivo = d.motivo || '';
  const parada = d.entregou ? null : motivo.startsWith('validacao') || motivo.startsWith('papel') ? 'validacoes'
    : motivo.startsWith('consistencia') ? 'consistencia' : 'geracao';      // não consta e falha técnica: na geração
  const est = {};
  let parou = false;
  ['pergunta', 'recepcao', 'fila', 'recuperacao', 'base', 'contextualizacao', 'geracao', 'validacoes', 'consistencia'].forEach(no => {
    if (!usa.has(no) || parou) est[no] = 'pulada';
    else if (no === parada) { est[no] = 'parou'; parou = true; }
    else est[no] = 'passou';
  });
  est.destino = 'passou';
  est.liberada = d.entregou ? 'escolhido' : 'pulada';
  est.retida = d.entregou ? 'pulada' : 'escolhido';
  return est;
}

// O que cada etapa mostra no fluxograma: o número, o nome, uma linha do que faz e o que se conta nela.
function fcPar() { const p = ESTADO ? ESTADO.parametros : {}; return { k: p.trechos || 5, m: p.amostras || 5, tau: p.tau ?? 0.4, modelo: p.modelo || 'qwen2.5:3b', emb: p.embeddings || 'bge-m3' }; }
const fcPrecisa = () => { const { m, tau } = fcPar(); return Math.ceil(tau * m - 1e-9); };   // τ = 0,4 de 5: pelo menos 2
function fcNos() {
  const { k, m, modelo } = fcPar(), pub = ESTADO ? ESTADO.camadas.publicadas : 0;
  return {
    pergunta: [1, 'Pergunta do usuário', 'Escrita no chat, com a variante escolhida no seletor.'],
    recepcao: [2, 'Recepção da pergunta', 'A API confere a chave do chat, lê a pergunta e identifica a variante.'],
    fila: [3, 'Fila', 'Uma consulta por vez: o modelo roda no processador desta máquina.'],
    recuperacao: [4, 'Recuperação', `Duas buscas, por palavras e por significado, fundidas: ficam os ${k} melhores trechos.`],
    base: [null, 'Base de conhecimento', `${num(pub)} trechos aprovados, de onde a recuperação lê.`],
    contextualizacao: [5, 'Contextualização', 'Monta o pedido ao modelo: a instrução, a pergunta e os trechos (T1, T2…).'],
    geracao: [6, 'Geração', `${modelo}, temperatura 0: a resposta e o trecho citado, ou "não consta".`],
    validacoes: [7, 'Validações', 'Três portões em sequência: a resposta passa em cada um para seguir.'],
    consistencia: [8, 'Consistência', `O modelo responde mais ${m} vezes; passa se pelo menos ${fcPrecisa()} repetirem a resposta.`],
    destino: [9, 'Destino', 'Liberada com a fonte ou retida com o motivo; as duas ficam no registro.'],
    liberada: [null, 'Liberada', 'A resposta chega ao chat com a fonte.'],
    retida: [null, 'Retida', 'O chat recebe "Não encontrei", com o porquê.'],
  };
}
// a contagem de uma etapa: o número e o que ele conta; acompanhando uma consulta, o que aconteceu nela
function fcConta(no, cam, c, usa) {
  if (fcConsulta) {
    const e = fcConsulta.est[no];
    return e === 'parou' ? ['✗', 'parou aqui'] : e === 'pulada' ? ['–', 'não percorrida'] : e === 'escolhido' ? ['✓', 'o destino'] : ['✓', 'passou'];
  }
  if (!usa.has(no)) return ['–', 'não usada'];
  if (!c) return ['', ''];                       // fora do chat: o aviso acima do fluxograma diz isso uma vez só
  const n = { pergunta: c.perguntas, recepcao: c.perguntas, fila: c.perguntas, recuperacao: c.perguntas, contextualizacao: c.perguntas,
    geracao: c.perguntas, validacoes: c.validacao, consistencia: c.amostras, destino: c.perguntas, liberada: c.entregues, retida: c.perguntas - c.entregues }[no];
  return n === undefined ? ['', ''] : [num(n), no === 'validacoes' || no === 'consistencia' ? (n === 1 ? 'conferida' : 'conferidas') : no === 'liberada' || no === 'retida' ? '' : (n === 1 ? 'consulta' : 'consultas')];
}

function fcBotao(no, nos, cam, c, usa) {
  const [n, titulo, faz] = nos[no], [valor, rot] = fcConta(no, cam, c, usa);
  return `<button type="button" class="fc-no" data-ver="${no}" aria-pressed="${fcNo === no}">
    <span class="fc-cab">${n ? `<span class="fc-num">${n}</span>` : ''}<span class="fc-titulo">${esc(titulo)}</span><span class="fc-conta"><span class="n">${esc(valor)}</span>${rot ? ` <span class="n-rot">${esc(rot)}</span>` : ''}</span></span>
    <span class="fc-faz">${esc(faz)}</span></button>`;
}
function fcClasse(no, usa) {            // no caminho, apagada; acompanhando: passou, parou ou o destino
  const e = fcConsulta ? fcConsulta.est[no] : usa.has(no) ? 'no-caminho' : 'pulada';
  const cls = e === 'pulada' ? ['pulada'] : fcConsulta ? ['no-caminho', e] : ['no-caminho'];
  if (fcNo === no) cls.push('aberta');
  return cls.join(' ');
}
function desenharFluxoConsulta() {
  if (!ESTADO || !$('#fc-etapas')) return;
  const cam = fcCaminho(fcConsulta ? fcConsulta.d.variante : fcVariante), usa = fcUsa(cam), c = fcContas(cam), nos = fcNos();
  const ehPapel = cam.controles.includes('papel');
  // o seletor das variantes
  $('#fc-variantes').innerHTML = `<span>variante</span>${fcCaminhos().map(v => `<button type="button" class="alternar${v.chat ? '' : ' fora'}" data-fcv="${esc(v.id)}" aria-pressed="${v.id === cam.id}">${esc(v.nome)}${v.chat ? '' : ' <span class="fora-chat">fora do chat</span>'}</button>`).join('')}`;
  // o que já estava com o foco volta a ter o foco; a explicação sai de dentro da lista antes de ela ser refeita
  const foco = document.activeElement && document.activeElement.closest ? (document.activeElement.closest('#fc-etapas [data-ver]') || {}).dataset : null;
  $('.fc-corpo').appendChild($('#fc-lado'));
  const li = (no, dentro) => `<li data-no="${no}" class="${fcClasse(no, usa)}">${no === 'recuperacao' ? '' : fcBotao(no, nos, cam, c, usa)}${dentro || ''}</li>`;
  const desligado = (titulo, texto) => `<div class="desligado"><b>${esc(titulo)}</b><span>${esc(texto)}</span><span class="tag">desligado nesta fase</span></div>`;
  const conta = n => `<span class="n">${num(n)}</span>`;
  const somaVariante = !!c && !fcConsulta;                          // os números da variante (não ao acompanhar)
  const chaveDoMotivo = m => !m ? '' : m === 'nao_consta' ? 'absteve' : m === 'falha_tecnica' ? 'falha' : m.startsWith('papel') ? 'barrou_papel'
    : m.startsWith('consistencia') ? 'barrou_consistencia' : m.startsWith('validacao') ? 'barrou_' + (REGRA_V[m.split(':')[1]] || 'V1') : '';
  const desta = fcConsulta && !fcConsulta.d.entregou ? chaveDoMotivo(fcConsulta.d.motivo) : '';
  const fontes = LIN ? LIN.fontes.map(f => `<li><span>${esc(f.nome)}</span><span class="dado">${num(f.unidades.gold)}</span></li>`).join('') : '';
  const { k, m, tau } = fcPar();
  const barrou = n => ` <span class="barrou${n ? '' : ' zero'}">barrou ${num(n)}</span>`;
  const portao = (id, nome, chave) => `<li class="portao${desta === chave ? ' esta' : ''}"><b>${id}</b> ${esc(nome)}${somaVariante && usa.has('validacoes') ? barrou(c[chave]) : ''}</li>`;
  const motivos = [['Sem base: o modelo disse que não consta', 'absteve'], ['Falha técnica: a saída veio cortada', 'falha'], ['V1 · formato', 'barrou_V1'],
    ['V2 · citação', 'barrou_V2'], ['V3 · ancoragem', 'barrou_V3'], ...(ehPapel ? [['P · papel do valor', 'barrou_papel']] : []), ['Consistência: as amostras discordaram', 'barrou_consistencia']];
  // a variante que o chat não oferece: o caminho aparece para comparar, e o aviso diz uma vez que não há números
  $('#fc-aviso').hidden = cam.chat;
  $('#fc-aviso').textContent = cam.chat ? '' : `${cam.nome} não é oferecida no chat nesta fase: o caminho aparece para comparar, sem números do registro.`;
  $('#fc-etapas').innerHTML = [
    li('pergunta', `<div class="fc-sub"><span class="chip">variante: ${esc(cam.id === 'todas' ? 'todas' : cam.nome)}</span></div>`),
    li('recepcao'),
    li('fila', desligado('Várias máquinas', 'cada uma atendendo uma consulta, com a fila distribuída entre elas')),
    li('recuperacao', `<div class="fc-rec">${fcBotao('recuperacao', nos, cam, c, usa)}<div class="fc-sub fc-buscas"><span class="busca">BM25 · por palavras</span><span class="busca">Vetores · por significado</span><span class="fusao">Fusão RRF → ${k} trechos</span></div></div>
      <div data-no="base" class="fc-base ${fcClasse('base', usa)}">${fcBotao('base', nos, cam, c, usa)}${fontes ? `<ul class="fc-fontes">${fontes}</ul>` : ''}</div>`),
    li('contextualizacao', desligado('Base externa', 'buscar também em outra base de conhecimento')),
    li('geracao', `<div class="fc-sub"><span class="ramo">"não consta" ou saída cortada → Retida</span></div>`),
    li('validacoes', `<ol class="fc-sub portoes">${portao('V1', 'formato', 'barrou_V1')}${portao('V2', 'citação', 'barrou_V2')}${portao('V3', 'ancoragem', 'barrou_V3')}${ehPapel ? portao('P', 'papel do valor', 'barrou_papel') : ''}</ol>`),
    li('consistencia', `<div class="fc-sub"><span class="chip">${m} amostras · temperatura ${num(0.7)}</span><span class="chip">passa com ${fcPrecisa()} de ${m} (τ = ${num(tau)})</span>${somaVariante && usa.has('consistencia') ? barrou(c.barrou_consistencia) : ''}</div>`),
    li('destino', `<div class="fc-destinos">
      <div data-no="liberada" class="fc-destino ${fcClasse('liberada', usa)}">${fcBotao('liberada', nos, cam, c, usa)}<p class="registro">Registro: tabela de consultas, como entregue</p></div>
      <div data-no="retida" class="fc-destino ${fcClasse('retida', usa)}">${fcBotao('retida', nos, cam, c, usa)}
        <ul class="motivos-retida">${motivos.filter(([, ch]) => ch !== 'barrou_consistencia' || usa.has('consistencia')).filter(([, ch]) => !/barrou_(V|papel)/.test(ch) || usa.has('validacoes')).map(([r, ch]) => `<li${desta === ch ? ' class="esta"' : ''}><span>${esc(r)}</span>${fcConsulta ? (desta === ch ? '<span class="n">esta consulta</span>' : '') : c ? conta(c[ch]) : '<span class="n">—</span>'}</li>`).join('')}</ul>
        <p class="registro">Registro: tabela de consultas, com o motivo</p></div></div>`),
  ].join('');
  $('#fc-legenda').innerHTML = '<span><i class="lg-caminho"></i>o caminho da variante</span><span><i class="lg-pulada"></i>apagada: a variante não usa</span><span><i class="lg-desligado"></i>tracejada: desligado nesta fase</span>' +
    (fcConsulta ? '<span>✓ passou · ✗ parou aqui</span>' : '');
  $('#fc-parar').hidden = !fcConsulta;
  fcMostrarLado();
  if (foco && foco.ver) { const b = $(`#fc-etapas [data-ver="${foco.ver}"]`); if (b) b.focus({ preventScroll: true }); }
}

// A explicação ao lado: o que a etapa faz, para quê, os números da variante, a consulta acompanhada (se houver) e,
// recolhidos, os detalhes técnicos (onde fica no código).
function fcExplica(no, cam, c) {
  const { k, m, tau, modelo, emb } = fcPar(), e = ESTADO, pub = e ? e.camadas.publicadas : 0;
  const dim = LIN && LIN.parametros ? LIN.parametros.dimensao : 1024;
  const fila = COMPONENTES && COMPONENTES.api.fila;
  const variantes = fcCaminhos().filter(v => v.id !== 'todas').map(v => {
    const u = fcUsa(v), faz = [!u.has('recuperacao') ? 'responde só com o que o modelo sabe, sem a base' : 'busca na base',
      u.has('validacoes') ? (v.controles.includes('papel') ? 'validações com o papel do valor' : 'validações') : '', u.has('consistencia') ? 'consistência' : ''].filter(Boolean).join(', ');
    return `<li><b>${esc(v.nome)}</b>: ${esc(faz)}${v.chat ? '' : ' <span class="nada">(fora do chat nesta fase)</span>'}</li>`;
  }).join('');
  const X = {
    pergunta: { faz: `<p>O usuário escreve a pergunta no chat (Open WebUI) e escolhe a variante no seletor de modelos. A variante decide o caminho, isto é, por quais etapas a pergunta passa:</p><ul>${variantes}</ul>`,
      para: 'É a porta de entrada: quem pergunta não precisa saber nada da base.', codigo: 'lastrea/chat/ (a configuração do Open WebUI)' },
    recepcao: { faz: '<p>A API recebe o pedido do chat no formato da OpenAI (POST /v1/chat/completions). Confere a chave do chat (a API guarda só o hash SHA-256 dela), lê só a última mensagem do usuário, anota o e-mail de quem perguntou e identifica a variante pelo campo <span class="dado">model</span>.</p><p>As tarefas de fundo do chat (o título da conversa, as sugestões) são respondidas sem chamar o modelo.</p>',
      para: 'Para que só o chat autorizado pergunte e cada consulta fique ligada a quem perguntou.', codigo: 'lastrea/api/app.py, consultar()' },
    fila: { faz: `<p>A pergunta espera a vez. A fila atende uma consulta por vez, porque o modelo roda no processador desta máquina, e duas consultas ao mesmo tempo atrasariam as duas.${fila ? ` Com ${num(fila.limite)} na fila, a próxima é recusada na hora, com um aviso.` : ''}</p><p class="desligado-texto"><b>Desligado nesta fase:</b> várias máquinas, cada uma atendendo uma consulta. Com mais máquinas (ou uma placa de vídeo), a fila se distribuiria e a espera cairia.</p>`,
      para: 'Para que as respostas não disputem o processador.', codigo: 'lastrea/serving/queue.py', ir: ['fila', 'ver a fila agora em Operação › Fila e recursos'] },
    recuperacao: { faz: `<p>Duas buscas sobre os ${num(pub)} trechos aprovados:</p><ul><li><b>BM25, por palavras:</b> acha os trechos com as palavras da pergunta e dá mais peso às raras.</li><li><b>Vetores, por significado:</b> transforma a pergunta em uma lista de ${num(dim)} números (o modelo ${esc(emb)}) e acha os trechos de sentido parecido, mesmo escritos com outras palavras.</li></ul><p>A <b>fusão RRF</b> junta as duas listas pela posição de cada trecho, porque as notas das duas buscas não estão na mesma escala:</p><div class="formula">RRF(trecho) = Σ 1 / (60 + posição do trecho em cada lista)</div><p>Ficam os ${k} trechos mais bem colocados.</p>`,
      para: 'Uma busca sozinha erra: a de palavras perde os sinônimos, e a de significado perde números e siglas.', codigo: 'lastrea/serving/search/hybrid_rrf.py (com bm25.py e dense.py)' },
    base: { faz: `<p>Os trechos que a recuperação pode encontrar: os aprovados da camada Gold, cada um com a fonte, a vigência e a procedência. O índice de busca (por palavras e por vetores) é montado sobre eles.</p>${LIN ? `<table><tbody>${LIN.fontes.map(f => `<tr><td>${esc(f.nome)}</td><td class="n">${num(f.unidades.gold)} trechos</td></tr>`).join('')}</tbody></table>` : ''}`,
      para: 'A busca só enxerga estes trechos: os revogados, ilegíveis, duplicados ou curtos demais ficaram na quarentena.', codigo: 'gold/unidades.jsonl, gold/embeddings.npy e gold/indice.json, lidos por lastrea/layers/', ir: ['fluxo', 'ver as camadas e os portões na Linhagem dos dados'] },
    contextualizacao: { faz: `<p>Monta o pedido ao modelo: a instrução (responder só com o que está nos trechos e dizer qual trecho usou), a pergunta e os ${k} trechos achados. Se couber em 6.000 caracteres, entra também o trecho seguinte de cada um, porque a regra costuma continuar no parágrafo seguinte.</p><p>Cada trecho recebe um rótulo curto (T1, T2…), que o modelo usa para citar.</p><p class="desligado-texto"><b>Desligado nesta fase:</b> a base externa, isto é, buscar também em outra base de conhecimento e juntar os trechos dela ao pedido.</p>`,
      para: 'O rótulo permite citar sem erro: um modelo pequeno copia "T2" com segurança.', codigo: 'lastrea/serving/answer/respond.py → base.mensagem' },
    geracao: { faz: `<p>O modelo (${esc(modelo)}, no processador) lê o pedido e responde em um formato fixo (JSON), que o próprio Ollama obriga: o estado (RESPONDE ou NAO_CONSTA), a resposta (até 60 caracteres) e o rótulo do trecho citado.</p><p><b>Temperatura 0:</b> a cada palavra, o modelo escolhe sempre a mais provável. A mesma pergunta dá sempre a mesma resposta (a semente também é fixa).</p><p>Se o modelo diz que a resposta não consta nos trechos, a consulta vai direto para <b>Retida</b> (sem base), sem passar pelas validações; se a saída vem cortada ou fora do formato, também (falha técnica).</p>${cam.semBase ? '<p>No modelo puro, o pedido leva só a pergunta: o modelo responde com o que sabe sozinho, sem trechos para citar.</p>' : ''}`,
      para: 'É a resposta que o usuário recebe, se passar pelas conferências.', codigo: 'lastrea/serving/answer/respond.py (passo 3) → base.montar_chamada' },
    validacoes: { faz: `<p>Três portões em sequência. A resposta precisa passar em cada um para seguir; o primeiro que reprova a barra:</p><ol><li><b>V1, formato:</b> a resposta é do tipo que a pergunta pede (percentual, valor em reais, prazo, horário, número ou sim/não)?</li><li><b>V2, citação:</b> o rótulo citado está entre os trechos que o modelo leu (T1 a T${k} e os vizinhos)?</li><li><b>V3, ancoragem:</b> a resposta aparece no trecho citado? (Não se aplica a sim ou não.)</li>${cam.controles.includes('papel') ? '<li><b>P, papel do valor:</b> o valor responde ao que a pergunta pede (o mínimo, o máximo, o prazo certo)?</li>' : ''}</ol>`,
      para: 'Para barrar a resposta inventada antes de chegar a quem perguntou. O que elas não pegam: um valor que está no trecho, mas responde a outra pergunta.', codigo: `lastrea/gates/delivery/validation.py${cam.controles.includes('papel') ? ' e value_role.py' : ''}` },
    consistencia: { faz: `<p>Mesmo aprovada nas validações, a resposta só é liberada se o modelo a repetir. Ele responde de novo ${m} vezes, com temperatura ${num(0.7)} (um pouco de variação a cada vez), e conta quantas das ${m} repetem a resposta. Passa se pelo menos <b>${fcPrecisa()} de ${m}</b> repetirem (a fração s = repetiram ÷ ${m} precisa ser pelo menos τ = ${num(tau)}).</p>${fcTabelaS()}${METRICAS ? `<p>As ${m} amostras só são pedidas quando a resposta passou nas validações: ${num(METRICAS.chamadas_poupadas)} ${METRICAS.chamadas_poupadas === 1 ? 'chamada ao modelo foi evitada' : 'chamadas ao modelo foram evitadas'} até agora.</p>` : ''}`,
      para: `Uma resposta que muda a cada tentativa é um palpite. Repetir não prova que está certa: um erro que se repete nas ${m} tentativas também passa.`, codigo: 'lastrea/gates/delivery/consistency.py' },
    destino: { faz: '<p>A consulta termina em um de dois destinos, e os dois ficam gravados no registro:</p><ul><li><b>Liberada:</b> a resposta chega ao chat com a fonte.</li><li><b>Retida:</b> o chat recebe "Não encontrei", com o porquê; a resposta barrada fica guardada, e só este painel a mostra.</li></ul>',
      para: 'Em uma corretora, uma resposta errada com fonte é pior que dizer que não encontrou: a pessoa volta à fonte.', codigo: 'lastrea/api/formatting.py e lastrea/lineage/registry.py' },
    liberada: { faz: '<p>A resposta chega ao chat com a fonte: o valor, o link oficial e a frase do trecho em que o valor aparece, para quem perguntou poder conferir.</p><p><b>Registro:</b> gravada no banco do registro (SQLite), na tabela de consultas, como entregue: a resposta, o trecho citado, as chamadas ao modelo e o tempo de cada etapa.</p><p class="nada">Hoje as liberadas e as retidas ficam na mesma tabela, separadas pela coluna <span class="dado">entregou</span>; a separação em duas tabelas está planejada.</p>',
      para: 'É o caminho de sucesso: quem pergunta pode conferir na fonte.', codigo: 'lastrea/api/formatting.py e lastrea/lineage/registry.py' },
    retida: { faz: `<p>O chat recebe "Não encontrei", com o porquê em português simples e onde conferir na fonte, <b>sem</b> a resposta barrada, que poderia ser tomada como resposta.</p><p><b>Registro:</b> gravada no banco do registro (SQLite), na tabela de consultas, como não entregue: o motivo e a resposta barrada, que só este painel mostra.</p><p class="nada">Hoje as liberadas e as retidas ficam na mesma tabela, separadas pela coluna <span class="dado">entregou</span>; a separação em duas tabelas está planejada.</p>`,
      para: 'Para corrigir depois: o motivo e a resposta barrada mostram o que faltou na base ou no modelo.', codigo: 'lastrea/api/formatting.py e lastrea/lineage/registry.py', ir: ['consultas', 'ver as retidas em Dados › Consultas'] },
  };
  return X[no];
}
// A consistência nas consultas do registro, de um jeito que se lê: "k de 5 repetiram a resposta" em vez de s
function fcTabelaS() {
  const linhas = (METRICAS && METRICAS.consistencia) || [];
  if (!linhas.length) return '<p class="nada">Nenhuma consulta chegou à consistência ainda.</p>';
  const { m } = fcPar(), precisa = fcPrecisa();
  return `<table class="tabela-s"><thead><tr><th>repetiram a resposta</th><th class="n">liberadas</th><th class="n">retidas</th></tr></thead><tbody>${linhas.slice().sort((a, b) => b.s - a.s).map(l => {
    const k = Math.round(l.s * m);
    return `<tr${k >= precisa ? '' : ' class="abaixo"'}><td>${k} de ${m}${k >= precisa ? '' : ' <span class="nada">(abaixo do mínimo)</span>'}</td><td class="n">${num(l.entregues)}</td><td class="n">${num(l.barradas)}</td></tr>`;
  }).join('')}</tbody></table>`;
}
// Nesta consulta: o que aconteceu com a consulta acompanhada naquela etapa (do detalhe do registro)
function fcNesta(no) {
  const { d, P, est } = fcConsulta, g = d.gulosa || {}, ctrl = d.controles || {}, { m } = fcPar();
  if (est[no] === 'pulada' && no !== 'liberada' && no !== 'retida') return `<p class="nada">${fcUsa(fcCaminho(d.variante)).has(no) ? 'A consulta parou antes desta etapa.' : 'A variante desta consulta não usa esta etapa.'}</p>`;
  switch (no) {
    case 'pergunta': return `<p>${d.usuario ? `<b>${esc(d.usuario)}</b>` : 'Sem e-mail (veio direto pela API)'}, em ${esc(quando(d.em))}, na variante <b>${esc(curtoVariante(d.variante))}</b>:</p><div class="formula" style="white-space:pre-wrap">${esc(d.pergunta)}</div>`;
    case 'recepcao': return `<p>${esc(variante(d.variante).nome)}.</p>`;
    case 'fila': return `<p>Do pedido à resposta: ${esc(segundos(d.segundos))}, com ${d.chamadas} ${d.chamadas === 1 ? 'chamada' : 'chamadas'} ao modelo.</p>`;
    case 'recuperacao': return P.busca.det();
    case 'base': return `<p>Os trechos lidos vieram de: ${esc([...new Set(d.contexto.map(t => t.nome_fonte))].join('; ') || '—')}.</p>`;
    case 'contextualizacao': return `<p>${d.contexto.length} trechos, T1 a T${d.contexto.length}: exatamente o que o modelo leu.</p>${P.contexto.det()}`;
    case 'geracao': return g.status === 'RESPONDE'
      ? `<p>Resposta: <b>${esc(g.resposta)}</b>, citando <b>${esc(g.citacao || '(nada)')}</b>.</p>${d.citado ? trechoConsulta(d.citado, { citado: true, frase: d.citado.frase }) : ''}`
      : `<p>${d.motivo === 'falha_tecnica' ? 'A saída do modelo veio cortada ou fora do formato.' : 'O modelo disse que a resposta não consta nos trechos.'} A consulta foi para Retida.</p>`;
    case 'validacoes': {
      const val = ctrl.validacao, pap = ctrl.papel;
      if (!val && !pap) return '<p class="nada">O registro desta consulta não traz as validações.</p>';
      const regra = val && !val.aprovou ? ({ formato: 'V1', citacao_inexistente: 'V2', sem_ancoragem: 'V3', nao_conferida: 'V3' })[val.motivo] || val.motivo : '';
      return `${val ? `<p>${val.aprovou ? 'Passou em V1, V2 e V3.' : `Barrada na ${esc(regra)}.`} ${esc(maiuscula(val.explicacao || ''))}${val.explicacao ? '.' : ''}</p>` : ''}${pap ? `<p>Papel do valor: ${pap.aprovou ? 'passou' : 'barrou'}. ${esc(maiuscula(pap.explicacao || ''))}</p>` : ''}`;
    }
    case 'consistencia': {
      const cs = ctrl.consistencia;
      if (!cs) return '<p class="nada">O registro desta consulta não traz a consistência.</p>';
      return `<p><b>${cs.iguais} de ${cs.m || m}</b> amostras repetiram a resposta; o mínimo é ${fcPrecisa()}. ${cs.aprovou ? 'Passou.' : 'Barrada.'}</p>`;
    }
    case 'destino': case 'liberada': case 'retida':
      return d.entregou
        ? `<p><b>Liberada.</b> O usuário recebeu <b>${esc(d.resposta || '')}</b>, com a fonte.</p><p class="nada">Gravada no registro, linha ${d.id}.</p>`
        : `<p><b>Retida:</b> ${esc(nomeMotivo(d.motivo))}.</p>${d.barrado ? `<p>Resposta barrada (o usuário não a viu): <b>${esc(d.barrado)}</b>.</p>` : ''}${d.explicacao ? `<p>${esc(maiuscula(d.explicacao))}.</p>` : ''}${d.diagnostico ? `<p class="sugestao"><b>Diagnóstico:</b> causa provável: ${esc(d.diagnostico.causa)}. Sugestão: ${esc(d.diagnostico.sugestao)}.</p>` : ''}<p class="nada">Gravada no registro, linha ${d.id}.</p>`;
    default: return '';
  }
}
function fcNumeros(no, cam, c) {         // os números da variante naquela etapa, em uma tabela curta
  if (!c || fcConsulta) return '';
  const linhas = {
    geracao: [['respondeu', c.respondeu], ['sem base (não consta)', c.absteve], ['falha técnica', c.falha]],
    validacoes: [['conferidas', c.validacao], ['barradas na V1', c.barrou_V1], ['barradas na V2', c.barrou_V2], ['barradas na V3', c.barrou_V3], ...(cam.controles.includes('papel') ? [['barradas no papel do valor', c.barrou_papel]] : [])],
    consistencia: [['conferidas', c.amostras], ['barradas', c.barrou_consistencia]],
    destino: [['liberadas', c.entregues], ['retidas', c.perguntas - c.entregues]],
    liberada: [['liberadas', c.entregues]], retida: [['sem base', c.absteve], ['falha técnica', c.falha], ['barradas nas validações', c.barrou_V1 + c.barrou_V2 + c.barrou_V3 + c.barrou_papel], ['barradas na consistência', c.barrou_consistencia]],
  }[no];
  return linhas ? `<table class="fc-numeros"><tbody>${linhas.map(([r, n]) => `<tr><td>${esc(r)}</td><td class="n">${num(n)}</td></tr>`).join('')}</tbody></table>` : '';
}
function fcMostrarLado() {
  const lado = $('#fc-lado'), cam = fcCaminho(fcConsulta ? fcConsulta.d.variante : fcVariante), c = fcContas(cam), usa = fcUsa(cam);
  const [n, titulo] = fcNos()[fcNo], x = fcExplica(fcNo, cam, c);
  const nome = cam.id === 'todas' ? 'todas as variantes' : cam.nome;
  lado.innerHTML = `<h3>${n ? `${n}. ` : ''}${esc(titulo)}</h3>
    ${!usa.has(fcNo) ? `<p class="aviso-modo">${esc(nome)} não usa esta etapa.</p>` : ''}
    ${fcConsulta ? `<div class="nesta"><h4>Nesta consulta (#${fcConsulta.d.id})</h4>${fcNesta(fcNo)}</div>` : ''}
    ${x.faz}<p class="para">${esc(x.para)}</p>
    ${usa.has(fcNo) ? fcNumeros(fcNo, cam, c) : ''}
    ${x.ir ? `<p><button type="button" class="link" data-ir="${x.ir[0]}">${esc(x.ir[1])}</button></p>` : ''}
    <details class="tecnico"><summary>Detalhes técnicos</summary><p>No código: <code>${esc(x.codigo)}</code></p></details>`;
  // no computador, ao lado (e acompanha a rolagem); no celular, logo abaixo da etapa clicada
  const botao = $(`#fc-etapas [data-ver="${fcNo}"]`);
  if (fcEstreito.matches && botao) botao.insertAdjacentElement('afterend', lado);
  else $('.fc-corpo').appendChild(lado);
}
fcEstreito.addEventListener('change', () => fcMostrarLado());
function fcPreencher() {                 // o seletor das consultas e os exemplos (um de cada destino que existir)
  if (!$('#fc-consulta')) return;
  const sel = $('#fc-consulta'), atual = fcConsulta ? String(fcConsulta.d.id) : '';
  const lista = CONSULTAS.slice(0, 100), extra = fcConsulta && !lista.some(q => String(q.id) === atual) ? [fcConsulta.d] : [];
  sel.innerHTML = `<option value="">— nenhuma: o caminho da variante —</option>` + [...extra, ...lista].map(q =>
    `<option value="${q.id}">#${q.id} · ${esc(quando(q.em))} · ${esc(curtoVariante(q.variante))} · ${q.entregou ? 'liberada' : 'retida'} · ${esc(trunc(q.pergunta, 70))}</option>`).join('');
  sel.value = atual;
  const tipos = [['liberada', q => q.entregou], ['sem base', q => q.motivo === 'nao_consta'], ['barrada nas validações', q => /^(validacao|papel)/.test(q.motivo || '')],
    ['barrada na consistência', q => /^consistencia/.test(q.motivo || '')], ['falha técnica', q => q.motivo === 'falha_tecnica']];
  const ex = tipos.map(([r, f]) => [r, CONSULTAS.find(f)]).filter(([, q]) => q);
  $('#fc-exemplos').innerHTML = ex.length ? `<span>exemplos</span>${ex.map(([r, q]) => `<button type="button" class="alternar" data-exemplo="${q.id}" title="#${q.id}: ${esc(trunc(q.pergunta, 90))}">${esc(r)}</button>`).join('')}` : '';
}
async function fcAcompanhar(id) {
  try {
    const d = await pedir(`/admin/consultas/${encodeURIComponent(id)}`);
    fcConsulta = { d, P: blocosDaConsulta(d), est: fcPercurso(d) };
    // abre na etapa em que a consulta saiu do caminho (ou no destino, se foi liberada)
    fcNo = Object.keys(fcConsulta.est).find(no => fcConsulta.est[no] === 'parou') || 'liberada';
    fcPreencher(); desenharFluxoConsulta(); fcCarregarProv();
  } catch (e) { if (!(e instanceof NaoAutorizado)) aviso(e.message); }
}
function fcParar() { fcConsulta = null; fcPreencher(); desenharFluxoConsulta(); fcCarregarProv(); }

// O PROV da consulta acompanhada (22/11, decisões do Daniel; lastrea/lineage/prov.py), contado como uma história para
// quem não é da área: a entidade é uma coisa (oval), a atividade é uma ação (retângulo) e o agente é quem responde por
// ela (pentágono), como no W3C. Um passo por atividade (quem fez, o que usou e o que gerou) e a cadeia da resposta até
// a fonte; os nomes em inglês do padrão ficam num bloco fechado, no fim.
let fcProv = null;                         // { id, g } ou { id, erro }
async function fcCarregarProv() {
  const id = fcConsulta ? fcConsulta.d.id : null;
  if (id != null && (!fcProv || fcProv.id !== id)) {
    try { fcProv = { id, g: await pedir(`/admin/consultas/${encodeURIComponent(id)}/prov`) }; }
    catch (e) { if (e instanceof NaoAutorizado) return; fcProv = { id, erro: e.message }; }
  }
  desenharProv();
}
function desenharProv() {
  const caixa = $('#fc-prov');
  if (!fcConsulta || !fcProv || fcProv.id !== fcConsulta.d.id) { caixa.hidden = true; caixa.innerHTML = ''; return; }
  caixa.hidden = false;
  const titulo = '<h3>A proveniência: a história desta resposta</h3>';
  if (fcProv.erro) { caixa.innerHTML = `${titulo}<p class="erro">${esc(fcProv.erro)}</p>`; return; }
  const g = fcProv.g, nome = {};
  g.entidades.forEach(x => { nome[x.id] = ['entidade', x]; });
  g.atividades.forEach(x => { nome[x.id] = ['atividade', x]; });
  g.agentes.forEach(x => { nome[x.id] = ['agente', x]; });
  const chip = id => { const [tipo, x] = nome[id]; return `<span class="prov-${tipo}" title="${esc(x.detalhe || '')}">${esc(x.rotulo)}</span>`; };
  const lista = ids => ids.map(chip).join(ids.length > 2 ? ' ' : ' e ');
  const rel = (tipo, de, para) => g.relacoes.filter(r => r.tipo === tipo && (de == null || r.de === de) && (para == null || r.para === para));
  const passos = g.atividades.map(a => {
    const por = rel('wasAssociatedWith', a.id).map(r => r.para), usou = rel('used', a.id).map(r => r.para);
    const gerou = rel('wasGeneratedBy', null, a.id).map(r => r.de);
    const quando = a.quando ? `, ${esc(diaHora(a.quando))}` : '';
    return `<li class="prov-passo">${chip(a.id)} <span class="prov-frase">feita por ${lista(por)}${usou.length ? `; usou ${lista(usou)}` : ''}${gerou.length ? `; gerou ${lista(gerou)}` : ''}.</span>
      <span class="prov-nota">${esc(a.detalhe || '')}${quando}</span></li>`;
  }).join('');
  // a cadeia: da resposta, de "veio de" em "veio de", até a fonte (seguindo o trecho citado)
  const cadeia = ['resposta'];
  for (let atual = 'resposta'; ;) {
    const prox = rel('wasDerivedFrom', atual).map(r => r.para).find(x => !cadeia.includes(x) && x !== 'contexto');
    if (!prox) break;
    cadeia.push(prox);
    atual = prox;
  }
  const textoCadeia = cadeia.length > 1
    ? `<p class="prov-cadeia">${cadeia.map(chip).join(' <span class="prov-rel">veio de</span> ')}</p>`
    : `<p class="prov-cadeia">${chip('resposta')} <span class="prov-rel">não foi entregue: não há cadeia até uma fonte.</span></p>`;
  // os trechos que o modelo leu, cada um com o documento de onde veio
  const trechos = rel('wasDerivedFrom', 'contexto').map(r => r.para);
  const textoTrechos = trechos.length ? `<h4>Os trechos que o modelo leu</h4><ul class="prov-trechos">${trechos.map(tr =>
    `<li>${chip(tr)} <span class="prov-rel">veio de</span> ${lista(rel('wasDerivedFrom', tr).map(r => r.para))}</li>`).join('')}</ul>` : '';
  const quem = rel('wasAttributedTo', 'pergunta').map(r => r.para);
  caixa.innerHTML = `${titulo}
    <p class="prov-legenda">Três tipos de peça, como no padrão de proveniência do W3C: <span class="prov-entidade">Entidade</span> uma coisa
      <span class="prov-atividade">Atividade</span> uma ação <span class="prov-agente">Agente</span> quem responde por ela.
      </p><p class="prov-pergunta">${chip('pergunta')}: «${esc(nome.pergunta[1].detalhe)}», de ${lista(quem)}.</p>
    <ol class="prov-passos">${passos}</ol>
    ${textoTrechos}<h4>A cadeia da resposta</h4>${textoCadeia}
    <details class="prov-w3c"><summary>Os nomes do padrão W3C</summary>
      <p>No modelo PROV, as ligações têm nomes em inglês: usou é <i>used</i>; gerou, <i>wasGeneratedBy</i>; veio de, <i>wasDerivedFrom</i>;
        feita por, <i>wasAssociatedWith</i>; é de, <i>wasAttributedTo</i>.</p></details>`;
}
$('#fc-consulta').addEventListener('change', e => { if (e.target.value) fcAcompanhar(e.target.value); else fcParar(); });
$('#fc-parar').addEventListener('click', fcParar);
$('#parte-fluxo-consulta').addEventListener('click', e => {
  const v = e.target.closest('[data-fcv]');
  if (v) { fcVariante = v.dataset.fcv; guardar('fc-variante', fcVariante); if (fcConsulta) { fcConsulta = null; fcPreencher(); } desenharFluxoConsulta(); return; }
  const no = e.target.closest('#fc-etapas [data-ver]');
  if (no) { fcNo = no.dataset.ver; desenharFluxoConsulta(); return; }
  const ex = e.target.closest('[data-exemplo]');
  if (ex) fcAcompanhar(ex.dataset.exemplo);
});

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
    <thead><tr><th class="n">#</th><th>quando</th><th>usuário</th><th>variante</th><th>pergunta</th><th>decisão</th><th>resposta</th><th>motivo</th><th class="n">s</th><th class="n">chamadas</th><th class="n">tempo</th></tr></thead><tbody>${qs.map(q =>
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
    METRICAS = await pedir(rotaMetricas());
    atualizarHoje();
    desenharVisao(); desenharConsultas(); fcPreencher();
    aviso(novas.length === 1 ? `Consulta nova: #${novas[0].id}, ${novas[0].entregou ? 'entregue' : 'não encontrei'} (${curtoVariante(novas[0].variante)}).` : `${novas.length} consultas novas.`);
    if (USUARIOS) carregarUsuarios();
  } catch (e) { /* a próxima volta tenta de novo */ }
}
setInterval(atualizarConsultas, 8000);
setInterval(() => { if (TOKEN && !document.hidden) atualizarComponentes(); }, 20000);
setInterval(() => { if (TOKEN && !document.hidden) { atualizarSaude(); atualizarHoje(); } }, 60000);   // o Início vira o dia sozinho

// ======================================================================================================
// Consultas › Linhagem dos dados (P2 do academic/docs/28, 13/11; desenho aprovado pelo Daniel): de onde vem cada trecho que a
// Lastrea pode citar. As camadas em fluxo, com a função de cada uma (os mesmos nomes de Dados › Camadas); ao clicar
// numa camada, os arquivos dela: o tamanho, o SHA-256, quem o gravou e de onde veio. Tudo sai do lineage.json
// (/admin/linhagem): nenhum número é inventado, e o que não existe nesta cópia aparece tracejado. O passo a passo de
// uma consulta não fica aqui: está no Fluxo da consulta, para onde a última caixa leva.
// ======================================================================================================
const linEstreito = matchMedia('(max-width: 900px)');       // no celular, os arquivos abrem logo abaixo da camada
let linCamada = 'landing';                                  // a camada aberta: começa pela primeira, a fonte
const tamanhoBytes = b => b >= 1048576 ? `${num(b / 1048576, 1)} MB` : `${num(Math.max(1, Math.round(b / 1024)))} KB`;
const contar = (n, um, varios) => `${num(n)} ${n === 1 ? um : varios}`;
// as camadas, na ordem do dado; `passo` é o que acontece na seta que chega a ela (o texto de quem lê, sem comandos)
const LIN_CAMADAS = [
  { id: 'landing', nome: 'Landing', funcao: 'Extração', titulo: 'os arquivos originais', arquivos: [],
    faz: 'Cada arquivo exatamente como a fonte o publicou. Se a fonte mudar, a versão usada continua aqui.' },
  { id: 'bronze', nome: 'Bronze', funcao: 'Conversão', titulo: 'o texto e a procedência', arquivos: ['bronze/manifesto.jsonl', 'bronze/paginas.jsonl'],
    passo: 'converte cada arquivo em texto, página por página', faz: 'O texto de cada página e o registro de onde cada arquivo veio.' },
  { id: 'silver', nome: 'Silver', funcao: 'Padronização', titulo: 'os trechos padronizados', arquivos: ['silver/unidades.jsonl'],
    passo: 'divide o texto em trechos, todos com os mesmos campos', faz: 'O texto dividido em trechos (um artigo, uma pergunta e a resposta, uma seção), todos com fonte, título, texto e vigência.' },
  { id: 'gold', nome: 'Gold', funcao: 'Consolidação', titulo: 'os trechos aprovados', arquivos: ['gold/unidades.jsonl'],
    passo: 'confere cada trecho: os aprovados seguem, os outros ficam retidos', faz: 'É o que a Lastrea pode citar: a busca só enxerga estes trechos.' },
  { id: 'quarentena', nome: 'Quarentena', funcao: 'Validação', titulo: 'os trechos retidos', arquivos: ['gold/quarentena.jsonl'],
    faz: 'O que não pode servir de resposta, cada trecho com o motivo.' },
  { id: 'serving', nome: 'Serving', funcao: 'Disponibilização', titulo: 'o índice de busca', arquivos: ['gold/embeddings.npy', 'gold/indice.json'],
    passo: 'indexa os trechos aprovados por palavras e por significado', faz: 'A busca por palavras (BM25) e por significado (um vetor de números para cada trecho).' },
  { id: 'consultas', nome: 'Consultas', funcao: 'Uso', arquivos: [], passo: 'cada resposta liberada cita um trecho da gold' },
];
// quem gravou cada arquivo, em palavras (a etapa da camada; os comandos ficam no código, não na tela)
const LIN_GRAVOU = {
  'bronze/manifesto.jsonl': 'Conversão: lê cada arquivo, calcula o SHA-256 e registra de onde ele veio',
  'bronze/paginas.jsonl': 'Conversão: extrai o texto de cada página',
  'silver/unidades.jsonl': 'Padronização: um leitor para cada formato divide o texto em trechos',
  'gold/unidades.jsonl': 'Consolidação: publica os trechos que passaram na validação',
  'gold/quarentena.jsonl': 'Validação: guarda cada trecho retido com o motivo',
  'gold/embeddings.npy': 'Disponibilização: o modelo de embeddings transforma cada trecho em um vetor (só no processador)',
  'gold/indice.json': 'Disponibilização: registra com que modelo e versão o índice foi feito',
};
function linArquivos(L) {                  // os arquivos de cada camada, com o tamanho e a contagem de cada um
  const ARQ = new Map(L.arquivos.map(a => [a.id, a])), PAR = L.parametros || {};
  const camadaDe = id => (LIN_CAMADAS.find(c => c.arquivos.includes(id)) || {}).nome || '';
  const nomeArq = id => id === 'landing' ? `os ${L.fontes.length} arquivos da Landing` : `${id.split('/').pop()} (${camadaDe(id)})`;
  const tamanho = a => ({
    'bronze/manifesto.jsonl': contar(a.linhas, 'registro, um por arquivo', 'registros, um por arquivo'),
    'bronze/paginas.jsonl': contar(a.linhas, 'página', 'páginas'),
    'gold/embeddings.npy': `${contar(a.linhas, 'vetor', 'vetores')} de ${num(PAR.dimensao)} números`,
    'gold/indice.json': 'a identidade do índice: o modelo, a versão e quantos trechos',
  })[a.id] || contar(a.linhas, 'trecho', 'trechos');
  const sha = (a, fora) => a.sha256
    ? `<span class="dado">${esc(a.sha256.slice(0, 16))}…</span> <button type="button" class="copiar" data-copiar="${esc(a.sha256)}">copiar</button>`
    : `<span class="fora">${esc(fora)}</span>`;
  const ficha = (nome, linhas) => `<div class="arquivo"><h4 class="dado">${esc(nome)}</h4><dl>${linhas.filter(Boolean).map(([dt, dd]) => `<dt>${dt}</dt><dd>${dd}</dd>`).join('')}</dl></div>`;
  const retidas = L.unidades.filter(u => u.camada === 'quarentena');
  const nomeFonte = id => (L.fontes.find(f => f.id === id) || {}).nome || id;
  const porCamada = {
    landing: L.fontes.map(f => ficha(f.arquivo, [
      ['tamanho', esc(`${tamanhoBytes(f.bytes)} · ${contar(f.paginas, 'página', 'páginas')}`)],
      ['SHA-256', `<span class="dado">${esc(f.sha256.slice(0, 16))}…</span> <button type="button" class="copiar" data-copiar="${esc(f.sha256)}">copiar</button> ${f.sha256_confere ? '<span class="sim">✓ confere com o original</span>' : '<span class="fora">não conferido</span>'}`],
      ['gravado por', esc(`Extração: salvo do site da fonte em ${diaHora(f.capturado_em)}`)],
      ['fonte', esc(f.nome)]])),
  };
  LIN_CAMADAS.filter(c => c.arquivos.length).forEach(c => {
    porCamada[c.id] = c.arquivos.filter(id => ARQ.has(id)).map(id => {
      const a = ARQ.get(id);
      const fora = id === 'bronze/paginas.jsonl' ? 'fica fora desta cópia dos dados' : 'sem SHA-256 registrado';
      const vem = L.ligacoes.filter(l => l.para === id && (l.de === 'landing' || camadaDe(l.de))).map(l => nomeArq(l.de));
      const motivos = id === 'gold/quarentena.jsonl' && retidas.length
        ? ['retidos', `<ul class="retidas">${retidas.map(u => `<li><b>${esc(nomeFonte(u.fonte))}, ${esc(u.titulo)}</b>: ${esc(RETIDA[u.motivo] || u.motivo)}</li>`).join('')}</ul>`] : null;
      return ficha(id.split('/').pop(), [['tamanho', esc(tamanho(a))], motivos, ['SHA-256', sha(a, fora)], ['gravado por', esc(LIN_GRAVOU[id] || '')],
        vem.length ? ['vem de', esc([...new Set(vem)].join(' e '))] : null]);
    }).join('');
  });
  const conta = {
    landing: contar(L.fontes.length, 'arquivo original', 'arquivos originais'),
    bronze: ARQ.has('bronze/paginas.jsonl') ? `${contar(ARQ.get('bronze/paginas.jsonl').linhas, 'página', 'páginas')} em texto` : '',
    silver: ARQ.has('silver/unidades.jsonl') ? contar(ARQ.get('silver/unidades.jsonl').linhas, 'trecho', 'trechos') : '',
    gold: ARQ.has('gold/unidades.jsonl') ? contar(ARQ.get('gold/unidades.jsonl').linhas, 'trecho aprovado', 'trechos aprovados') : '',
    quarentena: ARQ.has('gold/quarentena.jsonl') ? contar(ARQ.get('gold/quarentena.jsonl').linhas, 'trecho retido', 'trechos retidos') : '',
    serving: ARQ.has('gold/embeddings.npy') ? contar(ARQ.get('gold/embeddings.npy').linhas, 'trecho pesquisável', 'trechos pesquisáveis') : '',
    consultas: 'ver no Fluxo da consulta →',
  };
  return { porCamada, conta };
}
function desenharLinhagem() {
  const alvo = $('#lin-camadas');
  if (!alvo) return;
  $('#lin-corpo').appendChild($('#lin-lado'));         // a explicação sai da lista antes de ela ser refeita (senão some junto)
  if (!LIN) {
    $('#lin-retrato').textContent = '';
    alvo.innerHTML = `<li><p class="nada">${esc(erroLinhagem || 'A linhagem ainda está carregando...')}</p></li>`;
    $('#lin-lado').innerHTML = '';
    return;
  }
  const { conta } = linArquivos(LIN);
  $('#lin-retrato').textContent = `Retrato da base: ${diaHora(LIN.gerado_em)}`;
  const botao = c => `<button type="button" class="fc-no lin-no" data-camada="${c.id}"${c.id === 'consultas' ? ' data-ir="fluxo-consulta"'
    : ` aria-pressed="${c.id === linCamada}"`}><span class="lin-funcao">${esc(c.funcao)}</span><span class="fc-cab"><span class="fc-titulo">${esc(c.nome)}</span><span class="fc-conta">${esc(conta[c.id] || '')}</span></span></button>`;
  const passo = c => c.passo ? `<span class="lin-passo">${esc(c.passo)}</span>` : '';
  const de = id => LIN_CAMADAS.find(c => c.id === id);
  // a Silver se divide: a Gold segue o caminho, a Quarentena fica ao lado (os retidos)
  alvo.innerHTML = ['landing', 'bronze', 'silver'].map(id => `<li data-li="${id}">${passo(de(id))}${botao(de(id))}</li>`).join('')
    + `<li class="lin-divide" data-li="gold">${passo(de('gold'))}<div class="lin-par"><div>${botao(de('gold'))}</div><div class="lin-ramo">${botao(de('quarentena'))}</div></div></li>`
    + ['serving', 'consultas'].map(id => `<li data-li="${id}"${id === 'consultas' ? ' class="lin-uso"' : ''}>${passo(de(id))}${botao(de(id))}</li>`).join('');
  linMostrar();
}
function linMostrar() {                    // os arquivos da camada aberta: ao lado no computador, abaixo no celular
  if (!LIN) return;
  const c = LIN_CAMADAS.find(x => x.id === linCamada), lado = $('#lin-lado');
  lado.innerHTML = `<h3>${esc(c.nome)} · ${esc(c.titulo)}</h3><p class="faz">${esc(c.faz)}</p>${linArquivos(LIN).porCamada[c.id] || ''}`;
  const botao = $(`#lin-camadas [data-camada="${linCamada}"]`);
  if (linEstreito.matches && botao) botao.insertAdjacentElement('afterend', lado);
  else $('#lin-corpo').appendChild(lado);
}
linEstreito.addEventListener('change', () => linMostrar());
$('#parte-fluxo').addEventListener('click', e => {
  const b = e.target.closest('#lin-camadas [data-camada]');
  if (!b || b.dataset.camada === 'consultas') return;       // a última leva ao Fluxo da consulta (data-ir, no clique geral)
  linCamada = b.dataset.camada;
  document.querySelectorAll('#lin-camadas [aria-pressed]').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
  linMostrar();
});

// ======================================================================================================
// A base vista de perto: as fontes e os arquivos de cada camada. O lineage.json chega da API
// (/admin/linhagem); era o explorador de 16/10 (academic/history/explorador-html).
// ======================================================================================================
function montarExplorador(L) {
const PAR = L.parametros;
const COR_FONTE = { 'RFB-IRPF': 'var(--irpf)', 'FGC': 'var(--fgc)', 'TD': 'var(--td)', 'B3-TD': 'var(--b3)' };

// ======================================================================================================
// 2. Fontes e unidades
// ======================================================================================================
function desenharFontes() {
  // Por fonte (08/11): recolhida, cada fonte mostra o nome e as unidades (silver → gold, e as retidas); aberta, o
  // arquivo, a origem, o tamanho, a vigência, o extrator, o SHA-256 e o motivo de cada unidade retida.
  $('#cartoes-fontes').innerHTML = L.fontes.map(f => {
    const q = L.unidades.filter(u => u.fonte === f.id && u.camada === 'quarentena');
    return `<div class="fonte" data-fonte="${esc(f.id)}"><details><summary>
      <span class="nome-fonte"><span class="ponto" style="width:10px;height:10px;border-radius:50%;background:${COR_FONTE[f.id]};display:inline-block"></span>${esc(f.nome)}</span>
      <span class="fluxo"><span class="chip" style="border-color:var(--silver)">silver ${f.unidades.silver}</span>→<span class="chip" style="border-color:var(--gold)">gold ${f.unidades.gold}</span>${f.unidades.quarentena ? `<span class="chip" style="border-color:var(--atencao);color:var(--atencao)">${f.unidades.quarentena} em quarentena</span>` : ''}</span></summary>
      <dl><dt>arquivo</dt><dd class="dado">${esc(f.arquivo)}</dd>
        <dt>origem</dt><dd><a href="${esc(f.url)}" target="_blank" rel="noopener">${esc(f.url.replace(/^https?:\/\//, '').slice(0, 42))}…</a></dd>
        <dt>tamanho</dt><dd>${num(f.paginas)} ${f.paginas === 1 ? 'página' : 'páginas'} · ${num(f.bytes / 1024, 0)} KB</dd>
        <dt>capturado em</dt><dd>${esc(diaHora(f.capturado_em))}</dd>
        <dt>vigência</dt><dd>conferida no dia ${esc(diaAno(dataSo(f.vigencia_conferida_em)))}</dd>
        <dt>extrator</dt><dd class="dado">${esc(f.extrator)}${f.filtro ? `<br>filtro ${esc(f.filtro)}` : ''}</dd>
        <dt>SHA-256</dt><dd class="dado">${esc(f.sha256.slice(0, 16))}… ${f.sha256_confere ? '<span class="sim">✓ confere</span>' : ''}</dd>
        ${q.length ? `<dt>em quarentena</dt><dd>${q.map(u => `<b>${esc(u.titulo || u.id)}</b> (${esc(u.secao)}): ${esc(RETIDA[u.motivo] || u.motivo)}`).join('<br>')}</dd>` : ''}</dl>
    </details></div>`;
  }).join('');
  aplicarDominio();                                         // o filtro de domínio escolhido antes de a linhagem chegar
}
desenharFontes();

// os cliques do explorador (o painel chama esta função; ela diz se tratou o clique)
function clique() { return false; }
return { clique };
}

// ======================================================================================================
// Navegação entre as partes, teclado e cliques
// ======================================================================================================
// As abas e as sub-abas (doc 27, seção 6.4): do geral ao detalhe. Cada parte (#parte-*) é uma sub-aba; as abas com
// uma parte só (Visão geral, Ajuda) não mostram a barra das sub-abas.
const ABAS = {
  inicio: [['inicio', 'Início']],
  visao: [['visao', 'Visão geral']],
  // 22/11 (Daniel): Consultas virou sub-aba de Dados; as Camadas e os Portões foram para a Linhagem dos dados
  dados: [['fontes', 'Fontes e frescor'], ['consultas', 'Consultas'], ['sql', 'Console SQL']],
  operacao: [['servicos', 'Serviços'], ['fila', 'Fila e recursos'], ['config', 'Configuração']],
  governanca: [['usuarios', 'Usuários e acesso'], ['dados-pessoais', 'Dados pessoais'], ['auditoria', 'Auditoria']],
  ajuda: [['ajuda', 'Ajuda']],
};
const ABA_DA = {}, NOME_PARTE = {};          // de cada parte: a aba dela e o nome completo ("Dados › Fontes e frescor")
for (const [aba, subs] of Object.entries(ABAS)) {
  const nomeAba = $(`#abas [data-aba="${aba}"]`).title;
  subs.forEach(([p, nome]) => { ABA_DA[p] = aba; NOME_PARTE[p] = subs.length > 1 ? `${nomeAba} › ${nome}` : nome; });
}
// 21/11 (decisão do Daniel): o Fluxo da consulta e a Linhagem dos dados saíram do menu, porque o Fluxo 3D mostra o mesmo
// caminho. Viraram o detalhe das peças dele: o Fluxo 3D abre /admin#fluxo-consulta&... ou /admin#fluxo&..., e o botão
// "Voltar ao Fluxo" leva de volta ao mesmo lugar. A tabela das consultas e o fim da linhagem ainda abrem o detalhe daqui.
for (const [p, nome] of [['fluxo-consulta', 'Fluxo da consulta'], ['fluxo', 'Linhagem dos dados']]) {
  ABA_DA[p] = 'dados'; NOME_PARTE[p] = `Dados › ${nome}`;
}
const PARTES = Object.keys(ABA_DA);
const DA_LINHAGEM = new Set(['fontes']);   // as partes que só existem com o lineage.json
const DA_SAUDE = new Set(['fontes', 'fluxo', 'dados-pessoais', 'auditoria']);   // as que leem /admin/saude
const ultimaSub = lembrar('subabas', {});    // cada aba volta à última sub-aba aberta
let parte = null;
let veioDoFluxo = false;                     // o detalhe foi aberto por uma peça do Fluxo 3D (abrirEndereco)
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
  $('#voltar-fluxo').hidden = !(veioDoFluxo && ['fluxo-consulta', 'fluxo', 'fontes'].includes(nome));
  if (DA_LINHAGEM.has(nome) && !EXP) aviso(erroLinhagem || 'A linhagem ainda está carregando...');
  pintarNomes();
  if (nome === 'inicio') desenharInicio();
  if (nome === 'usuarios') carregarUsuarios();
  if (DA_SAUDE.has(nome)) atualizarSaude();
  if (nome === 'auditoria') carregarAuditoria();
  if (nome === 'sql') carregarTabelasSql();
  if (nome === 'config') carregarPapeis();
  if (['visao', 'fluxo', 'config', 'consultas', 'fila', 'fluxo-consulta'].includes(nome)) desenharVisao();   // os gráficos pegam a largura da caixa, que só existe visível
}
$('#abas').addEventListener('click', e => {
  const b = e.target.closest('button[data-aba]');
  if (!b) return;
  veioDoFluxo = false;                       // escolheu pelo menu: o detalhe do Fluxo acabou
  const u = ultimaSub[b.dataset.aba];                            // a última sub-aba do menu (não um detalhe do Fluxo)
  irParte(ABAS[b.dataset.aba].some(([p]) => p === u) ? u : ABAS[b.dataset.aba][0][0]);
});
$('#subabas').addEventListener('click', e => { const b = e.target.closest('button[data-parte]'); if (b) irParte(b.dataset.parte); });
// Os nomes das abas (doc 27, seção 6.2): no Início, sempre à vista; nas outras partes, só os ícones (o nome fica no
// aria-label e no title), e o botão ao lado os mostra. A escolha fica guardada (chave nova: a de 07/11 nascia "mostrar").
let comNomes = lembrar('abas-com-nomes', false) === true;
// 13/11 (P3): as seções que recolhem (o Início e as Fontes). O título fica preso abaixo do topo (CSS); a escolha de
// cada uma fica guardada no navegador, como a das camadas
const SECOES_FECHADAS = new Set((() => { const x = lembrar('secoes-fechadas', []); return Array.isArray(x) ? x : []; })());
document.querySelectorAll('details.secao[id]').forEach(d => {
  if (SECOES_FECHADAS.has(d.id)) d.open = false;
  d.addEventListener('toggle', () => { if (d.open) SECOES_FECHADAS.delete(d.id); else SECOES_FECHADAS.add(d.id); guardar('secoes-fechadas', [...SECOES_FECHADAS]); });
});
function medirAlto() { document.documentElement.style.setProperty('--alto', `${$('.alto').offsetHeight}px`); }
function pintarNomes() {
  const noInicio = parte === 'inicio';
  $('#abas').classList.toggle('recolhidas', !(noInicio || comNomes));
  $('#nomes-abas').hidden = $('#abas .divisor').hidden = noInicio;
  $('#nomes-abas').setAttribute('aria-pressed', String(comNomes));
  medirAlto();
}
$('#nomes-abas').addEventListener('click', () => { comNomes = !comNomes; guardar('abas-com-nomes', comNomes); pintarNomes(); });
let redimensionar = null;
window.addEventListener('resize', () => { clearTimeout(redimensionar); redimensionar = setTimeout(() => { medirAlto(); if (parte === 'visao') desenharVisao(); }, 200); });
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
  if ((e.key === 'Enter' || e.key === ' ') && e.target.matches('tr.linha-c')) { e.preventDefault(); e.target.dispatchEvent(new MouseEvent('click', { bubbles: true })); return; }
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
  const dm = e.target.closest('[data-filtro-dominio]');
  if (dm) { filtroDominio = dm.dataset.filtroDominio; guardar('filtro-dominio', filtroDominio); desenharFiltrosDominio(); return; }
  const fc = e.target.closest('[data-fc]');
  if (fc) { filtroC[fc.dataset.fc] = fc.dataset.v; guardar('filtro-consultas', filtroC); desenharConsultas(); return; }
  const q = e.target.closest('[data-consulta]');
  if (q) { irParte('fluxo-consulta'); fcAcompanhar(q.dataset.consulta); window.scrollTo({ top: 0 }); return; }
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
  if (EXP && EXP.clique(e)) return;
});

// ======================================================================================================
// O começo: a entrada (ou o link de uso único que o passo 3 cria e o passo 5 abre) e a primeira carga
// ======================================================================================================
// ======================================================================================================
// Operação › Configuração › Os modelos de cada papel (22/11, decisão do Daniel; serving/models/roles.py)
// ======================================================================================================
const PAPEIS = [['responder', 'Responde as consultas', 'o chat; o experimento avaliou o qwen2.5:3b'],
  ['gerar', 'Gera as perguntas de um estudo', 'o estudo 3: de outra família, que nunca respondeu'],
  ['conferir', 'Confere a resposta certa de cada pergunta, às cegas', 'o estudo 3 e as 106 do estudo 1: de uma terceira família']];
async function carregarPapeis(msg = '') {
  const caixa = $('#papeis');
  let s;
  try { s = await pedir('/admin/modelos'); } catch (e) { if (!(e instanceof NaoAutorizado)) caixa.replaceChildren(elemento('p', e.message, 'erro')); return; }
  const leitor = ESTADO?.quem?.papel === 'leitor';
  const opcoes = [...new Set([...s.instalados, ...s.conhecidos])];
  const tabela = elemento('table');
  for (const [papel, nome, nota] of PAPEIS) {
    const tr = elemento('tr');
    const rotulo = elemento('td');
    const id = `papel-${papel}`;
    const label = elemento('label', nome);
    label.htmlFor = id;
    rotulo.append(label, elemento('br'), elemento('span', nota, 'nada'));
    const sel = elemento('select');
    sel.id = id;
    sel.dataset.papel = papel;
    sel.disabled = leitor;
    for (const m of opcoes) {
      const o = elemento('option', s.instalados.length && !s.instalados.includes(m) ? `${m} (não instalado)` : m);
      o.value = m;
      o.selected = m === s.papeis[papel];
      sel.append(o);
    }
    const td = elemento('td');
    td.append(sel);
    tr.append(rotulo, td);
    tabela.append(tr);
  }
  const avisos = [];
  if (s.fora_do_experimento) avisos.push(elemento('p', `Quem responde é o ${s.papeis.responder}, e não o ${s.do_experimento} do experimento: as consultas de agora ficam fora do experimento.`, 'aviso-papel'));
  if (!s.instalados.length) avisos.push(elemento('p', 'O Ollama não respondeu: a lista mostra os quatro modelos conhecidos.', 'nada'));
  caixa.replaceChildren(tabela, ...avisos, elemento('p', msg, 'nada'));
}
$('#papeis').addEventListener('change', async e => {
  const sel = e.target.closest('select[data-papel]');
  if (!sel) return;
  try {
    await pedir('/admin/modelos', { metodo: 'POST', corpo: { papel: sel.dataset.papel, modelo: sel.value } });
    await carregarPapeis(`Gravado: ${sel.value} agora ${PAPEIS.find(p => p[0] === sel.dataset.papel)[1].toLowerCase()}.`);
  } catch (err) { if (!(err instanceof NaoAutorizado)) { aviso(err.message); carregarPapeis(); } }
});

// ======================================================================================================
// Dados › Console SQL (22/11, pedido do Daniel): as tabelas Delta do lakehouse, consultadas pelo DuckDB. A API só
// aceita consultas (layers/lakehouse/console.py); aqui, a lista das tabelas, o editor e o resultado, tudo por
// textContent (os textos das tabelas vêm do gabarito e das fontes).
// ======================================================================================================
const SQL_EXEMPLOS = [
  ['as métricas', "SELECT configuracao, risco, revocacao FROM gold_metricas WHERE conjunto = 'teste'"],
  ['as decisões', 'SELECT * FROM lab_decisoes LIMIT 20'],
  ['uma tabela', 'DESCRIBE gold_unidades'],
  ['o resumo', 'SUMMARIZE lab_perguntas'],
];
let SQL_RESULTADO = null;
function elemento(tag, texto, classe) {
  const e = document.createElement(tag);
  if (texto != null) e.textContent = texto;
  if (classe) e.className = classe;
  return e;
}
async function carregarTabelasSql() {
  const lista = $('#sql-lista');
  if (!$('#sql-exemplos').childElementCount) {
    for (const [nome, sql] of SQL_EXEMPLOS) {
      const b = elemento('button', nome, 'link');
      b.type = 'button';
      b.addEventListener('click', () => { $('#sql-consulta').value = sql; rodarSql(); });
      $('#sql-exemplos').append(b);
    }
  }
  $('#sql-exportar').hidden = ESTADO?.quem?.papel === 'leitor';
  try {
    const { tabelas } = await pedir('/admin/sql/tabelas');
    if (!tabelas.length) {
      lista.replaceChildren(elemento('p', 'Ainda não há tabelas: use "Exportar as tabelas".', 'nada'));
      return;
    }
    lista.replaceChildren(...tabelas.map(t => {
      const d = elemento('details', null, 'sql-tabela');
      d.dataset.tabela = t.nome;
      const s = elemento('summary');
      const nome = elemento('button', t.nome, 'link dado');
      nome.type = 'button';
      nome.title = `Consultar ${t.nome}`;
      nome.addEventListener('click', ev => { ev.preventDefault(); $('#sql-consulta').value = `SELECT * FROM ${t.nome} LIMIT 50`; rodarSql(); });
      s.append(nome, elemento('span', ` ${num(t.linhas)} linhas · versão ${t.versao}${t.pasta === 'history' ? ' · histórico' : ''}`, 'nada'));
      const ul = elemento('ul', null, 'sql-colunas');
      for (const c of t.colunas) { const li = elemento('li'); li.append(elemento('span', c.nome, 'dado'), elemento('span', ` ${c.tipo}`, 'nada')); ul.append(li); }
      d.append(s, ul);
      return d;
    }));
  } catch (e) { if (!(e instanceof NaoAutorizado)) lista.replaceChildren(elemento('p', e.message, 'erro')); }
}
async function rodarSql() {
  const versao = $('#sql-versao').value.trim();
  $('#sql-erro').textContent = '';
  $('#sql-info').textContent = 'Rodando…';
  $('#sql-rodar').disabled = true;
  try {
    const r = await pedir('/admin/sql', { metodo: 'POST', corpo: { consulta: $('#sql-consulta').value, versao: versao === '' ? null : Number(versao) } });
    SQL_RESULTADO = r;
    const t = $('#sql-resultado');
    const cab = elemento('tr');
    for (const c of r.colunas) cab.append(elemento('th', c));
    t.replaceChildren(cab, ...r.linhas.map(l => {
      const tr = elemento('tr');
      for (const v of l) {
        const td = elemento('td', v === null ? 'NULL' : typeof v === 'object' ? JSON.stringify(v) : String(v), v === null ? 'nada' : typeof v === 'number' ? 'num' : '');
        if (td.textContent.length > 28) td.title = td.textContent;     // a célula numa linha só; o texto inteiro na dica
        tr.append(td);
      }
      return tr;
    }));
    $('#sql-info').textContent = `${num(r.linhas.length)} ${r.linhas.length === 1 ? 'linha' : 'linhas'}${r.truncado ? ' (havia mais: mostro as 500 primeiras)' : ''} em ${num(r.ms)} ms${r.versao != null ? `, na versão ${r.versao}` : ''}.`;
    $('#sql-baixar').hidden = !r.colunas.length;
  } catch (e) {
    if (e instanceof NaoAutorizado) return;
    $('#sql-info').textContent = '';
    $('#sql-erro').textContent = e.message;
  } finally { $('#sql-rodar').disabled = false; }
}
async function baixarSql(formato) {
  if (!SQL_RESULTADO) return;
  const r = await fetch('/admin/analytics/exportar', { method: 'POST', cache: 'no-store',
    headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + TOKEN },
    body: JSON.stringify({ formato, titulo: 'Resultado do console SQL', colunas: SQL_RESULTADO.colunas,
      linhas: SQL_RESULTADO.linhas.map(l => l.map(v => (v !== null && typeof v === 'object' ? JSON.stringify(v) : v))) }) });
  if (!r.ok) { $('#sql-erro').textContent = (await r.json().catch(() => ({}))).erro || `A API respondeu ${r.status}.`; return; }
  const url = URL.createObjectURL(await r.blob());
  const a = Object.assign(document.createElement('a'), { href: url, download: /filename="([^"]+)"/.exec(r.headers.get('Content-Disposition') || '')?.[1] || `resultado.${formato}` });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
$('#sql-rodar').addEventListener('click', rodarSql);
$('#sql-consulta').addEventListener('keydown', e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); rodarSql(); } });
$('#sql-baixar').addEventListener('click', e => { const b = e.target.closest('[data-sql-baixar]'); if (b) baixarSql(b.dataset.sqlBaixar); });
$('#sql-exportar').addEventListener('click', async () => {
  $('#sql-exportar').disabled = true;
  $('#sql-info').textContent = 'Exportando as tabelas (uma versão nova de cada)…';
  try {
    const r = await pedir('/admin/sql/exportar', { metodo: 'POST' });
    $('#sql-info').textContent = `Exportadas ${num(Object.keys(r.tabelas).length)} tabelas.`;
    await carregarTabelasSql();
  } catch (e) { if (!(e instanceof NaoAutorizado)) $('#sql-erro').textContent = e.message; } finally { $('#sql-exportar').disabled = false; }
});

async function carregarLinhagem() {
  try {
    const L = await pedir('/admin/linhagem');
    LIN = L;
    EXP = montarExplorador(L);
    desenharVisao();
    erroLinhagem = '';
    desenharLinhagem();
  } catch (e) {
    if (e instanceof NaoAutorizado) return;
    erroLinhagem = `A linhagem não carregou: ${e.message}`;
    desenharLinhagem();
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
  // o link público (lastrea/operations/sharing): só leitura, sem e-mails; os botões que mudam algo somem (a API os recusa)
  const soLeitura = ESTADO.quem.papel === 'leitor';
  document.body.classList.toggle('so-leitura', soLeitura);
  $('#aviso-leitura').hidden = !soLeitura;
  $('#conta-papel').textContent = soLeitura ? 'só leitura (link público)' : 'administrador';
  [METRICAS, CONSULTAS, HOJE] = await Promise.all([pedir(rotaMetricas()), pedir('/admin/consultas?n=200').then(r => r.consultas),
    pedir('/admin/metricas?desde=' + encodeURIComponent(inicioDoDia()))]);
  ULTIMA = Math.max(0, ...CONSULTAS.map(q => q.id));
  desenharVisao(); desenharConsultas(); fcPreencher(); desenharLinhagem();
  marcarAtualizado(); atualizarComponentes(); atualizarSaude();
  await abrirEndereco();                                              // sem endereço, o Início (doc 27, seção 6.2)
  carregarLinhagem();
}
// O endereço "#parte&chave=valor..." (21/11): o Fluxo 3D abre o detalhe de uma peça com
//   #fluxo-consulta&no=<etapa>&variante=<id>[&consulta=<nº>]&de=fluxo   ou   #fluxo&camada=<id>&de=fluxo
// e guarda, na aba, o endereço dele para o botão "Voltar ao Fluxo" (sessionStorage 'lastrea-fluxo').
async function abrirEndereco() {
  const [h, ...resto] = (location.hash || '').slice(1).split('&');
  const q = Object.fromEntries(resto.map(x => x.split('=').map(decodeURIComponent)));
  let volta = null;
  try { volta = sessionStorage.getItem('lastrea-fluxo'); } catch (e) { /* sem armazenamento: sem o botão */ }
  veioDoFluxo = q.de === 'fluxo' && !!volta && volta.startsWith('/admin/fluxo');
  if (veioDoFluxo) $('#voltar-fluxo').setAttribute('href', volta);
  if (q.camada && LIN_CAMADAS.some(c => c.id === q.camada)) { linCamada = q.camada; desenharLinhagem(); }
  if (h === 'fluxo-consulta') {
    if (q.variante && fcCaminhos().some(v => v.id === q.variante)) fcVariante = q.variante;
    if (q.consulta) await fcAcompanhar(q.consulta);
    else if (fcConsulta) { fcConsulta = null; fcPreencher(); }
    if (q.no) fcNo = q.no;
  }
  irParte(PARTES.includes(h) ? h : 'inicio', { hash: !!resto.length });
  if (h === 'fluxo-consulta') desenharFluxoConsulta();
}
window.addEventListener('hashchange', () => { if (TOKEN) abrirEndereco(); });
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
