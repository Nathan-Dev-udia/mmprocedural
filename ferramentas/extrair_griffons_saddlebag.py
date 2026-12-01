"""Extrai itens do referencias/dd/the-griffons-saddlebag.pdf (scan sem texto) com OCR e grava em JSON.

Uso: python ferramentas/extrair_griffons_saddlebag.py PRIMEIRA ULTIMA   (páginas do PDF, começando em 1)
     Exemplo: python ferramentas/extrair_griffons_saddlebag.py 29 40

Precisa do Tesseract (winget install UB-Mannheim.TesseractOCR). Cada página tem duas colunas, então a página é
cortada ao meio e cada metade passa pelo OCR; o texto das páginas seguidas é emendado e cortado nos títulos dos
itens (um nome seguido da linha de tipo, como "Wondrous item, rare (requires attunement)").

Grava dados/generos/fantasia/fonte/griffons_saddlebag/itens_extraidos.json, somando ao que já havia (a chave é o
nome do item). O texto é o do livro, em inglês e sem conversão: o OCR pode errar números (um "1d4" lido como "1dq"),
então confira os números de cada item antes de converter. A conversão para M&M fica em itens_magicos.json.
"""

import io
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image
from pypdf import PdfReader

RAIZ = Path(__file__).resolve().parent.parent
PDF = RAIZ / "referencias" / "dd" / "the-griffons-saddlebag.pdf"
DESTINO = RAIZ / "dados" / "generos" / "fantasia" / "fonte" / "griffons_saddlebag" / "itens_extraidos.json"
TESSERACT = os.environ.get("TESSERACT") or str(Path.home() / "AppData/Local/Programs/Tesseract-OCR/tesseract.exe")

TIPO = re.compile(r"^(Wondrous item|Weapon|Armor|Ring|Rod|Staff|Wand|Potion|Scroll)\b[^.]*", re.IGNORECASE)
RARIDADES = [("very rare", "muito raro"), ("uncommon", "incomum"), ("common", "comum"), ("rare", "raro"),
             ("legendary", "lendário"), ("artifact", "artefato")]
CORRECOES_DE_NOME = {  # nome lido errado pelo OCR -> nome certo
    "Battlech Efs Splendid Saucepan": "Battlechef's Splendid Saucepan",
    "Couatl Herald'ss Lash": "Couatl Herald's Lash",
}


def _ocr(imagem):
    arquivo = tempfile.mktemp(suffix=".png")
    imagem.save(arquivo)
    try:
        saida = subprocess.run([TESSERACT, arquivo, "stdout", "--psm", "4", "-l", "eng"], capture_output=True,
                               text=True, encoding="utf-8").stdout
    finally:
        os.remove(arquivo)
    return saida


CACHE = Path(tempfile.gettempdir()) / "griffons_saddlebag_ocr"  # o OCR leva ~15 s por página; guarda o texto


def texto_da_pagina(leitor, numero, escala=3):
    guardado = CACHE / f"{numero}.txt"
    if guardado.exists():
        return guardado.read_text(encoding="utf-8")
    imagem = Image.open(io.BytesIO(leitor.pages[numero - 1].images[0].data)).convert("L")
    imagem = imagem.resize((imagem.size[0] * escala, imagem.size[1] * escala), Image.LANCZOS)
    largura, altura = imagem.size
    metades = [imagem.crop((0, 0, largura // 2, altura)), imagem.crop((largura // 2, 0, largura, altura))]
    texto = "\n".join(_ocr(m) for m in metades)
    CACHE.mkdir(exist_ok=True)
    guardado.write_text(texto, encoding="utf-8")
    return texto


def _parte_do_titulo(linha):
    """Linha curta em maiúsculas logo acima do nome: o título do item quebrou em duas linhas."""
    letras = [c for c in linha if c.isalpha()]
    return (linha.strip() and not linha.startswith("@@") and len(linha.split()) <= 5 and not linha.rstrip().endswith((".", ",", ":"))
            and letras and sum(c.isupper() for c in letras) / len(letras) >= 0.6)


def _limpar(texto):
    return texto.replace("’", "'").replace("�", "'").replace("—", "-").replace("–", "-")


def separar_itens(texto):
    """Corta o texto corrido nos títulos dos itens: o nome, e logo abaixo a linha de tipo e raridade."""
    linhas = [l.rstrip() for l in _limpar(texto).split("\n")]
    pagina_da_linha, atual = [], 0
    for linha in linhas:  # as linhas "@@PAGINA n" marcam onde cada página começa
        if linha.startswith("@@PAGINA "):
            atual = int(linha.split()[1])
        pagina_da_linha.append(atual)
    cabecas = []
    for i, linha in enumerate(linhas):
        proxima = next((j for j in range(i + 1, min(i + 3, len(linhas))) if linhas[j].strip()), None)
        if not linha.strip() or proxima is None:
            continue
        if len(linha.split()) <= 7 and not linha.rstrip().endswith((".", ",")) and TIPO.match(linhas[proxima].strip()) \
                and re.search(r"common|rare|legendary|artifact|varies", linhas[proxima] + " " + (
                    linhas[proxima + 1] if proxima + 1 < len(linhas) else ""), re.IGNORECASE):
            inicio = i
            while inicio > 0 and i - inicio < 2 and _parte_do_titulo(linhas[inicio - 1]):
                inicio -= 1
            cabecas.append((inicio, i, proxima))
    itens = []
    for n, (inicio, i, proxima) in enumerate(cabecas):
        fim = cabecas[n + 1][0] if n + 1 < len(cabecas) else len(linhas)
        tipo = linhas[proxima].strip()
        corpo_de = proxima + 1
        while tipo.count("(") > tipo.count(")") and corpo_de < fim:  # a linha de tipo quebrou em duas
            tipo += " " + linhas[corpo_de].strip()
            corpo_de += 1
        corpo = " ".join(l.strip() for l in linhas[corpo_de:fim]
                         if l.strip() and not l.startswith("@@PAGINA") and not _parte_do_titulo(l))
        corpo = re.sub(r"-\s(?=[a-z])", "", corpo)  # junta palavras quebradas no fim da linha
        nome = " ".join(l.strip() for l in linhas[inicio:i + 1]).title().replace("'S", "'s")
        nome = CORRECOES_DE_NOME.get(nome, nome)
        itens.append({"nome": nome, "tipo_en": tipo, "texto_en": corpo, "pagina_pdf": pagina_da_linha[i]})
    for item in itens:
        baixo = item["tipo_en"].lower()
        item["raridade"] = next((pt for en, pt in RARIDADES if en in baixo), "varia")
        item["sintonizacao"] = "attunement" in baixo
    return itens


def main(primeira, ultima):
    leitor = PdfReader(PDF)
    texto = "\n".join(f"@@PAGINA {n}\n" + texto_da_pagina(leitor, n) for n in range(primeira, ultima + 1))
    itens = separar_itens(texto)
    existentes = json.loads(DESTINO.read_text(encoding="utf-8")) if DESTINO.exists() else {"itens": {}}
    for item in itens:
        existentes["itens"][item["nome"]] = item
    existentes["_fonte"] = ("The Griffon's Saddlebag, Book One (5e), extraído por OCR das páginas do PDF. Texto original "
                            "em inglês, sem conversão; o OCR pode errar números.")
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text(json.dumps(existentes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(itens)} itens nas páginas {primeira}-{ultima}:", ", ".join(i["nome"] for i in itens))


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
