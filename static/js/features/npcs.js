// Aba Fichas de NPC: formulário, geração do grupo e troca de um NPC.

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

