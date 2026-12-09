// Aba Jogador: equipamento, companheiros e parceiros, com a conta do dinheiro ou dos pontos.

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

