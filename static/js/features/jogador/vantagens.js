// Aba Jogador: listas e contadores de vantagens e de implantes/magias (modo "Escolher").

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
  const [daClasse, opcionaisDaClasse] = f.implantes_da_escolha;
  // A raça pode trazer poderes compráveis (as aptidões das espécies do Ben 10): entram depois dos da classe.
  const daRaca = temRacas() ? (racaPj().implantes || { essenciais: [], opcionais: [] }) : { essenciais: [], opcionais: [] };
  const essenciais = [...new Set([...daClasse, ...daRaca.essenciais])];
  const opcionais = [...new Set([...opcionaisDaClasse, ...daRaca.opcionais])].filter((id) => !essenciais.includes(id));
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
  const quem = temRacas() && (daRaca.essenciais.length || daRaca.opcionais.length)
    ? `${a.nome} · ${f.nome} · ${racaPj().nome}` : `${a.nome} · ${f.nome}`;
  el("pj-implantes-grupos").innerHTML =
    grupo(`Essenciais: ${quem}`, essenciais.map((id) => linha(id, true)).join("")) +
    grupo(`Opcionais: ${quem}`, opcionais.map((id) => linha(id, false)).join("")) +
    Object.entries(porCategoria).map(([cat, itens]) => grupo(`Outros: ${cat}`, itens.join(""), false)).join("");
  atualizarContadorDeVantagens();
}

