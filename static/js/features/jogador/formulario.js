// Aba Jogador: liga os campos do formulário (prepararAbaJogador) e gera o personagem.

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

