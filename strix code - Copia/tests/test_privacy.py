"""Verifica a ocultação antes da chamada ao modelo."""
import os
from pathlib import Path
import runpy
import tempfile

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as temp:
    os.environ["USERPROFILE"] = temp
    os.environ["HOME"] = temp
    ns = runpy.run_path(str(root / "strix-code.py"), run_name="test")
    g = ns["main"].__globals__
    g["install_plus"](g)
    folder = str(root)
    g["PROJS"]["projs"][g["PROJS"]["active"]]["pasta"] = folder
    g["chat"] = lambda messages, *args: messages
    g["install_privacy"](g)
    messages = [
        {"role": "system", "content": "Diretório: " + folder},
        {"role": "tool", "content": str(root / "app.py")},
        {"role": "user", "content": r"C:\Windows\System32\config"},
    ]
    result = g["chat"](messages, [], "test", "")
    assert result[0]["content"] == "Diretório: " + root.name
    assert result[1]["content"] == "app.py"
    assert "System32" not in str(result)
    assert messages[0]["content"].endswith(folder)
    print("OK: caminhos ocultos na entrada do modelo.")
