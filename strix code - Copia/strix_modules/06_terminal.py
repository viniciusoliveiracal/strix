def web_main():
    init_keys()
    install_web_hooks()
    if not MESSAGES:
        load_sess()
    if not MESSAGES:
        MESSAGES.append({"role": "system", "content": system_prompt()})
    args = sys.argv[1:]
    port = int(args[args.index("--port") + 1]) if "--port" in args else 8787
    host = args[args.index("--host") + 1] if "--host" in args else "127.0.0.1"
    if host not in ("127.0.0.1", "localhost"):
        raise SystemExit("Por segurança, a interface web aceita apenas acesso local.")
    srv = ThreadingHTTPServer((host, port), H)
    url = f"http://{host}:{port}"
    print(f"Big Boss Web: {url} · {len(KEYS)} chave(s)")
    if shutil.which("termux-open-url"):
        try:
            subprocess.Popen(["termux-open-url", url])
        except OSError:
            pass
    elif os.name == "nt":
        try:
            os.startfile(url)
        except Exception:
            pass
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nencerrado.")
        sys.exit(0)


def terminal_main():
    global MODEL, AUTO
    if not KEY:
        sys.exit("Defina GROQ_API_KEY no strix-code.env / .env")
    setup_readline()
    TL.agente = BIG
    messages = [{"role": "system", "content": system_prompt()}]
    say(cor(f"{BIG} v{VERSAO}", 1) + f" | {MODEL} | auto={AUTO}")
    say("Digite /ajuda. /web abre a interface. Ctrl+C interrompe.\n")
    while True:
        try:
            u = input(cor("Big Boss> ", 32)).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not u:
            continue
        if u.split(maxsplit=1)[0].lower() == "/esforco":
            print(handle_command(u))
            continue
        if u in ("/sair", "/exit"):
            break
        if u == "/web":
            MESSAGES[:] = messages
            return web_main()
        if u == "/ajuda":
            print(ajuda() + "\n"); continue
        if u == "/limpar":
            messages = [{"role": "system", "content": system_prompt()}]
            print("Contexto limpo."); continue
        if u == "/agentes":
            print(painel() + "\n"); continue
        if u == "/auto":
            AUTO = not AUTO
            print(f"auto: {AUTO}"); continue
        if u.startswith("/cwd"):
            alvo = u.split(maxsplit=1)[1] if " " in u else ""
            if not alvo:
                print(os.getcwd()); continue
            try:
                os.chdir(Path(alvo).expanduser())
                print(os.getcwd())
            except OSError as e:
                print(e)
            continue
        if u == "/tokens":
            print(f"Sessão: {fmt_tk(TOKENS['total'])} tokens"); continue
        if u == "/chaves":
            init_keys()
            for k in key_status():
                print(f"#{k['id']}: {k['uses']} usos, {k['n429']}×429, cool {k['cool']}s")
            continue
        if u == "/memoria":
            print(mem_ler() or "(vazia)"); continue
        if u.startswith("/esquecer"):
            t = u.split(maxsplit=1)[1] if " " in u else ""
            print(mem_esquecer(t) if t else "Uso: /esquecer <trecho>"); continue
        if u.startswith("/contratar"):
            partes = [p.strip() for p in u[len("/contratar"):].split("|")]
            if len(partes) < 2 or not partes[0]:
                print("Uso: /contratar nome | função [| ferramentas]"); continue
            extras = [x.strip() for x in partes[2].split(",") if x.strip()] if len(partes) > 2 else []
            print(agente_criar(partes[0], partes[1], extras)); continue
        if u.startswith("/demitir"):
            n = u[len("/demitir"):].strip()
            print(agente_demitir(n) if n else "Uso: /demitir nome"); continue
        if u == "/modelos":
            init_keys()
            ms = fetch_models()
            print("\n".join(ms) if ms else "(não listou)"); continue
        if u.startswith("/modelo"):
            MODEL = u.split(maxsplit=1)[1] if " " in u else MODEL
            print(f"Modelo: {MODEL}"); continue
        messages[0]["content"] = system_prompt()
        messages.append({"role": "user", "content": u})
        try:
            turn(messages)
        except (KeyboardInterrupt, Cancelado):
            CANCEL.set()
            reparar(messages)
            print(cor("\n(interrompido)", 33))
        except Exception as e:
            print(cor(f"Erro: {e}", 31))


def main():
    if "--web" in sys.argv:
        return web_main()
    terminal_main()


# ============================ PLUS embutido ============================
