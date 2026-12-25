"""Helper for the build and publish scripts: version number, GitHub repo, release notes."""
import hashlib
import re
import sys
from pathlib import Path

APP = Path(__file__).resolve().with_name("MultiRoblox.pyw")
# The private key that signs the updates lives only on this PC, outside every project folder.
KEY_FILE = Path.home() / "MultiRoblox_signing_key.pem"
source = APP.read_text(encoding="utf-8")
command = sys.argv[1]


def crypto():
    try:
        import base64
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        return base64, serialization, Ed25519PrivateKey
    except ImportError:
        print("The cryptography package is missing. Run:  py -m pip install cryptography")
        sys.exit(1)


def app_key():
    return re.search(r'^UPDATE_PUBLIC_KEY = "(.*?)"', source, re.M).group(1)


def public_b64(private):
    base64, serialization, _ = crypto()
    raw = private.public_key().public_bytes(serialization.Encoding.Raw,
                                            serialization.PublicFormat.Raw)
    return base64.b64encode(raw).decode()


def load_private():
    base64, serialization, _ = crypto()
    return serialization.load_pem_private_key(KEY_FILE.read_bytes(), password=None)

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
elif command == "keygen":
    # once: makes the signing key (if there is none) and puts its public half into the app
    base64, serialization, Ed25519PrivateKey = crypto()
    if not KEY_FILE.exists():
        private = Ed25519PrivateKey.generate()
        KEY_FILE.write_bytes(private.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption()))
        print(f"New signing key saved: {KEY_FILE}")
        print("Keep a copy of this file somewhere safe and NEVER upload it. Without it you")
        print("cannot publish updates that the apps of your users will accept.")
    public = public_b64(load_private())
    current = app_key()
    if current and current != public:
        print("MultiRoblox.pyw already contains a different public key. Not changed.")
        sys.exit(1)
    if not current:
        APP.write_text(re.sub(r'^UPDATE_PUBLIC_KEY = ""', f'UPDATE_PUBLIC_KEY = "{public}"',
                              source, count=1, flags=re.M), encoding="utf-8", newline="\n")
        print("The public key is now in MultiRoblox.pyw.")
    else:
        print("The signing key and the app match.")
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
    checks = f"sha256: {sha}\n"
    key = app_key()
    if key:  # the app only accepts signed updates, so sign the checksum
        if not KEY_FILE.exists():
            print(f"The signing key is missing: {KEY_FILE}")
            print("Without it the apps of your users would refuse this update.")
            sys.exit(1)
        base64, _, _ = crypto()
        private = load_private()
        if public_b64(private) != key:
            print("The signing key does not match the public key inside MultiRoblox.pyw.")
            sys.exit(1)
        signature = base64.b64encode(private.sign(bytes.fromhex(sha))).decode()
        checks += f"sha256-signature: {signature}\n"
    Path("notes.md").write_text(f"{text}\n\n{checks}", encoding="utf-8")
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
    sig_line = re.search(r"sha256-signature[:\s]+\S+", old_body)  # kept as it was
    checks = sha_line.group(0) + ("\n" + sig_line.group(0) if sig_line else "")
    Path("notes.md").write_text(f"{text}\n\n{checks}\n", encoding="utf-8")
    print("ok")
