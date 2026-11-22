// O Analytics da Linhagem (até 22/11, "As medidas"): os números com que o experimento julgou a Lastrea, lidos da
// linhagem (lineage.json) e do resultado oficial do teste que ela carrega (resumo.teste.oficial), e os de cada consulta
// ao vivo. Seis cartões: a pergunta (as amostras, as duas entropias e o escore s), o tempo de cada chamada (os 143 s
// medidos; ao vivo, também a CPU e a memória), a predição seletiva (a curva de risco e cobertura em quatro ordens,
// AURC, AURC*, G e o IC), a entrega (P, R e F1 com IC, o Δ e o p da H1, o custo com c_FP e c_FN, o recall@k das três
// buscas), as equações e os algoritmos registrados. Cada gráfico e cada tabela se baixam em CSV, XLSX ou PDF.
// 22/11, segunda rodada (Daniel): sem os quadros "em palavras simples"; as mesmas explicações, curtas, no texto do
// cartão.
// As contas da curva repetem as do experimento (frozen_experiment/selecao.py); o teste confere que dão o mesmo.
// Todo texto entra por textContent, e o SVG é montado elemento a elemento.

const CONFIG = { B0: 'LLM', G0: 'RAG', G1: 'RAG+V', A1: 'RAG+C', A3: 'RAG+C+V' };
const ORDENS = { s: 'pela consistência s', entropia: 'pela entropia semântica', aleatoria: 'aleatória (o acaso)', ideal: 'ideal (as certas primeiro)' };
const B = 10000;                       // as reamostras do bootstrap (frozen_experiment/avaliar.py, B)

// --- as contas ------------------------------------------------------------------------------------------------------
// O risco r_k entre as k respostas de menor incerteza u, k = 1..n. Nos empates de u, o valor esperado sob desempate
// aleatório: num bloco de t empatadas com q erradas, as j primeiras levam, em média, j·q/t erradas (selecao.py).
export function curvaEsperada(u, e) {
  const idx = u.map((_, i) => i).sort((a, b) => u[a] - u[b]);
  const r = [];
  let k0 = 0, erros0 = 0;
  for (let i = 0; i < idx.length;) {
    let j = i;
    while (j < idx.length && u[idx[j]] === u[idx[i]]) j++;
    const t = j - i, q = idx.slice(i, j).reduce((soma, x) => soma + e[x], 0);
    for (let m = 1; m <= t; m++) r.push((erros0 + m * q / t) / (k0 + m));
    k0 += t; erros0 += q; i = j;
  }
  return r;
}
export const aurc = r => r.reduce((a, b) => a + b, 0) / r.length;          // a média dos riscos (Equação 6)
export function aurcIdeal(e) {                                             // AURC*: todas as certas antes das erradas
  const n = e.length, nc = n - e.reduce((a, b) => a + b, 0);
  let soma = 0;
  for (let k = nc + 1; k <= n; k++) soma += (k - nc) / k;
  return soma / n;
}
export const ganho = (a, aleatorio, ideal) => (aleatorio === ideal ? NaN : (aleatorio - a) / (aleatorio - ideal));
// −Σ p ln p (Equação 2), em nat; o mesmo cálculo serve às duas entropias, sobre textos ou sobre valores
export function entropia(valores) {
  const n = valores.length, conta = new Map();
  for (const v of valores) conta.set(v, (conta.get(v) || 0) + 1);
  let h = 0;
  for (const k of conta.values()) h -= (k / n) * Math.log(k / n);
  return h === 0 ? 0 : h;                                                  // sem o "−0"
}

// As 41 respostas do teste que a validação deixou passar (a RAG+V entregou): a população da H2.
export function respostasValidadas(lin) {
  return lin.perguntas.filter(q => q.conjunto === 'teste' && q.decisao.entrega.G1)
    .map(q => ({ id: q.id, s: q.consistencia.s, entropia: q.consistencia.entropia, errada: q.decisao.acerto.G1 ? 0 : 1 }));
}
export function seletiva(lin) {
  const rs = respostasValidadas(lin), e = rs.map(r => r.errada), n = rs.length;
  const eps = e.reduce((a, b) => a + b, 0) / n, ideal = aurcIdeal(e), nc = n - e.reduce((a, b) => a + b, 0);
  const ordem = u => { const r = curvaEsperada(u, e), a = aurc(r); return { r, aurc: a, G: ganho(a, eps, ideal) }; };
  const tau = lin.parametros.tau, passam = rs.filter(r => r.s >= tau - 1e-9);
  return {
    n, eps, respostas: rs, oficial: lin.resumo.teste.oficial.H2_consistencia,
    ordens: { s: ordem(rs.map(r => 1 - r.s)), entropia: ordem(rs.map(r => r.entropia)),
      aleatoria: { r: rs.map(() => eps), aurc: eps, G: 0 },
      ideal: { r: rs.map((_, i) => Math.max(0, i + 1 - nc) / (i + 1)), aurc: ideal, G: 1 } },
    tau: { cobertura: passam.length / n, risco: passam.filter(r => r.errada).length / passam.length },
  };
}
// A posição de uma pergunta na fila pela consistência (1 = a primeira entregue), ou null se ela não está entre as 41.
export function naOrdem(sel, id) {
  const fila = filaDe(sel.respostas, 's');
  const i = fila.findIndex(r => r.id === id);
  return i < 0 ? null : { posicao: i + 1, de: fila.length };
}
function filaDe(rs, ordem) {            // a fila mostrada: pela nota e, no empate, pelo número da pergunta
  const chave = { s: r => -r.s, entropia: r => r.entropia, ideal: r => r.errada }[ordem];
  return [...rs].sort((a, b) => chave(a) - chave(b) || a.id.localeCompare(b.id));
}

// A pergunta: a entropia de Shannon do texto literal das 5 amostras, a semântica (gravada: dos valores, em que "2" e
// "2 dias úteis" podem ser o mesmo valor ou não) e o escore s (quantas amostras repetem a gulosa).
export function daPergunta(q) {
  const amostras = q.chamadas.filter(c => c.execucao === 'rag' && c.amostra >= 0);
  const literais = amostras.map(c => (c.status === 'RESPONDE' ? c.resposta : 'não consta'));
  return { id: q.id, pergunta: q.pergunta, literais, valores: q.consistencia.amostras, gulosa: q.consistencia.gulosa,
    shannon: entropia(literais), semantica: Math.round(q.consistencia.entropia * 1e12) / 1e12 + 0, s: q.consistencia.s,
    conjunto: q.conjunto, entregaRagV: q.decisao.entrega.G1 };
}

// --- as amostras, passo a passo (22/11, pedido do Daniel) -------------------------------------------------------------
// O valor normalizado, como a Lastrea o lê, escrito para gente: "prazo:2:du" é "2 dias úteis"; "?2" é "2", fora do
// formato pedido (frozen_experiment/base.py, valores e canonico).
const UNIDADE = { du: ['dia útil', 'dias úteis'], d: ['dia', 'dias'], m: ['mês', 'meses'], a: ['ano', 'anos'], h: ['hora', 'horas'] };
export function valorLegivel(v) {
  if (v == null) return '—';
  const [tipo, ...resto] = String(v).split(':');
  const n = x => Number(x).toLocaleString('pt-BR');
  if (tipo === 'pct') return `${n(resto[0])}%`;
  if (tipo === 'brl') return `R$ ${n(resto[0])}`;
  if (tipo === 'num') return n(resto[0]);
  if (tipo === 'bool') return resto[0] === 'nao' ? 'não' : 'sim';
  if (tipo === 'hora') return `${Number(resto[0])}h${resto[1] === '00' ? '' : resto[1]}`;
  if (tipo === 'prazo') { const u = UNIDADE[resto[1]] || [resto[1], resto[1]]; return `${resto[0]} ${Number(resto[0]) === 1 ? u[0] : u[1]}`; }
  if (v === 'abstencao') return 'não consta';
  if (v === '?falha') return 'resposta cortada';
  if (String(v).startsWith('?')) return `"${String(v).slice(1)}", fora do formato pedido`;
  return String(v);
}
// O mesmo formato da rota /admin/consultas/{id}/amostras (lineage/samples.py), montado da linhagem do experimento.
export function amostrasDoExperimento(q, tau) {
  const rag = q.chamadas.filter(c => c.execucao === 'rag'), g = rag.find(c => c.amostra < 0);
  const am = rag.filter(c => c.amostra >= 0).sort((a, b) => a.amostra - b.amostra);
  const texto = c => (c.status === 'RESPONDE' ? c.resposta : 'não consta');
  const valorG = q.consistencia.gulosa;
  const amostras = am.map((c, i) => ({ n: i + 1, semente: c.semente, temperatura: c.temperatura, texto: texto(c),
    valor: q.consistencia.amostras[i], repete: q.consistencia.amostras[i] === valorG }));
  const grupos = (chaves, textos) => {
    const conta = new Map(), ex = new Map();
    chaves.forEach((k, i) => { conta.set(k, (conta.get(k) || 0) + 1); if (!ex.has(k)) ex.set(k, textos[i]); });
    const m = chaves.length;
    return [...conta].sort((a, b) => b[1] - a[1]).map(([k, c]) => ({ valor: k, texto: ex.get(k), n: c, p: c / m, termo: c < m ? -(c / m) * Math.log(c / m) : 0 }));
  };
  const valores = amostras.map(a => a.valor), textos = amostras.map(a => a.texto), m = amostras.length;
  const classes = grupos(valores, textos), literais = grupos(textos, textos);
  const iguais = amostras.filter(a => a.repete).length, s = iguais / m;
  return { rodou: true, tau, gulosa: { texto: texto(g), valor: valorG, temperatura: 0, semente: g.semente }, amostras, m, iguais, s,
    minimo: Math.ceil(tau * m - 1e-9), passou: s >= tau - 1e-9, classes, entropia_semantica: classes.reduce((x, c) => x + c.termo, 0),
    shannon: { grupos: literais, valor: literais.reduce((x, c) => x + c.termo, 0) } };
}
// A tabela das amostras e as contas do s e das duas entropias, em frases (o cartão da Consistência e as medidas).
export function desenharAmostras(d) {
  if (!d) return [el('p', 'Carregando as amostras…', 'fx-nota')];
  if (!d.rodou) return [el('p', `A consistência não rodou nesta consulta: ${d.motivo}.`)];
  if (!d.amostras.length) return [el('p', `O escore s foi ${f(d.s, 1)}, mas ${d.aviso}.`)];
  const out = [el('p', `A resposta, sem sorteio: «${d.gulosa.texto}». A Lastrea lê o valor: ${valorLegivel(d.gulosa.valor)}.`)];
  const t = el('table', null, 'fx-tabela fx-amostras');
  const cab = el('tr');
  for (const x of ['', 'semente', 'o modelo escreveu', 'a Lastrea leu', 'repete a resposta?']) cab.append(el('th', x));
  t.append(cab);
  for (const a of d.amostras) {
    const tr = el('tr', null, a.repete ? 'fx-repete' : 'fx-nao-repete');
    tr.append(el('th', `${a.n}ª`), el('td', String(a.semente ?? '—')), el('td', `«${a.texto}»`), el('td', valorLegivel(a.valor)),
      el('td', a.repete ? '✓ sim' : '✕ não'));
    t.append(tr);
  }
  out.push(el('p', `As ${d.m} amostras: o modelo respondeu de novo, com um pouco de sorteio (temperatura ${f(d.amostras[0].temperatura, 1)}), cada vez com uma semente.`, 'fx-nota'), t);
  out.push(el('p', `Escore s = amostras que repetem ÷ ${d.m} = ${d.iguais} ÷ ${d.m} = ${f(d.s, 1)}. Para passar, pelo menos ${d.minimo} de ${d.m}: ${d.passou ? 'passou' : 'barrou'}.`, 'fx-conta'));
  const termos = gs => gs.map(g => `«${g.texto}» ${g.n} de ${d.m}: p = ${f(g.p, 1)} → −${f(g.p, 1)} × ln ${f(g.p, 1)} = ${f(g.termo)}`).join('; ');
  out.push(el('p', `Entropia semântica (pelo valor): ${termos(d.classes)}. Soma = ${f(d.entropia_semantica)} nat.`, 'fx-conta'),
    el('p', `Entropia de Shannon (pelo texto literal): ${termos(d.shannon.grupos)}. Soma = ${f(d.shannon.valor)} nat.`, 'fx-conta'));
  const leitura = d.entropia_semantica === 0 && !d.passou ? 'As amostras concordam entre si (entropia 0), mas não com a resposta (s baixo): o modelo responde uma coisa sem sorteio e outra com sorteio, sinal de que a resposta não é segura.'
    : d.entropia_semantica === 0 ? 'Entropia 0: as amostras concordam entre si e com a resposta.'
      : `Entropia acima de 0: as amostras se dividem entre ${d.classes.length} valores.`;
  out.push(el('p', leitura, 'fx-nota'));
  return out;
}

// A entrega: P, R e F1 de cada configuração, das contagens do teste, e o IC oficial.
export function entrega(lin) {
  const t = lin.resumo.teste, comResposta = t.estratos.A, of = t.oficial;
  const configuracoes = {};
  for (const [k, c] of Object.entries(t.configuracoes)) {
    const P = c.acertos / c.entregues, R = c.acertos / comResposta;
    configuracoes[k] = { ...c, P, R, F1: 2 * P * R / (P + R), ic: of.configuracoes[k] };
  }
  return { n: t.n, comResposta, configuracoes, h1: of.H1_A3_vs_G0, recuperacao: of.recuperacao };
}
// O custo da decisão de entregar (Equação 7, com τ fixo): c_FP por resposta errada entregue e c_FN por pergunta com
// resposta na base que ficou sem acerto entregue.
export function custo(ent, cFP, cFN) {
  const custos = Object.fromEntries(Object.entries(ent.configuracoes)
    .map(([k, c]) => [k, cFP * c.erros + cFN * (ent.comResposta - c.acertos)]));
  const melhor = Object.keys(custos).reduce((a, b) => (custos[b] < custos[a] ? b : a));
  return { custos, melhor };
}

// --- o desenho -----------------------------------------------------------------------------------------------------
const NS = 'http://www.w3.org/2000/svg';
const f = (x, casas = 3) => (Number.isFinite(x) ? (x + 0).toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas }).replace('-', '−') : '—');
const pct = x => `${Math.round(x * 100)}%`;
function el(tag, texto, classe) {
  const e = document.createElement(tag);
  if (texto != null) e.textContent = texto;
  if (classe) e.className = classe;
  return e;
}
function sv(tag, attrs = {}, texto = null) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
  if (texto != null) e.textContent = texto;
  return e;
}
function ficha(pares) {
  const dl = el('dl', null, 'fx-ficha');
  for (const [rotulo, valor] of pares) dl.append(el('dt', rotulo), el('dd', valor));
  return dl;
}

// A curva de risco e cobertura: cobertura k/n no eixo x, risco r_k no y; as quatro ordens e o ponto de τ.
function curva(sel) {
  const L = 440, A = 250, m = { e: 40, d: 12, t: 12, b: 34 };
  // o eixo do risco vai até um pouco acima da curva mais alta: com 0 a 100%, as quatro ficariam espremidas
  const teto = Math.min(1, Math.ceil(Math.max(...Object.values(sel.ordens).flatMap(o => o.r)) * 10) / 10 + 0.1);
  const x = c => m.e + c * (L - m.e - m.d), y = r => A - m.b - r / teto * (A - m.t - m.b);
  const g = sv('svg', { id: 'curva-rc', viewBox: `0 0 ${L} ${A}`, role: 'img', class: 'fx-grafico',
    'aria-label': `Risco contra cobertura das ${sel.n} respostas validadas, nas quatro ordens` });
  for (let i = 0; i <= Math.round(teto * 10); i++) {             // uma linha a cada 10 pontos de risco
    const v = i / 10;
    g.append(sv('line', { x1: x(0), x2: x(1), y1: y(v), y2: y(v), class: 'fx-grade' }), sv('text', { x: m.e - 6, y: y(v) + 4, 'text-anchor': 'end', class: 'fx-eixo' }, pct(v)));
  }
  for (const v of [0, 0.25, 0.5, 0.75, 1]) g.append(sv('text', { x: x(v), y: A - m.b + 16, 'text-anchor': 'middle', class: 'fx-eixo' }, pct(v)));
  g.append(sv('text', { x: x(0.5), y: A - 4, 'text-anchor': 'middle', class: 'fx-eixo' }, 'cobertura (as k primeiras entregues)'));
  g.append(sv('text', { x: 10, y: y(teto / 2), class: 'fx-eixo', transform: `rotate(-90 10 ${y(teto / 2)})`, 'text-anchor': 'middle' }, 'risco'));
  const n = sel.n;
  for (const [ordem, o] of Object.entries(sel.ordens)) {
    const pts = o.r.map((r, i) => `${x((i + 1) / n).toFixed(1)},${y(r).toFixed(1)}`).join(' ');
    const linha = sv('polyline', { points: pts, class: `fx-linha fx-ordem-${ordem}`, 'data-ordem': ordem });
    linha.append(sv('title', {}, `Ordem ${ORDENS[ordem]}: AURC = ${f(o.aurc)}`));
    g.append(linha);
  }
  const t = sel.tau;
  const ponto = sv('circle', { cx: x(t.cobertura), cy: y(t.risco), r: 4, class: 'fx-ponto-tau' });
  ponto.append(sv('title', {}, `τ: cobertura ${pct(t.cobertura)}, risco ${pct(t.risco)}`));
  g.append(ponto, sv('text', { x: x(t.cobertura) - 6, y: y(t.risco) - 8, 'text-anchor': 'end', class: 'fx-eixo' }, 'τ'));
  return g;
}
function legenda(sel) {
  const ul = el('ul', null, 'fx-legenda');
  for (const [ordem, o] of Object.entries(sel.ordens)) {
    const li = el('li', null, `fx-ordem-${ordem}`);
    li.append(el('i'), el('span', `${ORDENS[ordem]}: AURC ${f(o.aurc)}${ordem === 'entropia' ? ` · G ${f(o.G)}` : ''}`));
    ul.append(li);
  }
  return ul;
}
// A fila das 41 em cada ordem: um quadrado por resposta (✓ certa, ✕ errada), a pergunta escolhida marcada.
function filas(sel, idEscolhida) {
  const caixa = el('div', null, 'fx-filas');
  for (const ordem of ['s', 'entropia', 'ideal']) {
    const linha = el('div', null, 'fx-fila');
    linha.id = `ordem-${ordem}`;
    linha.append(el('span', ORDENS[ordem], 'fx-fila-nome'));
    const qs = el('span', null, 'fx-quadros');
    for (const r of filaDe(sel.respostas, ordem)) {
      const q = el('span', r.errada ? '✕' : '✓', `fx-quadro ${r.errada ? 'fx-errada' : 'fx-certa'}`);
      q.title = `${r.id} · s = ${f(r.s, 1)} · entropia ${f(r.entropia, 2)} · ${r.errada ? 'errada' : 'certa'}`;
      q.dataset.esta = String(r.id === idEscolhida);
      qs.append(q);
    }
    linha.append(qs);
    caixa.append(linha);
  }
  return caixa;
}
// Os intervalos de confiança: um ponto e uma barra por medida, cada grupo na sua escala.
function intervalos(ent, h2) {
  const linhas = [
    ...Object.entries(ent.configuracoes).map(([k, c]) => ({ id: `P-${k}`, rotulo: `P ${CONFIG[k]}`, v: c.ic.P[0], ic: [c.ic.P[1], c.ic.P[2]], de: 0, ate: 1 })),
    { id: 'delta', rotulo: 'Δ P (H1)', v: ent.h1.P.delta, ic: ent.h1.P.ic95, de: -0.4, ate: 0.4 },
    { id: 'G', rotulo: 'G (H2)', v: h2.G, ic: h2.G_ic95, de: -0.4, ate: 0.4 },
  ];
  const L = 440, alto = 22, e0 = 92, d0 = 72;
  const g = sv('svg', { id: 'ic-grafico', viewBox: `0 0 ${L} ${linhas.length * alto + 10}`, role: 'img', class: 'fx-grafico',
    'aria-label': 'Os intervalos de confiança de 95%, pelo bootstrap' });
  linhas.forEach((l, i) => {
    const y = 14 + i * alto, x = v => e0 + (v - l.de) / (l.ate - l.de) * (L - e0 - d0);
    const grupo = sv('g', { 'data-ic': l.id });
    grupo.append(sv('text', { x: 0, y: y + 4, class: 'fx-eixo' }, l.rotulo));
    if (l.de < 0) grupo.append(sv('line', { x1: x(0), x2: x(0), y1: y - 8, y2: y + 8, class: 'fx-zero' }));
    grupo.append(sv('line', { x1: x(l.ic[0]), x2: x(l.ic[1]), y1: y, y2: y, class: 'fx-ic' }), sv('circle', { cx: x(l.v), cy: y, r: 3.5, class: 'fx-ic-ponto' }),
      sv('text', { x: L - d0 + 6, y: y + 4, class: 'fx-eixo' }, `${f(l.ic[0], 2)} a ${f(l.ic[1], 2)}`));
    grupo.append(sv('title', {}, `${l.rotulo}: ${f(l.v)} (IC 95%: ${f(l.ic[0])} a ${f(l.ic[1])})`));
    g.append(grupo);
  });
  return g;
}
function tabelaPRF(ent) {
  const t = el('table', null, 'fx-tabela');
  const cab = el('tr');
  for (const c of ['', 'entregues', 'P (IC 95%)', 'R (IC 95%)', 'F1']) cab.append(el('th', c));
  t.append(cab);
  for (const [k, c] of Object.entries(ent.configuracoes)) {
    const tr = el('tr');
    tr.append(el('th', CONFIG[k]), el('td', String(c.entregues)), el('td', `${f(c.P)} (${f(c.ic.P[1], 2)} a ${f(c.ic.P[2], 2)})`),
      el('td', `${f(c.R)} (${f(c.ic.R[1], 2)} a ${f(c.ic.R[2], 2)})`), el('td', f(c.F1)));
    t.append(tr);
  }
  return t;
}
function blocoCusto(ent, aoMudar) {        // aoMudar(N): o baixar usa o N que está na tela
  const caixa = el('div', null, 'fx-custo');
  const rotulo = el('label', 'Uma resposta errada entregue custa ');
  const entrada = document.createElement('input');
  Object.assign(entrada, { type: 'range', min: 1, max: 10, step: 1, value: 1, id: 'custo-razao' });
  const quanto = el('output', '1');
  rotulo.append(entrada, quanto, el('span', ' resposta(s) certa(s) perdida(s): c_FP = N, c_FN = 1'));
  const tabela = el('table', null, 'fx-tabela');
  tabela.id = 'custo-tabela';
  const melhor = el('p', null, 'fx-custo-melhor');
  melhor.id = 'custo-melhor';
  const desenhar = () => {
    const n = Number(entrada.value), c = custo(ent, n, 1);
    aoMudar?.(n);
    quanto.textContent = String(n);
    const cab = el('tr');
    for (const x of ['', 'FP (erradas)', 'FN (certas perdidas)', 'C = c_FP·FP + c_FN·FN']) cab.append(el('th', x));
    tabela.replaceChildren(cab, ...Object.entries(ent.configuracoes).map(([k, x]) => {
      const tr = el('tr', null, k === c.melhor ? 'fx-melhor' : '');
      tr.append(el('th', CONFIG[k]), el('td', String(x.erros)), el('td', String(ent.comResposta - x.acertos)), el('td', String(c.custos[k])));
      return tr;
    }));
    melhor.textContent = `Menor custo: ${CONFIG[c.melhor]} (C = ${c.custos[c.melhor]}).`;
  };
  entrada.addEventListener('input', desenhar);
  desenhar();
  caixa.append(rotulo, tabela, melhor);
  return caixa;
}
function tabelaRecall(rec) {
  const t = el('table', null, 'fx-tabela');
  const cab = el('tr');
  for (const c of ['', 'recall@1', 'recall@3', 'recall@5', 'recall@10']) cab.append(el('th', c, c === 'recall@5' ? 'fx-destaque' : ''));
  t.append(cab);
  for (const [k, nome] of [['bm25', 'lexical (BM25)'], ['densa', 'densa'], ['hibrida', 'híbrida (RRF)']]) {
    const tr = el('tr');
    tr.append(el('th', nome), ...['@1', '@3', '@5', '@10'].map(n => el('td', f(rec[k][n], 2), n === '@5' ? 'fx-destaque' : '')));
    t.append(tr);
  }
  return t;
}


// --- baixar (22/11, pedido do Daniel): cada gráfico e cada tabela em CSV, XLSX ou PDF ---------------------------------
// `dados()` devolve a tabela do que está desenhado ({colunas, linhas}); `exportar(formato, titulo, tabela)` vem da
// página (flow_3d.js), que manda à API (POST /admin/analytics/exportar) e baixa o arquivo.
function baixar(id, titulo, dados, exportar) {
  const caixa = el('div', null, 'fx-baixar');
  caixa.dataset.baixar = id;
  caixa.setAttribute('role', 'group');
  caixa.setAttribute('aria-label', `Baixar ${titulo}`);
  caixa.append(el('span', 'Baixar', 'fx-baixar-rotulo'));
  for (const formato of ['csv', 'xlsx', 'pdf']) {
    const b = el('button', formato.toUpperCase(), 'fx-botao-baixar');
    b.type = 'button';
    b.dataset.formato = formato;
    b.title = `Baixar "${titulo}" em ${formato.toUpperCase()}`;
    b.addEventListener('click', () => exportar?.(formato, titulo, dados()));
    caixa.append(b);
  }
  return caixa;
}
const arred = (x, casas = 4) => (Number.isFinite(x) ? Math.round(x * 10 ** casas) / 10 ** casas : null);

// --- o tempo de cada chamada (22/11): os 143 s medidos e, ao vivo, a CPU e a memória ----------------------------------
const NOME_CHAMADA = c => (c.execucao === 'sem_base' || c.instrucao === 'sem_base' ? 'o modelo sozinho'
  : c.amostra != null ? (c.amostra < 0 ? 'a resposta' : `amostra ${c.amostra + 1}`) : c.temperatura === 0 ? 'a resposta' : 'amostra');
function linhasDasChamadas(chamadas, aoVivo) {
  let amostra = 0;
  return chamadas.map(c => {
    const nome = aoVivo ? (c.instrucao === 'sem_base' ? 'o modelo sozinho' : c.temperatura === 0 ? 'a resposta' : `amostra ${++amostra}`) : NOME_CHAMADA(c);
    const base = [nome, c.temperatura, c.semente == null ? null : String(c.semente), c.tokens_lidos ?? null,   // a semente é um rótulo arred(c.leitura_s, 2), c.tokens_gerados ?? null,
      arred(c.geracao_s, 2), arred(c.segundos, 2)];
    return aoVivo ? [...base, c.cpu_pct ?? null, c.memoria_mb ?? null] : base;
  });
}
const COLUNAS_CHAMADAS = ['chamada', 'temperatura', 'semente', 'tokens lidos', 'leitura (s)', 'tokens gerados', 'geração (s)', 'total (s)'];
// os inteiros com o ponto do milhar (1.874 tokens); os outros números com duas casas (0,27 s e 75,24 s, alinhados)
const NUMERO = x => (Number.isInteger(x) ? x.toLocaleString('pt-BR') : x.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
function tabela(colunas, linhas, id, formatar = x => (typeof x === 'number' ? NUMERO(x) : x ?? '—')) {
  const t = el('table', null, 'fx-tabela');
  if (id) t.id = id;
  const cab = el('tr');
  for (const c of colunas) cab.append(el('th', c));
  t.append(cab);
  for (const l of linhas) {
    const tr = el('tr');
    l.forEach((x, j) => tr.append(el(j === 0 ? 'th' : 'td', String(formatar(x)))));
    t.append(tr);
  }
  const rolagem = el('div', null, 'fx-rolagem-tabela');
  rolagem.append(t);
  return rolagem;
}
function barraDoTempo(t) {
  const L = 440, A = 34, partes = [['leitura', 'lendo o pedido', t.leitura_s], ['geracao', 'escrevendo', t.geracao_s], ['outros', 'outros', t.outros_s]];
  const g = sv('svg', { id: 'barra-tempo', viewBox: `0 0 ${L} ${A}`, role: 'img', class: 'fx-grafico',
    'aria-label': `Uma pergunta: ${f(t.media_s, 1)} s, ${f(t.leitura_s, 1)} lendo, ${f(t.geracao_s, 1)} escrevendo e ${f(t.outros_s, 1)} em outros` });
  let x = 0;
  for (const [id, nome, s] of partes) {
    const w = s / t.media_s * L;
    const r = sv('rect', { x, y: 0, width: w, height: 20, class: `fx-parte-${id}`, 'data-parte': id });
    r.append(sv('title', {}, `${nome}: ${f(s, 1)} s (${pct(s / t.media_s)})`));
    g.append(r, sv('text', { x: x + 4, y: 32, class: 'fx-eixo' }, `${nome} ${pct(s / t.media_s)}`));
    x += w;
  }
  return g;
}
function cartaoTempo(lin, q, aoVivo, tempo, exportar) {
  const c = el('article', null, 'fx-cartao');
  c.id = 'medidas-tempo';
  c.append(el('h2', 'O tempo de cada chamada'));
  if (tempo) {
    c.append(el('p', `Nas ${tempo.perguntas} perguntas do experimento, cada uma com ${tempo.chamadas_por_pergunta} chamadas ao modelo (o modelo sozinho, a resposta e as 5 amostras), uma pergunta levou em média ${f(tempo.media_s, 1)} s: ${f(tempo.leitura_s, 1)} s lendo o pedido (a instrução, a pergunta e os trechos), ${f(tempo.geracao_s, 1)} s escrevendo a resposta e ${f(tempo.outros_s, 1)} s em outras coisas, quase tudo (${f(tempo.conexao_s, 1)} s) a espera da conexão com o Ollama.`, 'fx-texto'),
      el('p', `A leitura é ${f(tempo.leitura_s, 1)} ÷ ${f(tempo.media_s, 1)} = ${pct(tempo.fracao_leitura)} do tempo. Medido nas chamadas gravadas: o Ollama mede a leitura (prompt_eval_duration) e a escrita (eval_duration) de cada uma.`, 'fx-conta'),
      barraDoTempo(tempo),
      baixar('tempo-media', 'O tempo médio de uma pergunta no experimento', () => ({ colunas: ['parte', 'segundos por pergunta', 'fração do tempo'],
        linhas: [['leitura do pedido', arred(tempo.leitura_s, 2), arred(tempo.fracao_leitura)], ['escrita da resposta', arred(tempo.geracao_s, 2), arred(tempo.geracao_s / tempo.media_s)],
          ['outros (a conexão)', arred(tempo.outros_s, 2), arred(tempo.outros_s / tempo.media_s)], ['total', arred(tempo.media_s, 2), 1]] }), exportar));
  } else c.append(el('p', 'Carregando o tempo do experimento…', 'fx-nota'));
  let chamadas = null, titulo = '', vivo = false;
  if (aoVivo) {
    chamadas = aoVivo.chamadas;
    vivo = true;
    titulo = `As chamadas da consulta nº ${aoVivo.consulta.id}`;
  } else if (q) {
    chamadas = q.chamadas.filter(x => x.segundos != null);
    titulo = `As chamadas da ${q.id} no experimento`;
  }
  if (chamadas?.length) {
    const colunas = vivo ? [...COLUNAS_CHAMADAS, 'CPU (% da máquina)', 'memória do Ollama (MB)'] : COLUNAS_CHAMADAS;
    const linhas = linhasDasChamadas(chamadas, vivo);
    const soma = j => linhas.reduce((s, l) => s + (Number(l[j]) || 0), 0);
    const r = chamadas.find(x => (x.execucao || x.instrucao) === 'rag' && x.temperatura === 0) || chamadas[0];
    c.append(el('h3', titulo), tabela(colunas, linhas, 'tempo-chamadas'),
      el('p', `Somando: ${f(soma(7), 1)} s, ${f(soma(4), 1)} s lendo e ${f(soma(6), 1)} s escrevendo.${r.tokens_lidos && r.leitura_s ? ` Na resposta, ${Number(r.tokens_lidos).toLocaleString('pt-BR')} tokens lidos em ${f(r.leitura_s, 1)} s = ${f(r.tokens_lidos / r.leitura_s, 1)} tokens por segundo.` : ''}`, 'fx-conta'));
    if (vivo && chamadas.every(x => x.cpu_pct == null)) c.append(el('p', 'A CPU e a memória não foram medidas nesta consulta (o modo demonstração não chama o modelo, ou ela é de antes de 22/11).', 'fx-nota'));
    c.append(baixar('tempo-chamadas', titulo, () => ({ colunas, linhas }), exportar));
  }
  return c;
}

// --- as equações e os algoritmos registrados ------------------------------------------------------------------------
function cartaoEquacoes(lin) {
  const c = el('article', null, 'fx-cartao');
  c.id = 'medidas-equacoes';
  const tau = f(lin.parametros.tau, 1);
  const eqs = [
    ['Entropia de Shannon (Equação 2)', 'H = −Σ p · ln p', 'p é a fração das 5 amostras com o mesmo texto; 0 quando todas escrevem igual.'],
    ['Entropia semântica (Equação 3)', 'a mesma conta, sobre os valores que a Lastrea leu', '"2 dias úteis" e "dois dias úteis" contam como o mesmo valor.'],
    ['Escore de consistência (Equação 4)', 's = amostras que repetem a resposta ÷ 5', `a resposta é entregue se s ≥ τ = ${tau}.`],
    ['Precisão, revocação e F1 (Equação 5)', 'P = certas ÷ entregues; R = certas ÷ com resposta na base; F1 = 2PR ÷ (P + R)', 'F1 cai se uma das duas cai.'],
    ['Risco e AURC (Equação 6)', 'r(k) = erradas entre as k primeiras ÷ k; AURC = média de r(k), k = 1…n', 'AURC* é o da fila ideal; ε, a taxa de erro, é o do acaso.'],
    ['Ganho', 'G = (ε − AURC) ÷ (ε − AURC*)', '0 é o acaso; 1, a fila ideal.'],
    ['Custo da decisão (Equação 7)', 'C = c_FP · FP + c_FN · FN', 'FP: erradas entregues; FN: certas que ficaram sem entregar.'],
    ['Fusão das buscas (RRF)', 'nota = 1 ÷ (60 + posição no BM25) + 1 ÷ (60 + posição na densa)', 'um trecho bem colocado nas duas sobe.'],
    ['Tempo de uma pergunta', 'T = leitura + geração + outros', 'a leitura cresce com o número de tokens do pedido.'],
  ];
  const lista = el('dl', null, 'fx-equacoes');
  for (const [nome, formula, nota] of eqs) {
    const dd = el('dd');
    dd.append(el('span', formula, 'fx-formula'), el('span', nota, 'fx-nota-eq'));
    lista.append(el('dt', nome), dd);
  }
  c.append(el('h2', 'As equações'), lista);
  return c;
}
function cartaoAlgoritmos(estado, exportar) {
  const c = el('article', null, 'fx-cartao');
  c.id = 'medidas-algoritmos';
  const linhas = [...Object.entries(estado?.buscas || {}).map(([n, d]) => ['busca', n, d]),
    ...Object.entries(estado?.controles || {}).map(([n, d]) => ['controle', n, d])];
  c.append(el('h2', 'Os algoritmos registrados'), el('p', 'As buscas e os controles que a Lastrea tem, com o que cada um faz.', 'fx-texto'),
    tabela(['tipo', 'nome', 'o que faz'], linhas, 'algoritmos-registrados'),
    baixar('algoritmos', 'Os algoritmos registrados', () => ({ colunas: ['tipo', 'nome', 'o que faz'], linhas }), exportar));
  return c;
}

// Desenha a visão inteira em `alvo` (#medidas), com a pergunta `idEscolhida` (do gabarito) marcada. `extra`: o estado
// da API (os algoritmos), o tempo medido do experimento (GET /admin/analytics/tempo) e a função que baixa os arquivos.
export function desenharMedidas(alvo, lin, idEscolhida, aoVivo = null, { estado = null, tempo = null, exportar = null } = {}) {
  const sel = seletiva(lin), ent = entrega(lin), h2 = sel.oficial, tau = lin.parametros.tau;
  const q = lin.perguntas.find(x => x.id === idEscolhida);

  const c1 = el('article', null, 'fx-cartao');
  c1.id = 'medidas-pergunta';
  c1.append(el('h2', 'A pergunta'));
  let dAmostras = null;
  if (aoVivo) {                                     // a consulta do chat: as amostras dela (a rota), não as gravadas
    dAmostras = aoVivo.amostras;
    c1.append(el('p', `Consulta nº ${aoVivo.consulta.id} · ${aoVivo.consulta.pergunta}`, 'fx-pergunta'), ...desenharAmostras(dAmostras));
  } else if (q) {
    const d = daPergunta(q);
    dAmostras = amostrasDoExperimento(q, tau);
    c1.append(el('p', `${d.id} · ${d.pergunta}`, 'fx-pergunta'), ficha([
      ['Entropia de Shannon', `${f(d.shannon)} nat, sobre o texto literal (Equação 2)`],
      ['Entropia semântica', `${f(d.semantica)} nat, sobre os valores (Equação 3)`],
      ['Escore s', `${f(d.s, 1)}: ${Math.round(d.s * 5)} de 5 amostras repetem a resposta`],
    ]), ...desenharAmostras(dAmostras));
  } else c1.append(el('p', 'Escolha uma pergunta do gabarito no ato Experimento, ou uma consulta no ato Ao vivo.', 'fx-nota'));
  c1.append(el('p', 'A entropia diz quanto as amostras se espalham entre si; o escore s diz se elas confirmam a resposta que seria entregue.', 'fx-nota'));
  if (dAmostras?.amostras?.length) {
    c1.append(baixar('amostras', `As amostras da ${aoVivo ? `consulta nº ${aoVivo.consulta.id}` : idEscolhida}`, () => ({
      colunas: ['amostra', 'semente', 'temperatura', 'o modelo escreveu', 'a Lastrea leu', 'repete a resposta?'],
      linhas: dAmostras.amostras.map(a => [a.n, a.semente, a.temperatura, a.texto, valorLegivel(a.valor), a.repete ? 'sim' : 'não']) }), exportar));
  }

  const c2 = el('article', null, 'fx-cartao');
  c2.id = 'medidas-seletiva';
  const pos = naOrdem(sel, idEscolhida);
  const onde = !q ? '' : pos ? `A ${idEscolhida} é a ${pos.posicao}ª de ${pos.de} na fila pela consistência (marcada).`
    : `A ${idEscolhida} não está entre as ${sel.n}: ${q.conjunto !== 'teste' ? `é do conjunto de ${q.conjunto === 'validacao' ? 'validação' : q.conjunto}` : 'a validação a barrou (ou o modelo se absteve)'}.`;
  const S = sel.ordens.s, A0 = sel.ordens.aleatoria, I0 = sel.ordens.ideal;
  c2.append(el('h2', 'Predição seletiva'),
    el('p', `Cada uma das ${sel.n} respostas do teste que passaram na validação tem uma nota s. Imagine as ${sel.n} numa fila, da nota mais alta para a mais baixa: a Lastrea entrega só as primeiras. Se a nota é boa, as erradas ficam no fim da fila, e quem é entregue quase não erra.`, 'fx-texto'),
    el('p', 'Como ler o gráfico: embaixo, quanto da fila foi entregue; à esquerda, quantas das entregues estão erradas (o risco). Quanto mais baixa a linha, melhor. Verde: a fila ideal, com as certas na frente; cinza: a fila sorteada (o acaso); azul: a fila pela nota s.', 'fx-texto'),
    curva(sel), legenda(sel),
    baixar('curva', `Risco e cobertura das ${sel.n} respostas validadas`, () => ({
      colunas: ['cobertura', ...Object.keys(sel.ordens).map(o => `risco, ordem ${ORDENS[o]}`)],
      linhas: S.r.map((_, i) => [arred((i + 1) / sel.n), ...Object.values(sel.ordens).map(o => arred(o.r[i]))]) }), exportar),
    el('p', `O AURC é a altura média da linha: o risco médio, somando todos os tamanhos de fila; quanto menor, melhor. Pela nota s, ${f(S.aurc)}; pelo acaso, ${f(A0.aurc)}; na fila ideal, ${f(I0.aurc)}. O ganho G diz onde a nota fica entre o acaso (0) e o ideal (1): G = (${f(A0.aurc)} − ${f(S.aurc)}) ÷ (${f(A0.aurc)} − ${f(I0.aurc)}) = ${f(S.G)}. Com a margem de incerteza (de ${f(h2.G_ic95[0])} a ${f(h2.G_ic95[1])}) e o p = ${f(h2.p_permutacao)}, não dá para dizer que a nota s ordena melhor que o acaso nesta base.`, 'fx-texto'),
    ficha([['Taxa de erro ε', `${f(sel.eps)}: o AURC da ordem aleatória`], ['AURC', `AURC = ${f(sel.ordens.s.aurc)} (pela consistência)`],
      ['AURC*', `AURC* = ${f(sel.ordens.ideal.aurc)} (a ordem ideal)`],
      ['Ganho', `G = ${f(sel.ordens.s.G)}: 0 é o acaso, 1 é a ordem ideal (IC 95%: ${f(h2.G_ic95[0])} a ${f(h2.G_ic95[1])}; p = ${f(h2.p_permutacao)}, permutação)`],
      ['O ponto de τ', `cobertura ${pct(sel.tau.cobertura)}, risco ${pct(sel.tau.risco)}`]]),
    el('p', onde, 'fx-nota'), filas(sel, idEscolhida),
    baixar('filas', `As filas das ${sel.n} respostas`, () => ({ colunas: ['ordem', 'posição', 'pergunta', 's', 'entropia semântica', 'certa?'],
      linhas: ['s', 'entropia', 'ideal'].flatMap(o => filaDe(sel.respostas, o).map((r, i) => [ORDENS[o], i + 1, r.id, r.s, arred(r.entropia), r.errada ? 'não' : 'sim'])) }), exportar));

  const c3 = el('article', null, 'fx-cartao');
  c3.id = 'medidas-entrega';
  const h1 = ent.h1.P;
  let razao = 1;
  c3.append(el('h2', 'A entrega: as cinco configurações'),
    el('p', `Precisão: das respostas entregues, quantas estavam certas. Revocação: das perguntas que tinham resposta na base, quantas receberam a resposta certa. F1 equilibra as duas. As ${ent.n} perguntas do teste, ${ent.comResposta} com resposta na base: P = certas ÷ entregues; R = certas ÷ ${ent.comResposta}; F1 = 2PR ÷ (P + R).`, 'fx-texto'),
    tabelaPRF(ent),
    baixar('prf', 'Precisão, revocação e F1 das cinco configurações', () => ({
      colunas: ['configuração', 'entregues', 'acertos', 'erros', 'P', 'P IC inferior', 'P IC superior', 'R', 'R IC inferior', 'R IC superior', 'F1'],
      linhas: Object.entries(ent.configuracoes).map(([k, c]) => [CONFIG[k], c.entregues, c.acertos, c.erros, arred(c.P), arred(c.ic.P[1]), arred(c.ic.P[2]), arred(c.R), arred(c.ic.R[1]), arred(c.ic.R[2]), arred(c.F1)]) }), exportar),
    el('p', `O IC 95% é a margem de incerteza: com só ${ent.n} perguntas, outras perguntas dariam números um pouco diferentes. Ele vem do bootstrap: sortear ${ent.n} perguntas do teste com reposição, como tirar bolas de uma urna e devolvê-las, recalcular e repetir ${B.toLocaleString('pt-BR')} vezes. O Δ é a diferença entre duas configurações, pergunta a pergunta; o p é a chance de ver uma diferença desse tamanho só por acaso, se os portões não fizessem nada.`, 'fx-texto'),
    ficha([['H1: RAG+C+V contra RAG', `Δ = ${f(h1.delta)} na precisão (IC 95%: ${f(h1.ic95[0])} a ${f(h1.ic95[1])}; p = ${f(h1.p_unilateral)}, unilateral)`],
      ['Revocação', `Δ = ${f(ent.h1.R.delta)}: o custo dos portões`],
      ['IC 95% e bootstrap', `B = ${B.toLocaleString('pt-BR')} reamostras das ${ent.n} perguntas, com reposição; o IC são os percentis 2,5 e 97,5`]]),
    intervalos(ent, h2),
    baixar('ic', 'Os intervalos de confiança de 95%', () => ({ colunas: ['medida', 'valor', 'IC inferior', 'IC superior'],
      linhas: [...Object.entries(ent.configuracoes).map(([k, c]) => [`P ${CONFIG[k]}`, arred(c.ic.P[0]), arred(c.ic.P[1]), arred(c.ic.P[2])]),
        ['Δ P (H1)', arred(ent.h1.P.delta), arred(ent.h1.P.ic95[0]), arred(ent.h1.P.ic95[1])], ['G (H2)', arred(h2.G), arred(h2.G_ic95[0]), arred(h2.G_ic95[1])]] }), exportar),
    el('h3', 'O custo da decisão de entregar'),
    el('p', 'Põe na balança os dois erros: entregar uma resposta errada (c_FP) e deixar de entregar uma certa (c_FN). Mexa no controle e veja qual configuração sai mais barata.', 'fx-texto'),
    blocoCusto(ent, n => { razao = n; }),
    baixar('custo', 'O custo da decisão de entregar', () => {
      const cc = custo(ent, razao, 1);
      return { colunas: ['configuração', 'c_FP', 'c_FN', 'FP (erradas)', 'FN (certas perdidas)', 'C'],
        linhas: Object.entries(ent.configuracoes).map(([k, x]) => [CONFIG[k], razao, 1, x.erros, ent.comResposta - x.acertos, cc.custos[k]]) };
    }, exportar),
    el('h3', 'As três buscas: recall@k'),
    el('p', `Em quantas das ${ent.recuperacao.n_perguntas} perguntas com resposta o trecho certo ficou entre os k primeiros; o modelo lê os 5 primeiros (recall@5).`, 'fx-nota'),
    tabelaRecall(ent.recuperacao),
    baixar('recall', 'O recall@k das três buscas', () => ({ colunas: ['busca', 'recall@1', 'recall@3', 'recall@5', 'recall@10'],
      linhas: [['bm25', 'lexical (BM25)'], ['densa', 'densa'], ['hibrida', 'híbrida (RRF)']].map(([k, nome]) => [nome, ...['@1', '@3', '@5', '@10'].map(n => arred(ent.recuperacao[k][n]))]) }), exportar));

  alvo.replaceChildren(c1, cartaoTempo(lin, q, aoVivo, tempo, exportar), c2, c3, cartaoEquacoes(lin), cartaoAlgoritmos(estado, exportar));
}
