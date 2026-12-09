// Aba Jogador: leitura do que está escolhido no formulário (classe, foco, raça, NP, dinheiro, divindade).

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

