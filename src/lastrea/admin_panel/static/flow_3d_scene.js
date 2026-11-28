// A cena 3D da Linhagem (academic/docs/31, seção 11): Three.js 0.170.0, sem texturas, sem sombras e sem
// pós-processamento. Cada peça é um bloco; o nome fica num rótulo HTML (texto de verdade, por textContent), posicionado
// pela projeção do bloco na tela. Sem WebGL, os rótulos continuam no lugar.
// 22/11 (decisão do Daniel, "agrupar e recolher"): 10 peças (flow_3d_data.js, pecasDaCena), o caminho numa coluna e a
// Base de dados ao lado da Busca; o rótulo só com o ícone e o nome, o estado por extenso na dica, no resumo e no cartão.
// 22/11, segunda rodada (pedidos do Daniel):
//   - o clique no bloco (e não só no rótulo) escolhe a peça: um raio da câmera até o bloco (THREE.Raycaster);
//   - a peça escolhida se abre nas peças dela, logo abaixo (a Busca: a BM25, a densa e a fusão), e recolhe ao fechar;
//   - o duplo clique tira da tela as peças anteriores à escolhida ("do Modelo em diante"), e `focar(null)` as devolve;
//   - aumentar, diminuir, mover (arrastar) e centralizar. A escala nunca encolhe para caber o que se abriu: a cena
//     cresce e rola dentro da caixa dela, e as letras ficam do mesmo tamanho.
import * as THREE from './three.module.min.js';
import { ICONE } from './flow_3d_data.js';

const COR_ESTADO = { aceso: '--acento', entregue: '--certo', barrada: '--erro',     // a barrada em vermelho (20/11)
   erro: '--erro', fora: '--apagado', 'nao-rodou': '--apagado' };
const APAGADOS = new Set(['fora', 'nao-rodou']);
const LINHA = 1.05;          // a distância entre duas peças do caminho
const LINHA_MEMBRO = 0.8;    // e entre duas peças de dentro de um grupo aberto
const RECUO = 0.55;          // as peças de dentro ficam um pouco à direita do grupo
const COLUNA = { caminho: 0, base: 5.2 };
const ESPACO_DO_ROTULO = 4.4;           // à direita de cada bloco, em unidades da cena
const PECAS_DO_CAMINHO = 9;             // a altura de referência da escala: o caminho fechado (chat a registro)
const ZOOM = { min: 0.5, max: 3, passo: 1.25 };
const ARRASTE = 4;                      // px: menos que isso é um clique, não um arraste

const GIRO = { x: -0.04, y: 0.3 };      // de lado, para os blocos mostrarem a profundidade; quase sem inclinar
// Girada assim, uma peça mais à direita fica mais ao fundo e, com a inclinação, desce um pouco na tela (4 px na Base,
// a 5,2 unidades). A altura de cada bloco compensa isso, para a Base ficar na mesma linha da Busca: depois dos dois
// giros, a altura é y·cos(x) − x·sen(y)·sen(x); igual à de x = 0 quando se soma x·sen(y)·tg(x).
const NIVEL = x => x * Math.sin(GIRO.y) * Math.tan(GIRO.x);
const token = nome => getComputedStyle(document.documentElement).getPropertyValue(nome).trim() || '#888888';

export function criarCena(palco, { aoEscolher, aoFocar } = {}) {
  const caixa = palco.parentElement;            // a caixa que rola (.fx-rolagem-palco)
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
  grupo.rotation.set(GIRO.x, GIRO.y, 0);
  cena.add(grupo);
  // a câmera ortográfica (a dos desenhos técnicos): o que fica mais ao fundo não encolhe nem desce, e cada linha da
  // cena continua reta; os blocos, girados, ainda mostram a lateral (20/11)
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 200);
  const raio = new THREE.Raycaster();
  let pecas = [];                                // [{no, malha, rotulo, de}]: `de` é o grupo de uma peça de dentro
  let pos = {}, ligacoes = [];                   // onde está cada peça; as ligações desenhadas ("busca>base")
  let limites = null;
  let rag = null;                                // {div, letras}: a chave R·A·G, à esquerda do caminho (21/11)
  let escolhida = null, aberto = null, desde = null, ultimos = [];
  let todos = false;                             // 27/11 (Daniel): "Expandir tudo" abre todos os grupos de uma vez
  const estaAberto = id => todos || aberto === id;
  let zoom = 1, desloc = { x: 0, y: 0 }, escala = 60;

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

  function bloco(no, x, y, de = null) {
    const corToken = APAGADOS.has(no.estado) ? '--apagado' : (de ? de.camada : no.camada) === 'base' ? '--serving' : COR_ESTADO[no.estado];
    const material = new THREE.MeshLambertMaterial({ color: new THREE.Color(token(corToken)), transparent: true,
      opacity: APAGADOS.has(no.estado) ? 0.45 : 1 });
    const malha = new THREE.Mesh(de ? new THREE.BoxGeometry(0.5, 0.4, 0.4) : new THREE.BoxGeometry(0.9, 0.62, 0.62), material);
    malha.position.set(x, y - NIVEL(x), 0);
    grupo.add(malha);
    const id = de ? de.id : no.id;               // uma peça de dentro escolhe o grupo dela
    const rotulo = document.createElement('button');
    rotulo.type = 'button';
    rotulo.className = de ? 'rotulo rotulo-membro' : 'rotulo';
    // a peça de dentro tem o nome dela em data-membro (a API tem uma peça "api" dentro do grupo "api")
    if (de) Object.assign(rotulo.dataset, { membro: no.id, membroDe: de.id }); else rotulo.dataset.no = no.id;
    rotulo.dataset.estado = no.estado;
    rotulo.dataset.camada = no.camada;
    rotulo.setAttribute('aria-pressed', String(!de && no.id === escolhida));
    const est = document.createElement('span');
    est.className = 'fx-est';
    est.textContent = ICONE[no.estado];
    est.setAttribute('aria-hidden', 'true');
    const nome = document.createElement('span');
    nome.className = 'fx-nome';
    nome.textContent = no.titulo;
    rotulo.append(est, nome);
    rotulo.title = de ? `${no.titulo}: ${no.palavra}` : `${no.titulo}: ${no.palavra}. Clique para ver o que esta peça faz; duplo clique para começar a cena nela.`;
    rotulo.setAttribute('aria-label', `${no.titulo}: ${no.palavra}`);
    // 27/11: quem escolhe sabe se foi uma peça de dentro e quantos cliques (o 2º do duplo clique não recolhe)
    rotulo.addEventListener('click', e => aoEscolher?.(id, { membro: Boolean(de), cliques: e.detail }));
    rotulo.addEventListener('dblclick', () => aoFocar?.(id));
    palco.append(rotulo);
    malha.userData.id = id;
    pecas.push({ no, malha, rotulo, de });
    return malha.position;
  }

  function linha(nome, pontos, acesa, fina = false) {
    if (nome) ligacoes.push(nome);
    const material = new THREE.LineBasicMaterial({ color: new THREE.Color(token(acesa ? '--acento' : '--apagado')),
      transparent: true, opacity: fina ? 0.45 : acesa ? 0.9 : 0.5 });
    grupo.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pontos), material));
  }
  function ligar(de, para, acesa) {
    if (pos[de] && pos[para]) linha(`${de}>${para}`, [pos[de], pos[para]], acesa);
  }

  // A visão geral (22/11): o caminho numa coluna, de cima para baixo, e a Base de dados ao lado da Busca: a busca lê a
  // base, e o contexto sai dela. À esquerda, a chave do RAG. O grupo aberto mostra as peças dele logo abaixo; com
  // `desde`, a cena começa nessa peça.
  function mostrarGeral(nos) {
    ultimos = nos;
    limpar();
    let caminho = nos.filter(n => n.camada !== 'base');
    const base = nos.find(n => n.camada === 'base');
    if (desde) {
      const i = caminho.findIndex(n => n.id === (desde === 'base' ? 'busca' : desde));
      if (i > 0) caminho = caminho.slice(i);
    }
    const mostraBase = base && caminho.some(n => n.id === 'busca') && !(desde && desde !== 'base' && desde !== 'busca');
    pos = {};
    ligacoes = [];
    const aceso = id => !APAGADOS.has(nos.find(n => n.id === id)?.estado);
    let y = 0, fundo = 0;
    const abertos = [];
    // as peças de dentro do grupo aberto, uma embaixo da outra, presas a uma linha vertical (como uma árvore de pastas)
    const ponto = (x, y) => new THREE.Vector3(x, y - NIVEL(x), 0);
    const abrir = (g, x, y0) => {
      const tronco = x + RECUO - 0.42;
      let yy = y0;
      for (const m of g.membros) {
        yy -= LINHA_MEMBRO;
        bloco(m, x + RECUO, yy, g);
        linha(null, [ponto(tronco, yy), ponto(x + RECUO - 0.25, yy)], !APAGADOS.has(m.estado), true);
      }
      linha(null, [ponto(tronco, y0 - 0.31), ponto(tronco, yy)], g.estado !== 'fora', true);
      return yy;
    };
    for (const g of caminho) {
      pos[g.id] = bloco(g, COLUNA.caminho, y);
      fundo = y;
      if (estaAberto(g.id) && g.membros.length > 1) { fundo = abrir(g, COLUNA.caminho, y); abertos.push(g.id); }
      y = fundo - LINHA;
    }
    if (mostraBase) {
      pos[base.id] = bloco(base, COLUNA.base, pos.busca.y);
      if (estaAberto(base.id)) { fundo = Math.min(fundo, abrir(base, COLUNA.base, pos.busca.y)); abertos.push(base.id); }
    }
    for (let r = 1; r < caminho.length; r++) ligar(caminho[r - 1].id, caminho[r].id, aceso(caminho[r - 1].id) && aceso(caminho[r].id));
    if (mostraBase) {
      ligar('busca', 'base', aceso('busca') && aceso('base'));
      ligar('base', 'contexto', aceso('base') && aceso('contexto'));
    }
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
    limites = { x0: rag ? -2.2 : -0.8, x1: (mostraBase ? COLUNA.base + (estaAberto('base') ? RECUO : 0) : COLUNA.caminho + RECUO) + ESPACO_DO_ROTULO,
      y0: fundo - 0.6, y1: 0.6 };
    palco.dataset.pecas = String(pecas.filter(p => !p.de).length);
    palco.dataset.ligacoes = ligacoes.sort().join(' ');
    if (abertos.length) palco.dataset.aberto = abertos.join(' '); else delete palco.dataset.aberto;
    if (desde) palco.dataset.desde = desde; else delete palco.dataset.desde;
    redimensionar();
  }

  function marcar(id) {                 // a peça escolhida (o cartão dela está aberto ao lado)
    escolhida = id;
    for (const p of pecas) p.rotulo.setAttribute('aria-pressed', String(!p.de && p.no.id === id));
  }
  function abrir(id) {                  // o grupo que mostra as peças de dentro (null recolhe)
    if (aberto === id) return;
    aberto = id;
    if (ultimos.length) mostrarGeral(ultimos);
  }
  function redesenhar() {               // 28/11: o tema trocou; as cores dos blocos vêm do CSS (token)
    if (ultimos.length) mostrarGeral(ultimos);
  }
  function abrirTodos(sim) {             // 27/11: todos os grupos abertos (true) ou só o da peça escolhida (false)
    todos = Boolean(sim);
    if (ultimos.length) mostrarGeral(ultimos);
  }
  function focar(id) {                  // o duplo clique: a cena começa nesta peça (null devolve o caminho todo)
    desde = id;
    if (ultimos.length) mostrarGeral(ultimos);
  }
  function aproximar(fator) {
    zoom = Math.min(ZOOM.max, Math.max(ZOOM.min, zoom * fator));
    redimensionar();
  }
  function centralizar() {
    zoom = 1;
    desloc = { x: 0, y: 0 };
    caixa.scrollTo?.(0, 0);
    redimensionar();
  }

  // A escala (px por unidade da cena) é a que faz o caminho fechado caber na caixa; vezes o zoom. O que passar disso
  // (um grupo aberto, o zoom) faz a cena crescer, e a caixa rola: as letras e as distâncias não diminuem.
  function redimensionar() {
    const cw = caixa.clientWidth, ch = caixa.clientHeight;
    if (!cw || !ch || !limites) { desenhar(); return; }
    const larg = limites.x1 - limites.x0, alturaPadrao = (PECAS_DO_CAMINHO - 1) * LINHA + 1.2;
    escala = zoom * Math.min(ch / (1.06 * alturaPadrao), cw / (1.06 * larg));
    const w = Math.max(cw, Math.ceil(larg * escala * 1.06)), h = Math.max(ch, Math.ceil((limites.y1 - limites.y0) * escala * 1.06));
    palco.style.width = `${w}px`;
    palco.style.height = `${h}px`;
    const cx = (limites.x0 + limites.x1) / 2;
    // o caminho fechado fica no meio da caixa; o que cresce vai para baixo (a caixa rola)
    const topo = h > ch ? limites.y1 + 0.06 * alturaPadrao / 2 : (limites.y0 + limites.y1) / 2 + h / 2 / escala;
    Object.assign(camera, { left: -w / 2 / escala, right: w / 2 / escala, top: h / 2 / escala, bottom: -h / 2 / escala });
    grupo.position.set(-cx + desloc.x / escala, -(topo - h / 2 / escala) - desloc.y / escala, 0);
    camera.position.set(0, 0, 50);
    camera.lookAt(0, 0, 0);
    camera.updateProjectionMatrix();
    renderer?.setSize(w, h, false);
    palco.dataset.zoom = zoom.toFixed(2);
    desenhar();
  }

  function desenhar() {
    cena.updateMatrixWorld();
    renderer?.render(cena, camera);
    const w = palco.clientWidth, h = palco.clientHeight, v = new THREE.Vector3();
    for (const p of pecas) {          // o rótulo à direita do bloco: a projeção da face direita
      const meia = p.de ? 0.28 : 0.5;
      v.set(p.malha.position.x + meia, p.malha.position.y, p.de ? 0.2 : 0.31).applyMatrix4(grupo.matrixWorld).project(camera);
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

  // o bloco sob o ponteiro (o raio da câmera até ele), ou null
  function blocoEm(ev) {
    const r = palco.getBoundingClientRect();
    raio.setFromCamera(new THREE.Vector2((ev.clientX - r.left) / r.width * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1), camera);
    return raio.intersectObjects(pecas.map(p => p.malha), false)[0]?.object.userData.id ?? null;
  }
  const doFundo = ev => !ev.target.closest('.rotulo, button, a');
  let arraste = null;
  palco.addEventListener('pointerdown', ev => {
    if (!doFundo(ev) || ev.button !== 0) return;
    arraste = { x: ev.clientX, y: ev.clientY, dx: desloc.x, dy: desloc.y, moveu: false };
    palco.setPointerCapture?.(ev.pointerId);
  });
  palco.addEventListener('pointermove', ev => {
    if (!arraste) return;
    const dx = ev.clientX - arraste.x, dy = ev.clientY - arraste.y;
    if (!arraste.moveu && Math.hypot(dx, dy) < ARRASTE) return;
    arraste.moveu = true;
    palco.dataset.arrastando = '1';
    desloc = { x: arraste.dx + dx, y: arraste.dy + dy };
    redimensionar();
  });
  palco.addEventListener('pointerup', ev => {
    if (!arraste) return;
    const moveu = arraste.moveu;
    arraste = null;
    delete palco.dataset.arrastando;
    if (!moveu) { const id = blocoEm(ev); if (id) aoEscolher?.(id); }
  });
  palco.addEventListener('pointercancel', () => { arraste = null; delete palco.dataset.arrastando; });
  palco.addEventListener('dblclick', ev => { if (doFundo(ev)) { const id = blocoEm(ev); if (id) aoFocar?.(id); } });
  palco.addEventListener('pointermove', ev => {               // a mãozinha sobre um bloco
    if (!arraste) palco.style.cursor = doFundo(ev) && blocoEm(ev) ? 'pointer' : '';
  });

  new ResizeObserver(redimensionar).observe(caixa);
  return { mostrarGeral, redimensionar, marcar, abrir, abrirTodos, redesenhar, focar, aproximar, centralizar,
    get focada() { return desde; }, get todos() { return todos; } };
}
