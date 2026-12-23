"""Helper for the build and publish scripts: version number, GitHub repo, release notes."""
import hashlib
import re
import sys
from pathlib import Path

APP = Path(__file__).resolve().with_name("MultiRoblox.pyw")
source = APP.read_text(encoding="utf-8")
command = sys.argv[1]

if command == "version":
    print(re.search(r'^VERSION = "(.+?)"', source, re.M).group(1))
elif command == "bump":
    old = re.search(r'^VERSION = "(.+?)"', source, re.M).group(1)
    parts = old.split(".")
    parts[-1] = str(int(parts[-1]) + 1)
    new = ".".join(parts)
    APP.write_text(source.replace(f'VERSION = "{old}"', f'VERSION = "{new}"', 1),
                   encoding="utf-8", newline="\n")
    print(new)
elif command == "repo":
    current = re.search(r'^REPO = "(.*?)"', source, re.M).group(1)
    if not current:
        current = f"{sys.argv[2]}/multi-roblox"
        APP.write_text(re.sub(r'^REPO = ""', f'REPO = "{current}"', source, count=1, flags=re.M),
                       encoding="utf-8", newline="\n")
    print(current)
elif command == "notes":
    sha = hashlib.sha256(Path(sys.argv[3]).read_bytes()).hexdigest()
    import ast
    typed = sys.argv[2].strip()
    # a typed "Version 1.0.8" (or nothing) says nothing about the changes
    if re.fullmatch(r"(version\s*)?v?\d+(\.\d+)+", typed, re.I):
        typed = ""
    # the list of changes comes from the CHANGELOG written in the app for this version
    current = re.search(r'^VERSION = "(.+?)"', APP.read_text(encoding="utf-8"), re.M).group(1)
    changes = []
    try:
        tree = ast.parse(APP.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "CHANGELOG":
                changes = ast.literal_eval(node.value).get(current, [])
    except Exception:
        changes = []
    lines = ([typed] if typed else []) + list(changes)
    text = "\n".join(f"- {line}" for line in lines) or "Improvements and fixes."
    Path("notes.md").write_text(f"{text}\n\nsha256: {sha}\n", encoding="utf-8")
elif command == "rewrite":
    # rewrite the notes of an already published release: list of changes + the old sha256 line
    import ast
    old_body = Path(sys.argv[2]).read_text(encoding="utf-8", errors="ignore")
    wanted = sys.argv[3]
    sha_line = re.search(r"sha256[:\s]+[0-9a-fA-F]{64}", old_body)
    changes = []
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "CHANGELOG":
            changes = ast.literal_eval(node.value).get(wanted, [])
    if not changes or not sha_line:
        print("nothing to rewrite")
        sys.exit(1)
    text = "\n".join(f"- {line}" for line in changes)
    Path("notes.md").write_text(f"{text}\n\n{sha_line.group(0)}\n", encoding="utf-8")
    print("ok")
