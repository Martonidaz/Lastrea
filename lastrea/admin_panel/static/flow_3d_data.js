// Os dados do Fluxo da Lastrea (academic/docs/31 e 33, etapa 4), sem tocar na página: monta a consulta, do
// experimento (lineage.json) ou do registro, e as peças da visão geral. Tudo aqui é cálculo; nada desenha.

// Cada controle vira os portões que a tela mostra; um controle novo entra com o próprio nome (doc 31, seção 10).
export const PORTOES = { validacao: ['V1', 'V2', 'V3'], consistencia: ['C'], papel: ['P'] };
const PRECISA_AMOSTRAS = new Set(['consistencia']);       // a ordem do respond.py: estes rodam por último
export const ICONE = { aceso: '●', entregue: '✓', barrada: '!', erro: '✕', fora: '–', 'nao-rodou': '–' };
// O verbo de cada peça acesa (decisão do Daniel, 20/11): o que ela fez nesta consulta. As camadas vão no particípio:
// já estavam prontas, feitas uma vez quando as fontes mudam; a consulta só lê o índice da Serving.
const VERBO = { chat: 'recebeu', api: 'conferiu', fila: 'esperou', bm25: 'buscou', densa: 'buscou', rrf: 'fundiu', contexto: 'montou',
  gulosa: 'respondeu', amostras: 'responderam', registro: 'gravou', serving: 'consultada', gold: 'consolidada', silver: 'padronizada', bronze: 'convertida',
  landing: 'extraída' };
const FUNCAO = { serving: 'o índice de busca', gold: 'os trechos aprovados', silver: 'os trechos padronizados', bronze: 'o texto e a procedência',
  landing: 'os arquivos originais' };      // como o painel as descreve (panel.js, CAMADAS)
export const PALAVRA = { aceso: 'passou', entregue: 'entregue', barrada: 'barrada', erro: 'erro', fora: 'fora da variante', 'nao-rodou': 'não rodou' };
const TITULO = {
  chat: 'Chat (Open WebUI)', api: 'API da Lastrea', fila: 'Fila', bm25: 'Busca lexical (BM25)', densa: 'Busca densa (vetores)',
  rrf: 'Busca híbrida (RRF)', contexto: 'Contexto',
  V1: 'V1 · formato do valor', V2: 'V2 · a citação existe', V3: 'V3 · o valor no trecho citado', C: 'C · consistência', P: 'P · papel do valor',
  resposta: 'Resposta', registro: 'Registro', serving: 'Serving', gold: 'Gold', silver: 'Silver', bronze: 'Bronze', landing: 'Landing',
};
// O motivo, como o painel escreve (panel.js, MOTIVO): o que aconteceu e em que portão.
const MOTIVO = {
  nao_consta: 'Sem base: o modelo não achou a resposta nos trechos', falha_tecnica: 'Falha técnica: a resposta veio cortada ou fora do formato',
  'validacao:formato': 'Barrada na validação (V1): o valor não está no formato pedido',
  'validacao:citacao_inexistente': 'Barrada na validação (V2): citou um trecho que não existe',
  'validacao:sem_ancoragem': 'Barrada na validação (V3): o valor não está no trecho citado',
  'validacao:nao_conferida': 'Barrada na validação (V3): não deu para conferir o valor no trecho',
  consistencia: 'Barrada na consistência (C): as amostras discordaram da resposta',
};
const MOTIVO_V = { V1: 'formato', V2: 'citacao_inexistente', V3: 'sem_ancoragem' };
export const SEM_LASTRO = 'resposta sem lastro: o modelo respondeu com o que sabe, e nada a liga a uma fonte';

export function nomeMotivo(m) {
  if (!m) return '';
  if (MOTIVO[m]) return MOTIVO[m];
  if (m.startsWith('papel')) return 'Barrada no papel do valor (P)' + (m.includes(':') ? `: ${m.split(':')[1].replace(/_/g, ' ')}` : '');
  return m;
}

// A combinação do experimento que cada variante do chat repete (lastrea/tests/test_system.py, CONJUNTOS): B0 é o
// modelo sozinho; G0, a RAG; G1, a RAG+V; A1, a RAG+C; A3, a RAG+C+V. A RAG+C+V+P não existe no experimento.
export function codigoDoExperimento(v) {
  if (v.livre) return null;                   // a Lastrea (automático), 21/11, não é do experimento
  if (v.busca == null) return 'B0';
  if (v.busca !== 'hibrida') return null;
  return { '': 'G0', validacao: 'G1', consistencia: 'A1', 'consistencia+validacao': 'A3' }[[...v.controles].sort().join('+')] || null;
}

function emOrdem(controles) {        // como o respond.py roda: os sem amostras, depois os com amostras
  return [...controles.filter(c => !PRECISA_AMOSTRAS.has(c)), ...controles.filter(c => PRECISA_AMOSTRAS.has(c))];
}
const fonteDe = id => String(id).split(':')[0];          // "TD:s13.1" é da fonte "TD"
// "9h30 ×4 · 13h do 1º dia útil após ×1": as respostas das amostras, das mais repetidas às menos
function contagem(respostas) {
  const n = new Map();
  for (const r of respostas) n.set(r || '(vazia)', (n.get(r || '(vazia)') || 0) + 1);
  return [...n].sort((a, b) => b[1] - a[1]).map(([r, k]) => `${r} ×${k}`).join(' · ');
}

// Os portões da variante, na ordem em que rodam, com o resultado de cada um. Depois de um que barrou, os seguintes
// não rodam; numa abstenção do modelo, nenhum roda. `ler(controle, nome)` devolve {estado, medida, limiar}.
function portoes(v, respondeu, ler) {
  const lista = [];
  let parou = !respondeu;
  for (const controle of emOrdem(v.controles)) {
    for (const nome of PORTOES[controle] || [controle]) {
      const g = parou ? { estado: 'nao-rodou' } : ler(controle, nome);
      lista.push({ nome, controle, ...g });
      if (g.estado === 'barrou') parou = true;
    }
  }
  return lista;
}

// --- o ato 1: o experimento -------------------------------------------------------------------------------------
export function deExperimento(linhagem, perguntaId, varianteId, estado) {
  const q = linhagem.perguntas.find(x => x.id === perguntaId);
  const v = estado.variantes.find(x => x.id === varianteId);
  const codigo = codigoDoExperimento(v);
  const tau = linhagem.parametros.tau;
  const sozinho = codigo === 'B0';
  const chamadas = q.chamadas.filter(c => sozinho ? c.execucao === 'sem_base'
    : c.execucao === 'rag' && (c.amostra < 0 || v.controles.includes('consistencia')));
  const primeira = chamadas.find(c => c.amostra < 0);
  const respondeu = primeira.status === 'RESPONDE';
  const lista = sozinho ? [] : portoes(v, respondeu, (controle, nome) => {
    if (controle === 'validacao') {
      const r = q.validacao[nome];
      const est = r === 'ok' ? 'aprovou' : r === 'falhou' ? 'barrou' : r === 'nao_se_aplica' ? 'nao-se-aplica' : 'nao-rodou';
      return { estado: est, medida: nome === 'V3' ? (q.validacao.valores_no_citado || []).join(', ') : null };
    }
    if (controle === 'consistencia') return { estado: q.consistencia.s >= tau ? 'aprovou' : 'barrou', medida: q.consistencia.s, limiar: tau };
    return { estado: 'nao-rodou', medida: 'não registrado no experimento' };
  });
  const barrou = lista.find(g => g.estado === 'barrou');
  const motivo = !respondeu ? 'nao_consta' : barrou ? (barrou.controle === 'validacao' ? `validacao:${MOTIVO_V[barrou.nome]}` : barrou.controle) : null;
  const citado = !sozinho && respondeu && q.validacao.citado ? q.validacao.citado : null;
  const naBusca = citado && q.busca.hibrida.find(h => h.id === citado.id);
  return {
    ato: 'experimento', id: q.id, em: primeira.em,
    pergunta: q.pergunta, tipo: q.tipo,
    variante: { id: v.id, nome: v.nome, busca: v.busca, controles: v.controles },
    decisao: {
      entregou: codigo ? q.decisao.entrega[codigo] : null,
      valor: respondeu ? primeira.resposta : null, motivo,
      explicacao: sozinho && respondeu ? SEM_LASTRO : nomeMotivo(motivo),
    },
    busca: sozinho ? null : { termos: q.busca.termos, bm25: q.busca.bm25, densa: q.busca.densa, hibrida: q.busca.hibrida,
      rrf_k: linhagem.parametros.rrf_k },
    contexto: sozinho ? [] : q.contexto.map(t => ({ id: t.id, rotulo: t.rotulo, papel: t.papel, fonte: fonteDe(t.id) })),
    chamadas, nChamadas: chamadas.length,
    // a gulosa (T = 0) é a resposta; as amostras (T = 0,7) só servem ao C (respond.py: SEMENTE, TEMPERATURA)
    gulosa: { valor: primeira.resposta, temperatura: primeira.temperatura, semente: primeira.semente },
    amostras: { n: chamadas.filter(c => c.amostra >= 0).length || estado.parametros.amostras,
      temperatura: chamadas.find(c => c.amostra >= 0)?.temperatura ?? estado.parametros.temperatura_amostras,
      respostas: chamadas.some(c => c.amostra >= 0) ? chamadas.filter(c => c.amostra >= 0).map(c => c.resposta) : null },
    portoes: lista,
    citacao: citado ? { id: citado.id, rotulo: citado.rotulo, fonte: fonteDe(citado.id), pos: naBusca?.pos ?? null,
      pos_bm25: naBusca?.pos_bm25 ?? null, pos_densa: naBusca?.pos_densa ?? null } : null,
    execucao: null,
  };
}

// --- o ato 2: uma consulta do registro (GET /admin/consultas/{id}) e o analítico dela (ou null) ----------------
export function deRegistro(d, analitico, estado) {
  const v = estado.variantes.find(x => x.id === d.variante)
    || { id: d.variante, nome: d.variante, busca: (d.busca || []).length ? 'hibrida' : null, controles: Object.keys(d.controles || {}) };
  const respondeu = !['nao_consta', 'falha_tecnica'].includes(d.motivo);
  const lista = v.busca == null ? [] : portoes(v, respondeu, (controle, nome) => {
    const r = (d.controles || {})[controle];
    if (!r) return { estado: 'nao-rodou' };
    if (controle === 'validacao' && !r.aprovou) {           // a regra que falhou barra; as de antes aprovaram
      const falhou = (r.violacoes || [])[0]?.regra || 'V3';
      return { estado: nome === falhou ? 'barrou' : nome < falhou ? 'aprovou' : 'nao-rodou' };
    }
    return { estado: r.aprovou ? 'aprovou' : 'barrou', medida: r.s ?? null, limiar: controle === 'consistencia' ? estado.parametros.tau : null };
  });
  const c = d.citado;
  return {
    ato: 'ao-vivo', id: d.id, em: d.em,
    pergunta: d.pergunta, tipo: d.tipo,
    variante: { id: v.id, nome: v.nome, busca: v.busca, controles: v.controles },
    decisao: { entregou: !!d.entregou, valor: d.resposta ?? d.barrado ?? null, motivo: d.motivo,
      explicacao: v.busca == null && d.entregou ? SEM_LASTRO : d.explicacao || nomeMotivo(d.motivo) },
    busca: analitico && analitico.hibrida ? { termos: analitico.termos, bm25: analitico.bm25, densa: analitico.densa, hibrida: analitico.hibrida }
      : (d.busca || []).length ? { hibrida: d.busca.map((id, i) => ({ id, pos: i + 1 })) } : null,
    contexto: (d.contexto || []).map(t => ({ id: t.id, rotulo: t.rotulo, papel: t.papel, fonte: t.fonte || fonteDe(t.id) })),
    chamadas: analitico ? analitico.chamadas || [] : [], nChamadas: d.chamadas,
    // a gulosa é a chamada com T = 0 (respond.py); as amostras, as outras, quando o analítico as gravou
    gulosa: { valor: d.resposta ?? d.barrado ?? null, temperatura: 0, semente: (analitico?.chamadas || []).find(x => x.temperatura === 0)?.semente ?? null },
    amostras: amostrasDoAnalitico(analitico, estado),
    portoes: lista,
    citacao: c ? { id: c.id, rotulo: c.rotulo, fonte: c.fonte || fonteDe(c.id), pos: c.pos_busca ?? null } : null,
    execucao: d.execucao || null,
  };
}

function amostrasDoAnalitico(analitico, estado) {
  const lista = (analitico?.chamadas || []).filter(x => x.temperatura > 0);
  const resposta = x => { try { return JSON.parse(x.conteudo).resposta; } catch (e) { return null; } };
  return { n: lista.length || estado.parametros.amostras, temperatura: lista[0]?.temperatura ?? estado.parametros.temperatura_amostras,
    respostas: lista.length ? lista.map(resposta) : null };
}

// --- a visão geral: uma peça por passo do caminho e por camada da linhagem (doc 31, seções 4.1 e 4.2) -----------
// No = {id, titulo, camada, estado, detalhe, origem, palavra}; o estado é um de ICONE.
export function nosDaVisaoGeral(c, estado) {
  const origem = c.ato === 'experimento' ? 'no experimento' : 'desta consulta';
  const comBusca = c.variante.busca != null;
  const nos = [];
  const no = (id, camada, est, detalhe, palavra) => nos.push({ id, titulo: TITULO[id] || id, camada, estado: est, detalhe, origem,
    palavra: palavra || (est === 'aceso' && VERBO[id]) || PALAVRA[est] });
  no('chat', 'chat', 'aceso', c.ato === 'experimento' ? 'pergunta do gabarito, feita ao modelo em 15/10/2026' : 'a mensagem que chegou do Open WebUI');
  no('api', 'api', 'aceso', `a variante ${c.variante.nome}`);
  if (c.ato === 'experimento') no('fila', 'api', 'nao-rodou', 'o experimento não passou pela fila', 'sem fila no experimento');
  else no('fila', 'api', 'aceso', c.execucao?.fila_s != null ? `espera estimada de ${c.execucao.fila_s} s` : 'a consulta entrou na vez dela');
  // as duas buscas rodam juntas (lado a lado na cena) e a híbrida funde as duas listas (doc 31, seção 4.1; 20/11)
  const usa = t => c.variante.busca === t || c.variante.busca === 'hibrida';
  const cit = c.citacao, k = c.busca?.rrf_k ?? estado.parametros.rrf_k;
  const naLista = (pos, onde) => cit && pos != null ? `; o trecho citado (${cit.id}) ficou em ${pos}º ${onde}` : '';
  no('bm25', 'busca', usa('bm25') ? 'aceso' : 'fora', usa('bm25') ? `por palavras, no índice da Serving${naLista(cit?.pos_bm25, 'nesta lista')}` : 'esta variante não busca');
  no('densa', 'busca', usa('densa') ? 'aceso' : 'fora', usa('densa') ? `por significado (vetores do ${estado.parametros.embeddings}), no índice da Serving${naLista(cit?.pos_densa, 'nesta lista')}` : 'esta variante não busca');
  no('rrf', 'busca', c.variante.busca === 'hibrida' ? 'aceso' : 'fora', c.variante.busca === 'hibrida'
    ? `funde as duas listas: cada trecho soma 1/(${k != null ? k : 'k'} + posição) em cada uma${naLista(cit?.pos, 'na lista fundida')}` : 'esta variante não funde buscas');
  no('contexto', 'busca', comBusca ? 'aceso' : 'fora', comBusca ? `${c.contexto.length} trechos (${c.contexto.map(t => t.rotulo).join(', ')})` : 'nenhum trecho');
  // a gulosa (T = 0): a resposta do modelo, o G do RAG (21/11)
  const absteve = c.decisao.motivo === 'nao_consta', gl = c.gulosa;
  nos.push({ id: 'gulosa', titulo: `Gulosa (T = ${num(gl.temperatura ?? 0)})`, camada: 'modelo', estado: 'aceso', origem,
    detalhe: absteve ? 'o modelo disse que não consta nos trechos'
      : `a resposta gulosa: ${gl.valor}${gl.semente != null ? `, semente ${gl.semente}` : ''}; o modelo escolhe sempre a palavra mais provável`,
    palavra: absteve ? 'absteve-se' : VERBO.gulosa });
  // os portões, na ordem em que rodam (os que olham só a gulosa, depois os que precisam das amostras); as amostras,
  // logo antes do primeiro que precisa delas: só são sorteadas se os de antes aprovaram (respond.py)
  const daVariante = new Map(c.portoes.map(g => [g.nome, g]));
  const usaAmostras = c.variante.controles.some(ct => PRECISA_AMOSTRAS.has(ct));
  const am = c.amostras;
  for (const controle of emOrdem([...new Set(estado.variantes.flatMap(v => v.controles))])) {
    if (PRECISA_AMOSTRAS.has(controle) && !nos.some(n => n.id === 'amostras')) {
      const rodou = usaAmostras && daVariante.get((PORTOES[controle] || [controle])[0])?.estado !== 'nao-rodou';
      nos.push({ id: 'amostras', titulo: `${am.n} amostras (T = ${num(am.temperatura)})`, camada: 'modelo', origem,
        estado: !usaAmostras ? 'fora' : rodou ? 'aceso' : 'nao-rodou',
        detalhe: !usaAmostras ? 'a variante não usa as amostras' : !rodou ? 'não sorteadas: um portão de antes barrou'
          : `o modelo sorteia entre as palavras prováveis, ${am.n} vezes${am.respostas ? `: ${contagem(am.respostas)}` : ''}`,
        palavra: !usaAmostras ? PALAVRA.fora : rodou ? VERBO.amostras : PALAVRA['nao-rodou'] });
    }
    for (const nome of PORTOES[controle] || [controle]) {
      const g = daVariante.get(nome);
      if (!g) { no(nome, 'portao', 'fora', 'a variante não usa este portão'); continue; }
      const est = { aprovou: 'entregue', barrou: 'barrada', 'nao-se-aplica': 'nao-rodou' }[g.estado] || 'nao-rodou';
      const palavra = { aprovou: 'aprovou', barrou: 'barrou', 'nao-se-aplica': 'não se aplica' }[g.estado];
      const repetem = controle === 'consistencia' && typeof g.medida === 'number' ? `${Math.round(g.medida * am.n)} de ${am.n} amostras repetem a gulosa: ` : '';
      const medida = g.limiar != null ? `${repetem}s = ${num(g.medida)} e τ = ${num(g.limiar)}` : g.medida ? String(g.medida) : '';
      no(nome, 'portao', est, medida, palavra);
    }
  }
  const d = c.decisao;
  const estResposta = d.entregou ? 'entregue' : d.motivo === 'nao_consta' ? 'aceso' : d.motivo === 'falha_tecnica' ? 'erro' : 'barrada';
  no('resposta', 'entrega', estResposta, d.entregou ? (comBusca ? `entregou ${d.valor}` : `entregou ${d.valor}: ${SEM_LASTRO}`) : nomeMotivo(d.motivo),
    estResposta === 'aceso' ? 'absteve-se' : null);
  no('registro', 'entrega', 'aceso', c.ato === 'experimento' ? 'gravada no lineage.json' : `consulta nº ${c.id}`);
  // a linhagem, de cima para baixo: a Serving, a única camada de consumo (a busca procura nela e o contexto sai dela;
  // é feita da Gold), até a Landing
  const antes = 'feita antes, uma vez, quando as fontes mudam';
  no('serving', 'serving', comBusca ? 'aceso' : 'fora', comBusca ? `a camada de consumo: ${FUNCAO.serving} (BM25 e vetores do ${estado.parametros.embeddings}), ${antes}; a consulta só lê o índice` : 'sem lastro');
  for (const camada of ['gold', 'silver', 'bronze', 'landing']) no(camada, camada, comBusca ? 'aceso' : 'fora', comBusca ? `${FUNCAO[camada]}, ${antes}` : 'sem lastro');
  const lidas = new Set(c.contexto.map(t => t.fonte));
  for (const f of estado.fontes) {
    const est = !comBusca ? 'fora' : lidas.has(f.fonte) ? 'aceso' : 'nao-rodou';
    const detalhe = c.citacao?.fonte === f.fonte ? `${f.nome}: o trecho citado vem daqui` : f.nome;
    nos.push({ id: `fonte:${f.fonte}`, titulo: f.fonte, camada: 'fonte', estado: est, detalhe, origem,
      palavra: { 'nao-rodou': 'não lida', aceso: 'lida' }[est] || PALAVRA[est] });
  }
  return nos;
}

// --- a cena limpa (22/11, decisão do Daniel: "agrupar e recolher") ----------------------------------------------
// A cena mostra 10 peças em vez de 25: as três buscas numa só, os portões V1 a V3 (e o P) na Validação, as amostras e o
// C na Consistência, e as camadas e as fontes recolhidas na Base de dados. As peças de cada grupo continuam no resumo
// e no cartão da peça, cada uma com o estado dela.
export const GRUPOS = [
  { id: 'chat', titulo: 'Chat', membros: ['chat'] },
  { id: 'api', titulo: 'API da Lastrea', membros: ['api', 'fila'] },
  { id: 'busca', titulo: 'Busca', membros: ['bm25', 'densa', 'rrf'] },
  { id: 'contexto', titulo: 'Contexto', membros: ['contexto'] },
  { id: 'modelo', titulo: 'Modelo', membros: ['gulosa'] },
  { id: 'validacao', titulo: 'Validação', membros: ['V1', 'V2', 'V3', 'P'], portao: true },
  { id: 'consistencia', titulo: 'Consistência', membros: ['amostras', 'C'], portao: true },
  { id: 'resposta', titulo: 'Resposta', membros: ['resposta'] },
  { id: 'registro', titulo: 'Registro', membros: ['registro'] },
  { id: 'base', titulo: 'Base de dados', membros: ['serving', 'gold', 'silver', 'bronze', 'landing'], base: true },
];
export function pecasDaCena(nos) {
  const de = id => nos.find(n => n.id === id);
  return GRUPOS.map(g => {
    const membros = [...g.membros.map(de), ...(g.base ? nos.filter(n => n.camada === 'fonte') : [])].filter(Boolean);
    let estado, palavra;
    if (g.portao) {                       // o portão: o pior estado entre os que decidem (as amostras só alimentam o C)
      const decide = membros.filter(n => n.camada === 'portao');
      estado = decide.some(n => n.estado === 'barrada') ? 'barrada' : decide.some(n => n.estado === 'entregue') ? 'entregue'
        : decide.every(n => n.estado === 'fora') ? 'fora' : 'nao-rodou';
      palavra = { barrada: 'barrou', entregue: 'aprovou', fora: PALAVRA.fora, 'nao-rodou': PALAVRA['nao-rodou'] }[estado];
    } else if (g.id === 'busca' || g.base) {
      const principal = g.base ? de('serving') : membros.find(n => n.estado === 'aceso');
      estado = principal && !['fora', 'nao-rodou'].includes(principal.estado) ? 'aceso' : 'fora';
      palavra = estado === 'fora' ? (g.base ? 'sem lastro' : PALAVRA.fora) : g.base ? 'consultada' : 'buscou';
    } else ({ estado, palavra } = membros[0]);
    const detalhe = membros.map(n => `${n.titulo}: ${n.palavra}`).join(' · ');
    return { id: g.id, titulo: g.titulo, camada: g.base ? 'base' : 'caminho', estado, palavra, detalhe, origem: membros[0]?.origem, membros };
  });
}

// --- o ato ao vivo sem consulta (21/11, pedido do Daniel): a plataforma agora -----------------------------------
// `comp` é o GET /admin/componentes; `andamento`, o GET /admin/fluxo/andamento (ou null). Devolve a linha de cada
// peça da plataforma ({id, nome, ok, texto}; ok null = não se aplica) e a frase do momento.
export function situacaoDaPlataforma(comp, andamento) {
  const demo = comp.api.modo === 'reprodução';
  const internet = comp.servicos?.internet?.estado === 'ligada';
  const itens = [
    { id: 'api', nome: 'API', ok: true, texto: demo ? 'no ar, no modo demonstração (as respostas gravadas do experimento)' : 'no ar, no modo execução' },
    { id: 'modelo', nome: 'Modelo', ok: demo ? null : !!comp.modelo.ok,
      texto: demo ? 'não é chamado no modo demonstração' : comp.modelo.ok ? `${comp.modelo.nomes?.[0] || 'o modelo'} pronto, neste computador` : 'fora do ar' },
    { id: 'chat', nome: 'Chat', ok: !!comp.chat.ok, texto: comp.chat.ok ? 'no ar' : 'desligado' },
    { id: 'internet', nome: 'Internet', ok: internet ? true : null,           // desligada é o padrão, não um erro
      texto: internet ? 'ligada (só quando a pessoa pede)' : 'desligada (o padrão)' },
  ];
  const a = andamento?.andamento;
  const fila = andamento?.na_fila ? ` · ${andamento.na_fila} na fila` : '';
  const agora = a ? `Respondendo agora: “${a.pergunta}”${a.etapas?.length ? ` (${a.etapas.at(-1).frase})` : ''}${fila}`
    : comp.chat.ok ? 'O chat está esperando uma pergunta.' : 'O chat está desligado: ligue no painel (Operação › Serviços).';
  return { itens, agora, respondendo: !!a, chat: !!comp.chat.ok };
}

// As peças quando nenhuma consulta foi feita ainda: o caminho da variante padrão do chat, todo esperando; as camadas
// e as fontes, prontas (feitas antes, uma vez); o chat esperando ou desligado (`chat`).
export function nosEmEspera(estado, { chat }) {
  const v = estado.variantes.find(x => x.livre) || estado.variantes.find(x => x.busca === 'hibrida') || estado.variantes[0];
  const usa = new Set(v.controles.flatMap(c => PORTOES[c] || [c]));
  const vazia = { ato: 'ao-vivo', id: null, variante: { id: v.id, nome: v.nome, busca: v.busca, controles: v.controles },
    decisao: { entregou: false, valor: null, motivo: null }, busca: null, contexto: [], citacao: null, execucao: null,
    gulosa: { valor: null, temperatura: 0, semente: null },
    amostras: { n: estado.parametros.amostras, temperatura: estado.parametros.temperatura_amostras, respostas: null }, portoes: [] };
  const origem = 'a plataforma agora';
  return nosDaVisaoGeral(vazia, estado).map(n => {
    if (n.id === 'chat') return { ...n, origem, estado: chat ? 'aceso' : 'fora', palavra: chat ? 'esperando' : 'desligado',
      detalhe: chat ? 'o chat está esperando uma pergunta' : 'o chat está desligado: ligue no painel (Operação › Serviços)' };
    if (n.id === 'api') return { ...n, origem, estado: 'aceso', palavra: 'no ar', detalhe: 'a API está no ar, esperando o chat' };
    if (n.camada === 'fonte' || ['serving', 'gold', 'silver', 'bronze', 'landing'].includes(n.camada))
      return { ...n, origem, estado: 'aceso', palavra: n.camada === 'fonte' ? 'publicada' : 'pronta' };
    if (n.camada === 'portao' && !usa.has(n.id)) return { ...n, origem };
    return { ...n, origem, estado: 'nao-rodou', palavra: 'esperando', detalhe: 'nenhuma pergunta em andamento' };
  });
}

export const num = x => (typeof x === 'number' ? x.toLocaleString('pt-BR', { maximumFractionDigits: 4 }) : String(x ?? ''));
