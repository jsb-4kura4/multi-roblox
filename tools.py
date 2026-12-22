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
    text = sys.argv[2].strip() or "Improvements and fixes."
    Path("notes.md").write_text(f"{text}\n\nsha256: {sha}\n", encoding="utf-8")
