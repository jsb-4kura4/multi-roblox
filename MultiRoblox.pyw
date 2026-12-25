"""Multi Roblox: graphical account manager (Windows).

The Roblox website opens in the program's own window (Microsoft WebView2).
Each account has its own folder with its session and passwords next to the program.
"""
import csv
import ctypes
import functools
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


def install_safe_urlopen():
    """Some PCs fail the HTTPS check of Python (an antivirus that scans HTTPS, missing Windows
    root certificates). The check stays ON: only when it fails, the same request is retried with
    a slightly more tolerant list of trusted certificates, then with the bundled certifi list."""
    import urllib.error
    import urllib.request
    real_urlopen = urllib.request.urlopen

    def contexts(ssl):
        relaxed = ssl.create_default_context()  # Windows certificates, without the strict X509 flag
        relaxed.verify_flags &= ~getattr(ssl, "VERIFY_X509_STRICT", 0)
        yield relaxed
        try:
            import certifi
            yield ssl.create_default_context(cafile=certifi.where())
        except Exception:
            return

    def safe_urlopen(url, *args, **kwargs):
        try:
            return real_urlopen(url, *args, **kwargs)
        except urllib.error.URLError as err:
            import ssl
            if not isinstance(getattr(err, "reason", None), ssl.SSLCertVerificationError) \
                    or "context" in kwargs:
                raise
            last = err
            for context in contexts(ssl):
                try:
                    return real_urlopen(url, *args, context=context, **kwargs)
                except urllib.error.URLError as again:
                    last = again
            raise last

    urllib.request.urlopen = safe_urlopen


install_safe_urlopen()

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

VERSION = "1.0.13"
REPO = "jsb-4kura4/multi-roblox"  # GitHub "owner/repo" for updates; filled in by publish_update.bat
# Updates are signed by the author: the public key checks the signature that publish_update.bat
# puts in the release notes. Filled in by tools.py keygen (the private key never leaves the
# author's PC). Releases from SIGNED_FROM on must carry a valid signature.
UPDATE_PUBLIC_KEY = "NFzEff5rWOxT76ladVTB/PW0fhSoSb/ZomXZuDzUXWg="
SIGNED_FROM = "1.0.11"
EXE = getattr(sys, "frozen", False)  # True inside MultiRoblox.exe
# Built-in changelog; newer versions are also read from GitHub Releases.
CHANGELOG = {
    "1.0.13": ["Fixed: the RAM and CPU chips in the header overlapped each other on some screens"],
    "1.0.12": ["Fixed: starting a game from the website in an account's window opened the page in your normal browser, so the game started with the wrong account and kicked the other one (error 276)",
               "Fixed: Main + others: the side games could spill onto the second monitor or under the taskbar (game windows have a minimum size); they now stay inside the screen",
               "New: the header shows the RAM and CPU use of the running games",
               "Fixed: restarting the app (an update, say) while a group was playing counted the time for the single accounts instead of the group",
               "Look: Play time shows the group's game icon"],
    "1.0.11": ["Important: security. Updates are signed by the author and the app refuses an unsigned one; the account login window only shows Roblox pages, other links open in your browser",
               "New: Play time has a \"Played with\" list; a group is one entry, from its first game until its last one closes",
               "Fixed: Play time counted every account separately, so 3 accounts in a group showed 3 times the hours; now the real time is counted once",
               "Fixed: old hours are moved to the group the accounts played in (the account with the most hours gives them to the group, the others go to zero)",
               "Fixed: scrolling a short page (Play time, Friends) with the mouse wheel pushed it down and left an empty gap",
               "Look: Add-ons are small tiles, two per row, like accounts and groups"],
    "1.0.10": ["Look: new account tiles with a tinted card, bigger avatar and name, and a coloured @username",
               "Look: short messages (like \"You are up to date\") are a small note at the bottom, without the dark cover",
               "Fixed: higher CPU use of the app in the background while the window is minimized"],
    "1.0.9": ["New: Friends page lists the friends who are in a game, with a Join button for an account or a whole group",
              "New: a Friends button on every account and group tile joins a friend with that account or group",
              "New: joining a friend who is in a private server of one of your own accounts",
              "New: Auto rejoin add-on starts a game again after a crash (15 s wait, at most 5 tries in 10 minutes)",
              "Fixed: \"Could not check for updates\" with a certificate error on some PCs"],
    "1.0.8": ["New: after Minimize the button becomes Restore and brings the game windows back",
              "Fixed: Stats chart bars stuck out of the chart on long play days",
              "Fixed: a stray \"Version x.y.z\" line in What's new",
              "Look: What's new and the update window show NEW / FIX / LOOK labels; the update window scrolls"],
    "1.0.7": ["New: reordering accounts carries the whole tile with a glow, and it glides into its new place",
              "New: the window has a fixed size, so it can no longer be stretched or lag when resized",
              "Fixed: the app lagged when the window was resized (most of all with group tiles)",
              "Fixed: Settings were cut off in a narrow window and stuck to the left in a wide one",
              "Fixed: an account whose name equals its Roblox username showed \"Roblox account\" instead of @username",
              "New: Stats page with Today, 7 days and All time totals",
              "New: switch between the last 7 and 30 days",
              "New: one chart for all accounts, each in its own colour; point at a day to see who played and how long",
              "New: accounts in Stats are sorted by play time, with their avatars",
              "Look: new icons at the bottom in the style of the logo",
              "Look: Add-ons tab redesigned; an add-on's settings open inside its own card",
              "Look: new Auto clicker speed window; small windows have rounded corners",
              "Look: new New group / Edit group page, with avatars and a Save button that stays visible"],
    "1.0.6": ["Fixed: after Kill, starting the same account again could crash Roblox right away",
              "Fixed: a game picked on the Roblox website could close right away while other accounts were playing",
              "Fixed: a game that Roblox reopened by itself (e.g. Reconnect) showed its account as Ready",
              "Fixed: Roblox's tray helper was counted as a running game",
              "New: tabs for Accounts, Groups and Add-ons (the auto clicker is the first add-on)",
              "New: groups are tiles with the game's picture and the avatars of their accounts",
              "New: loading screen for accounts and groups that stays until you are really in game",
              "New: \"In launcher\" shows that an account is open and waits for you to pick a game",
              "New: everything opens inside the app: Settings, What's new, Stats, questions and messages",
              "New: update card with a progress bar",
              "Look: new header with a logo and the avatars of the accounts that are playing",
              "Look: redesigned account tiles and an animated start screen",
              "Look: smooth animations for tabs, buttons, switches and pages"],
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


DATA_DIR = migrate_old_data() if not (len(sys.argv) == 4 and sys.argv[1] in ("--account", "--friends", "--privatelink")) \
    else APP_DIR / "data"
ACCOUNTS = DATA_DIR / "accounts"
SHARE_LINKS = DATA_DIR / "share_links.json"  # share link code -> place id
SETTINGS_FILE = DATA_DIR / "settings.json"
DEFAULTS = {"name": "", "welcome": True, "close_account_window": True,
            "low_priority": False, "free_ram": False,
            "groups": {}, "auto_update": True,
            "last_version": "",
            "layout": "grid", "arrange_after_group": True,
            "clicker_enabled": False, "clicker_ms": 100, "autorejoin_enabled": False,
            "clicker_only_roblox": True, "on_close": "ask",
            "order": [], "theme": "aurora",
            "window_names": True, "favourites": [], "skip_version": "",
            "last_games": {}, "tab": "accounts"}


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


def deep_link_join(url):
    """roblox://experiences/start?placeId=... -> JS that joins with THIS window's account."""
    from urllib.parse import urlparse, parse_qs
    query = {k.lower(): v[0] for k, v in parse_qs(urlparse(url).query).items()}
    place = query.get("placeid", "")
    if not place.isdigit():  # older form: roblox://placeId=123
        found = re.search(r"placeid=(\d+)", url, re.I)
        place = found.group(1) if found else ""
    if not place.isdigit():
        return None
    link_code = query.get("linkcode", "")
    instance = query.get("gameinstanceid", "")
    if link_code and re.fullmatch(r"[0-9]+", link_code):
        call = f"Roblox.GameLauncher.joinPrivateGame({place}, null, '{link_code}')"
    elif instance and re.fullmatch(r"[0-9a-fA-F-]{8,64}", instance):
        call = f"Roblox.GameLauncher.joinGameInstance({place}, '{instance}')"
    else:
        call = f"Roblox.GameLauncher.joinMultiplayerGame({place})"
    return ("(function(){var t=0,i=setInterval(function(){if(window.Roblox&&Roblox.GameLauncher)"
            "{clearInterval(i);" + call + ";}else if(++t>20){clearInterval(i);}},300);})();")


def start_game(root, event_args, name=None):
    """Starts the game, then closes the web window to free RAM."""
    url = str(event_args.Uri)
    origin = str(event_args.InitiatingOrigin)
    if origin.rstrip("/") != "https://www.roblox.com":
        return  # anything else keeps the normal confirmation prompt
    if url.lower().startswith("roblox:"):
        # newer website links carry no login of their own: a running Roblox (another
        # account) would take them and the game never opens. Join with this account instead.
        script = deep_link_join(url)
        if script:
            event_args.Cancel = True
            threading.Thread(target=lambda: root.evaluate_js(script), daemon=True).start()
        return
    if not url.startswith("roblox-player:"):
        return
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


# Sites an account window may show. Roblox itself, its picture servers and the human check
# (Arkose); ro.blox.com is the link Roblox itself uses to start a game; Google / Apple only for "sign in with ...". Anything else is not opened in the
# window that holds the account's login.
WINDOW_SITES = ("roblox.com", "ro.blox.com", "rbxcdn.com", "robloxlabs.com", "arkoselabs.com",
                "funcaptcha.com", "google.com", "gstatic.com", "apple.com")


def site_allowed(address):
    """True for a web address inside one of WINDOW_SITES."""
    from urllib.parse import urlparse
    try:
        parts = urlparse(address)
    except ValueError:
        return False
    host = (parts.hostname or "").lower()
    return parts.scheme in ("https", "http") and any(host == d or host.endswith("." + d)
                                           for d in WINDOW_SITES)


def opens_in_browser(address):
    """A link the person clicked that leaves Roblox goes to the normal browser, but never one
    that starts a Roblox game: the browser has another login and would kick this account."""
    return address.lower().startswith("https://") and "roblox" not in address.lower()


def account_window(name, url):
    """Separate process: a Roblox window with one account's session."""
    import webbrowser
    import webview

    try:
        from webview.platforms import edgechromium
        original = edgechromium.EdgeChrome.on_webview_ready

        def finished(self, sender, args):
            original(self, sender, args)
            if args.IsSuccess:
                sender.CoreWebView2.Settings.IsPasswordAutosaveEnabled = True
                try:  # the window holding the login only shows Roblox pages
                    def guard(_s, e):
                        # other schemes (roblox-player:, about:, data:) are left alone: the
                        # game launch needs them
                        if str(e.Uri).lower().startswith("http") and not site_allowed(str(e.Uri)):
                            e.Cancel = True
                            if e.IsUserInitiated and opens_in_browser(str(e.Uri)):
                                webbrowser.open(str(e.Uri))  # a link the person clicked

                    def new_window(_s, e):
                        e.Handled = True  # never a second window with this login
                        target = str(e.Uri)
                        if site_allowed(target):
                            _s.Navigate(target)
                        elif e.IsUserInitiated and opens_in_browser(target):
                            webbrowser.open(target)

                    sender.CoreWebView2.NavigationStarting += guard
                    sender.CoreWebView2.NewWindowRequested += new_window
                except Exception:
                    pass  # older library: the window works as before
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
    share = re.search(r"roblox\.com/share(?:-links)?\?.*?\bcode=([A-Za-z0-9]{6,64})", url)
    if share:
        def remember_place():
            # a share link opens the game's page: remember its place id for the game icon
            try:
                found = re.search(r"roblox\.com/games/([0-9]{3,})", web_window.get_current_url() or "")
                if not found:
                    return
                known = {}
                try:
                    known = json.loads(SHARE_LINKS.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    pass
                if known.get(share.group(1)) != found.group(1):
                    known[share.group(1)] = found.group(1)
                    SHARE_LINKS.write_text(json.dumps(known), encoding="utf-8")
            except Exception:
                pass

        web_window.events.loaded += remember_place
    if share and url.endswith("#friends"):
        started = []

        def join_private_from_page():
            # a friend's private server: the share link lands on the game page with the link
            # code in the address; start it from here, once
            if started:
                return
            try:
                found = re.search(r"roblox\.com/games/([0-9]+)[^#]*[?&]privateServerLinkCode=([0-9]+)",
                                  web_window.get_current_url() or "")
            except Exception:
                return
            if not found:
                return
            started.append(True)
            web_window.evaluate_js("""
                (function () {
                    var tries = 0, timer = setInterval(function () {
                        if (window.Roblox && Roblox.GameLauncher) {
                            clearInterval(timer);
                            Roblox.GameLauncher.joinPrivateGame(%s, null, '%s');
                        } else if (++tries > 40) { clearInterval(timer); }
                    }, 500);
                })();
            """ % (found.group(1), found.group(2)))

        web_window.events.loaded += join_private_from_page
    game = re.fullmatch(r"https://www\.roblox\.com/games/([0-9]+)(?:\?joinInstance=([0-9a-fA-F-]{8,64})|\?joinPrivate=([0-9]{6,40}))?", url)
    if game:
        joined = []
        instance, private_code = game.group(2), game.group(3)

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
                            %s;
                        } else if (++proby > 40) {
                            clearInterval(timer);
                        }
                    }, 500);
                })();
            """ % (f"Roblox.GameLauncher.joinGameInstance({game.group(1)}, '{instance}')" if instance
                   else f"Roblox.GameLauncher.joinPrivateGame({game.group(1)}, null, '{private_code}')"
                   if private_code else f"Roblox.GameLauncher.joinMultiplayerGame({game.group(1)})"))

        web_window.events.loaded += join_game
    webview.start(gui="edgechromium", private_mode=False,
                  storage_path=str(ACCOUNTS / name))


FRIENDS_JS = r"""
(function () {
    window.__friends = "";
    var call = function (url, options) {
        options = options || {};
        options.credentials = "include";
        return fetch(url, options);
    };
    var presence = function (ids, token) {
        return call("https://presence.roblox.com/v1/presence/users", {
            method: "POST", body: JSON.stringify({userIds: ids}),
            headers: {"Content-Type": "application/json", "x-csrf-token": token}});
    };
    (async function () {
        try {
            var me = await (await call("https://users.roblox.com/v1/users/authenticated")).json();
            if (!me || !me.id) { window.__friends = JSON.stringify({error: "login"}); return; }
            // the friend list and the security token are asked for at the same time
            var both = await Promise.all([
                call("https://friends.roblox.com/v1/users/" + me.id + "/friends").then(function (r) { return r.json(); }),
                presence([me.id], "").then(function (r) { return r.headers.get("x-csrf-token") || ""; })]);
            var people = {};
            (both[0].data || []).forEach(function (p) { people[p.id] = p; });
            var ids = Object.keys(people).map(Number), token = both[1], jobs = [];
            for (var i = 0; i < ids.length; i += 100) { jobs.push(ids.slice(i, i + 100)); }
            var found = [];
            var answers = await Promise.all(jobs.map(function (chunk) {
                return presence(chunk, token).then(function (r) { return r.json(); });
            }));
            answers.forEach(function (data) {
                (data.userPresences || []).forEach(function (u) {
                    if (u.userPresenceType === 2 && u.placeId && u.gameId) { found.push(u); }
                });
            });
            var pictures = {}, groups = [];
            for (var j = 0; j < found.length; j += 100) { groups.push(found.slice(j, j + 100)); }
            // the friend list may carry no names: ask for the names of the friends in a game
            var named = await Promise.all(groups.map(function (chunk) {
                var body = JSON.stringify({userIds: chunk.map(function (u) { return u.userId; }),
                                           excludeBannedUsers: false});
                var send = function (t) {
                    return call("https://users.roblox.com/v1/users", {method: "POST", body: body,
                        headers: {"Content-Type": "application/json", "x-csrf-token": t}});
                };
                return send(token).then(function (r) {
                    return r.status === 403 ? send(r.headers.get("x-csrf-token") || "") : r;
                }).then(function (r) { return r.json(); }).catch(function () { return {}; });
            }));
            named.forEach(function (d) {
                (d.data || []).forEach(function (u) {
                    people[u.id] = {name: u.name, displayName: u.displayName};
                });
            });
            var shots = await Promise.all(groups.map(function (chunk) {
                var list = chunk.map(function (u) { return u.userId; }).join(",");
                return call("https://thumbnails.roblox.com/v1/users/avatar-headshot?userIds=" + list +
                            "&size=75x75&format=Png&isCircular=false").then(function (r) { return r.json(); });
            }));
            shots.forEach(function (s) {
                (s.data || []).forEach(function (t) { pictures[t.targetId] = t.imageUrl; });
            });
            window.__friends = JSON.stringify({friends: found.map(function (u) {
                var p = people[u.userId] || {};
                return {id: u.userId, name: p.name || "", displayName: p.displayName || p.name || "",
                        place: u.placeId, game: u.gameId, location: u.lastLocation || "",
                        avatar: pictures[u.userId] || ""};
            })});
        } catch (e) {
            window.__friends = JSON.stringify({error: "network"});
        }
    })();
})();
"""


def friends_window(name, out_path):
    """Separate process: a hidden Roblox window with one account's session. It asks Roblox
    which friends are in a game, writes the answer to a file and closes."""
    import webview

    web_window = webview.create_window(f"Friends - {name}", "https://www.roblox.com/robots.txt",
                                       width=400, height=300, hidden=True)

    def worker(window):
        result = {"error": "network"}
        try:
            window.events.loaded.wait(15)
            window.evaluate_js(FRIENDS_JS)
            for _ in range(200):
                time.sleep(0.15)
                answer = window.evaluate_js("window.__friends || ''")
                if answer:
                    result = json.loads(answer)
                    break
        except Exception:
            pass
        try:
            Path(out_path).write_text(json.dumps(result), encoding="utf-8")
        except OSError:
            pass
        try:
            window.destroy()
        except Exception:
            pass

    webview.start(worker, web_window, gui="edgechromium", private_mode=False,
                  storage_path=str(ACCOUNTS / name))


PRIVATE_JS = r"""
(function () {
    window.__plink = "";
    var place = %s, game = "%s";
    var call = function (url) { return fetch(url, {credentials: "include"}).then(function (r) { return r.json(); }); };
    (async function () {
        try {
            var list = await call("https://games.roblox.com/v1/games/" + place + "/private-servers?limit=100");
            var servers = list.data || [];
            var item = servers.filter(function (s) { return s.id === game; })[0];
            if (!item && servers.length === 1) { item = servers[0]; }  // the only private server of this game
            if (!item || !item.vipServerId) { window.__plink = JSON.stringify({none: 1}); return; }
            var vip = await call("https://games.roblox.com/v1/vip-servers/" + item.vipServerId);
            var text = JSON.stringify(vip);
            var share = /share\?code=([0-9a-fA-F]{32})/.exec(text);
            var found = /(?:privateServerLinkCode|linkCode)=([0-9]{6,40})/.exec(text);
            window.__plink = JSON.stringify(share ? {share: share[1]} : found ? {code: found[1]} : {none: 1});
        } catch (e) {
            window.__plink = JSON.stringify({none: 1});
        }
    })();
})();
"""


def private_link_window(name, request_path):
    """Separate process: asks the owner account of a private server for its link code."""
    import webview

    request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    place, game = int(request["place"]), str(request["game"])
    if not re.fullmatch(r"[0-9a-fA-F-]{8,64}", game):
        return
    web_window = webview.create_window(f"Private server - {name}",
                                       "https://www.roblox.com/robots.txt",
                                       width=400, height=300, hidden=True)

    def worker(window):
        result = {"none": 1}
        try:
            window.events.loaded.wait(15)
            window.evaluate_js(PRIVATE_JS % (place, game))
            for _ in range(120):
                time.sleep(0.15)
                answer = window.evaluate_js("window.__plink || ''")
                if answer:
                    result = json.loads(answer)
                    break
        except Exception:
            pass
        try:
            Path(request["out"]).write_text(json.dumps(result), encoding="utf-8")
        except OSError:
            pass
        try:
            window.destroy()
        except Exception:
            pass

    webview.start(worker, web_window, gui="edgechromium", private_mode=False,
                  storage_path=str(ACCOUNTS / name))


def check_library():
    """Installs pywebview on first run, if the user agrees."""
    if importlib.util.find_spec("webview"):
        return True
    if not startup_box("One more thing to install", "Multi Roblox needs the pywebview library "
                       "(downloaded from PyPI) to open Roblox.", "Install", "Not now"):
        return False
    result = subprocess.run([sys.executable, "-m", "pip", "install", "pywebview==6.2.1"],
                           capture_output=True, text=True, errors="ignore",
                           creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:
        startup_box("Installation failed", result.stderr[-800:])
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


def browsing(url):
    """True for pages where you pick a game yourself (home, login), not a game to join."""
    return url.rstrip("/").lower() in ("https://www.roblox.com/home",
                                       "https://www.roblox.com") or "/login" in url


def open_account(name, url, quiet=False, group=None):
    old = processes.get(name)
    if old and old.poll() is None:
        if not quiet:
            notice(f"{name} is already open", "Its Roblox window is somewhere on your screen or taskbar.")
        return False
    processes[name] = Starting()
    launched_by[name] = group
    try:
        save_stats()
    except Exception:
        pass
    if url.rstrip("/") not in ("https://www.roblox.com/home", "https://www.roblox.com/login"):
        last = settings.setdefault("last_games", {})
        remembered = url.split("#friends")[0]
        remembered = remembered.split("?join")[0]  # a friend's server is not "the game"
        if last.get(name) != remembered:
            last[name] = remembered
            save_settings(settings)
    if name not in in_game.values() and not browsing(url):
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
    if not quiet and browsing(url):
        status.set(f"{name}: pick a game on the Roblox website.")
    elif not quiet:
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
        self._scale, self._pad, self._radius = sk, int(14 * sk), 10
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
        rounded_rect(c, 1, 1, w - 1, h - 1, min(h // 2, int(self._radius * self._scale)), fill=self._bg,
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


def panel(parent, width_px, padx=16, pady=6, radius=18):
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
        rounded_rect(c, 1, 1, w - 1, h - 1, int(radius * sk), fill=CARD, outline=BORDER, tags="tlo")
        c.tag_lower("tlo")
        c.itemconfigure(window_id, width=w - 2 * px)

    c.bind("<Configure>", draw)
    inner.bind("<Configure>", draw)
    return c, inner


def tint_box(parent, fill, outline="", radius=12, padx=12, pady=8, width_px=200):
    """Small rounded box in a soft colour that grows with its content. Returns (canvas, inner)."""
    sk = parent.winfo_fpixels("1i") / 96
    px, py = int(padx * sk), int(pady * sk)
    c = tk.Canvas(parent, bg=parent["bg"], highlightthickness=0, width=int(width_px * sk),
                  height=20)
    inner = tk.Frame(c, bg=fill)
    window_id = c.create_window(px, py, window=inner, anchor="nw")

    def draw(_e=None):
        w, h = c.winfo_width(), inner.winfo_reqheight() + 2 * py
        if int(c["height"]) != h:
            c.configure(height=h)
        if w < 10:
            return
        c.delete("tlo")
        rounded_rect(c, 1, 1, w - 1, h - 1, int(radius * sk), fill=fill, outline=outline,
                     tags="tlo")
        c.tag_lower("tlo")
        c.itemconfigure(window_id, width=w - 2 * px)

    c.bind("<Configure>", draw)
    inner.bind("<Configure>", draw)
    return c, inner


def card(parent, height_px=68, position="only", radius=15):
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
            rounded_rect(c, 1, 1, w - 1, h - 1, int(radius * sk), fill=CARD,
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

    c.bind("<Configure>", throttled(c, draw))
    return c, inner, hook_hover


_fades = {}


def fade_colour(c, item, target, option="fill", ms=140):
    """Smoothly changes the colour of a canvas item (hover effects)."""
    key = (str(c), item, option)
    old = _fades.pop(key, None)
    if old:
        try:
            c.after_cancel(old[0])
        except Exception:
            pass
    try:
        start = c.itemcget(item, option) or target
    except tk.TclError:
        return
    if not start.startswith("#") or len(start) != 7:
        try:
            c.itemconfigure(item, **{option: target})
        except tk.TclError:
            pass
        return
    steps = max(1, ms // 16)

    def step(i=1):
        try:
            c.itemconfigure(item, **{option: mix(start, target, i / steps)})
        except tk.TclError:
            _fades.pop(key, None)
            return
        if i < steps:
            _fades[key] = (c.after(16, step, i + 1),)
        else:
            _fades.pop(key, None)

    step()


def fade_in(window, ms=160):
    """Window appears smoothly instead of popping up."""
    try:
        window.attributes("-alpha", 0.0)
    except tk.TclError:
        return
    steps = max(1, ms // 16)

    def step(i=1):
        try:
            window.attributes("-alpha", min(1.0, (i / steps) ** 0.7))
        except tk.TclError:
            return
        if i < steps:
            window.after(16, step, i + 1)

    window.after(10, step)


FULL_PAGES = ("Settings", "What's new", "Play time", "Stats", "Edit group", "New group", "Friends",
              "Previous version")
open_pages = []  # pages shown inside the main window, newest last
page_veil = [None]


veil_state = {"actions": [], "phase": None, "run": 0}


def veil_transition(action, fade_in_ms=110, fade_out_ms=170):
    """Cross-fade the whole window: a borderless window in the background colour fades in,
    action() changes what is shown under it, then it fades out (drawn by the graphics card,
    so it is smooth and nothing tears). Several changes at once share one fade."""
    v = veil_state

    def run_actions():
        while v["actions"]:
            v["actions"].pop(0)()

    v["actions"].append(action)
    if v["phase"] == "in":
        return  # runs as soon as the window is covered
    if v["phase"] == "covered":
        run_actions()
        return
    veil = page_veil[0]
    try:
        if veil is None or not veil.winfo_exists():
            veil = tk.Toplevel(root, bg=BG)
            veil.withdraw()
            veil.overrideredirect(True)
            veil.attributes("-alpha", 0.0)
            page_veil[0] = veil
        root.update_idletasks()
        dark = float(veil.attributes("-alpha")) if v["phase"] == "out" else 0.0
        veil.geometry(f"{root.winfo_width()}x{root.winfo_height()}"
                      f"+{root.winfo_rootx()}+{root.winfo_rooty()}")
        veil.deiconify()
        veil.lift(root)
    except (tk.TclError, ValueError):
        v["phase"] = None
        run_actions()
        return
    v["run"] += 1
    mine = v["run"]
    v["phase"] = "in"

    def fade_out():
        if v["run"] != mine:
            return
        v["phase"] = "out"

        def step(k):
            if v["run"] == mine:
                veil.attributes("-alpha", 1 - k)

        def done():
            if v["run"] != mine:
                return
            v["phase"] = None
            try:
                veil.attributes("-alpha", 0.0)
                veil.withdraw()
            except tk.TclError:
                pass

        animate(fade_out_ms, step, done)

    def swap():
        v["phase"] = "covered"
        try:
            run_actions()
            root.update_idletasks()
        finally:
            # the new page gets a few frames to lay itself out while it is still covered
            root.after(70, fade_out)

    animate(fade_in_ms, lambda k: veil.attributes("-alpha", dark + (1 - dark) * k), swap)


class Window(tk.Frame):
    """A page inside the main window (used where a separate window was used before).
    Big ones (Settings, What's new, ...) fill the window under a "← Back" bar; small ones
    (confirmations, Add account, ...) show as a card in the middle. It understands the
    few window commands the rest of the program uses (title, geometry, protocol, ...)."""

    def __init__(self, master=None, bg=None, padx=0, pady=0, floating=False, **kwargs):
        self.glow = None  # colour of the soft light at the top of a floating card
        self.floating = floating  # small message: just the card, no dark cover over the app
        self.shell = None
        self.backdrop = tk.Frame(root, bg=BG)
        super().__init__(root, bg=bg or BG, padx=padx, pady=pady, **kwargs)
        self.kind = "card"
        self.keys = {}
        self.on_close = None
        self.title_text = ""
        self.shown = False
        open_pages.append(self)
        self.after_idle(self._show)

    # --- window-like commands -------------------------------------------------------
    def title(self, text=None):
        if text is None:
            return self.title_text
        self.title_text = text
        self.kind = "full" if text in FULL_PAGES else "card"

    def geometry(self, *args):
        return ""

    def resizable(self, *args):
        pass

    def transient(self, *args):
        pass

    def grab_set(self):
        pass

    def attributes(self, *args):
        return 1.0

    def protocol(self, name, func=None):
        if name == "WM_DELETE_WINDOW":
            self.on_close = func

    def focus_force(self):
        self.focus_set()

    def bind(self, sequence=None, func=None, add=None):
        if sequence in ("<Escape>", "<Return>", "<KP_Enter>", "<MouseWheel>") and func:
            self.keys[sequence] = func
            return None
        return super().bind(sequence, func, add)

    def lift(self, *args):
        if self.floating:
            return
        if self.backdrop.winfo_exists():
            self.backdrop.lift()
        super().lift()

    def close(self):
        if self.on_close:
            self.on_close()
        else:
            self.destroy()

    def destroy(self):
        if self in open_pages:
            open_pages.remove(self)
        if self.floating:
            self.shown = False
            for w in (self.shell, self.backdrop):
                try:
                    if w is not None:
                        w.destroy()
                except tk.TclError:
                    pass
            tk.Frame.destroy(self)
            return
        if self.shown:
            def gone():
                try:
                    self.backdrop.destroy()
                except tk.TclError:
                    pass
                tk.Frame.destroy(self)
            self.shown = False
            veil_transition(gone, 80, 150)
        else:
            try:
                self.backdrop.destroy()
            except tk.TclError:
                pass
            tk.Frame.destroy(self)

    # --- showing -------------------------------------------------------------------
    def _show(self):
        if not self.winfo_exists() or self.shown:
            return
        self.shown = True
        sk = root.winfo_fpixels("1i") / 96
        if self.floating:
            self._show_floating(sk)
            return

        def place():
            if not self.winfo_exists():
                return
            if self.kind == "full":
                self.backdrop.configure(bg=BG)
                bar = tk.Frame(self.backdrop, bg=BG, height=int(46 * sk))
                bar.pack(fill="x")
                bar.pack_propagate(False)
                back = tk.Label(bar, text="←  Back", bg=BG, fg=ACCENT, cursor="hand2",
                                font=("Segoe UI", 10, "bold"))
                back.pack(side="left", padx=int(18 * sk))
                back.bind("<Button-1>", lambda e: self.close())
                back.bind("<Enter>", lambda e: back.configure(fg=lighten(ACCENT, 40)))
                back.bind("<Leave>", lambda e: back.configure(fg=ACCENT))
                tk.Label(bar, text=self.title_text, bg=BG, fg=MUTED,
                         font=("Segoe UI", 9, "bold")).place(relx=0.5, rely=0.5,
                                                             anchor="center")
                tk.Frame(self.backdrop, bg=BORDER, height=1).pack(fill="x")
                self.backdrop.place(x=0, y=0, relwidth=1, relheight=1)
                self.place(in_=self.backdrop, x=0, y=int(47 * sk), relwidth=1,
                           relheight=1, height=-int(47 * sk))
            else:  # a card in the middle of a darker background
                self.backdrop.configure(bg=mix(BG, "#000000", 0.35))
                self.backdrop.place(x=0, y=0, relwidth=1, relheight=1)
                # a rounded card: the page sits inside a canvas that draws the rounded outline
                self.configure(highlightthickness=0)
                inset, radius = int(10 * sk), int(28 * sk)
                shell = tk.Canvas(self.backdrop, bg=self.backdrop["bg"], highlightthickness=0)

                def fit(_e=None):
                    if not self.winfo_exists() or not shell.winfo_exists():
                        return
                    w = self.winfo_reqwidth() + 2 * inset
                    h = self.winfo_reqheight() + 2 * inset
                    if (int(shell["width"]), int(shell["height"])) != (w, h) or not shell.find_all():
                        shell.configure(width=w, height=h)
                        shell.delete("all")
                        rounded_rect(shell, 1, 1, w - 1, h - 1, radius, fill=self["bg"],
                                     outline=BORDER)

                fit()
                shell.place(relx=0.5, rely=0.45, anchor="center")
                self.place(in_=shell, x=inset, y=inset)
                self.bind("<Configure>", fit, add="+")
                self.backdrop.bind("<Button-1>", lambda e: None)
            self.backdrop.lift()
            tk.Frame.lift(self)

        veil_transition(place)


def _show_floating(self, sk):
    """Only the rounded card over the app: no dark cover, no fade."""
    inset, radius, pad = int(4 * sk), int(16 * sk), 2
    shell = tk.Canvas(root, bg=BG, highlightthickness=0)
    self.shell = shell
    self.configure(highlightthickness=0)

    def fit(_e=None):
        if not self.winfo_exists() or not shell.winfo_exists():
            return
        w = self.winfo_reqwidth() + 2 * inset + 2 * pad
        h = self.winfo_reqheight() + 2 * inset + 2 * pad
        if (int(shell["width"]), int(shell["height"])) != (w, h) or not shell.find_all():
            shell.configure(width=w, height=h)
            shell.delete("all")
            rounded_rect(shell, pad, pad, w - pad, h - pad, radius, fill=self["bg"],
                         outline=BORDER_HOVER, width=1)

    fit()
    shell.place(relx=0.5, rely=0.9, anchor="s")
    self.place(in_=shell, x=inset + pad, y=inset + pad)
    self.bind("<Configure>", fit, add="+")
    def raise_card():
        try:
            self.tk.call("raise", shell._w)
            self.tk.call("raise", self._w, shell._w)  # the card sits right above its frame
        except tk.TclError:
            pass

    raise_card()
    self.after(30, raise_card)


Window._show_floating = _show_floating


def page_key(event, sequence):
    """Escape / Enter go to the newest page."""
    if sequence == "<Return>" and isinstance(event.widget, (tk.Entry, tk.Text)):
        try:
            if event.widget.bind("<Return>"):
                return None  # this field handles Enter itself
        except tk.TclError:
            pass
    for page in reversed(open_pages):
        if page.winfo_exists():
            handler = page.keys.get(sequence)
            if handler:
                handler(event)
            elif sequence == "<Escape>":
                page.close()
            return "break"
    return None


ring_pulse = {}  # account -> base colour of its avatar ring (In game / Launching)


def wheel_scroll(canvas, event):
    """Mouse wheel on a page: scrolls only when the content is taller than the window, so a
    short page can never be pushed down and leave an empty gap above it."""
    try:
        region = str(canvas.cget("scrollregion")).split()
        if len(region) == 4 and float(region[3]) - float(region[1]) <= canvas.winfo_height():
            canvas.yview_moveto(0)
            return
        canvas.yview_scroll(-event.delta // 120, "units")
        if canvas.yview()[0] < 0:
            canvas.yview_moveto(0)
    except tk.TclError:
        pass


def ui_visible():
    """False while the window is minimized or hidden: nobody sees the drawing then."""
    try:
        return root.state() != "iconic" and bool(root.winfo_viewable())
    except tk.TclError:
        return True


def pulse_loop():
    """Gentle breathing of the avatar rings of accounts that are playing or launching."""
    if not ring_pulse or not ui_visible():
        root.after(400, pulse_loop)  # nothing to animate: wake up rarely
        return
    t = time.time()
    for name, colour in list(ring_pulse.items()):
        entry = states.get(name)
        if not entry:
            continue
        avatar, ring_id = entry[0], entry[1]
        speed = 4.2 if colour == ACCENT else 2.2  # launching breathes faster
        k = 0.5 + 0.5 * math.sin(t * speed)
        try:
            avatar.itemconfigure(ring_id, outline=mix(mix(CARD, colour, 0.35), colour, k))
        except tk.TclError:
            pass
    root.after(60, pulse_loop)


def account_launch_state(name):
    """'game', 'launching' or 'waiting' for the loading screen."""
    if name in in_game.values():
        return "game"
    process = processes.get(name)
    if name in pending or (process and process.poll() is None):
        return "launching"
    return "waiting"


def small_avatar(name, size):
    """Round avatar picture of an account, shrunk to fit size (or None)."""
    if (ACCOUNTS / name / "avatar.png").exists():
        return cached_picture(ACCOUNTS / name / "avatar.png", size)
    return None


def launch_screen(accounts, title, group=False, game=""):
    """Loading screen that stays until the accounts are really in game."""
    global overlay
    if overlay:
        overlay.destroy()
    sk = root.winfo_fpixels("1i") / 96
    w, h = max(root.winfo_width(), 300), max(root.winfo_height(), 300)
    c = tk.Canvas(root, bg=BG, highlightthickness=0)
    c.place(x=0, y=0, relwidth=1, relheight=1)
    overlay = mine = c
    single = accounts[0] if not group else None
    tone = AVATAR_COLOURS[sum(map(ord, single)) % len(AVATAR_COLOURS)] if single else ACCENT
    cx, cy = w / 2, h * (0.38 if group else 0.42)
    for i in range(30, 0, -1):
        t = i / 30
        rx, ry = w * 0.75 * t, h * 0.42 * t
        c.create_oval(cx - rx, cy - ry, cx + rx, cy + ry, outline="",
                      fill=mix(BG, mix(tone, GRAD_B, t), 0.2 * (1 - t) ** 1.5))
    d = int(92 * sk)
    ring_r = d * 0.78
    c.create_oval(cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r,
                  outline=mix(BG, BORDER, 0.7), width=max(2, int(2 * sk)))
    arc_a = c.create_arc(cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r, start=90,
                         extent=70, style="arc", outline=tone, width=max(3, int(3 * sk)))
    arc_b = c.create_arc(cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r, start=270,
                         extent=40, style="arc", outline=GRAD_B, width=max(3, int(3 * sk)))
    image = small_avatar(single, d) if single else None
    images = [image]
    r = d / 2
    icon = {"path": None, "shown": False}
    if group:
        core = rounded_rect(c, cx - r * 0.8, cy - r * 0.8, cx + r * 0.8, cy + r * 0.8, r * 0.36,
                            fill=ACCENT, outline="", tags="group_tile")
        c.create_text(cx, cy, text="◈", fill="white", font=("Segoe UI Symbol", 24, "bold"),
                      tags="group_tile")
        if game:  # the game's own icon replaces the tile when it is available
            threading.Thread(target=lambda: icon.update(path=game_icon(game)),
                             daemon=True).start()
    else:
        core = c.create_oval(cx - r, cy - r, cx + r, cy + r, outline="",
                             fill=mix(CARD, tone, 0.35) if image else tone)
        if image:
            c.create_image(cx, cy, image=image)
        else:
            c.create_text(cx, cy, text=single[:1].upper(), fill="white",
                          font=("Segoe UI", 26, "bold"))
    core_fill = c.itemcget(core, "fill")
    title_id = c.create_text(cx, cy + ring_r + int(38 * sk), text=title, fill=TEXT,
                             font=("Segoe UI", 16, "bold"))
    sub = c.create_text(cx, cy + ring_r + int(66 * sk), text="Opening Roblox...", fill=MUTED,
                        font=("Segoe UI", 10))
    # group: a row of the accounts with their own state rings
    chips = {}
    if group:
        sd = int(36 * sk)
        gap = int(14 * sk)
        shown = accounts[:7]
        total_w = len(shown) * sd + (len(shown) - 1) * gap
        y = cy + ring_r + int(108 * sk)
        for i, name in enumerate(shown):
            x = cx - total_w / 2 + i * (sd + gap) + sd / 2
            colour = AVATAR_COLOURS[sum(map(ord, name)) % len(AVATAR_COLOURS)]
            ring = c.create_oval(x - sd / 2 - 3, y - sd / 2 - 3, x + sd / 2 + 3, y + sd / 2 + 3,
                                 outline=BORDER, width=max(2, int(2 * sk)))
            pic = small_avatar(name, sd)
            images.append(pic)
            c.create_oval(x - sd / 2, y - sd / 2, x + sd / 2, y + sd / 2, outline="",
                          fill=mix(CARD, colour, 0.35) if pic else colour)
            if pic:
                c.create_image(x, y, image=pic)
            else:
                c.create_text(x, y, text=name[:1].upper(), fill="white",
                              font=("Segoe UI", 11, "bold"))
            c.create_text(x, y + sd / 2 + int(12 * sk), text=name[:9], fill=FAINT,
                          font=("Segoe UI", 8))
            chips[name] = ring
    c.images = images
    bar_w, bar_y = min(int(220 * sk), w * 0.6), h - int(70 * sk)
    bar_track = c.create_line(cx - bar_w / 2, bar_y, cx + bar_w / 2, bar_y,
                              fill=mix(BG, BORDER, 0.8), width=max(3, int(4 * sk)),
                              capstyle="round")
    bar = c.create_line(cx - bar_w / 2, bar_y, cx - bar_w / 2 + 1, bar_y, fill=tone,
                        width=max(3, int(4 * sk)), capstyle="round")
    if group:  # the group can still be stopped while it launches
        group_name = title.replace("Launching ", "", 1)
        bw, bh = int(96 * sk), int(32 * sk)
        stop_bg = rounded_rect(c, cx - bw / 2, h - int(46 * sk) - bh / 2, cx + bw / 2,
                               h - int(46 * sk) + bh / 2, int(10 * sk), fill=BORDER, outline="",
                               tags="stop")
        c.create_text(cx, h - int(46 * sk), text="■  Stop", fill=TEXT_2,
                      font=("Segoe UI", 9, "bold"), tags="stop")

        def stop(_e=None):
            mine.stopped = True
            if sequence.get("group") == group_name:
                play_group(group_name)  # stops the launch sequence

        c.tag_bind("stop", "<Enter>", lambda e: (c.configure(cursor="hand2"),
                                                 fade_colour(c, stop_bg, RED)))
        c.tag_bind("stop", "<Leave>", lambda e: (c.configure(cursor=""),
                                                 fade_colour(c, stop_bg, BORDER)))
        c.tag_bind("stop", "<Button-1>", stop)
        bar_y = h - int(84 * sk)
        c.coords(bar_track, cx - bar_w / 2, bar_y, cx + bar_w / 2, bar_y)
    start = time.time()
    began = {}  # account -> when it started launching
    view = {"bar": 0.0, "done_at": None}

    def frame():
        if mine is not overlay or not mine.winfo_exists():
            return
        now = time.time()
        states_now = {k: account_launch_state(k) for k in accounts}
        progress = 0.0
        for k, st in states_now.items():
            if st == "game":
                progress += 1
            elif st == "launching":
                began.setdefault(k, now)
                progress += min(0.85, 0.12 + (now - began[k]) / 30)
        progress /= len(accounts)
        in_game_count = sum(st == "game" for st in states_now.values())
        everyone = in_game_count == len(accounts)
        busy = any(st == "launching" for st in states_now.values()) or (
            group and sequence.get("group") == title.replace("Launching ", "", 1))
        if everyone and view["done_at"] is None:
            view["done_at"] = now
        finished = view["done_at"] is not None and now - view["done_at"] > 0.8
        gave_up = (not busy and not everyone and now - start > 6) or now - start > 150
        stopped = getattr(mine, "stopped", False)
        if finished or gave_up or stopped:
            mine.destroy()
            if stopped:
                status.set(f"Stopped {title.replace('Launching ', '', 1)}.")
            elif group:
                pass  # the group's own message ("all N launched") stays
            elif gave_up and not everyone:
                status.set("Roblox did not start. Try Play again.")
            else:
                status.set("Keep this window open while you play.")
            return
        # visuals
        view["bar"] += ((1.0 if everyone else progress) - view["bar"]) * 0.12
        c.coords(bar, cx - bar_w / 2, bar_y, cx - bar_w / 2 + max(1, bar_w * view["bar"]), bar_y)
        spin = (now - start) * (420 if everyone else 300)
        c.itemconfigure(arc_a, start=90 - spin, extent=60 + 40 * math.sin(spin / 90),
                        outline=GREEN if everyone else tone)
        c.itemconfigure(arc_b, start=270 - spin * 0.8)
        breathe = 0.5 + 0.5 * math.sin((now - start) * 4)
        c.itemconfigure(core, fill=mix(core_fill, lighten(core_fill, 30), breathe * 0.25))
        if group and icon["path"] and not icon["shown"]:
            icon["shown"] = True
            try:
                side = int(r * 1.7)
                pic = fit_picture(tk.PhotoImage(file=str(icon["path"])), side)
                round_corners(pic, int(pic.width() * 0.22))
                images.append(pic)
                c.delete("group_tile")  # the breathing tile is gone; the icon stays still
                c.create_image(cx, cy, image=pic)
            except tk.TclError:
                pass
        if group:
            for k, ring in chips.items():
                st = states_now.get(k)
                colour = GREEN if st == "game" else ACCENT if st == "launching" else BORDER
                if st == "launching":
                    colour = mix(mix(BG, ACCENT, 0.4), ACCENT, breathe)
                c.itemconfigure(ring, outline=colour)
            launching = [k for k, st in states_now.items() if st == "launching"]
            txt = (f"All {len(accounts)} in game!" if everyone else
                   f"{in_game_count} of {len(accounts)} in game"
                   + (f"  ·  starting {launching[0]}" if launching else ""))
        else:
            st = states_now[single]
            process = processes.get(single)
            txt = ("In game!" if st == "game" else
                   "Opening Roblox..." if process and process.poll() is None else
                   "Starting the game...")
        c.itemconfigure(sub, text=txt, fill=GREEN if everyone else MUTED)
        if everyone:
            c.itemconfigure(title_id, text="Have fun!" if not group else title.replace(
                "Launching", "Playing", 1))
        root.after(16, frame)

    frame()


def start_overlay(name="", seconds_total=7, title_text=None, subtitle_text=None):
    """Loading screen over the window: account avatar with spinning rings and progress."""
    global overlay
    if name and not title_text:
        launch_screen([name], f"Launching {name}")
        return
    if overlay:
        overlay.destroy()
    sk = root.winfo_fpixels("1i") / 96
    w, h = max(root.winfo_width(), 300), max(root.winfo_height(), 300)
    c = tk.Canvas(root, bg=BG, highlightthickness=0, cursor="hand2")
    c.place(x=0, y=0, relwidth=1, relheight=1)
    overlay = mine = c
    closing = bool(title_text) and not name
    tone = RED if closing else (AVATAR_COLOURS[sum(map(ord, name)) % len(AVATAR_COLOURS)]
                                if name else ACCENT)
    cx, cy = w / 2, h * 0.42
    for i in range(30, 0, -1):  # glow in the account's colour
        t = i / 30
        rx, ry = w * 0.75 * t, h * 0.42 * t
        c.create_oval(cx - rx, cy - ry, cx + rx, cy + ry, outline="",
                      fill=mix(BG, mix(tone, GRAD_B, t), 0.2 * (1 - t) ** 1.5))
    d = int(92 * sk)
    ring_r = d * 0.78
    c.create_oval(cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r,
                  outline=mix(BG, BORDER, 0.7), width=max(2, int(2 * sk)))
    arc_a = c.create_arc(cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r, start=90,
                         extent=70, style="arc", outline=tone, width=max(3, int(3 * sk)))
    arc_b = c.create_arc(cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r, start=270,
                         extent=40, style="arc", outline=GRAD_B, width=max(3, int(3 * sk)))
    image = small_avatar(name, d) if name else None
    c.image = image
    r = d / 2
    core = c.create_oval(cx - r, cy - r, cx + r, cy + r, outline="",
                         fill=mix(CARD, tone, 0.35) if image else tone)
    if image:
        c.create_image(cx, cy, image=image)
    else:
        c.create_text(cx, cy, text="⏻" if closing else (name[:1].upper() or "M"), fill="white",
                      font=("Segoe UI Symbol" if closing else "Segoe UI", 26, "bold"))
    title = title_text or (f"Launching {name}" if name else "Launching")
    c.create_text(cx, cy + ring_r + int(38 * sk), text=title, fill=TEXT,
                  font=("Segoe UI", 16, "bold"))
    steps = ([subtitle_text] if subtitle_text else
             ["Opening Roblox...", "Signing in...", "Joining the game...", "Almost there..."])
    sub = c.create_text(cx, cy + ring_r + int(66 * sk), text=steps[0], fill=MUTED,
                        font=("Segoe UI", 10))
    bar_w, bar_y = min(int(220 * sk), w * 0.6), h - int(70 * sk)
    c.create_line(cx - bar_w / 2, bar_y, cx + bar_w / 2, bar_y, fill=mix(BG, BORDER, 0.8),
                  width=max(3, int(4 * sk)), capstyle="round")
    bar = c.create_line(cx - bar_w / 2, bar_y, cx - bar_w / 2 + 1, bar_y, fill=tone,
                        width=max(3, int(4 * sk)), capstyle="round")
    if not closing:
        c.create_text(cx, h - int(22 * sk), fill=mix(BG, FAINT, 0.6), font=("Segoe UI", 8),
                      text="Click to hide")
        c.bind("<Button-1>", lambda e: setattr(mine, "skip", True))
    start = time.time()

    def frame():
        if mine is not overlay or not mine.winfo_exists():
            return
        t = (time.time() - start) / seconds_total
        if t >= 1 or getattr(mine, "skip", False):
            mine.destroy()
            status.set("Keep this window open while you play.")
            return
        spin = (time.time() - start) * 300
        c.itemconfigure(arc_a, start=90 - spin, extent=60 + 40 * math.sin(spin / 90))
        c.itemconfigure(arc_b, start=270 - spin * 0.8)
        breathe = 0.5 + 0.5 * math.sin((time.time() - start) * 4)
        c.itemconfigure(core, fill=mix(mix(CARD, tone, 0.35) if image else tone,
                                       lighten(tone, 30), breathe * 0.25))
        c.coords(bar, cx - bar_w / 2, bar_y,
                 cx - bar_w / 2 + max(1, bar_w * (1 - (1 - min(1, t)) ** 2)), bar_y)
        c.itemconfigure(sub, text=steps[min(len(steps) - 1, int(t * len(steps)))])
        root.after(16, frame)

    frame()


def welcome_screen(seconds_total=2.6):
    """Animated start screen: glow, logo with a spinning ring, greeting and a progress bar."""
    global overlay
    if overlay:
        overlay.destroy()
    sk = root.winfo_fpixels("1i") / 96
    root.update_idletasks()
    w, h = root.winfo_width(), root.winfo_height()
    if w < 50 or h < 50:  # window not shown yet: use its planned size
        size = re.match(r"(\d+)x(\d+)", root.geometry())
        w, h = (int(size.group(1)), int(size.group(2))) if size else (490, 700)
        if w < 50 or h < 50:
            w, h = int(490 * sk), int(700 * sk)
    c = tk.Canvas(root, bg=BG, highlightthickness=0, cursor="hand2")
    c.place(x=0, y=0, relwidth=1, relheight=1)
    overlay = mine = c
    cx, cy = w / 2, h * 0.42

    # soft glow in the theme colours behind the logo (drawn once)
    for i in range(30, 0, -1):
        t = i / 30
        rx, ry = w * 0.75 * t, h * 0.42 * t
        glow = mix(GRAD_A, GRAD_B, t)
        c.create_oval(cx - rx, cy - ry, cx + rx, cy + ry, outline="",
                      fill=mix(BG, glow, 0.2 * (1 - t) ** 1.5))
    tile = int(84 * sk)
    ring_r = tile * 0.86
    ring_bg = c.create_oval(cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r,
                            outline=mix(BG, BORDER, 0.7), width=max(2, int(2 * sk)))
    arc_a = c.create_arc(cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r, start=90,
                         extent=70, style="arc", outline=GRAD_A, width=max(3, int(3 * sk)))
    arc_b = c.create_arc(cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r, start=270,
                         extent=40, style="arc", outline=GRAD_B, width=max(3, int(3 * sk)))
    c.logos = logo_picture(tile, BG, fades=12)  # keep the references
    logo = c.create_image(cx, cy, image=c.logos[0])

    greeting = c.create_text(cx, cy + ring_r + int(40 * sk), text=f"Welcome back, {user_name()}",
                             fill=BG, font=("Segoe UI", 18, "bold"))
    pc = os.environ.get("COMPUTERNAME", "this PC")
    sub = c.create_text(cx, cy + ring_r + int(70 * sk), fill=BG, font=("Segoe UI", 10),
                        text=f"Multi Roblox v{VERSION}  •  {pc}")
    bar_w, bar_y = min(int(220 * sk), w * 0.6), h - int(70 * sk)
    c.create_line(cx - bar_w / 2, bar_y, cx + bar_w / 2, bar_y, fill=mix(BG, BORDER, 0.8),
                  width=max(3, int(4 * sk)), capstyle="round")
    bar = c.create_line(cx - bar_w / 2, bar_y, cx - bar_w / 2 + 1, bar_y, fill=ACCENT,
                        width=max(3, int(4 * sk)), capstyle="round")
    step_text = c.create_text(cx, bar_y + int(20 * sk), fill=FAINT, font=("Segoe UI", 9),
                              text="Starting...")
    c.create_text(cx, h - int(22 * sk), fill=mix(BG, FAINT, 0.6), font=("Segoe UI", 8),
                  text="Click to skip")
    steps = ["Starting...", "Loading your accounts...", "Checking games...", "Ready"]
    start = time.time()
    c.bind("<Button-1>", lambda e: setattr(mine, "skip", True))

    def ease(t):
        return 1 - (1 - min(1.0, max(0.0, t))) ** 3

    def frame():
        if mine is not overlay or not mine.winfo_exists():
            return
        t = (time.time() - start) / seconds_total
        if t >= 1 or getattr(mine, "skip", False):
            mine.destroy()
            status.set("Keep this window open while you play.")
            return
        # the logo fades in while it rises a little, the ring spins
        k = ease(t * 3)
        c.itemconfigure(logo, image=c.logos[min(len(c.logos) - 1, int(k * len(c.logos)))])
        c.coords(logo, cx, cy + int(10 * sk) * (1 - k))
        spin = (time.time() - start) * 300
        c.itemconfigure(arc_a, start=90 - spin, extent=60 + 40 * math.sin(spin / 90))
        c.itemconfigure(arc_b, start=270 - spin * 0.8)
        # text fades in, one after the other
        c.itemconfigure(greeting, fill=mix(BG, TEXT, ease(t * 2.6 - 0.35)))
        c.itemconfigure(sub, fill=mix(BG, MUTED, ease(t * 2.6 - 0.6)))
        c.coords(bar, cx - bar_w / 2, bar_y, cx - bar_w / 2 + max(1, bar_w * ease(t * 1.05)),
                 bar_y)
        c.itemconfigure(step_text, text=steps[min(len(steps) - 1, int(t * len(steps)))])
        root.after(16, frame)

    frame()


def rounded_points(x1, y1, x2, y2, r):
    """Corner points of a rounded rectangle (same shape as rounded_rect)."""
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    points = []
    for cx, cy, start in ((x2 - r, y1 + r, -90), (x2 - r, y2 - r, 0),
                          (x1 + r, y2 - r, 90), (x1 + r, y1 + r, 180)):
        for i in range(13):
            angle = math.radians(start + i * 7.5)
            points += (cx + r * math.cos(angle), cy + r * math.sin(angle))
    return points


def button(parent, txt, colour, action, width_px=100, height_px=36, hover=None, disabled=False,
           round_=None):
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
    bg_id = rounded_rect(c, 1, 1, w - 1, h - 1, min(h // 2, int((round_ or 10) * sk)),
                         fill=colour, outline="")
    c.create_text(w // 2, h // 2, text=txt, fill="white", font=font)
    c.bind("<Enter>", lambda e: fade_colour(c, bg_id, hover or lighten(colour)))
    c.bind("<Leave>", lambda e: fade_colour(c, bg_id, colour))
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
    old.bind("<Enter>", lambda e: fade_colour(old, bg_id, lighten(colour)))
    old.bind("<Leave>", lambda e: fade_colour(old, bg_id, colour))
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
        url = "https://www.roblox.com/home"  # empty field: pick the game on the website
    elif re.fullmatch(r"[0-9]+", game):
        url = f"https://www.roblox.com/games/{game}"
    elif game.startswith("https://www.roblox.com/"):
        url = game  # e.g. a private server link
    else:
        notice("That is not a game", "Enter a game ID or a link that starts with "
               "https://www.roblox.com/")
        return
    open_account(name, url)


def remove_account(name):
    def remove():
        try:
            shutil.rmtree(ACCOUNTS / name)
        except OSError:
            notice(f"{name} is still in use", "Close this account's Roblox window first.")
        refresh()

    confirm(f"Remove {name}?", "Its saved login is deleted from this PC. The Roblox account "
            "itself is not touched.", "Remove", remove)


def add_account():
    """Add-account dialog, then log in."""
    dialog = Window(root, bg=BG, padx=24, pady=22)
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
launched_by = {}  # account -> name of the group that started it (missing: started on its own)
foreign = set()     # games not started from this app
recently_lost = {}  # account -> time its game ended (Roblox may reopen it by itself)
tracker_seen = {}   # account -> last known time its window started a game
first_seen = {}     # process id -> when it was first seen
game_started = {}   # process id -> when it was linked to an account
foreign_with_window = set()  # games not from this app (with a window, unlike the tray helper)


def game_log(text):
    """Short diagnostic log of game tracking. Never contains tickets or cookies."""
    try:
        file_path = DATA_DIR / "games.log"
        if file_path.exists() and file_path.stat().st_size > 200_000:
            file_path.replace(DATA_DIR / "games.old.log")
        with open(file_path, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text + "\n")
    except OSError:
        pass


def describe_command(command):
    """Safe summary of a Roblox command line: flag names, tracker id and place id only."""
    if not command:
        return "cmd=?"
    flags = sorted(set(re.findall(r"(?:^|\s)(--?[A-Za-z][A-Za-z-]*)", command)))
    tracker = re.search(r"browsertrackerid[=:%3Dd]*(\d{6,})", command, re.I)
    place = re.search(r"placeid[=:%3Dd]*(\d+)", command, re.I)
    return (f"flags={','.join(flags)} tracker={tracker.group(1) if tracker else '-'} "
            f"place={place.group(1) if place else '-'} len={len(command)}")


# ---------- Auto rejoin (add-on): a game that ends by itself is started again
REJOIN_DELAY = 15        # seconds to wait before the game is started again
REJOIN_TRIES = 5         # at most this many tries ...
REJOIN_WINDOW = 600      # ... within this many seconds, per account
exit_handles = {}        # Roblox process id -> Windows handle (to read the exit code later)
intentional = set()      # process ids that were closed on purpose from this app
rejoin_due = {}          # account -> when to start its game again
rejoin_times = {}        # account -> times of the recent tries


def watch_exit(pid):
    """Keeps a handle to the process, so its exit code can be read after it ended."""
    if pid in exit_handles or not settings.get("autorejoin_enabled"):
        return
    try:
        k32 = ctypes.windll.kernel32
        k32.OpenProcess.restype = wintypes.HANDLE
        handle = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if handle:
            exit_handles[pid] = handle
    except Exception:
        pass


def read_exit_code(pid):
    """Exit code of an ended process, or None when it cannot be read."""
    handle = exit_handles.pop(pid, None)
    if not handle:
        return None
    try:
        k32 = ctypes.windll.kernel32
        code = wintypes.DWORD()
        ok = k32.GetExitCodeProcess(handle, ctypes.byref(code))
        k32.CloseHandle(handle)
        return code.value if ok and code.value != 259 else None  # 259 = still running
    except Exception:
        return None


def game_ended(pid, account):
    """A game of this account is gone: plan a rejoin if it ended by itself."""
    code = read_exit_code(pid)
    on_purpose = pid in intentional
    intentional.discard(pid)
    game_log(f"exit pid={pid} account={account} code={code} on_purpose={on_purpose}")
    if not settings.get("autorejoin_enabled") or on_purpose:
        return
    if code in (None, 0):
        return  # left the game / closed the window normally: do not come back
    url = settings.get("last_games", {}).get(account, "")
    if not url or browsing(url):
        return  # no game to go back to
    rejoin_due[account] = time.time() + REJOIN_DELAY
    status.set(f"{account}: the game ended. Rejoining in {REJOIN_DELAY} s...")


def process_rejoin():
    """Starts the games that are due (called every 1.5 s)."""
    if not rejoin_due:
        return
    now = time.time()
    for account in [a for a, t in rejoin_due.items() if now >= t]:
        del rejoin_due[account]
        if not settings.get("autorejoin_enabled") or account in in_game.values() \
                or account in pending:
            continue
        window = processes.get(account)
        if window and window.poll() is None:
            continue  # its window is open: the person is doing something there
        times = [t for t in rejoin_times.get(account, []) if now - t < REJOIN_WINDOW]
        if len(times) >= REJOIN_TRIES:
            rejoin_times[account] = times
            status.set(f"{account}: auto rejoin stopped after {REJOIN_TRIES} tries in "
                       f"{REJOIN_WINDOW // 60} minutes.")
            game_log(f"rejoin gave up account={account}")
            continue
        times.append(now)
        rejoin_times[account] = times
        url = settings.get("last_games", {}).get(account, "")
        if url and not browsing(url) and open_account(account, url, quiet=True,
                                                      group=launched_by.get(account)):
            status.set(f"{account}: rejoining the game (try {len(times)} of {REJOIN_TRIES})...")
            game_log(f"rejoin account={account} try={len(times)}")


def assign_games():
    """Links newly started Roblox processes to the account that launched them."""
    now = time.time()
    for k in [k for k, t in pending.items() if now - t > 180]:
        del pending[k]
    pids = [p for p, _ in games["list"]]
    for p in list(first_seen):
        if p not in pids:
            del first_seen[p]
    for p in list(in_game):
        if p not in pids:
            account = in_game.pop(p)
            game_ended(p, account)
            if account not in in_game.values():
                recently_lost[account] = now
            started = game_started.pop(p, 0)
            game_log(f"ended pid={p} account={account} after {int(now - started)}s")
            if started and now - started < 20:
                status.set(f"{account}: Roblox closed the game right after it started. "
                           "If it keeps happening, close all Roblox games and try again.")
    for k in [k for k, t in recently_lost.items() if now - t > 180 or k in in_game.values()]:
        del recently_lost[k]
    foreign.intersection_update(pids)
    foreign_with_window.intersection_update(pids)
    trackers = {}
    for f in ACCOUNTS.glob("*/tracker.txt"):
        try:
            trackers[f.read_text().strip()] = f.parent.name
            changed = f.stat().st_mtime
        except OSError:
            continue
        account = f.parent.name
        seen = tracker_seen.setdefault(account, changed)
        if changed > seen:  # a game was just started from this account's window
            tracker_seen[account] = changed
            if account not in in_game.values():
                pending[account] = now
                fast_monitor.set()
    for p in pids:
        command = games.get("cmd", {}).get(p, "")
        for index, account in trackers.items():
            if index and re.search(rf"(?<!\d){index}(?!\d)", command):
                if in_game.get(p) != account:
                    in_game[p] = account
                    game_started.setdefault(p, now)
                    foreign.discard(p)
                    pending.pop(account, None)
                    game_log(f"matched pid={p} account={account} by tracker")
                break
    waiting = [p for p in pids if p not in in_game and p not in foreign]
    try:
        windowed = pids_with_windows(set(waiting)) if waiting else set()
    except Exception:
        windowed = set(waiting)
    for p in pids:
        if p in in_game or p in foreign:
            continue
        first_seen.setdefault(p, now)
        if p not in windowed:
            if now - first_seen[p] < 60:
                continue  # a starting game gets its window within seconds: decide later
            foreign.add(p)  # still no window: Roblox's tray helper, not a game
            game_log(f"new pid={p} no window (Roblox tray helper)")
            continue
        command = games.get("cmd", {}).get(p, "")
        if pending:
            account = min(pending, key=pending.get)  # oldest launch first
            in_game[p] = account
            game_started[p] = now
            watch_exit(p)
            del pending[account]
            game_log(f"new pid={p} account={account} (launch order) {describe_command(command)}")
        elif recently_lost and not re.search(r"browsertrackerid", command, re.I):
            # Roblox reopened a game by itself (e.g. Reconnect): give it back to that account
            account = max(recently_lost, key=recently_lost.get)
            in_game[p] = account
            game_started[p] = now
            watch_exit(p)
            del recently_lost[account]
            game_log(f"new pid={p} account={account} (reopened) {describe_command(command)}")
        else:
            foreign.add(p)
            foreign_with_window.add(p)
            game_log(f"new pid={p} not from this app {describe_command(command)}")


def account_state(name):
    if name in in_game.values():
        return "In game", GREEN
    process = processes.get(name)
    if name in pending:
        return "Launching...", ACCENT
    if process and process.poll() is None:
        return "In launcher", VIOLET  # the Roblox website is open, no game started yet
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
                if memory.get("tile"):  # group tile: one wide button
                    width_px = memory["width"] / (root.winfo_fpixels("1i") / 96)
                    look = {"start": ("■  Stop", RED, lambda n=name: play_group(n), False),
                            "idle": ("▶  Play all", GREEN, lambda n=name: play_group(n), False),
                            "game": ("⏻  Kill", RED, lambda n=name: kill_group(n), False),
                            "closing": ("Closing...", BORDER, None, True)}[state_name]
                    button(slot, look[0], look[1], look[2], width_px=width_px, height_px=36,
                           disabled=look[3]).pack()
                elif state_name == "start":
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
            if colour == MUTED:
                ring_pulse.pop(name, None)
            else:
                ring_pulse[name] = colour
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
    visible = ui_visible()
    if visible:
        show_states()
    sync_minimized()
    process_rejoin()
    root.after(1500 if visible else 3000, refresh_states)


# ---------- Groups: launch several accounts one after another
sequence = {}  # running group launch


def play_group(group_name, url_override=None):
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
    url = url_override or game_url(group.get("game", "") or game_field.get())
    if not accounts:
        notice("This group is empty", "Edit the group and turn on the accounts you want in it.")
        return
    if url is None:
        notice("The group's game is not valid", "Edit the group and enter a game ID or a Roblox link.")
        return
    sequence.update(group=group_name, queue=accounts, url=url, number=0,
                     delay=max(0, int(group.get("delay", 5))), state="start")
    fast_monitor.set()
    refresh()
    group_step()
    if not all(k in in_game.values() for k in accounts):
        launch_screen(accounts, f"Launching {group_name}", group=True,
                      game=group.get("game", "") or game_field.get())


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
        if not open_account(account, sequence["url"], quiet=True, group=sequence["group"]):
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
    """Page to create or edit a group."""
    sk = root.winfo_fpixels("1i") / 96
    group_data = settings["groups"].get(old_name, {}) if old_name else {}
    d = Window(root, bg=BG, padx=int(18 * sk), pady=int(18 * sk))
    d.title("Edit group" if old_name else "New group")
    d.resizable(False, False)
    d.transient(root)
    # Save / Cancel stay at the bottom; the rest scrolls if there are many accounts
    bottom_row = tk.Frame(d, bg=BG)
    bottom_row.pack(side="bottom", fill="x", pady=(12, 0))
    scroller = tk.Canvas(d, bg=BG, highlightthickness=0)
    scroller.pack(side="left", fill="both", expand=True)
    o = tk.Frame(scroller, bg=BG)
    content_id = scroller.create_window(0, 0, window=o, anchor="nw")

    def fit_content(e):
        w = min(e.width, int(560 * sk))
        scroller.itemconfigure(content_id, width=w)
        scroller.coords(content_id, (e.width - w) // 2, 0)

    scroller.bind("<Configure>", fit_content)
    o.bind("<Configure>", lambda e: scroller.configure(scrollregion=(0, 0, e.width, e.height)))
    d.bind("<MouseWheel>", lambda e: wheel_scroll(scroller, e))

    def wrap_to(label, frame):
        label.configure(wraplength=int(90 * sk))
        frame.bind("<Configure>", lambda e: label.configure(wraplength=max(int(90 * sk), e.width)),
                   add="+")

    # heading
    head = tk.Frame(o, bg=BG)
    head.pack(fill="x", pady=(0, 6))
    picture = icon_picture("arrange", int(44 * sk), BG, 1.0)
    logo = tk.Label(head, image=picture, bg=BG, bd=0)
    logo.picture = picture  # keep a reference
    logo.pack(side="left")
    titles = tk.Frame(head, bg=BG)
    titles.pack(side="left", padx=(14, 0))
    tk.Label(titles, text="Edit group" if old_name else "New group", bg=BG, fg=TEXT,
             font=("Segoe UI", 17, "bold")).pack(anchor="w")
    tk.Label(titles, text="Accounts launch one by one, in the order you set.", bg=BG, fg=MUTED,
             font=("Segoe UI", 9)).pack(anchor="w")

    def section(title_text, glyph, colour=None):
        h = tk.Frame(o, bg=BG)
        h.pack(anchor="w", pady=(16, 6))
        tk.Label(h, text=glyph, bg=BG, fg=colour or ACCENT,
                 font=("Segoe UI Symbol", 10, "bold")).pack(side="left")
        tk.Label(h, text=title_text, bg=BG, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(
            side="left", padx=(6, 0))
        c, box = panel(o, 340, padx=18, pady=14, radius=26)
        c.pack(fill="x")
        return box

    def labelled(box, title_text, note=None, first=False):
        row_ = tk.Frame(box, bg=CARD)
        row_.pack(fill="x", pady=(0 if first else int(12 * sk), int(5 * sk)))
        tk.Label(row_, text=title_text, bg=CARD, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(
            side="left")
        if note:
            tk.Label(row_, text=note, bg=CARD, fg=FAINT, font=("Segoe UI", 8)).pack(
                side="left", padx=(8, 0), pady=(2, 0))
        return row_

    def field(parent, placeholder, width=None):
        f = Field(parent, placeholder, width=width)
        f.configure(bg=BG)
        f._radius = 16
        return f

    # details
    details = section("DETAILS", "✎")
    labelled(details, "Name", first=True)
    f_name = field(details, "e.g. AFK farm", width=34)
    if old_name:
        f_name._focus_in()
        f_name.insert(0, old_name)
    f_name.pack(fill="x", ipady=5)
    labelled(details, "Game", "empty = use the Join a game field")
    f_game = field(details, "Game ID or private server link")
    if group_data.get("game"):
        f_game._focus_in()
        f_game.insert(0, group_data["game"])
    f_game.pack(fill="x", ipady=5)
    delay_row = tk.Frame(details, bg=CARD)
    delay_row.pack(fill="x", pady=(int(14 * sk), 0))
    tk.Label(delay_row, text="Delay between accounts", bg=CARD, fg=TEXT,
             font=("Segoe UI", 10, "bold")).pack(side="left")
    tk.Label(delay_row, text="seconds", bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(
        side="right", padx=(8, 0))
    f_delay = field(delay_row, "5", width=5)
    if "delay" in group_data:
        f_delay._focus_in()
        f_delay.insert(0, str(group_data["delay"]))
    f_delay.pack(side="right", ipady=3)

    # accounts
    box = section("ACCOUNTS", "☺")
    accounts = ordered_accounts()
    chosen = [k for k in group_data.get("accounts", []) if k in accounts]  # = launch order
    main_pick = {"k": group_data.get("main") if group_data.get("main") in chosen else None}
    rows_box = tk.Frame(box, bg=CARD)
    rows_box.pack(fill="x")

    def avatar_dot(parent, k, size, on):
        c = tk.Canvas(parent, width=size, height=size, bg=CARD, highlightthickness=0)
        picture_ = small_avatar(k, size - 2)
        colour = account_colour(k)
        c.create_oval(0, 0, size - 1, size - 1, outline="",
                      fill=mix(CARD, colour, 0.4 if picture_ else (1.0 if on else 0.35)))
        if picture_:
            c.create_image(size // 2, size // 2, image=picture_)
            c.picture = picture_
        else:
            c.create_text(size // 2, size // 2, text=k[:1].upper(), fill="white",
                          font=("Segoe UI", 10, "bold"))
        return c

    def order_badge(parent, number):
        size = int(22 * sk)
        c = tk.Canvas(parent, width=size, height=size, bg=CARD, highlightthickness=0)
        c.create_oval(0, 0, size - 1, size - 1, fill=ACCENT, outline="")
        c.create_text(size // 2, size // 2, text=str(number), fill="white",
                      font=("Segoe UI", 8, "bold"))
        return c

    def draw_accounts():
        for w in rows_box.winfo_children():
            w.destroy()
        if not accounts:
            tk.Label(rows_box, text="Add accounts first.", bg=CARD, fg=MUTED).pack(pady=8)
            return
        # chosen accounts first (in launch order), then the rest
        for i, k in enumerate(chosen + [k for k in accounts if k not in chosen]):
            if i:
                tk.Frame(rows_box, bg=mix(CARD, BORDER, 0.8), height=1).pack(fill="x")
            row_frame = tk.Frame(rows_box, bg=CARD)
            row_frame.pack(fill="x", pady=int(7 * sk))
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
                       toggle_main, width_px=70, height_px=28, round_=14).pack(
                    side="right", padx=(0, 10))
                button(row_frame, "▼", BORDER, lambda f=move: f(o=1), width_px=28, height_px=28,
                       round_=14).pack(side="right", padx=(0, 4))
                button(row_frame, "▲", BORDER, lambda f=move: f(o=-1), width_px=28, height_px=28,
                       round_=14).pack(side="right", padx=(0, 4))
                order_badge(row_frame, index + 1).pack(side="left", padx=(0, 8))
            avatar_dot(row_frame, k, int(30 * sk), on).pack(side="left", padx=(0, 9))
            tk.Label(row_frame, text=k, bg=CARD, fg=TEXT if on else MUTED,
                     font=("Segoe UI", 10, "bold")).pack(side="left")

    draw_accounts()
    tint = mix(CARD, ACCENT, 0.1)
    hint_box, hint = tint_box(box, tint, outline=mix(CARD, ACCENT, 0.25), radius=14, padx=12, pady=8)
    hint_box.pack(fill="x", pady=(int(10 * sk), 0))
    hint_label = tk.Label(hint, text="▲ ▼ change the launch order, also the order on the screen.   "
                          "★ Main marks the main account: it gets the big window after Play all.",
                          bg=tint, fg=TEXT_2, font=("Segoe UI", 8), justify="left", anchor="w")
    hint_label.pack(fill="x")
    wrap_to(hint_label, hint)

    err = tk.Label(bottom_row, text="", bg=BG, fg=RED, font=("Segoe UI", 9), justify="left")
    err.pack(side="left")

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

    button(bottom_row, "Save", ACCENT, save, width_px=100, height_px=38, round_=19).pack(side="right")
    button(bottom_row, "Cancel", BORDER, d.destroy, width_px=90, height_px=38, round_=19).pack(
        side="right", padx=8)
    d.bind("<Escape>", lambda e: d.destroy())
    d.bind("<Return>", save)
    d.update_idletasks()
    dark_title_bar(d)
    d.grab_set()
    f_name.focus_set()


def remove_group(name):
    def remove():
        settings["groups"].pop(name, None)
        save_settings(settings)
        refresh()

    confirm(f"Delete {name}?", "Only the group is deleted. Its accounts stay.", "Delete", remove)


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


picture_cache = {}


def fit_picture(image, size, cover=False):
    """Scales a picture to about size pixels: Tk only zooms/shrinks by whole numbers, so
    the closest fraction (zoom a, then shrink b) is used: not bigger than size, or with
    cover=True not smaller (for pictures that get cropped)."""
    w = image.width()
    if w <= size + 1:
        return image  # never blown up: that would look blocky
    best = None
    for b in range(1, 25):  # 512 px icons must shrink to about 36 px: more than 12x
        for a in range(1, 5):
            out = w * a / b
            if out >= w:
                continue
            fits = out >= size if cover else out <= size + 1
            if fits and (best is None or abs(out - size) < abs(best[0] - size)):
                best = (out, a, b)
    if best is None:
        return image
    _, a, b = best
    if a > 1:
        image = image.zoom(a)
    if b > 1:
        image = image.subsample(b)
    return image


def cached_picture(path, size, shape="circle"):
    """Loads a PNG once, shrinks it to fit size and rounds it (circle or rounded square)."""
    try:
        key = (str(path), path.stat().st_mtime, int(size), shape)
    except OSError:
        return None
    if key not in picture_cache:
        try:
            image = fit_picture(tk.PhotoImage(file=str(path)), size)
            if shape == "circle":
                round_picture(image)
            else:
                round_corners(image, int(image.width() * 0.24))
            picture_cache[key] = image
        except tk.TclError:
            picture_cache[key] = None
    return picture_cache[key]


game_icon_requests = set()


def group_game_icon(game, size):
    """The group's game icon if it is already downloaded; otherwise starts the download."""
    m = re.match(r"([0-9]+)", place_id(game) or "")
    if not m:
        return None
    file_path = GAME_ICONS / f"{m.group(1)}_512.png"
    old_small = GAME_ICONS / f"{m.group(1)}.png"  # from 1.0.6 test builds
    if file_path.exists() or old_small.exists():
        if not file_path.exists() and m.group(1) not in game_icon_requests:
            game_icon_requests.add(m.group(1))  # get the sharper one in the background
            threading.Thread(target=lambda: game_icon(game) and avatars.update(changed=True),
                             daemon=True).start()
        return cached_picture(file_path if file_path.exists() else old_small, size, "square")
    if m.group(1) not in game_icon_requests:
        game_icon_requests.add(m.group(1))

        def download():
            if game_icon(game):
                avatars["changed"] = True  # redraws the cards with the icon

        threading.Thread(target=download, daemon=True).start()
    return None


def game_icon_path(game):
    """Downloaded icon file of the game (big one preferred), or None."""
    m = re.match(r"([0-9]+)", place_id(game) or "")
    if not m:
        return None
    for name in (f"{m.group(1)}_512.png", f"{m.group(1)}.png"):
        if (GAME_ICONS / name).exists():
            return GAME_ICONS / name
    return None


def cover_picture(path, width, height, radius, keep=False, only_cached=False):
    """The game's icon as a tile cover: fills width x height (cropped from the middle),
    darkened a little and fading into the card colour at the bottom, top corners rounded.
    Made once per size and kept."""
    try:
        key = ("cover", str(path), path.stat().st_mtime, int(width), int(height), BG, CARD, keep)
    except OSError:
        return None
    if key in picture_cache:
        return picture_cache[key]
    if only_cached:
        return None  # while the window is being resized: not made yet
    picture_cache[key] = None
    try:
        source = tk.PhotoImage(file=str(path))
        sw = source.width()
        # scale so it covers the width (only ever shrinks; a small icon stays as large as it is)
        if sw > width:
            source = fit_picture(source, width, cover=True)
        sw, sh = source.width(), source.height()
        w, h = min(int(width), sw), min(int(height), sh)
        x0 = (sw - w) // 2
        y0 = max(0, min(sh - h, int((sh - h) * 0.35)))  # a bit above the middle
        rows = source.tk.splitlist(source.tk.call(source.name, "data", "-from", x0, y0,
                                                  x0 + w, y0 + h))
        card = [int(CARD[i:i + 2], 16) for i in (1, 3, 5)]
        shade = [int(BG[i:i + 2], 16) for i in (1, 3, 5)]
        out = []
        for y, row in enumerate(rows):
            t = y / max(1, h - 1)
            if keep:  # stays visible behind the text: much darker lower down (a scrim, so
                # the name and avatars are readable on any picture), card colour at the end
                dark = 0.08 + 0.74 * max(0.0, (t - 0.3) / 0.7) ** 1.1
                fade = 0.0 if t < 0.88 else ((t - 0.88) / 0.12) ** 1.3
            else:
                fade = 0.0 if t < 0.45 else ((t - 0.45) / 0.55) ** 1.4  # into the card colour
                dark = 0.18
            # per row: pixel = pixel * keep + add (darkening and fading, worked out once)
            keep_ = (1 - dark) * (1 - fade)
            add_r = shade[0] * dark * (1 - fade) + card[0] * fade
            add_g = shade[1] * dark * (1 - fade) + card[1] * fade
            add_b = shade[2] * dark * (1 - fade) + card[2] * fade
            pixels = []
            for px in source.tk.splitlist(row):
                v = int(px[1:7], 16)
                pixels.append("#%02x%02x%02x" % (int((v >> 16) * keep_ + add_r),
                                                 int(((v >> 8) & 255) * keep_ + add_g),
                                                 int((v & 255) * keep_ + add_b)))
            out.append("{" + " ".join(pixels) + "}")
        cover = tk.PhotoImage(width=w, height=h)
        cover.put(" ".join(out))
        for y in range(min(radius, h)):  # rounded top corners
            dy = radius - y
            cut = int(radius - math.sqrt(max(0, radius * radius - dy * dy)))
            for x in range(cut):
                cover.tk.call(cover.name, "transparency", "set", x, y, 1)
                cover.tk.call(cover.name, "transparency", "set", w - 1 - x, y, 1)
        picture_cache[key] = cover
    except (tk.TclError, ValueError):
        pass
    return picture_cache[key]


def avatar_stack(parent, names, sk, most=4):
    """Small overlapping account avatars (or first letters) for the group cards."""
    size = int(22 * sk)
    step = int(size * 0.66)
    shown = names[:most]
    extra = len(names) - len(shown)
    w = size + step * (len(shown) - 1 + (1 if extra else 0)) + 4
    c = tk.Canvas(parent, width=w, height=size + 4, bg=CARD, highlightthickness=0)
    c.images = []
    for i, k in enumerate(shown):
        x = 2 + i * step
        colour = AVATAR_COLOURS[sum(map(ord, k)) % len(AVATAR_COLOURS)]
        picture = cached_picture(ACCOUNTS / k / "avatar.png", size - 2)
        c.create_oval(x - 1, 1, x + size + 1, 3 + size, fill=CARD, outline="")
        c.create_oval(x, 2, x + size, 2 + size, outline="",
                      fill=mix(CARD, colour, 0.35) if picture else colour)
        if picture:
            c.create_image(x + size / 2, 2 + size / 2, image=picture)
            c.images.append(picture)
        else:
            c.create_text(x + size / 2, 2 + size / 2, text=k[0].upper(), fill="white",
                          font=("Segoe UI", 7, "bold"))
    if extra:
        x = 2 + len(shown) * step
        c.create_oval(x - 1, 1, x + size + 1, 3 + size, fill=CARD, outline="")
        c.create_oval(x, 2, x + size, 2 + size, fill=BORDER, outline="")
        c.create_text(x + size / 2, 2 + size / 2, text=f"+{extra}", fill=TEXT,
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
        picture = group_game_icon(g.get("game", ""), d)
        if picture:  # the game's own icon
            icon.create_image(d // 2, d // 2, image=picture)
            icon.image = picture
        else:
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
        # the avatars already show who is in the group: the text stays short
        description = (("★ " + (main if len(main) <= 10 else main[:9] + "…")) if main
                       else f"{n} account{'s' if n != 1 else ''}")
        row2 = tk.Frame(txt, bg=CARD)
        row2.pack(anchor="w", pady=(2, 0))
        avatar_stack(row2, g["accounts"], sk).pack(side="left", padx=(0, 6))
        subtitle = tk.Label(row2, text=description, bg=CARD, fg=MUTED, font=("Segoe UI", 9),
                            anchor="w")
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
# "wall" time = real time with at least one account in a game. Accounts that play together
# (a group) count once here, while each account still keeps its own time.
stats.setdefault("wall_days", {})
# time per "source": a group counts as one (from its first game until its last one closes),
# an account started on its own counts as itself
stats.setdefault("src_days", {})
if "src_total" not in stats:
    stats["src_total"] = dict(stats["total"])


def merge_old_hours_into_groups():
    """One time: the hours saved before groups were counted belong to the accounts that played
    together. For every group, the account with the most hours gives its time to the group
    and the other accounts of that group are set to zero (the real time was the same)."""
    claimed = set()
    groups = []
    for group_name, group in settings.get("groups", {}).items():
        members = [a for a in group.get("accounts", []) if a not in claimed]
        if len(members) >= 2:
            groups.append(("group:" + group_name, members))
            claimed.update(members)
    total = stats["src_total"]
    for key, members in groups:
        total[key] = total.get(key, 0) + max(stats["total"].get(a, 0) for a in members)
        for a in members:
            total[a] = 0
    for day, accounts_ in stats["days"].items():
        if day in stats["src_days"]:
            continue
        merged = dict(accounts_)
        for key, members in groups:
            best = max((merged.get(a, 0) for a in members), default=0)
            if best:
                merged[key] = best
            for a in members:
                merged.pop(a, None)
        stats["src_days"][day] = merged
    stats["merged_groups"] = True


if not stats.get("merged_groups"):
    try:
        merge_old_hours_into_groups()
    except Exception:
        stats["merged_groups"] = True
if "wall_total" not in stats:  # older data: estimate it from the account that played most
    stats["wall_total"] = max(stats["total"].values(), default=0)
timing = {"last": time.monotonic(), "saved": time.monotonic()}


def save_stats():
    # which group started each running game: kept, so a restart of this app (an update, say)
    # does not turn a group's play time into play time of the single accounts
    stats["launched_by"] = {a: g for a, g in launched_by.items() if g}
    days = stats["days"]
    for old in sorted(days)[:-60]:  # keep the last 60 days
        del days[old]
    for old in sorted(stats["wall_days"])[:-60]:
        del stats["wall_days"][old]
    for old in sorted(stats["src_days"])[:-60]:
        del stats["src_days"][old]
    try:
        STATS_FILE.write_text(json.dumps(stats), encoding="utf-8")
    except OSError:
        pass


def count_time():
    now = time.monotonic()
    if not timing.get("restored"):
        timing["restored"] = True
        for account, group in stats.get("launched_by", {}).items():
            if isinstance(group, str) and account not in launched_by:
                launched_by[account] = group
    dt = min(now - timing["last"], 10)  # a sleeping PC does not count
    timing["last"] = now
    today = stats["days"].setdefault(time.strftime("%Y-%m-%d"), {})
    playing = set(in_game.values())
    for account in playing:
        today[account] = today.get(account, 0) + dt
        stats["total"][account] = stats["total"].get(account, 0) + dt
    sources = {("group:" + launched_by[a]) if launched_by.get(a) else a for a in playing}
    day_sources = stats["src_days"].setdefault(time.strftime("%Y-%m-%d"), {})
    for source in sources:
        day_sources[source] = day_sources.get(source, 0) + dt
        stats["src_total"][source] = stats["src_total"].get(source, 0) + dt
    if playing:  # several accounts at the same time are one stretch of real time
        day_key = time.strftime("%Y-%m-%d")
        stats["wall_days"][day_key] = stats["wall_days"].get(day_key, 0) + dt
        stats["wall_total"] += dt
    if now - timing["saved"] > 60:
        timing["saved"] = now
        save_stats()


def format_time(seconds):
    m = int(seconds // 60)
    return f"{m // 60}h {m % 60:02d}m" if m >= 60 else f"{m}m"


def wall_time(day):
    """Real time in a game on that day. Days saved before this was tracked: the account that
    played most (accounts of a group play together)."""
    if day in stats["wall_days"]:
        return stats["wall_days"][day]
    return max(stats["days"].get(day, {}).values(), default=0)


def source_label(key):
    return key[6:] if key.startswith("group:") else key


def source_seconds(day, key):
    """Time of an account or group on a day; days saved before groups were counted: the account."""
    data = stats["src_days"].get(day)
    if data is None:
        data = stats["days"].get(day, {})
    return data.get(key, 0)


def stats_sources():
    """Groups and accounts that have play time and still exist, in the order of the accounts."""
    existing = ordered_accounts()
    groups = ["group:" + g for g in settings.get("groups", {})]
    return [k for k in groups + existing
            if stats["src_total"].get(k, 0) > 0 or k in existing]


def source_playing(key):
    if key.startswith("group:"):
        return any(launched_by.get(a) == key[6:] for a in in_game.values())
    return key in in_game.values() and not launched_by.get(key)


def time_today(account):
    return stats["days"].get(time.strftime("%Y-%m-%d"), {}).get(account, 0)


def account_colour(name):
    return AVATAR_COLOURS[sum(map(ord, name)) % len(AVATAR_COLOURS)]


def show_stats():
    """Play time page: totals, a stacked chart per day (one colour per account) and a list
    of the accounts. Everything is drawn on one canvas, so it opens and scrolls in one piece."""
    sk = root.winfo_fpixels("1i") / 96
    o = Window(root, bg=BG)
    o.title("Play time")
    c = tk.Canvas(o, bg=BG, highlightthickness=0)
    c.pack(fill="both", expand=True)
    view = {"period": 7, "hover": None, "width": 0, "slots": []}
    accounts = stats_sources()

    def seconds(day, account):
        return source_seconds(day, account)

    def draw(_e=None):
        w = c.winfo_width()
        if w < 100:
            return
        view["width"] = w
        top = c.canvasy(0)
        c.delete("all")
        view["slots"] = []
        view["hover"] = None
        pad = int(22 * sk)
        inner = w - 2 * pad
        n = view["period"]
        days = [time.strftime("%Y-%m-%d", time.localtime(time.time() - 86400 * i))
                for i in range(n - 1, -1, -1)]
        today_key = days[-1]
        y = int(18 * sk)
        c.create_text(pad, y, text="Play time", anchor="nw", fill=TEXT,
                      font=("Segoe UI", 16, "bold"))
        c.create_text(pad, y + int(30 * sk), anchor="nw", fill=MUTED, font=("Segoe UI", 9),
                      text="How long you were in a game.")
        # 7 / 30 days switch
        seg_w, seg_h = int(58 * sk), int(28 * sk)
        x2 = w - pad
        rounded_rect(c, x2 - 2 * seg_w - 4, y + 2, x2, y + 2 + seg_h + 4, int(10 * sk),
                     fill=CARD, outline=BORDER)
        for i, period in enumerate((7, 30)):
            sx = x2 - 2 * seg_w - 2 + i * seg_w
            on = period == n
            if on:
                rounded_rect(c, sx, y + 4, sx + seg_w, y + 4 + seg_h, int(8 * sk), fill=ACCENT,
                             outline="", tags=f"p{period}")
            c.create_text(sx + seg_w / 2, y + 4 + seg_h / 2, text=f"{period} days",
                          fill="white" if on else MUTED, font=("Segoe UI", 9, "bold"),
                          tags=f"p{period}")
            c.create_rectangle(sx, y + 4, sx + seg_w, y + 4 + seg_h, fill="", outline="",
                               tags=f"p{period}")
            c.tag_bind(f"p{period}", "<Button-1>", lambda e, p=period: choose(p))
            c.tag_bind(f"p{period}", "<Enter>", lambda e: c.configure(cursor="hand2"))
            c.tag_bind(f"p{period}", "<Leave>", lambda e: c.configure(cursor=""))
        y += int(62 * sk)
        # three totals
        today_total = wall_time(today_key)
        period_total = sum(wall_time(d) for d in days)
        all_total = stats["wall_total"]
        gap = int(10 * sk)
        tw = (inner - 2 * gap) / 3
        th = int(64 * sk)
        for i, (label, value) in enumerate((("Today", today_total),
                                            (f"Last {n} days", period_total),
                                            ("All time", all_total))):
            tx = pad + i * (tw + gap)
            rounded_rect(c, tx, y, tx + tw, y + th, int(14 * sk), fill=CARD, outline=BORDER)
            c.create_text(tx + int(14 * sk), y + int(14 * sk), text=label, anchor="nw",
                          fill=MUTED, font=("Segoe UI", 8, "bold"))
            c.create_text(tx + int(14 * sk), y + th - int(12 * sk), text=format_time(value),
                          anchor="sw", fill=TEXT if value else FAINT,
                          font=("Segoe UI", 15, "bold"))
        y += th + int(14 * sk)
        # stacked chart: one bar per day, one colour per account
        ch = int(176 * sk)
        rounded_rect(c, pad, y, w - pad, y + ch, int(16 * sk), fill=CARD, outline=BORDER)
        cx1, cx2 = pad + int(14 * sk), w - pad - int(14 * sk)
        base = y + ch - int(28 * sk)
        peak = max([wall_time(d) for d in days] + [60])
        step = next((st for st in (900, 1800, 3600, 7200, 10800, 14400, 21600, 43200)
                     if math.ceil(peak / st) <= 4), 86400)  # at most 4 guide lines
        lines = max(1, math.ceil(peak / step))
        scale = (base - y - int(22 * sk)) / (step * lines)
        for i in range(1, lines + 1):  # guide lines with hours
            ly = base - i * step * scale
            c.create_line(cx1 + int(30 * sk), ly, cx2, ly, fill=mix(CARD, BORDER, 0.6), dash=(2, 4))
            c.create_text(cx1, ly, text=format_time(i * step), anchor="w", fill=FAINT,
                          font=("Segoe UI", 7))
        c.create_line(cx1 + int(30 * sk), base, cx2, base, fill=BORDER)
        slot = (cx2 - cx1 - int(30 * sk)) / n
        bar = max(3, slot * (0.56 if n == 7 else 0.66))
        for i, d in enumerate(days):
            bx = cx1 + int(30 * sk) + i * slot + (slot - bar) / 2
            top_y = base
            parts = [(k, seconds(d, k)) for k in accounts if seconds(d, k) > 0]
            share = wall_time(d) / max(1, sum(v for _, v in parts))  # real time, split by share
            for j, (k, v) in enumerate(parts):
                hgt = max(2, v * share * scale)
                colour = account_colour(k)
                last = j == len(parts) - 1
                if last:
                    # rounded top; the bottom stays square, on the base line or on the bar below
                    rad = min(int(5 * sk), bar / 2, hgt)
                    rounded_rect(c, bx, top_y - hgt, bx + bar, top_y, rad, fill=colour,
                                 outline="", tags=f"d{i}")
                    c.create_rectangle(bx, top_y - min(rad, hgt), bx + bar, top_y, fill=colour,
                                       outline="", tags=f"d{i}")
                else:
                    c.create_rectangle(bx, top_y - hgt, bx + bar, top_y, fill=colour,
                                       outline="", tags=f"d{i}")
                top_y -= hgt
            if not parts:
                c.create_line(bx, base - 1, bx + bar, base - 1, fill=BORDER, width=2)
            t = time.strptime(d, "%Y-%m-%d")
            label = (time.strftime("%a", t)[:2] if n == 7 else
                     (str(t.tm_mday) if (n - 1 - i) % 5 == 0 else ""))
            if label:
                c.create_text(bx + bar / 2, base + int(13 * sk), text=label, font=(
                    "Segoe UI", 8, "bold" if d == today_key else "normal"),
                    fill=TEXT if d == today_key else FAINT)
            # the area of the whole day, for the box with its times
            view["slots"].append((bx - (slot - bar) / 2, bx + bar + (slot - bar) / 2,
                                  y + 4, base + int(20 * sk), d, bx + bar / 2, top_y))
        y += ch + int(22 * sk)
        # accounts
        c.create_text(pad, y, text="Played with", anchor="nw", fill=TEXT,
                      font=("Segoe UI", 11, "bold"))
        y += int(26 * sk)
        if not accounts:
            c.create_text(pad, y, text="Nothing played yet.", anchor="nw", fill=MUTED,
                          font=("Segoe UI", 9))
            y += int(30 * sk)
        ranked = sorted(accounts, key=lambda k: -sum(seconds(d, k) for d in days))
        best = max([sum(seconds(d, k) for d in days) for k in accounts] + [1])
        rh = int(64 * sk)
        c.images = []
        for k in ranked:
            period_k = sum(seconds(d, k) for d in days)
            rounded_rect(c, pad, y, w - pad, y + rh, int(14 * sk), fill=CARD, outline=BORDER)
            d_ = int(36 * sk)
            ax, ay = pad + int(14 * sk), y + rh / 2
            colour = account_colour(k)
            is_group = k.startswith("group:")
            group_icon = (group_game_icon(settings["groups"].get(k[6:], {}).get("game", ""), d_)
                          if is_group else None)
            picture = group_icon or (None if is_group else small_avatar(k, d_ - 2))
            if group_icon:  # the group's game icon, like on its tile
                rounded_rect(c, ax, ay - d_ / 2, ax + d_, ay + d_ / 2, int(d_ * 0.3),
                             fill=mix(CARD, colour, 0.35), outline="")
            else:
                c.create_oval(ax, ay - d_ / 2, ax + d_, ay + d_ / 2, outline="",
                              fill=mix(CARD, colour, 0.35) if picture else colour)
            if picture:
                c.create_image(ax + d_ / 2, ay, image=picture)
                c.images.append(picture)
            elif is_group:
                people_glyph(c, ax + d_ / 2, ay, sk * 1.15, ())
            else:
                c.create_text(ax + d_ / 2, ay, text=k[0].upper(), fill="white",
                              font=("Segoe UI", 11, "bold"))
            if source_playing(k):
                if group_icon:
                    rounded_rect(c, ax - 2, ay - d_ / 2 - 2, ax + d_ + 2, ay + d_ / 2 + 2,
                                 int(d_ * 0.3) + 2, fill="", outline=GREEN, width=2)
                else:
                    c.create_oval(ax - 2, ay - d_ / 2 - 2, ax + d_ + 2, ay + d_ / 2 + 2,
                                  outline=GREEN, width=2)
            nx = ax + d_ + int(12 * sk)
            c.create_text(nx, ay - int(10 * sk), text=source_label(k), anchor="w", fill=TEXT,
                          font=("Segoe UI", 10, "bold"))
            if is_group:
                c.create_text(nx + int(c.tk.call("font", "measure", ("Segoe UI", 10, "bold"),
                                                 source_label(k))) + int(8 * sk), ay - int(10 * sk),
                              text="group", anchor="w", fill=FAINT, font=("Segoe UI", 8))
            right = w - pad - int(14 * sk)
            c.create_text(right, ay - int(10 * sk), text=format_time(period_k), anchor="e",
                          fill=TEXT if period_k else FAINT, font=("Segoe UI", 10, "bold"))
            # share of the period, in the account's colour
            by = ay + int(10 * sk)
            c.create_line(nx, by, right, by, fill=mix(CARD, BORDER, 0.9),
                          width=int(5 * sk), capstyle="round")
            if period_k:
                c.create_line(nx, by, nx + max(int(5 * sk), (right - nx) * period_k / best), by,
                              fill=colour, width=int(5 * sk), capstyle="round")
            note = f"today {format_time(seconds(today_key, k))}  ·  all {format_time(stats['src_total'].get(k, 0))}"
            c.create_text(right - int(70 * sk), ay - int(10 * sk), text=note, anchor="e",
                          fill=MUTED, font=("Segoe UI", 8))
            y += rh + int(8 * sk)
        y += int(10 * sk)
        c.configure(scrollregion=(0, 0, w, y))
        c.yview_moveto(max(0, top) / max(1, y))

    def tip(day, x, top_y):
        """Small box above a day: date and the time of every account."""
        c.delete("tip")
        rows = [(k, source_seconds(day, k)) for k in accounts]
        rows = [(k, v) for k, v in rows if v > 0]
        t = time.strptime(day, "%Y-%m-%d")
        title_text = time.strftime("%A %d %b", t) + f"  ·  {format_time(wall_time(day))} in game"
        lines = [title_text] + ([f"{source_label(k)}: {format_time(v)}" for k, v in rows]
                                or ["Nobody played"])
        f = ("Segoe UI", 8)
        tw = max(int(c.tk.call("font", "measure", f, l)) for l in lines) + int(30 * sk)
        lh = int(16 * sk)
        th = lh * len(lines) + int(12 * sk)
        bx = max(int(10 * sk), min(view["width"] - tw - int(10 * sk), x - tw / 2))
        by = max(c.canvasy(0) + 4, top_y - th - int(8 * sk))
        rounded_rect(c, bx, by, bx + tw, by + th, int(8 * sk), fill=BORDER, outline="",
                     tags="tip")
        for i, line in enumerate(lines):
            ly = by + int(6 * sk) + i * lh + lh / 2
            lx = bx + int(10 * sk)
            if i:
                c.create_oval(lx, ly - 3, lx + 6, ly + 3, fill=account_colour(rows[i - 1][0])
                              if rows else MUTED, outline="", tags="tip")
                lx += int(12 * sk)
            c.create_text(lx, ly, text=line, anchor="w", fill=TEXT if i else TEXT_2,
                          font=("Segoe UI", 8, "bold" if not i else "normal"), tags="tip")

    def pointer(e):
        """Show the day under the mouse. The box is redrawn only when the day changes, so
        it can never flicker in a loop (it covers part of the chart)."""
        x, y = c.canvasx(e.x), c.canvasy(e.y)
        found = None
        for x1, x2, y1, y2, d, bx, top_y in view.get("slots", ()):
            if x1 <= x < x2 and y1 <= y <= y2:
                found = (d, bx, top_y)
                break
        if found == view["hover"]:
            return
        view["hover"] = found
        c.delete("tip")
        if found:
            tip(*found)

    def leave(_e):
        view["hover"] = None
        c.delete("tip")

    def choose(period):
        if period != view["period"]:
            view["period"] = period
            view["width"] = 0
            draw()

    c.bind("<Configure>", draw)
    c.bind("<Motion>", pointer)
    c.bind("<Leave>", leave)
    o.bind("<MouseWheel>", lambda e: wheel_scroll(c, e))
    o.bind("<Escape>", lambda e: o.destroy())


# ---------- Friends in a game: join them with an account or a whole group
FRIENDS_CACHE = DATA_DIR / "friends_cache"
friends_state = {"source": None, "status": "idle", "list": [], "message": "", "version": 0,
                 "token": 0, "loaded": 0}


def friends_accounts():
    """Accounts that have logged in at least once (their Roblox id is known)."""
    return [k for k in ordered_accounts() if account_profile(k).get("id")]


def load_friends(name):
    """Asks Roblox (in a hidden window of this account) which friends are in a game."""
    import urllib.request
    friends_state["token"] += 1
    token = friends_state["token"]
    same = friends_state["source"] == name and friends_state["list"]
    # the same account again: keep showing the list while it is updated
    friends_state.update(source=name, status="updating" if same else "loading",
                         list=friends_state["list"] if same else [], message="")
    friends_state["version"] += 1
    settings["friends_source"] = name

    def work():
        def finish(**changes):
            if friends_state["token"] == token:
                friends_state.update(changes)
                friends_state["version"] += 1

        out = DATA_DIR / f"friends_{name}.json"
        try:
            out.unlink()
        except OSError:
            pass
        try:
            proc = subprocess.Popen(
                [sys.executable, *([] if EXE else [str(Path(__file__).resolve())]),
                 "--friends", name, str(out)],
                env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"),
                creationflags=subprocess.CREATE_NO_WINDOW)
        except OSError:
            finish(status="error", message="Could not start the friend list.")
            return
        deadline = time.time() + 70
        while time.time() < deadline and not out.exists():
            if proc.poll() is not None and not out.exists():
                break
            time.sleep(0.1)
        time.sleep(0.05)
        try:
            data = json.loads(out.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {"error": "network"}
        if proc.poll() is None:
            try:
                proc.terminate()
            except OSError:
                pass
        try:
            out.unlink()
        except OSError:
            pass
        if data.get("error") == "login":
            finish(status="error", message=f"{name} is not logged in. Open this account once "
                                           "and log in to Roblox.")
            return
        if data.get("error"):
            finish(status="error", message="Could not load the friends. Check your internet "
                                           "connection and try again.")
            return
        people = []
        for f in data.get("friends", []):
            try:
                person = {"id": int(f["id"]), "place": int(f["place"]), "game": str(f["game"]),
                          "name": str(f.get("name", ""))[:40],
                          "display": str(f.get("displayName", ""))[:40],
                          "location": str(f.get("location", ""))[:60],
                          "avatar": str(f.get("avatar", ""))}
            except (KeyError, ValueError, TypeError):
                continue
            if not person["display"] and not person["name"]:
                person["display"] = f"User {person['id']}"  # Roblox gave no name
            if re.fullmatch(r"[0-9a-fA-F-]{8,64}", person["game"]):
                people.append(person)
        people.sort(key=lambda f: (f["display"] or f["name"]).lower())
        finish(status="ok", list=people, loaded=time.time())
        FRIENDS_CACHE.mkdir(parents=True, exist_ok=True)
        for person in people:
            file_path = FRIENDS_CACHE / f"{person['id']}.png"
            if file_path.exists() and time.time() - file_path.stat().st_mtime < 3600:
                continue
            try:
                url = person["avatar"]
                if not re.match(r"https://[a-z0-9.-]+\.rbxcdn\.com/", url or ""):
                    continue
                with urllib.request.urlopen(urllib.request.Request(
                        url, headers={"User-Agent": "MultiRoblox"}), timeout=10) as response:
                    picture = response.read(2_000_000)
                if picture.startswith(b"\x89PNG"):
                    file_path.write_bytes(picture)
                    finish()
            except Exception:
                pass

    threading.Thread(target=work, daemon=True).start()


def local_account_of(friend):
    """The account of this app that is this friend, if it is one of ours."""
    for k in ordered_accounts():
        if account_profile(k).get("id") == friend["id"]:
            return k
    return None


def join_friend(friend, target, kind):
    """Joins the friend's exact server with an account or with every account of a group.
    If the friend is one of our own accounts, it may be in its private server: that account
    is asked for the server's link code first, because a private server cannot be joined by
    the instance id alone."""
    if kind == "account" and target in in_game.values():
        notice(f"{target} is already in a game", "Close its game first.")
        return
    instance_url = f"https://www.roblox.com/games/{friend['place']}?joinInstance={friend['game']}"

    def go(url):
        if kind == "group":
            play_group(target, url_override=url)
        else:
            open_account(target, url)

    owner = local_account_of(friend)
    if not owner or (kind == "account" and owner == target):
        go(instance_url)
        return
    status.set("Checking if this is a private server...")

    def work():
        request = DATA_DIR / f"private_{owner}.json"
        out = DATA_DIR / f"private_{owner}_out.json"
        code = share = None
        try:
            for f in (request, out):
                try:
                    f.unlink()
                except OSError:
                    pass
            request.write_text(json.dumps({"place": friend["place"], "game": friend["game"],
                                           "out": str(out)}), encoding="utf-8")
            proc = subprocess.Popen(
                [sys.executable, *([] if EXE else [str(Path(__file__).resolve())]),
                 "--privatelink", owner, str(request)],
                env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"),
                creationflags=subprocess.CREATE_NO_WINDOW)
            deadline = time.time() + 40
            while time.time() < deadline and not out.exists():
                if proc.poll() is not None and not out.exists():
                    break
                time.sleep(0.1)
            time.sleep(0.05)
            data = json.loads(out.read_text(encoding="utf-8"))
            if re.fullmatch(r"[0-9a-fA-F]{32}", str(data.get("share", ""))):
                share = str(data["share"])  # the new kind of private server link
            elif re.fullmatch(r"[0-9]{6,40}", str(data.get("code", ""))):
                code = str(data["code"])
            if proc.poll() is None:
                proc.terminate()
        except Exception:
            pass
        for f in (request, out):
            try:
                f.unlink()
            except OSError:
                pass
        url = (f"https://www.roblox.com/share?code={share}&type=Server#friends" if share
               else f"https://www.roblox.com/games/{friend['place']}?joinPrivate={code}" if code
               else instance_url)
        game_log(f"friend join place={friend['place']} "
                 f"private_link={'share' if share else 'code' if code else 'no'}")
        root.after(0, lambda: go(url))

    threading.Thread(target=work, daemon=True).start()


def choose_join(friend):
    """Small card: pick the account or the group that joins this friend."""
    sk = root.winfo_fpixels("1i") / 96
    d = Window(root, bg=BG, padx=int(22 * sk), pady=int(20 * sk))
    d.title("Join")
    who = friend["display"] or friend["name"]
    tk.Label(d, text=f"Join {who}", bg=BG, fg=TEXT, font=("Segoe UI", 15, "bold")).pack(anchor="w")
    where = friend["location"] or "a game"
    tk.Label(d, text=f"They are playing {where}. Pick who joins:", bg=BG, fg=MUTED,
             font=("Segoe UI", 9), wraplength=int(300 * sk), justify="left").pack(
        anchor="w", pady=(2, 12))
    busy = set(in_game.values())

    def pick(target, kind):
        d.destroy()
        join_friend(friend, target, kind)

    shown = 0
    for name in ordered_accounts():
        if name in busy:
            continue
        button(d, name, BORDER, lambda n=name: pick(n, "account"), width_px=300,
               height_px=36).pack(pady=3)
        shown += 1
    for group_name, group in settings.get("groups", {}).items():
        if group.get("accounts"):
            button(d, f"◈  {group_name}  ({len(group['accounts'])})", ACCENT,
                   lambda n=group_name: pick(n, "group"), width_px=300, height_px=36).pack(pady=3)
            shown += 1
    if not shown:
        tk.Label(d, text="Every account is already in a game.", bg=BG, fg=FAINT,
                 font=("Segoe UI", 9)).pack(pady=6)
    button(d, "Cancel", BG, d.destroy, width_px=300, height_px=32).pack(pady=(8, 0))
    d.bind("<Escape>", lambda e: d.destroy())


def show_friends(join_with=None):
    """Page with the friends of one account who are in a game right now.
    join_with = ("account" | "group", name): Join then uses it directly, no question."""
    sk = root.winfo_fpixels("1i") / 96
    o = Window(root, bg=BG)
    o.title("Friends")
    c = tk.Canvas(o, bg=BG, highlightthickness=0)
    c.pack(fill="both", expand=True)
    accounts = friends_accounts()
    remembered = settings.get("friends_source")
    if friends_state["source"] not in accounts:
        friends_state.update(source=None, status="idle", list=[])
    if accounts and friends_state["status"] == "idle":
        load_friends(remembered if remembered in accounts else accounts[0])
    elif accounts and friends_state["status"] in ("ok", "error") \
            and time.time() - friends_state.get("loaded", 0) > 45:
        load_friends(friends_state["source"])
    pictures = []
    seen = {"version": -1, "width": 0}

    def draw(_e=None):
        w = c.winfo_width()
        if w < 100:
            return
        top = c.canvasy(0)
        c.delete("all")
        pictures.clear()
        seen.update(version=friends_state["version"], width=w)
        pad = int(22 * sk)
        y = int(18 * sk)
        c.create_text(pad, y, text="Friends in game", anchor="nw", fill=TEXT,
                      font=("Segoe UI", 16, "bold"))
        c.create_text(pad, y + int(30 * sk), anchor="nw", fill=MUTED, font=("Segoe UI", 9),
                      text=("Join with " + ("the group " if join_with[0] == "group" else "")
                            + join_with[1] + ".") if join_with else
                      "Friends of the account below who are playing now.")
        y += int(62 * sk)
        if not accounts:
            c.create_text(pad, y, anchor="nw", fill=MUTED, font=("Segoe UI", 10), width=w - 2 * pad,
                          text="No account has logged in to Roblox yet. Log in to an account "
                               "first, then its friends show up here.")
            c.configure(scrollregion=(0, 0, w, y + int(60 * sk)))
            return
        # account chips + refresh
        x, row_h = pad, int(30 * sk)
        for i, name in enumerate(accounts):
            chosen = name == friends_state["source"]
            label = c.create_text(0, 0, text=name, font=("Segoe UI", 9, "bold"), anchor="nw")
            x1, y1, x2, y2 = c.bbox(label)
            c.delete(label)
            chip_w = x2 - x1 + int(26 * sk)
            if x + chip_w > w - pad:
                x, y = pad, y + row_h + int(6 * sk)
            tag = f"src{i}"
            rounded_rect(c, x, y, x + chip_w, y + row_h, row_h / 2,
                         fill=ACCENT if chosen else CARD, outline="" if chosen else BORDER, tags=tag)
            c.create_text(x + chip_w / 2, y + row_h / 2, text=name, fill="white" if chosen else TEXT_2,
                          font=("Segoe UI", 9, "bold"), tags=tag)
            c.tag_bind(tag, "<Button-1>", lambda e, n=name: load_friends(n))
            x += chip_w + int(8 * sk)
        y += row_h + int(14 * sk)
        status = friends_state["status"]
        people = friends_state["list"]
        head = {"loading": "Loading friends...", "updating": "Updating...",
                "error": friends_state["message"],
                "ok": (f"{len(people)} friend" + ("s" if len(people) != 1 else "") + " in a game"
                       if people else "None of the friends is in a game right now."),
                "idle": ""}[status]
        if status == "updating" and people:
            head = f"{len(people)} in a game  ·  updating..."
        c.create_text(pad, y, text=head, anchor="nw", fill=RED if status == "error" else FAINT,
                      font=("Segoe UI", 9), width=w - 2 * pad - int(90 * sk))
        tag = "refresh"
        rw, rh = int(80 * sk), int(26 * sk)
        rounded_rect(c, w - pad - rw, y - int(4 * sk), w - pad, y - int(4 * sk) + rh, rh / 2,
                     fill=CARD, outline=BORDER, tags=tag)
        c.create_text(w - pad - rw / 2, y - int(4 * sk) + rh / 2, text="↻  Refresh", fill=TEXT_2,
                      font=("Segoe UI", 8, "bold"), tags=tag)
        c.tag_bind(tag, "<Button-1>", lambda e: friends_state["source"] and
                   load_friends(friends_state["source"]))
        y += int(34 * sk)
        for index, person in enumerate(people):
            rh = int(66 * sk)
            tag = f"join{index}"
            rounded_rect(c, pad, y, w - pad, y + rh, int(18 * sk), fill=CARD, outline=BORDER)
            d = int(44 * sk)
            picture = cached_picture(FRIENDS_CACHE / f"{person['id']}.png", d)
            ax, ay = pad + int(14 * sk), y + (rh - d) / 2
            if picture:
                pictures.append(picture)
                c.create_image(ax + d / 2, ay + d / 2, image=picture)
            else:
                colour = account_colour(person["name"] or str(person["id"]))
                c.create_oval(ax, ay, ax + d, ay + d, fill=colour, outline="")
                c.create_text(ax + d / 2, ay + d / 2, text=(person["display"] or "?")[:1].upper(),
                              fill="white", font=("Segoe UI", 13, "bold"))
            tx = ax + d + int(12 * sk)
            btn_w = int(66 * sk)
            c.create_text(tx, y + int(14 * sk), anchor="nw", fill=TEXT, font=("Segoe UI", 10, "bold"),
                          text=person["display"] or person["name"], width=w - tx - pad - btn_w - 20)
            c.create_text(tx, y + int(35 * sk), anchor="nw", fill=MUTED, font=("Segoe UI", 8),
                          text=(("@" + person["name"] + "  ·  ") if person["name"] else "")
                          + (person["location"] or "In a game"),
                          width=w - tx - pad - btn_w - 20)
            bx2 = w - pad - int(14 * sk)
            bh = int(30 * sk)
            by = y + (rh - bh) / 2
            rounded_rect(c, bx2 - btn_w, by, bx2, by + bh, bh / 2, fill=GREEN, outline="", tags=tag)
            c.create_text(bx2 - btn_w / 2, by + bh / 2, text="Join", fill="white",
                          font=("Segoe UI", 9, "bold"), tags=tag)
            c.tag_bind(tag, "<Button-1>", lambda e, f=person: (
                (o.destroy(), join_friend(f, join_with[1], join_with[0])) if join_with
                else choose_join(f)))
            y += rh + int(8 * sk)
        for t in ("refresh", *[f"join{i}" for i in range(len(people))],
                  *[f"src{i}" for i in range(len(accounts))]):
            c.tag_bind(t, "<Enter>", lambda e: c.configure(cursor="hand2"))
            c.tag_bind(t, "<Leave>", lambda e: c.configure(cursor=""))
        c.configure(scrollregion=(0, 0, w, y + int(16 * sk)))
        c.yview_moveto(top / max(1, y + int(16 * sk)))

    def poll():
        if not o.winfo_exists():
            return
        if friends_state["version"] != seen["version"]:
            draw()
        o.after(400, poll)

    c.bind("<Configure>", draw)
    o.bind("<MouseWheel>", lambda e: wheel_scroll(c, e))
    o.bind("<Escape>", lambda e: o.destroy())
    poll()


# ---------- Favourite games
def game_name(game):
    """Game name from Roblox's public API (None if unknown)."""
    import urllib.request
    m = re.match(r"([0-9]+)", place_id(game) or "")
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


GAME_ICONS = DATA_DIR / "game_icons"


def place_id(game):
    """Place id from a game ID, a game link or a share link already opened once."""
    m = re.search(r"(?:^|/games/)([0-9]{3,})", game or "")
    if m:
        return m.group(1)
    share = re.search(r"roblox\.com/share(?:-links)?\?.*?\bcode=([A-Za-z0-9]{6,64})", game or "")
    if share:
        try:
            found = json.loads(SHARE_LINKS.read_text(encoding="utf-8")).get(share.group(1))
            return found if re.fullmatch(r"[0-9]{3,}", str(found)) else None
        except (OSError, ValueError, AttributeError):
            return None
    return None


def game_icon(game):
    """Path of the game's icon (downloaded once from Roblox and cached), or None."""
    import urllib.request
    place = place_id(game)
    if not place:
        return None  # a share link that was never opened yet
    m = re.match(r"([0-9]+)", place)
    file_path = GAME_ICONS / f"{m.group(1)}_512.png"
    if file_path.exists() and time.time() - file_path.stat().st_mtime < 7 * 86400:
        return file_path
    try:
        def fetch(url):
            with urllib.request.urlopen(urllib.request.Request(
                    url, headers={"User-Agent": "MultiRoblox"}), timeout=8) as response:
                return json.loads(response.read().decode("utf-8"))
        universe = fetch(f"https://apis.roblox.com/universes/v1/places/{m.group(1)}/universe")
        url = None
        for size in ("512x512", "150x150"):  # big for the tile cover, small as a fallback
            try:
                data = fetch("https://thumbnails.roblox.com/v1/games/icons?universeIds="
                             f"{int(universe['universeId'])}&size={size}&format=Png"
                             "&isCircular=false")
                url = data["data"][0]["imageUrl"]
                if url:
                    break
            except Exception:
                continue
        if not re.match(r"https://[a-z0-9.-]+\.rbxcdn\.com/", url or ""):
            return None
        with urllib.request.urlopen(urllib.request.Request(
                url, headers={"User-Agent": "MultiRoblox"}), timeout=8) as response:
            picture = response.read(2_000_000)
        if not picture.startswith(b"\x89PNG"):
            return None
        GAME_ICONS.mkdir(parents=True, exist_ok=True)
        file_path.write_bytes(picture)
        return file_path
    except Exception:
        return file_path if file_path.exists() else None


def round_corners(image, radius):
    """Makes the corners of a picture transparent (rounded square)."""
    w, h = image.width(), image.height()
    for y in range(h):
        for x in range(w):
            dx = max(radius - x, x - (w - 1 - radius), 0)
            dy = max(radius - y, y - (h - 1 - radius), 0)
            if dx * dx + dy * dy > radius * radius:
                image.tk.call(image.name, "transparency", "set", x, y, 1)
    return image


def save_favourite():
    game = game_field.get().strip()
    if not game:
        status.set("Type a game ID or link first, then press ★.")
        return
    if game_url(game) is None:
        notice("That is not a game", "Enter a game ID or a link that starts with "
               "https://www.roblox.com/")
        return
    sk = root.winfo_fpixels("1i") / 96
    d = Window(root, bg=BG, padx=int(24 * sk), pady=int(20 * sk))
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
    intentional.update(pids)  # closed from here: no auto rejoin
    closing_groups.add(key)
    show_states()
    status.set(f"Closing {name}...")
    # No polite WM_CLOSE: a normally closed Roblox starts a helper in the system tray, and
    # that helper being ended later makes every next game start crash (Roblox bug).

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
        # Roblox processes without a window are never touched: that is Roblox's own tray
        # helper, and ending it breaks the next game start.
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
    root.after(100, lambda: (threading.Thread(target=finish_off, daemon=True).start(), done()))


def confirm(title_text, txt, button_text, action, colour=None, cancel="Cancel", icon=None):
    """Question card inside the app. action() runs after a yes. cancel=None: only one button.
    icon=(symbol, colour): a short message, shown as a small toast: icon, text and OK."""
    sk = root.winfo_fpixels("1i") / 96
    if icon:
        d = Window(root, bg=CARD, padx=int(16 * sk), pady=int(12 * sk), floating=True)
        d.title("Multi Roblox")
        size = int(38 * sk)
        badge = tk.Canvas(d, width=size, height=size, bg=CARD, highlightthickness=0)
        badge.create_oval(1, 1, size - 1, size - 1, fill=mix(CARD, icon[1], 0.22), outline="")
        badge.create_text(size / 2, size / 2, text=icon[0], fill=icon[1],
                          font=("Segoe UI Symbol", 13, "bold"))
        badge.pack(side="left", padx=(0, int(12 * sk)))

        def yes(_e=None):
            d.destroy()
            if action:
                action()

        button(d, button_text, BORDER, yes, width_px=int(60 * sk), height_px=int(32 * sk),
               round_=int(16 * sk)).pack(side="right", padx=(int(14 * sk), 0))
        words = tk.Frame(d, bg=CARD)
        words.pack(side="left")
        tk.Label(words, text=title_text, bg=CARD, fg=TEXT, font=("Segoe UI", 11, "bold"),
                 justify="left", anchor="w").pack(anchor="w")
        if txt:
            tk.Label(words, text=txt, bg=CARD, fg=MUTED, font=("Segoe UI", 9), justify="left",
                     wraplength=int(250 * sk)).pack(anchor="w")
        d.bind("<Return>", yes)
        d.bind("<Escape>", lambda e: d.destroy())
        d.focus_set()
        return
    d = Window(root, bg=BG, padx=int(26 * sk), pady=int(22 * sk))
    d.title("Multi Roblox")
    if True:
        tk.Label(d, text=title_text, bg=BG, fg=TEXT, font=("Segoe UI", 14, "bold"),
                 justify="left", wraplength=int(340 * sk)).pack(anchor="w")
        if txt:
            tk.Label(d, text=txt, bg=BG, fg=MUTED, font=("Segoe UI", 10), justify="left",
                     wraplength=int(340 * sk)).pack(anchor="w", pady=(4, 0))
    row_frame = tk.Frame(d, bg=BG)
    row_frame.pack(fill="x", pady=(18, 0))

    def yes(_e=None):
        d.destroy()
        if action:
            action()

    wide = max(92, 44 + 8 * len(button_text))
    button(row_frame, button_text, colour or RED, yes, width_px=wide, height_px=38).pack(
        side="right")
    if cancel:
        button(row_frame, cancel, BORDER, d.destroy, width_px=max(86, 40 + 8 * len(cancel)),
               height_px=38).pack(side="right", padx=8)
    if colour:  # Enter answers harmless questions only, never "delete" or "close"
        d.bind("<Return>", yes)
    d.bind("<Escape>", lambda e: d.destroy())
    d.focus_set()


def notice(title_text, txt="", icon=None):
    """Message card inside the app with an OK button."""
    confirm(title_text, txt, "OK", None, colour=ACCENT, cancel=None,
            icon=icon or ("i", ACCENT))


def startup_box(title_text, txt, yes="OK", no=None):
    """The same card as a small dark window, for messages before the app window exists.
    Returns True for the main button."""
    sk = root.winfo_fpixels("1i") / 96
    answer = [False]
    d = tk.Toplevel(root, bg=BG, padx=int(26 * sk), pady=int(22 * sk))
    d.withdraw()
    d.title("Multi Roblox")
    d.resizable(False, False)
    tk.Label(d, text=title_text, bg=BG, fg=TEXT, font=("Segoe UI", 14, "bold")).pack(anchor="w")
    tk.Label(d, text=txt, bg=BG, fg=MUTED, font=("Segoe UI", 10), justify="left",
             wraplength=int(380 * sk)).pack(anchor="w", pady=(4, 0))
    row_frame = tk.Frame(d, bg=BG)
    row_frame.pack(fill="x", pady=(18, 0))

    def pick(value):
        answer[0] = value
        d.destroy()

    button(row_frame, yes, ACCENT, lambda: pick(True), width_px=max(92, 44 + 8 * len(yes)),
           height_px=38).pack(side="right")
    if no:
        button(row_frame, no, BORDER, lambda: pick(False), width_px=max(86, 40 + 8 * len(no)),
               height_px=38).pack(side="right", padx=8)
    d.bind("<Return>", lambda e: pick(True))
    d.bind("<Escape>", lambda e: pick(False))
    d.update_idletasks()
    d.geometry(f"+{(d.winfo_screenwidth() - d.winfo_reqwidth()) // 2}"
               f"+{(d.winfo_screenheight() - d.winfo_reqheight()) // 3}")
    dark_title_bar(d)
    d.deiconify()
    d.lift()
    d.focus_force()
    root.wait_window(d)
    return answer[0]


def ordered_accounts():
    """Accounts in the user's order (new accounts go to the end, A-Z)."""
    names = [f.name for f in ACCOUNTS.iterdir() if f.is_dir()]
    order = [k for k in settings.get("order", []) if k in names]
    return order + sorted((k for k in names if k not in order), key=str.lower)


@functools.lru_cache(maxsize=16384)  # the same colours are mixed again on every redraw
def mix(k1, k2, t):
    """Colour between k1 and k2 (t = 0..1)."""
    a = [int(k1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(k2[i:i + 2], 16) for i in (1, 3, 5)]
    t = min(1.0, max(0.0, t))
    return "#" + "".join(f"{max(0, min(255, round(a[i] + (b[i] - a[i]) * t))):02x}"
                         for i in range(3))


def throttled(widget, func, ms=30):
    """Handler that runs func at most every `ms` milliseconds, and once more at the end.
    Used for <Configure>, so resizing the window does not redraw everything on every pixel."""
    state = {"last": 0.0, "job": None}

    def later():
        state["job"] = None
        state["last"] = time.monotonic()
        try:
            func()
        except tk.TclError:
            pass

    def handler(_e=None):
        if state["job"] is not None:
            return
        wait = ms / 1000 - (time.monotonic() - state["last"])
        if wait <= 0:
            state["last"] = time.monotonic()
            func()
        else:
            state["job"] = widget.after(int(wait * 1000) + 1, later)

    return handler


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


def tile_ghost(name, w, h, sk):
    """A floating copy of an account tile (card, colour band, avatar, name, Play button)."""
    key = "#010203"  # drawn see-through where the corners are rounded (Windows)
    g = tk.Toplevel(root, bg=key)
    g.overrideredirect(True)
    try:
        g.attributes("-topmost", True)
        g.attributes("-alpha", 0.95)
        g.attributes("-transparentcolor", key)
    except tk.TclError:
        pass
    m = int(18 * sk)  # room around the tile for its soft glow
    g.margin = m
    cv = tk.Canvas(g, width=w + 2 * m, height=h + 2 * m, bg=key, highlightthickness=0)
    cv.pack()
    colour = AVATAR_COLOURS[sum(map(ord, name)) % len(AVATAR_COLOURS)]
    rr, band_h, d = int(15 * sk), int(78 * sk), int(78 * sk)
    rounded_rect(cv, 1, 1, w - 1, h - 1, rr, fill=CARD, outline="")
    band_top = mix(CARD, colour, 0.62)
    for y in range(1, band_h + int(20 * sk), 3):
        t = y / (band_h + 20 * sk)
        inset = rr - math.sqrt(max(0, rr * rr - (rr - y) ** 2)) if y < rr else 0
        cv.create_line(1 + inset, y, w - 1 - inset, y, width=3, fill=mix(band_top, CARD, t ** 1.4))
    rounded_rect(cv, 1, 1, w - 1, h - 1, rr, fill="", outline=ACCENT, width=2)
    cx, cy = w / 2, band_h
    cv.create_oval(cx - d / 2 - 5, cy - d / 2 - 5, cx + d / 2 + 5, cy + d / 2 + 5, fill=CARD,
                   outline="")
    image = small_avatar(name, d)
    cv.create_oval(cx - d / 2, cy - d / 2, cx + d / 2, cy + d / 2, outline="",
                   fill=mix(CARD, colour, 0.35) if image else colour)
    if image:
        cv.create_image(cx, cy, image=image)
        cv.image = image
    else:
        cv.create_text(cx, cy, text=name[0].upper(), fill="white", font=("Segoe UI", 24, "bold"))
    cv.create_text(cx, cy + d / 2 + int(18 * sk), text=name if len(name) <= 14 else name[:13] + "…",
                   fill=TEXT, font=("Segoe UI", 13, "bold"))
    nick = account_profile(name).get("name", "")
    cv.create_text(cx, cy + d / 2 + int(38 * sk), fill=TEXT_2 if nick else MUTED,
                   text="@" + nick[:18] if nick else "Not played yet", font=("Segoe UI", 9))
    bx1, bx2, by2 = int(14 * sk), w - int(14 * sk), h - int(12 * sk)
    rounded_rect(cv, bx1, by2 - int(38 * sk), bx2, by2, int(12 * sk), fill=GREEN, outline="")
    cv.create_text(w / 2, by2 - int(19 * sk), text="▶  Play", fill="white",
                   font=("Segoe UI", 10, "bold"))
    cv.move("all", m, m)
    for i in range(m, 0, -1):  # glow: rings from the outside in, getting stronger
        k = (1 - i / m) ** 2.2
        rounded_rect(cv, m - i, m - i, w + m + i, h + m + i, rr + i,
                     fill=mix(BG, ACCENT, 0.05 + 0.4 * k), outline="", tags="glow")
    cv.tag_lower("glow")
    return g


def drag_press(e, name):
    dragging.clear()
    dragging.update(name=name, start=(e.x_root, e.y_root), active=False, target=None)
    for n, c in account_cards:
        if n == name:
            dragging["offset"] = (e.x_root - c.winfo_rootx(), e.y_root - c.winfo_rooty())


def drag_begin():
    name = dragging["name"]
    dragging["active"] = True
    sk = root.winfo_fpixels("1i") / 96
    tile = next(c for n, c in account_cards if n == name)
    w, h = tile.winfo_width(), tile.winfo_height()
    ghost = tile_ghost(name, w, h, sk)
    x, y = tile.winfo_rootx(), tile.winfo_rooty()
    m = ghost.margin
    ghost.geometry(f"{w + 2 * m}x{h + 2 * m}+{x - m}+{y - m}")
    dragging.update(ghost=ghost, tile=tile, margin=m, pos=[float(x - m), float(y - m)],
                    aim=[float(x - m), float(y - m)])
    tile.set_dragged(True)
    for n, c in account_cards:
        if n == name:
            c.set_outline(BORDER_HOVER)

    def follow():
        """The tile glides after the mouse a little behind it, so it feels carried."""
        if not dragging.get("ghost") is ghost:
            return
        pos, aim = dragging["pos"], dragging["aim"]
        pos[0] += (aim[0] - pos[0]) * 0.38
        pos[1] += (aim[1] - pos[1]) * 0.38
        try:
            ghost.geometry(f"+{int(pos[0])}+{int(pos[1])}")
            ghost.lift()
        except tk.TclError:
            return
        root.after(8, follow)

    follow()
    status.set(f"Drop {name} on the place where it should go.")


def drag_move(e):
    if not dragging or not account_cards:
        return
    if not dragging["active"]:
        sx, sy = dragging["start"]
        if abs(e.x_root - sx) + abs(e.y_root - sy) < 8:
            return
        drag_begin()
    ox, oy = dragging.get("offset", (0, 0))
    m = dragging["margin"]
    dragging["aim"][:] = [e.x_root - ox - m, e.y_root - oy - m]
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
    ghost, tile, pos = dragging.get("ghost"), dragging.get("tile"), dragging.get("pos")
    m = dragging.get("margin", 0)
    dragging.clear()
    if not active:
        return  # just a click
    names = [n for n, _ in account_cards]
    new_names = list(names)
    if target is not None and name in new_names:
        new_names.remove(name)
        new_names.insert(target, name)

    def finish():
        try:
            if ghost:
                ghost.destroy()
        except tk.TclError:
            pass
        if new_names != names:
            settings["order"] = new_names
            save_settings(settings)
            status.set("Order saved: it is used when arranging and launching games.")
        else:
            status.set("Keep this window open while you play.")
        refresh()

    # the tile glides into the slot where it was dropped, then the order is applied
    slot = account_cards[target][1] if target is not None else tile
    try:
        x0, y0 = pos
        x1, y1 = slot.winfo_rootx() - m, slot.winfo_rooty() - m
    except (tk.TclError, TypeError):
        finish()
        return

    def step(t):
        try:
            ghost.geometry(f"+{int(x0 + (x1 - x0) * t)}+{int(y0 + (y1 - y0) * t)}")
            ghost.attributes("-alpha", 0.95 - 0.1 * t)
        except tk.TclError:
            pass

    animate(180, step, finish)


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


def add_tile(parent, sk, label="Add account", action=None):
    """Empty slot next to the last tile: a dashed "Add ..." tile."""
    c = tk.Canvas(parent, height=int(248 * sk), bg=BG, highlightthickness=0, cursor="hand2")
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
        c.create_text(cx, cy + d / 2 + int(16 * sk), text=label, fill=TEXT_2,
                      font=("Segoe UI", 10, "bold"))

    def set_hover(on):
        hover[0] = on
        draw()

    c.bind("<Configure>", draw)
    c.bind("<Enter>", lambda e: set_hover(True))
    c.bind("<Leave>", lambda e: set_hover(False))
    c.bind("<Button-1>", lambda e: (action or add_account)())
    return c


class TileStatus:
    """Status + play-time pills drawn on an account tile (used like Badge / Label)."""

    def __init__(self, canvas, sk, relayout):
        self.c, self.sk, self.relayout = canvas, sk, relayout
        self.state = ("Ready", MUTED)
        self.time = ""

    # Badge-like
    def set_state(self, txt, colour):
        if self.state != (txt, colour):
            self.state = (txt, colour)
            self.relayout()

    # Label-like (play time)
    def configure(self, text=None, **_):
        if text is not None and text != self.time:
            self.time = text
            self.relayout()


def people_glyph(c, cx, cy, sk, tags):
    """Tiny two-person sign for the round chips on tiles ("join a friend")."""
    dim = "#9aa0b4"
    c.create_oval(cx + 0.8 * sk, cy - 6.4 * sk, cx + 5.2 * sk, cy - 2 * sk, fill=dim, outline="",
                  tags=tags)
    rounded_rect(c, cx + 0.5 * sk, cy - 0.8 * sk, cx + 7 * sk, cy + 5 * sk, 2.6 * sk, fill=dim,
                 outline="", tags=tags)
    c.create_oval(cx - 5.2 * sk, cy - 5.6 * sk, cx - 0.4 * sk, cy - 0.8 * sk, fill="#ffffff",
                  outline="", tags=tags)
    rounded_rect(c, cx - 7 * sk, cy + 0.8 * sk, cx + 0.6 * sk, cy + 6 * sk, 2.8 * sk,
                 fill="#ffffff", outline="", tags=tags)


def account_tile(parent, name, index, sk):
    """Account tile: colour band with a soft glow, big round avatar, name and nick, status
    and play-time pills, and a wide Play / Kill button. Text is drawn on the tile itself."""
    colour = AVATAR_COLOURS[sum(map(ord, name)) % len(AVATAR_COLOURS)]
    h = int(280 * sk)
    band_h = int(92 * sk)
    d = int(86 * sk)  # avatar
    rr = int(15 * sk)
    c = tk.Canvas(parent, height=h, bg=BG, highlightthickness=0, cursor="fleur")
    state = {"base": BORDER, "hover": False}
    body = mix(CARD, colour, 0.09)
    band_top = mix(body, colour, 0.8)
    chip = mix("#000000", BG, 0.55)
    shown_name = name if len(name) <= 13 else name[:12] + "…"
    nick = account_profile(name).get("name", "")
    if nick:  # always the real Roblox username, also when it equals the account's name
        nick_txt, nick_fg = "@" + (nick if len(nick) <= 18 else nick[:17] + "…"), \
            mix(colour, "#ffffff", 0.6)
    else:
        nick_txt, nick_fg = "Not played yet", MUTED
    name_id = c.create_text(0, 0, text=shown_name, fill=TEXT, font=("Segoe UI", 15, "bold"))
    nick_id = c.create_text(0, 0, text=nick_txt, fill=nick_fg, font=("Segoe UI", 9, "bold"))
    play_holder = tk.Frame(c, bg=body)
    mode = {"now": "play", "width": 0}
    looks = {"play": ("▶  Play", GREEN), "kill": ("⏻  Kill", RED), "closing": ("Closing...", BORDER)}

    def press():
        if mode["now"] == "play":
            play(name)
        elif mode["now"] == "kill":
            kill_account(name)

    play_btn = button(play_holder, "▶  Play", GREEN, press, width_px=150, height_px=38)
    play_btn.pack()
    play_id = c.create_window(0, 0, window=play_holder, anchor="s")
    image = small_avatar(name, d)  # loaded and rounded once, then cached
    c.image = image
    geo = {"w": 0, "cx": 0, "cy": 0}

    def layout_pills():
        """Status pill (+ play-time pill) centred above the button."""
        w = geo["w"]
        if w < 20:
            return
        c.delete("pills")
        txt, col = status.state
        f = ("Segoe UI", 8, "bold")
        ph = int(22 * sk)
        pad = int(10 * sk)
        y = h - int(12 * sk) - int(38 * sk) - int(10 * sk) - ph / 2
        label = "●  " + txt
        sw = int(c.tk.call("font", "measure", f, label)) + 2 * pad
        tw = (int(c.tk.call("font", "measure", f, status.time)) + 2 * pad) if status.time else 0
        gap = int(6 * sk) if tw else 0
        x = (w - (sw + gap + tw)) / 2
        rounded_rect(c, x, y - ph / 2, x + sw, y + ph / 2, ph / 2,
                     fill=mix(CARD, col, 0.2), outline="", tags="pills")
        c.create_text(x + sw / 2, y, text=label, fill=col if col != MUTED else TEXT_2,
                      font=f, tags="pills")
        if tw:
            x2 = x + sw + gap
            rounded_rect(c, x2, y - ph / 2, x2 + tw, y + ph / 2, ph / 2,
                         fill=mix(CARD, BORDER, 0.8), outline="", tags="pills")
            c.create_text(x2 + tw / 2, y, text=status.time, fill=TEXT_2, font=f, tags="pills")

    status = TileStatus(c, sk, layout_pills)

    def draw(_e=None):
        w = c.winfo_width()
        if w < 20:
            return
        geo["w"] = w
        c.delete("bg")
        rounded_rect(c, 1, 1, w - 1, h - 1, rr, fill=body, outline="", tags="bg")
        # colour band that fades into the card, following the rounded top corners
        for y in range(1, band_h + int(20 * sk), 3):
            t = y / (band_h + 20 * sk)
            inset = rr - math.sqrt(max(0, rr * rr - (rr - y) ** 2)) if y < rr else 0
            c.create_line(1 + inset, y, w - 1 - inset, y, width=3, tags="bg",
                          fill=mix(band_top, body, t ** 1.3))
        cx, cy = w / 2, band_h
        geo["cx"], geo["cy"] = cx, cy
        rounded_rect(c, 1, 1, w - 1, h - 1, rr, fill="", tags=("bg", "outline"),
                     outline=ACCENT if state["base"] == ACCENT else
                     (colour if state["hover"] else
                      (mix(BORDER, colour, 0.35) if state["base"] == BORDER else state["base"])))
        # number pill and remove button
        nf = ("Segoe UI", 8, "bold")
        nw = int(c.tk.call("font", "measure", nf, f"#{index}")) + int(14 * sk)
        bs = int(24 * sk)
        y1 = int(9 * sk)
        rounded_rect(c, int(10 * sk), y1, int(10 * sk) + nw, y1 + bs, bs / 2,
                     fill=mix("#000000", colour, 0.4), outline=mix(colour, "#ffffff", 0.35),
                     tags="bg")
        c.create_text(int(10 * sk) + nw / 2, y1 + bs / 2, text=f"#{index}", fill="#ffffff",
                      font=nf, tags="bg")
        x2 = w - int(10 * sk)
        hide = "normal"
        c.create_oval(x2 - bs, y1, x2, y1 + bs, fill=chip, outline=mix(chip, "#ffffff", 0.18),
                      tags=("bg", "remove", "remove_bg", "on_hover"), state=hide)
        c.create_text(x2 - bs / 2, y1 + bs / 2, text="✕", fill="#ffffff",
                      font=("Segoe UI Symbol", 9), tags=("bg", "remove", "on_hover"), state=hide)
        x3 = x2 - bs - int(6 * sk)
        c.create_oval(x3 - bs, y1, x3, y1 + bs, fill=chip, outline=mix(chip, "#ffffff", 0.18),
                      tags=("bg", "friends", "friends_bg"))
        people_glyph(c, x3 - bs / 2, y1 + bs / 2, sk, ("bg", "friends"))
        rg = d / 2 + 9 * sk
        c.create_oval(cx - rg, cy - rg, cx + rg, cy + rg, outline=mix(colour, "#ffffff", 0.3),
                      width=2, tags="bg")
        c.create_oval(cx - d / 2 - 6, cy - d / 2 - 6, cx + d / 2 + 6, cy + d / 2 + 6,
                      fill=CARD, outline="", tags="bg")
        c.create_oval(cx - d / 2, cy - d / 2, cx + d / 2, cy + d / 2, outline="", tags="bg",
                      fill=mix(CARD, colour, 0.35) if image else colour)
        if image:
            c.create_image(cx, cy, image=image, tags="bg")
        else:
            c.create_text(cx, cy, text=name[0].upper(), fill="white",
                          font=("Segoe UI", 24, "bold"), tags="bg")
        c.coords(ring_id, cx - d / 2 - 2.5, cy - d / 2 - 2.5, cx + d / 2 + 2.5, cy + d / 2 + 2.5)
        c.tag_lower("bg")
        c.coords(name_id, cx, cy + d / 2 + int(20 * sk))
        ny = cy + d / 2 + int(44 * sk)
        pw = int(c.tk.call("font", "measure", ("Segoe UI", 9, "bold"), nick_txt)) + int(20 * sk)
        rounded_rect(c, cx - pw / 2, ny - int(10 * sk), cx + pw / 2, ny + int(10 * sk),
                     int(10 * sk), fill=mix(body, colour, 0.28),
                     outline="", tags="bg")
        c.coords(nick_id, cx, ny)
        c.tag_lower("bg")
        c.tag_raise(ring_id)
        c.tag_raise(name_id)
        c.tag_raise(nick_id)
        layout_pills()
        c.coords(play_id, cx, h - int(12 * sk))
        mode["width"] = w - int(28 * sk)
        stretch_button(play_btn, mode["width"], *looks[mode["now"]], press)

    ring_id = c.create_oval(0, 0, 1, 1, outline=CARD, width=max(3, int(3 * sk)))
    c.bind("<Configure>", throttled(c, draw))
    c.tag_bind("remove", "<Enter>", lambda e: ([fade_colour(c, i, RED) for i in
                                                c.find_withtag("remove_bg")],
                                               c.configure(cursor="hand2")))
    c.tag_bind("remove", "<Leave>", lambda e: ([fade_colour(c, i, chip)
                                                for i in c.find_withtag("remove_bg")],
                                               c.configure(cursor="fleur")))
    c.tag_bind("remove", "<ButtonRelease-1>", lambda e: (dragging.clear(),
                                                         remove_account(name)))
    c.tag_bind("friends", "<Enter>", lambda e: ([fade_colour(c, i, GREEN) for i in
                                                 c.find_withtag("friends_bg")],
                                                c.configure(cursor="hand2")))
    c.tag_bind("friends", "<Leave>", lambda e: ([fade_colour(c, i, chip)
                                                 for i in c.find_withtag("friends_bg")],
                                                c.configure(cursor="fleur")))
    c.tag_bind("friends", "<ButtonRelease-1>", lambda e: (dragging.clear(),
                                                          show_friends(("account", name))))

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
            c.itemconfigure("on_hover", state="normal" if on else "hidden")
            for item in c.find_withtag("outline"):
                fade_colour(c, item, ACCENT if state["base"] == ACCENT else
                            (BORDER_HOVER if on else state["base"]), "outline")

    def set_outline(colour_):
        state["base"] = colour_
        c.itemconfigure("outline", outline=colour_ if colour_ != BORDER or not state["hover"]
                        else BORDER_HOVER)

    def set_mode(new):
        if new != mode["now"]:
            mode["now"] = new
            if mode["width"]:
                stretch_button(play_btn, mode["width"], *looks[new], press, force=True)

    def set_dragged(on):
        """While the tile is carried it leaves an empty dashed slot behind."""
        c.delete("hole")
        c.itemconfigure(play_id, state="hidden" if on else "normal")
        if on:
            w_ = c.winfo_width()
            rounded_rect(c, 1, 1, w_ - 1, h - 1, rr, fill=mix(BG, CARD, 0.55),
                         outline=mix(BORDER_HOVER, ACCENT, 0.4), dash=(5, 4), tags="hole")
            r_ = d // 2 + 4
            c.create_oval(w_ / 2 - r_, band_h - r_, w_ / 2 + r_, band_h + r_, outline=mix(
                CARD, colour, 0.55), dash=(3, 4), width=2, tags="hole")
            c.create_text(w_ / 2, band_h + d / 2 + int(24 * sk), text=shown_name,
                          fill=mix(CARD, MUTED, 0.6), font=("Segoe UI", 12, "bold"), tags="hole")
            c.tag_raise("hole")

    c.set_outline = set_outline
    c.set_mode = set_mode
    c.set_dragged = set_dragged
    for w in (c, play_holder, play_btn):
        w.bind("<Enter>", lambda e: c.after_idle(hover_check), add="+")
        w.bind("<Leave>", lambda e: c.after_idle(hover_check), add="+")
    states[name] = (c, ring_id, status, status, "")
    draggable(c, name, skip=(play_holder,))
    return c


tab_view = {"keys": None, "items": {}, "pos": 0.0, "hover": None, "width": 0,
            "busy": False, "canvas": None}


def tab_bar(sk, tabs, current):
    """Segmented control (Accounts / Groups / Clicker) fixed above the list.
    It is built once; later calls only update the labels. Hover and sliding change
    colours and positions only (redrawing under the mouse would freeze the app)."""
    v = tab_view
    keys = [k for k, _ in tabs]
    h = int(40 * sk)
    if not tabs_holder.winfo_ismapped():
        tabs_holder.pack(fill="x", padx=22, pady=(0, 6), before=area)
    if v["keys"] != keys or not v["canvas"] or not v["canvas"].winfo_exists():
        for w in tabs_holder.winfo_children():
            w.destroy()
        c = tk.Canvas(tabs_holder, height=h, bg=BG, highlightthickness=0)
        c.pack(fill="x")
        v.update(keys=keys, items={}, width=0, canvas=c, busy=False, hover=None,
                 pos=float(keys.index(current)))
        c.bind("<Configure>", lambda e: build())
        c.bind("<Motion>", lambda e: motion(e))
        c.bind("<Leave>", lambda e: leave())
        c.bind("<Button-1>", lambda e: click(e))
    v["labels"] = dict(tabs)
    v["current"] = current
    if time.perf_counter() > v.get("until", 0):  # not in the middle of a slide
        v["pos"] = float(keys.index(current))
    c = v["canvas"]

    def segment(i):
        seg = (v["width"] - 8) / len(v["keys"])
        return 4 + seg * i, seg

    def build():
        w = c.winfo_width()
        if w < 40 or w == v["width"]:
            return
        v["width"] = w
        c.delete("all")
        rounded_rect(c, 1, 1, w - 1, h - 1, int(12 * sk), fill=CARD, outline=BORDER)
        x, seg = segment(v["pos"])
        v["items"] = {"pill": rounded_rect(c, x, 4, x + seg, h - 4, int(9 * sk), fill=ACCENT,
                                           outline="")}
        for i, key in enumerate(v["keys"]):
            sx, seg = segment(i)
            v["items"][key] = c.create_text(sx + seg / 2, h / 2, text=v["labels"][key],
                                            font=("Segoe UI", 9, "bold"))
        paint()

    def paint():
        if not v["items"]:
            return
        for i, key in enumerate(v["keys"]):
            on = abs(v["pos"] - i) < 0.5
            c.itemconfigure(v["items"][key], text=v["labels"][key], fill="white" if on else
                            (TEXT if v["hover"] == key else MUTED))

    def move_pill():
        if v["items"]:
            x, seg = segment(v["pos"])
            c.coords(v["items"]["pill"], *rounded_points(x, 4, x + seg, h - 4, int(9 * sk)))

    def key_at(x):
        if v["width"] < 40:
            return None
        i = int((x - 4) // ((v["width"] - 8) / len(v["keys"])))
        return v["keys"][i] if 0 <= i < len(v["keys"]) else None

    def motion(e):
        key = key_at(e.x)
        if key != v["hover"]:
            v["hover"] = key
            c.configure(cursor="hand2" if key and key != v["current"] else "")
            paint()

    def leave():
        if v["hover"] is not None:
            v["hover"] = None
            paint()

    def click(e):
        key = key_at(e.x)
        if not key or key == v["current"]:
            return
        start, end = v["pos"], float(v["keys"].index(key))
        v["current"] = key
        c.configure(cursor="")
        settings["tab"] = key
        save_settings(settings)
        v["anim"] = v.get("anim", 0) + 1
        v["until"] = time.perf_counter() + TAB_ANIMATION_MS / 1000 + 0.05
        mine = v["anim"]

        def step(k):
            if v["anim"] == mine:
                v["pos"] = start + (end - start) * k
                move_pill()
                paint()

        animate(TAB_ANIMATION_MS, step)
        show_tab(key, 1 if end > start else -1)

    v["paint"] = paint
    v["move_pill"] = move_pill
    if v["items"]:
        move_pill()
        paint()
    else:
        c.after_idle(build)


def picture_colour(image):
    """Average colour of the middle of a picture (for the group tile's band)."""
    try:
        w, h = image.width(), image.height()
        total, n = [0, 0, 0], 0
        for y in range(h // 4, h * 3 // 4, max(1, h // 10)):
            for x in range(w // 4, w * 3 // 4, max(1, w // 10)):
                px = image.get(x, y)
                if isinstance(px, str):
                    px = [int(v) for v in px.split()]
                for k in range(3):
                    total[k] += px[k]
                n += 1
        if n:
            return "#" + "".join(f"{int(v / n):02x}" for v in total)
    except Exception:
        pass
    return None


class CanvasText:
    """A canvas text item that can be used like a Label (configure/cget text and fg)."""

    def __init__(self, canvas, item, relayout=None):
        self.canvas, self.item, self.relayout = canvas, item, relayout

    def configure(self, text=None, fg=None):
        if fg == MUTED:
            fg = TEXT_2  # over a picture the normal grey is too dark
        if text is not None:
            self.canvas.itemconfigure(self.item, text=text)
        if fg is not None:
            self.canvas.itemconfigure(self.item, fill=fg)
        if self.relayout:
            self.relayout()

    def cget(self, option):
        return self.canvas.itemcget(self.item, "fill" if option == "fg" else option)


def group_tile(parent, name, g, sk):
    """Group tile: the game's icon as a cover behind everything down to the button, with
    the name, account avatars and status drawn over it, and a big Play all / Kill button."""
    h = int(244 * sk)
    rr = int(15 * sk)
    bottom_h = int(58 * sk)  # solid area for the button
    cover_h = h - bottom_h
    c = tk.Canvas(parent, height=h, bg=BG, highlightthickness=0)
    state = {"base": BORDER, "hover": False}
    group_game_icon(g.get("game", ""), 10)  # starts the download if it is missing
    icon_file = game_icon_path(g.get("game", ""))
    accounts = g.get("accounts", [])
    n = len(accounts)
    main = g.get("main") if g.get("main") in accounts else None
    description = (("★ " + (main if len(main) <= 10 else main[:9] + "…")) if main
                   else f"{n} account{'s' if n != 1 else ''}")
    title = name if len(name) <= 18 else name[:17] + "…"
    outline_offsets = [(dx, dy) for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2)
                       if (dx, dy) != (0, 0) and abs(dx) + abs(dy) <= 3]
    title_outline = [c.create_text(0, 0, text=title, fill="#05060a",
                                   font=("Segoe UI", 14, "bold")) for _ in outline_offsets]
    title_id = c.create_text(0, 0, text=title, fill="#ffffff", font=("Segoe UI", 14, "bold"))
    sub_outline = c.create_text(0, 0, text=description, fill="#05060a", anchor="w",
                                font=("Segoe UI", 9, "bold"))
    sub_id = c.create_text(0, 0, text=description, fill=TEXT_2, anchor="w",
                           font=("Segoe UI", 9, "bold"))
    slot = tk.Frame(c, bg=CARD)
    slot_id = c.create_window(0, 0, window=slot, anchor="s")
    memory = {"state": None, "tile": True, "width": 150}
    look = {"chip": mix("#000000", BG, 0.55), "w": 0}
    av = int(22 * sk)
    step_x = int(av * 0.66)
    shown = accounts[:4]
    extra = n - len(shown)
    stack_w = (av + step_x * (len(shown) - 1 + (1 if extra else 0))) if shown else 0
    pictures = []

    def layout_row():
        """Centres the avatars + status text under the name."""
        w = look["w"]
        if w < 20:
            return
        y = cover_h - int(24 * sk)
        text_w = int(c.tk.call("font", "measure", ("Segoe UI", 9, "bold"),
                               c.itemcget(sub_id, "text")))
        gap = int(6 * sk) if shown else 0
        x = (w - (stack_w + gap + text_w)) / 2
        c.delete("stack")
        for i, k in enumerate(shown):
            ax = x + i * step_x
            colour = AVATAR_COLOURS[sum(map(ord, k)) % len(AVATAR_COLOURS)]
            picture = cached_picture(ACCOUNTS / k / "avatar.png", av - 2)
            c.create_oval(ax - 1.5, y - av / 2 - 1.5, ax + av + 1.5, y + av / 2 + 1.5,
                          fill=mix(BG, CARD, 0.5), outline="", tags="stack")
            c.create_oval(ax, y - av / 2, ax + av, y + av / 2, outline="", tags="stack",
                          fill=mix(CARD, colour, 0.35) if picture else colour)
            if picture:
                c.create_image(ax + av / 2, y, image=picture, tags="stack")
                pictures.append(picture)
            else:
                c.create_text(ax + av / 2, y, text=k[0].upper(), fill="white",
                              font=("Segoe UI", 7, "bold"), tags="stack")
        if extra:
            ax = x + len(shown) * step_x
            c.create_oval(ax, y - av / 2, ax + av, y + av / 2, fill=BORDER, outline="",
                          tags="stack")
            c.create_text(ax + av / 2, y, text=f"+{extra}", fill=TEXT,
                          font=("Segoe UI", 7, "bold"), tags="stack")
        c.coords(sub_id, x + stack_w + gap, y)
        c.coords(sub_outline, x + stack_w + gap + 1, y + 1)
        c.itemconfigure(sub_outline, text=c.itemcget(sub_id, "text"))
        c.tag_raise("stack")
        c.tag_raise(sub_outline)
        c.tag_raise(sub_id)

    subtitle = CanvasText(c, sub_id, layout_row)

    def settle():
        look["job"] = None
        try:
            draw(final=True)
        except tk.TclError:  # the tile is gone already
            pass

    def draw(_e=None, final=False):
        w = c.winfo_width()
        if w < 20:
            return
        look["w"] = w
        c.delete("bg")
        rounded_rect(c, 1, 1, w - 1, h - 1, rr, fill=CARD, outline="", tags="bg")
        cover = None
        if icon_file:
            # making the cover for a new width takes a moment: while the window is being
            # resized the previous one stays, and the right one is made when it stops
            cover = cover_picture(icon_file, w - 2, cover_h, rr, keep=True,
                                  only_cached=bool(look.get("cover")) and not final)
            if cover:
                look["cover"] = cover
            else:
                cover = look.get("cover")
                if look.get("job"):
                    c.after_cancel(look["job"])
                look["job"] = c.after(160, settle)
        if cover:
            c.create_image(1 + (w - 2) // 2, 1, image=cover, anchor="n", tags="bg")
            c.cover = cover
        else:  # no game: a soft violet glow with the group sign
            for y in range(1, cover_h, 2):
                t = y / cover_h
                inset = rr - math.sqrt(max(0, rr * rr - (rr - y) ** 2)) if y < rr else 0
                c.create_line(1 + inset, y, w - 1 - inset, y, width=2, tags="bg",
                              fill=mix(mix(CARD, VIOLET, 0.42), CARD, t ** 1.2))
            c.create_text(w / 2, cover_h * 0.36, text="◈", fill=mix(CARD, VIOLET, 0.9),
                          font=("Segoe UI Symbol", 34), tags="bg")
        rounded_rect(c, 1, 1, w - 1, h - 1, rr, fill="", tags=("bg", "outline"),
                     outline=state["base"] if not state["hover"] or state["base"] != BORDER
                     else BORDER_HOVER)
        bs = int(26 * sk)
        for i, (glyph, tag) in enumerate((("✕", "remove"), ("✎", "edit"), ("", "friends"))):
            x2 = w - int(10 * sk) - i * (bs + int(6 * sk))
            y1 = int(9 * sk)
            c.create_oval(x2 - bs, y1, x2, y1 + bs, fill=look["chip"],
                          outline=mix(look["chip"], "#ffffff", 0.25),
                          tags=("bg", tag, tag + "_bg"))
            if glyph:
                c.create_text(x2 - bs / 2, y1 + bs / 2, text=glyph, fill="#ffffff",
                              font=("Segoe UI Symbol", 9), tags=("bg", tag))
            else:
                people_glyph(c, x2 - bs / 2, y1 + bs / 2, sk, ("bg", tag))
        c.tag_lower("bg")
        ty = cover_h - int(52 * sk)
        for item, (dx, dy) in zip(title_outline, outline_offsets):
            c.coords(item, w / 2 + dx * 0.75, ty + dy * 0.75)
            c.tag_raise(item)
        c.coords(title_id, w / 2, ty)
        c.tag_raise(title_id)
        layout_row()
        c.coords(slot_id, w / 2, h - int(12 * sk))
        width = w - int(28 * sk)
        if abs(width - memory["width"]) > 2:
            memory["width"] = width
            memory["state"] = None  # rebuild the button at the new width
            show_states()

    c.bind("<Configure>", throttled(c, draw))
    c.pictures = pictures
    for tag, colour, action in (("remove", RED, lambda: remove_group(name)),
                                ("edit", ACCENT, lambda: edit_group(name)),
                                ("friends", GREEN, lambda: show_friends(("group", name)))):
        c.tag_bind(tag, "<Enter>", lambda e, t=tag, col=colour: (
            [fade_colour(c, i, col) for i in c.find_withtag(t + "_bg")],
            c.configure(cursor="hand2")))
        c.tag_bind(tag, "<Leave>", lambda e, t=tag: (
            [fade_colour(c, i, look["chip"]) for i in c.find_withtag(t + "_bg")],
            c.configure(cursor="")))
        c.tag_bind(tag, "<Button-1>", lambda e, a=action: a())

    def hover_check(_e=None):
        w = c.winfo_containing(*c.winfo_pointerxy())
        on = False
        while w:
            if w is c:
                on = True
                break
            w = w.master
        if on != state["hover"]:
            state["hover"] = on
            for item in c.find_withtag("outline"):
                fade_colour(c, item, BORDER_HOVER if on and state["base"] == BORDER
                            else state["base"], "outline")

    def set_outline(colour):
        state["base"] = colour
        for item in c.find_withtag("outline"):
            c.itemconfigure(item, outline=BORDER_HOVER if state["hover"] and colour == BORDER
                            else colour)

    c.set_outline = set_outline
    for w in (c, slot):
        w.bind("<Enter>", lambda e: c.after_idle(hover_check), add="+")
        w.bind("<Leave>", lambda e: c.after_idle(hover_check), add="+")
    group_states[name] = (c, subtitle, description, slot, memory)
    return c


def new_group_tile(parent, sk):
    """Dashed "New group" tile."""
    return add_tile(parent, sk, "New group", lambda: edit_group())


def tile_grid(sk):
    tiles = tk.Frame(account_list, bg=BG)
    tiles.pack(fill="x", pady=(0, 5))
    tiles.grid_columnconfigure(0, weight=1, uniform="tile")
    tiles.grid_columnconfigure(1, weight=1, uniform="tile")
    return tiles


def set_clicker_enabled(v):
    settings["clicker_enabled"] = v
    save_settings(settings)
    if not v:
        toggle_clicker(False)
    refresh()


def set_autorejoin_enabled(v):
    settings["autorejoin_enabled"] = v
    save_settings(settings)
    if not v:
        rejoin_due.clear()
    else:
        for pid in list(in_game):
            watch_exit(pid)
    refresh()


# Add-ons: extra tools that can be turned on. A new add-on is one more entry here:
# its setting (on/off), how it looks, and the panel shown while it is on.
ADDONS = [
    {"setting": "clicker_enabled", "icon": "clicker", "glyph": "➤", "colour": "VIOLET",
     "title": "Auto clicker",
     "text": "Clicks for you, only over Roblox windows. F6 starts and stops it.",
     "note": "Use at your own risk: many games do not allow auto clickers.",
     "toggle": lambda v: set_clicker_enabled(v),
     "panel": lambda sk, parent, card_canvas: clicker_controls(sk, parent, card_canvas),
     "panel_height": 60},
    {"setting": "autorejoin_enabled", "icon": "rejoin", "glyph": "↻", "colour": "GREEN",
     "title": "Auto rejoin",
     "text": "Starts a game again after a crash. Leaving the game yourself does not rejoin.",
     "note": "Waits 15 s, at most 5 tries in 10 minutes.",
     "toggle": lambda v: set_autorejoin_enabled(v)},
]


AMBER = "#f5a524"


def addon_tile(parent, sk, addon, height):
    """An add-on as a tile (two per row, like accounts and groups): icon, switch, name,
    what it does, a short warning, and its own controls while it is on."""
    enabled = bool(settings.get(addon["setting"]))
    c, inner, hook_hover = card(parent, height_px=height, radius=20)
    c.set_outline(mix(BORDER, ACCENT, 0.6) if enabled else BORDER)
    for item in c.find_all():  # content starts at the top of the tile, not in its middle
        if c.type(item) == "window":
            c.coords(item, int(14 * sk), int(14 * sk))
            c.itemconfigure(item, anchor="nw")
    head_row = tk.Frame(inner, bg=CARD)
    head_row.pack(fill="x")
    d = int(38 * sk)
    picture = icon_picture(addon["icon"], d, CARD, 1.0 if enabled else 0.55)
    icon = tk.Label(head_row, image=picture, bg=CARD, bd=0)
    icon.picture = picture  # keep a reference
    icon.pack(side="left")
    toggle_switch(head_row, enabled, addon["toggle"]).pack(side="right", anchor="n",
                                                         pady=(int(2 * sk), 0))
    top = tk.Frame(inner, bg=CARD)
    top.pack(anchor="w", pady=(int(8 * sk), 0))
    tk.Label(top, text=addon["title"], bg=CARD, fg=TEXT if enabled else TEXT_2,
             font=("Segoe UI", 11, "bold")).pack(side="left")
    pw, ph = int(30 * sk), int(15 * sk)
    pill = tk.Canvas(top, width=pw, height=ph, bg=CARD, highlightthickness=0)
    colour = GREEN if enabled else FAINT
    rounded_rect(pill, 0, 0, pw - 1, ph - 1, ph // 2,
                 fill=mix(CARD, colour, 0.2 if enabled else 0.12), outline="")
    pill.create_text(pw // 2, ph // 2, text="ON" if enabled else "OFF", fill=colour,
                     font=("Segoe UI", 7, "bold"))
    pill.pack(side="left", padx=(7, 0))
    tk.Label(inner, text=addon["text"], bg=CARD, fg=MUTED, font=("Segoe UI", 8),
             justify="left", wraplength=int(168 * sk)).pack(anchor="w", pady=(2, 0))
    if addon.get("note"):
        tint = mix(CARD, AMBER, 0.09)
        box, note = tint_box(inner, tint, outline=mix(CARD, AMBER, 0.2), radius=10, padx=8,
                             pady=4)
        box.pack(anchor="w", fill="x", pady=(int(8 * sk), 0))
        tk.Label(note, text="⚠", bg=tint, fg=AMBER, font=("Segoe UI Symbol", 7)).pack(
            side="left", anchor="n", padx=(0, 4))
        tk.Label(note, text=addon["note"], bg=tint, fg=TEXT_2, font=("Segoe UI", 7),
                 justify="left", wraplength=int(146 * sk)).pack(side="left")
    if enabled and addon.get("panel"):
        addon["panel"](sk, tk.Frame(inner, bg=CARD), c)
    hook_hover(inner)
    return c


def addons_view(sk):
    on = sum(bool(settings.get(a["setting"])) for a in ADDONS)
    head = tk.Frame(account_list, bg=BG)
    head.pack(fill="x", padx=2, pady=(0, 4))
    tk.Label(head, text="Extra tools for Multi Roblox. Turn on the ones you want.", bg=BG,
             fg=MUTED, font=("Segoe UI", 9)).pack(side="left")
    tk.Label(head, text=f"{on} of {len(ADDONS)} on", bg=BG, fg=GREEN if on else FAINT,
             font=("Segoe UI", 8, "bold")).pack(side="right")
    gap = int(4 * sk)
    tiles = tile_grid(sk)
    # all tiles are as tall as the tallest one, so the rows stay even
    height = 186 + (70 if any(settings.get(a["setting"]) and a.get("panel") for a in ADDONS)
                    else 0)
    for i, addon in enumerate(ADDONS):
        col = i % 2
        addon_tile(tiles, sk, addon, height).grid(
            row=i // 2, column=col, sticky="ew", padx=(0, gap) if col == 0 else (gap, 0), pady=gap)
    col = len(ADDONS) % 2
    soon = add_tile(tiles, sk, "More add-ons are coming", lambda: None)
    soon.configure(height=int((height if col else 84) * sk), cursor="")
    for event in ("<Enter>", "<Leave>", "<Button-1>"):
        soon.unbind(event)
    soon.grid(row=len(ADDONS) // 2, column=col, columnspan=1 if col else 2, sticky="nsew",
              padx=0 if not col else (gap, 0), pady=gap)


def refresh(to_top=False):
    global account_list
    for widget in account_list.winfo_children():
        widget.destroy()
    states.clear()
    group_states.clear()
    account_cards.clear()
    accounts = ordered_accounts()
    counter.set(f"{len(accounts)}" if accounts else "")
    sk = root.winfo_fpixels("1i") / 96
    if not accounts:
        tabs_holder.pack_forget()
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
    on = sum(bool(settings.get(a["setting"])) for a in ADDONS)
    tabs = [("accounts", f"☺  Accounts  {len(accounts)}"),
            ("groups", f"◈  Groups  {len(settings['groups'])}"),
            ("addons", "✦  Add-ons" + (f"  {on}" if on else ""))]
    current = settings.get("tab", "accounts")
    if current == "clicker":  # the tab from earlier 1.0.6 builds
        current = "addons"
    if current not in [k for k, _ in tabs]:
        current = "accounts"
    tab_bar(sk, tabs, current)
    gap = int(5 * sk)
    real_list = account_list
    tab_frames.clear()
    try:
        for key, _ in tabs:
            frame = tk.Frame(real_list, bg=BG)
            tab_frames[key] = frame
            account_list = frame  # the builders below add to account_list
            if key == "addons":
                addons_view(sk)
            elif key == "groups":
                names = sorted(settings["groups"], key=str.lower)
                if not names:
                    tk.Label(frame, text="Group accounts to launch them one after another.",
                             bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", padx=2,
                                                                         pady=(2, 6))
                tiles = tile_grid(sk)
                for i, name in enumerate(names):
                    col = i % 2
                    group_tile(tiles, name, settings["groups"][name], sk).grid(
                        row=i // 2, column=col, sticky="ew",
                        padx=(0, gap) if col == 0 else (gap, 0), pady=gap)
                col = len(names) % 2
                new_group_tile(tiles, sk).grid(row=len(names) // 2, column=col, sticky="nsew",
                                               padx=(0, gap) if col == 0 else (gap, 0), pady=gap)
            else:  # accounts as square tiles, two per row
                tiles = tile_grid(sk)
                account_grid[0] = tiles
                for index, name in enumerate(accounts, 1):
                    c = account_tile(tiles, name, index, sk)
                    col = (index - 1) % 2
                    c.grid(row=(index - 1) // 2, column=col, sticky="ew",
                           padx=(0, gap) if col == 0 else (gap, 0), pady=gap)
                    account_cards.append((name, c))
                if len(accounts) % 2:
                    add_tile(tiles, sk).grid(row=len(accounts) // 2, column=1, sticky="nsew",
                                             padx=(gap, 0), pady=gap)
    finally:
        account_list = real_list
    transition[0] += 1  # a running tab change is cancelled by the rebuild
    if curtain[0] is not None:
        try:
            curtain[0].destroy()
        except tk.TclError:
            pass
        curtain[0] = None
    shown_tab[0] = current
    tab_frames[current].pack(fill="x")
    settle_list(to_top)
    refresh_states_now()


tab_frames = {}
shown_tab = [None]
TAB_ANIMATION_MS = 300


def ease_in_out(t):
    t = min(1.0, max(0.0, t))
    return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


precise_timer = {"users": 0}


def precise_timer_on(on):
    """Windows normally wakes timers only every ~15.6 ms (about 64 uneven frames a second).
    During an animation the 1 ms timer is switched on, so frames come evenly, as fast as the
    monitor can show them; it is switched off again right after (saves battery)."""
    try:
        winmm = ctypes.windll.winmm
        if on:
            if precise_timer["users"] == 0:
                winmm.timeBeginPeriod(1)
            precise_timer["users"] += 1
        elif precise_timer["users"] > 0:
            precise_timer["users"] -= 1
            if precise_timer["users"] == 0:
                winmm.timeEndPeriod(1)
    except Exception:
        pass


def animate(duration_ms, step, done=None):
    """Time-based animation: step(progress 0..1) every frame; never slows down if a frame
    is late, it just catches up."""
    start = time.perf_counter()
    precise_timer_on(True)
    finished = [False]

    def finish():
        if not finished[0]:
            finished[0] = True
            precise_timer_on(False)

    def frame():
        t = (time.perf_counter() - start) * 1000 / duration_ms
        try:
            step(ease_in_out(t))
        except Exception:
            finish()
            raise  # written to lag.log
        if t < 1:
            root.after(4, frame)
        else:
            finish()
            if done:
                done()

    frame()


def show_tab(key, direction=1):
    """Shows an already built tab with a cross-fade: a borderless window in the background
    colour over the list fades in (the old tab dims away), the tab is swapped under it, and
    it fades out again (the new tab appears). Windows draws the fading with the graphics
    card, and the tiles never move, so nothing tears."""
    if key not in tab_frames:
        refresh(to_top=True)
        return
    old_key = shown_tab[0] if shown_tab[0] in tab_frames else None
    new = tab_frames[key]
    shown_tab[0] = key
    transition[0] += 1
    mine = transition[0]

    def swap():
        for frame in tab_frames.values():
            if frame is not new:
                frame.pack_forget()
        if new.winfo_manager() != "pack":
            new.pack(fill="x")
        settle_list(True)

    if old_key is None or old_key == key or not list_canvas.winfo_ismapped():
        swap()
        return
    veil = curtain[0]
    if veil is None or not veil.winfo_exists():
        veil = tk.Toplevel(root, bg=BG)
        veil.withdraw()  # hidden until it is transparent and in place (no flash)
        veil.overrideredirect(True)
        try:
            veil.attributes("-alpha", 0.0)
        except tk.TclError:  # no transparency: just swap
            veil.destroy()
            swap()
            return
        veil.bind("<Button-1>", lambda e: None)
        curtain[0] = veil
    try:
        start_alpha = float(veil.attributes("-alpha"))
    except (tk.TclError, ValueError):
        start_alpha = 0.0
    veil.geometry(f"{list_canvas.winfo_width()}x{list_canvas.winfo_height()}"
                  f"+{list_canvas.winfo_rootx()}+{list_canvas.winfo_rooty()}")
    veil.deiconify()
    veil.lift(root)
    state = {"swapped": False}
    # if a fade is already halfway, carry on from its current darkness
    first_half = max(0.0, min(0.5, start_alpha * 0.5))

    def step(k):
        if transition[0] != mine or not veil.winfo_exists():
            return
        k = first_half + (1 - first_half) * k
        if k < 0.5:
            alpha = k / 0.5  # old tab fades away
        else:
            if not state["swapped"]:
                state["swapped"] = True
                swap()
            alpha = 1 - (k - 0.5) / 0.5  # new tab appears
        veil.attributes("-alpha", max(0.0, min(1.0, alpha)))
        veil.geometry(f"+{list_canvas.winfo_rootx()}+{list_canvas.winfo_rooty()}")

    def done():
        if transition[0] != mine:
            return
        if not state["swapped"]:
            swap()
        try:
            veil.attributes("-alpha", 0.0)
            veil.withdraw()
        except tk.TclError:
            pass

    animate(TAB_ANIMATION_MS, step, done)


curtain = [None]
transition = [0]


def settle_list(to_top=False):
    """After rebuilding: work out sizes now and repaint, so nothing is left half drawn."""
    try:
        account_list.update_idletasks()
        list_canvas.configure(scrollregion=list_canvas.bbox("all"))
        if to_top or account_list.winfo_reqheight() <= list_canvas.winfo_height():
            list_canvas.yview_moveto(0)
    except tk.TclError:
        pass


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
            tries = games.setdefault("cmd_tries", {})
            for pid, _ in found:
                if not command_lines.get(pid) and tries.get(pid, 0) < 5:
                    tries[pid] = tries.get(pid, 0) + 1
                    try:
                        command_lines[pid] = command_line(pid)
                    except Exception:
                        command_lines[pid] = ""
            for pid in list(command_lines):
                if pid not in {p for p, _ in found}:
                    del command_lines[pid]
                    tries.pop(pid, None)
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


minimized = {"on": False}


def visible_game_windows():
    """The visible windows of the running Roblox games."""
    try:
        pids = {p for p, _ in list_games()}
    except Exception:
        pids = set()
    found = []
    if not pids:
        return found
    u32 = ctypes.windll.user32
    PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(hwnd, _):
        pid = wintypes.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pids and u32.IsWindowVisible(hwnd):
            found.append(hwnd)
        return True

    u32.EnumWindows(PROC(cb), 0)
    return found


def show_minimize_button():
    if minimized["on"]:
        minimize_btn.set_look("restore", "Restore")
    else:
        minimize_btn.set_look("minimize", "Minimize")


def minimize_games():
    """Minimizes all game windows; the same button then brings them back."""
    windows_now = visible_game_windows()
    if not windows_now and not minimized["on"]:
        status.set("No games are running.")
        return
    u32 = ctypes.windll.user32
    if minimized["on"]:
        hidden = [h for h in windows_now if u32.IsIconic(h)]
        for hwnd in hidden:
            u32.ShowWindow(hwnd, 9)  # SW_RESTORE
        minimized["on"] = False
        show_minimize_button()
        status.set(f"Restored {len(hidden)} game window" + ("s." if len(hidden) != 1 else "."))
        return
    if not windows_now:
        status.set("No games are running.")
        return
    for hwnd in windows_now:
        u32.ShowWindow(hwnd, 6)  # SW_MINIMIZE
    minimized["on"] = True
    show_minimize_button()
    status.set(f"Minimized {len(windows_now)} game window" + ("s" if len(windows_now) != 1 else "")
               + ". Click Restore to bring them back.")


def sync_minimized():
    """The button goes back to Minimize when the windows were restored another way
    (clicked in the taskbar, Arrange, Play) or the games were closed."""
    if not minimized["on"]:
        return
    try:
        u32 = ctypes.windll.user32
        if not any(u32.IsIconic(h) for h in visible_game_windows()):
            minimized["on"] = False
            show_minimize_button()
    except Exception:
        pass


# ---------- Updates (GitHub Releases; installed only after the user clicks Update)
update_info = {}


def version_tuple(w):
    return tuple(int(x) for x in re.findall(r"\d+", w)[:4])


def signature_of(body):
    found = re.search(r"sha256-signature[:\s]+([A-Za-z0-9+/]{86}==)", body or "")
    return found.group(1) if found else None


def strip_checks(body):
    """Release notes without the checksum and signature lines."""
    body = re.sub(r"sha256-signature[:\s]+\S+", "", body or "")
    return re.sub(r"sha256[:\s]+[0-9a-fA-F]{64}", "", body).strip()


def update_is_signed(version, sha, signature):
    """True when the installer's checksum carries the author's signature. Releases from before
    signing started (and a build without a key) are accepted by their checksum alone."""
    if not UPDATE_PUBLIC_KEY or version_tuple(version) < version_tuple(SIGNED_FROM):
        return True
    if not sha or not signature:
        return False
    try:
        import base64
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        Ed25519PublicKey.from_public_bytes(base64.b64decode(UPDATE_PUBLIC_KEY)).verify(
            base64.b64decode(signature), bytes.fromhex(sha))
        return True
    except Exception:
        return False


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
                         sha=sha.group(1).lower() if sha else None, sig=signature_of(notes),
                         notes=strip_checks(notes))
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
        if not update_is_signed(update_info["version"], update_info.get("sha"),
                                update_info.get("sig")):
            installer.unlink(missing_ok=True)
            raise RuntimeError("This update is not signed by the author, so it was not "
                               "installed.")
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
    ask_update()


def close_pages():
    """Back to the main screen (so the download card is visible)."""
    for page in list(open_pages):
        page.destroy()


def begin_update():
    if update_info.get("state") != "new":
        return
    close_pages()
    if settings.get("skip_version"):
        settings["skip_version"] = ""
        save_settings(settings)
    update_info.update(state="downloading", progress=0)
    show_update_bar()
    threading.Thread(target=download_and_install, daemon=True).start()


def handle_updates():
    """Main thread: reacts to the background check / download."""
    state_name = update_info.get("state")
    if state_name == "new" and (not update_info.get("shown") or update_info.get("manual")):
        update_info["shown"] = True
        show_update_bar()
        if update_info.pop("manual", False):  # asked from Settings, which covers the card
            if EXE:
                ask_update()
            else:
                notice(f"Version {update_info['version']} is here",
                       "Go back to the main screen and press Update.")
    elif state_name in ("none", "error") and update_info.pop("manual", False):
        if state_name == "none":
            notice("You are up to date", f"{VERSION} is the newest version.", icon=("✓", GREEN))
        else:
            reason = update_info.get("error", "")
            if "CERTIFICATE_VERIFY_FAILED" in reason:
                reason = ("This PC does not trust the HTTPS certificate of GitHub. Update Windows, "
                          "check the date and time, or turn off HTTPS scanning in the antivirus.")
            notice("Could not check for updates", reason, icon=("!", RED))
    elif state_name == "downloading":
        pass  # the card draws the progress by itself
    elif state_name == "ready":
        update_info["state"] = "installing"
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
            notice("Could not start the installer", str(err))
            return
        root.after(150, lambda: (root.destroy(), os._exit(0)))
    elif state_name == "download_failed":
        if update_info.get("rollback"):
            update_info.clear()
            update_bar.pack_forget()
        else:
            update_info["state"] = "new"
            show_update_bar()
        notice("The update did not work", update_info.get("error", ""))
    root.after(400, handle_updates)


update_view = {"shown": 0.0}  # progress as drawn (glides towards the real one)


def update_lines():
    """The change lines of the update that is on offer, without the checksum lines."""
    lines = [l.strip().lstrip("-*• ").strip() for l in update_info.get("notes", "").splitlines()]
    return [l for l in lines if l and "sha256" not in l.lower() and not l.startswith("#")
            and not re.fullmatch(r"(version\s*)?v?\d+(\.\d+)+", l, re.I)]


def important_update():
    return is_important(update_lines())


def show_update_bar():
    """Card above the Join field: a new version is available / downloading / installing."""
    for w in update_bar.winfo_children():
        w.destroy()
    sk = root.winfo_fpixels("1i") / 96
    h = int(66 * sk)
    c = tk.Canvas(update_bar, height=h, bg=BG, highlightthickness=0)
    c.pack(fill="x")
    fill = mix(CARD, ACCENT, 0.14)
    busy = update_info.get("state") in ("downloading", "ready", "installing")
    version = update_info.get("version", "")
    left = int(64 * sk)
    if not busy:
        holder = tk.Frame(c, bg=fill)
        button(holder, "Update", ACCENT, start_update, width_px=88, height_px=34).pack()
        holder_id = c.create_window(0, 0, window=holder, anchor="e")
    update_view["shown"] = 0.0

    def draw(_e=None):
        w = c.winfo_width()
        if w < 50:
            return
        c.delete("card")
        rounded_rect(c, 1, 1, w - 1, h - 1, int(15 * sk), fill=fill,
                     outline=mix(BORDER, ACCENT, 0.65), tags="card")
        d = int(36 * sk)
        x, cy = int(14 * sk), h / 2
        c.create_oval(x, cy - d / 2, x + d, cy + d / 2, fill=ACCENT, outline="", tags="card")
        # arrow drawn as a shape, so it looks the same on every PC (down = downloading)
        k = d * 0.2 * (1 if busy else -1)
        ax = x + d / 2
        c.create_line(ax, cy - k * 1.25, ax, cy + k * 1.25, fill="white",
                      width=max(2, int(2.4 * sk)), capstyle="round", tags="card")
        c.create_line(ax - abs(k), cy + k * 0.25, ax, cy + k * 1.25, ax + abs(k), cy + k * 0.25,
                      fill="white", width=max(2, int(2.4 * sk)), capstyle="round",
                      joinstyle="round", tags="card")
        if busy:
            c.create_text(left, int(22 * sk), anchor="w", fill=TEXT, tags=("card", "title"),
                          font=("Segoe UI", 10, "bold"))
            c.create_text(w - int(16 * sk), int(22 * sk), anchor="e", fill=TEXT_2,
                          tags=("card", "percent"), font=("Segoe UI", 10, "bold"))
            y = int(45 * sk)
            c.create_line(left + 3, y, w - int(19 * sk), y, fill=mix(fill, BORDER, 0.9),
                          width=int(6 * sk), capstyle="round", tags="card")
            c.create_line(left + 3, y, left + 4, y, fill=ACCENT, width=int(6 * sk),
                          capstyle="round", tags=("card", "bar"))
        else:
            c.create_text(left, int(23 * sk), anchor="w", fill=TEXT, tags="card",
                          text=(f"Important update {version} is here" if important_update()
                                else f"Version {version} is here"),
                          font=("Segoe UI", 11, "bold"))
            c.create_text(left, int(43 * sk), anchor="w", text="See what's new", tags=(
                "card", "news"), fill=lighten(ACCENT, 50), font=("Segoe UI", 9))
            c.create_text(w - int(18 * sk), cy, text="✕", fill=MUTED,
                          font=("Segoe UI Symbol", 10), tags=("card", "later"))
            c.coords(holder_id, w - int(36 * sk), cy)

    def glide():
        """Moves the progress bar smoothly between the steps of the download."""
        if not c.winfo_exists():
            return
        state_name = update_info.get("state")
        goal = 100 if state_name in ("ready", "installing") else update_info.get("progress", 0)
        update_view["shown"] += (goal - update_view["shown"]) * 0.15
        now = update_view["shown"]
        w = c.winfo_width()
        x1, x2, y = left + 3, w - int(19 * sk), int(45 * sk)
        c.coords("bar", x1, y, x1 + max(1, (x2 - x1) * now / 100), y)
        c.itemconfigure("title", text="Installing, the app will restart" if goal == 100
                        else f"Downloading version {version}")
        c.itemconfigure("percent", text="" if goal == 100 else f"{round(now)}%")
        root.after(30, glide)

    c.bind("<Configure>", draw)
    for tag, action, over, normal in (
            ("news", show_changelog, TEXT, lighten(ACCENT, 50)),
            ("later", update_bar.pack_forget, TEXT, MUTED)):
        c.tag_bind(tag, "<Enter>", lambda e, t=tag, col=over: (
            c.itemconfigure(t, fill=col), c.configure(cursor="hand2")))
        c.tag_bind(tag, "<Leave>", lambda e, t=tag, col=normal: (
            c.itemconfigure(t, fill=col), c.configure(cursor="")))
        c.tag_bind(tag, "<Button-1>", lambda e, f=action: f())
    if busy:
        glide()
    if not update_bar.winfo_ismapped():
        update_bar.pack(fill="x", padx=22, pady=(14, 0), before=middle)


def ask_update():
    """Card asking to install the update, with the list of changes."""
    sk = root.winfo_fpixels("1i") / 96
    d = Window(root, bg=BG, padx=int(24 * sk), pady=int(22 * sk))
    d.title("Update")
    tk.Label(d, text=(f"Important update to {update_info['version']}?" if important_update()
                      else f"Update to {update_info['version']}?"), bg=BG, fg=TEXT,
             font=("Segoe UI", 17, "bold")).pack(anchor="w")
    tk.Label(d, text=f"You have {VERSION}. This is what is new:", bg=BG, fg=MUTED,
             font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 12))
    lines = update_lines()
    if lines:
        box_w, box_h = int(392 * sk), int(250 * sk)
        frame = tk.Canvas(d, width=box_w, height=box_h, bg=BG, highlightthickness=0)
        frame.pack(anchor="w")
        inset = int(10 * sk)
        view = tk.Canvas(frame, bg=CARD, highlightthickness=0, width=box_w - 2 * inset - int(8 * sk),
                         height=box_h - 2 * inset)
        frame.create_window(inset, inset, window=view, anchor="nw")
        view_w = box_w - 2 * inset - int(8 * sk)
        end = draw_change_lines(view, lines, int(6 * sk), int(8 * sk), view_w, sk) + int(2 * sk)
        box_h = min(box_h, end + 2 * inset)  # a short list gets a short box
        frame.configure(height=box_h)
        rounded_rect(frame, 1, 1, box_w - 1, box_h - 1, int(16 * sk), fill=CARD, outline=BORDER,
                     tags="bg")
        frame.tag_lower("bg")
        view_h = box_h - 2 * inset
        view.configure(height=view_h)
        view.configure(scrollregion=(0, 0, view_w, max(end, view_h)))
        if end > view_h:
            def move_thumb(*_):
                first, last = view.yview()
                top = inset + first * (box_h - 2 * inset)
                bottom = inset + last * (box_h - 2 * inset)
                frame.delete(thumb_tag)
                rounded_rect(frame, box_w - inset - 4 * sk, top + 2, box_w - inset + 1 * sk,
                             bottom - 2, 2, fill=mix(CARD, TEXT, 0.3), outline="", tags=thumb_tag)

            thumb_tag = "thumb"
            view.configure(yscrollcommand=move_thumb)
            move_thumb()

            def wheel(e):
                wheel_scroll(view, e)

            d.bind("<MouseWheel>", wheel)
            view.bind("<MouseWheel>", wheel)
            frame.bind("<MouseWheel>", wheel)
            hint = "Scroll to see everything"
            tk.Label(d, text=hint, bg=BG, fg=FAINT, font=("Segoe UI", 8)).pack(anchor="w",
                                                                                pady=(4, 0))
    tk.Label(d, text="Multi Roblox closes, updates and opens again.\n"
                     "Running games keep running.", bg=BG, fg=MUTED, justify="left",
             font=("Segoe UI", 9)).pack(anchor="w", pady=(10, 14))
    row_frame = tk.Frame(d, bg=BG)
    row_frame.pack(fill="x")

    def go(_e=None):
        d.destroy()
        begin_update()

    button(row_frame, "Update now", ACCENT, go, width_px=112, height_px=38).pack(side="right")
    button(row_frame, "Not now", BORDER, d.destroy, width_px=92, height_px=38).pack(
        side="right", padx=8)
    d.bind("<Return>", go)
    d.bind("<Escape>", lambda e: d.destroy())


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
                          "sig": signature_of(release.get("body") or ""),
                          "date": str(release.get("published_at", ""))[:10]})
        found.sort(key=lambda x: version_tuple(x["version"]), reverse=True)
        rollback_list.update(state="done", versions=found)
    except Exception as err:
        rollback_list.update(state="error", error=str(err))


def open_rollback(parent=None):
    if not REPO:
        notice("Updates are not set up yet")
        return
    if update_info.get("state") in ("downloading", "ready", "installing"):
        return
    rollback_list.clear()
    rollback_list["state"] = "loading"
    threading.Thread(target=fetch_old_versions, daemon=True).start()
    sk = root.winfo_fpixels("1i") / 96
    d = Window(parent or root, bg=BG, padx=int(22 * sk), pady=int(18 * sk))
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

        def install():
            newest = update_info.get("version") if update_info.get("state") == "new" else VERSION
            settings["skip_version"] = max(newest, VERSION, key=version_tuple)
            save_settings(settings)
            close_pages()
            update_info.clear()
            update_info.update(state="downloading", progress=0, rollback=True, **item)
            show_update_bar()
            threading.Thread(target=download_and_install, daemon=True).start()

        confirm(f"Install {item['version']} instead of {VERSION}?",
                "Multi Roblox closes, installs it and opens again. Running games keep running.",
                "Install", install, colour=ACCENT)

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
                content = strip_checks(release.get("body") or "")
                lines = [l.strip(" -*•\t") for l in content.splitlines() if l.strip(" -*•\t")]
                # a bare "Version 1.0.7" / "v1.0.7" / "# ..." heading line is not a change
                lines = [l for l in lines if not re.fullmatch(r"(version\s*)?v?\d+(\.\d+)+", l, re.I)
                         and not l.startswith("#")]
                version_str = str(release.get("tag_name", "")).lstrip("vV")
                if version_str and lines:
                    github_changelog[version_str] = lines
    except Exception:
        pass
    github_changelog["_done"] = True


RED = "#ef4444"
CHANGE_KINDS = {"important": ("IMPORTANT", "RED"), "new": ("NEW", "GREEN"),
                "fixed": ("FIX", "AMBER"), "look": ("LOOK", "VIOLET")}


def is_important(items):
    """True when the update has a line that starts with "Important:" (it only gets a label)."""
    return any(l.partition(": ")[0].strip().lower() == "important" for l in items)


def draw_change_lines(area, items, pad_x, y, w, sk):
    """List of changes on a canvas: a coloured NEW / FIX / LOOK chip and the text; returns the
    y below the last line. Used by What's new and by the update window."""
    chip_w = int((68 if is_important(items) else 40) * sk)
    prefixed = kinds_used(items)
    # fixes first, then new things, then looks; the order inside each group is kept
    order = {"important": -1, "fixed": 0, "new": 1, "look": 2}
    items = sorted(items, key=lambda l: order.get(l.partition(": ")[0].strip().lower(), 3))
    for line in items:
        kind, _, rest = line.partition(": ")
        kind_key = kind.strip().lower()
        if kind_key not in CHANGE_KINDS or not rest:
            kind_key, rest = None, line
        rest = rest[:1].upper() + rest[1:]
        text_x = pad_x + (chip_w + int(12 * sk) if prefixed else 0)
        item = area.create_text(text_x, y, text=rest, anchor="nw", fill=TEXT_2,
                                font=("Segoe UI", 9), justify="left",
                                width=max(100, w - pad_x - text_x))
        x1, y1, x2, y2 = area.bbox(item)
        if kind_key:
            name, colour_name = CHANGE_KINDS[kind_key]
            colour = globals()[colour_name]
            line_h = int(18 * sk)
            rounded_rect(area, pad_x, y1 + 1, pad_x + chip_w, y1 + 1 + line_h, line_h / 2,
                         fill=mix(CARD, colour, 0.18), outline="")
            area.create_text(pad_x + chip_w / 2, y1 + 1 + line_h / 2, text=name,
                             fill=colour, font=("Segoe UI", 7, "bold"))
        y = max(y2, y1 + int(20 * sk)) + int(8 * sk)
    return y


def kinds_used(items):
    return any(l.partition(": ")[0].strip().lower() in ("important", "new", "fixed", "look") and ": " in l
               for l in items)


def show_changelog():
    if changelog_window[0] and changelog_window[0].winfo_exists():
        changelog_window[0].lift()
        return
    sk = root.winfo_fpixels("1i") / 96
    o = changelog_window[0] = Window(root, bg=BG, padx=int(22 * sk), pady=int(18 * sk))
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
    view = {"shown": None, "width": 0}
    o.bind("<MouseWheel>", lambda e: wheel_scroll(area, e))
    o.bind("<Escape>", lambda e: o.destroy())

    def build(_e=None):
        """Draws the whole list on one canvas (no separate widgets per line), so it appears,
        updates and scrolls in one piece."""
        w = area.winfo_width()
        if w < 50:
            return
        all_items = {k: list(v) for k, v in CHANGELOG.items()}
        for k, v in github_changelog.items():
            if k[0].isdigit():
                lines_list = all_items.setdefault(k, [])
                lines_list[:0] = [l for l in v if l not in lines_list]
        if view["shown"] == all_items and view["width"] == w:
            return  # nothing new: keep what is on the screen
        top = area.canvasy(0)
        view.update(shown=all_items, width=w)
        area.delete("all")
        pad_x, pad_y = int(18 * sk), int(16 * sk)
        y = int(5 * sk)
        for version_str in sorted(all_items, key=version_tuple, reverse=True):
            card_top = y
            y += pad_y
            head = area.create_text(pad_x, y, text=f"Version {version_str}", anchor="nw",
                                    fill=TEXT, font=("Segoe UI", 13, "bold"))
            _, hy1, hx2, hy2 = area.bbox(head)
            label = ("CURRENT", GREEN) if version_str == VERSION else (
                ("NEW", ACCENT) if version_tuple(version_str) > version_tuple(VERSION) else None)
            if label:
                chip = area.create_text(hx2 + int(14 * sk), (hy1 + hy2) / 2, text=label[0],
                                        anchor="w", fill="white", font=("Segoe UI", 7, "bold"))
                x1, y1, x2, y2 = area.bbox(chip)
                rounded_rect(area, x1 - 7, y1 - 2, x2 + 7, y2 + 2, (y2 - y1 + 4) / 2,
                             fill=label[1], outline="")
                area.tag_raise(chip)
            items = all_items[version_str]
            area.create_text(w - pad_x, (hy1 + hy2) / 2, anchor="e", fill=FAINT,
                                     text=f"{len(items)} change" + ("s" if len(items) != 1 else ""),
                                     font=("Segoe UI", 8))
            y = hy2 + int(12 * sk)
            area.create_line(pad_x, y, w - pad_x, y, fill=BORDER)
            y += int(12 * sk)
            y = draw_change_lines(area, items, pad_x, y, w, sk)
            y += pad_y - int(10 * sk)
            area.tag_lower(rounded_rect(area, 1, card_top, w - 1, y, int(18 * sk), fill=CARD,
                                        outline=BORDER))
            y += int(12 * sk)
        area.configure(scrollregion=(0, 0, w, y))
        area.yview_moveto(max(0.0, top) / max(1, y))  # stay where the reader was

    area.bind("<Configure>", build)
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


def main_layout_rects(n, area):
    """Boxes (x, y, w, h) for "Main + others" on one monitor: the first game big on the left,
    the others stacked on the right. Roblox windows cannot be made very small, so the right
    side is at least about 830 px wide on a big screen."""
    x0, y0, W, H = area
    wm = W * 3 // 5
    if W >= 1500:
        wm = min(wm, W - 830)
    boxes = [(x0, y0, wm, H)]
    ow, oh = W - wm, H
    rest = n - 1
    cols = 1 if rest <= 3 else 2
    rows_r = math.ceil(rest / cols)
    for j in range(rest):
        k, w_ = j % cols, j // cols
        w = ow // cols
        h = oh * (w_ + 1) // rows_r - oh * w_ // rows_r
        boxes.append((x0 + wm + k * w, y0 + oh * w_ // rows_r, w, h))
    return boxes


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
        main_boxes = (main_layout_rects(n, (x0, y0, W, H))
                      if layout == "main" and n > 1 else [])
        for i, hwnd in enumerate(windows_list):
            u32.ShowWindow(hwnd, 9)  # SW_RESTORE
            if layout == "main" and n > 1:
                # first account (your order) big on the left, the others on the right
                x, y, w, h = main_boxes[i]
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
            # Roblox keeps a minimum size, so a window can come out bigger than its box and spill
            # onto the next monitor or under the taskbar: push it back inside the work area
            time.sleep(0.06)
            now_rect, seen = wintypes.RECT(), wintypes.RECT()
            u32.GetWindowRect(hwnd, ctypes.byref(now_rect))
            if dwm.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(seen), ctypes.sizeof(seen)) != 0:
                seen = now_rect
            dx = dy = 0
            if seen.right > x0 + W:
                dx = x0 + W - seen.right
            if seen.left + dx < x0:
                dx = x0 - seen.left
            if seen.bottom > y0 + H:
                dy = y0 + H - seen.bottom
            if seen.top + dy < y0:
                dy = y0 - seen.top
            if dx or dy:
                u32.SetWindowPos(hwnd, 0, now_rect.left + dx, now_rect.top + dy, 0, 0,
                                 0x0001 | 0x0004 | 0x0040)  # NOSIZE | NOZORDER | SHOWWINDOW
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


def clicker_controls(sk, parent, card_canvas):
    """The auto clicker's settings, shown inside its add-on tile while it is on."""
    parent.pack(fill="x", pady=(int(8 * sk), 0))
    subtitle = tk.Label(parent, text=clicker_text(), bg=CARD, fg=MUTED, font=("Segoe UI", 8))
    subtitle.pack(anchor="w")
    row = tk.Frame(parent, bg=CARD)
    row.pack(fill="x", pady=(int(6 * sk), 0))
    slot = tk.Frame(row, bg=CARD)
    slot.pack(side="left")
    button(row, "Speed", BORDER, clicker_settings, width_px=64, height_px=30, round_=15).pack(
        side="left", padx=(8, 0))
    clicker_view.clear()
    clicker_view.update(c=card_canvas, slot=slot, subtitle=subtitle, state=None)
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
                   toggle_clicker, width_px=82, height_px=30, round_=15).pack()
            v["c"].set_outline(mix(BORDER, GREEN, 0.5) if on else mix(BORDER, ACCENT, 0.55))
        v["subtitle"].configure(text=clicker_text())
    except tk.TclError:
        pass


def clicker_loop():
    if ui_visible():
        show_clicker()
    root.after(250 if clicker["on"] else 700, clicker_loop)


def clicker_settings():
    sk = root.winfo_fpixels("1i") / 96
    d = Window(root, bg=BG, padx=int(24 * sk), pady=int(22 * sk))
    d.title("Auto clicker speed")
    d.resizable(False, False)
    d.transient(root)
    head = tk.Frame(d, bg=BG)
    head.pack(fill="x")
    picture = icon_picture("clicker", int(44 * sk), BG, 1.0)
    logo = tk.Label(head, image=picture, bg=BG, bd=0)
    logo.picture = picture  # keep a reference
    logo.pack(side="left")
    titles = tk.Frame(head, bg=BG)
    titles.pack(side="left", padx=(14, 0))
    tk.Label(titles, text="Auto clicker speed", bg=BG, fg=TEXT,
             font=("Segoe UI", 15, "bold")).pack(anchor="w")
    tk.Label(titles, text="How fast it clicks while the mouse is over a Roblox game.", bg=BG,
             fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(1, 0))

    # speed: big reading, the number of milliseconds and the quick presets
    box, speed = panel(d, 420, padx=18, pady=14, radius=26)
    box.pack(fill="x", pady=(16, 0))
    top = tk.Frame(speed, bg=CARD)
    top.pack(fill="x")
    reading = tk.Frame(top, bg=CARD)
    reading.pack(side="left")
    big = tk.Label(reading, bg=CARD, fg=TEXT, font=("Segoe UI", 28, "bold"))
    big.pack(side="left")
    unit = tk.Label(reading, bg=CARD, fg=MUTED, font=("Segoe UI", 10))
    unit.pack(side="left", padx=(8, 0), pady=(10, 0))
    tk.Label(top, text="ms", bg=CARD, fg=MUTED, font=("Segoe UI", 10, "bold")).pack(
        side="right", padx=(8, 0), pady=(8, 0))
    f_ms = Field(top, "100", width=7)
    f_ms.configure(bg=BG)
    f_ms._radius = 20
    f_ms._focus_in()
    f_ms.insert(0, str(settings.get("clicker_ms") or 100))
    f_ms.pack(side="right", ipady=4, pady=(4, 0))
    tk.Label(speed, text="milliseconds between clicks", bg=CARD, fg=FAINT,
             font=("Segoe UI", 8)).pack(anchor="e", pady=(2, 0))
    row_frame = tk.Frame(speed, bg=CARD)
    row_frame.pack(fill="x", pady=(10, 0))
    shown = {"preset": None}

    def set_ms(m):
        tk.Entry.delete(f_ms, 0, "end")
        f_ms.insert(0, str(m))
        refresh_preview()

    def draw_presets(active):
        if shown["preset"] == active and row_frame.winfo_children():
            return
        shown["preset"] = active
        for w in row_frame.winfo_children():
            w.destroy()
        for name, ms in PRESETS:
            button(row_frame, name, ACCENT if ms == active else BORDER,
                   lambda m=ms: set_ms(m), width_px=88, height_px=32, round_=16).pack(
                side="left", padx=(0, 6))

    def refresh_preview(_e=None):
        ms = f_ms.get().strip()
        valid = ms.isdigit() and int(ms) > 0
        if valid and int(ms) < 1000:
            big.configure(text=f"{1000 / int(ms):.0f}")
            unit.configure(text="clicks per second")
        elif valid:
            big.configure(text=f"{int(ms) / 1000:g} s")
            unit.configure(text="between clicks")
        else:
            big.configure(text="–")
            unit.configure(text="enter a number")
        draw_presets(int(ms) if valid else None)

    f_ms.bind("<KeyRelease>", refresh_preview)
    refresh_preview()

    tint = mix(CARD, AMBER, 0.1)
    hint_box, hint = tint_box(speed, tint, outline=mix(CARD, AMBER, 0.22), radius=16, padx=13,
                              pady=9)
    hint_box.pack(fill="x", pady=(12, 0))
    tk.Label(hint, text="⚠", bg=tint, fg=AMBER, font=("Segoe UI Symbol", 9)).pack(
        side="left", anchor="n", padx=(0, 7))
    tk.Label(hint, text="Roblox runs at about 60 frames per second, so anything faster than "
             "about 16 ms mostly merges into one click and looks more like a bot.",
             bg=tint, fg=TEXT_2, font=("Segoe UI", 8), justify="left",
             wraplength=int(330 * sk)).pack(side="left")

    # only over Roblox
    only_roblox = {"v": settings.get("clicker_only_roblox", True)}
    box2, only = panel(d, 420, padx=18, pady=12, radius=26)
    box2.pack(fill="x", pady=(10, 0))
    only_row = tk.Frame(only, bg=CARD)
    only_row.pack(fill="x")
    toggle_switch(only_row, only_roblox["v"], lambda v: only_roblox.update(v=v)).pack(
        side="right", padx=(12, 0))
    labels = tk.Frame(only_row, bg=CARD)
    labels.pack(side="left", fill="x", expand=True)
    tk.Label(labels, text="Only click over Roblox games", bg=CARD, fg=TEXT,
             font=("Segoe UI", 10, "bold")).pack(anchor="w")
    tk.Label(labels, text="Turn off to click anywhere your mouse is,\nlike a normal auto clicker.",
             bg=CARD, fg=MUTED, font=("Segoe UI", 9), justify="left").pack(anchor="w")

    # hotkey
    key_row = tk.Frame(d, bg=BG)
    key_row.pack(fill="x", pady=(14, 0))
    kw, kh = int(32 * sk), int(22 * sk)
    key = tk.Canvas(key_row, width=kw, height=kh, bg=BG, highlightthickness=0)
    rounded_rect(key, 1, 1, kw - 1, kh - 1, int(6 * sk), fill=CARD, outline=BORDER_HOVER)
    key.create_text(kw // 2, kh // 2, text="F6", fill=TEXT, font=("Segoe UI", 8, "bold"))
    key.pack(side="left")
    tk.Label(key_row, text=(" starts and stops it, also inside the game." if not
                            clicker.get("no_hotkey") else
                            " is used by another program: use the Start button."),
             bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(side="left", padx=(6, 0))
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
    button(button_row, "Save", ACCENT, save, width_px=100, height_px=38, round_=19).pack(side="right")
    button(button_row, "Cancel", BORDER, d.destroy, width_px=90, height_px=38, round_=19).pack(
        side="right", padx=8)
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
        notice("Could not restart", str(err))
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
    d = Window(root, bg=BG, padx=int(26 * sk), pady=int(22 * sk))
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
        notice(f"{len(remaining)} game{'s' if len(remaining) != 1 else ''} could not be closed",
               ("\n".join(errors)[:400] or "Windows did not allow it.")
               + "\n\nClose them yourself, then close Multi Roblox again.")

    root.after(300, force_close)


cpu_state = {"at": None, "times": {}}


def process_cpu_time(pid):
    """Processor time a process has used so far, in 100 ns units (None if not readable)."""
    k32 = ctypes.windll.kernel32
    k32.OpenProcess.restype = wintypes.HANDLE
    handle = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return None
    try:
        t = [wintypes.FILETIME() for _ in range(4)]
        if not k32.GetProcessTimes(wintypes.HANDLE(handle), *[ctypes.byref(x) for x in t]):
            return None
        return sum((x.dwHighDateTime << 32) | x.dwLowDateTime for x in t[2:])  # kernel + user
    finally:
        k32.CloseHandle(wintypes.HANDLE(handle))


def games_cpu(pids):
    """Share of the whole processor the running games use since the last call (0-100),
    or None the first time. Only reads the time Windows already counts for each process."""
    now = time.monotonic()
    times, used = {}, 0
    for pid in pids:
        t = process_cpu_time(pid)
        if t is not None:
            times[pid] = t
            used += max(0, t - cpu_state["times"].get(pid, t))
    before, cpu_state["at"], cpu_state["times"] = cpu_state["at"], now, times
    if before is None or now <= before:
        return None
    return min(100.0, used / 1e7 / (now - before) / (os.cpu_count() or 1) * 100)


def refresh_info():
    helpers = {p for p in foreign if p not in in_game} - set(foreign_with_window)
    running = [g for g in games["list"] if g[0] not in helpers]
    if ui_visible():
        cpu = games_cpu([p for p, _ in running]) if running else None
        if not running:
            cpu_state["at"] = None
        draw_header_info(len(running), sum(b for _, b in running) / 2 ** 30, cpu)
    root.after(2000 if ui_visible() else 5000, refresh_info)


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
        notice("Could not change Start with Windows", str(err))
        return False


def toggle_switch(parent, enabled, on_change):
    """iOS-style toggle switch."""
    sk = parent.winfo_fpixels("1i") / 96
    w, h = int(44 * sk), int(24 * sk)
    c = tk.Canvas(parent, width=w, height=h, bg=parent["bg"], highlightthickness=0,
                  cursor="hand2")
    state_name = {"on": bool(enabled), "pos": 1.0 if enabled else 0.0}

    def draw():
        c.delete("all")
        k = state_name["pos"]
        rounded_rect(c, 1, 1, w - 1, h - 1, h // 2 - 1, fill=mix(BORDER, ACCENT, k), outline="")
        m = 3
        x = m + (w - h) * k
        c.create_oval(x, m, x + h - 2 * m, h - m, fill="white", outline="")

    def slide(target, i=1, steps=9):
        start = state_name.get("from", 1 - target)
        t = i / steps
        state_name["pos"] = start + (target - start) * (1 - (1 - t) ** 3)
        draw()
        if i < steps:
            c.after(16, slide, target, i + 1, steps)

    def clicker(_e=None):
        new_title = not state_name["on"]
        if on_change(new_title) is not False:
            state_name["on"] = new_title
            state_name["from"] = state_name["pos"]
            slide(1.0 if new_title else 0.0)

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
    top = settings_window = Window(root, bg=BG, padx=int(24 * sk), pady=int(20 * sk))
    top.title("Settings")
    top.resizable(False, False)
    top.transient(root)
    # the Done row stays at the bottom; everything else scrolls if the screen is small
    bottom_row = tk.Frame(top, bg=BG)
    bottom_row.pack(side="bottom", fill="x", pady=(14, 0))
    scroll_canvas = tk.Canvas(top, bg=BG, highlightthickness=0)
    scroll_canvas.pack(side="left", fill="both", expand=True)
    o = tk.Frame(scroll_canvas, bg=BG)
    content_id = scroll_canvas.create_window(0, 0, window=o, anchor="nw")

    def fit_content(e):
        """The content follows the window width (centred, never wider than 560)."""
        w = min(e.width, int(560 * sk))
        scroll_canvas.itemconfigure(content_id, width=w)
        scroll_canvas.coords(content_id, (e.width - w) // 2, 0)

    scroll_canvas.bind("<Configure>", fit_content)
    top.bind("<MouseWheel>", lambda e: wheel_scroll(scroll_canvas, e))

    def wrap_to(label, frame):
        """Text that wraps to the width it really has, however wide the window is."""
        label.configure(wraplength=int(90 * sk))
        frame.bind("<Configure>", lambda e: label.configure(wraplength=max(int(90 * sk), e.width)),
                   add="+")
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
            label = tk.Label(texts, text=description, bg=CARD, fg=MUTED, font=("Segoe UI", 9),
                             justify="left", anchor="w")
            label.pack(anchor="w", fill="x")
            wrap_to(label, texts)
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
        label = tk.Label(texts, text=description, bg=CARD, fg=MUTED, font=("Segoe UI", 9),
                         justify="left", anchor="w")
        label.pack(anchor="w", fill="x")
        wrap_to(label, texts)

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

    row(performance, "Use auto clicker",
           "Same as the switch in the Add-ons tab; turns on F6. Use at your own risk: Roblox and "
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
        draw_swatches()
        confirm(f"Restart to use {THEMES[key_name]['NAME']}?", "The theme is saved. Running games "
                "keep running.", "Restart", restart_app, colour=ACCENT, cancel="Later")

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
    scroll_canvas.configure(height=min(o.winfo_reqheight(), max_value),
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
if len(sys.argv) == 4 and sys.argv[1] == "--friends":
    friends_window(sys.argv[2], sys.argv[3])
    sys.exit()
if len(sys.argv) == 4 and sys.argv[1] == "--privatelink":
    private_link_window(sys.argv[2], sys.argv[3])
    sys.exit()

processes = {}
overlay = None
root = tk.Tk()


def log_callback_error(kind, value, trace):
    """Errors inside the window's events are written to data/lag.log (a .pyw has no console)."""
    import traceback
    try:
        with open(DATA_DIR / "lag.log", "a", encoding="utf-8") as file_path:
            file_path.write(f"\n=== Error {time.strftime('%Y-%m-%d %H:%M:%S')} "
                            f"(v{VERSION}) ===\n")
            file_path.write("".join(traceback.format_exception(kind, value, trace))[-4000:])
    except OSError:
        pass


root.report_callback_exception = log_callback_error
root.bind("<Escape>", lambda e: page_key(e, "<Escape>"), add="+")
root.bind("<Return>", lambda e: page_key(e, "<Return>"), add="+")
root.title("Multi Roblox")
try:  # app icon (inside the exe, or next to the script)
    root.iconbitmap(default=sys.executable if EXE
                    else str(Path(__file__).resolve().with_name("MultiRoblox.ico")))
except tk.TclError:
    pass
root.configure(bg=BG)


def dark_title_bar(w):
    """Dark title bar on Windows 10/11."""
    if isinstance(w, Window):
        return  # a page inside the main window: no title bar of its own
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
    if in_background and startup_box(
            "Roblox is still running",
            f"{len(in_background)} Roblox process" + ("es are" if len(in_background) != 1 else " is")
            + " open, maybe hidden in the background. Multi Roblox has to start first.",
            "Close Roblox and start", "Cancel"):
        for pid, _ in in_background:
            try:
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True,
                               timeout=5, creationflags=subprocess.CREATE_NO_WINDOW)
            except subprocess.TimeoutExpired:
                pass
        time.sleep(1.5)
    if not take_lock():
        startup_box(
            "Multi Roblox could not start",
            ("Roblox is still running." if in_background else
             "Multi Roblox (or another multi-instance tool, like Bloxstrap) is already "
             "running, maybe hidden in the background.")
            + "\n\nOpen Task Manager (Ctrl + Shift + Esc), end Roblox / Python / "
              "MultiRoblox there, then start Multi Roblox again.")
        sys.exit(1)
ACCOUNTS.mkdir(parents=True, exist_ok=True)

sk = root.winfo_fpixels("1i") / 96
# a fixed size that cannot be changed (never taller than the screen; the list scrolls)
_win_w = int(490 * sk)
_win_h = max(int(480 * sk), min(int(800 * sk), root.winfo_screenheight() - int(110 * sk)))
root.geometry(f"{_win_w}x{_win_h}")
root.resizable(False, False)

# the Minimal theme has a dark grey gradient, too dark for the logo: use its accent there
LOGO_A, LOGO_B = ((GRAD_A, GRAD_B) if max(int(GRAD_A[i:i + 2], 16) for i in (1, 3, 5)) > 90
                  else (ACCENT, lighten(ACCENT, 45)))


def logo_picture(size, back, fades=0):
    """The app's mark: two tiles (several games at once), the front one with an M.
    Drawn pixel by pixel with smooth edges, in the theme colours, see-through around it.
    fades=n: returns n pictures, from almost invisible to fully visible."""
    import struct
    import zlib
    u = size / 44

    def rgb(colour):
        return [int(colour[i:i + 2], 16) for i in (1, 3, 5)]

    def tile(x, y, x1, y1, x2, y2, radius):  # how much of the pixel a rounded tile covers
        qx = abs(x - (x1 + x2) / 2) - (x2 - x1) / 2 + radius
        qy = abs(y - (y1 + y2) / 2) - (y2 - y1) / 2 + radius
        away = math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - radius
        return max(0.0, min(1.0, 0.5 - away * u))

    m = ((10.9, 32.8), (10.9, 17.6), (19, 26.6), (27.1, 17.6), (27.1, 32.8))

    def letter(x, y):
        best = 99
        for (ax, ay), (bx, by) in zip(m, m[1:]):
            dx, dy = bx - ax, by - ay
            t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
        return max(0.0, min(1.0, 0.5 - (best - 2.15) * u))

    def over(under, colour, k):
        return [p + (q - p) * k for p, q in zip(under, colour)]

    first, second = rgb(LOGO_A), rgb(LOGO_B)
    behind = rgb(mix(back, LOGO_B, 0.6))
    pixels = bytearray()
    for j in range(size):
        for i in range(size):
            x, y = (i + 0.5) / u, (j + 0.5) / u
            front = tile(x, y, 1, 7, 37, 43, 10.5)
            # the back tile, minus a gap around the front one
            rest = tile(x, y, 7.5, 1, 43, 36.5, 10.5) * (1 - tile(x, y, -1, 5, 39, 45, 12.5))
            colour = behind
            if front:
                colour = over(first, second, (x + y - 8) / 72)
                colour = over(colour, (255, 255, 255), letter(x, y))
            pixels += bytes(max(0, min(255, round(v))) for v in colour)
            pixels.append(round(255 * max(front, rest)))

    def picture(strength):
        data = bytearray(pixels)
        data[3::4] = bytes(data[3::4]).translate(bytes(round(v * strength) for v in range(256)))
        lines = b"".join(b"\0" + bytes(data[k:k + 4 * size])
                         for k in range(0, len(data), 4 * size))

        def chunk(kind, body):
            return (struct.pack(">I", len(body)) + kind + body
                    + struct.pack(">I", zlib.crc32(kind + body)))

        return tk.PhotoImage(data=b"\x89PNG\r\n\x1a\n" + chunk(
            b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(lines, 6)) + chunk(b"IEND", b""))

    if fades:
        return [picture((k + 1) / fades) for k in range(fades)]
    return picture(1)


# Header: logo, name, who is playing, Add account
banner_height = int(80 * sk)
banner = tk.Canvas(root, height=banner_height, highlightthickness=0, bg=BG)
banner.pack(fill="x")
px = int(22 * sk)
logo_y = banner_height // 2
banner.create_line(0, banner_height - 1, 5000, banner_height - 1, fill=BORDER)
banner.logo = logo_picture(int(46 * sk), BG)  # keep a reference
banner.create_image(px, logo_y, image=banner.logo, anchor="w")
text_x = px + int(58 * sk)
title_id = banner.create_text(text_x, logo_y - int(14 * sk), text="Multi Roblox", anchor="w",
                              fill=TEXT, font=("Segoe UI", 16, "bold"))
bw, bh = int(130 * sk), int(36 * sk)
header_info = {"shown": None}


def draw_header_info(running, memory, cpu=None):
    """Second line of the header: avatars of the accounts in game, or a short text."""
    playing = [k for k in ordered_accounts() if k in in_game.values()] if running else []
    size = int(20 * sk)
    pictures = [small_avatar(k, size - 2) for k in playing[:4]]
    now = (running, round(memory, 1), None if cpu is None else round(cpu), banner.winfo_width(),
           tuple(playing), tuple(bool(i) for i in pictures))
    if header_info["shown"] == now:
        return
    header_info["shown"] = now
    banner.delete("info")
    y = logo_y + int(15 * sk)
    x = text_x + (int(2 * sk) if playing else 0)
    for name, picture in zip(playing[:4], pictures):
        colour = AVATAR_COLOURS[sum(map(ord, name)) % len(AVATAR_COLOURS)]
        for grow, fill in ((3.5, BG), (2, GREEN), (0.5, BG), (-0.5, colour if not picture
                                                              else mix(CARD, colour, 0.35))):
            banner.create_oval(x - grow, y - size / 2 - grow, x + size + grow,
                               y + size / 2 + grow, fill=fill, outline="", tags="info")
        if picture:
            banner.create_image(x + size / 2, y, image=picture, tags="info")
        else:
            banner.create_text(x + size / 2, y, text=name[0].upper(), fill="white",
                               font=("Segoe UI", 8, "bold"), tags="info")
        x += int(size * 1.0)
    if playing:
        x += int(9 * sk)
    elif running:
        q = int(7 * sk)
        banner.create_oval(x, y - q / 2, x + q, y + q / 2, fill=GREEN, outline="", tags="info")
        x += int(13 * sk)
    banner.pictures = pictures
    def width(font, text):  # measured with the font itself: always the real width
        return int(banner.tk.call("font", "measure", font, text))

    name_font, value_font = ("Segoe UI", 7, "bold"), ("Segoe UI", 9, "bold")
    inner, gap_in, gap_out = int(9 * sk), int(5 * sk), int(6 * sk)
    chips = []
    text = f"{running} in game" if running else "No one is playing"
    if running:  # two small chips: memory and processor use of the games
        load = cpu if cpu is not None else 0
        load_colour = GREEN if load < 50 else (AMBER if load < 80 else RED)
        chips = [("RAM", f"{memory:.1f} GB", ACCENT),
                 ("CPU", "..." if cpu is None else f"{cpu:.0f}%", load_colour)]
        chip_w = [inner * 2 + width(name_font, n) + gap_in + width(value_font, v)
                  for n, v, _ in chips]
        # the "Add account" button is on the right: shorten the text when it would not fit
        room = banner.winfo_width() - px - bw - int(14 * sk) - x if banner.winfo_width() > 200 \
            else 10 ** 6
        for text in (f"{running} in game", f"{running}", ""):
            need = (width(("Segoe UI", 9), text) + int(12 * sk) if text else 0) + \
                sum(chip_w) + gap_out * (len(chips) - 1)
            if need <= room:
                break
    chip_x = x
    if text:
        banner.create_text(x, y, anchor="w", tags="info", font=("Segoe UI", 9), text=text,
                           fill=TEXT_2 if running else MUTED)
        chip_x = x + width(("Segoe UI", 9), text) + int(12 * sk)
    h = int(19 * sk)
    for (name, value, colour), cw in zip(chips, chip_w if chips else []):
        end = chip_x + cw
        rounded_rect(banner, chip_x, y - h / 2, end, y + h / 2, h / 2,
                     fill=mix(BG, colour, 0.14), outline="", tags="info")
        banner.create_text(chip_x + inner, y, anchor="w", text=name, tags="info", fill=colour,
                           font=name_font)
        banner.create_text(chip_x + inner + width(name_font, name) + gap_in, y, anchor="w",
                           text=value, tags="info", fill=TEXT, font=value_font)
        chip_x = end + gap_out


header_button_bg = [None]


def draw_header_button(w):
    # redrawn only when the window size changes, never on hover
    banner.delete("btn")
    x2, y1 = w - px, logo_y - bh // 2
    header_button_bg[0] = rounded_rect(banner, x2 - bw, y1, x2, y1 + bh, int(11 * sk),
                                       fill=ACCENT, outline="", tags=("btn", "tresc"))
    cx, q = x2 - bw + int(20 * sk), int(5 * sk)
    for line in ((cx - q, logo_y, cx + q, logo_y), (cx, logo_y - q, cx, logo_y + q)):
        banner.create_line(*line, fill="white", width=max(2, int(2 * sk)), capstyle="round",
                           tags=("btn", "tresc"))
    banner.create_text(cx + int(13 * sk), logo_y, text="Add account", fill="white", anchor="w",
                       font=("Segoe UI", 10, "bold"), tags=("btn", "tresc"))


def highlight_button(on):
    banner.configure(cursor="hand2" if on else "")
    if header_button_bg[0]:
        fade_colour(banner, header_button_bg[0], lighten(ACCENT) if on else ACCENT)


banner.tag_bind("btn", "<Enter>", lambda e: highlight_button(True))
banner.tag_bind("btn", "<Leave>", lambda e: highlight_button(False))
banner.tag_bind("btn", "<Button-1>", lambda e: add_account())
banner.bind("<Configure>", lambda e: draw_header_button(e.width), add="+")

# Version chip next to the title: click to open "What's new"
_x1, _y1, _x2, _y2 = banner.bbox(title_id)
_bx, _by = _x2 + int(8 * sk), (_y1 + _y2) // 2
_bw, _bh = int(66 * sk), int(19 * sk)
badge_bg = rounded_rect(banner, _bx, _by - _bh // 2, _bx + _bw, _by + _bh // 2, _bh // 2,
                        fill=CARD, outline=BORDER, tags=("version", "tresc"))
banner.create_text(_bx + int(9 * sk), _by, text=f"v{VERSION}", fill=MUTED, anchor="w",
                   font=("Segoe UI", 8, "bold"), tags=("version", "tresc"))
banner.create_text(_bx + _bw - int(9 * sk), _by, text="✦", fill=LOGO_B, anchor="e",
                   font=("Segoe UI Symbol", 8, "bold"), tags=("version", "tresc"))
banner.tag_bind("version", "<Enter>", lambda e: (banner.configure(cursor="hand2"),
                                                 fade_colour(banner, badge_bg, ACCENT, "outline")))
banner.tag_bind("version", "<Leave>", lambda e: (banner.configure(cursor=""),
                                                 fade_colour(banner, badge_bg, BORDER, "outline")))
banner.tag_bind("version", "<Button-1>", lambda e: show_changelog())
banner.bind("<Configure>", lambda e: banner.itemconfigure(
    "version", state="normal" if e.width - px - bw > _bx + _bw + int(8 * sk) else "hidden"),
    add="+")

# Join-a-game card
middle = tk.Frame(root, bg=BG)
middle.pack(fill="x", padx=22, pady=(18, 10))
update_bar = tk.Frame(root, bg=BG)  # shown only when an update is available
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
tk.Label(_jt, text="Used by Play. Empty = pick a game on the Roblox website.", bg=CARD, fg=MUTED,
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


def icon_picture(kind, size, back, strength=1.0):
    """Footer icons in the logo's style: smooth edges, the logo's gradient on the front
    shapes and a dim tile colour on the back ones. strength < 1 makes the colours softer."""
    import struct
    import zlib
    u = size / 24

    def rgb(colour):
        return [int(colour[i:i + 2], 16) for i in (1, 3, 5)]

    def box(x, y, x1, y1, x2, y2, radius):  # signed distance to a rounded box
        qx = abs(x - (x1 + x2) / 2) - (x2 - x1) / 2 + radius
        qy = abs(y - (y1 + y2) / 2) - (y2 - y1) / 2 + radius
        return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - radius

    def stroke(x, y, points, half):  # distance to a thick line through the points
        best = 99
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            dx, dy = bx - ax, by - ay
            t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
        return best - half

    def cover(d):
        return max(0.0, min(1.0, 0.5 - d * u))

    def polygon(x, y, points):  # signed distance: negative inside
        inside_, best = False, 99
        for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                inside_ = not inside_
            dx, dy = bx - ax, by - ay
            t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
        return -best if inside_ else best

    def shapes(x, y):
        """(front, back, white) coverage of this point."""
        if kind == "arrange":
            front = max(cover(box(x, y, 2, 2, 11, 11, 3)), cover(box(x, y, 13, 13, 22, 22, 3)))
            back = max(cover(box(x, y, 13, 2, 22, 11, 3)), cover(box(x, y, 2, 13, 11, 22, 3)))
            return front, back, 0
        if kind == "minimize":
            window = cover(box(x, y, 2, 2, 22, 16, 4))
            bar = cover(box(x, y, 5, 19, 19, 22.5, 1.75))
            arrow = cover(stroke(x, y, ((8, 7.5), (12, 11.5), (16, 7.5)), 1.35))
            return bar, window, arrow * window
        if kind == "restore":
            window = cover(box(x, y, 2, 8, 22, 22, 4))
            bar = cover(box(x, y, 5, 1.5, 19, 5, 1.75))
            arrow = cover(stroke(x, y, ((8, 16.5), (12, 12.5), (16, 16.5)), 1.35))
            return bar, window, arrow * window
        if kind == "stats":
            back = cover(box(x, y, 1.5, 1.5, 22.5, 22.5, 6))
            bars = max(cover(box(x, y, 5.5, 12.5, 8.5, 18.5, 1.5)),
                       cover(box(x, y, 10.5, 9, 13.5, 18.5, 1.5)),
                       cover(box(x, y, 15.5, 5.5, 18.5, 18.5, 1.5)))
            return 0, back, bars
        if kind == "clicker":  # gradient tile with a mouse pointer
            tile_ = cover(box(x, y, 0.5, 0.5, 23.5, 23.5, 7.5))
            arrow = ((7.5, 4.5), (7.5, 18.5), (11, 15.4), (13.6, 20.6), (16.2, 19.4),
                     (13.7, 14.4), (18.4, 14.2))
            return tile_, 0, cover(polygon(x, y, arrow)) * tile_
        if kind == "rejoin":  # gradient tile with a circular arrow
            tile_ = cover(box(x, y, 0.5, 0.5, 23.5, 23.5, 7.5))
            dx, dy = x - 12, y - 12
            ring = cover(abs(math.hypot(dx, dy) - 5.6) - 1.25)
            ang = math.degrees(math.atan2(dy, dx))  # clockwise from the right, y points down
            gap = max(0.0, min(1.0, (abs(ang + 55) - 24) / 3))  # open piece at the top right
            theta = math.radians(-79)
            px, py = 12 + 5.6 * math.cos(theta), 12 + 5.6 * math.sin(theta)
            nx, ny, tx, ty = math.cos(theta), math.sin(theta), -math.sin(theta), math.cos(theta)
            head = ((px + 3.3 * nx - 0.9 * tx, py + 3.3 * ny - 0.9 * ty),
                    (px - 3.3 * nx - 0.9 * tx, py - 3.3 * ny - 0.9 * ty),
                    (px + 3.0 * tx, py + 3.0 * ty))
            white = max(ring * gap, cover(polygon(x, y, head)))
            return tile_, 0, white * tile_
        if kind == "friends":  # two people
            head1 = cover(math.hypot(x - 9, y - 8) - 3.6)
            body1 = cover(box(x, y, 2.5, 13.2, 15.5, 22, 5.6))
            head2 = cover(math.hypot(x - 17, y - 8.8) - 3.0)
            body2 = cover(box(x, y, 12.5, 14, 22.5, 22, 4.6))
            return max(head1, body1), max(head2, body2), 0
        if kind == "settings":
            dx, dy = x - 12, y - 12
            r = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            tooth = max(0.0, min(1.0, (math.cos(8 * a) + 0.1) * 4))
            gear = cover(r - (8.2 + 2.6 * tooth))
            hole = cover(r - 3.6)
            return gear * (1 - hole), 0, 0
        return 0, 0, 0

    def over(under, colour, k):
        return [p_ + (q - p_) * k for p_, q in zip(under, colour)]

    base = rgb(back)
    first = over(base, rgb(LOGO_A), strength)
    second = over(base, rgb(LOGO_B), strength)
    behind = rgb(mix(back, LOGO_B, 0.3 + 0.2 * strength))
    white = over(base, (255, 255, 255), 0.55 + 0.45 * strength)
    pixels = bytearray()
    for j in range(size):
        for i in range(size):
            x, y = (i + 0.5) / u, (j + 0.5) / u
            front, rest, light = shapes(x, y)
            colour = over(behind, over(first, second, (x + y) / 48), front)
            colour = over(colour, white, light)
            pixels += bytes(max(0, min(255, round(v))) for v in colour)
            pixels.append(round(255 * max(front, rest, light)))
    lines = b"".join(b"\0" + bytes(pixels[k:k + 4 * size])
                     for k in range(0, len(pixels), 4 * size))

    def chunk(name, body):
        return (struct.pack(">I", len(body)) + name + body
                + struct.pack(">I", zlib.crc32(name + body)))

    return tk.PhotoImage(data=b"\x89PNG\r\n\x1a\n" + chunk(
        b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(lines, 6)) + chunk(b"IEND", b""))


def footer_button(kind, txt, action):
    """Tab-bar style button: logo-style icon, small label."""
    sk = root.winfo_fpixels("1i") / 96
    b = tk.Frame(footer, bg=CARD, cursor="hand2")
    size = int(24 * sk)
    looks = {}

    def pictures_for(k):
        if k not in looks:
            looks[k] = (icon_picture(k, size, CARD, 0.85), icon_picture(k, size, BORDER, 1.0))
        return looks[k]

    now = {"kind": kind}
    icon = tk.Label(b, image=pictures_for(kind)[0], bg=CARD, cursor="hand2")
    icon.looks = looks  # keep references
    icon.pack(pady=(8, 2))
    label = tk.Label(b, text=txt, bg=CARD, fg=MUTED, font=("Segoe UI", 8, "bold"), cursor="hand2")
    label.pack(pady=(0, 7))
    parts = (b, icon, label)

    def hover(on):
        for w in parts:
            w.configure(bg=BORDER if on else CARD)
        icon.configure(image=pictures_for(now["kind"])[1 if on else 0])
        label.configure(fg=TEXT if on else MUTED)

    def set_look(new_kind, new_text):
        now["kind"] = new_kind
        label.configure(text=new_text)
        icon.configure(image=pictures_for(new_kind)[1 if inside(b) else 0])

    b.set_look = set_look
    for w in parts:
        w.bind("<Button-1>", action)
    b.bind("<Enter>", lambda e: hover(True))
    b.bind("<Leave>", lambda e: hover(False) if not inside(b) else None)
    return b


def inside(widget):
    w = widget.winfo_containing(*widget.winfo_pointerxy())
    while w is not None:
        if w is widget:
            return True
        w = w.master
    return False


arrange_btn = footer_button("arrange", "Arrange", layout_menu)
minimize_btn = footer_button("minimize", "Minimize", lambda e: minimize_games())
friends_btn = footer_button("friends", "Friends", lambda e: show_friends())
stats_btn = footer_button("stats", "Stats", lambda e: show_stats())
settings_btn = footer_button("settings", "Settings", lambda e: open_settings())
for _i, _b in enumerate((arrange_btn, minimize_btn, friends_btn, stats_btn, settings_btn)):
    footer.grid_columnconfigure(_i, weight=1, uniform="tabs")
    _b.grid(row=0, column=_i, sticky="nsew", padx=4, pady=4)

# Tabs (fixed) and the scrollable account list
tabs_holder = tk.Frame(root, bg=BG)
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
def mouse_wheel(e):
    """The wheel scrolls the newest open page (wherever the mouse is), else the list."""
    for page in reversed(open_pages):
        if page.winfo_exists():
            handler = page.keys.get("<MouseWheel>")
            if handler:
                handler(e)
            return
    if account_list.winfo_height() > list_canvas.winfo_height():
        list_canvas.yview_scroll(-e.delta // 120, "units")


root.bind_all("<MouseWheel>", mouse_wheel)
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
root.after(500, pulse_loop)
if settings["last_version"] != VERSION:
    if settings["last_version"]:  # updated (not a fresh install)
        root.after(3000 if settings["welcome"] else 600, show_changelog)
    settings["last_version"] = VERSION
    save_settings(settings)
if settings["auto_update"] and REPO and EXE:
    threading.Thread(target=check_updates, daemon=True).start()
root.protocol("WM_DELETE_WINDOW", close_app)
if settings["welcome"]:
    welcome_screen()  # drawn before the window shows, so the app never flashes first
root.deiconify()
dark_title_bar(root)
root.mainloop()
