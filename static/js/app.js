// Interface do gerador: abas, formulários, chamadas à API e cartões das fichas.

const opcoes = window.OPCOES;
const estado = {
  npc: { parametros: null, npcs: [], avisos: [] },
  pj: { parametros: null, personagem: null },
};

const el = (id) => document.getElementById(id);

const ROTULO_STATUS = {
  invalida: "status-invalida",
  conceitual: "status-conceitual",
  parcial: "status-parcial",
  calculada: "status-calculada",
  validada: "status-validada",
};

const ROTULO_DADOS = {
  validado: "dados do livro",
  ilustrativo: "ilustrativo",
  pendente: "pendente",
  conceitual: "conceitual",
};

function escapar(texto) {
  return String(texto ?? "")
    .replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function lista(itens) {
  if (!itens || itens.length === 0) return "<p class='vazio'>—</p>";
  return "<ul>" + itens.map((i) => `<li>${escapar(i)}</li>`).join("") + "</ul>";
}

function opcoesDeSelect(itens, rotulo = (i) => i.nome, valor = (i) => i.id) {
  return itens.map((i) => `<option value="${escapar(valor(i))}">${escapar(rotulo(i))}</option>`).join("");
}

// ---------------------------------------------------------------- abas

function trocarAba(nome) {
  // Aba lembrada que não existe neste gênero (o escudo só existe na fantasia): volta para a ficha de jogador.
  if (!document.getElementById(`aba-${nome}`)) nome = "jogador";
  document.querySelectorAll(".aba").forEach((b) => b.setAttribute("aria-selected", b.dataset.aba === nome));
  document.querySelectorAll(".painel-aba").forEach((p) => { p.hidden = p.id !== `aba-${nome}`; });
  try { localStorage.setItem("aba", nome); } catch { /* armazenamento indisponível */ }
}

// ---------------------------------------------------------------- API e arquivos

async function chamar(url, corpo) {
  const resposta = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...corpo, genero: opcoes.genero.id }),
  });
  const dados = await resposta.json();
  if (!resposta.ok) throw new Error(dados.erro || "Erro desconhecido.");
  return dados;
}

function mostrarMensagem(texto, ehErro = false) {
  const m = el("mensagem");
  m.textContent = texto;
  m.classList.toggle("erro", ehErro);
  if (texto) setTimeout(() => { if (m.textContent === texto) m.textContent = ""; }, 5000);
}

// Livros do Jogador e do Mestre: o servidor monta o .docx na hora (alguns segundos), com a tela de carregando.
async function baixarLivro(link) {
  mostrarCarregando("Montando o livro…");
  try {
    const resposta = await fetch(link.href);
    if (!resposta.ok) {
      const dados = await resposta.json().catch(() => ({}));
      throw new Error(`Não consegui montar o livro (${dados.erro || `erro ${resposta.status}`}).`);
    }
    const nome = (resposta.headers.get("Content-Disposition") || "").match(/filename="?([^";]+)"?/);
    salvarArquivo(await resposta.blob(), nome ? nome[1] : "livro.docx");
  } catch (erro) {
    mostrarMensagem(erro.message, true);
  } finally {
    esconderCarregando();
  }
}

document.addEventListener("click", (evento) => {
  const link = evento.target.closest("a[data-livro]");
  if (!link) return;
  evento.preventDefault();
  baixarLivro(link);
});

function salvarArquivo(blob, nome) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = nome;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

function nomeDeArquivo(texto) {
  return texto.normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase()
    .replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "") || "ficha";
}

// Tela de "carregando" por cima da página enquanto o servidor monta o arquivo.
function mostrarCarregando(texto) {
  el("carregando-texto").textContent = texto;
  el("carregando").hidden = false;
}

function esconderCarregando() {
  el("carregando").hidden = true;
}

async function baixarDoServidor(url, corpo, nomePadrao, textoCarregando = "Preparando o arquivo…") {
  mostrarCarregando(textoCarregando);
  try {
    const resposta = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(corpo),
    });
    if (!resposta.ok) {
      const erro = await resposta.json().catch(() => ({}));
      throw new Error(erro.erro || "Não consegui gerar o arquivo.");
    }
    salvarArquivo(await resposta.blob(), nomePadrao);
  } catch (erro) {
    mostrarMensagem(erro.message, true);
  } finally {
    esconderCarregando();
  }
}

async function copiar(texto) {
  try {
    await navigator.clipboard.writeText(texto);
    mostrarMensagem("Copiado para a área de transferência.");
  } catch {
    mostrarMensagem("Não consegui copiar. Seu navegador bloqueou a área de transferência.", true);
  }
}

// O TXT leva a ficha e, depois, a referência (o que cada vantagem, poder e item faz).
function textoComReferencia(ficha) {
  if (!ficha.referencia_texto) return ficha.texto;
  return `${ficha.texto}\n\n${"=".repeat(60)}\n\n${ficha.referencia_texto}`;
}

// Comprado (passo Companheiro, kit ou Escolher), parceiro (vantagem) ou invocado (poder de Invocar).
const tipoDoCompanheiro = (c) => ({ parceiro: "parceiro", poder: "invocado" })[c.origem] || "comprado";

function acaoDeArquivo(acao, ficha, animal = "", tipo = "comprado") {
  const base = nomeDeArquivo(ficha.nome);
  if (acao === "pdf-companheiro") {
    const c = (ficha.companheiros || []).find((x) => x.id === animal && tipoDoCompanheiro(x) === tipo);
    if (c) baixarDoServidor("/api/companheiro.pdf", { npc: ficha, id: c.id, tipo },
      `${base}_${nomeDeArquivo(c.nome)}${tipo === "comprado" ? "" : `_${tipo}`}.pdf`,
      `Preparando a ficha do ${c.nome.toLowerCase()} em PDF…`);
  }
  if (acao === "docx") baixarDoServidor("/api/ficha.docx", { npc: ficha }, `${base}.docx`, "Preparando a ficha em DOCX…");
  if (acao === "pdf") baixarDoServidor("/api/ficha.pdf", { npc: ficha }, `${base}.pdf`, "Preparando a ficha em PDF…");
  if (acao === "txt") salvarArquivo(new Blob([textoComReferencia(ficha)], { type: "text/plain;charset=utf-8" }), `${base}.txt`);
  if (acao === "copiar") copiar(ficha.texto);
}

// ---------------------------------------------------------------- cartão (serve para NPC e PJ)

function cartao(ficha, { regerar = false, aberto = false } = {}) {
  const v = ficha.validacao;
  const e = ficha.exibicao;
  const ehJogador = ficha.tipo === "jogador";
  const chips = ficha.modulos.map((m) => ehJogador
    ? `<span class="chip validado">${escapar(m.nome)} <em>foco</em></span>`
    : `<span class="chip ${m.status_dados}" title="${escapar(m.fonte)}">${escapar(m.nome)}` +
      ` <em>${m.papel} · ${ROTULO_DADOS[m.status_dados]}</em></span>`).join("");
  const limites = v.limites.map((l) =>
    `<tr class="${l.ok ? "" : "falha"}"><td>${escapar(l.nome)}</td><td>${l.valor}</td><td>${l.maximo}</td></tr>`).join("");
  const notas = [
    ...v.problemas.map((p) => `<li class="problema">${escapar(p)}</li>`),
    ...v.pendencias.map((p) => `<li class="pendencia">${escapar(p)}</li>`),
    ...v.avisos.map((a) => `<li class="aviso">${escapar(a)}</li>`),
  ].join("");
  const subtitulo = ehJogador
    ? `${ficha.raca ? `${escapar(ficha.raca.nome)} · ` : ""}${escapar(ficha.arquetipo.nome)}` +
      `${ficha.divindade ? ` de ${escapar(ficha.divindade.nome)}` : ""} · personagem de jogador · NP ${ficha.np_pretendido}` +
      (ficha.jogador ? ` · jogador: ${escapar(ficha.jogador)}` : "")
    : `${escapar(ficha.arquetipo.nome)} · ficha-base ${escapar(ficha.faixa.nome)} · NP pretendido ` +
      `${ficha.np_pretendido} <span class="discreto">(estimado: ${v.np_efetivo})</span>`;

  return `
  <article class="cartao ${ehJogador ? "cartao-jogador" : ""}" data-uid="${ficha.uid}">
    <header>
      <h2>${escapar(ficha.nome)}</h2>
      <p class="subtitulo">${subtitulo}</p>
      <span class="status ${ROTULO_STATUS[v.status]}">${escapar(v.status_rotulo)}</span>
      ${ficha.repetida ? "<span class='status status-parcial'>Combinação repetida</span>" : ""}
    </header>

    <div class="modulos">${chips}</div>

    <section class="narrativa">
      <h3>Descrição <small>narrativa</small></h3>
      <p>${escapar(ficha.descricao)}</p>
      ${ehJogador ? "" : `<h3>Tática <small>narrativa</small></h3><p>${escapar(ficha.tatica)}</p>`}
    </section>

    <section class="mecanica">
      <h3>Ficha <small>mecânica</small></h3>
      ${ehJogador ? `<p><strong>Habilidades:</strong> ${escapar(e.habilidades)}</p>` : ""}
      <p><strong>Ataques:</strong> Inic ${escapar(e.iniciativa)}; ${e.ataques.map(escapar).join("; ")}</p>
      <p><strong>Defesas:</strong> ${escapar(e.defesas)}</p>
      ${e.sanidade ? `<p><strong>Sanidade:</strong> ${escapar(e.sanidade)}</p>` : ""}
      ${e.lado_sombrio ? `<p><strong>Lado Sombrio:</strong> ${escapar(e.lado_sombrio)}</p>` : ""}
      ${e.varinha ? `<p><strong>Varinha:</strong> ${escapar(e.varinha)}</p>` : ""}
      ${e.quadribol ? `<p><strong>Quadribol:</strong> ${escapar(e.quadribol)}</p>` : ""}
      <p><strong>Equipamento:</strong> ${escapar(e.equipamento.join(", ") || "nenhum")}</p>
      ${e.carga ? `<p><strong>Carga:</strong> <span class="carga-badge ${escapar(e.carga_dados?.categoria || '')}">${escapar(e.carga)}</span></p>` : ""}
      ${e.dinheiro ? `<p><strong>Dinheiro:</strong> ${escapar(e.dinheiro)}</p>` : ""}
      ${ficha.companheiros?.length ? `<p><strong>${ficha.companheiros.length > 1 ? "Companheiros" : "Companheiro"}:</strong> ${ficha.companheiros.map((c) => `${escapar(c.nome)} (NP ${c.np}, ${escapar(c.posse.toLowerCase())}${c.origem === "equipamento" ? ", veio com os itens" : ""}, ${c.custo_pp} PP)`).join("; ")}. ${ficha.companheiros.length > 1 ? "Cada um tem" : "Ele tem"} um PDF próprio (botão abaixo); no DOCX e no TXT, a ficha vem depois da do personagem.</p>` : ""}
      ${!e.dinheiro && ficha.pontos_de_equipamento ? `<p class="discreto">${escapar(e.pontos_equipamento)}</p>` : ""}
      ${e.de_fora ? `<p class="aviso-texto"><strong>Ficou de fora:</strong> ${escapar(e.de_fora)}</p>` : ""}
      <p><strong>Custo:</strong> ${escapar(e.totais)}</p>
      ${ficha.capanga ? "<p class='discreto'>Capanga: não faz críticos contra quem não é capanga; qualquer falha num salvamento aplica o pior resultado.</p>" : ""}
    </section>

    ${e.complicacoes.length ? `<section class="complicacoes"><h3>Complicações</h3>${lista(e.complicacoes)}</section>` : ""}

    <details ${aberto ? "open" : ""}>
      <summary>Ficha completa e validação</summary>
      ${ehJogador ? "" : `<p><strong>Habilidades:</strong> ${escapar(e.habilidades)}</p>`}
      <div class="colunas">
        <div><h4>Perícias</h4>${lista(e.pericias)}</div>
        <div><h4>Vantagens</h4>${lista(e.vantagens)}</div>
      </div>
      ${e.poderes.length ? `<h4>${escapar(ficha.rotulo_poderes || "Poderes")}</h4>${lista(e.poderes)}` : ""}
      <p class="discreto">${escapar(e.pontos_equipamento)}</p>
      <h4>Limites do NP ${v.np_verificado}</h4>
      <table class="limites">
        <thead><tr><th>Item</th><th>Valor</th><th>Máximo</th></tr></thead>
        <tbody>${limites}</tbody>
      </table>
      ${notas ? `<h4>Observações</h4><ul class="notas">${notas}</ul>` : ""}
      <h4>Origem</h4>
      <p class="discreto">${escapar(ficha.faixa.fonte)}. ${escapar(ficha.faixa.observacao)}</p>
    </details>

    <footer>
      ${opcoes.pdf_disponivel ? "<button type='button' class='botao pequeno destaque' data-acao='pdf'>Baixar PDF (ficha editável)</button>" : ""}
      ${(ficha.companheiros || []).map((c) => `<button type="button" class="botao pequeno destaque" data-acao="pdf-companheiro" data-animal="${escapar(c.id)}" data-tipo="${tipoDoCompanheiro(c)}">Baixar PDF do ${escapar(c.nome.toLowerCase())}${tipoDoCompanheiro(c) === "comprado" ? "" : ` (${tipoDoCompanheiro(c)})`}</button>`).join("")}
      <button type="button" class="botao pequeno ${opcoes.pdf_disponivel ? "" : "destaque"}" data-acao="docx">Baixar DOCX</button>
      <button type="button" class="botao pequeno" data-acao="txt">Baixar TXT</button>
      <button type="button" class="botao pequeno" data-acao="copiar">Copiar texto</button>
      ${regerar ? "<button type='button' class='botao pequeno' data-acao='regerar'>Regerar este</button>" : ""}
    </footer>
  </article>`;
}

// ---------------------------------------------------------------- aba NPC

function prepararAbaNpc() {
  if (!opcoes.arquetipos.length) {
    el("formulario-npc").insertAdjacentHTML("afterend", "<p class='dica'>Este gênero ainda não tem NPCs cadastrados.</p>");
    el("formulario-npc").querySelectorAll("label:not(:first-child), .acoes-formulario").forEach((e) => { e.hidden = true; });
    return;
  }
  el("arquetipo").innerHTML = opcoesDeSelect(opcoes.arquetipos);
  el("estilo").innerHTML = opcoesDeSelect(opcoes.estilos);
  el("quantidade").max = opcoes.quantidade_maxima;
  el("quantidade").value = opcoes.quantidade_padrao;
  el("quantidade-ajuda").textContent = `De 1 a ${opcoes.quantidade_maxima}.`;

  const arquetipoNpc = () => opcoes.arquetipos.find((a) => a.id === el("arquetipo").value);
  // Tipo = módulo principal (ex.: Dragão azul). A lista depende do NP; mantém a escolha se ela ainda existir.
  const atualizarTipos = () => {
    const anterior = el("tipo").value;
    const np = Number(el("np").value);
    const tipos = arquetipoNpc().tipos.filter((t) => t.nps.includes(np));
    el("tipo").innerHTML = `<option value="">Sortear (qualquer tipo)</option>` + opcoesDeSelect(tipos);
    if (tipos.some((t) => t.id === anterior)) el("tipo").value = anterior;
    atualizarDescricaoDoTipo();
  };
  const atualizarDescricaoDoTipo = () => {
    const tipo = arquetipoNpc().tipos.find((t) => t.id === el("tipo").value);
    el("tipo-descricao").textContent = tipo ? tipo.descricao : "Cada NPC do grupo sai com um tipo diferente.";
  };
  const atualizarNps = () => {
    const arquetipo = arquetipoNpc();
    el("np").innerHTML = arquetipo.nps.map((np) => `<option value="${np}">NP ${np}</option>`).join("");
    el("arquetipo-descricao").textContent = arquetipo.descricao;
    atualizarTipos();
  };
  const atualizarEstilo = () => {
    el("estilo-descricao").textContent = opcoes.estilos.find((e) => e.id === el("estilo").value).descricao;
  };
  el("arquetipo").addEventListener("change", atualizarNps);
  el("np").addEventListener("change", atualizarTipos);
  el("tipo").addEventListener("change", atualizarDescricaoDoTipo);
  el("estilo").addEventListener("change", atualizarEstilo);
  atualizarNps();
  atualizarEstilo();

  el("formulario-npc").addEventListener("submit", (evento) => {
    evento.preventDefault();
    gerarNpcs({
      arquetipo: el("arquetipo").value,
      tipo: el("tipo").value,
      np: Number(el("np").value),
      estilo: el("estilo").value,
      quantidade: Number(el("quantidade").value),
    });
  });
  el("gerar-de-novo").addEventListener("click", () => gerarNpcs(estado.npc.parametros));
  el("copiar-todos").addEventListener("click", () =>
    copiar(estado.npc.npcs.map((n) => n.texto).join("\n\n---\n\n")));
  el("baixar-todos").addEventListener("click", () =>
    baixarDoServidor("/api/fichas.zip", { npcs: estado.npc.npcs }, "fichas_npcs.zip", "Juntando todas as fichas…"));
  el("baixar-json").addEventListener("click", () => {
    const p = estado.npc.parametros;
    salvarArquivo(new Blob([JSON.stringify({ parametros: p, npcs: estado.npc.npcs }, null, 2)],
      { type: "application/json" }), `npcs_${p.arquetipo}_np${p.np}.json`);
  });

  el("cartoes").addEventListener("click", (evento) => {
    const botao = evento.target.closest("button[data-acao]");
    if (!botao) return;
    const npc = estado.npc.npcs.find((n) => n.uid === botao.closest(".cartao").dataset.uid);
    if (botao.dataset.acao === "regerar") regerarUm(npc.uid);
    else acaoDeArquivo(botao.dataset.acao, npc, botao.dataset.animal, botao.dataset.tipo);
  });
}

async function gerarNpcs(parametros) {
  try {
    const dados = await chamar("/api/gerar", parametros);
    estado.npc = { parametros, npcs: dados.npcs, avisos: dados.avisos };
    desenharNpcs();
  } catch (erro) {
    mostrarMensagem(erro.message, true);
  }
}

async function regerarUm(uid) {
  const outros = estado.npc.npcs.filter((n) => n.uid !== uid);
  const atual = estado.npc.npcs.find((n) => n.uid === uid);
  try {
    const dados = await chamar("/api/regerar", {
      ...estado.npc.parametros,
      combinacoes: [...outros, atual].map((n) => n.combinacao),
      nomes: outros.map((n) => n.nome),
    });
    estado.npc.npcs = estado.npc.npcs.map((n) => (n.uid === uid ? dados.npc : n));
    desenharNpcs();
  } catch (erro) {
    mostrarMensagem(erro.message, true);
  }
}

function desenharNpcs() {
  const { parametros: p, npcs, avisos } = estado.npc;
  el("resultado-npc").hidden = false;
  const arquetipo = opcoes.arquetipos.find((a) => a.id === p.arquetipo);
  const estilo = opcoes.estilos.find((e) => e.id === p.estilo);
  const tipo = arquetipo.tipos.find((t) => t.id === p.tipo);
  el("resumo").textContent = `${npcs.length} × ${arquetipo.nome}${tipo ? ` (${tipo.nome})` : ""} · NP ${p.np} · ${estilo.nome}`;
  el("avisos").innerHTML = avisos.map((a) => `<li>${escapar(a)}</li>`).join("");
  el("cartoes").innerHTML = npcs.map((n) => cartao(n, { regerar: true })).join("");
}

// ---------------------------------------------------------------- aba Jogador

const pj = () => opcoes.jogador;
const arquetipoBase = () => pj().arquetipos.find((a) => a.id === el("pj-arquetipo").value);
// O foco pode substituir campos da classe (ex.: o bruxo caçador de monstros troca as magias de pacto pelos Sinais).
const arquetipoPj = () => ({ ...arquetipoBase(), ...(focoPj().substitui || {}) });

function linhaDeComplicacao(nome = "", detalhe = "") {
  const sugeridas = new Set(arquetipoPj().sugestoes.complicacoes.map((c) => c.nome));
  const opcoesHtml = pj().complicacoes.map((c) =>
    `<option value="${escapar(c.nome)}" ${c.nome === nome ? "selected" : ""}>` +
    `${escapar(c.nome)}${sugeridas.has(c.nome) ? " (sugerida)" : ""}</option>`).join("");
  const linha = document.createElement("div");
  linha.className = "linha-complicacao";
  linha.innerHTML = `
    <select class="pj-complicacao" aria-label="Complicação">${opcoesHtml}</select>
    <input class="pj-complicacao-detalhe" type="text" placeholder="Detalhe (opcional)" value="${escapar(detalhe)}">
    <button type="button" class="botao pequeno" data-remover>Remover</button>`;
  linha.querySelector(".pj-complicacao").addEventListener("change", (ev) => {
    const exemplo = pj().complicacoes.find((c) => c.nome === ev.target.value);
    const campo = linha.querySelector(".pj-complicacao-detalhe");
    if (!campo.value) campo.placeholder = exemplo ? exemplo.exemplo : "Detalhe (opcional)";
  });
  linha.querySelector("[data-remover]").addEventListener("click", () => linha.remove());
  return linha;
}

function preencherComplicacoes(lista) {
  const motivacao = lista.find((c) => c.categoria === "motivacao");
  if (motivacao) {
    el("pj-motivacao").value = motivacao.nome;
    el("pj-motivacao-detalhe").value = motivacao.detalhe || "";
  }
  const caixa = el("pj-complicacoes");
  caixa.innerHTML = "";
  lista.filter((c) => c.categoria !== "motivacao")
    .forEach((c) => caixa.appendChild(linhaDeComplicacao(c.nome, c.detalhe)));
}

function sugestoesDoArquetipo() {
  const s = arquetipoPj().sugestoes;
  // As fixas (ex.: o bruxo mutante odiado pela aparência) vêm sempre; as outras completam até duas.
  const fixas = s.complicacoes.filter((c) => c.fixa);
  const livres = s.complicacoes.filter((c) => !c.fixa).slice(0, Math.max(0, 2 - fixas.length));
  preencherComplicacoes([
    { categoria: "motivacao", nome: s.motivacoes[0], detalhe: "" },
    ...[...fixas, ...livres].map((c) => ({ categoria: "complicacao", nome: c.nome, detalhe: c.detalhe })),
  ]);
}

// --- escolha de vantagens e de armas/itens (modo "Escolher")

const focoBasePj = () => arquetipoBase().focos.find((f) => f.id === el("pj-foco").value) || arquetipoBase().focos[0];
// Com uma variante escolhida (ex.: a escola do bruxo), vale o foco com ela aplicada, que vem pronto do servidor.
// Em "Sortear", as listas mostram o foco puro e o servidor sorteia a variante.
const focoPj = () => focoBasePj().variantes.find((v) => v.id === el("pj-variante").value) || focoBasePj();
const riquezaPj = () => pj().riqueza.find((r) => r.id === el("pj-riqueza").value) || pj().riqueza[0];
// Divindades (só na fantasia). O clérigo é obrigado a ter uma e só pode ter uma que conceda o domínio dele.
const temDivindades = () => Boolean(pj().divindades);
const divindadeObrigatoria = () => temDivindades() && pj().divindades.obrigatoria_para.includes(el("pj-arquetipo").value);
const classeDosDominios = () => temDivindades() && pj().divindades.classe_dos_dominios === el("pj-arquetipo").value;
const divindadesDoPanteao = () => pj().divindades.panteoes
  .filter((p) => !el("pj-panteao").value || p.id === el("pj-panteao").value)
  .flatMap((p) => p.divindades.map((d) => ({ ...d, panteao: p.nome })));
const divindadesPossiveis = () => divindadesDoPanteao()
  .filter((d) => !classeDosDominios() || d.dominios.includes(el("pj-foco").value));
const divindadePj = () => (temDivindades()
  ? divindadesDoPanteao().find((d) => d.id === el("pj-divindade").value) || null : null);
// A arma do deus é a principal no clérigo ou quando já está entre as principais da classe; se não, vem de reserva.
const armaDaDivindade = () => {
  const d = divindadePj();
  return d && { id: d.arma, nome: d.arma_nome,
                principal: classeDosDominios() || arquetipoPj().armas.principais.includes(d.arma) };
};
// Gêneros como o cyberpunk pagam o equipamento com a vantagem Equipamento (5 pontos por graduação).
const emPontos = () => pj().equipamento_modo === "pontos";
const temImplantes = () => pj().implantes.length > 0;
const temRacas = () => pj().racas.length > 0;
const temCompanheiros = () => pj().companheiros.length > 0;
const temParceiros = () => (pj().parceiros || []).length > 0;
const temPassoCompanheiro = () => temCompanheiros() || temParceiros();
const parceiroEscolhido = () => document.querySelector('input[name="pj-parceiro"]:checked')?.value || "";
const custoDoParceiro = () => (pj().parceiros || []).find((p) => p.id === parceiroEscolhido())?.graduacao || 0;
const companheiroEscolhido = () => document.querySelector('input[name="pj-companheiro"]:checked')?.value || "";
const racaPj = () => pj().racas.find((r) => r.id === el("pj-raca").value) || pj().racas[0];
const npPj = () => Number(el("pj-np").value);
// Nível da campanha (opcional, no 1º passo): trava o NP da ficha e desabilita as classes, subclasses e variantes
// que só cabem num NP maior. Em branco, tudo fica liberado e elas só ganham o aviso do NP mínimo.
const npCampanha = () => Number(el("pj-np-campanha").value) || null;
const chaveDaCampanha = () => `np_campanha:${opcoes.genero.id}`;
const npMinimoDaClasse = (a) => Math.min(...a.focos.map((f) => f.np_minimo));
const cabeNaCampanha = (minimo) => !npCampanha() || minimo <= npCampanha();
function opcoesComMinimo(itens, rotulo, minimoDe) {
  return itens.map((i) => {
    const minimo = minimoDe(i);
    const nome = minimo > pj().nps[0] ? `${rotulo(i)} (a partir do NP ${minimo})` : rotulo(i);
    return `<option value="${escapar(i.id)}"${cabeNaCampanha(minimo) ? "" : " disabled"}>${escapar(nome)}</option>`;
  }).join("");
}
// Se a opção marcada ficou desabilitada, passa para a primeira que não está.
function escolherHabilitada(select) {
  if (!select.selectedOptions[0] || select.selectedOptions[0].disabled) {
    const livre = [...select.options].find((o) => !o.disabled);
    if (livre) select.value = livre.value;
  }
}
const custoDaRaca = () => (temRacas() ? racaPj().custo_por_np[npPj()] || 0 : 0);
// Magias que acompanham o NP mudam de graduação e de custo com ele.
const implanteNoNp = (i) => i.por_np[npPj()] || { custo: i.custo, estatistica: i.estatistica };
const graduacoesDeEquipamento = (pontos) => Math.ceil(pontos / 5);
const modo = (nome) => document.querySelector(`input[name="${nome}"]:checked`).value;
const baseDaVantagem = (nome) => nome.split(" (")[0];
// 79,25 po -> "79 po, 2 pp e 5 pc" (1 po = 10 pp = 100 pc), como formatter.pecas.
const pecas = (v) => {
  const centavos = Math.round(Math.abs(v) * 100);
  const po = Math.floor(centavos / 100), pp = Math.floor((centavos % 100) / 10), pc = centavos % 10;
  const partes = [[po, `${po.toLocaleString("pt-BR")} po`], [pp, `${pp} pp`], [pc, `${pc} pc`]]
    .filter(([quantidade]) => quantidade).map(([, texto]) => texto);
  if (!partes.length) partes.push("0 po");
  const texto = partes.length === 1 ? partes[0] : `${partes.slice(0, -1).join(", ")} e ${partes[partes.length - 1]}`;
  return (v < 0 && centavos ? "–" : "") + texto;
};
const dolares = (v) => {
  if (pj().moeda === "po") return pecas(v);
  const numero = v.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).replace(",00", "");
  // $1.234,50 (faroeste), 2.550eb (cyberpunk), 15 po (fantasia): moeda com letras vai depois.
  if (pj().moeda === "eb") return `${numero}eb`;
  return /^[a-z]/i.test(pj().moeda) ? `${numero} ${pj().moeda}` : `${pj().moeda}${numero}`;
};
const precoDoImplante = (i) => (pj().implantes_em_dinheiro ? i.preco || 0 : 0);

function caixa(nome, valor, marcado, rotulo, detalhe = "", dica = "") {
  return `<label class="opcao" title="${escapar(dica)}">
    <input type="checkbox" name="${nome}" value="${escapar(valor)}" ${marcado ? "checked" : ""}>
    <span>${escapar(rotulo)}</span>${detalhe ? `<small>${escapar(detalhe)}</small>` : ""}</label>`;
}

function grupo(titulo, conteudo, aberto = true) {
  return conteudo ? `<details class="grupo-escolha" ${aberto ? "open" : ""}><summary>${escapar(titulo)}</summary>
    <div class="opcoes">${conteudo}</div></details>` : "";
}

function desenharVantagens() {
  const a = arquetipoPj();
  const f = focoPj();
  const efeito = Object.fromEntries(pj().vantagens.map((v) => [v.nome, v.efeito]));
  const doArquetipo = [...a.vantagens_essenciais, ...f.vantagens];
  const usadas = new Set([...doArquetipo, ...a.vantagens_opcionais].map(baseDaVantagem));
  const item = (nome, marcado) => caixa("pj-vantagem", nome, marcado, nome, "", efeito[baseDaVantagem(nome)] || "");
  const porTipo = {};
  pj().vantagens.filter((v) => !usadas.has(v.nome))
    .forEach((v) => (porTipo[v.tipo] ||= []).push(item(v.nome, false)));
  el("pj-vantagens-grupos").innerHTML =
    grupo(`Essenciais: ${a.nome} · ${f.nome}`, doArquetipo.map((n) => item(n, true)).join("")) +
    grupo(`Opcionais: ${a.nome}`, a.vantagens_opcionais.filter((n) => !doArquetipo.includes(n))
      .map((n) => item(n, false)).join("")) +
    Object.entries(porTipo).map(([tipo, itens]) => grupo(`Outras de ${tipo.toLowerCase()}`, itens.join(""), false)).join("");
  atualizarContadorDeVantagens();
}

function atualizarContadorDeVantagens() {
  const marcadas = document.querySelectorAll('input[name="pj-vantagem"]:checked').length;
  const r = riquezaPj();
  const extra = pontosExtrasDaCompra();
  const orcamento = Number(el("pj-np").value) * 15 + r.ajuste_de_pontos;
  const pontosDeRiqueza = r.beneficio + extra;
  const riqueza = pontosDeRiqueza ? ` + ${pontosDeRiqueza} PP de Benefício (Riqueza)` +
    (extra ? ` (${extra} para pagar os itens)` : "") : "";
  const partes = [`${marcadas} PP em vantagens${riqueza}`];
  let gasto = marcadas + pontosDeRiqueza;
  if (custoDaRaca()) {
    partes.push(`${custoDaRaca()} PP em traços de ${racaPj().nome.toLowerCase()}`);
    gasto += custoDaRaca();
  }
  if (custoDoParceiro()) {
    partes.push(`${custoDoParceiro()} PP no Parceiro`);
    gasto += custoDoParceiro();
  }
  if (emPontos() && modo("pj-equipamento-modo") === "manual") {
    const equipamento = graduacoesDeEquipamento(totalDosItens());
    partes.push(`${equipamento} PP em Equipamento`);
    gasto += equipamento;
  }
  if (temImplantes() && modo("pj-implantes-modo") === "manual") {
    const implantes = totalDosImplantes();
    partes.push(`${implantes} PP em ${pj().rotulo_poderes.toLowerCase()}`);
    gasto += implantes;
  }
  const contador = el("pj-vantagens-contador");
  contador.textContent = `${partes.join(" + ")}, de um orçamento de ${orcamento} PP` +
    (gasto > orcamento ? ` — passa ${gasto - orcamento} PP do orçamento!` : ` (sobram ${orcamento - gasto} PP para habilidades, defesas e perícias)`) +
    ". O gerador pode subir as graduações das vantagens marcadas (como Ataque à Distância), mas não acrescenta outras.";
  contador.classList.toggle("aviso", gasto > orcamento);
  if (temImplantes()) atualizarContadorDeImplantes(orcamento, gasto);
}

// --- implantes / poderes do gênero

// Mesma regra do servidor: num arranjo, a magia mais cara paga o custo cheio e cada outra custa 1 PP.
function totalDosImplantes() {
  const porId = Object.fromEntries(pj().implantes.map((i) => [i.id, i]));
  const arranjos = {};
  let total = 0;
  document.querySelectorAll('input[name="pj-implante"]:checked').forEach((c) => {
    const i = porId[c.value];
    const custo = implanteNoNp(i).custo;
    if (!i.arranjo) total += custo;
    else (arranjos[i.arranjo] ||= []).push(custo);
  });
  Object.values(arranjos).forEach((custos) => { total += Math.max(...custos) + custos.length - 1; });
  // Falhas do foco (ex.: magias rúnicas) barateiam o arranjo inteiro.
  (focoPj().falhas || []).forEach((falha) => { if (arranjos[falha.arranjo]) total += falha.custo; });
  return total;
}

function atualizarContadorDeImplantes(orcamento, gasto) {
  const contador = el("pj-implantes-contador");
  contador.textContent = `Total: ${totalDosImplantes()} PP em ${pj().rotulo_poderes.toLowerCase()}. ` +
    `Somando tudo que foi escolhido: ${gasto} de ${orcamento} PP. ` +
    "O que passar dos limites do NP fica de fora e aparece anotado na ficha.";
  contador.classList.toggle("aviso", gasto > orcamento);
}

// manterMarcados: redesenha (ex.: ao trocar o NP, que muda custos e graduações) sem perder a escolha.
function desenharImplantes(manterMarcados = false) {
  if (!temImplantes()) return;
  const a = arquetipoPj();
  const f = focoPj();
  const porId = Object.fromEntries(pj().implantes.map((i) => [i.id, i]));
  // Mesma regra do servidor (o foco pode trocar as magias da classe pelas dele).
  const [essenciais, opcionais] = f.implantes_da_escolha;
  const marcadosAntes = new Set([...document.querySelectorAll('input[name="pj-implante"]:checked')].map((c) => c.value));
  const linha = (id, marcado) => {
    const i = porId[id];
    const noNp = implanteNoNp(i);
    const preco = precoDoImplante(i) ? ` · ${dolares(i.preco)}${i.preco_estimado ? " (estimado)" : ""}` : "";
    const arranjo = i.arranjo ? ` · ${i.arranjo}: 1 PP se não for a mais cara` : "";
    return caixa("pj-implante", id, manterMarcados ? marcadosAntes.has(id) : marcado,
      `${i.nome} (${noNp.custo} PP${preco})`, [i.descricao, noNp.estatistica + arranjo].join(" "), noNp.estatistica);
  };
  const porCategoria = {};
  pj().implantes.filter((i) => !essenciais.includes(i.id) && !opcionais.includes(i.id))
    .forEach((i) => (porCategoria[i.categoria || "outros"] ||= []).push(linha(i.id, false)));
  el("pj-implantes-grupos").innerHTML =
    grupo(`Essenciais: ${a.nome} · ${f.nome}`, essenciais.map((id) => linha(id, true)).join("")) +
    grupo(`Opcionais: ${a.nome}`, opcionais.map((id) => linha(id, false)).join("")) +
    Object.entries(porCategoria).map(([cat, itens]) => grupo(`Outros: ${cat}`, itens.join(""), false)).join("");
  atualizarContadorDeVantagens();
}

function desenharEquipamento() {
  const a = arquetipoPj();
  const f = focoPj();
  const porId = Object.fromEntries(pj().catalogo.map((i) => [i.id, i]));
  const deus = armaDaDivindade();
  const principal = f.armas[0] || (deus && deus.principal ? deus.id : a.armas.principais[0]);
  const reserva = deus && !deus.principal ? deus.id : null;
  const sugeridos = [...new Set([...f.armas, ...(deus ? [deus.id] : []), ...a.armas.principais, ...a.armas.secundarias,
                                 ...pj().itens_basicos, ...a.itens.essenciais, ...f.itens, ...a.itens.opcionais])];
  const marcar = new Set([principal, porId[principal]?.municao, reserva, porId[reserva]?.municao,
                          ...pj().itens_basicos, ...a.itens.essenciais, ...f.itens].filter(Boolean));
  const linha = (id) => {
    const i = porId[id];
    const cada = i.quantidade ? " cada" : "";
    const preco = emPontos() ? `${i.custo} ponto${i.custo === 1 ? "" : "s"}${cada}`
      : i.preco == null ? "a combinar" : dolares(i.preco) + cada + (i.preco_estimado ? " (estimado)" : "");
    const detalhe = [i.resumo, i.notas, preco].filter(Boolean).join(" · ");
    const opcao = caixa("pj-item", id, marcar.has(id), i.nome, detalhe, i.descricao || "");
    if (!i.quantidade) return opcao;
    return `<div class="opcao-com-quantidade">${opcao}
      <label class="quantidade"><span>Qtd.</span><input type="number" data-quantidade="${escapar(id)}"
        min="1" max="${pj().quantidade_maxima}" value="1" aria-label="Quantidade de ${escapar(i.nome)}"></label></div>`;
  };
  const porCategoria = {};
  pj().catalogo.filter((i) => !sugeridos.includes(i.id))
    .forEach((i) => (porCategoria[i.categoria] ||= []).push(linha(i.id)));
  el("pj-equipamento-grupos").innerHTML =
    grupo(`Sugeridos para ${a.nome} (${f.nome})`, sugeridos.filter((id) => porId[id]).map(linha).join("")) +
    Object.entries(porCategoria).map(([cat, itens]) => grupo(cat, itens.join(""), false)).join("");
  atualizarContadorDeEquipamento();
}

const custoEmPontos = (r) => r.beneficio - r.ajuste_de_pontos;

// Passo "Companheiro": nenhum, ou um animal comprado (o preço sai do dinheiro, não dos pontos).
function desenharCompanheiros() {
  const opcao = (id, rotulo, detalhe, dica, marcado) => `<label class="opcao" title="${escapar(dica)}">
    <input type="radio" name="pj-companheiro" value="${escapar(id)}" ${marcado ? "checked" : ""}>
    <span>${escapar(rotulo)}</span>${detalhe ? `<small>${escapar(detalhe)}</small>` : ""}</label>`;
  el("pj-companheiro-lista").innerHTML = opcao("", "Nenhum", "só o que vier com os itens", "", true) + pj().companheiros
    .map((c) => opcao(c.id, c.nome, `NP ${c.np} · ${dolares(c.preco)}`, c.descricao, false)).join("");
  el("pj-bloco-compra-animal").hidden = !temCompanheiros();
  el("pj-bloco-parceiro").hidden = !temParceiros();
  const parceiro = (id, rotulo, dica, detalhe) => `<label class="opcao" title="${escapar(dica)}">
    <input type="radio" name="pj-parceiro" value="${escapar(id)}" ${id ? "" : "checked"}>
    <span>${escapar(rotulo)}</span>${detalhe ? `<small>${escapar(detalhe)}</small>` : ""}</label>`;
  el("pj-parceiro-lista").innerHTML = parceiro("", "Nenhum", "", "") +
    (pj().parceiros || []).map((p) => parceiro(p.id, p.nome, p.descricao, textoDoParceiro(p))).join("");
  atualizarCompanheiros();
}

const textoDoParceiro = (p) => `NP ${p.np} · ${p.total_pp} PP de ficha · Parceiro ${p.graduacao} = ${p.graduacao} PP`;

// O Parceiro precisa caber no NP do personagem (livro básico, vantagem Parceiro).
function atualizarParceiros() {
  if (!temParceiros()) return;
  const np = Number(el("pj-np").value);
  document.querySelectorAll('input[name="pj-parceiro"]').forEach((radio) => {
    const p = pj().parceiros.find((x) => x.id === radio.value);
    if (!p) return;
    radio.disabled = p.np > np;
    if (radio.disabled && radio.checked) document.querySelector('input[name="pj-parceiro"][value=""]').checked = true;
    radio.closest("label").querySelector("small").textContent =
      textoDoParceiro(p) + (p.np > np ? ` · a partir do NP ${p.np}` : "");
  });
}

// Quanto sobra depois do animal. No sorteio de equipamento, o animal que não cabe no dinheiro fica desabilitado;
// em "Escolher", ele entra na conta da compra (e o excesso segue a regra de dívida ou pontos).
function atualizarCompanheiros() {
  atualizarParceiros();
  if (!temCompanheiros() || emPontos()) return;
  const dinheiro = riquezaPj().dinheiro;
  const manual = modo("pj-equipamento-modo") === "manual";
  document.querySelectorAll('input[name="pj-companheiro"]').forEach((radio) => {
    const c = pj().companheiros.find((x) => x.id === radio.value);
    if (!c) return;
    const naoCabe = !manual && c.preco > dinheiro;
    radio.disabled = naoCabe;
    if (naoCabe && radio.checked) document.querySelector('input[name="pj-companheiro"][value=""]').checked = true;
    radio.closest("label").querySelector("small").textContent = `NP ${c.np} · ${dolares(c.preco)}` + (manual ? ""
      : naoCabe ? ` · não cabe em ${dolares(dinheiro)}` : ` · sobram ${dolares(dinheiro - c.preco)} para o resto`);
  });
  el("pj-companheiro-nota").textContent = manual
    ? "Armas e itens está em \"Escolher\": o animal entra na conta da compra, junto com os itens marcados."
    : `Dinheiro do personagem: ${dolares(dinheiro)}. O animal é pago primeiro; as armas e os itens sorteados ` +
      "dividem o que sobrar, e o que não couber fica de fora (a ficha diz o quê).";
}

// Preço do animal escolhido, para a conta da compra em "Escolher" (se o item já está marcado, não conta duas vezes).
function precoDoCompanheiro() {
  const c = temCompanheiros() && pj().companheiros.find((x) => x.id === companheiroEscolhido());
  if (!c || document.querySelector(`input[name="pj-item"][value="${CSS.escape(c.item)}"]:checked`)) return 0;
  return c.preco;
}

// Quantidade escolhida de um item (comida, munição, bebida); os outros itens valem sempre 1.
function quantidadeDe(id) {
  const campo = document.querySelector(`input[data-quantidade="${CSS.escape(id)}"]`);
  const valor = Math.floor(Number(campo?.value));
  return valor >= 1 ? Math.min(valor, pj().quantidade_maxima) : 1;
}

function totalDosItens() {
  const porId = Object.fromEntries(pj().catalogo.map((i) => [i.id, i]));
  return [...document.querySelectorAll('input[name="pj-item"]:checked')]
    .reduce((soma, c) => soma + ((emPontos() ? porId[c.value].custo : porId[c.value].preco) || 0) * quantidadeDe(c.value), 0)
    + (emPontos() ? 0 : dinheiroDosImplantes() + precoDoCompanheiro());
}

// Cyberware escolhido também sai do dinheiro (cyberpunk), quando o modo de implantes é "Escolher".
function dinheiroDosImplantes() {
  if (!temImplantes() || !pj().implantes_em_dinheiro || modo("pj-implantes-modo") !== "manual") return 0;
  const porId = Object.fromEntries(pj().implantes.map((i) => [i.id, i]));
  return [...document.querySelectorAll('input[name="pj-implante"]:checked')]
    .reduce((soma, c) => soma + precoDoImplante(porId[c.value]), 0);
}

// Mesma regra do servidor: a condição mais barata, sem descer da atual, cujo dinheiro cobre o total.
function riquezaQuePaga(total) {
  const atual = riquezaPj();
  const opcoesQueCobrem = pj().riqueza.filter((r) => r.dinheiro >= total && custoEmPontos(r) >= custoEmPontos(atual));
  opcoesQueCobrem.sort((a, b) => custoEmPontos(a) - custoEmPontos(b) || a.dinheiro - b.dinheiro);
  return opcoesQueCobrem[0] || null;
}

// PP extras que a compra vai consumir (só quando passou do dinheiro e o jogador escolheu pagar com pontos).
function pontosExtrasDaCompra() {
  if (modo("pj-equipamento-modo") !== "manual" || modo("pj-excesso") !== "pontos") return 0;
  const total = totalDosItens();
  if (total <= riquezaPj().dinheiro) return 0;
  const nova = riquezaQuePaga(total);
  return nova ? custoEmPontos(nova) - custoEmPontos(riquezaPj()) : 0;
}

function atualizarContadorDeEquipamento() {
  if (emPontos()) {
    const pontos = totalDosItens();
    const graduacoes = graduacoesDeEquipamento(pontos);
    el("pj-equipamento-contador").textContent =
      `Total: ${pontos} pontos de equipamento = Equipamento ${graduacoes} (${graduacoes} PP, ` +
      `${graduacoes * 5} pontos; sobram ${graduacoes * 5 - pontos}). Armas que não couberem no NP ficam de fora.`;
    el("pj-excesso").hidden = true;
    atualizarContadorDeVantagens();
    return;
  }
  const total = totalDosItens();
  const dinheiro = riquezaPj().dinheiro;
  const passou = total > dinheiro;
  const contador = el("pj-equipamento-contador");
  contador.textContent = `Total: ${dolares(total)} de ${dolares(dinheiro)}` +
    (passou ? ` — passa ${dolares(total - dinheiro)} do dinheiro.` : ` · faltam gastar ${dolares(dinheiro - total)}.`) +
    (dinheiroDosImplantes() ? ` (inclui ${dolares(dinheiroDosImplantes())} de cyberware)` : "") +
    (precoDoCompanheiro() ? ` (inclui ${dolares(precoDoCompanheiro())} do companheiro)` : "") +
    " Armas que não couberem no NP ficam de fora e o dinheiro volta.";
  contador.classList.toggle("aviso", passou);
  atualizarCompanheiros();

  el("pj-excesso").hidden = !passou;
  if (passou) {
    const nova = riquezaQuePaga(total);
    const opcaoPontos = document.querySelector('input[name="pj-excesso"][value="pontos"]');
    opcaoPontos.disabled = !nova;
    if (!nova) document.querySelector('input[name="pj-excesso"][value="divida"]').checked = true;
    el("pj-excesso-pontos").textContent = nova
      ? `Pagar com pontos: subir para ${nova.nome} (${dolares(nova.dinheiro)}), ` +
        `custa ${custoEmPontos(nova) - custoEmPontos(riquezaPj())} PP a mais`
      : "Pagar com pontos: nenhuma condição financeira cobre esse valor";
    el("pj-excesso-divida").textContent =
      `Ficar devendo ${dolares(total - dinheiro)} (a ficha sai com a dívida anotada; combine com o mestre)`;
  }
  atualizarContadorDeVantagens();
}

function atualizarListasDeEscolha() {
  el("pj-vantagens-lista").hidden = modo("pj-vantagens-modo") !== "manual";
  el("pj-equipamento-lista").hidden = modo("pj-equipamento-modo") !== "manual";
  if (temImplantes()) el("pj-implantes-lista").hidden = modo("pj-implantes-modo") !== "manual";
  desenharVantagens();
  desenharEquipamento();
  desenharImplantes();
}

function prepararAbaJogador() {
  // Nível da campanha: o endereço (?np=5, para o mestre mandar o link à mesa) vale mais que o lembrado no navegador.
  el("pj-np-campanha").innerHTML = '<option value="">Em branco: cada ficha escolhe</option>' +
    pj().nps.map((np) => `<option value="${np}">NP ${np} (${np * 15} PP)</option>`).join("");
  let campanha = new URLSearchParams(location.search).get("np");
  if (!campanha) {
    try { campanha = localStorage.getItem(chaveDaCampanha()); } catch { /* armazenamento indisponível */ }
  }
  el("pj-np-campanha").value = pj().nps.includes(Number(campanha)) ? String(Number(campanha)) : "";
  el("pj-arquetipo").innerHTML = opcoesComMinimo(pj().arquetipos, (a) => a.nome, npMinimoDaClasse);
  escolherHabilitada(el("pj-arquetipo"));
  el("pj-np").innerHTML = pj().nps.map((np) => `<option value="${np}">NP ${np} (${np * 15} PP)</option>`).join("");
  el("pj-np").value = pj().np_padrao;
  el("pj-riqueza").innerHTML = opcoesDeSelect(pj().riqueza);
  el("pj-riqueza").value = pj().riqueza.some((r) => r.id === "classe_media") ? "classe_media" : pj().riqueza[0].id;
  el("pj-riqueza-campo").hidden = emPontos();
  el("pj-bloco-implantes").hidden = !temImplantes();
  el("pj-passo-implantes-aba").hidden = !temImplantes();
  el("pj-implantes-titulo").textContent = pj().rotulo_poderes;
  el("pj-implantes-aba").textContent = pj().rotulo_poderes;
  el("pj-bloco-equipamento").querySelector("legend").textContent =
    emPontos() ? "Armas e itens (pagos com a vantagem Equipamento)" : "Armas e itens";
  el("pj-motivacao").innerHTML = pj().motivacoes
    .map((m) => `<option value="${escapar(m.nome)}" title="${escapar(m.exemplo)}">${escapar(m.nome)}</option>`).join("");
  // Na fantasia, arquétipo e foco viram classe e subclasse.
  document.querySelectorAll("[data-rotulo-arquetipo]").forEach((e) => { e.textContent = pj().rotulo_arquetipo; });
  document.querySelectorAll("[data-rotulo-foco]").forEach((e) => { e.textContent = pj().rotulo_foco; });
  el("pj-passo-raca-aba").hidden = !temRacas();
  if (temRacas()) el("pj-raca").innerHTML = opcoesDeSelect(pj().racas);
  el("pj-passo-companheiro-aba").hidden = !temPassoCompanheiro();
  desenharCompanheiros();

  const atualizarRaca = () => {
    if (!temRacas()) return;
    const r = racaPj();
    el("pj-raca-descricao").textContent = r.descricao;
    el("pj-raca-tracos").innerHTML = r.tracos.map((t) => `<li>${escapar(t)}</li>`).join("");
    el("pj-raca-custo").textContent = `Custo no NP ${npPj()}: ${custoDaRaca()} PP.`;
    atualizarContadorDeVantagens();
  };
  el("pj-raca").addEventListener("change", atualizarRaca);

  const quizRaca = pj().quiz_raca;
  const blocoQuiz = el("pj-quiz-raca");
  if (temRacas() && quizRaca && Array.isArray(quizRaca.perguntas) && quizRaca.perguntas.length) {
    blocoQuiz.hidden = false;
    blocoQuiz.open = false;
    el("pj-quiz-raca-titulo").textContent = quizRaca.titulo || "Teste do Chapéu Seletor";
    el("pj-quiz-raca-descricao").textContent = quizRaca.descricao || "";
    const embaralhar = (lista) => {
      const copia = [...lista];
      for (let i = copia.length - 1; i > 0; i -= 1) {
        const j = Math.floor(Math.random() * (i + 1));
        [copia[i], copia[j]] = [copia[j], copia[i]];
      }
      return copia;
    };
    el("pj-quiz-raca-perguntas").innerHTML = quizRaca.perguntas.map((p, idx) => {
      const opcoes = embaralhar(p.opcoes).map((op) =>
        `<label class="quiz-opcao"><input type="radio" name="pj-quiz-q-${idx}" value="${escapar(op.raca)}"> ${escapar(op.texto)}</label>`
      ).join("");
      return `<fieldset class="quiz-pergunta"><legend>${escapar(p.texto)}</legend><div class="quiz-opcoes">${opcoes}</div></fieldset>`;
    }).join("");
    const divResultado = el("pj-quiz-raca-resultado");
    divResultado.hidden = true;
    divResultado.innerHTML = "";

    el("pj-quiz-raca-calcular").onclick = () => {
      const contagem = {};
      let respondidas = 0;
      quizRaca.perguntas.forEach((_, idx) => {
        const marcado = document.querySelector(`input[name="pj-quiz-q-${idx}"]:checked`);
        if (marcado) {
          respondidas += 1;
          contagem[marcado.value] = (contagem[marcado.value] || 0) + 1;
        }
      });
      divResultado.hidden = false;
      if (!respondidas) {
        divResultado.innerHTML = "<p>Responda a pelo menos uma pergunta para o Chapéu Seletor indicar sua Casa.</p>";
        return;
      }
      const maior = Math.max(...Object.values(contagem));
      const empatadas = Object.keys(contagem).filter((id) => contagem[id] === maior);
      const nomeDe = (id) => (pj().racas.find((r) => r.id === id) || {}).nome || id;
      const placar = Object.entries(contagem)
        .sort((a, b) => b[1] - a[1])
        .map(([id, pts]) => `${escapar(nomeDe(id))}: ${pts}`)
        .join(" · ");

      el("pj-raca").value = empatadas[0];
      atualizarRaca();

      if (empatadas.length === 1) {
        divResultado.innerHTML = `<p><strong>Casa indicada: ${escapar(nomeDe(empatadas[0]))}</strong> (selecionada acima).</p><small>Placar (${respondidas}/${quizRaca.perguntas.length}): ${placar}</small>`;
      } else {
        const botoes = empatadas.map((id) =>
          `<button type="button" class="botao pequeno" data-quiz-escolher="${escapar(id)}">Escolher ${escapar(nomeDe(id))}</button>`
        ).join("");
        divResultado.innerHTML = `<p><strong>Empate do Chapéu Seletor!</strong> Você pode escolher entre: ${empatadas.map((id) => `<strong>${escapar(nomeDe(id))}</strong>`).join(" ou ")}.</p><div class="botoes">${botoes}</div><small>Placar (${respondidas}/${quizRaca.perguntas.length}): ${placar}</small>`;
        divResultado.querySelectorAll("[data-quiz-escolher]").forEach((btn) => {
          btn.addEventListener("click", () => {
            el("pj-raca").value = btn.dataset.quizEscolher;
            atualizarRaca();
            divResultado.querySelector("p").innerHTML = `<strong>Casa escolhida: ${escapar(nomeDe(btn.dataset.quizEscolher))}</strong> (selecionada acima).`;
          });
        });
      }
    };

    el("pj-quiz-raca-limpar").onclick = () => {
      blocoQuiz.querySelectorAll('input[type="radio"]:checked').forEach((r) => { r.checked = false; });
      divResultado.hidden = true;
      divResultado.innerHTML = "";
    };
  } else {
    blocoQuiz.hidden = true;
  }

  const varinhasCfg = pj().varinhas;
  const blocoVarinha = el("pj-bloco-varinha");
  const dadosDaVarinha = () => {
    if (!varinhasCfg || !el("pj-varinha-nucleo").value) return null;
    return {
      nucleo: el("pj-varinha-nucleo").value,
      madeira: el("pj-varinha-madeira").value,
      comprimento: el("pj-varinha-comprimento").value,
      flexibilidade: el("pj-varinha-flexibilidade").value,
      escola_bonus: el("pj-varinha-escola-bonus").value,
      escola_redutor: el("pj-varinha-escola-redutor").value,
    };
  };
  if (varinhasCfg && Array.isArray(varinhasCfg.nucleos) && varinhasCfg.nucleos.length) {
    blocoVarinha.hidden = false;
    blocoVarinha.open = false;
    el("pj-varinha-titulo").textContent = varinhasCfg.titulo || "Personalizar Varinha (0 PP)";
    el("pj-varinha-descricao").textContent = varinhasCfg.descricao || "";
    el("pj-varinha-nucleo").innerHTML = '<option value="">Não personalizar (varinha padrão)</option>' +
      varinhasCfg.nucleos.map((n) => `<option value="${escapar(n.id)}">${escapar(n.nome)}</option>`).join("");
    el("pj-varinha-madeira").innerHTML = varinhasCfg.madeiras
      .map((m) => `<option value="${escapar(m.id)}">${escapar(m.nome)}</option>`).join("");
    el("pj-varinha-comprimento").innerHTML = (varinhasCfg.comprimentos || [])
      .map((c) => `<option value="${escapar(c)}">${escapar(c)}</option>`).join("");
    el("pj-varinha-flexibilidade").innerHTML = (varinhasCfg.flexibilidades || [])
      .map((f) => `<option value="${escapar(f)}">${escapar(f)}</option>`).join("");
    const escolasOpcoes = (varinhasCfg.escolas || [])
      .map((esc) => `<option value="${escapar(esc)}">${escapar(esc)}</option>`).join("");
    el("pj-varinha-escola-bonus").innerHTML = escolasOpcoes;
    el("pj-varinha-escola-redutor").innerHTML = escolasOpcoes;
    if ((varinhasCfg.escolas || []).length > 1) {
      el("pj-varinha-escola-redutor").value = varinhasCfg.escolas[1];
    }

    const atualizarVarinha = () => {
      const nid = el("pj-varinha-nucleo").value;
      const nucleo = varinhasCfg.nucleos.find((n) => n.id === nid);
      const madeira = varinhasCfg.madeiras.find((m) => m.id === el("pj-varinha-madeira").value);
      el("pj-varinha-madeira-traco").textContent = madeira?.traco || "";
      if (!nucleo) {
        el("pj-varinha-nucleo-regra").textContent = "";
        el("pj-varinha-escola-bonus-campo").hidden = true;
        el("pj-varinha-escola-redutor-campo").hidden = true;
        el("pj-varinha-resumo").textContent = "Nenhuma personalização selecionada (usa a varinha padrão do equipamento).";
        return;
      }
      el("pj-varinha-nucleo-regra").textContent = nucleo.regra || "";
      el("pj-varinha-escola-bonus-campo").hidden = !nucleo.usa_bonus;
      el("pj-varinha-escola-redutor-campo").hidden = !nucleo.usa_redutor;
      if (nucleo.escola_padrao && el("pj-varinha-escola-bonus").dataset.auto !== "false") {
        el("pj-varinha-escola-bonus").value = nucleo.escola_padrao;
      }
      if (nucleo.usa_redutor && el("pj-varinha-escola-redutor").value === el("pj-varinha-escola-bonus").value) {
        const outra = (varinhasCfg.escolas || []).find((e) => e !== el("pj-varinha-escola-bonus").value);
        if (outra) el("pj-varinha-escola-redutor").value = outra;
      }
      el("pj-varinha-resumo").textContent =
        `${madeira ? `${madeira.nome}, ` : ""}${nucleo.nome}, ${el("pj-varinha-comprimento").value}, ` +
        `${el("pj-varinha-flexibilidade").value} (0 PP).`;
    };
    el("pj-varinha-nucleo").onchange = () => {
      el("pj-varinha-escola-bonus").dataset.auto = "";
      atualizarVarinha();
    };
    el("pj-varinha-madeira").onchange = atualizarVarinha;
    el("pj-varinha-comprimento").onchange = atualizarVarinha;
    el("pj-varinha-flexibilidade").onchange = atualizarVarinha;
    el("pj-varinha-escola-bonus").onchange = () => {
      el("pj-varinha-escola-bonus").dataset.auto = "false";
      atualizarVarinha();
    };
    el("pj-varinha-escola-redutor").onchange = atualizarVarinha;
    el("pj-varinha-sortear").onclick = () => {
      const escolher = (lista) => lista[Math.floor(Math.random() * lista.length)];
      const n = escolher(varinhasCfg.nucleos);
      el("pj-varinha-nucleo").value = n.id;
      el("pj-varinha-madeira").value = escolher(varinhasCfg.madeiras).id;
      if ((varinhasCfg.comprimentos || []).length) el("pj-varinha-comprimento").value = escolher(varinhasCfg.comprimentos);
      if ((varinhasCfg.flexibilidades || []).length) el("pj-varinha-flexibilidade").value = escolher(varinhasCfg.flexibilidades);
      if ((varinhasCfg.escolas || []).length > 1) {
        const b = n.escola_padrao || escolher(varinhasCfg.escolas);
        el("pj-varinha-escola-bonus").value = b;
        el("pj-varinha-escola-redutor").value = escolher(varinhasCfg.escolas.filter((e) => e !== b));
      }
      atualizarVarinha();
    };
    atualizarVarinha();
  } else {
    blocoVarinha.hidden = true;
  }

  const quadribolCfg = pj().quadribol;
  const blocoQuadribol = el("pj-bloco-quadribol");
  if (quadribolCfg && Array.isArray(quadribolCfg.posicoes) && quadribolCfg.posicoes.length) {
    blocoQuadribol.hidden = false;
    blocoQuadribol.open = false;
    el("pj-quadribol-titulo").textContent = quadribolCfg.titulo || "Posição de Quadribol (opcional — 0 PP)";
    el("pj-quadribol-descricao").textContent = quadribolCfg.descricao || "";
    const selectPos = el("pj-quadribol-posicao");
    selectPos.innerHTML = '<option value="">Não joga Quadribol / Sem posição</option>' +
      quadribolCfg.posicoes.map((p) => `<option value="${escapar(p.id)}">${escapar(p.nome)}</option>`).join("");
    const atualizarQuadribol = () => {
      const pos = quadribolCfg.posicoes.find((p) => p.id === selectPos.value);
      el("pj-quadribol-resumo").textContent = pos
        ? `${pos.papel}. Perícias: ${pos.pericias}. Manobras: ${pos.manobras}.`
        : "Nenhuma posição destacada na ficha.";
    };
    selectPos.onchange = atualizarQuadribol;
    atualizarQuadribol();
  } else {
    blocoQuadribol.hidden = true;
  }

  // O foco pode trocar o conceito e as sugestões de complicação da classe (ex.: o bruxo caçador de monstros).
  // Abaixo do NP mínimo da subclasse (ou da variante escolhida) os poderes essenciais não cabem. Com nível da
  // campanha, o NP fica travado nele (e a subclasse já veio filtrada); sem, todos os NPs ficam na lista, os de
  // baixo com aviso, e o passo não avança enquanto o NP estiver abaixo do mínimo.
  const atualizarAvisoDoNp = () => {
    const minimo = focoPj().np_minimo || pj().nps[0];
    const abaixo = npPj() < minimo;
    let texto = npCampanha() ? "NP da campanha, escolhido no primeiro passo. " : "";
    texto += "Personagem de jogador gasta exatamente 15 PP por NP.";
    if (minimo > pj().nps[0]) {
      texto += ` ${abaixo ? "Atenção: " : ""}${focoPj().nome} precisa de NP ${minimo} ou mais: abaixo disso, ` +
        `${pj().rotulo_poderes.toLowerCase()} essenciais não cabem nos pontos.`;
    }
    el("pj-np-descricao").textContent = texto;
    el("pj-np-descricao").classList.toggle("aviso-texto", abaixo);
  };
  const atualizarNpsPermitidos = () => {
    const minimo = focoPj().np_minimo || pj().nps[0];
    const anterior = npPj();
    const nps = npCampanha() ? [npCampanha()] : pj().nps;
    el("pj-np").innerHTML = nps.map((np) => `<option value="${np}">NP ${np} (${np * 15} PP)` +
      `${np < minimo ? ` — abaixo do mínimo (NP ${minimo})` : ""}</option>`).join("");
    el("pj-np").disabled = Boolean(npCampanha());
    el("pj-np").value = npCampanha() || (nps.includes(anterior) ? anterior : pj().np_padrao);
    atualizarAvisoDoNp();
    if (npPj() !== anterior) el("pj-np").dispatchEvent(new Event("change"));
  };
  const atualizarVariante = () => {
    const v = focoBasePj().variantes.find((x) => x.id === el("pj-variante").value);
    el("pj-variante-descricao").textContent = v ? v.descricao_curta : "O gerador sorteia uma.";
    atualizarNpsPermitidos();
    el("pj-conceito").textContent = arquetipoPj().conceito;
    desenharVantagens();
    desenharEquipamento();
    desenharImplantes();
    sugestoesDoArquetipo();
  };
  el("pj-panteao-campo").hidden = !temDivindades();
  el("pj-divindade-campo").hidden = !temDivindades();
  if (temDivindades()) {
    el("pj-panteao").innerHTML = '<option value="">Todos os panteões</option>' + opcoesDeSelect(pj().divindades.panteoes);
  }
  const atualizarDivindade = () => {
    el("pj-dogma").hidden = true;
    if (!temDivindades()) return;
    const d = divindadePj();
    const valor = el("pj-divindade").value;
    let texto;
    if (d) {
      const arma = armaDaDivindade();
      texto = `${d.titulo}. Arma: ${arma.nome} (${arma.principal ? "principal" : "de reserva"}). ` +
        `Perícias: ${d.pericias.join(", ")}. Dogma (${d.dogma.nome}): ${d.dogma.detalhe}`;
      el("pj-dogma").textContent = `O dogma de ${d.nome} entra na ficha como mais uma complicação: ` +
        `${d.dogma.nome} (${d.dogma.detalhe})`;
      el("pj-dogma").hidden = false;
    } else if (valor === "") {
      texto = `O ${arquetipoBase().nome.toLowerCase()} precisa servir a um deus: escolha um ou deixe o gerador sortear.`;
    } else if (valor === "sortear") {
      texto = divindadesPossiveis().length === 0
        ? `Nenhuma divindade deste panteão concede ${focoBasePj().nome}. Escolha outro panteão.`
        : classeDosDominios() ? `O gerador sorteia uma divindade que concede ${focoBasePj().nome}.`
          : "O gerador sorteia uma.";
    } else {
      texto = "O personagem não serve a nenhum deus.";
    }
    el("pj-divindade-descricao").textContent = texto;
    desenharEquipamento();
  };
  // A lista muda com a classe, com o domínio e com o panteão. Nas classes em que é opcional, o padrão é "Sem
  // divindade"; no clérigo, o jogador tem de escolher (um deus ou o sorteio) antes de sair do passo.
  // manterEscolha: false ao trocar de classe, para a escolha de uma classe não vazar para a outra.
  const atualizarListaDeDivindades = (manterEscolha = true) => {
    if (!temDivindades()) return;
    const anterior = manterEscolha ? el("pj-divindade").value : null;
    const obrigatoria = divindadeObrigatoria();
    const panteao = pj().divindades.panteoes.find((p) => p.id === el("pj-panteao").value);
    el("pj-panteao-descricao").textContent = panteao ? panteao.descricao : "";
    el("pj-divindade-rotulo").textContent = obrigatoria ? "Divindade (obrigatória)" : "Divindade (opcional)";
    el("pj-divindade").innerHTML =
      (obrigatoria ? '<option value="" disabled>Escolha uma divindade</option>'
        : '<option value="nenhuma">Sem divindade</option>') +
      '<option value="sortear">Sortear (procedural)</option>' +
      opcoesDeSelect(divindadesPossiveis(), (d) => (panteao ? d.nome : `${d.nome} (${d.panteao})`));
    const valores = [...el("pj-divindade").options].map((o) => o.value);
    el("pj-divindade").value = anterior !== null && valores.includes(anterior) ? anterior
      : obrigatoria ? "" : "nenhuma";
    atualizarDivindade();
  };
  // manter: true quando a lista é refeita sem o jogador ter trocado a escolha (mudou o nível da campanha);
  // a escolha fica, se continuar possível.
  const atualizarFoco = (manter = false) => {
    const f = focoBasePj();
    const anterior = el("pj-variante").value;
    el("pj-variante-campo").hidden = f.variantes.length === 0;
    el("pj-variante-rotulo").textContent = f.rotulo_variante;
    el("pj-variante").innerHTML = '<option value="">Sortear</option>' +
      opcoesComMinimo(f.variantes.map((v) => ({ ...v, nome: v.nome_curto })), (v) => v.nome, (v) => v.np_minimo);
    if (manter) el("pj-variante").value = anterior;
    escolherHabilitada(el("pj-variante"));
    el("pj-foco-descricao").textContent = f.descricao;
    atualizarVariante();
    atualizarListaDeDivindades();
  };
  const atualizarArquetipo = (manter = false) => {
    const anterior = el("pj-foco").value;
    el("pj-foco").innerHTML = opcoesComMinimo(arquetipoBase().focos, (f) => f.nome, (f) => f.np_minimo);
    if (manter) el("pj-foco").value = anterior;
    escolherHabilitada(el("pj-foco"));
    atualizarFoco(manter);
    atualizarListaDeDivindades(manter);
  };
  const atualizarCampanha = () => {
    try { localStorage.setItem(chaveDaCampanha(), el("pj-np-campanha").value); } catch { /* armazenamento indisponível */ }
    const campanha = npCampanha();
    el("pj-np-campanha-descricao").textContent = campanha
      ? `Todas as fichas saem no NP ${campanha}. Classes e ${pj().rotulo_foco.toLowerCase()}s que só cabem ` +
        "num NP maior ficam desabilitadas."
      : "Em branco, cada ficha escolhe o NP. Opções que pedem um NP maior aparecem com o aviso do mínimo.";
    const classe = el("pj-arquetipo").value;
    el("pj-arquetipo").innerHTML = opcoesComMinimo(pj().arquetipos, (a) => a.nome, npMinimoDaClasse);
    el("pj-arquetipo").value = classe;
    escolherHabilitada(el("pj-arquetipo"));
    atualizarArquetipo(el("pj-arquetipo").value === classe);
  };
  const atualizarRiqueza = () => {
    el("pj-riqueza-descricao").textContent = riquezaPj().descricao;
    atualizarContadorDeEquipamento();
    atualizarContadorDeVantagens();
  };
  el("pj-arquetipo").addEventListener("change", () => atualizarArquetipo());
  el("pj-foco").addEventListener("change", () => atualizarFoco());
  el("pj-np-campanha").addEventListener("change", atualizarCampanha);
  el("pj-variante").addEventListener("change", () => { atualizarVariante(); atualizarDivindade(); });
  el("pj-panteao").addEventListener("change", atualizarListaDeDivindades);
  el("pj-divindade").addEventListener("change", atualizarDivindade);
  el("pj-riqueza").addEventListener("change", atualizarRiqueza);
  // O NP muda o custo da raça e a graduação das magias que o acompanham.
  el("pj-np").addEventListener("change", () => {
    atualizarAvisoDoNp();
    atualizarRaca();
    desenharImplantes(true);
    atualizarContadorDeEquipamento();
  });
  document.querySelectorAll('input[name="pj-vantagens-modo"], input[name="pj-equipamento-modo"], input[name="pj-implantes-modo"]')
    .forEach((r) => r.addEventListener("change", () => {
      el("pj-vantagens-lista").hidden = modo("pj-vantagens-modo") !== "manual";
      el("pj-equipamento-lista").hidden = modo("pj-equipamento-modo") !== "manual";
      el("pj-implantes-lista").hidden = modo("pj-implantes-modo") !== "manual";
      atualizarContadorDeEquipamento();
    }));
  el("pj-implantes-grupos").addEventListener("change", atualizarContadorDeEquipamento);
  el("pj-vantagens-grupos").addEventListener("change", atualizarContadorDeVantagens);
  el("pj-equipamento-grupos").addEventListener("change", atualizarContadorDeEquipamento);
  el("pj-companheiro-lista").addEventListener("change", atualizarContadorDeEquipamento);
  el("pj-parceiro-lista").addEventListener("change", atualizarContadorDeVantagens);
  // Mexer na quantidade já marca o item.
  el("pj-equipamento-grupos").addEventListener("input", (evento) => {
    const id = evento.target.dataset.quantidade;
    if (id === undefined) return;
    const item = document.querySelector(`input[name="pj-item"][value="${CSS.escape(id)}"]`);
    if (item) item.checked = true;
    atualizarContadorDeEquipamento();
  });
  document.querySelectorAll('input[name="pj-excesso"]').forEach((r) => r.addEventListener("change", atualizarContadorDeVantagens));
  atualizarCampanha();
  atualizarRiqueza();
  atualizarRaca();
  atualizarListasDeEscolha();

  el("pj-adicionar-complicacao").addEventListener("click", () =>
    el("pj-complicacoes").appendChild(linhaDeComplicacao(pj().complicacoes[0].nome)));
  el("pj-sortear").addEventListener("click", async () => {
    try {
      const dados = await chamar("/api/jogador/complicacoes", { arquetipo: el("pj-arquetipo").value,
                                                                foco: el("pj-foco").value,
                                                                variante: el("pj-variante").value });
      preencherComplicacoes(dados.complicacoes);
    } catch (erro) {
      mostrarMensagem(erro.message, true);
    }
  });

  el("formulario-pj").addEventListener("submit", (evento) => {
    evento.preventDefault();
    // Enter num campo antes do último passo só avança; a ficha sai no passo "Ficha".
    if (passoAtual !== "ficha") {
      avancarPasso(1);
      return;
    }
    const complicacoes = [{ categoria: "motivacao", nome: el("pj-motivacao").value,
                            detalhe: el("pj-motivacao-detalhe").value }];
    document.querySelectorAll("#pj-complicacoes .linha-complicacao").forEach((linha) => complicacoes.push({
      categoria: "complicacao",
      nome: linha.querySelector(".pj-complicacao").value,
      detalhe: linha.querySelector(".pj-complicacao-detalhe").value,
    }));
    const marcados = (nome) => [...document.querySelectorAll(`input[name="${nome}"]:checked`)].map((c) => c.value);
    gerarPersonagem({
      nome: el("pj-nome").value,
      jogador: el("pj-jogador").value,
      arquetipo: el("pj-arquetipo").value,
      raca: temRacas() ? el("pj-raca").value : "",
      np: Number(el("pj-np").value),
      foco: el("pj-foco").value,
      variante: el("pj-variante").value,
      panteao: temDivindades() ? el("pj-panteao").value : "",
      divindade: temDivindades() ? el("pj-divindade").value : "",
      riqueza: el("pj-riqueza").value,
      complicacoes,
      vantagens: modo("pj-vantagens-modo") === "manual"
        ? { modo: "manual", nomes: marcados("pj-vantagem") } : { modo: "auto" },
      companheiro: temCompanheiros() ? companheiroEscolhido() : "",
      parceiro: temParceiros() ? parceiroEscolhido() : "",
      equipamento: modo("pj-equipamento-modo") === "manual"
        ? { modo: "manual", ids: marcados("pj-item"), excesso: modo("pj-excesso"),
            quantidades: Object.fromEntries(marcados("pj-item").filter((id) => quantidadeDe(id) > 1)
              .map((id) => [id, quantidadeDe(id)])) }
        : { modo: "auto" },
      implantes: modo("pj-implantes-modo") === "manual"
        ? { modo: "manual", ids: marcados("pj-implante") } : { modo: "auto" },
      varinha: dadosDaVarinha(),
      quadribol: quadribolCfg ? (el("pj-quadribol-posicao").value || null) : null,
    });
  });
  el("pj-outra-versao").addEventListener("click", () => gerarPersonagem(estado.pj.parametros));

  el("cartao-pj").addEventListener("click", (evento) => {
    const botao = evento.target.closest("button[data-acao]");
    if (botao) acaoDeArquivo(botao.dataset.acao, estado.pj.personagem, botao.dataset.animal, botao.dataset.tipo);
  });
}

async function gerarPersonagem(parametros) {
  try {
    const dados = await chamar("/api/jogador/gerar", parametros);
    estado.pj = { parametros, personagem: dados.personagem };
    el("resultado-pj").hidden = false;
    el("cartao-pj").innerHTML = cartao(dados.personagem, { aberto: true });
    el("resultado-pj").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (erro) {
    mostrarMensagem(erro.message, true);
  }
}

// ---------------------------------------------------------------- passo a passo da ficha de jogador

const PASSOS = ["genero", "identidade", "raca", "arquetipo", "vantagens", "implantes", "equipamento", "companheiro",
  "complicacoes", "ficha"];
const passosAtivos = () => PASSOS.filter((p) => (p !== "implantes" || temImplantes()) && (p !== "raca" || temRacas())
  && (p !== "companheiro" || temPassoCompanheiro()));
let passoAtual = "genero";

// Campos obrigatórios de um passo que ainda estão vazios (a divindade do clérigo) ou fora do permitido (o NP abaixo
// do mínimo da subclasse: o aviso aparece ao escolher, mas o passo só avança com um NP em que ela cabe).
function pendenciaDoPasso(nome) {
  if (nome === "arquetipo" && npPj() < focoPj().np_minimo) {
    const campo = npCampanha() ? el("pj-foco") : el("pj-np");
    return { campo, texto: `${focoPj().nome} precisa de NP ${focoPj().np_minimo} ou mais: abaixo disso, ` +
             `${pj().rotulo_poderes.toLowerCase()} essenciais não cabem nos pontos. ` +
             (npCampanha() ? `Escolha outra ${pj().rotulo_foco.toLowerCase()}.` : "Suba o NP.") };
  }
  if (nome === "arquetipo" && temDivindades() && divindadeObrigatoria() && !el("pj-divindade").value) {
    return { campo: el("pj-divindade"),
             texto: `Escolha uma divindade para o ${arquetipoBase().nome.toLowerCase()} (ou "Sortear").` };
  }
  return null;
}

function irParaPasso(nome) {
  const ativos = passosAtivos();
  if (!ativos.includes(nome)) nome = ativos[0];
  // Não passa adiante de um passo com campo obrigatório vazio (voltar continua livre).
  const bloqueio = ativos.slice(0, ativos.indexOf(nome)).find((p) => pendenciaDoPasso(p));
  if (bloqueio) {
    const { campo, texto } = pendenciaDoPasso(bloqueio);
    mostrarMensagem(texto, true);
    if (passoAtual !== bloqueio) irParaPasso(bloqueio);
    campo.focus();
    return;
  }
  const indice = ativos.indexOf(nome);
  passoAtual = nome;
  document.querySelectorAll("#formulario-pj .passo").forEach((s) => { s.hidden = s.dataset.passo !== nome; });
  document.querySelectorAll(".passo-aba").forEach((b) => {
    b.setAttribute("aria-selected", b.dataset.passo === nome);
    b.classList.toggle("feito", ativos.indexOf(b.dataset.passo) > -1 && ativos.indexOf(b.dataset.passo) < indice);
  });
  el("pj-voltar").disabled = indice === 0;
  el("pj-proximo").hidden = indice === ativos.length - 1;
  if (nome === "ficha") desenharResumo();
  const topo = el("formulario-pj").getBoundingClientRect().top;
  if (topo < 0) el("formulario-pj").scrollIntoView({ behavior: "smooth", block: "start" });
}

function avancarPasso(direcao) {
  const ativos = passosAtivos();
  const destino = ativos[ativos.indexOf(passoAtual) + direcao];
  if (destino) irParaPasso(destino);
}

function desenharResumo() {
  const np = Number(el("pj-np").value);
  const marcados = (nome) => document.querySelectorAll(`input[name="${nome}"]:checked`).length;
  const escolha = (modoNome, nome, plural) => (modo(modoNome) === "manual"
    ? `${marcados(nome)} ${plural} à mão`
    : `${plural.endsWith("as") ? "sorteadas" : "sorteados"} de acordo com: ${arquetipoPj().nome}`);
  let equipamento = escolha("pj-equipamento-modo", "pj-item", "escolhidos");
  if (modo("pj-equipamento-modo") === "manual" && !el("pj-excesso").hidden) {
    equipamento += modo("pj-excesso") === "pontos" ? "; a diferença é paga com pontos" : "; a diferença fica como dívida";
  }
  const complicacoes = [el("pj-motivacao").value,
    ...[...document.querySelectorAll("#pj-complicacoes .pj-complicacao")].map((s) => s.value)];
  const linhas = [
    ["genero", "Gênero", opcoes.genero.nome],
    ["identidade", "Nome", el("pj-nome").value.trim() || "sorteado pelo gerador"],
    ["identidade", "Jogador", el("pj-jogador").value.trim() || "—"],
    temRacas() && ["raca", "Raça", `${racaPj().nome} (${custoDaRaca()} PP)`],
    ["arquetipo", pj().rotulo_arquetipo, `${arquetipoPj().nome} · ${pj().rotulo_foco.toLowerCase()} ${focoPj().nome}` +
      (focoBasePj().variantes.length && !el("pj-variante").value ? ` · ${focoBasePj().rotulo_variante.toLowerCase()} sorteada` : "")],
    temDivindades() && ["arquetipo", "Divindade", divindadePj()
      ? `${divindadePj().nome} (${divindadePj().panteao})`
      : el("pj-divindade").value === "sortear" ? "sorteada pelo gerador" : "nenhuma"],
    ["arquetipo", "Nível de poder", `NP ${np} (${np * 15} PP)`],
    !emPontos() && ["arquetipo", "Condição financeira", riquezaPj().nome],
    ["vantagens", "Vantagens", escolha("pj-vantagens-modo", "pj-vantagem", "escolhidas")],
    temImplantes() && ["implantes", pj().rotulo_poderes, escolha("pj-implantes-modo", "pj-implante", "escolhidos")],
    ["equipamento", "Armas e itens", equipamento],
    temCompanheiros() && ["companheiro", "Animal comprado", companheiroEscolhido()
      ? pj().companheiros.find((c) => c.id === companheiroEscolhido()).nome : "nenhum"],
    temParceiros() && ["companheiro", "Parceiro", parceiroEscolhido()
      ? `${pj().parceiros.find((p) => p.id === parceiroEscolhido()).nome} (${custoDoParceiro()} PP)` : "nenhum"],
    ["complicacoes", "Complicações", complicacoes.join(", ")],
  ].filter(Boolean);
  const passouDoOrcamento = el("pj-vantagens-contador").classList.contains("aviso") &&
    (modo("pj-vantagens-modo") === "manual" || modo("pj-equipamento-modo") === "manual" ||
     (temImplantes() && modo("pj-implantes-modo") === "manual"));
  el("pj-resumo").innerHTML = linhas.map(([passo, rotulo, valor]) =>
    `<div><dt>${escapar(rotulo)}</dt><dd>${escapar(valor)}` +
    ` <button type="button" class="link" data-ir="${passo}">alterar</button></dd></div>`).join("") +
    (passouDoOrcamento ? `<p class="aviso-texto">${escapar(el("pj-vantagens-contador").textContent)}</p>` : "");
}

function prepararPassos() {
  document.querySelectorAll(".passo-aba").forEach((b) => b.addEventListener("click", () => irParaPasso(b.dataset.passo)));
  el("pj-voltar").addEventListener("click", () => avancarPasso(-1));
  el("pj-proximo").addEventListener("click", () => avancarPasso(1));
  el("pj-resumo").addEventListener("click", (evento) => {
    const botao = evento.target.closest("button[data-ir]");
    if (botao) irParaPasso(botao.dataset.ir);
  });
  irParaPasso("genero");
}

// ---------------------------------------------------------------- início

// O gênero aparece no primeiro passo da ficha de jogador e no formulário de NPC.
function prepararGenero() {
  el("genero-descricao").textContent = opcoes.genero.descricao;
  ["genero", "npc-genero"].forEach((id) => {
    el(id).innerHTML = opcoesDeSelect(opcoes.generos);
    el(id).value = opcoes.genero.id;
    el(id).addEventListener("change", () => {
      const select = el(id);
      const nomeGenero = select.selectedOptions && select.selectedOptions[0] ? select.selectedOptions[0].textContent : "";
      mostrarCarregando(`Carregando gênero ${nomeGenero}…`);
      window.location.search = `?genero=${encodeURIComponent(select.value)}`;
    });
  });
}

window.addEventListener("pageshow", () => {
  esconderCarregando();
});

document.addEventListener("DOMContentLoaded", () => {
  prepararGenero();
  prepararAbaJogador();
  prepararPassos();
  prepararAbaNpc();
  document.querySelectorAll(".aba").forEach((b) => b.addEventListener("click", () => trocarAba(b.dataset.aba)));
  let inicial = "jogador";
  const urlAba = new URLSearchParams(location.search).get("aba");
  if (urlAba) {
    inicial = urlAba;
  } else {
    try { inicial = localStorage.getItem("aba") || inicial; } catch { /* armazenamento indisponível */ }
  }
  trocarAba(inicial);
});
