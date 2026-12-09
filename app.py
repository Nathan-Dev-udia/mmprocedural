"""Servidor Flask do gerador de NPCs.

Rode com:  python app.py
A página abre sozinha no navegador. As rotas ficam em features/ (um Blueprint por aba).
"""

import os
import threading
import webbrowser

from flask import Flask

import features
from core.web import DADOS_POR_GENERO, dados

app = Flask(__name__)
features.registrar(app)


if __name__ == "__main__":
    porta = dados()["configuracoes"].get("porta", 5000) if DADOS_POR_GENERO else 5000
    endereco = f"http://127.0.0.1:{porta}/"
    # O recarregador do Flask roda o arquivo duas vezes; só abre o navegador na primeira.
    if not os.environ.get("WERKZEUG_RUN_MAIN"):
        threading.Timer(1.0, webbrowser.open, args=[endereco]).start()
    print(f"Gerador de NPCs rodando em {endereco} (Ctrl+C para parar)")
    app.run(host="127.0.0.1", port=porta, debug=False)
