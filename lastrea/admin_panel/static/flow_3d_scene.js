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
const COLUNA = { caminho: 0, camadas: 7, fontes: 12.6 };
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
  grupo.rotation.set(-0.1, 0.32, 0);            // de lado, para os blocos mostrarem a profundidade
  cena.add(grupo);
  const camera = new THREE.PerspectiveCamera(32, 1, 0.1, 200);
  let pecas = [];                                // [{no, bloco, rotulo}]
  let pos = {}, ligacoes = [];                   // onde está cada peça; as ligações desenhadas ("busca>serving")
  let limites = null;

  function limpar() {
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
    est.textContent = `${ICONE[no.estado]} ${no.palavra}`;
    const nome = document.createElement('span');
    nome.className = 'fx-nome';
    nome.textContent = no.titulo;
    rotulo.append(nome, est);
    rotulo.title = [no.titulo, no.detalhe, no.origem].filter(Boolean).join(' · ');
    rotulo.addEventListener('click', () => aoEscolher?.(no.id));
    palco.append(rotulo);
    pecas.push({ no, malha, rotulo });
    return malha.position;
  }

  function ligar(de, para, acesa) {
    const [a, b] = [pos[de], pos[para]];
    if (!a || !b) return;
    ligacoes.push(`${de}>${para}`);
    const material = new THREE.LineBasicMaterial({ color: new THREE.Color(token(acesa ? '--acento' : '--apagado')),
      transparent: true, opacity: acesa ? 0.9 : 0.5 });
    grupo.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([a, b]), material));
  }

  // A visão geral: o caminho numa coluna, de cima para baixo; as camadas numa segunda, com a Serving entre a busca e o
  // contexto (é a única camada de consumo: a busca procura nela e o contexto sai dela; a Gold só a alimenta); as
  // fontes numa terceira, a partir da altura da Landing.
  function mostrarGeral(nos) {
    limpar();
    const caminho = nos.filter(n => !CAMADAS.includes(n.camada) && n.camada !== 'fonte');
    const camadas = nos.filter(n => CAMADAS.includes(n.camada));
    const fontes = nos.filter(n => n.camada === 'fonte');
    pos = {};
    ligacoes = [];
    caminho.forEach((n, i) => { pos[n.id] = bloco(n, COLUNA.caminho, -i * LINHA, i); });
    const linhaServing = caminho.findIndex(n => n.id === 'busca') + 0.5;
    camadas.forEach((n, i) => { pos[n.id] = bloco(n, COLUNA.camadas, -(linhaServing + i) * LINHA, i); });
    const linhaFontes = linhaServing + camadas.length - 1;
    fontes.forEach((n, i) => {
      pos[n.id] = bloco(n, COLUNA.fontes + Math.floor(i / POR_COLUNA_DE_FONTES) * 4.2, -(linhaFontes + i % POR_COLUNA_DE_FONTES) * LINHA, i);
    });
    const aceso = id => !APAGADOS.has(nos.find(n => n.id === id)?.estado);
    for (let i = 1; i < caminho.length; i++) ligar(caminho[i - 1].id, caminho[i].id, aceso(caminho[i].id) && aceso(caminho[i - 1].id));
    ligar('busca', 'serving', aceso('busca') && aceso('serving'));
    ligar('contexto', 'serving', aceso('contexto') && aceso('serving'));
    for (let i = 1; i < camadas.length; i++) ligar(camadas[i - 1].id, camadas[i].id, aceso(camadas[i].id));
    for (const f of fontes) ligar('landing', f.id, aceso(f.id));
    const linhas = Math.ceil(Math.max(caminho.length, linhaFontes + Math.min(fontes.length, POR_COLUNA_DE_FONTES)));
    const colunasDeFontes = Math.ceil(fontes.length / POR_COLUNA_DE_FONTES);
    // o que a câmera precisa ver: os blocos e, à direita de cada coluna, o espaço do rótulo
    limites = { x0: -0.8, x1: COLUNA.fontes + (colunasDeFontes - 1) * 4.2 + 3.4, y0: -(linhas - 1) * LINHA - 0.6, y1: 0.6 };
    palco.dataset.pecas = String(nos.length);
    palco.dataset.fontes = String(fontes.length);
    palco.dataset.ligacoes = ligacoes.sort().join(' ');
    redimensionar();
  }

  function redimensionar() {
    const w = palco.clientWidth, h = palco.clientHeight;
    if (!w || !h) return;
    camera.aspect = w / h;
    if (limites) {
      const cx = (limites.x0 + limites.x1) / 2, cy = (limites.y0 + limites.y1) / 2;
      const meia = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
      const longe = 1.08 * Math.max((limites.y1 - limites.y0) / 2 / meia, (limites.x1 - limites.x0) / 2 / (meia * camera.aspect));
      grupo.position.set(-cx, -cy, 0);
      camera.position.set(0, 0, longe);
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
  }

  new ResizeObserver(redimensionar).observe(palco);
  return { mostrarGeral, redimensionar };
}
