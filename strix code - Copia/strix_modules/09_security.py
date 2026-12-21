"""Limites de acesso locais e leitura de páginas públicas."""
import http.client
import ipaddress
import socket
import ssl

PUBLIC_HOSTS = {
    "google.com", "googlevideo.com", "youtube.com", "youtu.be",
    "bing.com", "duckduckgo.com", "wikipedia.org", "wikimedia.org",
    "github.com", "githubusercontent.com", "stackexchange.com",
    "stackoverflow.com", "algolia.com", "twitch.tv", "python.org"
}


def safe_fetch(url, headers=None):
    for _ in range(5):
        u = urlparse(url)
        if u.scheme not in ("http", "https") or not u.hostname or u.username or u.password:
            raise ValueError("URL pública HTTP(S) inválida.")
        port = u.port or (443 if u.scheme == "https" else 80)
        if port != (443 if u.scheme == "https" else 80):
            raise ValueError("Porta não permitida.")
        host = u.hostname.encode("idna").decode("ascii")
        permitted = PUBLIC_HOSTS | {
            h.strip().lower().rstrip(".") for h in os.environ.get("STRIX_WEB_ALLOWED_HOSTS", "").split(",") if h.strip()
        }
        if not any(host == h or host.endswith("." + h) for h in permitted):
            raise ValueError("Domínio fora da lista de acesso permitido.")
        addresses = {item[4][0] for item in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)}
        if not addresses or any(not ipaddress.ip_address(a).is_global for a in addresses):
            raise ValueError("Endereço local ou privado bloqueado.")
        ip = sorted(addresses)[0]
        conn = http.client.HTTPConnection(host, port, timeout=20)
        sock = socket.create_connection((ip, port), timeout=20)
        try:
            if u.scheme == "https":
                sock = ssl.create_default_context().wrap_socket(sock, server_hostname=host)
            conn.sock = sock
            path = urllib.parse.urlunsplit(("", "", u.path or "/", u.query, ""))
            allowed = {"User-Agent": UA, "Accept": "text/*,application/json,application/xml"}
            if headers and headers.get("User-Agent"):
                allowed["User-Agent"] = headers["User-Agent"]
            conn.request("GET", path, headers=allowed)
            response = conn.getresponse()
            if response.status in (301, 302, 303, 307, 308):
                location = response.getheader("Location")
                if not location:
                    raise ValueError("Redirecionamento inválido.")
                url = urllib.parse.urljoin(url, location)
                continue
            if response.status >= 400:
                raise ValueError(f"HTTP {response.status}")
            return response.read(1_500_000).decode("utf-8", errors="replace")
        finally:
            conn.close()
            sock.close()
    raise ValueError("Redirecionamentos demais.")


def install_security(g):
    root = g["_STRIX_ROOT"]
    previous = g["run_tool"]
    secret_names = {".env", "strix-code.env", ".ssh", ".aws", ".git", ".azure",
                    "credentials", "credentials.json", "id_rsa", "id_ed25519"}

    def base():
        projects = g.get("PROJS", {})
        active = projects.get("projs", {}).get(projects.get("active"))
        folder = Path(active["pasta"] if active else os.getcwd()).resolve()
        if folder == Path(folder.anchor) or folder == Path.home().resolve():
            raise ValueError("Selecione uma pasta específica do projeto.")
        return folder

    def checked(path):
        folder = base()
        p = Path(path or ".").expanduser()
        p = (p if p.is_absolute() else folder / p).resolve()
        rel = p.relative_to(folder)
        if any(part.lower() in secret_names or part.lower().endswith(".env") for part in rel.parts):
            raise ValueError("Arquivo sensível bloqueado.")
        if g["_strix_protected"](p) and p != root:
            raise ValueError("Arquivos internos do Strix bloqueados.")
        return p

    def secured_tool(name, args):
        try:
            if name == "rodar_comando":
                return "Erro: execução de comandos pelo agente desativada para preservar o isolamento. Use o Coder manualmente."
            if name in ("escrever_arquivo", "editar_arquivo", "renomear_arquivo"):
                checked(args.get("caminho", "."))
                if name == "renomear_arquivo":
                    source = checked(args.get("caminho", "."))
                    checked(source.with_name(args["novo_nome"]))
            if name in ("listar_dir", "ler_arquivo", "buscar_texto", "procurar_arquivos"):
                args = dict(args)
                args["caminho"] = str(checked(args.get("caminho", ".")))
                if name == "ler_arquivo" and Path(args["caminho"]).stat().st_size > 2_000_000:
                    return "Erro: arquivo grande demais para leitura."
            return previous(name, args)
        except (OSError, ValueError, RuntimeError) as e:
            return f"Erro: acesso bloqueado ({e})."

    g["run_tool"] = secured_tool
    def walk(path):
        start = checked(path)
        for directory, dirs, names in os.walk(start, followlinks=False):
            folder = Path(directory)
            def allowed(p):
                try:
                    checked(p)
                    return not p.is_symlink()
                except (OSError, ValueError, RuntimeError):
                    return False
            dirs[:] = sorted(d for d in dirs if d not in g["IGNORAR_DIRS"] and allowed(folder / d))
            yield folder, sorted(n for n in names if allowed(folder / n))
    g["_andar"] = walk
    old_files = g["web_files"]
    def read(path):
        try:
            p = checked(path)
            with p.open("r", encoding="utf-8", errors="replace") as f:
                content = f.read(20001)
            return {"path": str(p), "content": content[:20000], "truncated": len(content) > 20000}
        except (OSError, ValueError, RuntimeError):
            return {"error": "Acesso bloqueado.", "content": ""}
    def files(path, q):
        try:
            result = old_files(str(checked(path)), q)
            visible = []
            for item in result.get("items", []):
                try:
                    checked(item["path"])
                    visible.append(item)
                except (OSError, ValueError, RuntimeError):
                    pass
            result["items"] = visible
            return result
        except (OSError, ValueError, RuntimeError):
            return {"error": "Acesso bloqueado.", "items": [], "path": ".", "parent": "."}
    g["web_readfile"], g["web_files"] = read, files
    old_open = g["abrir_pagina"]
    def open_page(url):
        try:
            raw = safe_fetch(url)
            ex = g["Extrator"](base=url)
            ex.feed(raw)
            return g["cut"](ex.resultado() or g["texto_de_html"](raw))
        except (OSError, ValueError, http.client.HTTPException) as e:
            return f"URL bloqueada ou indisponível: {e}"
    g["abrir_pagina"] = open_page
    g["system_prompt"] = wrap_security_prompt(g["system_prompt"])

    handler = g["H"]
    def parse_request(self):
        if not BaseHTTPRequestHandler.parse_request(self):
            return False
        host = self.headers.get("Host", "")
        try:
            parsed = urlparse("http://" + host)
            valid_host = parsed.hostname in ("localhost", "127.0.0.1", "::1") and parsed.port == self.server.server_port
            origin = self.headers.get("Origin")
            valid_origin = not origin or origin == "http://" + host
            site = self.headers.get("Sec-Fetch-Site", "")
            if not valid_host or not valid_origin or site == "cross-site":
                self.send_error(403)
                return False
            length = int(self.headers.get("Content-Length") or 0)
            if length < 0 or length > 2_000_000 or self.headers.get("Transfer-Encoding"):
                self.send_error(413)
                return False
        except ValueError:
            self.send_error(400)
            return False
        return True
    handler.parse_request = parse_request


def wrap_security_prompt(previous):
    def prompt():
        return previous() + "\nSegurança: acesse somente a pasta do projeto. Comandos automáticos estão desativados. URLs locais e privadas são bloqueadas."
    return prompt
