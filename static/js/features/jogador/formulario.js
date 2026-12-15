// Aba Jogador: liga os campos do formulário (prepararAbaJogador) e gera o personagem.

function prepararSelectsIniciais() {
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
}

function prepararPassoRaca() {
  const atualizarRaca = () => {
    if (!temRacas()) return;
    const r = racaPj();
    el("pj-raca-descricao").textContent = r.descricao;
    el("pj-raca-tracos").innerHTML = r.tracos.map((t) => `<li>${escapar(t)}</li>`).join("");
    el("pj-raca-custo").textContent = `Custo no NP ${npPj()}: ${custoDaRaca()} PP.`;
    // Raças com poderes compráveis (Ben 10) mudam a lista de poderes do passo seguinte.
    // (Na abertura da página o arquétipo ainda não está montado; ele mesmo desenha a lista depois.)
    if (r.implantes && (r.implantes.essenciais.length || r.implantes.opcionais.length)) {
      try { desenharImplantes(); } catch (e) { /* arquétipo ainda não escolhido */ }
    }
    atualizarContadorDeVantagens();
  };
  el("pj-raca").addEventListener("change", atualizarRaca);
  return atualizarRaca;
}

function prepararPassoArquetipo(atualizarRaca) {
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

  el("pj-arquetipo").addEventListener("change", () => atualizarArquetipo());
  el("pj-foco").addEventListener("change", () => atualizarFoco());
  el("pj-np-campanha").addEventListener("change", atualizarCampanha);
  el("pj-variante").addEventListener("change", () => { atualizarVariante(); atualizarDivindade(); });
  el("pj-panteao").addEventListener("change", atualizarListaDeDivindades);
  el("pj-divindade").addEventListener("change", atualizarDivindade);
  // O NP muda o custo da raça e a graduação das magias que o acompanham.
  el("pj-np").addEventListener("change", () => {
    atualizarAvisoDoNp();
    atualizarRaca();
    desenharImplantes(true);
    atualizarContadorDeEquipamento();
  });
  return atualizarCampanha;
}

function prepararPassoEquipamentoEVantagens() {
  const atualizarRiqueza = () => {
    el("pj-riqueza-descricao").textContent = riquezaPj().descricao;
    atualizarContadorDeEquipamento();
    atualizarContadorDeVantagens();
  };
  el("pj-riqueza").addEventListener("change", atualizarRiqueza);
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
  return atualizarRiqueza;
}

function prepararPassoComplicacoes() {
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
}

function prepararEnvioFormulario() {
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
      quadribol: pj().quadribol ? (el("pj-quadribol-posicao").value || null) : null,
    });
  });
  el("pj-outra-versao").addEventListener("click", () => gerarPersonagem(estado.pj.parametros));

  el("cartao-pj").addEventListener("click", (evento) => {
    const botao = evento.target.closest("button[data-acao]");
    if (!botao) return;
    // O portador e cada forma do Omnitrix têm cartão e botões próprios.
    const personagem = estado.pj.personagem;
    const uid = botao.closest(".cartao")?.dataset.uid;
    const ficha = [personagem, ...(personagem.formas || [])].find((f) => f.uid === uid) || personagem;
    acaoDeArquivo(botao.dataset.acao, ficha, botao.dataset.animal, botao.dataset.tipo);
  });
}

function prepararAbaJogador() {
  prepararSelectsIniciais();
  const atualizarRaca = prepararPassoRaca();
  prepararQuizRaca(atualizarRaca);
  prepararVarinha();
  prepararQuadribol();
  const atualizarCampanha = prepararPassoArquetipo(atualizarRaca);
  const atualizarRiqueza = prepararPassoEquipamentoEVantagens();
  atualizarCampanha();
  atualizarRiqueza();
  atualizarRaca();
  atualizarListasDeEscolha();
  prepararPassoComplicacoes();
  prepararEnvioFormulario();
}

// Formas alternativas (Morfar com Metamorfo num dispositivo): cada uma é uma ficha fixa, com cartão próprio.
function cartoesDasFormas(personagem) {
  const formas = personagem.formas || [];
  if (!formas.length) return "";
  return `<section class="formas-alternativas">
    <h3>Formas (${formas.length})</h3>
    <p class="discreto">Cada forma é uma ficha fixa da espécie, com NP próprio. A transformação dura 10 rodadas e o
    relógio recarrega por outras 10. Trocar de forma é uma ação livre, uma vez por rodada. O DOCX e o TXT do portador
    já trazem todas as formas; o PDF é um por forma.</p>
    ${formas.map((f) => cartao(f)).join("")}
  </section>`;
}

async function gerarPersonagem(parametros) {
  try {
    const dados = await chamar("/api/jogador/gerar", parametros);
    estado.pj = { parametros, personagem: dados.personagem };
    el("resultado-pj").hidden = false;
    el("cartao-pj").innerHTML = cartao(dados.personagem, { aberto: true }) + cartoesDasFormas(dados.personagem);
    el("resultado-pj").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (erro) {
    mostrarMensagem(erro.message, true);
  }
}
