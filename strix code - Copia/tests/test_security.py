"""Verifica bloqueios locais sem acessar serviços externos."""
import os
from pathlib import Path
import runpy
import tempfile

root = Path(__file__).resolve().parents[1]
cwd = Path.cwd()
with tempfile.TemporaryDirectory() as temp:
    os.environ["USERPROFILE"] = temp
    os.environ["HOME"] = temp
    try:
        ns = runpy.run_path(str(root / "strix-code.py"), run_name="test")
        g = ns["main"].__globals__
        g["install_plus"](g)
        project = Path(temp) / "project"
        project.mkdir()
        (project / ".env").write_text("TEST=secret", encoding="utf-8")
        pid = g["PROJS"]["active"]
        g["PROJS"]["projs"][pid]["pasta"] = str(project)
        g["install_projects"](g)
        g["install_security"](g)
        for path in ("127.0.0.1", "169.254.169.254", "localhost"):
            try:
                g["safe_fetch"]("http://" + path + "/")
            except ValueError:
                pass
            else:
                raise AssertionError("URL local não bloqueada")
        tool = g["run_tool"]
        assert tool("ler_arquivo", {"caminho": ".env"}).startswith("Erro")
        assert tool("ler_arquivo", {"caminho": str(root / "strix-code.py")}).startswith("Erro")
        assert tool("rodar_comando", {"comando": "echo teste"}).startswith("Erro")
        print("OK: caminhos, URLs locais e comandos bloqueados.")
    finally:
        os.chdir(cwd)
