class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            for offset in range(0, len(data), 8192):
                self.wfile.write(data[offset:offset + 8192])
        except (ConnectionError, TimeoutError):
            # O navegador pode fechar a conexão durante uma atualização.
            self.close_connection = True

    def handle_one_request(self):
        self._json_cache = None
        return super().handle_one_request()

    def _json(self):
        if self._json_cache is not None:
            return self._json_cache
        n = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
            self._json_cache = body if isinstance(body, dict) else {}
        except (json.JSONDecodeError, ValueError):
            self._json_cache = {}
        return self._json_cache

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        p = u.path
        if p == "/":
            return self._send(200, PAGE.encode(), "text/html; charset=utf-8")
        if p == "/api/state":
            return self._send(200, web_state())
        if p == "/api/events":
            after = int((q.get("after") or ["0"])[0])
            with WLOCK:
                evs = [e for e in EVENTS if e["i"] > after]
                pend = [{k: v for k, v in a.items() if k != "ev"} for a in APPROVALS.values() if not a["done"]]
                run = RUNNING["on"]
            return self._send(200, {"events": evs, "pending": pend, "running": run, "tokens": TOKENS.get("total", 0)})
        if p == "/api/models":
            return self._send(200, {"models": fetch_models()})
        if p == "/api/files":
            return self._send(200, web_files(q.get("path", ["."])[0], q.get("q", [""])[0]))
        if p == "/api/file":
            return self._send(200, web_readfile(q.get("path", [""])[0]))
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        p = urlparse(self.path).path
        b = self._json()
        if p == "/api/chat":
            text = (b.get("text") or "").strip()
            if text.startswith("/"):
                emit("user", text=text)
                threading.Thread(target=run_command, args=(text,), daemon=True).start()
                return self._send(200, {"started": False, "command": True})
            ok = start_job("chat", b)
            return self._send(200 if ok else 409, {"started": ok})
        if p == "/api/delegate":
            ok = start_job("delegate", b)
            return self._send(200 if ok else 409, {"started": ok})
        if p == "/api/team":
            ok = start_job("team_create", b)
            return self._send(200 if ok else 409, {"started": ok})
        if p == "/api/approve":
            return self._send(200, {"ok": resolve(b.get("id", ""), b.get("ok", False))})
        if p == "/api/cancel":
            cancel_web()
            return self._send(200, {"ok": True})
        if p == "/api/settings":
            apply_settings(b)
            return self._send(200, web_state())
        if p == "/api/memory":
            r = mem_salvar(b.get("fato", ""))
            emit("memory", text=b.get("fato", ""))
            return self._send(200, {"result": r, "memory": mem_list()})
        if p == "/api/clear":
            MESSAGES[:] = [{"role": "system", "content": system_prompt()}]
            try:
                SESS.unlink(missing_ok=True)
            except OSError:
                pass
            emit("cleared")
            return self._send(200, {"ok": True})
        return self._send(404, {"error": "not found"})

    def do_DELETE(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        p = u.path
        if p == "/api/team":
            ok = start_job("team_delete", {"nome": q.get("nome", [""])[0]})
            return self._send(200 if ok else 409, {"started": ok})
        if p == "/api/memory":
            r = mem_esquecer(q.get("trecho", [""])[0])
            return self._send(200, {"result": r, "memory": mem_list()})
        return self._send(404, {"error": "not found"})


PAGE = _strix_asset("page.html")


