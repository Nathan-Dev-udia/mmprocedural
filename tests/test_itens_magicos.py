"""Confere o catálogo de itens mágicos da fantasia (convertido do The Griffon's Saddlebag)."""

import json
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "dados" / "generos" / "fantasia"
CATALOGO = json.loads((PASTA / "itens_magicos.json").read_text(encoding="utf-8"))
EXTRAIDOS = json.loads((PASTA / "fonte" / "griffons_saddlebag" / "itens_extraidos.json").read_text(encoding="utf-8"))
RARIDADES_NP = {"comum": 2, "incomum": 3, "raro": 6, "muito raro": 8, "lendário": 10}
LIMITES = {"ataque + efeito", "Esquiva + Resistência", "Aparar + Resistência", "perícia",
           "efeito de área ou percepção", "não conta", "ignora o teto (só este bônus)"}


def test_cada_item_tem_o_texto_original_extraido_e_a_conversao():
    originais = {i["pagina_pdf"]: i for i in EXTRAIDOS["itens"].values()}
    nomes_extraidos = {n.lower() for n in EXTRAIDOS["itens"]}
    ids = set()
    for item in CATALOGO["itens"]:
        assert item["id"] not in ids, item["id"]
        ids.add(item["id"])
        assert item["nome_original"].lower().replace(" and ", " and ") in nomes_extraidos, item["nome_original"]
        assert item["efeitos"] and item["descricao"] and item["conversao"], item["id"]
        assert originais, "nenhum item extraído"


def test_np_sugerido_segue_a_raridade_e_so_lendario_ignora_o_teto():
    for item in CATALOGO["itens"]:
        minimo, maximo = item["np_sugerido"]
        assert minimo <= maximo
        if item["raridade"] in RARIDADES_NP and not item["consumivel"]:
            assert minimo >= RARIDADES_NP[item["raridade"]] - 1, item["id"]
        if item["ignora_teto"]:
            assert item["raridade"] in {"lendário", "artefato"} and item.get("ignora_teto_do"), item["id"]
        for efeito in item["efeitos"]:
            assert efeito["conta_no_limite"] in LIMITES, (item["id"], efeito["conta_no_limite"])


def test_item_que_ignora_o_teto_marca_qual_bonus_fica_fora_do_limite():
    for item in CATALOGO["itens"]:
        fora = [e for e in item["efeitos"] if e["conta_no_limite"].startswith("ignora o teto")]
        assert bool(fora) == item["ignora_teto"], item["id"]
