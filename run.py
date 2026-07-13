"""Ponto de entrada do StreamFlix — versão Nível 1.

Uso:
    python run.py
Depois acesse http://localhost:5000
"""

from webapp.app import create_app

if __name__ == "__main__":
    app = create_app()
    print("StreamFlix (Nível 1) rodando em http://localhost:5000")
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)
