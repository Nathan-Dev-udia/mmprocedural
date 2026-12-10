// Cartão da ficha gerada (NPC e PJ): usado pelas abas NPC e Jogador.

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
      `${ficha.divindade ? ` de ${escapar(ficha.divindade.nome)}` : ""} · ${ficha.forma_de ? `forma de ${escapar(ficha.forma_de)}` : "personagem de jogador"} · NP ${ficha.np_pretendido}` +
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

