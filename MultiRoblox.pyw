"""Multi Roblox: graphical account manager (Windows).

The Roblox website opens in the program's own window (Microsoft WebView2).
Each account has its own folder with its session and passwords next to the program.
"""
import csv
import ctypes
import faulthandler
import json
import importlib.util
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
from ctypes import wintypes
from pathlib import Path
from tkinter import messagebox

# Colour themes (Settings -> Appearance). The chosen one is applied at start-up.
THEMES = {
    "aurora": dict(NAME="Aurora", BG="#0b0d12", CARD="#151922", BORDER="#252b38",
                   BORDER_HOVER="#444d63", TEXT="#f5f6fa", MUTED="#8a91a5", GREEN="#1fc77e",
                   ACCENT="#4f6bff", RED="#ef4f5a", VIOLET="#9b5cff",
                   GRAD_A="#2a3cff", GRAD_B="#8a3dff", BLOB_1="#7a52ff", BLOB_2="#5a48ff",
                   ON_WHITE="#3b3fd8", ON_ACCENT="#d9ddff", WHITE_HOVER="#e6e8ff",
                   DIMMED="#4b5262", FAINT="#5a6175", TEXT_2="#c9cee0"),
    "neon": dict(NAME="Neon", BG="#07060d", CARD="#110f1c", BORDER="#262240",
                 BORDER_HOVER="#433b6e", TEXT="#f4f0ff", MUTED="#8f88b0", GREEN="#14d98a",
                 ACCENT="#8b3dff", RED="#ff3d6e", VIOLET="#ff2bd6",
                 GRAD_A="#ff2bd6", GRAD_B="#3d5cff", BLOB_1="#c43dff", BLOB_2="#6a3dff",
                 ON_WHITE="#7a1fd6", ON_ACCENT="#f6dfff", WHITE_HOVER="#f3e6ff",
                 DIMMED="#4a4468", FAINT="#625b85", TEXT_2="#d2cbea"),
    "ocean": dict(NAME="Ocean", BG="#061117", CARD="#0c1b23", BORDER="#1b3340",
                  BORDER_HOVER="#2e5466", TEXT="#ecf8fb", MUTED="#7f9fab", GREEN="#1fc98a",
                  ACCENT="#1592e6", RED="#ef5a5a", VIOLET="#14b8a6",
                  GRAD_A="#0b63e5", GRAD_B="#00b8a3", BLOB_1="#1a8fd6", BLOB_2="#0f9fb0",
                  ON_WHITE="#0b63c5", ON_ACCENT="#d8f3ff", WHITE_HOVER="#e2f4ff",
                  DIMMED="#3c5866", FAINT="#4f6f7c", TEXT_2="#c3dbe3"),
    "sunset": dict(NAME="Sunset", BG="#110b0d", CARD="#1c1316", BORDER="#352429",
                   BORDER_HOVER="#563b42", TEXT="#fff4f0", MUTED="#a8908f", GREEN="#2cc483",
                   ACCENT="#f0592b", RED="#e8445a", VIOLET="#ff9f43",
                   GRAD_A="#ff3d6e", GRAD_B="#ffa23d", BLOB_1="#ff6b5a", BLOB_2="#ff8a4a",
                   ON_WHITE="#d9402b", ON_ACCENT="#ffe6dc", WHITE_HOVER="#ffeee6",
                   DIMMED="#5a464a", FAINT="#7a6266", TEXT_2="#e6cfca"),
    "minimal": dict(NAME="Minimal", BG="#101113", CARD="#18191c", BORDER="#2a2c31",
                    BORDER_HOVER="#40434b", TEXT="#ededee", MUTED="#8c8f97", GREEN="#3fb27f",
                    ACCENT="#5b67f1", RED="#e05a5a", VIOLET="#8b8fa0",
                    GRAD_A="#1d1e22", GRAD_B="#26282d", BLOB_1="#2a2c31", BLOB_2="#232529",
                    ON_WHITE="#1d1e22", ON_ACCENT="#b9bcc6", WHITE_HOVER="#e2e3e6",
                    DIMMED="#4a4d55", FAINT="#5d6069", TEXT_2="#c8cad1"),
}
globals().update(THEMES["aurora"])  # replaced by the saved theme below
AVATAR_COLOURS = ("#3d6bff", "#8b5cf6", "#ec4899", "#f59e0b", "#14b8a6", "#ef4444")

if sys.platform != "win32":
    sys.exit("This program works on Windows only.")

VERSION = "1.0.5"
REPO = "jsb-4kura4/multi-roblox"  # GitHub "owner/repo" for updates; filled in by publish_update.bat
EXE = getattr(sys, "frozen", False)  # True inside MultiRoblox.exe
# Built-in changelog; newer versions are also read from GitHub Releases.
CHANGELOG = {
    "1.0.5": ["Kill button on every account that is in game",
              "Go back to a previous version in Settings, just in case",
              "Accounts are now tiles, two per row: drag a whole tile to change the order",
              "Redesigned main window: cleaner header, softer corners, new bottom bar",
              "Groups are shown as one clean panel with small account avatars",
              "Redesigned Settings: icons for every option and clearer sections",
              "Settings and What's new never open bigger than the app window",
              "Faster start and fewer false antivirus warnings (new app build)",
              "Fixed avatars and usernames not appearing on the account cards",
              "Fixed the Profile section being called Accounts in Settings",
              "Multi Roblox is now open source (MIT License)"],
    "1.0.4": ["Real Roblox avatars and usernames on the account cards",
              "Game windows show the account name (Roblox - Main)",
              "Play time statistics: today on each card, more under Stats",
              "Favourite games: save with the star, pick from the list",
              "Colour themes: Aurora, Neon, Ocean, Sunset and Minimal (Settings)",
              "Slim scrollbar in the theme colours",
              "Account order: drag accounts by their handle to reorder them",
              "The order decides where each game goes when arranging, and the launch order",
              "New layout: Main (the first account big on the left, the others on the right)",
              "Groups: set the launch order with arrows and mark a main account with a star",
              "After Play all, a group with a main account uses the Main + others layout",
              "While a group is playing, Play all is greyed out and Kill closes its games",
              "Coloured status badges and a cleaner account list",
              "Fixed the 'Failed to load Python DLL' error after an update"],
    "1.0.3": ["Auto clicker (off by default): turn it on in Settings",
              "Clicks where your mouse is: only over Roblox games, or anywhere",
              "Shows a live click counter, or why it is paused",
              "Closing Multi Roblox can also close all Roblox games (Settings)",
              "Speed from 1 ms, with quick presets; F6 starts and stops it",
              "The What's new window now opens in the middle of the app"],
    "1.0.2": ["Fixed updates being undone because the app was still closing",
              "The installer now closes Multi Roblox reliably and keeps a log"],
    "1.0.1": ["Arrange: lay out all game windows on the screen with one click",
              "Layouts: grid, side by side, rows and cascade",
              "Games are arranged automatically after Play all (can be turned off)",
              "Version badge next to the title opens this window",
              "Footer buttons no longer disappear when the window is narrow"],
    "1.0.0": ["First release",
              "Run several Roblox accounts at once, each with its own saved login",
              "Join by game ID or private server link",
              "Groups: launch several accounts one after another with Play all",
              "Games are recognised per account: Ready / Launching / In game",
              "Settings: start with Windows, your name, welcome screen",
              "Performance: low priority for games, free RAM, minimize all games",
              "Updates: an Update button appears when a new version is out",
              "What's new window with the list of changes"],
}
APP_DIR = Path(sys.executable if EXE else __file__).resolve().parent


def migrate_old_data():
    """Versions up to 1.0.3 used Polish folder and file names: move them to the new ones."""
    old, new = APP_DIR / "dane", APP_DIR / "data"
    if old.is_dir():
        try:
            if not new.exists():
                old.rename(new)
            else:  # e.g. the installer already made an empty "data" folder
                for item in old.iterdir():
                    if not (new / item.name).exists():
                        shutil.move(str(item), str(new / item.name))
                old.rmdir()
        except OSError:
            pass
    if not new.is_dir():
        return old if old.is_dir() else new
    for stara, nowa in (("konta", "accounts"), ("ustawienia.json", "settings.json"),
                        ("statystyki.json", "stats.json")):
        try:
            if (new / stara).exists() and not (new / nowa).exists():
                (new / stara).rename(new / nowa)
        except OSError:
            pass
    try:
        for folder in (new / "accounts").iterdir():
            if (folder / "profil.json").exists() and not (folder / "profile.json").exists():
                (folder / "profil.json").rename(folder / "profile.json")
    except OSError:
        pass
    return new


OLD_SETTING_KEYS = {
    "nazwa": "name", "powitanie": "welcome", "zamykaj_okno": "close_account_window",
    "niski_priorytet": "low_priority", "czysc_ram": "free_ram", "grupy": "groups",
    "auto_aktualizacje": "auto_update", "ostatnia_wersja": "last_version", "uklad": "layout",
    "ukladaj_po_grupie": "arrange_after_group", "klik_wlaczony": "clicker_enabled",
    "klik_ms": "clicker_ms", "klik_tylko_roblox": "clicker_only_roblox",
    "przy_zamknieciu": "on_close", "kolejnosc": "order", "motyw": "theme",
    "nazwy_okien": "window_names", "ulubione": "favourites",
}
OLD_ITEM_KEYS = {"konta": "accounts", "gra": "game", "przerwa": "delay", "nazwa": "name"}


def migrate_settings(data):
    """Renames the old Polish keys inside settings.json (does nothing for new files)."""
    data = {OLD_SETTING_KEYS.get(k, k): v for k, v in data.items()}
    if isinstance(data.get("groups"), dict):
        data["groups"] = {n: {OLD_ITEM_KEYS.get(k, k): v for k, v in g.items()}
                          for n, g in data["groups"].items() if isinstance(g, dict)}
    if isinstance(data.get("favourites"), list):
        data["favourites"] = [{OLD_ITEM_KEYS.get(k, k): v for k, v in f.items()}
                              for f in data["favourites"] if isinstance(f, dict)]
    return data


DATA_DIR = migrate_old_data() if not (len(sys.argv) == 4 and sys.argv[1] == "--account") \
    else APP_DIR / "data"
ACCOUNTS = DATA_DIR / "accounts"
SETTINGS_FILE = DATA_DIR / "settings.json"
DEFAULTS = {"name": "", "welcome": True, "close_account_window": True,
            "low_priority": False, "free_ram": False,
            "groups": {}, "auto_update": True,
            "last_version": "",
            "layout": "grid", "arrange_after_group": True,
            "clicker_enabled": False, "clicker_ms": 100,
            "clicker_only_roblox": True, "on_close": "ask",
            "order": [], "theme": "aurora",
            "window_names": True, "favourites": [], "skip_version": ""}


def load_settings():
    try:
        data = migrate_settings(json.loads(SETTINGS_FILE.read_text(encoding="utf-8")))
        return {**DEFAULTS, **{k: v for k, v in data.items() if k in DEFAULTS}}
    except (OSError, ValueError, AttributeError):
        return dict(DEFAULTS)


def save_settings(settings_box):
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        SETTINGS_FILE.write_text(json.dumps(settings_box, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


settings = load_settings()
globals().update(THEMES.get(settings.get("theme"), THEMES["aurora"]))


def start_game(root, event_args, name=None):
    """Starts the game, then closes the web window to free RAM."""
    url = str(event_args.Uri)
    origin = str(event_args.InitiatingOrigin)
    if not url.startswith("roblox-player:") or not (
            origin.rstrip("/") == "https://www.roblox.com"):
        return  # anything else keeps the normal confirmation prompt
    try:
        os.startfile(url)
    except OSError:
        return
    event_args.Cancel = True
    match = re.search(r"browsertrackerid[:=](\d+)", url, re.I)
    if name and match:
        try:  # lets the main window recognise this account's game later
            (ACCOUNTS / name / "tracker.txt").write_text(match.group(1))
        except OSError:
            pass
    if load_settings()["close_account_window"]:
        threading.Timer(3, root.destroy).start()


def account_window(name, url):
    """Separate process: a Roblox window with one account's session."""
    import webview

    try:
        from webview.platforms import edgechromium
        original = edgechromium.EdgeChrome.on_webview_ready

        def finished(self, sender, args):
            original(self, sender, args)
            if args.IsSuccess:
                sender.CoreWebView2.Settings.IsPasswordAutosaveEnabled = True
                try:
                    sender.CoreWebView2.LaunchingExternalUriScheme += \
                        lambda _s, e, root=self.pywebview_window: start_game(root, e, name)
                except Exception:
                    pass  # older library: the window just stays open

        edgechromium.EdgeChrome.on_webview_ready = finished
    except Exception:
        pass  # the session persists even without password saving

    class AccountApi:
        """Called from the Roblox page: remembers the logged-in user (id and name only)."""

        def profile(self, data):
            try:
                if isinstance(data, dict) and str(data.get("id", "")).isdigit():
                    (ACCOUNTS / name / "profile.json").write_text(json.dumps({
                        "id": int(data["id"]), "name": str(data.get("name", ""))[:40],
                        "displayName": str(data.get("displayName", ""))[:40]}),
                        encoding="utf-8")
            except OSError:
                pass

    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = False
    web_window = webview.create_window(f"Roblox - {name}", url, width=1100, height=750,
                                     js_api=AccountApi())

    def fetch_profile():
        web_window.evaluate_js("""
            (function () {
                if (location.hostname.indexOf("roblox.com") < 0) return;
                fetch("https://users.roblox.com/v1/users/authenticated", {credentials: "include"})
                    .then(function (r) { return r.ok ? r.json() : null; })
                    .then(function (d) {
                        if (!d || !d.id) return;
                        var t = 0, i = setInterval(function () {
                            if (window.pywebview && window.pywebview.api && window.pywebview.api.profile) {
                                clearInterval(i); window.pywebview.api.profile(d);
                            } else if (++t > 40) { clearInterval(i); }
                        }, 250);
                    }).catch(function () {});
            })();
        """)

    web_window.events.loaded += fetch_profile
    game = re.fullmatch(r"https://www\.roblox\.com/games/([0-9]+)", url)
    if game:
        joined = []

        def join_game():
            # once per window: use the website's own "Play" function
            if joined:
                return
            joined.append(True)
            web_window.evaluate_js("""
                (function () {
                    var proby = 0, timer = setInterval(function () {
                        if (window.Roblox && Roblox.GameLauncher) {
                            clearInterval(timer);
                            Roblox.GameLauncher.joinMultiplayerGame(%s);
                        } else if (++proby > 40) {
                            clearInterval(timer);
                        }
                    }, 500);
                })();
            """ % game.group(1))

        web_window.events.loaded += join_game
    webview.start(gui="edgechromium", private_mode=False,
                  storage_path=str(ACCOUNTS / name))


def check_library():
    """Installs pywebview on first run, if the user agrees."""
    if importlib.util.find_spec("webview"):
        return True
    if not messagebox.askyesno("Multi Roblox", "The pywebview library is required "
                               "(downloaded from PyPI). Install it now?"):
        return False
    result = subprocess.run([sys.executable, "-m", "pip", "install", "pywebview==6.2.1"],
                           capture_output=True, text=True, errors="ignore",
                           creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:
        messagebox.showerror("Multi Roblox", "Installation failed:\n" + result.stderr[-800:])
        return False
    importlib.invalidate_caches()
    return True


def user_name(windows=False):
    """Name from settings, else Windows display name, else the login name."""
    if not windows and settings.get("name"):
        return settings["name"]
    try:
        buf = ctypes.create_unicode_buffer(256)
        size = wintypes.ULONG(256)
        if ctypes.windll.secur32.GetUserNameExW(3, buf, ctypes.byref(size)) and buf.value:
            return buf.value
    except Exception:
        pass
    return os.environ.get("USERNAME", "") or "there"


def take_lock():
    """Creates the mutex before Roblox does. Returns True on success."""
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    k32.CreateMutexW.restype = wintypes.HANDLE
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = k32.CreateMutexW(None, False, "ROBLOX_singletonEvent")
    if handle and ctypes.get_last_error() != 183:
        return True  # the handle stays open until the program closes
    if handle:  # someone else holds it: do not keep it alive ourselves
        k32.CloseHandle(handle)
    return False


class Starting:
    """Placeholder while the account window process is starting."""

    def poll(self):
        return None


class Finished:
    def poll(self):
        return 1


def open_account(name, url, quiet=False):
    old = processes.get(name)
    if old and old.poll() is None:
        if not quiet:
            messagebox.showinfo("Multi Roblox", f"The window for {name} is already open.")
        return False
    processes[name] = Starting()
    if name not in in_game.values() and "/login" not in url:
        pending[name] = time.time()
    fast_monitor.set()

    def launch():
        # in the background: antivirus scans can make process start slow
        try:
            processes[name] = subprocess.Popen(
                [sys.executable, *([] if EXE else [str(Path(__file__).resolve())]),
                 "--account", name, url],
                # the child exe unpacks itself independently of the main window
                env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"))
        except OSError:
            processes[name] = Finished()

    threading.Thread(target=launch, daemon=True).start()
    if not quiet:
        status.set(f"Opening the window for {name}...")
        start_overlay(name)
    return True


def lighten(colour, o=22):
    return "#" + "".join(f"{min(255, int(colour[i:i + 2], 16) + o):02x}" for i in (1, 3, 5))


def rounded_rect(list_canvas, x1, y1, x2, y2, r, **options):
    """Rounded rectangle drawn with true circular corners."""
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    points = []
    for cx, cy, start in ((x2 - r, y1 + r, -90), (x2 - r, y2 - r, 0),
                          (x1 + r, y2 - r, 90), (x1 + r, y1 + r, 180)):
        for i in range(13):
            angle = math.radians(start + i * 7.5)
            points += (cx + r * math.cos(angle), cy + r * math.sin(angle))
    return list_canvas.create_polygon(points, **options)


class Field(tk.Entry):
    """Rounded text field with a grey placeholder; get() ignores the placeholder."""

    def __init__(self, parent, placeholder="", width=None, **options):
        self._bg, self._focused = CARD, False
        sk = parent.winfo_fpixels("1i") / 96
        self._scale, self._pad = sk, int(14 * sk)
        self.holder = tk.Canvas(parent, bg=parent["bg"], highlightthickness=0,
                                  width=int((width or 20) * 8 * sk) + 2 * self._pad,
                                  height=int(40 * sk))
        super().__init__(self.holder, bg=CARD, fg=TEXT, relief="flat", bd=0,
                         insertbackground=TEXT, font=("Segoe UI", 11),
                         highlightthickness=0, **options)
        self._item = self.holder.create_window(self._pad, 0, window=self, anchor="w")
        self.holder.bind("<Configure>", self._draw)
        self.holder.bind("<Button-1>", lambda e: self.focus_set())
        self.placeholder, self.empty = placeholder, False
        self.bind("<FocusIn>", self._focus_in)
        self.bind("<FocusOut>", self._focus_out)
        self._focus_out()

    def _draw(self, _e=None):
        c = self.holder
        w, h = c.winfo_width(), int(c["height"])
        if w < 10:
            return
        c.delete("tlo")
        rounded_rect(c, 1, 1, w - 1, h - 1, min(h // 2, int(10 * self._scale)), fill=self._bg,
                    outline=ACCENT if self._focused else BORDER, width=2 if self._focused else 1,
                    tags="tlo")
        c.tag_lower("tlo")
        c.coords(self._item, self._pad, h // 2)
        c.itemconfigure(self._item, width=w - 2 * self._pad)

    def pack(self, ipady=6, **options):
        self.holder.configure(height=int((22 + 2 * ipady) * self._scale))
        self.holder.pack(**options)

    def configure(self, cnf=None, **options):
        if "bg" in options:
            self._bg = options["bg"]
            if hasattr(self, "kontener"):
                self.after_idle(self._draw)
        return tk.Entry.configure(self, cnf, **options)

    config = configure

    def _focus_in(self, _e=None):
        if _e is not None:
            self._focused = True
            self._draw()
        if self.empty:
            tk.Entry.delete(self, 0, "end")
            self.configure(fg=TEXT)
            self.empty = False

    def _focus_out(self, _e=None):
        if _e is not None:
            self._focused = False
            self._draw()
        if not tk.Entry.get(self):
            self.insert(0, self.placeholder)
            self.configure(fg=MUTED)
            self.empty = True

    def get(self):
        return "" if self.empty else tk.Entry.get(self)


def panel(parent, width_px, padx=16, pady=6):
    """Rounded box that grows with its content. Returns (canvas, inner frame)."""
    sk = parent.winfo_fpixels("1i") / 96
    px, py = int(padx * sk), int(pady * sk)
    c = tk.Canvas(parent, bg=parent["bg"], highlightthickness=0, width=int(width_px * sk),
                  height=20)
    inner = tk.Frame(c, bg=CARD)
    window_id = c.create_window(px, py, window=inner, anchor="nw")

    def draw(_e=None):
        w, h = c.winfo_width(), inner.winfo_reqheight() + 2 * py
        if int(c["height"]) != h:
            c.configure(height=h)
        if w < 10:
            return
        c.delete("tlo")
        rounded_rect(c, 1, 1, w - 1, h - 1, int(18 * sk), fill=CARD, outline=BORDER, tags="tlo")
        c.tag_lower("tlo")
        c.itemconfigure(window_id, width=w - 2 * px)

    c.bind("<Configure>", draw)
    inner.bind("<Configure>", draw)
    return c, inner


def card(parent, height_px=68, position="only"):
    """Rounded card with a hover outline. Returns (canvas, inner frame, bind_hover).
    position "first"/"middle"/"last" joins cards into one panel with thin dividers;
    hover and state then show as a small coloured marker on the left."""
    sk = root.winfo_fpixels("1i") / 96
    h, pad = int(height_px * sk), int(14 * sk)
    c = tk.Canvas(parent, height=h, bg=BG, highlightthickness=0)
    inner = tk.Frame(c, bg=CARD)
    window_id = c.create_window(pad, h // 2, window=inner, anchor="w")
    state_name = {"border": BORDER, "base": BORDER}

    def draw(_e=None):
        c.delete("tlo")
        w = c.winfo_width()
        if w < 10:
            return
        if position == "only":
            rounded_rect(c, 1, 1, w - 1, h - 1, int(15 * sk), fill=CARD,
                         outline=state_name["border"], tags="tlo")
        else:
            rr = int(15 * sk)
            top = 1 if position == "first" else -rr - 2
            bottom = h - 1 if position == "last" else h + rr + 2
            rounded_rect(c, 1, top, w - 1, bottom, rr, fill=CARD, outline=BORDER, tags="tlo")
            if position != "first":
                c.create_line(pad, 0, w - pad, 0, fill=mix(CARD, BORDER, 0.8), tags="tlo")
            marker = state_name["border"]
            if marker != BORDER:
                if marker == BORDER_HOVER:
                    marker = mix(CARD, ACCENT, 0.6)
                mw = max(3, int(3 * sk))
                rounded_rect(c, int(5 * sk), int(h * 0.3), int(5 * sk) + mw, int(h * 0.7),
                             mw // 2, fill=marker, outline="", tags="tlo")
        c.tag_lower("tlo")
        c.itemconfigure(window_id, width=w - 2 * pad)

    def pointer_inside():
        w = c.winfo_containing(*c.winfo_pointerxy())
        while w:
            if w is c:
                return True
            w = w.master
        return False

    def setter(_e=None):
        state_name["border"] = BORDER_HOVER if pointer_inside() else state_name["base"]
        draw()

    def set_outline(colour):
        if state_name["base"] != colour:
            state_name["base"] = state_name["border"] = colour
            draw()

    c.set_outline = set_outline

    def hook_hover(w):
        w.bind("<Enter>", lambda e: c.after_idle(setter), add="+")
        w.bind("<Leave>", lambda e: c.after_idle(setter), add="+")
        for child in w.winfo_children():
            hook_hover(child)

    c.bind("<Configure>", draw)
    return c, inner, hook_hover


def start_overlay(name="", seconds_total=7, title_text=None, subtitle_text=None):
    """Full-window loading overlay with a ring of fading dots."""
    global overlay
    if overlay:
        overlay.destroy()
    overlay = tk.Frame(root, bg=BG)
    overlay.place(x=0, y=0, relwidth=1, relheight=1)
    middle = tk.Frame(overlay, bg=BG)
    middle.place(relx=0.5, rely=0.45, anchor="center")
    sk = root.winfo_fpixels("1i") / 96
    size = int(90 * sk)
    ring = tk.Canvas(middle, width=size, height=size, bg=BG, highlightthickness=0)
    ring.pack()
    tk.Label(middle, text=title_text or "Launching" + (f"  \u2022  {name}" if name else ""),
             bg=BG, fg=TEXT, font=("Segoe UI", 16 if title_text else 14, "bold")).pack(pady=(14, 2))
    tk.Label(middle, text=subtitle_text or "This takes a few seconds...", bg=BG, fg=MUTED,
             font=("Segoe UI", 10)).pack()
    done = time.time() + seconds_total
    mine = overlay
    if title_text:  # welcome screen: click to skip
        mine.bind("<Button-1>", lambda e: setattr(mine, "skip", True))
    points = 10

    def step(i=0):
        if mine is not overlay:
            return
        if time.time() > done or getattr(mine, "skip", False):
            mine.destroy()
            status.set("Keep this window open while you play.")
            return
        ring.delete("all")
        c, ro = size / 2, size * 0.36
        for n in range(points):
            angle = 2 * math.pi * n / points - math.pi / 2
            force_close = ((i - n) % points) / points  # 0 = head of the tail
            brightness = 1 - force_close
            rr = size * (0.035 + 0.05 * brightness)
            x, y = c + ro * math.cos(angle), c + ro * math.sin(angle)
            colour = "#" + "".join(
                f"{int(a + (b - a) * brightness):02x}"
                for a, b in zip((0x25, 0x2b, 0x38), (0x8a, 0x6d, 0xff)))
            ring.create_oval(x - rr, y - rr, x + rr, y + rr, fill=colour, outline="")
        root.after(80, step, (i + 1) % points)

    step()


def button(parent, txt, colour, action, width_px=100, height_px=36, hover=None, disabled=False):
    """Rounded button with a hover highlight (greyed out and inactive if disabled)."""
    sk = parent.winfo_fpixels("1i") / 96
    w, h = int(width_px * sk), int(height_px * sk)
    # icon-only buttons (✕ ✎ ★ ▾ ...) use the symbol font, so they look the same everywhere
    font = (("Segoe UI Symbol", 11) if len(txt.strip()) <= 2 and not txt.strip().isalnum()
            else ("Segoe UI", 10, "bold"))
    c = tk.Canvas(parent, width=w, height=h, bg=parent["bg"],
                  highlightthickness=0, cursor="" if disabled else "hand2")
    if disabled:
        rounded_rect(c, 1, 1, w - 1, h - 1, min(h // 2, int(10 * sk)), fill=BORDER, outline="")
        c.create_text(w // 2, h // 2, text=txt, fill=DIMMED, font=font)
        return c
    bg_id = rounded_rect(c, 1, 1, w - 1, h - 1, min(h // 2, int(10 * sk)), fill=colour, outline="")
    c.create_text(w // 2, h // 2, text=txt, fill="white", font=font)
    c.bind("<Enter>", lambda e: c.itemconfigure(bg_id, fill=hover or lighten(colour)))
    c.bind("<Leave>", lambda e: c.itemconfigure(bg_id, fill=colour))
    c.bind("<Button-1>", lambda e: action())
    return c



def stretch_button(old, width, txt, colour, action, force=False):
    """Redraws a button so it fills the given width (used by the account tiles)."""
    sk = old.winfo_fpixels("1i") / 96
    w = int(width)
    if w < 40 or (abs(int(old["width"]) - w) < 2 and not force):
        return
    old.configure(width=w)
    old.delete("all")
    h = int(old["height"])
    bg_id = rounded_rect(old, 1, 1, w - 1, h - 1, min(h // 2, int(10 * sk)), fill=colour,
                         outline="")
    old.create_text(w // 2, h // 2, text=txt, fill="white", font=("Segoe UI", 10, "bold"))
    old.bind("<Enter>", lambda e: old.itemconfigure(bg_id, fill=lighten(colour)))
    old.bind("<Leave>", lambda e: old.itemconfigure(bg_id, fill=colour))
    old.bind("<Button-1>", lambda e: action())

def game_url(game):
    """Game ID / link -> page address, or None if invalid."""
    game = game.strip()
    if not game:
        return "https://www.roblox.com/home"
    if re.fullmatch(r"[0-9]+", game):
        return f"https://www.roblox.com/games/{game}"
    if game.startswith("https://www.roblox.com/"):
        return game
    return None


def play(name):
    game = game_field.get().strip()
    if not game:
        url = "https://www.roblox.com/home"
    elif re.fullmatch(r"[0-9]+", game):
        url = f"https://www.roblox.com/games/{game}"
    elif game.startswith("https://www.roblox.com/"):
        url = game  # e.g. a private server link
    else:
        messagebox.showwarning("Multi Roblox",
                               "Enter a game ID or a https://www.roblox.com/ link.")
        return
    open_account(name, url)


def remove_account(name):
    if not messagebox.askyesno("Multi Roblox", f"Remove account '{name}' and its saved login?"):
        return
    try:
        shutil.rmtree(ACCOUNTS / name)
    except OSError:
        messagebox.showerror("Multi Roblox", "Close this account's window first.")
    refresh()


def add_account():
    """Add-account dialog, then log in."""
    dialog = tk.Toplevel(root, bg=BG, padx=24, pady=22)
    dialog.title("Add account")
    dialog.resizable(False, False)
    dialog.transient(root)
    tk.Label(dialog, text="Add account", bg=BG, fg=TEXT,
             font=("Segoe UI", 15, "bold")).pack(anchor="w")
    tk.Label(dialog, text="Pick any label. You will log in to Roblox next.\n"
             "The login is remembered for this profile.", bg=BG, fg=MUTED,
             justify="left", font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 14))
    entry = Field(dialog, "e.g. Main", width=32)
    entry.pack(fill="x", ipady=7)
    err = tk.Label(dialog, text="", bg=BG, fg=RED, font=("Segoe UI", 9))
    err.pack(anchor="w", pady=(4, 8))

    def submit(_event=None):
        name = entry.get().strip()
        if not re.fullmatch(r"[A-Za-z0-9_]{1,30}", name):
            err.configure(text="Use letters, digits or _ (up to 30 characters).")
            return
        (ACCOUNTS / name).mkdir(exist_ok=True)
        dialog.destroy()
        refresh()
        open_account(name, "https://www.roblox.com/login")

    button_row = tk.Frame(dialog, bg=BG)
    button_row.pack(fill="x")
    button(button_row, "Log in", ACCENT, submit, width_px=110, height_px=38).pack(side="right")
    button(button_row, "Cancel", BORDER, dialog.destroy, width_px=90, height_px=38).pack(side="right", padx=8)
    entry.bind("<Return>", submit)
    dialog.bind("<Escape>", lambda e: dialog.destroy())
    dialog.update_idletasks()
    x = root.winfo_rootx() + (root.winfo_width() - dialog.winfo_reqwidth()) // 2
    y = root.winfo_rooty() + (root.winfo_height() - dialog.winfo_reqheight()) // 3
    dialog.geometry(f"+{x}+{y}")
    dark_title_bar(dialog)
    dialog.grab_set()
    entry.focus_set()


states = {}


pending = {}  # account -> time its game launch started
in_game = {}      # Roblox process id -> account
foreign = set()     # games not started from this app


def assign_games():
    """Links newly started Roblox processes to the account that launched them."""
    now = time.time()
    for k in [k for k, t in pending.items() if now - t > 180]:
        del pending[k]
    pids = [p for p, _ in games["list"]]
    for p in list(in_game):
        if p not in pids:
            del in_game[p]
    foreign.intersection_update(pids)
    trackers = {}
    for f in ACCOUNTS.glob("*/tracker.txt"):
        try:
            trackers[f.read_text().strip()] = f.parent.name
        except OSError:
            pass
    for p in pids:
        command = games.get("cmd", {}).get(p, "")
        for index, account in trackers.items():
            if index and re.search(rf"(?<!\d){index}(?!\d)", command):
                if in_game.get(p) != account:
                    in_game[p] = account
                    foreign.discard(p)
                    pending.pop(account, None)
                break
    for p in pids:
        if p in in_game or p in foreign:
            continue
        if pending:
            account = min(pending, key=pending.get)  # oldest launch first
            in_game[p] = account
            del pending[account]
        else:
            foreign.add(p)


def account_state(name):
    if name in in_game.values():
        return "In game", GREEN
    process = processes.get(name)
    if (process and process.poll() is None) or name in pending:
        return "Launching...", ACCENT
    return "Ready", MUTED


group_states = {}


def show_states():
    accounts_in_game = set(in_game.values())
    for name, (c, subtitle, description, slot, memory) in list(group_states.items()):
        try:
            accounts = settings["groups"].get(name, {}).get("accounts", [])
            count = sum(k in accounts_in_game for k in accounts)
            state_name = ("start" if sequence.get("group") == name else
                    "closing" if name in closing_groups else "game" if count else "idle")
            if memory["state"] != state_name:  # rebuild the buttons only when needed
                memory["state"] = state_name
                for w in slot.winfo_children():
                    w.destroy()
                if state_name == "start":
                    button(slot, "■  Stop", RED, lambda n=name: play_group(n),
                             width_px=96, height_px=34).pack(side="right")
                elif state_name == "idle":
                    button(slot, "▶  Play all", GREEN, lambda n=name: play_group(n),
                             width_px=104, height_px=34).pack(side="right")
                else:
                    button(slot, "⏻  Kill", RED, lambda n=name: kill_group(n),
                             width_px=68, height_px=34, disabled=state_name == "closing").pack(
                        side="right", padx=(6, 0))
                    button(slot, "Running", BORDER, None, width_px=78, height_px=34,
                             disabled=True).pack(side="right")
            if count:
                c.set_outline(GREEN)
                subtitle.configure(text=f"●  {count}/{len(accounts)}", fg=GREEN)
            else:
                c.set_outline(BORDER)
                subtitle.configure(text=description, fg=MUTED)
        except tk.TclError:
            group_states.pop(name, None)
    for name, (avatar, ring_id, badge, extra, username) in list(states.items()):
        try:
            txt, colour = account_state(name)
            avatar.itemconfigure(ring_id, outline=CARD if colour == MUTED else colour)
            badge.set_state(txt.rstrip("."), colour)
            if hasattr(avatar, "set_mode"):
                avatar.set_mode("closing" if "account:" + name in closing_groups else
                                "kill" if name in accounts_in_game else "play")
            today = time_today(name)
            parts = [username[:14]] if username else []
            if today >= 60:
                parts.append("⏱ " + format_time(today))
            extra.configure(text="  ·  ".join(parts))
        except tk.TclError:
            states.pop(name, None)


def refresh_states():
    """Updates Ready / Launching / In game on every card."""
    assign_games()
    count_time()
    if avatars["changed"] and not dragging:
        avatars["changed"] = False
        refresh()  # new avatar pictures
    show_states()
    root.after(1500, refresh_states)


# ---------- Groups: launch several accounts one after another
sequence = {}  # running group launch


def play_group(group_name):
    if sequence:
        if sequence["group"] == group_name:
            sequence.clear()
            status.set(f"Stopped group {group_name}.")
        else:
            status.set(f"Group {sequence['group']} is still launching.")
        refresh()
        return
    group = settings["groups"].get(group_name, {})
    existing = {f.name for f in ACCOUNTS.iterdir() if f.is_dir()}
    accounts = [k for k in group.get("accounts", []) if k in existing]  # the group's own order
    url = game_url(group.get("game", "") or game_field.get())
    if not accounts:
        messagebox.showinfo("Multi Roblox", "This group has no accounts.")
        return
    if url is None:
        messagebox.showwarning("Multi Roblox", "The group's game ID or link is invalid.")
        return
    sequence.update(group=group_name, queue=accounts, url=url, number=0,
                     delay=max(0, int(group.get("delay", 5))), state="start")
    fast_monitor.set()
    refresh()
    group_step()


def group_step():
    if not sequence:
        return
    q, index = sequence["queue"], sequence["number"]
    if sequence["state"] == "start":
        if index >= len(q):
            status.set(f"Group {sequence['group']}: all {len(q)} launched.")
            if settings["arrange_after_group"]:
                g = settings["groups"].get(sequence["group"], {})
                main = g.get("main") if g.get("main") in q else None
                order = ([main] + [k for k in q if k != main]) if main else list(q)
                # games need a moment to open their windows; a group with a main account
                # gets the "Main + others" layout
                root.after(8000, lambda: arrange_games("main" if main else None, order,
                                                  remember_layout=False))
            sequence.clear()
            refresh()
            return
        account = q[index]
        sequence.update(state="waiting", games_before=len(games["list"]), since=time.time())
        status.set(f"{sequence['group']}: launching {index + 1}/{len(q)}  ·  {account}")
        if not open_account(account, sequence["url"], quiet=True):
            sequence["state"] = "next"  # already open: skip
            sequence["since"] = time.time() - 999
    elif sequence["state"] == "waiting":
        account = q[index]
        process = processes.get(account)
        new_game = len(games["list"]) > sequence["games_before"]
        closed = process is None or process.poll() is not None
        if new_game or closed or time.time() - sequence["since"] > 90:
            sequence.update(state="next", since=time.time())
            if index + 1 < len(q):
                status.set(f"{sequence['group']}: next in {sequence['delay']} s...")
    elif sequence["state"] == "next":
        if time.time() - sequence["since"] >= sequence["delay"]:
            sequence["number"] += 1
            sequence["state"] = "start"
    root.after(500, group_step)


def edit_group(old_name=None):
    """Dialog to create or edit a group."""
    sk = root.winfo_fpixels("1i") / 96
    group_data = settings["groups"].get(old_name, {}) if old_name else {}
    d = tk.Toplevel(root, bg=BG, padx=int(24 * sk), pady=int(20 * sk))
    d.title("Edit group" if old_name else "New group")
    d.resizable(False, False)
    d.transient(root)
    tk.Label(d, text="Edit group" if old_name else "New group", bg=BG, fg=TEXT,
             font=("Segoe UI", 15, "bold")).pack(anchor="w")
    tk.Label(d, text="Accounts launch one by one, in the order you set.", bg=BG, fg=MUTED,
             font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 12))

    def caption(t):
        tk.Label(d, text=t, bg=BG, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(
            anchor="w", pady=(8, 4))

    caption("NAME")
    f_name = Field(d, "e.g. AFK farm", width=34)
    if old_name:
        f_name._focus_in()
        f_name.insert(0, old_name)
    f_name.pack(fill="x", ipady=6)
    caption("GAME ID OR LINK (EMPTY = USE THE MAIN FIELD)")
    f_game = Field(d, "Game ID or private server link")
    if group_data.get("game"):
        f_game._focus_in()
        f_game.insert(0, group_data["game"])
    f_game.pack(fill="x", ipady=6)
    caption("DELAY BETWEEN ACCOUNTS (SECONDS)")
    f_delay = Field(d, "5")
    if "delay" in group_data:
        f_delay._focus_in()
        f_delay.insert(0, str(group_data["delay"]))
    f_delay.pack(fill="x", ipady=6)

    caption("ACCOUNTS")
    box_canvas, box = panel(d, 340, padx=16, pady=4)
    box_canvas.pack(fill="x")
    accounts = ordered_accounts()
    chosen = [k for k in group_data.get("accounts", []) if k in accounts]  # = launch order
    main_pick = {"k": group_data.get("main") if group_data.get("main") in chosen else None}

    def draw_accounts():
        for w in box.winfo_children():
            w.destroy()
        if not accounts:
            tk.Label(box, text="Add accounts first.", bg=CARD, fg=MUTED).pack(pady=8)
            return
        # chosen accounts first (in launch order), then the rest
        for i, k in enumerate(chosen + [k for k in accounts if k not in chosen]):
            if i:
                tk.Frame(box, bg=BORDER, height=1).pack(fill="x")
            row_frame = tk.Frame(box, bg=CARD)
            row_frame.pack(fill="x", pady=int(5 * sk))
            on = k in chosen

            def on_change(v, k=k):
                if v and k not in chosen:
                    chosen.append(k)
                elif not v and k in chosen:
                    chosen.remove(k)
                    if main_pick["k"] == k:
                        main_pick["k"] = None
                d.after_idle(draw_accounts)

            toggle_switch(row_frame, on, on_change).pack(side="right")
            if on:
                index = chosen.index(k)

                def move(k=k, o=0):
                    j = chosen.index(k)
                    if 0 <= j + o < len(chosen):
                        chosen[j], chosen[j + o] = chosen[j + o], chosen[j]
                        draw_accounts()

                def toggle_main(k=k):
                    main_pick["k"] = None if main_pick["k"] == k else k
                    draw_accounts()

                is_main = main_pick["k"] == k
                button(row_frame, "★ Main" if is_main else "☆ Main", VIOLET if is_main else BORDER,
                         toggle_main, width_px=70, height_px=28).pack(
                    side="right", padx=(0, 8))
                button(row_frame, "▼", BORDER, lambda f=move: f(o=1), width_px=28, height_px=28).pack(
                    side="right", padx=(0, 4))
                button(row_frame, "▲", BORDER, lambda f=move: f(o=-1), width_px=28, height_px=28).pack(
                    side="right", padx=(0, 4))
                tk.Label(row_frame, text=f"{index + 1}", bg=ACCENT, fg="white", width=2,
                         font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 8))
            tk.Label(row_frame, text=k, bg=CARD, fg=TEXT if on else MUTED,
                     font=("Segoe UI", 10, "bold")).pack(side="left")

    draw_accounts()
    tk.Label(d, text="▲▼ = launch order (also the order on the screen).  "
             "☆ Main = main account: it gets the big window after Play all.", bg=BG, fg=MUTED,
             font=("Segoe UI", 8), justify="left", wraplength=int(380 * sk)).pack(
        anchor="w", pady=(6, 0))

    err = tk.Label(d, text="", bg=BG, fg=RED, font=("Segoe UI", 9))
    err.pack(anchor="w", pady=(8, 0))

    def save(_e=None):
        name = f_name.get().strip()
        game = f_game.get().strip()
        if not re.fullmatch(r"[A-Za-z0-9_ ]{1,24}", name):
            err.configure(text="Name: letters, digits, spaces or _ (up to 24).")
            return
        if name != old_name and name in settings["groups"]:
            err.configure(text="A group with this name already exists.")
            return
        if game and game_url(game) is None:
            err.configure(text="Game: digits only or a https://www.roblox.com/ link.")
            return
        delay = f_delay.get().strip() or "5"
        if not delay.isdigit() or int(delay) > 600:
            err.configure(text="Delay: a number of seconds (0-600).")
            return
        if not chosen:
            err.configure(text="Pick at least one account.")
            return
        if old_name:
            settings["groups"].pop(old_name, None)
        settings["groups"][name] = {"accounts": list(chosen), "game": game,
                                      "delay": int(delay), "main": main_pick["k"]}
        save_settings(settings)
        d.destroy()
        refresh()

    button_row = tk.Frame(d, bg=BG)
    button_row.pack(fill="x", pady=(10, 0))
    button(button_row, "Save", ACCENT, save, width_px=100, height_px=38).pack(side="right")
    button(button_row, "Cancel", BORDER, d.destroy, width_px=90, height_px=38).pack(side="right", padx=8)
    d.bind("<Escape>", lambda e: d.destroy())
    d.bind("<Return>", save)
    d.update_idletasks()
    x = root.winfo_rootx() + (root.winfo_width() - d.winfo_reqwidth()) // 2
    d.geometry(f"+{max(0, x)}+{root.winfo_rooty() + int(30 * sk)}")
    dark_title_bar(d)
    d.grab_set()
    f_name.focus_set()


def remove_group(name):
    if messagebox.askyesno("Multi Roblox", f"Delete group '{name}'? Accounts stay."):
        settings["groups"].pop(name, None)
        save_settings(settings)
        refresh()


def section_header(txt, right_text=None, action=None, first=False, glyph=None, colour=None,
                   count=None):
    row_frame = tk.Frame(account_list, bg=BG)
    row_frame.pack(fill="x", pady=(2 if first else 14, 4), padx=2)
    if glyph:
        tk.Label(row_frame, text=glyph, bg=BG, fg=colour or ACCENT,
                 font=("Segoe UI Symbol", 10, "bold")).pack(side="left", padx=(0, 6))
    tk.Label(row_frame, text=txt, bg=BG, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(side="left")
    if count is not None:
        sk = root.winfo_fpixels("1i") / 96
        f = ("Segoe UI", 8, "bold")
        cw = int(root.tk.call("font", "measure", f, str(count))) + int(14 * sk)
        ch = int(18 * sk)
        badge = tk.Canvas(row_frame, width=cw, height=ch, bg=BG, highlightthickness=0)
        rounded_rect(badge, 0, 0, cw, ch, ch // 2, fill=CARD, outline=BORDER)
        badge.create_text(cw // 2, ch // 2, text=str(count), fill=MUTED, font=f)
        badge.pack(side="left", padx=(8, 0))
    if right_text:
        l = tk.Label(row_frame, text=right_text, bg=BG, fg=ACCENT if action else MUTED,
                     font=("Segoe UI", 8, "bold"), cursor="hand2" if action else "")
        l.pack(side="right")
        if action:
            l.bind("<Button-1>", lambda e: action())


def panel_position(i, count):
    if count == 1:
        return "only"
    return "first" if i == 0 else "last" if i == count - 1 else "middle"


def avatar_stack(parent, names, sk, most=4):
    """Small overlapping circles with the first letter of each account."""
    size = int(20 * sk)
    step = int(size * 0.62)
    shown = names[:most]
    extra = len(names) - len(shown)
    w = size + step * (len(shown) - 1 + (1 if extra else 0)) + 2
    c = tk.Canvas(parent, width=w, height=size + 2, bg=CARD, highlightthickness=0)
    for i, k in enumerate(shown):
        x = 1 + i * step
        colour = AVATAR_COLOURS[sum(map(ord, k)) % len(AVATAR_COLOURS)]
        c.create_oval(x, 1, x + size, 1 + size, fill=colour, outline=CARD, width=2)
        c.create_text(x + size / 2, 1 + size / 2, text=k[0].upper(), fill="white",
                      font=("Segoe UI", 7, "bold"))
    if extra:
        x = 1 + len(shown) * step
        c.create_oval(x, 1, x + size, 1 + size, fill=BORDER, outline=CARD, width=2)
        c.create_text(x + size / 2, 1 + size / 2, text=f"+{extra}", fill=TEXT,
                      font=("Segoe UI", 7, "bold"))
    return c


def group_cards(sk):
    section_header("GROUPS", "+ New group", edit_group, glyph="◈", colour=VIOLET,
                   count=len(settings["groups"]) or None,
                    first=not settings["clicker_enabled"])
    if not settings["groups"]:
        tk.Label(account_list, text="Group accounts to launch them one after another.", bg=BG,
                 fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", padx=2, pady=(2, 4))
        return
    d = int(40 * sk)
    names = sorted(settings["groups"], key=str.lower)
    for i, name in enumerate(names):
        g = settings["groups"][name]
        c, inner, hook_hover = card(account_list, height_px=68,
                                    position=panel_position(i, len(names)))
        c.pack(fill="x", pady=(5 if i == 0 else 0, 5 if i == len(names) - 1 else 0))
        icon = tk.Canvas(inner, width=d, height=d, bg=CARD, highlightthickness=0)
        rounded_rect(icon, 1, 1, d - 1, d - 1, int(d * 0.34), fill=mix(CARD, VIOLET, 0.22),
                     outline="")
        icon.create_text(d // 2, d // 2, text="◈", fill=VIOLET, font=("Segoe UI Symbol", 15))
        icon.pack(side="left")
        button(inner, "✕", BORDER, lambda n=name: remove_group(n), width_px=34, height_px=34,
                 hover=RED).pack(side="right")
        button(inner, "✎", BORDER, lambda n=name: edit_group(n), width_px=34, height_px=34).pack(
            side="right", padx=(8, 6))
        slot = tk.Frame(inner, bg=CARD)  # Play all / Stop / Running + Kill
        slot.pack(side="right")
        txt = tk.Frame(inner, bg=CARD)
        txt.pack(side="left", padx=12)
        tk.Label(txt, text=name if len(name) <= 14 else name[:13] + "…", bg=CARD,
                 fg=TEXT, font=("Segoe UI", 12, "bold")).pack(anchor="w")
        n = len(g["accounts"])
        main = g.get("main") if g.get("main") in g["accounts"] else None
        description = f"{n} account{'s' if n != 1 else ''}"
        if main:
            description += "  ·  ★ " + (main if len(main) <= 8 else main[:7] + "…")
        row2 = tk.Frame(txt, bg=CARD)
        row2.pack(anchor="w", pady=(2, 0))
        avatar_stack(row2, g["accounts"], sk).pack(side="left", padx=(0, 6))
        subtitle = tk.Label(row2, text=description, bg=CARD, fg=MUTED, font=("Segoe UI", 9))
        subtitle.pack(side="left")
        group_states[name] = (c, subtitle, description, slot, {"state": None})
        hook_hover(inner)


# ---------- Profiles and avatars (from Roblox's public thumbnail service)
avatars = {"changed": False, "failed": {}}


def account_profile(name):
    try:
        return json.loads((ACCOUNTS / name / "profile.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def avatar_size():
    d = int(54 * root.winfo_fpixels("1i") / 96)
    return next((r for r in (48, 50, 60, 75, 100, 110, 150) if r >= d), 150)


def avatar_thread():
    """Downloads the head-shot of every account whose Roblox user id is known."""
    import urllib.request
    while True:
        try:
            r = avatar_size_cache[0]
            for folder in ACCOUNTS.iterdir():
                profile = account_profile(folder.name)
                user_id = profile.get("id")
                file_path = folder / "avatar.png"
                if not user_id or time.time() - avatars["failed"].get(folder.name, 0) < 600:
                    continue
                fresh = (file_path.exists() and time.time() - file_path.stat().st_mtime < 86400
                            and file_path.stat().st_mtime >= (folder / "profile.json").stat().st_mtime)
                if fresh:
                    continue
                try:
                    req = urllib.request.Request(
                        "https://thumbnails.roblox.com/v1/users/avatar-headshot"
                        f"?userIds={int(user_id)}&size={r}x{r}&format=Png&isCircular=false",
                        headers={"User-Agent": "MultiRoblox"})
                    with urllib.request.urlopen(req, timeout=10) as response:
                        url = json.loads(response.read().decode("utf-8"))["data"][0]["imageUrl"]
                    if not re.match(r"https://[a-z0-9.-]+\.rbxcdn\.com/", url or ""):
                        raise ValueError("unexpected image address")
                    with urllib.request.urlopen(urllib.request.Request(
                            url, headers={"User-Agent": "MultiRoblox"}), timeout=10) as response:
                        data = response.read(2_000_000)
                    if not data.startswith(b"\x89PNG"):
                        raise ValueError("not a PNG")
                    file_path.write_bytes(data)
                    avatars["changed"] = True
                except Exception:
                    avatars["failed"][folder.name] = time.time()
        except Exception:
            pass
        time.sleep(20)


avatar_size_cache = [48]


# ---------- Play time statistics
STATS_FILE = DATA_DIR / "stats.json"
try:
    stats = json.loads(STATS_FILE.read_text(encoding="utf-8"))
    for _old_key, _new_key in (("dni", "days"), ("razem", "total")):  # files from 1.0.4 beta
        if _old_key in stats:
            stats[_new_key] = stats.pop(_old_key)
    stats.setdefault("days", {})
    stats.setdefault("total", {})
except (OSError, ValueError):
    stats = {"days": {}, "total": {}}
timing = {"last": time.monotonic(), "saved": time.monotonic()}


def save_stats():
    days = stats["days"]
    for old in sorted(days)[:-60]:  # keep the last 60 days
        del days[old]
    try:
        STATS_FILE.write_text(json.dumps(stats), encoding="utf-8")
    except OSError:
        pass


def count_time():
    now = time.monotonic()
    dt = min(now - timing["last"], 10)  # a sleeping PC does not count
    timing["last"] = now
    today = stats["days"].setdefault(time.strftime("%Y-%m-%d"), {})
    for account in set(in_game.values()):
        today[account] = today.get(account, 0) + dt
        stats["total"][account] = stats["total"].get(account, 0) + dt
    if now - timing["saved"] > 60:
        timing["saved"] = now
        save_stats()


def format_time(seconds):
    m = int(seconds // 60)
    return f"{m // 60}h {m % 60:02d}m" if m >= 60 else f"{m}m"


def time_today(account):
    return stats["days"].get(time.strftime("%Y-%m-%d"), {}).get(account, 0)


def show_stats():
    sk = root.winfo_fpixels("1i") / 96
    o = tk.Toplevel(root, bg=BG, padx=int(22 * sk), pady=int(18 * sk))
    o.title("Play time")
    o.resizable(False, False)
    o.transient(root)
    tk.Label(o, text="Play time", bg=BG, fg=TEXT, font=("Segoe UI", 16, "bold")).pack(anchor="w")
    tk.Label(o, text="Time each account spent in a game (last 7 days).", bg=BG, fg=MUTED,
             font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 10))
    days = [time.strftime("%Y-%m-%d", time.localtime(time.time() - 86400 * i))
           for i in range(6, -1, -1)]
    accounts = ordered_accounts()
    max_value = max([stats["days"].get(d, {}).get(k, 0) for d in days for k in accounts] + [1])
    if not accounts:
        tk.Label(o, text="No accounts yet.", bg=BG, fg=MUTED).pack(pady=20)
    for k in accounts:
        c, p = panel(o, 380, padx=16, pady=10)
        c.pack(fill="x", pady=4)
        top_row = tk.Frame(p, bg=CARD)
        top_row.pack(fill="x")
        tk.Label(top_row, text=k, bg=CARD, fg=TEXT, font=("Segoe UI", 11, "bold")).pack(side="left")
        week = sum(stats["days"].get(d, {}).get(k, 0) for d in days)
        tk.Label(top_row, text=f"Today {format_time(time_today(k))}   ·   7 days "
                 f"{format_time(week)}   ·   All {format_time(stats['total'].get(k, 0))}",
                 bg=CARD, fg=MUTED, font=("Segoe UI", 8)).pack(side="right")
        w, h = int(340 * sk), int(46 * sk)
        chart = tk.Canvas(p, width=w, height=h, bg=CARD, highlightthickness=0)
        chart.pack(fill="x", pady=(8, 0))
        slot_w = w // 7
        for i, d in enumerate(days):
            v = stats["days"].get(d, {}).get(k, 0)
            bar_h = max(2, int((h - 16 * sk) * v / max_value))
            x = i * slot_w + slot_w // 4
            rounded_rect(chart, x, h - 14 * sk - bar_h, x + slot_w // 2, h - 14 * sk, 3,
                        fill=ACCENT if i == 6 else mix(CARD, ACCENT, 0.55),
                        outline="")
            chart.create_text(x + slot_w // 4, h - 5 * sk, text=time.strftime(
                "%a", time.strptime(d, "%Y-%m-%d"))[:2], fill=FAINT, font=("Segoe UI", 7))
    bottom_row = tk.Frame(o, bg=BG)
    bottom_row.pack(fill="x", pady=(12, 0))
    button(bottom_row, "Close", ACCENT, o.destroy, width_px=96, height_px=36).pack(side="right")
    o.bind("<Escape>", lambda e: o.destroy())
    o.update_idletasks()
    x = root.winfo_rootx() + (root.winfo_width() - o.winfo_reqwidth()) // 2
    y = max(0, root.winfo_rooty() + (root.winfo_height() - o.winfo_reqheight()) // 2)
    o.geometry(f"+{max(0, x)}+{y}")
    dark_title_bar(o)


# ---------- Favourite games
def game_name(game):
    """Game name from Roblox's public API (None if unknown)."""
    import urllib.request
    m = re.search(r"(?:^|/games/)([0-9]{3,})", game)
    if not m:
        return None
    try:
        def fetch(url):
            with urllib.request.urlopen(urllib.request.Request(
                    url, headers={"User-Agent": "MultiRoblox"}), timeout=8) as response:
                return json.loads(response.read().decode("utf-8"))
        user_id = fetch(f"https://apis.roblox.com/universes/v1/places/{m.group(1)}/universe")
        data = fetch(f"https://games.roblox.com/v1/games?universeIds={int(user_id['universeId'])}")
        return str(data["data"][0]["name"])[:40]
    except Exception:
        return None


def save_favourite():
    game = game_field.get().strip()
    if not game:
        status.set("Type a game ID or link first, then press ★.")
        return
    if game_url(game) is None:
        messagebox.showwarning("Multi Roblox", "Enter a game ID or a https://www.roblox.com/ link.")
        return
    sk = root.winfo_fpixels("1i") / 96
    d = tk.Toplevel(root, bg=BG, padx=int(24 * sk), pady=int(20 * sk))
    d.title("Save favourite")
    d.resizable(False, False)
    d.transient(root)
    tk.Label(d, text="Save favourite", bg=BG, fg=TEXT, font=("Segoe UI", 15, "bold")).pack(anchor="w")
    tk.Label(d, text=game if len(game) <= 48 else game[:47] + "…", bg=BG, fg=MUTED,
             font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 12))
    tk.Label(d, text="NAME", bg=BG, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
    entry = Field(d, "Looking up the game name..." if re.search(r"[0-9]{3,}", game)
                else "e.g. My private server", width=32)
    entry.pack(fill="x", ipady=6, pady=(4, 0))
    result = {}

    def look_up():
        result["name"] = game_name(game)
        result["ready"] = True

    def fill_name():
        if not d.winfo_exists():
            return
        if not result.get("ready"):
            d.after(200, fill_name)
            return
        if result.get("name") and not entry.get():
            entry._focus_in()
            entry.insert(0, result["name"])
        elif entry.empty:
            entry.placeholder = "e.g. My private server"
            tk.Entry.delete(entry, 0, "end")
            entry._focus_out()

    threading.Thread(target=look_up, daemon=True).start()
    fill_name()

    def save(_e=None):
        name = entry.get().strip()[:40] or game[:40]
        fav_list = [u for u in settings["favourites"] if u.get("game") != game]
        fav_list.insert(0, {"name": name, "game": game})
        settings["favourites"] = fav_list[:30]
        save_settings(settings)
        d.destroy()
        status.set(f"Saved “{name}” to favourites.")

    row_frame = tk.Frame(d, bg=BG)
    row_frame.pack(fill="x", pady=(16, 0))
    button(row_frame, "Save", ACCENT, save, width_px=100, height_px=38).pack(side="right")
    button(row_frame, "Cancel", BORDER, d.destroy, width_px=90, height_px=38).pack(side="right", padx=8)
    d.bind("<Escape>", lambda e: d.destroy())
    d.bind("<Return>", save)
    d.update_idletasks()
    x = root.winfo_rootx() + (root.winfo_width() - d.winfo_reqwidth()) // 2
    y = root.winfo_rooty() + (root.winfo_height() - d.winfo_reqheight()) // 2
    d.geometry(f"+{max(0, x)}+{max(0, y)}")
    dark_title_bar(d)
    d.grab_set()
    entry.focus_set()


favourites_popup = [None]


def show_favourites(_e=None):
    """Dark list of saved games under the Join field."""
    if favourites_popup[0] and favourites_popup[0].winfo_exists():
        favourites_popup[0].destroy()
        return
    sk = root.winfo_fpixels("1i") / 96
    p = favourites_popup[0] = tk.Toplevel(root, bg=BORDER)
    p.overrideredirect(True)
    inner = tk.Frame(p, bg=CARD, padx=int(6 * sk), pady=int(6 * sk))
    inner.pack(padx=1, pady=1, fill="both")
    tk.Label(inner, text="FAVOURITE GAMES", bg=CARD, fg=MUTED,
             font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=int(8 * sk), pady=(2, 4))
    if not settings["favourites"]:
        tk.Label(inner, text="Nothing saved yet.\nType a game ID or link and press ★.",
                 bg=CARD, fg=MUTED, font=("Segoe UI", 9), justify="left").pack(
            anchor="w", padx=int(8 * sk), pady=(0, 6))
    for u in settings["favourites"]:
        row_frame = tk.Frame(inner, bg=CARD, cursor="hand2")
        row_frame.pack(fill="x")
        name = tk.Label(row_frame, text=u["name"], bg=CARD, fg=TEXT, anchor="w",
                         font=("Segoe UI", 10, "bold"), cursor="hand2")
        name.pack(side="left", padx=(int(8 * sk), 6), pady=int(4 * sk))
        short = u["game"] if len(u["game"]) <= 22 else u["game"][:21] + "…"
        description = tk.Label(row_frame, text=short, bg=CARD, fg=FAINT, font=("Segoe UI", 8), cursor="hand2")
        description.pack(side="left")
        remove_label = tk.Label(row_frame, text="✕", bg=CARD, fg=FAINT, font=("Segoe UI", 9, "bold"),
                          cursor="hand2", padx=8)
        remove_label.pack(side="right")

        def choose(e, g=u["game"]):
            tk.Entry.delete(game_field, 0, "end")
            game_field._focus_in()
            game_field.insert(0, g)
            p.destroy()

        def remove_favourite(e, g=u["game"]):
            settings["favourites"] = [x for x in settings["favourites"] if x.get("game") != g]
            save_settings(settings)
            p.destroy()
            show_favourites()

        parts = (row_frame, name, description, remove_label)
        for w in parts:
            w.bind("<Enter>", lambda e, c=parts: [x.configure(bg=BORDER) for x in c])
            w.bind("<Leave>", lambda e, c=parts: [x.configure(bg=CARD) for x in c])
        for w in (row_frame, name, description):
            w.bind("<Button-1>", choose)
        remove_label.bind("<Button-1>", remove_favourite)
    p.update_idletasks()
    width_px = max(p.winfo_reqwidth(), game_field.holder.winfo_width())
    p.geometry(f"{width_px}x{p.winfo_reqheight()}+{game_field.holder.winfo_rootx()}"
               f"+{game_field.holder.winfo_rooty() + game_field.holder.winfo_height() + 4}")
    try:
        hwnd = ctypes.windll.user32.GetParent(p.winfo_id())
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(ctypes.c_int(2)), 4)
    except Exception:
        pass
    p.bind("<Escape>", lambda e: p.destroy())
    p.bind("<FocusOut>", lambda e: p.after(150, lambda: p.winfo_exists() and p.destroy()))
    p.focus_force()


closing_groups = set()


def kill_group(name):
    accounts = set(settings["groups"].get(name, {}).get("accounts", []))
    pids = {p for p, k in in_game.items() if k in accounts}
    if not pids:
        return
    confirm(f"Close {name}?",
              f"{len(pids)} Roblox game{'s' if len(pids) != 1 else ''} from this group "
              "will be closed. Other games keep running.",
              "Close games", lambda: close_processes(name, pids))


def kill_account(name):
    pids = {p for p, k in in_game.items() if k == name}
    if not pids:
        return
    confirm(f"Close {name}?", "The Roblox game of this account will be closed. "
            "Other games keep running.", "Close game",
            lambda: close_processes(name, pids, key="account:" + name))


def close_processes(name, pids, key=None):
    """Asks the group's games to close, then ends the ones still running."""
    key = key or name
    closing_groups.add(key)
    show_states()
    status.set(f"Closing {name}...")
    try:
        u32 = ctypes.windll.user32
        for hwnd in game_windows(pids):
            u32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
    except Exception:
        pass

    def finish_off():
        killed, orphans = [], []

        def taskkill(pid):
            try:
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True,
                               timeout=5, creationflags=subprocess.CREATE_NO_WINDOW)
            except Exception:
                pass

        # Roblox can take a while to exit after its window closes: keep checking for ~8 s
        for _ in range(8):
            try:
                remaining = [p for p, _ in list_games() if p in pids]
            except Exception:
                remaining = list(pids)  # cannot check: assume they are still running
            if not remaining:
                break
            for pid in remaining:
                taskkill(pid)
                killed.append(pid)
            time.sleep(1)
        # leftovers: Roblox processes with no window that no other running game owns
        # (only when nothing is being launched, so a starting game is never touched)
        if not pending and not sequence:
            try:
                all_items = {p for p, _ in list_games()}
                with_window = pids_with_windows(all_items)
                others = {p for p, k in in_game.items() if p not in pids}
                orphans = [p for p in all_items if p not in with_window and p not in others]
                for pid in orphans:
                    taskkill(pid)
            except Exception:
                pass
        try:
            with open(DATA_DIR / "lag.log", "a", encoding="utf-8") as file_path:
                file_path.write(f"\n=== Kill {name} {time.strftime('%H:%M:%S')}: group={sorted(pids)} "
                           f"forced={sorted(set(killed))} leftovers={orphans} "
                           + " | ".join(f"{p}: {games.get('cmd', {}).get(p, '')[:120]}"
                                        for p in orphans) + "\n")
        except OSError:
            pass
        fast_monitor.set()  # refresh the game list soon
        finished.set()

    def done():  # main thread: waits for the background work, then updates the window
        if not finished.is_set():
            root.after(300, done)
            return
        closing_groups.discard(key)
        for p in pids:
            in_game.pop(p, None)
        show_states()
        status.set(f"{name}: games closed.")

    finished = threading.Event()
    root.after(2000, lambda: (threading.Thread(target=finish_off, daemon=True).start(), done()))


def confirm(title_text, txt, button_text, action):
    """Small dark confirmation dialog."""
    sk = root.winfo_fpixels("1i") / 96
    d = tk.Toplevel(root, bg=BG, padx=int(26 * sk), pady=int(22 * sk))
    d.title("Multi Roblox")
    d.resizable(False, False)
    d.transient(root)
    tk.Label(d, text=title_text, bg=BG, fg=TEXT, font=("Segoe UI", 14, "bold")).pack(anchor="w")
    tk.Label(d, text=txt, bg=BG, fg=MUTED, font=("Segoe UI", 10), justify="left",
             wraplength=int(330 * sk)).pack(anchor="w", pady=(4, 0))
    row_frame = tk.Frame(d, bg=BG)
    row_frame.pack(fill="x", pady=(18, 0))
    button(row_frame, button_text, RED, lambda: (d.destroy(), action()), width_px=124,
             height_px=38).pack(side="right")
    button(row_frame, "Cancel", BORDER, d.destroy, width_px=86, height_px=38).pack(side="right", padx=8)
    d.bind("<Escape>", lambda e: d.destroy())
    d.update_idletasks()
    x = root.winfo_rootx() + (root.winfo_width() - d.winfo_reqwidth()) // 2
    y = root.winfo_rooty() + (root.winfo_height() - d.winfo_reqheight()) // 2
    d.geometry(f"+{max(0, x)}+{max(0, y)}")
    dark_title_bar(d)
    d.grab_set()


def ordered_accounts():
    """Accounts in the user's order (new accounts go to the end, A-Z)."""
    names = [f.name for f in ACCOUNTS.iterdir() if f.is_dir()]
    order = [k for k in settings.get("order", []) if k in names]
    return order + sorted((k for k in names if k not in order), key=str.lower)


def mix(k1, k2, t):
    """Colour between k1 and k2 (t = 0..1)."""
    a = [int(k1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(k2[i:i + 2], 16) for i in (1, 3, 5)]
    t = min(1.0, max(0.0, t))
    return "#" + "".join(f"{max(0, min(255, round(a[i] + (b[i] - a[i]) * t))):02x}"
                         for i in range(3))


class Badge(tk.Canvas):
    """Small rounded status badge."""

    def __init__(self, parent):
        sk = parent.winfo_fpixels("1i") / 96
        self._width, self._height = int(88 * sk), int(20 * sk)
        super().__init__(parent, width=self._width, height=self._height, bg=parent["bg"],
                         highlightthickness=0)
        self._state = None
        self.centred = False

    def set_state(self, txt, colour):
        if self._state == (txt, colour):
            return
        self._state = (txt, colour)
        self.delete("all")
        f = ("Segoe UI", 8, "bold")
        text_w = int(self.tk.call("font", "measure", f, "●  " + txt))
        w = min(self._width, text_w + 18)
        x0 = (self._width - w) // 2 if self.centred else 0
        rounded_rect(self, x0, 0, x0 + w, self._height, self._height // 2,
                     fill=mix(CARD, colour, 0.18), outline="")
        self.create_text(x0 + w // 2, self._height // 2, text="●  " + txt, fill=colour, font=f)


account_cards = []
account_grid = [None]
dragging = {}


def draggable(widget, name, skip=()):
    if widget in skip:
        return
    widget.bind("<ButtonPress-1>", lambda e: drag_press(e, name), add="+")
    widget.bind("<B1-Motion>", drag_move, add="+")
    widget.bind("<ButtonRelease-1>", drag_drop, add="+")
    if not isinstance(widget, tk.Entry):
        try:
            widget.configure(cursor="fleur")
        except tk.TclError:
            pass
    for child in widget.winfo_children():
        draggable(child, name, skip)


def drag_press(e, name):
    dragging.clear()
    dragging.update(name=name, start=(e.x_root, e.y_root), active=False, target=None)


def drag_begin():
    name = dragging["name"]
    dragging["active"] = True
    sk = root.winfo_fpixels("1i") / 96
    # a small floating copy of the account follows the mouse
    ghost = tk.Toplevel(root, bg=ACCENT)
    ghost.overrideredirect(True)
    try:
        ghost.attributes("-alpha", 0.92)
        ghost.attributes("-topmost", True)
    except tk.TclError:
        pass
    body = tk.Frame(ghost, bg=CARD, padx=int(12 * sk), pady=int(8 * sk))
    body.pack(padx=2, pady=2)
    d = int(26 * sk)
    colour = AVATAR_COLOURS[sum(map(ord, name)) % len(AVATAR_COLOURS)]
    dot = tk.Canvas(body, width=d, height=d, bg=CARD, highlightthickness=0)
    dot.create_oval(1, 1, d - 1, d - 1, fill=colour, outline="")
    dot.create_text(d // 2, d // 2, text=name[0].upper(), fill="white",
                    font=("Segoe UI", 9, "bold"))
    dot.pack(side="left")
    tk.Label(body, text=name, bg=CARD, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(
        side="left", padx=(8, 0))
    dragging["ghost"] = ghost
    for n, c in account_cards:
        if n == name:
            c.set_outline(BORDER_HOVER)
    status.set(f"Drop {name} on the place where it should go.")


def drag_move(e):
    if not dragging or not account_cards:
        return
    if not dragging["active"]:
        sx, sy = dragging["start"]
        if abs(e.x_root - sx) + abs(e.y_root - sy) < 8:
            return
        drag_begin()
    dragging["ghost"].geometry(f"+{e.x_root + 14}+{e.y_root + 10}")
    grid_frame = account_grid[0] or account_list
    x = e.x_root - grid_frame.winfo_rootx()
    y = e.y_root - grid_frame.winfo_rooty()
    boxes = [(c.winfo_x(), c.winfo_y(), c.winfo_width(), c.winfo_height())
             for _, c in account_cards]
    target = min(range(len(boxes)), key=lambda k: (boxes[k][0] + boxes[k][2] / 2 - x) ** 2
                 + (boxes[k][1] + boxes[k][3] / 2 - y) ** 2)
    if target != dragging["target"]:
        dragging["target"] = target
        for i, (n, c) in enumerate(account_cards):
            if n == dragging["name"]:
                c.set_outline(BORDER_HOVER)
            else:
                c.set_outline(ACCENT if i == target else BORDER)


def drag_drop(e):
    if not dragging:
        return
    active, name, target = dragging.get("active"), dragging["name"], dragging.get("target")
    if dragging.get("ghost"):
        dragging["ghost"].destroy()
    dragging.clear()
    if not active:
        return  # just a click
    names = [n for n, _ in account_cards]
    if target is not None and name in names:
        names.remove(name)
        names.insert(target, name)
    settings["order"] = names
    save_settings(settings)
    status.set("Order saved: it is used when arranging and launching games.")
    refresh()


class Scrollbar(tk.Canvas):
    """Slim rounded scrollbar in the theme colours."""

    def __init__(self, parent, target_index):
        sk = parent.winfo_fpixels("1i") / 96
        super().__init__(parent, width=int(10 * sk), bg=parent["bg"], highlightthickness=0)
        self.target_index, self.start_pos, self.end_pos, self.hover_on = target_index, 0.0, 1.0, False
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Enter>", lambda e: (setattr(self, "nad", True), self.draw()))
        self.bind("<Leave>", lambda e: (setattr(self, "nad", False), self.draw()))
        self.bind("<Button-1>", self.move)
        self.bind("<B1-Motion>", self.move)

    def set(self, start_pos, end_pos):
        self.start_pos, self.end_pos = float(start_pos), float(end_pos)
        self.draw()

    def draw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if h < 10:
            return
        y1 = self.start_pos * h
        y2 = max(self.end_pos * h, y1 + 24)
        rounded_rect(self, 2, y1 + 2, w - 2, y2 - 2, (w - 4) // 2,
                    fill=BORDER_HOVER if self.hover_on else BORDER, outline="")

    def move(self, e):
        h = max(1, self.winfo_height())
        self.target_index.yview_moveto(max(0.0, e.y / h - (self.end_pos - self.start_pos) / 2))


def round_picture(image):
    """Makes the corners of a square picture transparent, so it shows as a circle."""
    w, h = image.width(), image.height()
    r = min(w, h) / 2
    cx, cy = w / 2 - 0.5, h / 2 - 0.5
    for y in range(h):
        for x in range(w):
            if (x - cx) ** 2 + (y - cy) ** 2 > r * r:
                image.tk.call(image.name, "transparency", "set", x, y, 1)
    return image


def add_tile(parent, sk):
    """Empty slot next to the last account: a dashed "Add account" tile."""
    c = tk.Canvas(parent, height=int(232 * sk), bg=BG, highlightthickness=0, cursor="hand2")
    hover = [False]

    def draw(_e=None):
        w, h = c.winfo_width(), c.winfo_height()
        if w < 20:
            return
        c.delete("all")
        rounded_rect(c, 2, 2, w - 2, h - 2, int(15 * sk), fill=CARD if hover[0] else BG,
                     outline=ACCENT if hover[0] else BORDER_HOVER, dash=(4, 4))
        d = int(46 * sk)
        cx, cy = w / 2, h / 2 - int(12 * sk)
        c.create_oval(cx - d / 2, cy - d / 2, cx + d / 2, cy + d / 2,
                      fill=mix(CARD, ACCENT, 0.25), outline="")
        c.create_text(cx, cy - 1, text="+", fill=ACCENT, font=("Segoe UI", 18, "bold"))
        c.create_text(cx, cy + d / 2 + int(16 * sk), text="Add account", fill=TEXT_2,
                      font=("Segoe UI", 10, "bold"))

    def set_hover(on):
        hover[0] = on
        draw()

    c.bind("<Configure>", draw)
    c.bind("<Enter>", lambda e: set_hover(True))
    c.bind("<Leave>", lambda e: set_hover(False))
    c.bind("<Button-1>", lambda e: add_account())
    return c


def account_tile(parent, name, index, sk):
    """Profile-style account tile: colour band, round avatar, name, status and Play."""
    colour = AVATAR_COLOURS[sum(map(ord, name)) % len(AVATAR_COLOURS)]
    h = int(232 * sk)
    band_h = int(62 * sk)
    d = int(66 * sk)  # avatar
    rr = int(15 * sk)
    c = tk.Canvas(parent, height=h, bg=BG, highlightthickness=0, cursor="fleur")
    state = {"base": BORDER, "hover": False}
    band_top = mix(CARD, colour, 0.55)

    # widgets that live inside the tile
    info = tk.Frame(c, bg=CARD)
    shown_name = name if len(name) <= 14 else name[:13] + "…"
    tk.Label(info, text=shown_name, bg=CARD, fg=TEXT, font=("Segoe UI", 12, "bold")).pack()
    nick = account_profile(name).get("name", "")
    if nick and nick.lower() != name.lower():
        nick_txt, nick_fg = "@" + (nick if len(nick) <= 18 else nick[:17] + "…"), MUTED
    elif nick:
        nick_txt, nick_fg = "Roblox account", FAINT
    else:
        nick_txt, nick_fg = "Not played yet", FAINT
    tk.Label(info, text=nick_txt, bg=CARD, fg=nick_fg, font=("Segoe UI", 8)).pack()
    status_row = tk.Frame(c, bg=CARD)
    badge = Badge(status_row)
    badge.centred = True
    badge.pack()
    extra = tk.Label(status_row, text="", bg=CARD, fg=FAINT, font=("Segoe UI", 8))
    extra.pack()
    play_holder = tk.Frame(c, bg=CARD)
    mode = {"now": "play", "width": 0}
    looks = {"play": ("▶  Play", GREEN), "kill": ("⏻  Kill", RED), "closing": ("Closing...", BORDER)}

    def press():
        if mode["now"] == "play":
            play(name)
        elif mode["now"] == "kill":
            kill_account(name)

    play_btn = button(play_holder, "▶  Play", GREEN, press, width_px=150, height_px=36)
    play_btn.pack()
    info_id = c.create_window(0, 0, window=info, anchor="n")
    status_id = c.create_window(0, 0, window=status_row, anchor="n")
    play_id = c.create_window(0, 0, window=play_holder, anchor="s")

    image = None
    if (ACCOUNTS / name / "avatar.png").exists():
        try:
            image = round_picture(tk.PhotoImage(file=str(ACCOUNTS / name / "avatar.png")))
            if image.width() > d:  # never bigger than the circle
                image = image.subsample(max(1, -(-image.width() // d)))
        except tk.TclError:
            image = None
    c.image = image

    def draw(_e=None):
        w = c.winfo_width()
        if w < 20:
            return
        c.delete("bg")
        rounded_rect(c, 1, 1, w - 1, h - 1, rr, fill=CARD, outline="", tags="bg")
        # colour band with a soft fade, following the rounded top corners
        for y in range(1, band_h, 2):
            t = y / band_h
            inset = 0
            if y < rr:
                inset = rr - math.sqrt(max(0, rr * rr - (rr - y) ** 2))
            c.create_line(1 + inset, y, w - 1 - inset, y, width=2, tags="bg",
                          fill=mix(band_top, CARD, t ** 1.6))
        rounded_rect(c, 1, 1, w - 1, h - 1, rr, fill="", tags=("bg", "outline"),
                     outline=ACCENT if state["base"] == ACCENT else
                     (BORDER_HOVER if state["hover"] else state["base"]))
        # number chip and remove button on the band
        c.create_text(int(14 * sk), int(16 * sk), text=f"#{index}", anchor="w",
                      fill=TEXT_2, font=("Segoe UI", 9, "bold"), tags="bg")
        bs = int(24 * sk)
        x2, y1 = w - int(10 * sk), int(8 * sk)
        c.create_oval(x2 - bs, y1, x2, y1 + bs, fill=mix(band_top, BG, 0.45), outline="",
                      tags=("bg", "remove", "remove_bg"))
        c.create_text(x2 - bs / 2, y1 + bs / 2, text="✕", fill=TEXT_2,
                      font=("Segoe UI Symbol", 9), tags=("bg", "remove"))
        # avatar overlapping the band
        cx, cy = w / 2, band_h + int(4 * sk)
        c.create_oval(cx - d / 2 - 4, cy - d / 2 - 4, cx + d / 2 + 4, cy + d / 2 + 4,
                      fill=CARD, outline="", tags="bg")
        c.create_oval(cx - d / 2, cy - d / 2, cx + d / 2, cy + d / 2, outline="", tags="bg",
                      fill=mix(CARD, colour, 0.35) if image else colour)
        if image:
            c.create_image(cx, cy, image=image, tags="bg")
        else:
            c.create_text(cx, cy, text=name[0].upper(), fill="white",
                          font=("Segoe UI", 20, "bold"), tags="bg")
        c.coords(ring_id, cx - d / 2 - 2, cy - d / 2 - 2, cx + d / 2 + 2, cy + d / 2 + 2)
        c.tag_lower("bg")
        c.coords(info_id, w / 2, cy + d / 2 + int(8 * sk))
        c.coords(status_id, w / 2, cy + d / 2 + int(52 * sk))
        c.coords(play_id, w / 2, h - int(12 * sk))
        mode["width"] = w - int(28 * sk)
        stretch_button(play_btn, mode["width"], *looks[mode["now"]], press)

    ring_id = c.create_oval(0, 0, 1, 1, outline=CARD, width=3)
    c.bind("<Configure>", draw)
    c.tag_bind("remove", "<Enter>", lambda e: (c.itemconfigure("remove_bg", fill=RED),
                                               c.configure(cursor="hand2")))
    c.tag_bind("remove", "<Leave>", lambda e: (c.itemconfigure(
        "remove_bg", fill=mix(band_top, BG, 0.45)), c.configure(cursor="fleur")))
    c.tag_bind("remove", "<ButtonRelease-1>", lambda e: (dragging.clear(),
                                                         remove_account(name)))

    def inside():
        w = c.winfo_containing(*c.winfo_pointerxy())
        while w:
            if w is c:
                return True
            w = w.master
        return False

    def hover_check(_e=None):
        on = inside()
        if on != state["hover"]:
            state["hover"] = on
            c.itemconfigure("outline", outline=ACCENT if state["base"] == ACCENT else
                            (BORDER_HOVER if on else state["base"]))

    def set_outline(colour_):
        state["base"] = colour_
        c.itemconfigure("outline", outline=colour_ if colour_ != BORDER or not state["hover"]
                        else BORDER_HOVER)

    def set_mode(new):
        if new != mode["now"]:
            mode["now"] = new
            if mode["width"]:
                stretch_button(play_btn, mode["width"], *looks[new], press, force=True)

    c.set_outline = set_outline
    c.set_mode = set_mode
    for w in (c, info, status_row, play_holder, *info.winfo_children(),
              *status_row.winfo_children(), play_btn):
        w.bind("<Enter>", lambda e: c.after_idle(hover_check), add="+")
        w.bind("<Leave>", lambda e: c.after_idle(hover_check), add="+")
    states[name] = (c, ring_id, badge, extra, "")
    draggable(c, name, skip=(play_holder,))
    return c


def refresh():
    for widget in account_list.winfo_children():
        widget.destroy()
    states.clear()
    group_states.clear()
    account_cards.clear()
    accounts = ordered_accounts()
    counter.set(f"{len(accounts)}" if accounts else "")
    sk = root.winfo_fpixels("1i") / 96
    if not accounts:
        empty = tk.Frame(account_list, bg=BG)
        empty.pack(pady=int(50 * sk))
        d = int(72 * sk)
        icon = tk.Canvas(empty, width=d, height=d, bg=BG, highlightthickness=0)
        rounded_rect(icon, 1, 1, d - 1, d - 1, d // 3, fill=CARD, outline=BORDER)
        icon.create_text(d // 2, d // 2 - 2, text="+", fill=ACCENT,
                          font=("Segoe UI", 28, "bold"))
        icon.pack()
        tk.Label(empty, text="No accounts yet", bg=BG, fg=TEXT,
                 font=("Segoe UI", 14, "bold")).pack(pady=(14, 2))
        tk.Label(empty, text="Add your first Roblox account to get started.", bg=BG,
                 fg=MUTED, font=("Segoe UI", 10)).pack(pady=(0, 14))
        button(empty, "+ Add account", ACCENT, add_account, width_px=140, height_px=40).pack()
        return
    if settings["clicker_enabled"]:
        clicker_card(sk)
    group_cards(sk)
    section_header("ACCOUNTS", "+ Add", add_account, glyph="☺", colour=ACCENT, count=len(accounts))
    # accounts as square tiles, two per row
    tiles = tk.Frame(account_list, bg=BG)
    tiles.pack(fill="x", pady=(5, 5))
    tiles.grid_columnconfigure(0, weight=1, uniform="tile")
    tiles.grid_columnconfigure(1, weight=1, uniform="tile")
    account_grid[0] = tiles
    gap = int(5 * sk)
    for index, name in enumerate(accounts, 1):
        c = account_tile(tiles, name, index, sk)
        col = (index - 1) % 2
        c.grid(row=(index - 1) // 2, column=col, sticky="ew",
               padx=(0, gap) if col == 0 else (gap, 0), pady=gap)
        account_cards.append((name, c))
    if len(accounts) % 2:
        add_tile(tiles, sk).grid(row=len(accounts) // 2, column=1, sticky="nsew",
                                 padx=(gap, 0), pady=gap)
    refresh_states_now()


def refresh_states_now():
    # refresh immediately without starting a second polling loop
    show_states()


# ---------- Performance (standard Windows functions, the game itself is untouched)
ROBLOX_EXE = "RobloxPlayerBeta.exe"
games = {"list": []}  # [(pid, bytes of RAM)]
fast_monitor = threading.Event()


def list_games():
    result = subprocess.run(["tasklist", "/FO", "CSV", "/NH", "/FI", f"IMAGENAME eq {ROBLOX_EXE}"],
                           capture_output=True, text=True, errors="ignore",
                           creationflags=subprocess.CREATE_NO_WINDOW).stdout
    found = []
    for w in csv.reader(result.splitlines()):
        if len(w) >= 5 and w[1].isdigit():
            found.append((int(w[1]), int(re.sub(r"\D", "", w[4]) or 0) * 1024))
    return found


def command_line(pid):
    """Command line of a process (needs only limited query access, Windows 8.1+)."""
    k32, nt = ctypes.windll.kernel32, ctypes.windll.ntdll
    k32.OpenProcess.restype = wintypes.HANDLE
    h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ""
    try:
        length = wintypes.ULONG(0)
        nt.NtQueryInformationProcess(wintypes.HANDLE(h), 60, None, 0, ctypes.byref(length))
        if not length.value or length.value > 1 << 20:
            return ""
        buf = ctypes.create_string_buffer(length.value)
        if nt.NtQueryInformationProcess(wintypes.HANDLE(h), 60, buf, length,
                                        ctypes.byref(length)) != 0:
            return ""

        class UNICODE_STRING(ctypes.Structure):
            _fields_ = [("Length", ctypes.c_ushort), ("MaximumLength", ctypes.c_ushort),
                        ("Buffer", ctypes.c_void_p)]

        us = UNICODE_STRING.from_buffer(buf)
        return ctypes.wstring_at(us.Buffer, us.Length // 2) if us.Buffer else ""
    finally:
        k32.CloseHandle(wintypes.HANDLE(h))


def name_windows():
    """Shows the account name in the title of each game window."""
    u32 = ctypes.windll.user32
    accounts = dict(in_game)
    if not accounts:
        return
    PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    buf = ctypes.create_unicode_buffer(256)

    def cb(hwnd, _):
        pid = wintypes.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        account = accounts.get(pid.value)
        if account and u32.IsWindowVisible(hwnd) and not u32.GetWindow(hwnd, 4):
            u32.GetWindowTextW(hwnd, buf, 256)
            new_title = f"Roblox - {account}"
            if buf.value and buf.value != new_title:
                u32.SetWindowTextW(hwnd, new_title)
        return True

    u32.EnumWindows(PROC(cb), 0)


def monitor():
    """Background thread: RAM counter, low priority, optional RAM trim."""
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k32.K32EmptyWorkingSet.argtypes = [wintypes.HANDLE]
    k32.CloseHandle.argtypes = [wintypes.HANDLE]

    def set_priority(pid, priority_class):
        h = k32.OpenProcess(0x0200, False, pid)  # PROCESS_SET_INFORMATION
        if not h:
            return False
        ok = bool(k32.SetPriorityClass(h, priority_class))
        k32.CloseHandle(h)
        return ok

    lowered, last_trim = set(), time.time()
    while True:
        try:
            found = list_games()
            command_lines = games.setdefault("cmd", {})
            for pid, _ in found:
                if pid not in command_lines:
                    try:
                        command_lines[pid] = command_line(pid)
                    except Exception:
                        command_lines[pid] = ""
            for pid in list(command_lines):
                if pid not in {p for p, _ in found}:
                    del command_lines[pid]
            games["list"] = found
            if settings.get("window_names", True):
                name_windows()
            pids = {p for p, _ in found}
            lowered &= pids
            if settings["low_priority"]:
                for pid in pids - lowered:
                    if set_priority(pid, 0x4000):  # BELOW_NORMAL
                        lowered.add(pid)
            elif lowered:
                for pid in lowered:
                    set_priority(pid, 0x20)  # back to NORMAL
                lowered.clear()
            if settings["free_ram"] and time.time() - last_trim > 300:
                last_trim = time.time()
                for pid in pids:
                    h = k32.OpenProcess(0x0100 | 0x1000, False, pid)  # SET_QUOTA | QUERY_LIMITED
                    if h:
                        k32.K32EmptyWorkingSet(h)
                        k32.CloseHandle(h)
        except Exception:
            pass
        if sequence or pending:
            time.sleep(2)
        else:
            fast_monitor.clear()
            fast_monitor.wait(10)


def minimize_games():
    try:
        pids = {p for p, _ in list_games()}
    except Exception:
        pids = set()
    if not pids:
        status.set("No games are running.")
        return
    u32 = ctypes.windll.user32
    PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(hwnd, _):
        pid = wintypes.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pids and u32.IsWindowVisible(hwnd):
            u32.ShowWindow(hwnd, 6)  # SW_MINIMIZE
        return True

    u32.EnumWindows(PROC(cb), 0)
    status.set(f"Minimized {len(pids)} game window" + ("s." if len(pids) != 1 else "."))


# ---------- Updates (GitHub Releases; installed only after the user clicks Update)
update_info = {}


def version_tuple(w):
    return tuple(int(x) for x in re.findall(r"\d+", w)[:4])


def check_updates(manual=False):
    """Background thread: asks GitHub for the newest release."""
    import urllib.request
    result = {"manual": manual}
    try:
        if not REPO:
            raise RuntimeError("Updates are not set up yet.")
        req = urllib.request.Request(
            f"https://api.github.com/repos/{REPO}/releases/latest",
            headers={"User-Agent": "MultiRoblox", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
        newest = str(data.get("tag_name", "")).lstrip("vV")
        file_path = next((a for a in data.get("assets", [])
                     if a.get("name") == "MultiRoblox_Setup.exe"), None)
        url = file_path and file_path.get("browser_download_url", "")
        if not manual and newest == settings.get("skip_version"):
            url = None  # rolled back from this version: don't offer it again by itself
        if version_tuple(newest) > version_tuple(VERSION) and url and url.startswith(
                f"https://github.com/{REPO}/releases/download/"):
            notes = data.get("body") or ""
            sha = re.search(r"sha256[:\s]+([0-9a-fA-F]{64})", notes)
            result.update(state="new", version=newest, url=url, page=data.get("html_url", ""),
                         sha=sha.group(1).lower() if sha else None,
                         notes=re.sub(r"sha256[:\s]+[0-9a-fA-F]{64}", "", notes).strip())
        else:
            result["state"] = "none"
    except Exception as err:
        result.update(state="error", error=str(err))
    update_info.clear()
    update_info.update(result)


def download_and_install():
    """Background thread: downloads the installer and checks its checksum."""
    import hashlib
    import tempfile
    import urllib.request
    try:
        installer = Path(tempfile.gettempdir()) / f"MultiRoblox_Setup_{update_info['version']}.exe"
        req = urllib.request.Request(update_info["url"], headers={"User-Agent": "MultiRoblox"})
        digest = hashlib.sha256()
        with urllib.request.urlopen(req, timeout=30) as response, open(installer, "wb") as out:
            total_size, downloaded = int(response.headers.get("Content-Length") or 0), 0
            while True:
                chunk = response.read(1 << 16)
                if not chunk:
                    break
                out.write(chunk)
                digest.update(chunk)
                downloaded += len(chunk)
                if total_size:
                    update_info["progress"] = downloaded * 100 // total_size
        if update_info.get("sha") and digest.hexdigest() != update_info["sha"]:
            installer.unlink(missing_ok=True)
            raise RuntimeError("The downloaded file is damaged (checksum mismatch).")
        update_info.update(state="ready", file=str(installer))
    except Exception as err:
        update_info.update(state="download_failed", error=str(err))


def start_update():
    if update_info.get("state") != "new":
        return
    if not EXE:  # running the .pyw: just open the release page
        import webbrowser
        webbrowser.open(update_info.get("page") or f"https://github.com/{REPO}/releases")
        return
    notes = update_info.get("notes", "")[:500]
    if not messagebox.askyesno(
            "Update Multi Roblox",
            f"Update to version {update_info['version']}?\n\n"
            + (f"What's new:\n{notes}\n\n" if notes else "")
            + "Multi Roblox will close, update and start again.\n"
              "Running games keep running."):
        return
    if settings.get("skip_version"):
        settings["skip_version"] = ""
        save_settings(settings)
    update_info.update(state="downloading", progress=0)
    show_update_bar()
    threading.Thread(target=download_and_install, daemon=True).start()


def handle_updates():
    """Main thread: reacts to the background check / download."""
    state_name = update_info.get("state")
    if state_name == "new" and not update_info.get("shown"):
        update_info["shown"] = True
        show_update_bar()
    elif state_name in ("none", "error") and update_info.pop("manual", False):
        if state_name == "none":
            messagebox.showinfo("Multi Roblox", f"You have the newest version ({VERSION}).")
        else:
            messagebox.showwarning("Multi Roblox", "Could not check for updates:\n"
                                   + update_info.get("error", ""))
    elif state_name == "downloading":
        update_text.set(("Downloading version " + update_info["version"] if update_info.get("rollback")
                         else "Downloading update") + f"...  {update_info.get('progress', 0)}%")
    elif state_name == "ready":
        update_info["state"] = "installing"
        update_text.set("Installing...")
        # The installer must not see this app running: close account windows, start the
        # installer 2 s later from a separate command, then quit right away.
        for process in list(processes.values()):
            try:
                if process.poll() is None and hasattr(process, "terminate"):
                    process.terminate()
            except Exception:
                pass
        log_file = DATA_DIR / "update.log"
        command = (f'cmd /c "ping -n 3 127.0.0.1 >nul & start "" "{update_info["file"]}" '
                     f'/SILENT /SUPPRESSMSGBOXES /NORESTART /SP- /LOG="{log_file}""')
        try:
            # fresh environment: the restarted app must not look for this copy's temp files
            subprocess.Popen(command, creationflags=subprocess.CREATE_NO_WINDOW,
                             env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"))
        except OSError as err:
            messagebox.showerror("Multi Roblox", f"Could not start the installer:\n{err}")
            return
        root.after(150, lambda: (root.destroy(), os._exit(0)))
    elif state_name == "download_failed":
        if update_info.get("rollback"):
            update_info.clear()
            update_bar.pack_forget()
        else:
            update_info["state"] = "new"
            show_update_bar()
        messagebox.showerror("Multi Roblox", "Update failed:\n" + update_info.get("error", ""))
    root.after(400, handle_updates)


def show_update_bar():
    for w in update_bar.winfo_children():
        w.destroy()
    if update_info.get("state") == "downloading":
        tk.Label(update_bar, textvariable=update_text, bg=ACCENT, fg="white",
                 font=("Segoe UI", 10, "bold")).pack(side="left", padx=14, pady=10)
    else:
        tk.Label(update_bar, text=f"⬆  Update {update_info.get('version', '')} is available",
                 bg=ACCENT, fg="white", font=("Segoe UI", 10, "bold")).pack(
            side="left", padx=14, pady=10)
        later = tk.Label(update_bar, text="Later", bg=ACCENT, fg=ON_ACCENT, cursor="hand2",
                           font=("Segoe UI", 9, "bold"))
        later.pack(side="right", padx=(4, 12))
        later.bind("<Button-1>", lambda e: update_bar.pack_forget())
        button(update_bar, "Update", "#ffffff", start_update, width_px=84, height_px=30,
                 hover=WHITE_HOVER).pack(side="right", padx=4)
        for el in update_bar.winfo_children()[-1].find_all():
            if update_bar.winfo_children()[-1].type(el) == "text":
                update_bar.winfo_children()[-1].itemconfigure(el, fill=ON_WHITE)
    if not update_bar.winfo_ismapped():
        update_bar.pack(fill="x", padx=22, pady=(14, 0), before=middle)


# ---------- Going back to an older version (just in case a new one has a problem)
OLDEST_ROLLBACK = "1.0.5"  # older versions use the old data folder and can't read the new one
rollback_list = {}


def fetch_old_versions():
    """Background thread: installers of the older releases on GitHub."""
    import urllib.request
    found = []
    try:
        req = urllib.request.Request(
            f"https://api.github.com/repos/{REPO}/releases?per_page=30",
            headers={"User-Agent": "MultiRoblox", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=10) as response:
            releases = json.loads(response.read().decode("utf-8"))
        for release in releases:
            if release.get("draft") or release.get("prerelease"):
                continue
            version_str = str(release.get("tag_name", "")).lstrip("vV")
            if not (version_tuple(OLDEST_ROLLBACK) <= version_tuple(version_str)
                    < version_tuple(VERSION)):
                continue
            asset = next((x for x in release.get("assets", [])
                          if x.get("name") == "MultiRoblox_Setup.exe"), None)
            url = asset and asset.get("browser_download_url", "")
            if not url or not url.startswith(f"https://github.com/{REPO}/releases/download/"):
                continue
            sha = re.search(r"sha256[:\s]+([0-9a-fA-F]{64})", release.get("body") or "")
            found.append({"version": version_str, "url": url,
                          "sha": sha.group(1).lower() if sha else None,
                          "date": str(release.get("published_at", ""))[:10]})
        found.sort(key=lambda x: version_tuple(x["version"]), reverse=True)
        rollback_list.update(state="done", versions=found)
    except Exception as err:
        rollback_list.update(state="error", error=str(err))


def open_rollback(parent=None):
    if not REPO:
        messagebox.showinfo("Multi Roblox", "Updates are not set up yet.", parent=parent)
        return
    if update_info.get("state") in ("downloading", "ready", "installing"):
        return
    rollback_list.clear()
    rollback_list["state"] = "loading"
    threading.Thread(target=fetch_old_versions, daemon=True).start()
    sk = root.winfo_fpixels("1i") / 96
    d = tk.Toplevel(parent or root, bg=BG, padx=int(22 * sk), pady=int(18 * sk))
    d.title("Previous version")
    d.transient(parent or root)
    d.resizable(False, False)
    tk.Label(d, text="Go back to a previous version", bg=BG, fg=TEXT,
             font=("Segoe UI", 13, "bold")).pack(anchor="w")
    tk.Label(d, text="Use this if the newest version has a problem. Your accounts, logins and\n"
                     "settings stay as they are. The Update button will not come back by\n"
                     "itself for the version you leave (use Check now to get it again).",
             bg=BG, fg=MUTED, font=("Segoe UI", 9), justify="left").pack(anchor="w", pady=(4, 12))
    body = tk.Frame(d, bg=BG)
    body.pack(fill="x")
    info = tk.Label(body, text="Loading versions from GitHub...", bg=BG, fg=FAINT,
                    font=("Segoe UI", 10))
    info.pack(anchor="w", pady=6)
    bottom = tk.Frame(d, bg=BG)
    bottom.pack(fill="x", pady=(14, 0))
    button(bottom, "Cancel", BORDER, d.destroy, width_px=96, height_px=34).pack(side="right")

    def choose(item):
        if not EXE:  # running the .pyw: open the release page instead
            import webbrowser
            webbrowser.open(f"https://github.com/{REPO}/releases/tag/v{item['version']}")
            d.destroy()
            return
        if not messagebox.askyesno(
                "Previous version",
                f"Install version {item['version']} instead of {VERSION}?\n\n"
                "Multi Roblox will close, install it and start again.\n"
                "Running games keep running.", parent=d):
            return
        newest = update_info.get("version") if update_info.get("state") == "new" else VERSION
        settings["skip_version"] = max(newest, VERSION, key=version_tuple)
        save_settings(settings)
        d.destroy()
        update_info.clear()
        update_info.update(state="downloading", progress=0, rollback=True, **item)
        show_update_bar()
        threading.Thread(target=download_and_install, daemon=True).start()

    def show():
        if not d.winfo_exists():
            return
        if rollback_list.get("state") == "loading":
            d.after(200, show)
            return
        info.destroy()
        versions = rollback_list.get("versions") or []
        if rollback_list.get("state") == "error":
            tk.Label(body, text="Could not load the versions:\n" + rollback_list.get("error", ""),
                     bg=BG, fg=RED, font=("Segoe UI", 9), justify="left").pack(anchor="w")
        elif not versions:
            tk.Label(body, text=f"There is no older version to go back to yet.\n"
                                f"(Versions before {OLDEST_ROLLBACK} use an older data format.)",
                     bg=BG, fg=MUTED, font=("Segoe UI", 10), justify="left").pack(anchor="w")
        for item in versions[:6]:
            c, inner, hook_hover = card(body, height_px=58)
            c.pack(fill="x", pady=4)
            tk.Label(inner, text=f"Version {item['version']}", bg=CARD, fg=TEXT,
                     font=("Segoe UI", 11, "bold")).pack(side="left")
            if item["date"]:
                tk.Label(inner, text=item["date"], bg=CARD, fg=FAINT,
                         font=("Segoe UI", 9)).pack(side="left", padx=10)
            button(inner, "Install", ACCENT, lambda it=item: choose(it), width_px=84,
                   height_px=32).pack(side="right")
            hook_hover(inner)
        place()

    def place():
        d.update_idletasks()
        w = max(d.winfo_reqwidth(), int(380 * sk))
        x = root.winfo_rootx() + (root.winfo_width() - w) // 2
        y = root.winfo_rooty() + (root.winfo_height() - d.winfo_reqheight()) // 2
        d.geometry(f"{w}x{d.winfo_reqheight()}+{max(0, x)}+{max(0, y)}")

    place()
    dark_title_bar(d)
    d.bind("<Escape>", lambda e: d.destroy())
    d.after(200, show)


# ---------- Changelog window
changelog_window = [None]
github_changelog = {}


def fetch_changelog():
    """Background thread: release notes of all versions from GitHub."""
    import urllib.request
    try:
        req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases?per_page=30",
                                     headers={"User-Agent": "MultiRoblox"})
        with urllib.request.urlopen(req, timeout=10) as response:
            for release in json.loads(response.read().decode("utf-8")):
                content = re.sub(r"sha256[:\s]+[0-9a-fA-F]{64}", "", release.get("body") or "")
                lines = [l.strip(" -*•\t") for l in content.splitlines() if l.strip(" -*•\t")]
                version_str = str(release.get("tag_name", "")).lstrip("vV")
                if version_str and lines:
                    github_changelog[version_str] = lines
    except Exception:
        pass
    github_changelog["_done"] = True


def show_changelog():
    if changelog_window[0] and changelog_window[0].winfo_exists():
        changelog_window[0].lift()
        return
    sk = root.winfo_fpixels("1i") / 96
    o = changelog_window[0] = tk.Toplevel(root, bg=BG, padx=int(22 * sk), pady=int(18 * sk))
    o.title("What's new")
    o.transient(root)
    # centred over the app window (and kept on the screen)
    root.update_idletasks()
    # never bigger than the app window
    w = min(int(440 * sk), root.winfo_width() - int(24 * sk))
    h = min(int(560 * sk), root.winfo_height() - int(40 * sk))
    x = root.winfo_rootx() + (root.winfo_width() - w) // 2
    y = root.winfo_rooty() + (root.winfo_height() - h) // 2
    x = max(0, min(x, root.winfo_screenwidth() - w))
    y = max(0, min(y, root.winfo_screenheight() - h - int(40 * sk)))
    o.geometry(f"{w}x{h}+{x}+{y}")
    tk.Label(o, text="What's new", bg=BG, fg=TEXT,
             font=("Segoe UI", 16, "bold")).pack(anchor="w")
    tk.Label(o, text=f"You have version {VERSION}", bg=BG, fg=MUTED,
             font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 10))
    bottom_row = tk.Frame(o, bg=BG)
    bottom_row.pack(side="bottom", fill="x", pady=(12, 0))
    button(bottom_row, "Close", ACCENT, o.destroy, width_px=96, height_px=36).pack(side="right")
    area = tk.Canvas(o, bg=BG, highlightthickness=0)
    area.pack(fill="both", expand=True)
    content = tk.Frame(area, bg=BG)
    window_id = area.create_window(0, 0, window=content, anchor="nw")
    content.bind("<Configure>", lambda e: area.configure(scrollregion=area.bbox("all")))
    area.bind("<Configure>", lambda e: area.itemconfigure(window_id, width=e.width))
    o.bind("<MouseWheel>", lambda e: area.yview_scroll(-e.delta // 120, "units"))
    o.bind("<Escape>", lambda e: o.destroy())

    def build():
        for w in content.winfo_children():
            w.destroy()
        all_items = {k: list(v) for k, v in CHANGELOG.items()}
        for k, v in github_changelog.items():
            if k[0].isdigit():
                lines_list = all_items.setdefault(k, [])
                lines_list[:0] = [l for l in v if l not in lines_list]
        for version_str in sorted(all_items, key=version_tuple, reverse=True):
            c, p = panel(content, 380, padx=16, pady=12)
            c.pack(fill="x", pady=5)
            top_row = tk.Frame(p, bg=CARD)
            top_row.pack(fill="x", pady=(0, 6))
            tk.Label(top_row, text=f"Version {version_str}", bg=CARD, fg=TEXT,
                     font=("Segoe UI", 12, "bold")).pack(side="left")
            if version_str == VERSION:
                tk.Label(top_row, text=" CURRENT ", bg=GREEN, fg="white",
                         font=("Segoe UI", 7, "bold")).pack(side="left", padx=8)
            elif version_tuple(version_str) > version_tuple(VERSION):
                tk.Label(top_row, text=" NEW ", bg=ACCENT, fg="white",
                         font=("Segoe UI", 7, "bold")).pack(side="left", padx=8)
            for line in all_items[version_str]:
                row_frame = tk.Frame(p, bg=CARD)
                row_frame.pack(fill="x", pady=1)
                tk.Label(row_frame, text="•", bg=CARD, fg=VIOLET,
                         font=("Segoe UI", 10, "bold")).pack(side="left", anchor="n")
                tk.Label(row_frame, text=line, bg=CARD, fg=TEXT_2, font=("Segoe UI", 9),
                         justify="left", anchor="w", wraplength=int(310 * sk)).pack(
                    side="left", fill="x", padx=(6, 0))

    build()
    dark_title_bar(o)
    if REPO:
        github_changelog.pop("_done", None)
        threading.Thread(target=fetch_changelog, daemon=True).start()

        def wait_step():
            if not o.winfo_exists():
                return
            if github_changelog.get("_done"):
                build()
            else:
                o.after(300, wait_step)

        o.after(300, wait_step)


# ---------- Arrange game windows on the screen
LAYOUTS = (("grid", "Grid"), ("main", "Main + others"), ("side", "Side by side"),
          ("rows", "Rows"), ("cascade", "Cascade"))


def pids_with_windows(pids):
    """Process ids (from pids) that own a visible top-level window."""
    u32 = ctypes.windll.user32
    PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    result = set()

    def cb(hwnd, _):
        pid = wintypes.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pids and u32.IsWindowVisible(hwnd):
            result.add(pid.value)
        return True

    u32.EnumWindows(PROC(cb), 0)
    return result


def game_windows(pids=None, order_list=None):
    """Visible main windows of running Roblox games, in the given account order."""
    if pids is None:
        try:
            pids = {p for p, _ in list_games()}
        except Exception:
            return []
    u32 = ctypes.windll.user32
    PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    found = []
    positions = {k: i for i, k in enumerate(order_list or ordered_accounts())}  # account order

    def cb(hwnd, _):
        pid = wintypes.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if (pid.value in pids and u32.IsWindowVisible(hwnd) and not u32.GetWindow(hwnd, 4)
                and u32.GetWindowTextLengthW(hwnd) > 0):
            found.append((positions.get(in_game.get(pid.value), 999), pid.value, hwnd))
        return True

    u32.EnumWindows(PROC(cb), 0)
    return [h for _, _, h in sorted(found)]


def arrange_games(layout=None, order_list=None, remember_layout=True):
    layout = layout or settings["layout"]
    if remember_layout and layout != settings["layout"]:
        settings["layout"] = layout
        save_settings(settings)
    windows_list = game_windows(order_list=order_list)
    if not windows_list:
        status.set("No game windows to arrange.")
        return
    u32, dwm = ctypes.windll.user32, ctypes.windll.dwmapi
    u32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p
    u32.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
    previous = u32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))  # real pixels
    try:
        class MONITORINFO(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                        ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

        u32.MonitorFromWindow.restype = wintypes.HANDLE
        u32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
        info = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO))
        u32.GetMonitorInfoW(wintypes.HANDLE(u32.MonitorFromWindow(windows_list[0], 1)),
                            ctypes.byref(info))
        x0, y0 = info.rcWork.left, info.rcWork.top
        W, H = info.rcWork.right - x0, info.rcWork.bottom - y0
        n = len(windows_list)
        if layout == "side":
            order, rows = n, 1
        elif layout == "rows":
            order, rows = 1, n
        else:  # grid: pairs of windows (more columns only for 7+ games)
            order = 2 if n <= 6 else math.ceil(math.sqrt(n))
            order = min(order, n)
            rows = math.ceil(n / order)
        for i, hwnd in enumerate(windows_list):
            u32.ShowWindow(hwnd, 9)  # SW_RESTORE
            if layout == "main" and n > 1:
                # first account (your order) big on the left, the others on the right
                wm = W * 3 // 5
                if i == 0:
                    x, y, w, h = x0, y0, wm, H
                else:
                    rest = n - 1
                    cols = 1 if rest <= 3 else 2
                    rows_r = math.ceil(rest / cols)
                    j = i - 1
                    k, w_ = j % cols, j // cols
                    w = (W - wm) // cols
                    h = H * (w_ + 1) // rows_r - H * w_ // rows_r
                    x, y = x0 + wm + k * w, y0 + H * w_ // rows_r
            elif layout == "cascade":
                step = 40
                w, h = int(W * 0.6), int(H * 0.6)
                x, y = x0 + (i * step) % max(1, W - w), y0 + (i * step) % max(1, H - h)
            else:
                k, w_ = i % order, i // order
                w, h = W // order, H * (w_ + 1) // rows - H * w_ // rows
                in_row = min(order, n - w_ * order)  # last row may be shorter: centre it
                x = x0 + (W - in_row * w) // 2 + k * w
                y = y0 + H * w_ // rows
            # Windows 10/11 add invisible borders around windows: compensate for them
            window_rect, box = wintypes.RECT(), wintypes.RECT()
            u32.GetWindowRect(hwnd, ctypes.byref(window_rect))
            if dwm.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(box), ctypes.sizeof(box)) == 0:
                l, t = box.left - window_rect.left, box.top - window_rect.top
                pad_r, d = window_rect.right - box.right, window_rect.bottom - box.bottom
                x, y, w, h = x - l, y - t, w + l + pad_r, h + t + d
            u32.SetWindowPos(hwnd, 0, x, y, w, h, 0x0004 | 0x0040)  # NOZORDER | SHOWWINDOW
    finally:
        u32.SetThreadDpiAwarenessContext(ctypes.c_void_p(previous))
    status.set(f"Arranged {len(windows_list)} game window" + ("s." if len(windows_list) != 1 else "."))


open_menu = [None]
LAYOUT_ICONS = {"grid": "▦", "main": "◧", "side": "▥", "rows": "▤", "cascade": "❐"}


def layout_menu(_e=None):
    """Dark popup above the Arrange button."""
    if open_menu[0] and open_menu[0].winfo_exists():
        open_menu[0].destroy()
        return
    sk = root.winfo_fpixels("1i") / 96
    p = open_menu[0] = tk.Toplevel(root, bg=BORDER)
    p.overrideredirect(True)
    inner = tk.Frame(p, bg=CARD, padx=int(6 * sk), pady=int(6 * sk))
    inner.pack(padx=1, pady=1)
    tk.Label(inner, text="ARRANGE GAMES", bg=CARD, fg=MUTED,
             font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=int(10 * sk), pady=(2, 4))

    def choose(key_name):
        p.destroy()
        arrange_games(key_name)

    for key_name, name in LAYOUTS:
        selected = key_name == settings["layout"]
        row_frame = tk.Frame(inner, bg=CARD, cursor="hand2")
        row_frame.pack(fill="x")
        icon = tk.Label(row_frame, text=LAYOUT_ICONS[key_name], bg=CARD,
                         fg=ACCENT if selected else MUTED, font=("Segoe UI", 13), width=2)
        icon.pack(side="left", padx=(int(6 * sk), 4), pady=int(4 * sk))
        txt = tk.Label(row_frame, text=name, bg=CARD, fg=TEXT, anchor="w",
                         font=("Segoe UI", 10, "bold" if selected else "normal"), width=14)
        txt.pack(side="left")
        mark = tk.Label(row_frame, text="✓" if selected else "", bg=CARD, fg=ACCENT,
                        font=("Segoe UI", 10, "bold"), width=2)
        mark.pack(side="right", padx=(0, int(6 * sk)))
        parts = (row_frame, icon, txt, mark)
        for w in parts:
            w.bind("<Enter>", lambda e, c=parts: [x.configure(bg=BORDER) for x in c])
            w.bind("<Leave>", lambda e, c=parts: [x.configure(bg=CARD) for x in c])
            w.bind("<Button-1>", lambda e, k=key_name: choose(k))

    p.update_idletasks()
    x = arrange_btn.winfo_rootx()
    y = arrange_btn.winfo_rooty() - p.winfo_reqheight() - int(6 * sk)
    p.geometry(f"+{max(0, x)}+{max(0, y)}")
    try:  # Windows 11: rounded corners
        hwnd = ctypes.windll.user32.GetParent(p.winfo_id())
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(ctypes.c_int(2)), 4)
    except Exception:
        pass
    p.bind("<Escape>", lambda e: p.destroy())
    p.bind("<FocusOut>", lambda e: p.after(100, lambda: p.winfo_exists() and p.destroy()))
    p.focus_force()


# ---------- Auto clicker (optional, off by default; use at your own risk)
clicker = {"on": False, "count": 0, "paused": False}
clicker_wake = threading.Event()
PRESETS = (("Slow", 1000), ("Medium", 100), ("Fast", 16), ("Max", 1))


class _MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.c_size_t)]


class _INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("mi", _MOUSEINPUT)]


def toggle_clicker(turn_on=None):
    if not settings["clicker_enabled"]:
        turn_on = False
    clicker["on"] = (not clicker["on"]) if turn_on is None else turn_on
    if clicker["on"]:
        clicker.update(count=0, paused=False)
    clicker_wake.set()


def per_second(ms):
    return f"≈ {1000 / max(1, ms):.0f} clicks/s" if ms < 1000 else f"1 click every {ms / 1000:g} s"


def _roblox_under_cursor():
    """True if the mouse is over a Roblox game window."""
    u32 = ctypes.windll.user32
    u32.WindowFromPoint.argtypes = [wintypes.POINT]
    u32.WindowFromPoint.restype = wintypes.HWND
    pt = wintypes.POINT()
    u32.GetCursorPos(ctypes.byref(pt))
    hwnd = u32.WindowFromPoint(pt)
    pid = wintypes.DWORD()
    u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value in {p for p, _ in games["list"]}


def clicker_thread():
    """Clicks where the mouse is, but only while it is over a Roblox game."""
    u32, winmm = ctypes.windll.user32, ctypes.windll.winmm
    click_input = (_INPUT * 2)(_INPUT(type=0, mi=_MOUSEINPUT(dwFlags=0x0002)),   # left down
                                 _INPUT(type=0, mi=_MOUSEINPUT(dwFlags=0x0004)))   # left up
    precise = False
    while True:
        if not clicker["on"]:
            if precise:
                winmm.timeEndPeriod(1)
                precise = False
            clicker_wake.wait(0.5)
            clicker_wake.clear()
            continue
        if not precise:
            winmm.timeBeginPeriod(1)  # precise timing for fast clicking
            precise = True
        try:
            if not settings.get("clicker_only_roblox", True) or _roblox_under_cursor():
                u32.SendInput(2, click_input, ctypes.sizeof(_INPUT))
                clicker["count"] += 1
                clicker["paused"] = False
            else:
                clicker["paused"] = True
        except Exception as err:
            clicker["error"] = str(err)
        delay = max(1, int(settings.get("clicker_ms") or 100)) / 1000
        if delay >= 0.1:
            clicker_wake.wait(delay)  # can be stopped at once
            clicker_wake.clear()
        else:
            time.sleep(delay)


def hotkey_thread():
    """F6 toggles the clicker; the key is taken only while the clicker is turned on."""
    u32 = ctypes.windll.user32
    msg = wintypes.MSG()
    registered = False
    while True:
        wanted = bool(settings["clicker_enabled"])
        if wanted and not registered:
            registered = bool(u32.RegisterHotKey(None, 1, 0x4000, 0x75))  # NOREPEAT, F6
            clicker["no_hotkey"] = not registered
        elif not wanted and registered:
            u32.UnregisterHotKey(None, 1)
            registered = False
        while u32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):  # PM_REMOVE
            if msg.message == 0x0312:  # WM_HOTKEY
                toggle_clicker()
        time.sleep(0.05)


def clicker_text():
    if clicker["on"]:
        if clicker.get("error"):
            return "Error: " + clicker["error"][:40]
        if clicker["paused"]:
            return "Paused: move the mouse over a Roblox game"
        return f"Clicking  ·  {clicker['count']:,} clicks".replace(",", " ")
    ms = int(settings.get("clicker_ms") or 100)
    hotkey_text = "" if clicker.get("no_hotkey") else "  ·  F6"
    return f"Every {ms} ms  ({per_second(ms)}){hotkey_text}"


clicker_view = {}


def clicker_card(sk):
    section_header("AUTO CLICKER", "Speed", clicker_settings, first=True, glyph="➤", colour=VIOLET)
    c, inner, hook_hover = card(account_list, height_px=68)
    c.pack(fill="x", pady=5)
    d = int(40 * sk)
    icon = tk.Canvas(inner, width=d, height=d, bg=CARD, highlightthickness=0)
    icon_bg = rounded_rect(icon, 1, 1, d - 1, d - 1, int(d * 0.34), fill=mix(CARD, VIOLET, 0.22),
                           outline="")
    icon_glyph = icon.create_text(d // 2, d // 2, text="➤", fill=VIOLET,
                                  font=("Segoe UI Symbol", 15))
    icon.pack(side="left")
    slot = tk.Frame(inner, bg=CARD)
    slot.pack(side="right")
    txt = tk.Frame(inner, bg=CARD)
    txt.pack(side="left", padx=12)
    title_text = tk.Label(txt, text="Auto clicker", bg=CARD, fg=TEXT,
                     font=("Segoe UI", 12, "bold"))
    title_text.pack(anchor="w")
    subtitle = tk.Label(txt, text=clicker_text(), bg=CARD, fg=MUTED, font=("Segoe UI", 9))
    subtitle.pack(anchor="w")
    clicker_view.clear()
    clicker_view.update(c=c, icon=icon, bg=icon_bg, glyph=icon_glyph, slot=slot,
                        subtitle=subtitle, title=title_text, state=None)
    hook_hover(inner)
    show_clicker()


def show_clicker():
    v = clicker_view
    try:
        if not v or not v["c"].winfo_exists():
            return
        on = clicker["on"]
        if v["state"] != on:
            v["state"] = on
            for w in v["slot"].winfo_children():
                w.destroy()
            button(v["slot"], "■  Stop" if on else "▶  Start", RED if on else GREEN,
                     toggle_clicker, width_px=96, height_px=34).pack()
            v["icon"].itemconfigure(v["bg"], fill=mix(CARD, GREEN if on else VIOLET, 0.22))
            v["icon"].itemconfigure(v["glyph"], fill=GREEN if on else VIOLET)
            v["c"].set_outline(mix(BORDER, GREEN, 0.5) if on else BORDER)
            v["title"].configure(text="Auto clicker  ·  ON" if on else "Auto clicker")
        v["subtitle"].configure(text=clicker_text())
    except tk.TclError:
        pass


def clicker_loop():
    show_clicker()
    root.after(250, clicker_loop)


def clicker_settings():
    sk = root.winfo_fpixels("1i") / 96
    d = tk.Toplevel(root, bg=BG, padx=int(24 * sk), pady=int(20 * sk))
    d.title("Auto clicker speed")
    d.resizable(False, False)
    d.transient(root)
    tk.Label(d, text="Auto clicker speed", bg=BG, fg=TEXT,
             font=("Segoe UI", 15, "bold")).pack(anchor="w")
    tk.Label(d, text="Clicks where your mouse is, only while it is over a Roblox game.",
             bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 12))
    tk.Label(d, text="CLICK EVERY (MILLISECONDS)", bg=BG, fg=MUTED,
             font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 4))
    f_ms = Field(d, "100", width=30)
    f_ms._focus_in()
    f_ms.insert(0, str(settings.get("clicker_ms") or 100))
    f_ms.pack(fill="x", ipady=6)
    preview = tk.Label(d, bg=BG, fg=ACCENT, font=("Segoe UI", 10, "bold"))
    preview.pack(anchor="w", pady=(6, 0))

    def refresh_preview(_e=None):
        ms = f_ms.get().strip()
        preview.configure(text=per_second(int(ms)) if ms.isdigit() and int(ms) > 0 else "")

    f_ms.bind("<KeyRelease>", refresh_preview)
    refresh_preview()
    row_frame = tk.Frame(d, bg=BG)
    row_frame.pack(fill="x", pady=(10, 0))
    for name, ms in PRESETS:
        button(row_frame, name, BORDER,
                 lambda m=ms: (tk.Entry.delete(f_ms, 0, "end"), f_ms.insert(0, str(m)),
                               refresh_preview()), width_px=94, height_px=32).pack(side="left", padx=(0, 6))
    tk.Label(d, text="Roblox runs at about 60 frames per second, so anything faster than "
             "about 16 ms mostly merges into one click and looks more like a bot.",
             bg=BG, fg=MUTED, font=("Segoe UI", 9), justify="left",
             wraplength=int(400 * sk)).pack(anchor="w", pady=(10, 0))
    only_roblox = {"v": settings.get("clicker_only_roblox", True)}
    only_row = tk.Frame(d, bg=BG)
    only_row.pack(fill="x", pady=(12, 0))
    toggle_switch(only_row, only_roblox["v"], lambda v: only_roblox.update(v=v)).pack(side="right")
    tk.Label(only_row, text="Only click over Roblox games", bg=BG, fg=TEXT,
             font=("Segoe UI", 10, "bold")).pack(anchor="w")
    tk.Label(only_row, text="Turn off to click anywhere your mouse is, like a normal auto clicker.",
             bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")
    tk.Label(d, text="F6 starts and stops it, also inside the game." if not
             clicker.get("no_hotkey") else "F6 is used by another program: use the Start button.",
             bg=BG, fg=TEXT, font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 0))
    err = tk.Label(d, text="", bg=BG, fg=RED, font=("Segoe UI", 9))
    err.pack(anchor="w", pady=(6, 0))

    def save(_e=None):
        ms = f_ms.get().strip()
        if not ms.isdigit() or not 1 <= int(ms) <= 3_600_000:
            err.configure(text="Enter a number of milliseconds (1 or more).")
            return
        settings["clicker_ms"] = int(ms)
        settings["clicker_only_roblox"] = only_roblox["v"]
        save_settings(settings)
        clicker_wake.set()
        d.destroy()
        show_clicker()

    button_row = tk.Frame(d, bg=BG)
    button_row.pack(fill="x", pady=(10, 0))
    button(button_row, "Save", ACCENT, save, width_px=100, height_px=38).pack(side="right")
    button(button_row, "Cancel", BORDER, d.destroy, width_px=90, height_px=38).pack(side="right", padx=8)
    d.bind("<Escape>", lambda e: d.destroy())
    d.bind("<Return>", save)
    d.update_idletasks()
    x = root.winfo_rootx() + (root.winfo_width() - d.winfo_reqwidth()) // 2
    y = root.winfo_rooty() + (root.winfo_height() - d.winfo_reqheight()) // 2
    d.geometry(f"+{max(0, x)}+{max(0, y)}")
    dark_title_bar(d)


def restart_app():
    """Starts a new copy in 2 s and closes this one (games keep running)."""
    if EXE:
        target_index = f'"{sys.executable}"'
    else:
        pyw = Path(sys.executable).with_name("pythonw.exe")
        target_index = f'"{pyw if pyw.exists() else sys.executable}" "{Path(__file__).resolve()}"'
    try:
        subprocess.Popen(f'cmd /c "ping -n 3 127.0.0.1 >nul & start "" {target_index}"',
                         creationflags=subprocess.CREATE_NO_WINDOW,
                         env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"))
    except OSError as err:
        messagebox.showerror("Multi Roblox", f"Could not restart:\n{err}")
        return
    quit_app()


# ---------- Closing the app (optionally with all Roblox games)
def close_app():
    try:
        running_games = list_games()
    except Exception:
        running_games = []
    mode = settings.get("on_close", "ask")
    if not running_games or mode == "keep":
        quit_app()
    elif mode == "close":
        close_games_and_quit(running_games)
    else:
        ask_about_games(running_games)


def quit_app():
    save_stats()
    toggle_clicker(False)
    for process in list(processes.values()):  # account windows
        try:
            if process.poll() is None and hasattr(process, "terminate"):
                process.terminate()
        except Exception:
            pass
    root.destroy()


def ask_about_games(running_games):
    """Dark dialog: close the games too?"""
    sk = root.winfo_fpixels("1i") / 96
    n = len(running_games)
    d = tk.Toplevel(root, bg=BG, padx=int(26 * sk), pady=int(22 * sk))
    d.title("Close Multi Roblox")
    d.resizable(False, False)
    d.transient(root)
    top_row = tk.Frame(d, bg=BG)
    top_row.pack(fill="x")
    icon_size = int(44 * sk)
    icon_canvas = tk.Canvas(top_row, width=icon_size, height=icon_size, bg=BG, highlightthickness=0)
    rounded_rect(icon_canvas, 1, 1, icon_size - 1, icon_size - 1, int(icon_size * 0.42), fill=mix(BG, RED, 0.22), outline="")
    icon_canvas.create_text(icon_size // 2, icon_size // 2, text="⏻", fill=RED, font=("Segoe UI", 17, "bold"))
    icon_canvas.pack(side="left", anchor="n")
    texts = tk.Frame(top_row, bg=BG)
    texts.pack(side="left", padx=(14, 0))
    tk.Label(texts, text="Close the games too?", bg=BG, fg=TEXT,
             font=("Segoe UI", 15, "bold")).pack(anchor="w")
    tk.Label(texts, text=f"{n} Roblox game{'s are' if n != 1 else ' is'} still running.",
             bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 0))
    remember = {"v": False}
    row_frame = tk.Frame(d, bg=BG)
    row_frame.pack(fill="x", pady=(18, 0))
    toggle_switch(row_frame, False, lambda v: remember.update(v=v)).pack(side="left")
    tk.Label(row_frame, text="Remember my choice", bg=BG, fg=MUTED,
             font=("Segoe UI", 9)).pack(side="left", padx=8)

    def pick(close_games):
        if remember["v"]:
            settings["on_close"] = "close" if close_games else "keep"
            save_settings(settings)
        d.destroy()
        close_games_and_quit(running_games) if close_games else quit_app()

    buttons = tk.Frame(d, bg=BG)
    buttons.pack(fill="x", pady=(18, 0))
    button(buttons, "Close games", RED, lambda: pick(True), width_px=124, height_px=38).pack(
        side="right")
    button(buttons, "Keep games", ACCENT, lambda: pick(False), width_px=118, height_px=38).pack(
        side="right", padx=8)
    button(buttons, "Cancel", BORDER, d.destroy, width_px=86, height_px=38).pack(side="right")
    d.bind("<Escape>", lambda e: d.destroy())
    d.update_idletasks()
    x = root.winfo_rootx() + (root.winfo_width() - d.winfo_reqwidth()) // 2
    y = root.winfo_rooty() + (root.winfo_height() - d.winfo_reqheight()) // 2
    d.geometry(f"+{max(0, x)}+{max(0, y)}")
    dark_title_bar(d)
    d.grab_set()
    d.focus_set()


def close_games_and_quit(running_games):
    """Closes the games normally, then by force; quits only when they are really gone."""
    pids = {p for p, _ in running_games}
    n = len(pids)
    toggle_clicker(False)
    start_overlay(title_text="Closing games...",
                   subtitle_text=f"{n} Roblox game{'s' if n != 1 else ''}", seconds_total=8)
    try:
        u32 = ctypes.windll.user32
        for hwnd in game_windows(pids):  # ask each game to close normally first
            u32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
    except Exception:
        pass
    errors = []

    def force_close():
        for pid in pids:
            try:
                result = subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)],
                                       capture_output=True, text=True, errors="ignore",
                                       timeout=5, creationflags=subprocess.CREATE_NO_WINDOW)
            except subprocess.TimeoutExpired:
                errors.append(f"Closing process {pid} took too long.")
                continue
            if result.returncode not in (0, 128):  # 128 = already gone
                errors.append((result.stderr or result.stdout).strip())
        root.after(1000, check)

    def check():
        try:
            remaining = [p for p, _ in list_games() if p in pids]
        except Exception:
            remaining = []
        if not remaining:
            quit_app()
            return
        try:
            with open(DATA_DIR / "lag.log", "a", encoding="utf-8") as file_path:
                file_path.write(f"\n=== Close games failed {time.strftime('%H:%M:%S')}: "
                           f"{remaining} {errors}\n")
        except OSError:
            pass
        if overlay:
            overlay.destroy()
        messagebox.showerror("Multi Roblox",
                             f"{len(remaining)} game(s) could not be closed.\n\n"
                             + ("\n".join(errors)[:400] or "Windows did not allow it.")
                             + "\n\nClose them yourself, then close Multi Roblox again.")

    root.after(2000, force_close)


def refresh_info():
    running = games["list"]
    txt = "Multi-instance active"
    if running:
        txt = (f"{len(running)} game{'s' if len(running) != 1 else ''} running"
                 f"  ·  {sum(b for _, b in running) / 2 ** 30:.1f} GB RAM")
    banner.itemconfigure(info_id, text=txt)
    banner.itemconfigure(info_dot, fill=GREEN if running else MUTED)
    root.after(2000, refresh_info)


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def start_command():
    if EXE:
        return f'"{sys.executable}"'
    pyw = Path(sys.executable).with_name("pythonw.exe")
    return f'"{pyw if pyw.exists() else sys.executable}" "{Path(__file__).resolve()}"'


def autostart_enabled():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, "MultiRoblox")
            return True
    except OSError:
        return False


def set_autostart(enable):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if enable:
                winreg.SetValueEx(k, "MultiRoblox", 0, winreg.REG_SZ, start_command())
            else:
                try:
                    winreg.DeleteValue(k, "MultiRoblox")
                except FileNotFoundError:
                    pass
        return True
    except OSError as err:
        messagebox.showerror("Multi Roblox", f"Could not change autostart:\n{err}")
        return False


def toggle_switch(parent, enabled, on_change):
    """iOS-style toggle switch."""
    sk = parent.winfo_fpixels("1i") / 96
    w, h = int(44 * sk), int(24 * sk)
    c = tk.Canvas(parent, width=w, height=h, bg=parent["bg"], highlightthickness=0,
                  cursor="hand2")
    state_name = {"on": bool(enabled)}

    def draw():
        c.delete("all")
        rounded_rect(c, 1, 1, w - 1, h - 1, h // 2 - 1,
                    fill=ACCENT if state_name["on"] else BORDER, outline="")
        m = 3
        x = w - h + m if state_name["on"] else m
        c.create_oval(x, m, x + h - 2 * m, h - m, fill="white", outline="")

    def clicker(_e=None):
        new_title = not state_name["on"]
        if on_change(new_title) is not False:
            state_name["on"] = new_title
            draw()

    c.bind("<Button-1>", clicker)
    c.is_toggle_switch = True
    draw()
    return c


def open_settings():
    global settings_window
    if settings_window and settings_window.winfo_exists():
        settings_window.lift()
        return
    sk = root.winfo_fpixels("1i") / 96
    top = settings_window = tk.Toplevel(root, bg=BG, padx=int(24 * sk), pady=int(20 * sk))
    top.title("Settings")
    top.resizable(False, False)
    top.transient(root)
    # the Done row stays at the bottom; everything else scrolls if the screen is small
    bottom_row = tk.Frame(top, bg=BG)
    bottom_row.pack(side="bottom", fill="x", pady=(14, 0))
    scroll_canvas = tk.Canvas(top, bg=BG, highlightthickness=0)
    scroll_canvas.pack(side="left", fill="both", expand=True)
    o = tk.Frame(scroll_canvas, bg=BG)
    scroll_canvas.create_window(0, 0, window=o, anchor="nw")
    top.bind("<MouseWheel>", lambda e: scroll_canvas.yview_scroll(-e.delta // 120, "units"))
    head = tk.Frame(o, bg=BG)
    head.pack(fill="x", pady=(0, 8))
    hs = int(44 * sk)
    head_icon = tk.Canvas(head, width=hs, height=hs, bg=BG, highlightthickness=0)
    rounded_rect(head_icon, 0, 0, hs, hs, int(14 * sk), fill=ACCENT, outline="")
    head_icon.create_text(hs // 2, hs // 2, text="⚙", fill="white", font=("Segoe UI Symbol", 18))
    head_icon.pack(side="left")
    head_text = tk.Frame(head, bg=BG)
    head_text.pack(side="left", padx=12)
    tk.Label(head_text, text="Settings", bg=BG, fg=TEXT,
             font=("Segoe UI", 17, "bold")).pack(anchor="w")
    tk.Label(head_text, text=f"Multi Roblox v{VERSION}  ·  make it work your way", bg=BG,
             fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")

    def tile(parent, glyph, colour):
        """Small rounded coloured icon tile."""
        ts = int(32 * sk)
        c = tk.Canvas(parent, width=ts, height=ts, bg=CARD, highlightthickness=0)
        rounded_rect(c, 0, 0, ts, ts, int(10 * sk), fill=mix(CARD, colour, 0.22), outline="")
        c.create_text(ts // 2, ts // 2, text=glyph, fill=colour, font=("Segoe UI Symbol", 12))
        return c

    def section(title_text, glyph="•", colour=None):
        h = tk.Frame(o, bg=BG)
        h.pack(anchor="w", pady=(14, 6))
        tk.Label(h, text=glyph, bg=BG, fg=colour or ACCENT,
                 font=("Segoe UI Symbol", 10, "bold")).pack(side="left")
        tk.Label(h, text=title_text, bg=BG, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(side="left", padx=(6, 0))
        c, box = panel(o, 420, padx=18, pady=6)
        c.pack(fill="x")
        return box

    def separator(box):
        if box.winfo_children():
            tk.Frame(box, bg=BORDER, height=1).pack(fill="x", padx=(int(44 * sk), 0))

    def icon_row(box, glyph, colour, title_text, description, wrap=260):
        """A row with an icon tile and two lines of text; returns the row frame."""
        separator(box)
        row_frame = tk.Frame(box, bg=CARD)
        row_frame.pack(fill="x", pady=int(9 * sk))
        tile(row_frame, glyph, colour).pack(side="left", anchor="n", padx=(0, 12))
        texts = tk.Frame(row_frame, bg=CARD)
        texts.pack(side="left", fill="x", expand=True)
        tk.Label(texts, text=title_text, bg=CARD, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        if description:
            tk.Label(texts, text=description, bg=CARD, fg=MUTED, font=("Segoe UI", 9),
                     justify="left", wraplength=int(wrap * sk)).pack(anchor="w")
        return row_frame, texts

    def row(box, title_text, description, value_int, on_change, glyph="•", colour=None):
        separator(box)
        row_frame = tk.Frame(box, bg=CARD)
        row_frame.pack(fill="x", pady=int(9 * sk))
        toggle_switch(row_frame, value_int, on_change).pack(side="right", padx=(16, 0))
        tile(row_frame, glyph, colour or ACCENT).pack(side="left", anchor="n", padx=(0, 12))
        texts = tk.Frame(row_frame, bg=CARD)
        texts.pack(side="left", fill="x", expand=True)
        tk.Label(texts, text=title_text, bg=CARD, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.Label(texts, text=description, bg=CARD, fg=MUTED, font=("Segoe UI", 9),
                 justify="left", wraplength=int(240 * sk)).pack(anchor="w")

    def setter(key_name):
        def f(v):
            settings[key_name] = v
            save_settings(settings)
        return f

    # Profile
    profile = section("PROFILE", "☺", ACCENT)
    _, name_texts = icon_row(profile, "✎", ACCENT, "Your name",
                             "Shown on the welcome screen. Empty = your Windows name.")
    name_field = Field(name_texts, user_name(windows=True))
    name_field.configure(bg=BG)
    if settings["name"]:
        name_field._focus_in()
        name_field.insert(0, settings["name"])
    name_field.pack(fill="x", ipady=6, pady=(6, 0))

    # General
    general = section("GENERAL", "⚙", ACCENT)
    row(general, "Start with Windows", "Open Multi Roblox automatically after you sign in.",
           autostart_enabled(), set_autostart, "⏻", GREEN)
    row(general, "Welcome screen", "Show the welcome animation when the app starts.",
           settings["welcome"], setter("welcome"), "✦", VIOLET)
    _, close_row = icon_row(general, "✕", RED, "When you close Multi Roblox",
                            "What happens to running Roblox games.")
    choices = tk.Frame(close_row, bg=CARD)
    choices.pack(anchor="w", pady=(6, 0))

    def draw_choices():
        for w in choices.winfo_children():
            w.destroy()
        for key_name, name in (("ask", "Ask"), ("close", "Close games"), ("keep", "Keep games")):
            selected = settings.get("on_close", "ask") == key_name
            button(choices, name, ACCENT if selected else BORDER,
                     lambda k=key_name: (settings.update(on_close=k),
                                      save_settings(settings), draw_choices()),
                     width_px=100, height_px=30).pack(side="left", padx=(0, 6))

    draw_choices()
    row(general, "Account names on game windows",
           "Game windows are titled like Roblox - Main, also on the taskbar.",
           settings.get("window_names", True), setter("window_names"), "Aa", ACCENT)
    row(general, "Close account window after launch",
           "Frees memory once the game has started.",
           settings["close_account_window"], setter("close_account_window"), "▣", MUTED)

    # Performance
    performance = section("PERFORMANCE", "⚡", GREEN)
    row(performance, "Low priority for games",
           "Windows gives games less CPU priority, so your PC stays smooth. "
           "Best for AFK; games may run a bit slower.",
           settings["low_priority"], setter("low_priority"), "⇣", GREEN)
    row(performance, "Free RAM every 5 minutes",
           "Asks Windows to release unused game memory. Can cause short stutters, "
           "and Roblox may ignore it.",
           settings["free_ram"], setter("free_ram"), "♻", GREEN)

    def set_clicker_enabled(v):
        settings["clicker_enabled"] = v
        save_settings(settings)
        if not v:
            toggle_clicker(False)
        refresh()

    row(performance, "Use auto clicker",
           "Shows the auto clicker and turns on F6. Use at your own risk: Roblox and "
           "many games do not allow auto clickers.",
           settings["clicker_enabled"], set_clicker_enabled, "➤", VIOLET)
    row(performance, "Arrange games after Play all",
           "Lays out the game windows once a group has launched.",
           settings["arrange_after_group"], setter("arrange_after_group"), "▦", ACCENT)

    # Appearance
    appearance = section("APPEARANCE", "◐", VIOLET)
    icon_row(appearance, "◐", VIOLET, "Theme",
             "Multi Roblox restarts to apply it. Games keep running.")
    swatches = tk.Frame(appearance, bg=CARD)
    swatches.pack(anchor="w", pady=(8, 10))

    def choose_theme(key_name):
        if key_name == settings.get("theme", "aurora"):
            return
        settings["theme"] = key_name
        save_settings(settings)
        if messagebox.askyesno("Multi Roblox", f"Restart now to use the "
                               f"{THEMES[key_name]['NAME']} theme?", parent=top):
            restart_app()
        else:
            draw_swatches()

    def draw_swatches():
        for w in swatches.winfo_children():
            w.destroy()
        sw, sh = int(68 * sk), int(52 * sk)
        for key_name, t in THEMES.items():
            selected = key_name == settings.get("theme", "aurora")
            item = tk.Frame(swatches, bg=CARD, cursor="hand2")
            item.pack(side="left", padx=(0, int(6 * sk)))
            c = tk.Canvas(item, width=sw, height=sh, bg=CARD, highlightthickness=0,
                          cursor="hand2")
            c.pack()
            rounded_rect(c, 1, 1, sw - 1, sh - 1, int(12 * sk), fill=t["BG"],
                        outline=t["ACCENT"] if selected else BORDER, width=2 if selected else 1)
            strip = int(16 * sk)  # header gradient strip
            for i in range(int(8 * sk), sw - int(8 * sk), 2):
                u = (i - 8 * sk) / max(1, sw - 16 * sk)
                c.create_line(i, int(8 * sk), i, int(8 * sk) + strip,
                              fill=mix(t["GRAD_A"], t["GRAD_B"], u), width=2)
            rounded_rect(c, int(8 * sk), int(28 * sk), sw - int(8 * sk), int(44 * sk),
                        int(5 * sk), fill=t["CARD"], outline="")
            c.create_oval(int(12 * sk), int(31 * sk), int(22 * sk), int(41 * sk),
                          fill=t["GREEN"], outline="")
            c.create_oval(int(26 * sk), int(31 * sk), int(36 * sk), int(41 * sk),
                          fill=t["ACCENT"], outline="")
            tk.Label(item, text=t["NAME"], bg=CARD, fg=TEXT if selected else MUTED,
                     font=("Segoe UI", 8, "bold" if selected else "normal"),
                     cursor="hand2").pack(pady=(3, 0))
            for w in (item, c, *item.winfo_children()):
                w.bind("<Button-1>", lambda e, k=key_name: choose_theme(k))

    draw_swatches()

    # Updates
    updates = section("UPDATES", "⟳", ACCENT)
    row(updates, "Check for updates automatically",
           "When a new version is out you will see an Update button. "
           "Nothing installs without your click.",
           settings["auto_update"], setter("auto_update"), "⟳", ACCENT)
    _, version_texts = icon_row(updates, "★", VIOLET, f"Version {VERSION}",
                                "Check for a new version or see what changed." if REPO
                                else "Updates are not set up yet.")
    update_row = tk.Frame(version_texts, bg=CARD)
    update_row.pack(anchor="w", pady=(6, 0))
    button(update_row, "Check now", BORDER,
             lambda: threading.Thread(target=check_updates, args=(True,),
                                      daemon=True).start(),
             width_px=110, height_px=32).pack(side="left")
    button(update_row, "What's new", BORDER, show_changelog, width_px=110, height_px=32).pack(
        side="left", padx=8)
    rollback_row, _ = icon_row(updates, "⟲", MUTED, "Previous version",
                               "Go back if a new version has a problem.", wrap=170)
    button(rollback_row, "Go back", BORDER, lambda: open_rollback(settings_window),
           width_px=110, height_px=32).pack(side="right", anchor="center")

    # Data
    data = section("DATA", "▤", MUTED)
    data_row, _ = icon_row(data, "▤", MUTED, "Data folder",
                           "Saved accounts and logins. Never share this folder.", wrap=170)
    button(data_row, "Open folder", BORDER, lambda: os.startfile(DATA_DIR), width_px=110,
             height_px=32).pack(side="right", anchor="center")

    def close(_e=None):
        settings["name"] = name_field.get().strip()[:40]
        save_settings(settings)
        top.destroy()

    tk.Label(bottom_row, text="✓  Changes are saved automatically.", bg=BG, fg=FAINT,
             font=("Segoe UI", 9)).pack(side="left")
    button(bottom_row, "Done", ACCENT, close, width_px=96, height_px=36).pack(side="right")
    top.protocol("WM_DELETE_WINDOW", close)
    top.bind("<Escape>", close)
    top.bind("<Return>", close)
    o.update_idletasks()
    # never taller than the app window (the rest scrolls)
    max_value = min(root.winfo_screenheight() - int(140 * sk),
                    root.winfo_height() - int(40 * sk)) - bottom_row.winfo_reqheight() - int(100 * sk)
    scroll_canvas.configure(width=o.winfo_reqwidth(), height=min(o.winfo_reqheight(), max_value),
                         scrollregion=(0, 0, o.winfo_reqwidth(), o.winfo_reqheight()))
    o.bind("<Configure>", lambda e: scroll_canvas.configure(
        scrollregion=(0, 0, e.width, e.height)))
    top.update_idletasks()
    x = root.winfo_rootx() + (root.winfo_width() - top.winfo_reqwidth()) // 2
    y = root.winfo_rooty() + (root.winfo_height() - top.winfo_reqheight()) // 2
    y = max(0, min(y, root.winfo_screenheight() - top.winfo_reqheight() - int(60 * sk)))
    top.geometry(f"+{max(0, x)}+{y}")
    dark_title_bar(top)
    top.focus_set()


settings_window = None

if len(sys.argv) == 4 and sys.argv[1] == "--account":
    account_window(sys.argv[2], sys.argv[3])
    sys.exit()

processes = {}
overlay = None
root = tk.Tk()
root.title("Multi Roblox")
try:  # app icon (inside the exe, or next to the script)
    root.iconbitmap(default=sys.executable if EXE
                    else str(Path(__file__).resolve().with_name("MultiRoblox.ico")))
except tk.TclError:
    pass
root.configure(bg=BG)


def dark_title_bar(w):
    """Dark title bar on Windows 10/11."""
    try:
        w.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(w.winfo_id())
        value_int = ctypes.c_int(1)
        for attr in (20, 19):
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(value_int), 4)
        # Windows 11: rounded window corners
        rounded = ctypes.c_int(2)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(rounded), 4)
    except Exception:
        pass


def gradient(c, w, h, start_pos, end_pos, tag="grad"):
    c.delete(tag)
    a = [int(start_pos[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(end_pos[i:i + 2], 16) for i in (1, 3, 5)]
    for x in range(0, w, 2):
        t = x / max(1, w - 1)
        colour = "#" + "".join(f"{int(a[k] + (b[k] - a[k]) * t):02x}" for k in range(3))
        c.create_line(x, 0, x, h, fill=colour, width=2, tags=tag)
    c.tag_lower(tag)

root.withdraw()

if not check_library():
    sys.exit(1)
if not take_lock():
    # Find out what holds the lock: a (hidden) Roblox, or another copy of a multi-instance tool
    try:
        in_background = list_games()
    except Exception:
        in_background = []
    if in_background and messagebox.askyesno(
            "Multi Roblox",
            f"Roblox is still running ({len(in_background)} process"
            + ("es" if len(in_background) != 1 else "") + "), maybe hidden in the background.\n\n"
            "Close it and start Multi Roblox?"):
        for pid, _ in in_background:
            try:
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True,
                               timeout=5, creationflags=subprocess.CREATE_NO_WINDOW)
            except subprocess.TimeoutExpired:
                pass
        time.sleep(1.5)
    if not take_lock():
        messagebox.showerror(
            "Multi Roblox",
            ("Roblox is still running." if in_background else
             "Multi Roblox (or another multi-instance tool, like Bloxstrap) is already "
             "running, maybe hidden in the background.")
            + "\n\nOpen Task Manager (Ctrl + Shift + Esc), end Roblox / Python / "
              "MultiRoblox there, then start Multi Roblox again.")
        sys.exit(1)
ACCOUNTS.mkdir(parents=True, exist_ok=True)

sk = root.winfo_fpixels("1i") / 96
root.geometry(f"{int(490 * sk)}x{int(700 * sk)}")
root.minsize(int(440 * sk), int(480 * sk))

# Header: calm app bar with a thin gradient accent line at the bottom
banner_height = int(78 * sk)
banner = tk.Canvas(root, height=banner_height, highlightthickness=0, bg=BG)
banner.pack(fill="x")
ACCENT_LINE = max(2, int(2 * sk))


def draw_banner(_e=None):
    w = banner.winfo_width()
    banner.delete("grad")
    banner.create_rectangle(0, 0, w, banner_height, fill=mix(BG, CARD, 0.55), outline="",
                            tags="grad")
    ga = [int(GRAD_A[i:i + 2], 16) for i in (1, 3, 5)]
    gb = [int(GRAD_B[i:i + 2], 16) for i in (1, 3, 5)]
    for x in range(0, w, 4):
        t = x / max(1, w - 1)
        colour = "#" + "".join(f"{int(ga[k] + (gb[k] - ga[k]) * t):02x}" for k in range(3))
        banner.create_line(x, banner_height - ACCENT_LINE // 2 - 1, x + 4,
                           banner_height - ACCENT_LINE // 2 - 1, fill=colour,
                           width=ACCENT_LINE, tags="grad")
    banner.tag_lower("grad")


banner.bind("<Configure>", draw_banner)
d = int(40 * sk)
px = int(22 * sk)
logo_y = (banner_height - ACCENT_LINE) // 2
rounded_rect(banner, px, logo_y - d // 2, px + d, logo_y + d // 2, int(12 * sk), fill=ACCENT,
             outline="", tags="tresc")
banner.create_text(px + d // 2, logo_y, text="M", fill="white",
                   font=("Segoe UI", 15, "bold"), tags="tresc")
text_x = px + d + int(13 * sk)
title_id = banner.create_text(text_x, logo_y - int(9 * sk), text="Multi Roblox",
                   anchor="w", fill=TEXT, font=("Segoe UI", 14, "bold"), tags="tresc")
info_dot = banner.create_text(text_x, logo_y + int(12 * sk), anchor="w", text="●",
                   fill=MUTED, font=("Segoe UI", 7), tags="tresc")
info_id = banner.create_text(text_x + int(13 * sk), logo_y + int(12 * sk), anchor="w",
                   text="Multi-instance active", fill=MUTED,
                   font=("Segoe UI", 9), tags="tresc")
bw, bh = int(128 * sk), int(36 * sk)


header_button_bg = [None]


def draw_header_button(w):
    # redrawn only when the window size changes, never on hover
    banner.delete("btn")
    x2, y1 = w - px, logo_y - bh // 2
    header_button_bg[0] = rounded_rect(banner, x2 - bw, y1, x2, y1 + bh, int(11 * sk),
                                       fill=ACCENT, outline="", tags=("btn", "tresc"))
    banner.create_text(x2 - bw // 2, logo_y, text="+  Add account", fill="white",
                       font=("Segoe UI", 10, "bold"), tags=("btn", "tresc"))


def highlight_button(on):
    banner.configure(cursor="hand2" if on else "")
    if header_button_bg[0]:
        banner.itemconfigure(header_button_bg[0], fill=lighten(ACCENT) if on else ACCENT)


banner.tag_bind("btn", "<Enter>", lambda e: highlight_button(True))
banner.tag_bind("btn", "<Leave>", lambda e: highlight_button(False))
banner.tag_bind("btn", "<Button-1>", lambda e: add_account())
banner.bind("<Configure>", lambda e: (draw_banner(), draw_header_button(e.width)), add="+")

# Version chip next to the title: click to open "What's new"
_x1, _y1, _x2, _y2 = banner.bbox(title_id)
_bx, _by = _x2 + int(8 * sk), (_y1 + _y2) // 2
_bw, _bh = int(66 * sk), int(19 * sk)
badge_bg = rounded_rect(banner, _bx, _by - _bh // 2, _bx + _bw, _by + _bh // 2, _bh // 2,
                        fill=CARD, outline=BORDER, tags=("version", "tresc"))
banner.create_text(_bx + int(9 * sk), _by, text=f"v{VERSION}", fill=MUTED, anchor="w",
                   font=("Segoe UI", 8, "bold"), tags=("version", "tresc"))
banner.create_text(_bx + _bw - int(9 * sk), _by, text="✦", fill=GRAD_B, anchor="e",
                   font=("Segoe UI Symbol", 8, "bold"), tags=("version", "tresc"))
banner.tag_bind("version", "<Enter>", lambda e: (banner.configure(cursor="hand2"),
                                                 banner.itemconfigure(badge_bg, outline=ACCENT)))
banner.tag_bind("version", "<Leave>", lambda e: (banner.configure(cursor=""),
                                                 banner.itemconfigure(badge_bg, outline=BORDER)))
banner.tag_bind("version", "<Button-1>", lambda e: show_changelog())
banner.bind("<Configure>", lambda e: banner.itemconfigure(
    "version", state="normal" if e.width - px - bw > _bx + _bw + int(8 * sk) else "hidden"),
    add="+")

# Join-a-game card
middle = tk.Frame(root, bg=BG)
middle.pack(fill="x", padx=22, pady=(18, 10))
update_bar = tk.Frame(root, bg=ACCENT)  # shown only when an update is available
update_text = tk.StringVar()
join_canvas, join_inner, _ = card(middle, height_px=116)
join_canvas.pack(fill="x")
join_head = tk.Frame(join_inner, bg=CARD)
join_head.pack(fill="x", pady=(0, 8))
_ts = int(30 * sk)
_tile = tk.Canvas(join_head, width=_ts, height=_ts, bg=CARD, highlightthickness=0)
rounded_rect(_tile, 0, 0, _ts, _ts, int(9 * sk), fill=mix(CARD, GREEN, 0.22), outline="")
_tile.create_text(_ts // 2, _ts // 2, text="▶", fill=GREEN, font=("Segoe UI Symbol", 11))
_tile.pack(side="left")
_jt = tk.Frame(join_head, bg=CARD)
_jt.pack(side="left", padx=10)
tk.Label(_jt, text="Join a game", bg=CARD, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(anchor="w")
tk.Label(_jt, text="Used by Play. Empty = Roblox home page.", bg=CARD, fg=MUTED,
         font=("Segoe UI", 8)).pack(anchor="w")
join_row = tk.Frame(join_inner, bg=CARD)
join_row.pack(fill="x")
button(join_row, "▾", BORDER, show_favourites, width_px=36, height_px=38).pack(side="right", padx=(6, 0))
button(join_row, "★", BORDER, save_favourite, width_px=36, height_px=38, hover=VIOLET).pack(
    side="right", padx=(6, 0))
game_field = Field(join_row, "Game ID or private server link")
game_field.configure(bg=BG)
game_field.pack(side="left", fill="x", expand=True, ipady=8)

list_header = tk.Frame(root, bg=BG)
tk.Label(list_header, text="ACCOUNTS", bg=BG, fg=MUTED,
         font=("Segoe UI", 8, "bold")).pack(side="left")
counter = tk.StringVar()
tk.Label(list_header, textvariable=counter, bg=BG, fg=MUTED,
         font=("Segoe UI", 8, "bold")).pack(side="right")

status = tk.StringVar(value="Keep this window open while you play.")
footer = tk.Frame(root, bg=CARD)
footer.pack(side="bottom", fill="x")
tk.Frame(root, bg=BORDER, height=1).pack(side="bottom", fill="x")
# messages get their own line above the buttons, so they are never cut off
status_line = tk.Label(root, textvariable=status, bg=BG, fg=FAINT, font=("Segoe UI", 9),
                       anchor="center")
status_line.pack(side="bottom", fill="x", pady=(4, 6))


def footer_button(glyph, txt, action):
    """Tab-bar style button: big icon, small label."""
    b = tk.Frame(footer, bg=CARD, cursor="hand2")
    icon = tk.Label(b, text=glyph, bg=CARD, fg=TEXT_2, font=("Segoe UI Symbol", 12), cursor="hand2")
    icon.pack(pady=(7, 0))
    label = tk.Label(b, text=txt, bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold"), cursor="hand2")
    label.pack(pady=(0, 7))
    parts = (b, icon, label)

    def hover(on):
        for w in parts:
            w.configure(bg=BORDER if on else CARD)
        icon.configure(fg=ACCENT if on else TEXT_2)

    for w in parts:
        w.bind("<Button-1>", action)
        w.bind("<Enter>", lambda e: hover(True))
        w.bind("<Leave>", lambda e: hover(False))
    return b


arrange_btn = footer_button("▦", "Arrange", layout_menu)
minimize_btn = footer_button("▁", "Minimize", lambda e: minimize_games())
stats_btn = footer_button("◷", "Stats", lambda e: show_stats())
settings_btn = footer_button("⚙", "Settings", lambda e: open_settings())
for _i, _b in enumerate((arrange_btn, minimize_btn, stats_btn, settings_btn)):
    footer.grid_columnconfigure(_i, weight=1, uniform="tabs")
    _b.grid(row=0, column=_i, sticky="nsew", padx=4, pady=4)

# Scrollable account list
area = tk.Frame(root, bg=BG)
area.pack(fill="both", expand=True, padx=22)
list_canvas = tk.Canvas(area, bg=BG, highlightthickness=0)
scroll = Scrollbar(area, list_canvas)
account_list = tk.Frame(list_canvas, bg=BG)
list_id = list_canvas.create_window((0, 0), window=account_list, anchor="nw")
account_list.bind("<Configure>", lambda e: list_canvas.configure(scrollregion=list_canvas.bbox("all")))
list_canvas.bind("<Configure>", lambda e: list_canvas.itemconfigure(list_id, width=e.width))


def on_scroll(start_pos, end_pos):
    # the scrollbar appears only when the list does not fit
    if float(start_pos) <= 0 and float(end_pos) >= 1:
        scroll.pack_forget()
    else:
        scroll.pack(side="right", fill="y", before=list_canvas)
    scroll.set(start_pos, end_pos)


list_canvas.configure(yscrollcommand=on_scroll)
root.bind_all("<MouseWheel>", lambda e: list_canvas.yview_scroll(-e.delta // 120, "units")
              if account_list.winfo_height() > list_canvas.winfo_height() else None)
list_canvas.pack(side="left", fill="both", expand=True)

refresh()
last_beat = [time.monotonic()]


def heartbeat():
    last_beat[0] = time.monotonic()
    root.after(250, heartbeat)


def watchdog():
    """If the window freezes for 3+ s, write what was blocking it to data/lag.log."""
    logged = False
    while True:
        time.sleep(1)
        frozen_now = time.monotonic() - last_beat[0] > 3
        if frozen_now and not logged:
            try:
                with open(DATA_DIR / "lag.log", "a", encoding="utf-8") as file_path:
                    file_path.write(f"\n=== Freeze at {time.strftime('%Y-%m-%d %H:%M:%S')} ===\n")
                    file_path.flush()
                    faulthandler.dump_traceback(file_path, all_threads=True)
            except Exception:
                pass
        logged = frozen_now


heartbeat()
threading.Thread(target=watchdog, daemon=True).start()
root.after(1500, refresh_states)
threading.Thread(target=monitor, daemon=True).start()
root.after(2000, refresh_info)
root.after(400, handle_updates)
threading.Thread(target=clicker_thread, daemon=True).start()
avatar_size_cache[0] = avatar_size()
threading.Thread(target=avatar_thread, daemon=True).start()
threading.Thread(target=hotkey_thread, daemon=True).start()
root.after(250, clicker_loop)
if settings["last_version"] != VERSION:
    if settings["last_version"]:  # updated (not a fresh install)
        root.after(3000 if settings["welcome"] else 600, show_changelog)
    settings["last_version"] = VERSION
    save_settings(settings)
if settings["auto_update"] and REPO and EXE:
    threading.Thread(target=check_updates, daemon=True).start()
root.protocol("WM_DELETE_WINDOW", close_app)
root.deiconify()
dark_title_bar(root)
if settings["welcome"]:
    start_overlay(title_text=f"Welcome, {user_name()}",
                   subtitle_text=f"{os.environ.get('COMPUTERNAME', 'this PC')}  \u2022  Starting Multi Roblox...",
                   seconds_total=2.5)
root.mainloop()
