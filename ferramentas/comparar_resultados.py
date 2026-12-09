"""Backup de resultados para conferir que uma reorganização do código não mudou a matemática.

Grava, com sementes fixas, o que o site produz: NPCs, PJs, bestiário em vários NPs, heróis, escudos,
livros, planilhas, rolagens de viagem e os campos dos PDFs. Depois compara dois backups.

Uso (rode na raiz do projeto que quer fotografar):
    python ferramentas/comparar_resultados.py gravar .snapshots/antes
    python ferramentas/comparar_resultados.py comparar .snapshots/antes .snapshots/depois

Quase tudo passa pela API do site (test client do Flask), que não muda quando os módulos mudam de lugar.
O que não tem semente na API (viagem, escudo) é chamado direto no módulo, achado onde estiver.
"""

import importlib
import io
import json
import os
import random
import re
import subprocess
import sys
import time
import zipfile
import zlib
from pathlib import Path

PASTAS_DE_MODULOS = ["nucleo", "core", "core.geracao", "core.export"] + [
    f"features.{f}" for f in ("pagina", "npcs", "jogador", "fichas", "escudo", "bestiario", "herois", "viagem",
                              "materiais")]
SECOES = ("paginas", "npcs", "jogadores", "downloads", "bestiario", "herois", "escudos", "livros", "planilhas",
          "viagem")


def achar(nome):
    """O módulo `nome` onde ele estiver (nucleo/, core/ ou features/)."""
    for pasta in PASTAS_DE_MODULOS:
        try:
            return importlib.import_module(f"{pasta}.{nome}")
        except ModuleNotFoundError:
            continue
    raise ModuleNotFoundError(nome)


def semente(*partes):
    return zlib.crc32("|".join(map(str, partes)).encode("utf-8"))


# ---------------------------------------------------------------- leitura de arquivos gerados

def campos_do_pdf(conteudo):
    from pypdf import PdfReader
    leitor = PdfReader(io.BytesIO(conteudo))
    campos = {k: str(v.get("/V", "")) for k, v in (leitor.get_fields() or {}).items()}
    return {"paginas": len(leitor.pages), "campos": campos,
            "texto": [p.extract_text() or "" for p in leitor.pages]}


def texto_do_docx(conteudo):
    import docx
    doc = docx.Document(io.BytesIO(conteudo))
    linhas = [p.text for p in doc.paragraphs]
    for tabela in doc.tables:
        for linha in tabela.rows:
            linhas.append(" | ".join(c.text for c in linha.cells))
    return linhas


def valores_do_xlsx(conteudo):
    import openpyxl
    livro = openpyxl.load_workbook(io.BytesIO(conteudo), data_only=False)
    return {aba.title: [[None if c is None else str(c) for c in linha] for linha in aba.iter_rows(values_only=True)]
            for aba in livro.worksheets}


def conteudo_do_zip(conteudo):
    saida = {}
    with zipfile.ZipFile(io.BytesIO(conteudo)) as z:
        for nome in sorted(z.namelist()):
            dados = z.read(nome)
            if nome.endswith(".pdf"):
                saida[nome] = campos_do_pdf(dados)
            elif nome.endswith(".docx"):
                saida[nome] = texto_do_docx(dados)
            else:
                saida[nome] = dados.decode("utf-8", "replace")
    return saida


def resposta(r):
    """Status e corpo de uma resposta da API (JSON, PDF, DOCX, XLSX ou ZIP já lidos)."""
    tipo = r.mimetype or ""
    if tipo == "application/json":
        corpo = r.get_json()
    elif tipo == "application/pdf":
        corpo = campos_do_pdf(r.data)
    elif "wordprocessingml" in tipo:
        corpo = texto_do_docx(r.data)
    elif "spreadsheetml" in tipo:
        corpo = valores_do_xlsx(r.data)
    elif tipo == "application/zip":
        corpo = conteudo_do_zip(r.data)
    else:
        corpo = r.get_data(as_text=True)
    return {"status": r.status_code, "corpo": corpo}


# ---------------------------------------------------------------- o que é fotografado

class Fotografo:
    def __init__(self):
        sys.path.insert(0, os.getcwd())
        import app
        self.app = app.app
        self.cliente = app.app.test_client()
        self.dados = achar("data_loader").carregar_todos()[0]
        self.generator = achar("generator")

    def paginas(self):
        saida = {}
        for g in list(self.dados) + ["herois"]:
            html = self.cliente.get(f"/?genero={g}").get_data(as_text=True)
            # O commit no canto da página muda de uma versão para outra; não é resultado.
            saida[g] = re.sub(r"Commit em execução: [0-9a-f]+", "Commit em execução: -", html).splitlines()
        return saida

    def npcs(self):
        saida = {}
        for g, D in self.dados.items():
            for a in D["arquetipos"].values():
                nps = self.generator.nps_disponiveis(D, a)
                for np in sorted({nps[0], nps[len(nps) // 2], nps[-1]}):
                    for estilo in D["estilos"]:
                        chave = f"{g}/{a['id']}/np{np}/{estilo}"
                        corpo = {"genero": g, "arquetipo": a["id"], "np": np, "estilo": estilo, "quantidade": 2,
                                 "semente": semente(chave)}
                        saida[chave] = resposta(self.cliente.post("/api/gerar", json=corpo))
        return saida

    def _pedidos_de_jogador(self):
        for g, D in self.dados.items():
            config = D["configuracoes"]
            nps = config["nps_jogador"]
            riqueza = D["jogador"]["riqueza"][0]["id"]
            for a in D["jogador"]["arquetipos"].values():
                for f in a["focos"]:
                    variantes = [None] + [v["id"] for v in f.get("variantes", [])][:2]
                    for v in variantes:
                        for np in sorted({config.get("np_padrao_jogador", nps[0]), nps[-1]}):
                            chave = f"{g}/{a['id']}/{f['id']}/{v}/np{np}"
                            yield chave, {"genero": g, "arquetipo": a["id"], "foco": f["id"], "variante": v,
                                          "np": np, "riqueza": riqueza, "semente": semente(chave)}

    def jogadores(self):
        saida = {}
        for chave, corpo in self._pedidos_de_jogador():
            comp = self.cliente.post("/api/jogador/complicacoes", json=corpo)
            corpo = {**corpo, "complicacoes": (comp.get_json() or {}).get("complicacoes", [])}
            saida[chave] = {"complicacoes": resposta(comp),
                            "ficha": resposta(self.cliente.post("/api/jogador/gerar", json=corpo))}
        return saida

    def downloads(self):
        """PDF, DOCX e .zip de um grupo de NPCs e de dois PJs por gênero."""
        saida = {}
        for g, D in self.dados.items():
            a = next(iter(D["arquetipos"].values()))
            nps = self.generator.nps_disponiveis(D, a)
            corpo = {"genero": g, "arquetipo": a["id"], "np": nps[-1], "estilo": next(iter(D["estilos"])),
                     "quantidade": 2, "semente": semente("download", g)}
            npcs = (self.cliente.post("/api/gerar", json=corpo).get_json() or {}).get("npcs", [])
            fichas = list(npcs)
            for chave, pedido in list(self._pedidos_de_jogador_do_genero(g))[:2]:
                comp = self.cliente.post("/api/jogador/complicacoes", json=pedido).get_json() or {}
                pj = self.cliente.post("/api/jogador/gerar", json={**pedido, **comp}).get_json() or {}
                if "personagem" in pj:
                    fichas.append(pj["personagem"])
            for i, ficha in enumerate(fichas):
                saida[f"{g}/{i}/pdf"] = resposta(self.cliente.post("/api/ficha.pdf", json={"npc": ficha}))
                saida[f"{g}/{i}/docx"] = resposta(self.cliente.post("/api/ficha.docx", json={"npc": ficha}))
                if ficha.get("companheiros") or ficha.get("companheiro"):
                    saida[f"{g}/{i}/companheiro"] = resposta(self.cliente.post("/api/companheiro.pdf",
                                                                               json={"npc": ficha}))
            if fichas:
                saida[f"{g}/zip"] = resposta(self.cliente.post("/api/fichas.zip", json={"npcs": fichas}))
        return saida

    def _pedidos_de_jogador_do_genero(self, genero):
        return ((c, p) for c, p in self._pedidos_de_jogador() if p["genero"] == genero)

    def bestiario(self):
        lista = self.cliente.get("/api/bestiario").get_json()["criaturas"]
        saida = {"lista": lista}
        for i, criatura in enumerate(lista):
            cid = criatura["id"]
            for np in (None, 4, 12, 20):
                sufixo = "" if np is None else f"?np={np}"
                saida[f"{cid}/np{np}"] = resposta(self.cliente.get(f"/api/bestiario/{cid}{sufixo}"))
            if i < 4:
                saida[f"{cid}/pdf"] = resposta(self.cliente.get(f"/bestiario/{cid}.pdf?np=12"))
                saida[f"{cid}/zip"] = resposta(self.cliente.get(f"/bestiario/{cid}.pdf?np=8&quantidade=2"))
                saida[f"{cid}/docx"] = resposta(self.cliente.get(f"/bestiario/{cid}.docx?np=12&quantidade=2"))
        return saida

    def herois(self):
        import hashlib
        lista = self.cliente.get("/api/herois").get_json()["herois"]
        saida = {"lista": lista}
        for i, heroi in enumerate(lista):
            ficha = self.cliente.get(f"/api/herois/{heroi['id']}").get_json()
            saida[heroi["id"]] = hashlib.sha1(json.dumps(ficha, sort_keys=True).encode()).hexdigest()
            if i % 100 == 0:
                saida[f"{heroi['id']}/pdf"] = resposta(self.cliente.get(f"/herois/{heroi['id']}.pdf"))
        return saida

    def escudos(self):
        escudo = achar("escudo")
        saida = {}
        for g, D in self.dados.items():
            padrao = escudo.montar(g, D)
            if padrao is None:
                continue
            for letalidade in ["todas"] + [l["id"] if isinstance(l, dict) else l
                                           for l in padrao.get("letalidades", [])]:
                saida[f"{g}/{letalidade}"] = json.loads(json.dumps(escudo.montar(g, D, letalidade=letalidade),
                                                                   default=str))
            saida[f"{g}/xlsx"] = resposta(self.cliente.get(f"/escudo/{g}.xlsx"))
            saida[f"{g}/pdf"] = resposta(self.cliente.get(f"/escudo/{g}.pdf"))
        return saida

    def livros(self):
        livros = achar("livros")
        return {f"{g}/{t}": resposta(self.cliente.get(f"/livros/{g}/{t}.docx"))
                for g in self.dados for t in livros.livros_disponiveis(g)}

    def planilhas(self):
        saida = {}
        for g in self.dados:
            for t in ("armas", "itens", "poderes", "pocoes"):
                r = self.cliente.get(f"/planilhas/{g}/{t}.xlsx")
                if r.status_code == 200:
                    saida[f"{g}/{t}"] = resposta(r)
        return saida

    def viagem(self):
        viagem = achar("viagem")
        saida = {"categorias": viagem.categorias()}
        for c in viagem.categorias():
            cid = c["id"] if isinstance(c, dict) else c
            t = viagem.tabelas(cid)
            saida[f"{cid}/opcoes"] = json.loads(json.dumps(viagem.opcoes(cid), default=str))
            for terreno in t["terrenos"]:
                for area in t["areas"][:2]:
                    for np in (None, 8):
                        for n in range(3):
                            situacao = {"area": area["id"], "periodo": t["periodos"][0]["id"],
                                        "estacao": next(iter(t["estacoes"])), "terreno": terreno["id"],
                                        "situacao": t["situacoes"][0]["id"]}
                            chave = f"{cid}/{terreno['id']}/{area['id']}/np{np}/{n}"
                            try:
                                r = viagem.rolar(cid, situacao, rng=random.Random(semente(chave)), np_campanha=np)
                            except ValueError as erro:
                                r = {"erro": str(erro)}
                            saida[chave] = json.loads(json.dumps(r, default=str))
        return saida


def gravar(pasta):
    pasta = Path(pasta).resolve()
    pasta.mkdir(parents=True, exist_ok=True)
    foto = Fotografo()
    for secao in SECOES:
        inicio = time.time()
        resultado = getattr(foto, secao)()
        (pasta / f"{secao}.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=1, sort_keys=True),
                                             encoding="utf-8")
        print(f"{secao:10} {len(resultado):5} itens  {time.time() - inicio:6.1f}s")


# ---------------------------------------------------------------- comparação

def diferencas(a, b, caminho=""):
    if type(a) is not type(b):
        yield caminho, a, b
    elif isinstance(a, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b:
                yield f"{caminho}/{k}", a.get(k, "<não existe>"), b.get(k, "<não existe>")
            else:
                yield from diferencas(a[k], b[k], f"{caminho}/{k}")
    elif isinstance(a, list):
        if len(a) != len(b):
            yield f"{caminho} (tamanho)", len(a), len(b)
        for i, (x, y) in enumerate(zip(a, b)):
            yield from diferencas(x, y, f"{caminho}[{i}]")
    elif a != b:
        yield caminho, a, b


def contar_folhas(x):
    if isinstance(x, dict):
        return sum(contar_folhas(v) for v in x.values())
    if isinstance(x, list):
        return sum(contar_folhas(v) for v in x)
    return 1


def comparar(pasta_a, pasta_b, mostrar=15):
    total = 0
    for secao in SECOES:
        a = json.loads((Path(pasta_a) / f"{secao}.json").read_text(encoding="utf-8"))
        b = json.loads((Path(pasta_b) / f"{secao}.json").read_text(encoding="utf-8"))
        difs = list(diferencas(a, b))
        total += len(difs)
        print(f"{secao:10} {len(a):5} itens  {contar_folhas(a):8} valores  "
              + ("iguais" if not difs else f"{len(difs)} DIFERENÇAS"))
        for caminho, x, y in difs[:mostrar]:
            print(f"    {caminho}\n      antes:  {str(x)[:200]}\n      depois: {str(y)[:200]}")
    print("\nResultado:", "tudo igual." if not total else f"{total} diferenças.")
    return total


if __name__ == "__main__":
    if os.environ.get("PYTHONHASHSEED") != "0":
        # Ordem de sets de texto muda a cada processo sem isto; com ela fixa, dois backups são comparáveis.
        sys.exit(subprocess.run([sys.executable] + sys.argv, env={**os.environ, "PYTHONHASHSEED": "0"}).returncode)
    if len(sys.argv) == 3 and sys.argv[1] == "gravar":
        gravar(sys.argv[2])
    elif len(sys.argv) == 4 and sys.argv[1] == "comparar":
        sys.exit(1 if comparar(sys.argv[2], sys.argv[3]) else 0)
    else:
        print(__doc__)
        sys.exit(2)
