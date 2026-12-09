// ---------------------------------------------------------------- início

// O gênero aparece no primeiro passo da ficha de jogador e no formulário de NPC.
function prepararGenero() {
  el("genero-descricao").textContent = opcoes.genero.descricao;
  ["genero", "npc-genero"].forEach((id) => {
    el(id).innerHTML = opcoesDeSelect(opcoes.generos);
    el(id).value = opcoes.genero.id;
    el(id).addEventListener("change", () => {
      const select = el(id);
      const nomeGenero = select.selectedOptions && select.selectedOptions[0] ? select.selectedOptions[0].textContent : "";
      mostrarCarregando(`Carregando gênero ${nomeGenero}…`);
      window.location.search = `?genero=${encodeURIComponent(select.value)}`;
    });
  });
}

window.addEventListener("pageshow", () => {
  esconderCarregando();
});

document.addEventListener("DOMContentLoaded", () => {
  prepararGenero();
  prepararAbaJogador();
  prepararPassos();
  prepararAbaNpc();
  document.querySelectorAll(".aba").forEach((b) => b.addEventListener("click", () => trocarAba(b.dataset.aba)));
  let inicial = "jogador";
  const urlAba = new URLSearchParams(location.search).get("aba");
  if (urlAba) {
    inicial = urlAba;
  } else {
    try { inicial = localStorage.getItem("aba") || inicial; } catch { /* armazenamento indisponível */ }
  }
  trocarAba(inicial);
});
