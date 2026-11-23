// Os detalhes técnicos da Base de dados, no cartão da peça (23/11, decisão do Daniel: a página "A linhagem dos dados"
// saiu do painel, e o que ela mostrava veio para cá). Três partes:
//   1. o retrato da base: quando o lineage.json foi gerado;
//   2. as camadas, uma a uma (Landing, Bronze, Silver, Quarentena, Gold e Serving): a função, o que cada uma conta, o
//      que faz e para quê, e os arquivos dela, com o tamanho, o SHA-256 (o botão copia o hash inteiro), quem gravou e
//      de onde veio; a quarentena com cada trecho retido e o motivo;
//   3. os portões: as verificações automáticas que conferem cada camada inteira (/admin/saude).
// Os números saem da API (/admin/estado, /admin/linhagem e /admin/saude): nenhum é escrito à mão. Todo texto entra por
// textContent, como no resto da Linhagem.
import { num } from './flow_3d_data.js';

function el(tag, texto, classe) {
  const e = document.createElement(tag);
  if (texto !== undefined && texto !== null) e.textContent = texto;
  if (classe) e.className = classe;
  return e;
}
const contar = (n, um, varios) => `${num(n)} ${n === 1 ? um : varios}`;
const tamanhoBytes = b => (b >= 1048576 ? `${num(Math.round(b / 104857.6) / 10)} MB` : `${num(Math.max(1, Math.round(b / 1024)))} KB`);
const DIAS = ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'];
const dois = n => String(n).padStart(2, '0');
function diaHora(iso) {                       // "sex 16/10, 00h59", no fuso de quem olha (o mesmo formato do painel)
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '—';
  const ano = d.getFullYear() === new Date().getFullYear() ? '' : `/${d.getFullYear()}`;
  return `${DIAS[d.getDay()]} ${dois(d.getDate())}/${dois(d.getMonth() + 1)}${ano}, ${dois(d.getHours())}h${dois(d.getMinutes())}`;
}

// Por que um trecho fica em quarentena (lastrea/frozen_experiment/base.py, motivo_quarentena), em uma frase.
const RETIDA = { revogada: 'revogado: o artigo existe, mas não vale mais', curta: 'curto demais para responder sozinho (um título ou uma linha de menu)',
  texto_quebrado: 'texto ilegível: a extração do PDF virou símbolos', duplicada: 'duplicado: a mesma regra já está em outro trecho' };
// quem gravou cada arquivo, em palavras (a etapa da camada)
const GRAVOU = {
  'bronze/manifesto.jsonl': 'Conversão: lê cada arquivo, calcula o SHA-256 e registra de onde ele veio',
  'bronze/paginas.jsonl': 'Conversão: extrai o texto de cada página',
  'silver/unidades.jsonl': 'Padronização: um leitor para cada formato divide o texto em trechos',
  'gold/unidades.jsonl': 'Consolidação: publica os trechos que passaram na validação',
  'gold/quarentena.jsonl': 'Validação: guarda cada trecho retido com o motivo',
  'gold/embeddings.npy': 'Disponibilização: o modelo de embeddings transforma cada trecho em um vetor (só no processador)',
  'gold/indice.json': 'Disponibilização: registra com que modelo e versão o índice foi feito',
};
// as camadas, na ordem do dado (a quarentena entre a Silver e a Gold, como no painel de antes)
const CAMADAS = [
  { id: 'landing', nome: 'Landing', funcao: 'Extração', arquivos: [],
    faz: 'Guarda cada arquivo exatamente como a fonte o publicou (PDF ou página HTML), sem nenhuma alteração.',
    para: 'Para provar o que foi lido: se a fonte mudar, a versão usada continua aqui.' },
  { id: 'bronze', nome: 'Bronze', funcao: 'Conversão', arquivos: ['bronze/manifesto.jsonl', 'bronze/paginas.jsonl'],
    faz: 'Converte cada arquivo em texto, página por página, e registra a procedência: de onde veio, quando foi conferido e a impressão digital do arquivo (o SHA-256).',
    para: 'Para ligar cada resposta ao arquivo exato de onde ela saiu.' },
  { id: 'silver', nome: 'Silver', funcao: 'Padronização', arquivos: ['silver/unidades.jsonl'],
    faz: 'Divide o texto em trechos (um artigo, uma pergunta e a resposta, uma seção), todos com os mesmos campos: fonte, título, texto e vigência.',
    para: 'Para que a busca compare trechos comparáveis.' },
  { id: 'quarentena', nome: 'Em quarentena', funcao: 'Validação', arquivos: ['gold/quarentena.jsonl'],
    para: 'Para que a busca nunca encontre um trecho revogado, ilegível, duplicado ou curto demais.' },
  { id: 'gold', nome: 'Gold', funcao: 'Consolidação', arquivos: ['gold/unidades.jsonl'],
    faz: 'Reúne os trechos aprovados, cada um com a vigência e a procedência.',
    para: 'É o que a Lastrea pode citar: a busca só enxerga estes.' },
  { id: 'serving', nome: 'Serving', funcao: 'Disponibilização', arquivos: ['gold/embeddings.npy', 'gold/indice.json'],
    para: 'Para achar, em milissegundos, os trechos que respondem a cada pergunta.' },
];

// Um campo da ficha de um arquivo: o rótulo e o valor (texto ou elementos).
function ficha(nome, campos) {
  const caixa = el('div', null, 'fx-arquivo');
  caixa.append(el('h4', nome, 'fx-dado'));
  const dl = el('dl');
  for (const [rotulo, valor] of campos.filter(Boolean)) {
    const dd = el('dd');
    if (typeof valor === 'string') dd.textContent = valor; else dd.append(...valor);
    dl.append(el('dt', rotulo), dd);
  }
  caixa.append(dl);
  return caixa;
}
function hash(sha) {                          // os 16 primeiros caracteres e o botão que copia o hash inteiro
  const copiar = el('button', 'copiar', 'b fx-copiar');
  copiar.type = 'button';
  copiar.dataset.copiar = sha;
  copiar.title = 'Copiar o SHA-256 inteiro';
  copiar.addEventListener('click', () => {
    navigator.clipboard?.writeText(sha).then(() => { copiar.textContent = 'copiado'; }, () => { copiar.textContent = 'não copiou'; });
  });
  return [el('code', `${sha.slice(0, 16)}…`, 'fx-dado'), ' ', copiar];
}
const retidas = estado => {
  const ul = el('ul', null, 'fx-retidas');
  for (const q of estado.quarentena || []) {
    const li = el('li');
    li.append(el('b', `${q.nome_fonte || q.id}${q.titulo ? `, ${q.titulo}` : ''}`), `: ${RETIDA[q.motivo] || q.motivo}`);
    ul.append(li);
  }
  return ul;
};

// Os arquivos de cada camada, com o que cada um conta (as mesmas contas da antiga página do painel).
function arquivosDa(camada, L) {
  const ARQ = new Map(L.arquivos.map(a => [a.id, a])), dimensao = (L.parametros || {}).dimensao;
  if (camada.id === 'landing') {
    return L.fontes.map(f => ficha(f.arquivo, [
      ['tamanho', `${tamanhoBytes(f.bytes)} · ${contar(f.paginas, 'página', 'páginas')}`],
      ['SHA-256', [...hash(f.sha256), ' ', f.sha256_confere ? el('span', '✓ confere com o original', 'fx-sim') : el('span', 'não conferido', 'fx-fora')]],
      ['gravado por', `Extração: salvo do site da fonte em ${diaHora(f.capturado_em)}`],
      ['fonte', f.nome]]));
  }
  const nomeDaCamada = id => CAMADAS.find(c => c.arquivos.includes(id))?.nome || '';
  const deOnde = id => id === 'landing' ? `os ${L.fontes.length} arquivos da Landing` : `${id.split('/').pop()} (${nomeDaCamada(id)})`;
  const tamanho = a => ({
    'bronze/manifesto.jsonl': contar(a.linhas, 'registro, um por arquivo', 'registros, um por arquivo'),
    'bronze/paginas.jsonl': contar(a.linhas, 'página', 'páginas'),
    'gold/embeddings.npy': `${contar(a.linhas, 'vetor', 'vetores')} de ${num(dimensao)} números`,
    'gold/indice.json': 'a identidade do índice: o modelo, a versão e quantos trechos',
  })[a.id] || contar(a.linhas, 'trecho', 'trechos');
  return camada.arquivos.filter(id => ARQ.has(id)).map(id => {
    const a = ARQ.get(id);
    const fora = id === 'bronze/paginas.jsonl' ? 'fica fora desta cópia dos dados' : 'sem SHA-256 registrado';
    const vem = [...new Set(L.ligacoes.filter(l => l.para === id && (l.de === 'landing' || nomeDaCamada(l.de))).map(l => deOnde(l.de)))];
    return ficha(id.split('/').pop(), [
      ['tamanho', tamanho(a)],
      ['SHA-256', a.sha256 ? hash(a.sha256) : [el('span', fora, 'fx-fora')]],
      ['gravado por', GRAVOU[id] || ''],
      vem.length ? ['vem de', vem.join(' e ')] : null]);
  });
}

function camadas(estado, L) {
  const c = estado.camadas, ARQ = new Map(L.arquivos.map(a => [a.id, a]));
  const paginas = ARQ.get('bronze/paginas.jsonl')?.linhas;
  const trechos = n => contar(n, 'trecho', 'trechos');
  const dimensao = (L.parametros || {}).dimensao;
  const conta = {
    landing: `${num(c.fontes)} arquivos originais`,
    bronze: paginas ? `${num(paginas)} páginas convertidas em texto` : `${num(c.fontes)} arquivos convertidos em texto`,
    silver: `${trechos(c.unidades)} padronizados`,
    quarentena: `${trechos(c.quarentena)} ${c.quarentena === 1 ? 'retido' : 'retidos'}`,
    gold: `${trechos(c.publicadas)} ${c.publicadas === 1 ? 'aprovado' : 'aprovados'}`,
    serving: `${trechos(c.publicadas)} ${c.publicadas === 1 ? 'pesquisável' : 'pesquisáveis'}`,
  };
  const faz = {
    quarentena: `Retém os trechos que não podem servir de resposta: ${num(c.unidades)} − ${num(c.quarentena)} = ${num(c.publicadas)} seguem para a gold.`,
    serving: `O índice de busca sobre os trechos aprovados: por palavras (BM25) e por significado (vetores${dimensao ? ` de ${num(dimensao)} números` : ''}, do modelo ${estado.parametros.embeddings}).`,
  };
  const ol = el('ol', null, 'fx-camadas');
  for (const cam of CAMADAS) {
    const li = el('li');
    li.dataset.camada = cam.id;
    const det = el('details');
    const sum = el('summary');
    sum.append(el('span', cam.funcao, 'fx-funcao'), el('strong', cam.nome), el('span', conta[cam.id], 'fx-conta'));
    det.append(sum, el('p', faz[cam.id] || cam.faz, 'fx-faz'), el('p', cam.para, 'fx-para'));
    if (cam.id === 'quarentena') det.append(retidas(estado));
    det.append(...arquivosDa(cam, L));
    li.append(det);
    ol.append(li);
  }
  const todas = el('button', 'Expandir todas', 'b fx-alternar-camadas');
  todas.type = 'button';
  todas.id = 'base-camadas-todas';
  todas.setAttribute('aria-pressed', 'false');
  const pintar = () => {
    const ds = [...ol.querySelectorAll('details')], tudo = ds.every(d => d.open);
    todas.textContent = tudo ? 'Recolher todas' : 'Expandir todas';
    todas.setAttribute('aria-pressed', String(tudo));
  };
  todas.addEventListener('click', () => {
    const abrir = todas.getAttribute('aria-pressed') !== 'true';
    ol.querySelectorAll('details').forEach(d => { d.open = abrir; });
    pintar();
  });
  ol.addEventListener('toggle', pintar, true);           // o "toggle" não sobe: escuta na captura
  return [todas, ol];
}

function portoes(saude) {
  if (!saude) return [el('p', 'Carregando as verificações…', 'fx-nota')];
  const vs = saude.verificacoes, ok = vs.filter(v => v.ok).length;
  const veredito = el('p', ok === vs.length ? `✓ ${ok} de ${vs.length} verificações aprovadas` : `✕ ${vs.length - ok} de ${vs.length} verificações reprovadas`,
    `fx-veredito ${ok === vs.length ? 'fx-estado-entregue' : 'fx-estado-erro'}`);
  const ul = el('ul', null, 'fx-portoes');
  for (const v of vs) {
    const li = el('li', null, v.ok ? 'fx-ok' : 'fx-falhou');
    const topo = el('p', null, 'fx-portao-topo');
    topo.append(el('span', v.ok ? '✓ ok' : '✕ falhou', 'fx-portao-estado'), el('span', v.camada, 'fx-portao-camada'), el('span', v.nome));
    li.append(topo, el('code', v.detalhe, 'fx-dado fx-portao-detalhe'));
    if (v.diagnostico) li.append(el('p', `Sugestão: ${v.diagnostico.sugestao}`, 'fx-nota'));
    ul.append(li);
  }
  return [el('p', 'Os portões são testes automáticos que conferem cada camada inteira antes de ela ser servida: por exemplo, se o SHA-256 de cada arquivo é o registrado e se as publicadas somadas às retidas dão a silver. São diferentes da quarentena: a quarentena retém trechos um a um; os portões aprovam ou reprovam a camada toda.'),
    veredito, ul];
}

// Os detalhes técnicos da base, para o fim do cartão: o retrato, as camadas e os portões.
export function detalhesDaBase(estado, linhagem, saude) {
  const sec = el('section', null, 'fx-base-detalhes');
  sec.append(el('h3', 'As camadas, uma a uma'), el('p', `Retrato da base: ${diaHora(linhagem.gerado_em)}`, 'fx-nota'),
    ...camadas(estado, linhagem), el('h3', 'Os portões: as verificações automáticas de cada camada'), ...portoes(saude));
  return sec;
}
