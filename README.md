<p align="center">
  <img src="docs/overview.png" alt="Multi Roblox" width="100%">
</p>

<h1 align="center">Multi Roblox</h1>

<p align="center">
  Run several Roblox accounts at the same time, each with its own saved login.<br>
  Launch groups of accounts with one click, arrange the game windows and keep track of play time.
</p>

<p align="center">
  <a href="https://github.com/jsb-4kura4/multi-roblox/releases/latest"><b>⬇ Download the latest version</b></a>
</p>

---

## Features

**Accounts**
- Several Roblox clients at once (multi-instance)
- Every account has its own saved login, you only log in once
- Real Roblox avatars and usernames on the account cards
- Live status for every account: *Ready*, *In launcher*, *Launching*, *In game*
- Drag accounts to change their order

**Playing**
- Join a game by its ID or a private server link
- Favourite games: save them with ★ and pick them from a list
- Groups: launch several accounts one after another with **Play all**
- Choose the launch order of a group and mark a **main** account
- **Kill** closes the game of one account or a whole group with one click
- Loading screen that stays until your accounts are really in game
- Game windows show the account name (`Roblox - YourAccount`)

**Windows and performance**
- Arrange all game windows: *Grid*, *Main + others*, *Side by side*, *Rows*, *Cascade*
- Lower the priority of games so your PC stays responsive
- Optional memory release every 5 minutes
- Minimise all games at once
- The header shows who is playing and how much memory the games use

**Extras**
- Play time statistics (today, last 7 days, all time)
- Add-ons tab with an optional auto clicker (off by default)
- 5 colour themes: Aurora, Neon, Ocean, Sunset, Minimal
- Start with Windows
- Built-in updates: an **Update** button appears when a new version is out, and you can go back to a previous version
- *What's new* window with the full changelog

<p align="center">
  <img src="docs/themes.png" alt="Themes" width="100%">
</p>

## Requirements

- Windows 10 or 11 (64-bit)
- [Roblox](https://www.roblox.com/download) installed
- Microsoft Edge WebView2 Runtime (already included in Windows 11 and most Windows 10 PCs)

## Installation

1. Download **MultiRoblox_Setup.exe** from the [latest release](https://github.com/jsb-4kura4/multi-roblox/releases/latest).
2. Run it. You can choose the install folder and whether it is installed for you or for all users.
3. Windows SmartScreen may warn about an unknown publisher, because the installer is not code-signed. Click **More info → Run anyway** if you trust this page.

Updating later is automatic: when a new version is released, Multi Roblox shows an **Update** button. Nothing installs without your click.

## Quick start

1. Close Roblox, then open **Multi Roblox**.
2. Click **+ Add account**, type any label (for example `Main`) and log in to Roblox in the window that opens.
3. Repeat for your other accounts.
4. Optional: paste a game ID or private server link into **Join a game**.
5. Click **▶ Play** next to an account, or create a group and click **▶ Play all**.
6. Keep the Multi Roblox window open while you play.

**Groups:** click **+ New group**, choose the accounts, set their order with ▲▼ and mark the main account with ☆. After **Play all** the games are arranged automatically, the main account gets the big window.

<p align="center">
  <img src="docs/layouts.png" alt="Main + others layout" width="80%">
</p>

## FAQ

**How does the auto clicker work?**
It is turned off by default (Settings → Performance). Once on, it clicks where your mouse is, only over Roblox windows, and F6 starts or stops it. Check the rules of the game you play before using it.

**Where are my logins stored? Are they sent anywhere?**
Everything stays on your PC, in the `data` folder next to the program. Logins are kept by the built-in Microsoft Edge WebView2 browser and passwords are protected by Windows. Multi Roblox only talks to roblox.com (website, avatars, game names) and github.com (updates). There is no tracking or telemetry.
**Never share the `data` folder**: anyone who has it can use your logged-in accounts.

**Multi Roblox says "Roblox is still running" when it starts.**
A Roblox process is still running in the background. Let Multi Roblox close it, or end it in Task Manager (`Ctrl + Shift + Esc`).

**My antivirus warns about the program.**
The program is not code-signed, which some antivirus programs flag. You can read the full source code in this repository, or build it yourself.

## Source code

Multi Roblox is **open source** under the [MIT License](LICENSE).
The whole app is a single Python file: [`MultiRoblox.pyw`](MultiRoblox.pyw).

**Run from source**

1. Install [Python 3.13](https://www.python.org/downloads/) (tick *Add Python to PATH*).
2. Download this repository and double-click `MultiRoblox.pyw`.
   On the first start it installs its only dependency, `pywebview`.

**Build the installer yourself**

- `build_exe.bat` builds the app into `dist\MultiRoblox` with PyInstaller.
- `build_installer.bat` builds `Output\MultiRoblox_Setup.exe` with [Inno Setup](https://jrsoftware.org/isinfo.php) (installed automatically with winget if missing).

Your accounts are stored in the `data` folder, which is never part of the repository (see `.gitignore`).

Bug reports and pull requests are welcome.

## Disclaimer

Multi Roblox is an independent project and is **not affiliated with, endorsed by or connected to Roblox Corporation**. "Roblox" is a trademark of Roblox Corporation.
