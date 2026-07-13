from webapp.app import create_app
from webapp.extensions import hub

if __name__ == "__main__":
    hub.iniciar_em_thread()
    app = create_app()
    print("StreamFlix rodando em http://localhost:5000")
    print(f"WebSocket ao vivo em ws://localhost:{hub.porta}")
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)
