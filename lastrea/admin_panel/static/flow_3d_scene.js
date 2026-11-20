// A cena 3D do Fluxo (academic/docs/31, seção 11): Three.js 0.170.0, sem texturas, sem sombras e sem
// pós-processamento. Cada peça é um bloco; o nome e o estado ficam num rótulo HTML (texto de verdade, por
// textContent), posicionado pela projeção do bloco na tela. Sem WebGL, os rótulos continuam no lugar.
import * as THREE from './three.module.min.js';
import { ICONE } from './flow_3d_data.js';

const COR_ESTADO = { aceso: '--acento', entregue: '--certo', barrada: '--erro',     // a barrada em vermelho (20/11)
   erro: '--erro', fora: '--apagado', 'nao-rodou': '--apagado' };
const CAMADAS = ['serving', 'gold', 'silver', 'bronze', 'landing'];
const COR_CAMADA = { serving: '--serving', gold: '--gold', silver: '--silver', bronze: '--bronze', landing: '--landing' };
const COR_FONTE = { 'RFB-IRPF': '--irpf', FGC: '--fgc', TD: '--td', 'B3-TD': '--b3' };     // as do painel
const PALETA = ['--irpf', '--fgc', '--td', '--b3', '--tipo-valor', '--tipo-percentual', '--tipo-prazo', '--tipo-horario',
  '--tipo-sim-nao', '--tipo-numero', '--tipo-aberto'];                                      // uma fonte nova: por posição
const APAGADOS = new Set(['fora', 'nao-rodou']);
const LINHA = 1.05;          // a distância entre duas linhas da cena
// as colunas: o caminho; as camadas (a Serving entre as duas buscas); a busca densa; as fontes
const COLUNA = { caminho: 0, camadas: 6.6, lado: 12, fontes: 12 };
const AO_LADO = new Set(['densa']);   // na mesma linha da peça anterior: as duas buscas rodam juntas
const MEIA_MOLDURA = 0.56;            // a moldura das buscas: meia altura, em unidades da cena
const POR_COLUNA_DE_FONTES = 8;

const token = nome => getComputedStyle(document.documentElement).getPropertyValue(nome).trim() || '#888888';

export function criarCena(palco, { aoEscolher } = {}) {
  let renderer = null;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    palco.prepend(renderer.domElement);
  } catch (e) {
    palco.querySelector('#sem-webgl').hidden = false;
  }
  const cena = new THREE.Scene();
  cena.add(new THREE.AmbientLight(0xffffff, 0.6));
  const luz = new THREE.DirectionalLight(0xffffff, 1.2);
  luz.position.set(4, 7, 9);
  cena.add(luz);
  const grupo = new THREE.Group();
  grupo.rotation.set(-0.04, 0.3, 0);            // de lado, para os blocos mostrarem a profundidade; quase sem inclinar, para as linhas ficarem retas
  cena.add(grupo);
  // a câmera ortográfica (a dos desenhos técnicos): o que fica mais ao fundo não encolhe nem desce, e cada linha da
  // cena continua reta; os blocos, girados, ainda mostram a lateral (20/11)
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 200);
  let pecas = [];                                // [{no, bloco, rotulo}]
  let pos = {}, ligacoes = [];                   // onde está cada peça; as ligações desenhadas ("busca>serving")
  let limites = null;

  let moldura = null;                            // {div, y, ultimo}: a moldura das buscas (HTML, atrás dos rótulos)

  function limpar() {
    moldura?.div.remove();
    moldura = null;
    for (const filho of [...grupo.children]) {
      grupo.remove(filho);
      filho.geometry?.dispose();
      filho.material?.dispose();
    }
    for (const p of pecas) p.rotulo.remove();
    pecas = [];
  }

  function bloco(no, x, y, i) {
    const corToken = APAGADOS.has(no.estado) ? '--apagado'
      : no.camada === 'fonte' ? (COR_FONTE[no.titulo] || PALETA[i % PALETA.length])
        : COR_CAMADA[no.camada] || COR_ESTADO[no.estado];
    const material = new THREE.MeshLambertMaterial({ color: new THREE.Color(token(corToken)), transparent: true,
      opacity: APAGADOS.has(no.estado) ? 0.45 : 1 });
    const malha = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.62, 0.62), material);
    malha.position.set(x, y, 0);
    grupo.add(malha);
    const rotulo = document.createElement('button');
    rotulo.type = 'button';
    rotulo.className = 'rotulo';
    rotulo.dataset.no = no.id;
    rotulo.dataset.estado = no.estado;
    rotulo.dataset.camada = no.camada;
    const est = document.createElement('span');
    est.className = 'fx-est';
    // "fora da variante" é longo e cobriria o bloco da coluna ao lado: no rótulo, só "fora"; inteiro na dica e no resumo
    est.textContent = `${ICONE[no.estado]} ${no.estado === 'fora' ? 'fora' : no.palavra}`;
    const nome = document.createElement('span');
    nome.className = 'fx-nome';
    nome.textContent = no.titulo;
    rotulo.append(nome, est);
    rotulo.title = [no.titulo, no.palavra, no.detalhe, no.origem].filter(Boolean).join(' · ');
    rotulo.addEventListener('click', () => aoEscolher?.(no.id));
    palco.append(rotulo);
    pecas.push({ no, malha, rotulo });
    return malha.position;
  }

  function linha(nome, pontos, acesa) {
    ligacoes.push(nome);
    const material = new THREE.LineBasicMaterial({ color: new THREE.Color(token(acesa ? '--acento' : '--apagado')),
      transparent: true, opacity: acesa ? 0.9 : 0.5 });
    grupo.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pontos), material));
  }
  function ligar(de, para, acesa) {
    if (pos[de] && pos[para]) linha(`${de}>${para}`, [pos[de], pos[para]], acesa);
  }

  // A visão geral (20/11): o caminho numa coluna, de cima para baixo. As duas buscas ficam lado a lado, numa moldura,
  // com a Serving entre elas: cada busca procura no índice dela. Uma linha entra na moldura (a fila) e uma sai (a
  // fusão, para a híbrida), que alimenta o contexto. Abaixo da Serving, as outras camadas; as fontes, à direita da
  // Landing. Assim nenhuma linha cruza outra.
  function mostrarGeral(nos) {
    limpar();
    const caminho = nos.filter(n => !CAMADAS.includes(n.camada) && n.camada !== 'fonte');
    const camadas = nos.filter(n => CAMADAS.includes(n.camada));
    const fontes = nos.filter(n => n.camada === 'fonte');
    pos = {};
    ligacoes = [];
    const fileiras = [];                         // o caminho em linhas: uma peça por linha, ou duas lado a lado
    for (const n of caminho) (AO_LADO.has(n.id) && fileiras.length ? fileiras.at(-1) : fileiras[fileiras.push([]) - 1]).push(n);
    fileiras.forEach((f, r) => f.forEach((n, j) => { pos[n.id] = bloco(n, j ? COLUNA.lado : COLUNA.caminho, -r * LINHA, r); }));
    const rBuscas = fileiras.findIndex(f => f.length > 1);
    const linhaServing = rBuscas >= 0 ? rBuscas : fileiras.findIndex(f => f.some(n => n.id === 'rrf'));
    camadas.forEach((n, i) => { pos[n.id] = bloco(n, COLUNA.camadas, -(linhaServing + i) * LINHA, i); });
    const linhaFontes = linhaServing + camadas.length - 1;
    fontes.forEach((n, i) => {
      pos[n.id] = bloco(n, COLUNA.fontes + Math.floor(i / POR_COLUNA_DE_FONTES) * 4.2, -(linhaFontes + i % POR_COLUNA_DE_FONTES) * LINHA, i);
    });
    const aceso = id => !APAGADOS.has(nos.find(n => n.id === id)?.estado);
    const yBuscas = -rBuscas * LINHA, buscasAcesas = rBuscas >= 0 && fileiras[rBuscas].some(n => aceso(n.id));
    for (let r = 1; r < fileiras.length; r++) {
      const [a, b] = [fileiras[r - 1], fileiras[r]];
      if (b.length > 1) linha(`${a[0].id}>buscas`, [pos[a[0].id], new THREE.Vector3(0, yBuscas + MEIA_MOLDURA, 0)], aceso(a[0].id) && buscasAcesas);
      else if (a.length > 1) linha(`buscas>${b[0].id}`, [new THREE.Vector3(0, yBuscas - MEIA_MOLDURA, 0), pos[b[0].id]], buscasAcesas && aceso(b[0].id));
      else ligar(a[0].id, b[0].id, aceso(a[0].id) && aceso(b[0].id));
    }
    ligar('bm25', 'serving', aceso('bm25') && aceso('serving'));
    ligar('densa', 'serving', aceso('densa') && aceso('serving'));
    if (rBuscas >= 0) {
      const div = document.createElement('div');
      div.className = 'fx-moldura';
      div.dataset.no = 'buscas';
      div.dataset.estado = buscasAcesas ? 'aceso' : 'fora';
      div.append(Object.assign(document.createElement('span'), { className: 'fx-moldura-nome', textContent: 'Busca' }),
        Object.assign(document.createElement('span'), { className: 'fx-moldura-nota',
          textContent: 'o índice da Serving é feito antes, uma vez; a consulta só lê o índice' }));
      palco.append(div);
      moldura = { div, y: yBuscas, ultimo: fileiras[rBuscas].at(-1).id };
    }
    for (let i = 1; i < camadas.length; i++) ligar(camadas[i - 1].id, camadas[i].id, aceso(camadas[i].id));
    for (const f of fontes) ligar('landing', f.id, aceso(f.id));
    const linhas = Math.max(fileiras.length, linhaFontes + Math.min(fontes.length, POR_COLUNA_DE_FONTES));
    const colunasDeFontes = Math.ceil(fontes.length / POR_COLUNA_DE_FONTES);
    // o que a câmera precisa ver: os blocos e, à direita de cada coluna, o espaço do rótulo
    limites = { x0: -0.8, x1: Math.max(COLUNA.lado, COLUNA.fontes + (colunasDeFontes - 1) * 4.2) + 4.6, y0: -(linhas - 1) * LINHA - 0.6, y1: 0.6 };
    palco.dataset.pecas = String(nos.length);
    palco.dataset.fontes = String(fontes.length);
    palco.dataset.ligacoes = ligacoes.sort().join(' ');
    redimensionar();
  }

  function redimensionar() {
    const w = palco.clientWidth, h = palco.clientHeight;
    if (!w || !h) return;
    if (limites) {           // a metade da altura que cabe tudo, com uma folga de 6 %
      const cx = (limites.x0 + limites.x1) / 2, cy = (limites.y0 + limites.y1) / 2;
      const meia = 1.06 * Math.max((limites.y1 - limites.y0) / 2, (limites.x1 - limites.x0) / 2 / (w / h));
      Object.assign(camera, { left: -meia * w / h, right: meia * w / h, top: meia, bottom: -meia });
      grupo.position.set(-cx, -cy, 0);
      camera.position.set(0, 0, 50);
      camera.lookAt(0, 0, 0);
    }
    camera.updateProjectionMatrix();
    renderer?.setSize(w, h, false);
    desenhar();
  }

  function desenhar() {
    cena.updateMatrixWorld();
    renderer?.render(cena, camera);
    const w = palco.clientWidth, h = palco.clientHeight, v = new THREE.Vector3();
    for (const p of pecas) {          // o rótulo à direita do bloco: a projeção da face direita
      v.set(p.malha.position.x + 0.5, p.malha.position.y, 0.31).applyMatrix4(grupo.matrixWorld).project(camera);
      p.rotulo.style.left = `${((v.x + 1) / 2 * w).toFixed(1)}px`;
      p.rotulo.style.top = `${((1 - v.y) / 2 * h).toFixed(1)}px`;
    }
    if (moldura) {                    // a moldura: do bloco da lexical ao fim do rótulo da densa
      const tela = (x, y) => { v.set(x, y, 0.31).applyMatrix4(grupo.matrixWorld).project(camera); return [(v.x + 1) / 2 * w, (1 - v.y) / 2 * h]; };
      const [x0, y0] = tela(-0.75, moldura.y + MEIA_MOLDURA), [, y1] = tela(-0.75, moldura.y - MEIA_MOLDURA);
      const ultimo = pecas.find(p => p.no.id === moldura.ultimo).rotulo;
      const x1 = ultimo.offsetLeft + ultimo.offsetWidth + 12;
      Object.assign(moldura.div.style, { left: `${x0.toFixed(1)}px`, top: `${y0.toFixed(1)}px`, width: `${(x1 - x0).toFixed(1)}px`, height: `${(y1 - y0).toFixed(1)}px` });
    }
  }

  new ResizeObserver(redimensionar).observe(palco);
  return { mostrarGeral, redimensionar };
}
