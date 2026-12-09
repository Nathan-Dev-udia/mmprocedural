// Opções específicas de gênero na aba Jogador (quiz de Casa/raça, varinha e Quadribol).

function prepararQuizRaca(atualizarRaca) {
  const quizRaca = pj().quiz_raca;
  const blocoQuiz = el("pj-quiz-raca");
  if (!temRacas() || !quizRaca || !Array.isArray(quizRaca.perguntas) || !quizRaca.perguntas.length) {
    blocoQuiz.hidden = true;
    return;
  }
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
}

function dadosDaVarinha() {
  const varinhasCfg = pj().varinhas;
  if (!varinhasCfg || !el("pj-varinha-nucleo").value) return null;
  return {
    nucleo: el("pj-varinha-nucleo").value,
    madeira: el("pj-varinha-madeira").value,
    comprimento: el("pj-varinha-comprimento").value,
    flexibilidade: el("pj-varinha-flexibilidade").value,
    escola_bonus: el("pj-varinha-escola-bonus").value,
    escola_redutor: el("pj-varinha-escola-redutor").value,
  };
}

function prepararVarinha() {
  const varinhasCfg = pj().varinhas;
  const blocoVarinha = el("pj-bloco-varinha");
  if (!varinhasCfg || !Array.isArray(varinhasCfg.nucleos) || !varinhasCfg.nucleos.length) {
    blocoVarinha.hidden = true;
    return;
  }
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
}

function prepararQuadribol() {
  const quadribolCfg = pj().quadribol;
  const blocoQuadribol = el("pj-bloco-quadribol");
  if (!quadribolCfg || !Array.isArray(quadribolCfg.posicoes) || !quadribolCfg.posicoes.length) {
    blocoQuadribol.hidden = true;
    return;
  }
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
}
