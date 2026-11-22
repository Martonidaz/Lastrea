// A cena 3D do Fluxo (academic/docs/31, seção 11): Three.js 0.170.0, sem texturas, sem sombras e sem
// pós-processamento. Cada peça é um bloco; o nome fica num rótulo HTML (texto de verdade, por textContent), posicionado
// pela projeção do bloco na tela. Sem WebGL, os rótulos continuam no lugar.
// 22/11 (decisão do Daniel, "agrupar e recolher"): 10 peças (flow_3d_data.js, pecasDaCena), o caminho numa coluna e a
// Base de dados ao lado da Busca; o rótulo só com o ícone e o nome, o estado por extenso na dica, no resumo e no cartão.
import * as THREE from './three.module.min.js';
import { ICONE } from './flow_3d_data.js';

const COR_ESTADO = { aceso: '--acento', entregue: '--certo', barrada: '--erro',     // a barrada em vermelho (20/11)
   erro: '--erro', fora: '--apagado', 'nao-rodou': '--apagado' };
const APAGADOS = new Set(['fora', 'nao-rodou']);
const LINHA = 1.05;          // a distância entre duas peças do caminho
const COLUNA = { caminho: 0, base: 5.2 };
const ESPACO_DO_ROTULO = 4.4;           // à direita de cada bloco, em unidades da cena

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
  let pecas = [];                                // [{no, malha, rotulo}]
  let pos = {}, ligacoes = [];                   // onde está cada peça; as ligações desenhadas ("busca>base")
  let limites = null;
  let rag = null;                                // {div, letras}: a chave R·A·G, à esquerda do caminho (21/11)
  let escolhida = null;

  function limpar() {
    rag?.div.remove();
    rag?.letras.forEach(l => l.el.remove());
    rag = null;
    for (const filho of [...grupo.children]) {
      grupo.remove(filho);
      filho.geometry?.dispose();
      filho.material?.dispose();
    }
    for (const p of pecas) p.rotulo.remove();
    pecas = [];
  }

  function bloco(no, x, y) {
    const corToken = APAGADOS.has(no.estado) ? '--apagado' : no.camada === 'base' ? '--serving' : COR_ESTADO[no.estado];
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
    rotulo.setAttribute('aria-pressed', String(no.id === escolhida));
    const est = document.createElement('span');
    est.className = 'fx-est';
    est.textContent = ICONE[no.estado];
    est.setAttribute('aria-hidden', 'true');
    const nome = document.createElement('span');
    nome.className = 'fx-nome';
    nome.textContent = no.titulo;
    rotulo.append(est, nome);
    rotulo.title = `${no.titulo}: ${no.palavra}. Clique para ver o que esta peça faz.`;
    rotulo.setAttribute('aria-label', `${no.titulo}: ${no.palavra}`);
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

  // A visão geral (22/11): o caminho numa coluna, de cima para baixo, e a Base de dados ao lado da Busca: a busca lê a
  // base, e o contexto sai dela. À esquerda, a chave do RAG.
  function mostrarGeral(nos) {
    limpar();
    const caminho = nos.filter(n => n.camada !== 'base'), base = nos.find(n => n.camada === 'base');
    pos = {};
    ligacoes = [];
    caminho.forEach((n, r) => { pos[n.id] = bloco(n, COLUNA.caminho, -r * LINHA); });
    if (base && pos.busca) pos[base.id] = bloco(base, COLUNA.base, pos.busca.y);
    const aceso = id => !APAGADOS.has(nos.find(n => n.id === id)?.estado);
    for (let r = 1; r < caminho.length; r++) ligar(caminho[r - 1].id, caminho[r].id, aceso(caminho[r - 1].id) && aceso(caminho[r].id));
    ligar('busca', 'base', aceso('busca') && aceso('base'));
    ligar('base', 'contexto', aceso('base') && aceso('contexto'));
    // a chave do RAG: R (recuperação: a busca), A (aumento: o contexto no prompt), G (geração: o modelo)
    if (pos.busca && pos.contexto && pos.modelo) {
      const div = document.createElement('div');
      div.className = 'fx-rag';
      div.append(Object.assign(document.createElement('span'), { className: 'fx-rag-nome', textContent: 'RAG' }));
      palco.append(div);
      const letra = (l, dica, id) => {
        const el = document.createElement('span');
        el.className = 'fx-rag-letra';
        el.dataset.letra = l;
        el.dataset.estado = aceso(id) ? 'aceso' : 'fora';
        el.textContent = l;
        el.title = dica;
        palco.append(el);
        return { el, y: pos[id].y };
      };
      rag = { div, topo: pos.busca.y + 0.45, fundo: pos.modelo.y - 0.4, letras: [
        letra('R', 'R · recuperação: a busca acha os trechos na base', 'busca'),
        letra('A', 'A · aumento: os trechos entram no pedido ao modelo, junto com a pergunta', 'contexto'),
        letra('G', 'G · geração: o modelo escreve a resposta', 'modelo')] };
    }
    // o que a câmera precisa ver: os blocos e, à direita de cada coluna, o espaço do rótulo
    limites = { x0: rag ? -2.2 : -0.8, x1: (base ? COLUNA.base : COLUNA.caminho) + ESPACO_DO_ROTULO,
      y0: -(caminho.length - 1) * LINHA - 0.6, y1: 0.6 };
    palco.dataset.pecas = String(nos.length);
    palco.dataset.ligacoes = ligacoes.sort().join(' ');
    redimensionar();
  }

  function marcar(id) {                 // a peça escolhida (o cartão dela está aberto ao lado)
    escolhida = id;
    for (const p of pecas) p.rotulo.setAttribute('aria-pressed', String(p.no.id === id));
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
    if (rag) {                        // o colchete, um pouco à esquerda dos blocos, e as letras à esquerda dele
      const tela = (x, y) => { v.set(x, y, 0.31).applyMatrix4(grupo.matrixWorld).project(camera); return [(v.x + 1) / 2 * w, (1 - v.y) / 2 * h]; };
      const [x, y0] = tela(-1.05, rag.topo), [, y1] = tela(-1.05, rag.fundo);
      Object.assign(rag.div.style, { left: `${x.toFixed(1)}px`, top: `${y0.toFixed(1)}px`, height: `${(y1 - y0).toFixed(1)}px` });
      for (const l of rag.letras) Object.assign(l.el.style, { left: `${(x - 6).toFixed(1)}px`, top: `${tela(-1.05, l.y)[1].toFixed(1)}px` });
    }
  }

  new ResizeObserver(redimensionar).observe(palco);
  return { mostrarGeral, redimensionar, marcar };
}
