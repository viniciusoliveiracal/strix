"""Teste local do fluxo web, sem chamadas aos provedores."""
import http.client
import json
import os
from pathlib import Path
import runpy
import tempfile
import threading
import time

root = Path(__file__).resolve().parents[1]

with tempfile.TemporaryDirectory() as home:
    os.environ["USERPROFILE"] = home
    os.environ["HOME"] = home
    ns = runpy.run_path(str(root / "strix-code.py"), run_name="strix_test")
    g = ns["main"].__globals__
    g["install_plus"](g)
    g["install_projects"](g)
    g["install_security"](g)
    g["install_web_hooks"]()
    g["loop"] = lambda *args, **kwargs: ("Resposta de teste", False)
    server = g["ThreadingHTTPServer"](("127.0.0.1", 0), g["H"])
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def request(method, path, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        try:
            data = json.dumps(body) if body is not None else None
            conn.request(method, path, body=data, headers={"Content-Type": "application/json"})
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    try:
        status, page = request("GET", "/")
        assert status == 200 and b"renderMessageText" in page
        status, body = request("POST", "/api/chat", {"text": "Pergunta de teste"})
        assert status == 200 and json.loads(body)["started"]
        for _ in range(50):
            status, body = request("GET", "/api/events?after=0")
            events = json.loads(body)["events"]
            if any(e["kind"] == "done" for e in events):
                break
            time.sleep(.1)
        assert any(e["kind"] == "user" and e["text"] == "Pergunta de teste" for e in events)
        assert any(e["kind"] == "boss" and e["text"] == "Resposta de teste" for e in events)
        print("OK: página, envio e resposta.")
    finally:
        server.shutdown()
        server.server_close()
