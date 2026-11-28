// A tela da Linhagem da Lastrea (o Fluxo 3D até 22/11; academic/docs/31 e 33): os seletores, os dois atos, as duas
// visões (a geral e o Analytics), as teclas, os controles da cena e a Observabilidade ao lado. Os dados vêm da API com a sessão do painel; todo texto entra por textContent.
import { codigoDoExperimento, deExperimento, deRegistro, ICONE, nomeMotivo, nosDaVisaoGeral, nosEmEspera, num, pecasDaCena,
  SEM_LASTRO, situacaoDaPlataforma } from './flow_3d_data.js';
import { criarCena } from './flow_3d_scene.js';
import { amostrasDoExperimento, desenharMedidas } from './flow_3d_measures.js';
import { desenharCartao } from './flow_3d_card.js';
import { detalhesDaBase } from './flow_3d_base.js';

const $ = s => document.querySelector(s);
let TOKEN = null;
try { TOKEN = sessionStorage.getItem('lastrea-sessao'); } catch (e) { /* sem armazenamento: sem sessão */ }
const D = { estado: null, linhagem: null, ato: 'experimento', consulta: null, cena: null, cartao: null, pecas: [], amostras: {}, esperando: {},
  tempo: null, analitico: null,                                   // o Analytics: o tempo do experimento; as chamadas ao vivo
  saude: null, pedindoSaude: null,                                // os portões, no cartão da base (23/11)
  maisNova: 0, chat: false, relogio: null, atualizando: false };   // o ato ao vivo: a consulta mais nova e o chat
const A_CADA = 3000;                                               // de quanto em quanto o ato ao vivo pergunta à API (ms)
const FAIXA = {
  experimento: 'Dados do experimento · respostas gravadas em 15/10/2026, mostradas na hora',
  reserva: 'Ao vivo, mas o modelo não respondeu: esta resposta veio da gravação do experimento',
  demonstracao: 'Ao vivo, mas no modo demonstração: as respostas do registro vieram da gravação do experimento, e não do modelo agora',
  degradada: 'Respondida só com a validação: a fila estava longa',
};
// 22/11 (Daniel): as visões "Da resposta à fonte" e "Como o modelo responde" saíram (repetiam a visão geral)
const VISAO_PENDENTE = {
  medidas: 'O Analytics: os números de cada pergunta e de cada chamada (as amostras, o tempo, a CPU e a memória) e os com '
    + 'que o experimento julgou a Lastrea (a predição seletiva, as cinco configurações, as três buscas), com as equações e '
    + 'os algoritmos. Passe o mouse num ponto ou num quadrado para ver o número; cada gráfico se baixa em CSV, XLSX ou PDF.' };

class SemSessao extends Error {}
async function pedir(url, { aceita404 = false } = {}) {
  const r = await fetch(url, { headers: TOKEN ? { Authorization: `Bearer ${TOKEN}` } : {} });
  if (r.status === 401) { $('#aviso-sessao').hidden = false; throw new SemSessao(); }
  if (aceita404 && r.status === 404) return null;
  if (!r.ok) throw new Error(`a API respondeu ${r.status} a ${url}`);
  return r.json();
}

// "sáb 07/11, 14h31": a data sempre com a hora (doc 31, seção 11)
function quando(iso) {
  const d = new Date(iso);
  const dia = d.toLocaleDateString('pt-BR', { weekday: 'short' }).replace('.', '');
  const dois = n => String(n).padStart(2, '0');
  return `${dia} ${dois(d.getDate())}/${dois(d.getMonth() + 1)}, ${d.getHours()}h${dois(d.getMinutes())}`;
}
function el(tag, texto, classe) {
  const e = document.createElement(tag);
  if (texto != null) e.textContent = texto;
  if (classe) e.className = classe;
  return e;
}
function faixa(ato, texto) {
  $('#faixa-ato').dataset.ato = ato;
  $('#faixa-texto').textContent = texto;
}
function falhou(erro) {
  if (erro instanceof SemSessao) return;
  $('#resumo').replaceChildren(el('p', `Não deu para carregar: ${erro.message}`, 'fx-erro'));
}

// --- o resumo da visão geral (doc 31, seção 4.2) ------------------------------------------------------------------
function resumo(c, nos) {
  const r = $('#resumo');
  const origem = c.ato === 'experimento' ? `no experimento, ${quando(c.em)}` : `desta consulta, nº ${c.id}, ${quando(c.em)}`;
  const dl = el('dl', null, 'fx-ficha');
  const linha = (rotulo, valor, classe) => { dl.append(el('dt', rotulo), el('dd', valor, classe)); };
  const d = c.decisao;
  const est = d.entregou ? 'entregue' : d.motivo === 'nao_consta' ? 'aceso' : d.motivo === 'falha_tecnica' ? 'erro' : 'barrada';
  linha('Variante', c.variante.nome);
  linha('Decisão', `${ICONE[est]} ${d.entregou ? 'entregue' : d.motivo === 'nao_consta' ? 'o modelo se absteve' : est === 'erro' ? 'erro' : 'barrada'}`, `fx-estado-${est}`);
  if (d.valor != null) linha(d.entregou ? 'Valor' : 'Valor barrado', d.valor);
  if (d.motivo) linha('Motivo', nomeMotivo(d.motivo));
  if (d.explicacao && d.explicacao !== nomeMotivo(d.motivo) && d.explicacao !== SEM_LASTRO) linha('Por quê', d.explicacao);
  if (c.variante.busca == null) linha('Fonte', `nenhuma: ${SEM_LASTRO}`);
  else if (c.citacao) {
    const posicoes = [c.citacao.pos != null && `posição ${c.citacao.pos} na busca`,
      c.citacao.pos_bm25 != null && `${c.citacao.pos_bm25} no BM25`, c.citacao.pos_densa != null && `${c.citacao.pos_densa} na densa`].filter(Boolean);
    linha('Trecho citado', `${c.citacao.rotulo} · ${c.citacao.id}${posicoes.length ? ` (${posicoes.join(', ')})` : ''}`);
  }
  linha('Chamadas ao modelo', num(c.nChamadas));
  linha('Origem dos números', origem);
  // as peças da cena (os grupos) e, embaixo de cada uma, as peças dela, cada uma com o estado (22/11)
  const item = (n, classe) => {
    const li = el('li', null, `${classe} fx-estado-${n.estado}`);
    li.dataset[classe === 'fx-grupo-peca' ? 'grupo' : 'no'] = n.id;
    li.dataset.estado = n.estado;
    li.append(el('span', `${ICONE[n.estado]} ${n.palavra}`, 'fx-est'), el('span', n.titulo, 'fx-nome'));
    if (n.detalhe) li.title = n.detalhe;
    return li;
  };
  const lista = el('ol', null, 'fx-nos');
  for (const g of pecasDaCena(nos)) {
    const li = item(g, 'fx-grupo-peca');
    li.title = '';
    const membros = el('ol', null, 'fx-membros');
    for (const m of g.membros) membros.append(item(m, 'fx-membro'));
    if (g.membros.length > 1) li.append(membros);
    else if (g.membros.length) {                                      // uma peça só: o grupo é ela
      const m = g.membros[0];
      li.dataset.no = m.id;
      li.title = m.detalhe || '';
      if (m.titulo !== g.titulo) li.querySelector('.fx-nome').textContent = m.titulo.startsWith(g.titulo) ? m.titulo : `${g.titulo} · ${m.titulo}`;
    }
    lista.append(li);
  }
  r.replaceChildren(el('h2', 'A consulta'), el('p', `${c.ato === 'experimento' ? `${c.id} · ` : ''}${c.pergunta}`, 'fx-pergunta'),
    dl, el('h3', 'As peças'), lista);
}

function mostrar() {
  const c = D.consulta;
  if (document.body.dataset.visao === 'medidas') mostrarMedidas();
  if (!c) return;
  const nos = nosDaVisaoGeral(c, D.estado);
  D.pecas = pecasDaCena(nos);
  D.cena.mostrarGeral(D.pecas);
  D.cena.marcar(D.cartao);
  if (D.cartao) abrirCartao(D.cartao);              // outra consulta: o mesmo cartão, com os números dela
  resumo(c, nos);
}

// --- o ato 1: a pergunta do gabarito e a variante, escolhidas aqui -------------------------------------------------
function mostrarExperimento() {
  D.consulta = deExperimento(D.linhagem, $('#pergunta-exp').value, $('#variante').value, D.estado);
  guardarEndereco();
  faixa('experimento', FAIXA.experimento);
  mostrar();
}

// --- o ato 2: as consultas do registro, a mais nova primeiro -------------------------------------------------------
// A lista do registro; devolve o número da mais nova (0 se o registro está vazio).
async function listarConsultas() {
  const { consultas } = await pedir('/admin/consultas?n=50');
  const nomes = Object.fromEntries(D.estado.variantes.map(v => [v.id, v.nome]));
  const escolhida = $('#consultas').value;
  $('#consultas').replaceChildren(...consultas.map(q => {
    const o = el('option', `nº ${q.id} · ${quando(q.em)} · ${nomes[q.variante] || q.variante} · ${q.pergunta}`);
    o.value = String(q.id);
    return o;
  }));
  if (escolhida && consultas.some(q => String(q.id) === escolhida)) $('#consultas').value = escolhida;   // não perde o lugar
  return consultas.length ? consultas[0].id : 0;
}
async function carregarAoVivo(escolhida = null) {
  D.maisNova = await listarConsultas();
  const lista = [...$('#consultas').options].map(o => o.value);
  if (escolhida && lista.includes(String(escolhida))) {             // a volta do detalhe no painel: a mesma consulta
    $('#consultas').value = String(escolhida);
    await mostrarRegistro(escolhida);
  } else if (D.maisNova) await mostrarRegistro(D.maisNova);
  else mostrarEspera();
  await atualizarAoVivo();
  clearInterval(D.relogio);
  D.relogio = setInterval(() => atualizarAoVivo().catch(pararAoVivo), A_CADA);
}
function pararAoVivo(erro) {
  clearInterval(D.relogio);
  D.relogio = null;
  falhou(erro);
}
// Sem consulta no registro: a plataforma esperando (as camadas prontas, o chat esperando ou desligado).
function mostrarEspera() {
  D.consulta = null;
  D.pecas = pecasDaCena(nosEmEspera(D.estado, { chat: D.chat }));
  D.cena.mostrarGeral(D.pecas);
  D.cena.marcar(D.cartao);
  $('#resumo').replaceChildren(el('h2', 'A consulta'), el('p', 'Nenhuma consulta no registro ainda: pergunte no chat, e ela aparece aqui.'));
  faixa(D.estado.modo === 'ao vivo' ? 'ao-vivo' : 'reserva', textoAoVivo(null));
}
// A cada A_CADA ms, no ato ao vivo: a plataforma agora (a API e o modo, o modelo, o chat, a internet; a pergunta que o
// modelo está respondendo) e, se uma consulta nova entrou no registro, ela: sozinha, para quem olhava a mais nova;
// num botão, para quem escolheu uma antiga.
async function atualizarAoVivo() {
  if (D.ato !== 'ao-vivo' || D.atualizando) return;
  D.atualizando = true;
  try {
    const [comp, andamento] = await Promise.all([pedir('/admin/componentes'), pedir('/admin/fluxo/andamento')]);
    if (D.ato !== 'ao-vivo') return;
    D.estado.modo = comp.api.modo;                 // o modo pode ter mudado no painel desde que a página abriu
    desenharPlataforma(situacaoDaPlataforma(comp, andamento));
    if (andamento.ultima != null && andamento.ultima > D.maisNova) {
      const seguindo = !D.consulta || D.consulta.id === D.maisNova;
      D.maisNova = await listarConsultas();
      if (seguindo) {
        $('#consultas').value = String(D.maisNova);
        await mostrarRegistro(D.maisNova);
      } else $('#consulta-nova').hidden = false;
    } else if (!D.consulta) mostrarEspera();     // o chat pode ter ligado ou desligado
  } finally { D.atualizando = false; }
}
function desenharPlataforma(s) {
  D.chat = s.chat;
  const itens = s.itens.map(i => {
    const est = i.ok == null ? 'fora' : i.ok ? 'entregue' : 'erro';
    const li = el('li', null, `fx-estado-${est}`);
    li.dataset.componente = i.id;
    li.append(el('span', `${ICONE[est]} ${i.nome}`, 'fx-est'), el('span', i.texto));
    return li;
  });
  const chave = JSON.stringify(s);              // só reescreve o que mudou: o leitor de tela não repete a cada 3 s
  if ($('#plataforma').dataset.chave === chave) return;
  $('#plataforma').dataset.chave = chave;
  $('#plataforma-itens').replaceChildren(...itens);
  $('#agora').textContent = s.agora;
  $('#agora').dataset.respondendo = String(s.respondendo);
}
function textoAoVivo(c) {
  if (c?.execucao?.reserva) return FAIXA.reserva;
  if (c?.execucao?.degradada) return FAIXA.degradada;
  return D.estado.modo === 'ao vivo' ? `Ao vivo · o ${D.estado.parametros.modelo} está respondendo agora, neste computador` : FAIXA.demonstracao;
}
async function mostrarRegistro(id) {
  if (Number(id) === D.maisNova) $('#consulta-nova').hidden = true;
  const [d, a] = await Promise.all([pedir(`/admin/consultas/${id}`), pedir(`/admin/fluxo/analitico?consulta=${id}`, { aceita404: true })]);
  D.consulta = deRegistro(d, a?.analitico || null, D.estado);
  D.analitico = a?.analitico || null;
  guardarEndereco();
  const ato = D.consulta.execucao?.degradada ? 'degradada' : D.consulta.execucao?.reserva || D.estado.modo !== 'ao vivo' ? 'reserva' : 'ao-vivo';
  faixa(ato, textoAoVivo(D.consulta));
  mostrar();
}

function trocarAto(ato, escolhida = null) {
  D.ato = ato;
  for (const b of document.querySelectorAll('#atos [data-ato]')) b.setAttribute('aria-pressed', String(b.dataset.ato === ato));
  for (const s of document.querySelectorAll('[data-so-ato]')) s.hidden = s.dataset.soAto !== ato;
  if (ato === 'experimento') { clearInterval(D.relogio); D.relogio = null; }
  (ato === 'experimento' ? Promise.resolve(mostrarExperimento()) : carregarAoVivo(escolhida)).catch(pararAoVivo);
}

// --- o detalhe de uma peça, no painel (21/11, decisão do Daniel) ---------------------------------------------------
// O Fluxo da consulta saiu do menu do painel e virou o detalhe das peças daqui: o clique numa peça abre a parte certa
// do painel, na mesma aba (a sessão vale por aba), e o botão "Voltar à Linhagem" de lá volta a este endereço, que
// guarda o ato, a pergunta e a variante, ou a consulta. A base não vai ao painel (23/11): as camadas, os arquivos e os
// portões estão no próprio cartão dela (flow_3d_base.js).
const ETAPA_DO_PAINEL = { chat: 'pergunta', api: 'recepcao', busca: 'recuperacao', contexto: 'contextualizacao',
  modelo: 'geracao', validacao: 'validacoes', consistencia: 'consistencia' };
// As verificações dos portões (/admin/saude), pedidas uma vez, quando o cartão da base abre (null: carregando).
function saudeDaBase(aoCarregar) {
  if (D.saude) return D.saude;
  if (!D.pedindoSaude) {
    D.pedindoSaude = pedir('/admin/saude').then(s => { D.saude = s; aoCarregar(); })
      .catch(e => { D.pedindoSaude = null; falhou(e); });
  }
  return null;
}
// O cartão da peça (22/11, decisão do Daniel): no lugar do resumo, ao lado da cena; o Esc ou "Voltar ao resumo" fecham.
// As amostras da consistência da consulta mostrada (22/11): no experimento, da linhagem; ao vivo, da rota (uma vez por
// consulta). undefined: a consistência não rodou aqui, e o cartão diz por quê; null: ainda carregando.
function amostrasDaConsulta(aoCarregar) {
  const c = D.consulta;
  if (!c) return undefined;
  if (c.ato === 'experimento') {
    const g = c.portoes.find(x => x.nome === 'C');
    if (!g || g.estado === 'nao-rodou') return undefined;
    return amostrasDoExperimento(D.linhagem.perguntas.find(q => q.id === c.id), D.estado.parametros.tau);
  }
  if (D.amostras[c.id]) return D.amostras[c.id];
  const fila = D.esperando[c.id];                    // quem pediu antes da resposta é avisado quando ela chega
  if (fila) { fila.push(aoCarregar); return null; }
  D.esperando[c.id] = [aoCarregar];
  pedir(`/admin/consultas/${c.id}/amostras`).then(a => {
    D.amostras[c.id] = a;
    for (const avisar of D.esperando[c.id]) avisar();
    delete D.esperando[c.id];
  }).catch(e => { delete D.esperando[c.id]; falhou(e); });
  return null;
}
function abrirCartao(id) {
  const g = D.pecas.find(x => x.id === id);
  if (!g) return;
  D.cartao = id;
  D.cena.marcar(id);
  D.cena.abrir(id);                                  // a peça se abre nas peças dela, na cena (22/11)
  if (document.body.dataset.visao !== 'geral') trocarVisao('geral');
  if (document.body.classList.contains('sem-apoio')) alternarApoio();
  const amostras = id === 'consistencia' ? amostrasDaConsulta(() => {
    if (D.cartao === 'consistencia' && document.body.dataset.visao === 'geral') abrirCartao('consistencia');
  }) : undefined;
  const extra = id === 'base' ? detalhesDaBase(D.estado, D.linhagem, saudeDaBase(() => {
    if (D.cartao === 'base' && document.body.dataset.visao === 'geral') abrirCartao('base');
  })) : undefined;
  desenharCartao($('#cartao'), g, D.consulta, D.estado,
    { aoFechar: fecharCartao, aoPainel: id === 'base' ? undefined : () => abrirDetalhe(id), amostras, extra });
  $('#cartao').hidden = false;
  $('#resumo').hidden = true;
  if (matchMedia('(max-width: 1279.98px)').matches) $('#cartao').scrollIntoView({ block: 'start' });   // o texto embaixo da cena
}
function fecharCartao() {
  if (!D.cartao) return;
  const voltar = D.cartao;
  D.cartao = null;
  D.cena.marcar(null);
  D.cena.abrir(null);
  $('#cartao').hidden = true;
  $('#resumo').hidden = document.body.dataset.visao !== 'geral';
  document.querySelector(`#palco .rotulo[data-no="${voltar}"]`)?.focus();      // o foco volta à peça
}
document.addEventListener('keydown', e => { if (e.key === 'Escape' && D.cartao) { e.preventDefault(); fecharCartao(); } });

function guardarEndereco() {
  const c = D.consulta;
  const h = D.ato === 'experimento' ? `ato=experimento&pergunta=${encodeURIComponent($('#pergunta-exp').value)}&variante=${encodeURIComponent($('#variante').value)}`
    : `ato=ao-vivo${c?.id != null ? `&consulta=${c.id}` : ''}`;
  try { history.replaceState(null, '', `#${h}`); } catch (e) { /* sem histórico: a volta abre o experimento */ }
}
function abrirDetalhe(id) {
  const c = D.consulta;
  const no = ETAPA_DO_PAINEL[id] || (c?.decisao.entregou ? 'liberada' : 'retida');        // a resposta e o registro
  const alvo = `fluxo-consulta&no=${no}${c ? `&variante=${encodeURIComponent(c.variante.id)}` : ''}`
    + (c?.ato === 'ao-vivo' && c.id != null ? `&consulta=${c.id}` : '');
  try { sessionStorage.setItem('lastrea-fluxo', location.pathname + location.hash); } catch (e) { /* sem o botão de volta */ }
  location.assign(`/admin#${alvo}&de=fluxo`);
}

// --- as visões e o texto de apoio ---------------------------------------------------------------------------------
// A pergunta do gabarito das medidas: a escolhida no experimento ou, ao vivo, a do gabarito com o mesmo texto.
function perguntaDasMedidas() {
  if (D.ato === 'experimento') return $('#pergunta-exp').value;
  return D.linhagem.perguntas.find(q => q.pergunta === D.consulta?.pergunta)?.id || null;
}
// Baixar um gráfico (22/11): a API monta o arquivo (POST /admin/analytics/exportar) e o navegador o salva.
async function exportar(formato, titulo, { colunas, linhas }) {
  try {
    const r = await fetch('/admin/analytics/exportar', { method: 'POST', body: JSON.stringify({ formato, titulo, colunas, linhas }),
      headers: { 'Content-Type': 'application/json', ...(TOKEN ? { Authorization: `Bearer ${TOKEN}` } : {}) } });
    if (r.status === 401) { $('#aviso-sessao').hidden = false; return; }
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).erro || `a API respondeu ${r.status}`);
    const nome = /filename="([^"]+)"/.exec(r.headers.get('Content-Disposition') || '')?.[1] || `grafico.${formato}`;
    const url = URL.createObjectURL(await r.blob());
    const a = Object.assign(document.createElement('a'), { href: url, download: nome });
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch (e) { $('#apoio').hidden = false; $('#apoio').replaceChildren(el('p', `Não deu para baixar: ${e.message}`, 'fx-erro')); }
}
function mostrarMedidas() {
  if (!D.linhagem) return;
  if (!D.tempo) {                                  // o tempo do experimento: pedido uma vez, quando o Analytics abre
    D.tempo = 'pedindo';
    pedir('/admin/analytics/tempo').then(t => { D.tempo = t; if (document.body.dataset.visao === 'medidas') mostrarMedidas(); })
      .catch(e => { D.tempo = null; falhou(e); });
  }
  // ao vivo, a pergunta é a da consulta escolhida, com as amostras e as chamadas dela (22/11, pedido do Daniel)
  const aoVivo = D.ato === 'ao-vivo' && D.consulta
    ? { consulta: D.consulta, chamadas: D.analitico?.chamadas || [],
      amostras: amostrasDaConsulta(() => { if (document.body.dataset.visao === 'medidas') mostrarMedidas(); }) ?? null } : null;
  desenharMedidas($('#medidas'), D.linhagem, perguntaDasMedidas(), aoVivo,
    { estado: D.estado, tempo: typeof D.tempo === 'object' ? D.tempo : null, exportar });
}
function trocarVisao(visao) {
  document.body.dataset.visao = visao;
  for (const b of document.querySelectorAll('#visoes [data-visao]')) b.setAttribute('aria-pressed', String(b.dataset.visao === visao));
  $('#resumo').hidden = visao !== 'geral' || !!D.cartao;
  $('#cartao').hidden = visao !== 'geral' || !D.cartao;
  $('#apoio').hidden = visao === 'geral';
  if (visao !== 'geral') $('#apoio').replaceChildren(el('p', VISAO_PENDENTE[visao]));
  $('#medidas').hidden = visao !== 'medidas';
  $('#palco').hidden = visao === 'medidas';
  if (visao === 'medidas') mostrarMedidas();
  else D.cena?.redimensionar();
}
// a Observabilidade recolhe e expande (22/11, no lugar do botão Texto): recolhida, fica só o botão, e a cena ocupa o resto
function alternarApoio() {
  const sem = document.body.classList.toggle('sem-apoio');
  const b = $('#alternar-lado');
  b.setAttribute('aria-expanded', String(!sem));
  b.setAttribute('aria-label', sem ? 'Expandir a Observabilidade' : 'Recolher a Observabilidade');
  b.title = sem ? 'Expandir (tecla H)' : 'Recolher (tecla H)';
  b.textContent = sem ? '⟨' : '⟩';
  $('#lado-corpo').hidden = sem;
  D.cena?.redimensionar();
}
// o duplo clique numa peça: a cena começa nela, e o botão devolve o caminho todo (22/11)
function focar(id) {
  D.cena.focar(id);
  $('#cena-tudo').hidden = !id;
}
document.addEventListener('keydown', e => {
  if (e.altKey || e.ctrlKey || e.metaKey || ['INPUT', 'TEXTAREA', 'SELECT'].includes(e.target.tagName)) return;
  const visao = { 1: 'geral', 2: 'medidas' }[e.key];
  const zoom = { '+': 1.25, '=': 1.25, '-': 0.8 }[e.key];
  if (visao) { e.preventDefault(); trocarVisao(visao); } else if (e.key === 'h' || e.key === 'H') { e.preventDefault(); alternarApoio(); }
  else if (zoom && D.cena) { e.preventDefault(); D.cena.aproximar(zoom); } else if (e.key === '0' && D.cena) { e.preventDefault(); D.cena.centralizar(); }
});

async function iniciar() {
  for (const b of document.querySelectorAll('#atos [data-ato]')) b.addEventListener('click', () => trocarAto(b.dataset.ato));
  for (const b of document.querySelectorAll('#visoes [data-visao]')) b.addEventListener('click', () => trocarVisao(b.dataset.visao));
  $('#alternar-lado').addEventListener('click', alternarApoio);
  $('#cena-mais').addEventListener('click', () => D.cena?.aproximar(1.25));
  $('#cena-menos').addEventListener('click', () => D.cena?.aproximar(1 / 1.25));
  $('#cena-centro').addEventListener('click', () => D.cena?.centralizar());
  $('#cena-tudo').addEventListener('click', () => focar(null));
  document.addEventListener('lastrea-tema', () => D.cena?.redesenhar());   // 28/11: o tema trocou
  $('#cena-expandir').addEventListener('click', () => {           // 27/11: abre ou recolhe todos os grupos
    if (!D.cena) return;
    const sim = !D.cena.todos;
    D.cena.abrirTodos(sim);
    $('#cena-expandir').textContent = sim ? 'Recolher tudo' : 'Expandir tudo';
    $('#cena-expandir').setAttribute('aria-pressed', String(sim));
  });
  if (!TOKEN) { $('#aviso-sessao').hidden = false; faixa('experimento', 'Sem a sessão do painel'); return; }
  [D.estado, D.linhagem] = await Promise.all([pedir('/admin/estado'), pedir('/admin/linhagem')]);
  // 27/11 (Daniel): clicar de novo na peça escolhida recolhe e fecha o cartão (uma peça de dentro só abre o grupo)
  const escolher = (id, { membro = false, cliques = 1 } = {}) => (!membro && cliques <= 1 && D.cartao === id ? fecharCartao() : abrirCartao(id));
  D.cena = criarCena($('#palco'), { aoEscolher: escolher, aoFocar: focar });
  $('#pergunta-exp').replaceChildren(...D.linhagem.perguntas.map(q => {
    const o = el('option', `${q.id} · ${q.pergunta}`);
    o.value = q.id;
    return o;
  }));
  $('#pergunta-exp').value = 'p076';
  $('#variante').replaceChildren(...D.estado.variantes.map(v => {
    const o = el('option', codigoDoExperimento(v) ? v.nome : `${v.nome} (sem dados do experimento)`);
    o.value = v.id;
    o.disabled = !codigoDoExperimento(v);
    return o;
  }));
  // o endereço guardado (a volta do detalhe no painel) ou o começo: a p076 na RAG+C+V
  const end = Object.fromEntries((location.hash || '').slice(1).split('&').filter(Boolean).map(x => x.split('=').map(decodeURIComponent)));
  $('#variante').value = 'base-com-controles';
  if (end.pergunta && D.linhagem.perguntas.some(q => q.id === end.pergunta)) $('#pergunta-exp').value = end.pergunta;
  if (end.variante && D.estado.variantes.some(v => v.id === end.variante && codigoDoExperimento(v))) $('#variante').value = end.variante;
  $('#pergunta-exp').addEventListener('change', () => { try { mostrarExperimento(); } catch (e) { falhou(e); } });
  $('#variante').addEventListener('change', () => { try { mostrarExperimento(); } catch (e) { falhou(e); } });
  $('#consultas').addEventListener('change', () => mostrarRegistro($('#consultas').value).catch(falhou));
  $('#consulta-nova').addEventListener('click', () => {
    $('#consultas').value = String(D.maisNova);
    mostrarRegistro(D.maisNova).catch(falhou);
  });
  if (end.ato === 'ao-vivo') trocarAto('ao-vivo', end.consulta || null);
  else mostrarExperimento();
  // 23/11: #cartao=base (o link do painel para as camadas e os portões) abre a Linhagem no cartão da peça
  if (end.cartao && D.pecas?.some(g => g.id === end.cartao)) abrirCartao(end.cartao);
}
iniciar().catch(falhou);
