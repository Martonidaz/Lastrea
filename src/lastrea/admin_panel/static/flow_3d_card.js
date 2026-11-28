// O cartão de uma peça do Fluxo (22/11, decisão do Daniel: "Cartão no próprio Fluxo"). O clique numa das 10 peças da
// cena abre, ao lado, um cartão para quem não é da área: o que a peça faz, um exemplo do dia a dia e o que aconteceu
// nesta consulta, com os números dela. Os nomes técnicos ficam numa nota no fim, e os detalhes, num link para o painel
// (na base, as camadas e os portões vêm no próprio cartão: flow_3d_base.js).
// Todo texto entra por textContent.
import { ICONE, nomeMotivo, num, PALAVRA } from './flow_3d_data.js';
import { desenharAmostras } from './flow_3d_measures.js';

const CAMADAS = [
  ['Landing', 'os arquivos originais, exatamente como cada fonte os publicou, com a impressão digital (SHA-256) que prova que não mudaram'],
  ['Bronze', 'o texto de cada página, tirado dos arquivos, com a anotação de onde veio'],
  ['Silver', 'o texto dividido em trechos (um artigo, uma pergunta e resposta, uma seção), todos com os mesmos campos'],
  ['Gold', 'os trechos aprovados: os vencidos, revogados ou repetidos ficam de fora, cada um com o motivo'],
  ['Serving', 'o índice que a busca lê: por palavras e por significado (um vetor de números para cada trecho)'],
];

// O que cada peça faz e um exemplo, em linguagem do dia a dia; e os nomes técnicos, para quem quiser procurar.
const TEXTO = {
  chat: { faz: 'É onde a pessoa escreve a pergunta, como numa conversa de mensagens. O chat passa a pergunta para a Lastrea e mostra a resposta.',
    exemplo: 'Como o balcão de atendimento: anota o pedido e entrega a resposta, mas não é ele quem pesquisa.',
    tecnico: 'Open WebUI, o programa do chat, rodando neste computador.' },
  api: { faz: 'Recebe a pergunta, confere se ela veio do chat certo (pela chave de acesso) e a põe na fila, porque o modelo responde uma pergunta por vez.',
    exemplo: 'Como a senha de um banco: cada um espera a vez, e o atendente sabe quem chegou primeiro.',
    tecnico: 'API: o programa que liga o chat à base e ao modelo (FastAPI, em Python).' },
  busca: { faz: 'Procura, entre os trechos dos documentos da base, os que mais têm a ver com a pergunta. Procura de dois jeitos: pelas palavras da pergunta e pelo significado dela; depois junta as duas listas numa só.',
    exemplo: 'Como procurar num livro pelo índice remissivo (as palavras) e, ao mesmo tempo, pedir a um bibliotecário que entende o assunto (o significado); no fim, você junta as duas indicações.',
    tecnico: 'BM25: a busca por palavras. Vetores do bge-m3: a busca por significado. RRF: a fusão das duas listas, que soma 1/(60 + posição) de cada trecho em cada lista.' },
  contexto: { faz: 'Junta os trechos mais bem colocados na busca e os entrega ao modelo, colados no pedido, junto com a pergunta. O modelo só pode responder com o que está ali.',
    exemplo: 'Como uma prova com consulta: o aluno recebe as páginas certas do livro e responde olhando para elas.',
    tecnico: 'O aumento (o A do RAG): os trechos entram no prompt, numerados T1, T2, T3...' },
  modelo: { faz: 'O modelo de linguagem lê a pergunta e os trechos e escreve a resposta, dizendo qual trecho usou. Se a resposta não está nos trechos, ele deve dizer que não encontrou.',
    exemplo: 'Como um estagiário muito rápido que lê os papéis que você deu e responde; às vezes ele erra com confiança, por isso as conferências vêm depois.',
    tecnico: 'qwen2.5:3b, neste computador. A resposta é a "gulosa": com temperatura zero (T = 0), o modelo escolhe sempre a palavra mais provável, e a resposta não muda de uma vez para outra.' },
  validacao: { faz: 'Confere a resposta por regras fixas antes de entregá-la: se o valor tem o formato pedido, se o trecho citado existe e se o valor aparece mesmo nesse trecho. Se uma regra falha, a resposta não é entregue.',
    exemplo: 'Como o caixa que confere a nota: o valor está escrito direito? A assinatura existe? O valor bate com o do documento?',
    tecnico: 'V1: o formato. V2: a citação existe. V3: o valor está no trecho citado. P: o papel do valor no trecho (só numa variante).' },
  consistencia: { faz: 'Pede ao modelo a mesma resposta mais 5 vezes, agora com um pouco de sorteio, e conta quantas vezes ele repete a resposta. Se repete pouco, é sinal de dúvida, e a resposta não é entregue.',
    exemplo: 'Como perguntar a mesma coisa a alguém cinco vezes: se a resposta muda a cada vez, ela não está segura.',
    tecnico: 'As 5 amostras usam temperatura 0,7. O escore s é a fração das amostras iguais à resposta; ela passa se s ≥ τ, com τ = 0,4 (2 de 5).' },
  resposta: { faz: 'É o que a pessoa recebe no chat: o valor, com o link da fonte, se tudo passou; ou "Não encontrei", com o motivo, se algum portão barrou.',
    exemplo: 'Como um laudo: ou vem assinado e com a referência, ou vem a explicação de por que não pôde ser dado.',
    tecnico: 'A entrega ou a abstenção: a Lastrea prefere não responder a responder sem lastro.' },
  registro: { faz: 'Guarda a consulta inteira: a pergunta, os trechos, a resposta, o que cada conferência decidiu e quanto tempo levou. É o que permite auditar depois.',
    exemplo: 'Como o prontuário de um paciente: tudo o que foi feito fica anotado, com data e hora.',
    tecnico: 'O registro de consultas (SQLite, neste computador); no experimento, a linhagem (lineage.json).' },
  base: { faz: 'São os documentos oficiais em que a Lastrea se apoia, preparados antes, uma vez, em cinco camadas: do arquivo original ao índice que a busca lê. A consulta só lê o índice; não muda nada na base.',
    exemplo: 'Como uma biblioteca: os livros chegam, são catalogados e ganham um índice; quem consulta só usa o índice e as estantes.',
    tecnico: 'A arquitetura medalhão: Landing, Bronze, Silver e Gold, mais a Serving, a camada de consumo.' },
};

const ordinal = n => `${n}º`;
function el(tag, texto, classe) {
  const e = document.createElement(tag);
  if (texto != null) e.textContent = texto;
  if (classe) e.className = classe;
  return e;
}
const aspas = v => `«${v}»`;

// O que aconteceu nesta consulta, peça por peça: uma lista de frases (ou de itens com estado).
function nestaConsulta(id, c, estado, grupo, amostras) {
  if (!c) return [el('p', 'Ainda não há consulta: pergunte no chat, e esta peça mostra o que aconteceu com a pergunta.')];
  const d = c.decisao, exp = c.ato === 'experimento', semBusca = c.variante.busca == null;
  const p = texto => el('p', texto);
  const membro = m => grupo.membros.find(x => x.id === m);
  if (id === 'chat') return [p(`A pergunta: ${aspas(c.pergunta)}.`), p(exp ? 'Ela é do gabarito do experimento e foi feita ao modelo em 15/10/2026.' : 'Ela chegou pelo chat.')];
  if (id === 'api') return [p(`A variante usada: ${c.variante.nome}.`),
    p(exp ? 'No experimento, as perguntas rodaram uma a uma, sem fila.' : c.execucao?.fila_s != null ? `A espera estimada na fila foi de ${num(c.execucao.fila_s)} s.` : 'A consulta entrou na vez dela.')];
  if (id === 'busca') {
    if (semBusca) return [p('Esta variante não busca: o modelo responde sozinho, com o que sabe, sem documento nenhum.')];
    const cit = c.citacao, partes = [p(`A busca devolveu a lista dos trechos mais parecidos com a pergunta, e os ${c.contexto.length} primeiros foram para o modelo.`)];
    if (cit) {
      const extra = [cit.pos_bm25 != null && `${ordinal(cit.pos_bm25)} pelas palavras`, cit.pos_densa != null && `${ordinal(cit.pos_densa)} pelo significado`].filter(Boolean);
      partes.push(p(`O trecho que a resposta citou (${cit.rotulo}, ${cit.id}) ficou em ${ordinal(cit.pos)} lugar na lista final${extra.length ? ` (${extra.join(' e ')})` : ''}.`));
    }
    return partes;
  }
  if (id === 'contexto') {
    if (semBusca) return [p('Sem busca, não há trechos: o modelo recebe só a pergunta.')];
    const nomes = Object.fromEntries(estado.fontes.map(f => [f.fonte, f.nome]));
    const ul = el('ul', null, 'fx-cartao-lista');
    for (const t of c.contexto) ul.append(el('li', `${t.rotulo}: ${t.id}, de ${nomes[t.fonte] || t.fonte}`));
    return [p(`O modelo recebeu ${c.contexto.length} trechos, nesta ordem:`), ul];
  }
  if (id === 'modelo') {
    if (d.motivo === 'nao_consta') return [p('O modelo leu os trechos e disse que a resposta não está neles: não arriscou um valor.')];
    const fonte = c.citacao ? `, citando o trecho ${c.citacao.rotulo} (${c.citacao.id})` : semBusca ? ', sem citar nada: não recebeu trecho nenhum' : '';
    return [p(`O modelo (${estado.parametros.modelo}) respondeu ${aspas(c.gulosa.valor)}${fonte}.`),
      p(`Foram ${c.nChamadas} chamada(s) ao modelo nesta consulta, contando as da consistência.`)];
  }
  if (id === 'validacao') {
    const ul = el('ul', null, 'fx-cartao-lista');
    const confere = { V1: 'o valor está no formato pedido', V2: 'o trecho citado existe', V3: 'o valor aparece no trecho citado', P: 'o valor tem o papel certo no trecho' };
    const barra = { V1: `o valor da resposta (${d.valor}) não está no formato pedido`, V2: 'a resposta cita um trecho que não existe',
      V3: `o valor da resposta (${d.valor}) não aparece no trecho que ela cita`, P: 'o valor está no trecho, mas com outro papel' };
    for (const nome of ['V1', 'V2', 'V3', 'P']) {
      const m = membro(nome);
      if (!m) continue;
      const g = c.portoes.find(x => x.nome === nome);
      const texto = !g ? 'esta variante não usa esta regra' : g.estado === 'aprovou' ? `passou: ${confere[nome]}`
        : g.estado === 'barrou' ? `barrou: ${barra[nome]}` : g.estado === 'nao-se-aplica' ? 'não se aplica a esta pergunta'
          : d.motivo === 'nao_consta' ? 'não rodou: o modelo não deu valor para conferir' : 'não chegou a rodar: uma regra antes barrou';
      const li = el('li', `${ICONE[m.estado]} ${nome}: ${texto}`, `fx-estado-${m.estado}`);
      li.dataset.no = nome;
      ul.append(li);
    }
    return [ul];
  }
  if (id === 'consistencia') {
    const g = c.portoes.find(x => x.nome === 'C'), am = c.amostras;
    if (!c.variante.controles.includes('consistencia')) return [p('Esta variante não usa a consistência.')];
    if (!g || g.estado === 'nao-rodou') return [p(d.motivo === 'nao_consta' ? 'Não rodou: o modelo não deu valor para conferir.'
      : 'Não chegou a rodar: a validação barrou antes, e as 5 amostras nem foram sorteadas.')];
    if (amostras !== undefined) return desenharAmostras(amostras);       // amostra por amostra (22/11)
    const iguais = Math.round(g.medida * am.n), minimo = Math.ceil(estado.parametros.tau * am.n - 1e-9);
    return [am.respostas ? p(`As ${am.n} respostas sorteadas: ${am.respostas.map(aspas).join(', ')}.`) : p(`O modelo respondeu de novo ${am.n} vezes, com sorteio.`),
      p(`${iguais} de ${am.n} repetiram a resposta ${aspas(c.gulosa.valor)}; o mínimo para passar é ${minimo} de ${am.n}. ${g.estado === 'aprovou' ? 'Passou.' : 'Barrou.'}`)];
  }
  if (id === 'resposta') {
    if (d.entregou) return [p(`Entregue: ${aspas(d.valor)}${semBusca ? ', sem fonte: o modelo respondeu sozinho' : ', com o link da fonte'}.`)];
    if (d.motivo === 'nao_consta') return [p('Não entregue: a pessoa leu "Não encontrei", porque o modelo disse que a resposta não está nos trechos.')];
    return [p(`Não entregue: a pessoa leu "Não encontrei". O motivo: ${nomeMotivo(d.motivo).toLowerCase()}.`),
      ...(d.valor ? [p(`A resposta barrada era ${aspas(d.valor)}: ela fica só no registro, para quem administra.`)] : [])];
  }
  if (id === 'registro') return [p(exp ? 'No experimento, cada chamada ao modelo ficou gravada, com a hora, a semente e a resposta; a linhagem as junta.'
    : `A consulta ficou gravada com o número ${c.id}, com o caminho inteiro.`)];
  if (id === 'base') {
    if (semBusca) return [p('Esta variante não lê a base: a resposta não tem lastro em documento nenhum.')];
    const ul = el('ul', null, 'fx-cartao-lista');
    for (const [nome, faz] of CAMADAS) ul.append(el('li', `${nome}: ${faz}.`));
    const lidas = [...new Set(c.contexto.map(t => t.fonte))].map(f => estado.fontes.find(x => x.fonte === f)?.nome || f);
    return [p('As cinco camadas, do arquivo original ao índice:'), ul, p(`Nesta consulta, os trechos vieram de: ${lidas.join('; ')}.`)];
  }
  return [];
}

// Desenha o cartão da peça `grupo` (de pecasDaCena) em `alvo`.
// `aoPainel`: o botão dos detalhes no painel (sem ele, o botão não aparece); `extra`: o que vem depois dos nomes técnicos
// (23/11: as camadas e os portões, no cartão da base).
export function desenharCartao(alvo, grupo, c, estado, { aoFechar, aoPainel, amostras, extra }) {
  const t = TEXTO[grupo.id];
  const fechar = el('button', '← Voltar ao resumo', 'b fx-cartao-voltar');
  fechar.type = 'button';
  fechar.id = 'cartao-fechar';
  fechar.addEventListener('click', aoFechar);
  const estadoP = el('p', `${ICONE[grupo.estado]} ${grupo.palavra === PALAVRA.fora ? 'esta variante não usa esta peça' : grupo.palavra}`, `fx-cartao-estado fx-estado-${grupo.estado}`);
  const fim = [];
  if (aoPainel) {
    const painel = el('button', 'Ver os detalhes técnicos no painel', 'b fx-cartao-painel');
    painel.type = 'button';
    painel.id = 'cartao-painel';
    painel.addEventListener('click', aoPainel);
    fim.push(painel);
  }
  if (extra) fim.push(extra);
  alvo.replaceChildren(fechar, el('h2', grupo.titulo), estadoP,
    el('h3', 'O que faz'), el('p', t.faz), el('h3', 'Um exemplo'), el('p', t.exemplo, 'fx-cartao-exemplo'),
    el('h3', 'Nesta consulta'), ...nestaConsulta(grupo.id, c, estado, grupo, amostras),
    el('h3', 'Os nomes técnicos', 'fx-cartao-tecnico'), el('p', t.tecnico, 'fx-nota'), ...fim);
}
