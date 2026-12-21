"""Modos de esforço para tarefas do agente."""
EFFORT_CFG = {"mode": "alto"}
EFFORT_MODES = ("baixo", "medio", "alto", "extra_alto", "persistente")


def install_effort(g):
    path = g["MEM_DIR"] / "effort.json"
    try:
        mode = json.loads(path.read_text(encoding="utf-8")).get("mode", "alto")
        if mode in EFFORT_MODES:
            EFFORT_CFG["mode"] = mode
    except (OSError, ValueError, AttributeError):
        pass

    previous_prompt = g["system_prompt"]
    def effort_prompt():
        guidance = {
            "baixo": "Priorize uma solução direta e verificações essenciais.",
            "medio": "Revise a solução e confira os arquivos alterados.",
            "alto": "Investigue alternativas e verifique cuidadosamente as alterações.",
            "extra_alto": "Revise detalhes, consistência, acessibilidade e possíveis regressões.",
            "persistente": "Revise cada resultado com cuidado. Corrija problemas encontrados e verifique evidências disponíveis."
        }
        return previous_prompt() + "\nEsforço: " + EFFORT_CFG["mode"] + ". " + guidance[EFFORT_CFG["mode"]]
    g["system_prompt"] = effort_prompt

    def set_mode(mode):
        if mode not in EFFORT_MODES:
            raise ValueError("Modo de esforço inválido.")
        if g["RUNNING"]["on"]:
            raise ValueError("Aguarde a tarefa terminar.")
        path.parent.mkdir(parents=True, exist_ok=True)
        g["escrita_atomica"](path, json.dumps({"mode": mode}))
        EFFORT_CFG["mode"] = mode

    previous_command = g["handle_command"]
    def command(text):
        parts = text.strip().split(maxsplit=1)
        if parts and parts[0].lower() == "/esforco":
            if len(parts) == 1:
                return "Esforço atual: " + EFFORT_CFG["mode"] + ". Opções: " + ", ".join(EFFORT_MODES)
            try:
                set_mode(parts[1].lower().replace(" ", "_").replace("é", "e"))
                return "Esforço atualizado: " + EFFORT_CFG["mode"]
            except ValueError as e:
                return str(e)
        return previous_command(text)
    g["handle_command"] = command
    handler = g["H"]
    old_get, old_post = handler.do_GET, handler.do_POST
    def get(self):
        if urlparse(self.path).path == "/api/esforco":
            return self._send(200, {"mode": EFFORT_CFG["mode"], "modes": EFFORT_MODES})
        return old_get(self)
    def post(self):
        if urlparse(self.path).path == "/api/esforco":
            try:
                set_mode(self._json().get("mode"))
                return self._send(200, EFFORT_CFG)
            except (OSError, ValueError) as e:
                return self._send(400, {"error": str(e)})
        return old_post(self)
    handler.do_GET, handler.do_POST = get, post
    g["PAGE"] = g["PAGE"].replace("</body>", g["_strix_asset"]("effort.html") + "</body>")
