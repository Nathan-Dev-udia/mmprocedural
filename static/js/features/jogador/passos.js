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

