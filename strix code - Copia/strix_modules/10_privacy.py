"""Remove caminhos locais das mensagens enviadas aos provedores."""
import copy


def install_privacy(g):
    def redact_text(text):
        if not isinstance(text, str):
            return text
        projects = g.get("PROJS", {})
        active = projects.get("projs", {}).get(projects.get("active"))
        folder = Path(active["pasta"] if active else os.getcwd()).resolve()
        native = str(folder)
        variants = {native, native.replace("\\", "/"), native.replace("/", "\\")}
        for path in sorted(variants, key=len, reverse=True):
            for separator in ("/", "\\"):
                text = re.sub(re.escape(path + separator), "", text, flags=re.I)
            text = re.sub(re.escape(path) + r"(?=$|[\s'\"),:;])", lambda _: folder.name, text, flags=re.I)
        # Oculta caminhos absolutos de outras pastas, inclusive compartilhamentos.
        text = re.sub(r"(?i)(?<![\w])[a-z]:[\\/][^\r\n\"'<>|]*", "[caminho oculto]", text)
        text = re.sub(r"(?<![\w:/])\\\\[^\r\n\"'<>|]+", "[caminho oculto]", text)
        text = re.sub(r"(?<![\w:/])/(?:Users|home|root|etc|var|tmp|opt|usr|mnt)/[^\s\"'<>]*", "[caminho oculto]", text)
        return text

    def clean(messages):
        result = copy.deepcopy(messages)
        for message in result:
            if isinstance(message.get("content"), str):
                message["content"] = redact_text(message["content"])
            for call in message.get("tool_calls") or []:
                function = call.get("function") or {}
                raw = function.get("arguments")
                if isinstance(raw, str):
                    try:
                        def walk(value):
                            if isinstance(value, str):
                                return redact_text(value)
                            if isinstance(value, list):
                                return [walk(x) for x in value]
                            if isinstance(value, dict):
                                return {k: walk(v) for k, v in value.items()}
                            return value
                        function["arguments"] = json.dumps(walk(json.loads(raw)), ensure_ascii=False)
                    except (ValueError, TypeError):
                        function["arguments"] = redact_text(raw)
        return result

    def wrap(chat):
        def private_chat(messages, tools, model, key, agente=g["BIG"]):
            return chat(clean(messages), tools, model, key, agente)
        return private_chat

    g["chat"] = wrap(g["chat"])
    old_web = g["install_web_hooks"]
    def web_hooks():
        old_web()
        g["chat"] = wrap(g["chat"])
    g["install_web_hooks"] = web_hooks
