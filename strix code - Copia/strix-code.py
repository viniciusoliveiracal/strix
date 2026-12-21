#!/usr/bin/env python3
"""Inicialização do Strix Code."""
from pathlib import Path
import re

_STRIX_ROOT = Path(__file__).resolve().parent

def _strix_asset(name):
    folder = _STRIX_ROOT / "strix_assets"
    content = (folder / name).read_text(encoding="utf-8")
    def inline(m):
        filename = m.group(1)
        tag = "script" if filename.endswith(".js") else "style"
        return "<" + tag + ">" + (folder / filename).read_text(encoding="utf-8") + "</" + tag + ">"
    return re.sub(r"<!--STRIX_ASSET:([a-zA-Z0-9_.-]+)-->", inline, content)

# Os módulos legados compartilham o mesmo namespace.
# compile preserva o nome do arquivo nas mensagens de erro.
for _part in sorted((_STRIX_ROOT / "strix_modules").glob("*.py")):
    exec(compile(_part.read_text(encoding="utf-8"), str(_part), "exec"), globals())

if __name__ == "__main__":
    install_plus(globals())
    install_projects(globals())
    install_security(globals())
    install_privacy(globals())
    install_effort(globals())
    install_game_testing(globals())
    main()
