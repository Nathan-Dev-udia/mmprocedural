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
  const separador = `\n\n${"=".repeat(60)}\n\n`;
  const texto = ficha.referencia_texto ? `${ficha.texto}${separador}${ficha.referencia_texto}` : ficha.texto;
  // As formas alternativas (o Portador do Omnitrix) vêm depois da ficha do portador.
  return [texto, ...(ficha.formas || []).map(textoComReferencia)].join(separador);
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

