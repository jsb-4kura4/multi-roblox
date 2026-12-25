# Changelog

All notable changes to Multi Roblox.

## 1.0.13

- Fixed: the RAM and CPU chips in the header overlapped each other on some screens

## 1.0.12

- Fixed: starting a game from the website in an account's window opened the page in your normal browser, so the game started with the wrong account and kicked the other one (error 276)
- Fixed: Main + others: the side games could spill onto the second monitor or under the taskbar (game windows have a minimum size); they now stay inside the screen
- New: the header shows the RAM and CPU use of the running games
- Fixed: restarting the app (an update, say) while a group was playing counted the time for the single accounts instead of the group
- Look: Play time shows the group's game icon

## 1.0.11

- Important: security. Updates are signed by the author and the app refuses an unsigned one; the account login window only shows Roblox pages, other links open in your browser
- New: Play time has a "Played with" list; a group is one entry, from its first game until its last one closes
- Fixed: Play time counted every account separately, so 3 accounts in a group showed 3 times the hours; now the real time is counted once
- Fixed: old hours are moved to the group the accounts played in (the account with the most hours gives them to the group, the others go to zero)
- Fixed: scrolling a short page (Play time, Friends) with the mouse wheel pushed it down and left an empty gap
- Look: Add-ons are small tiles, two per row, like accounts and groups

## 1.0.10

- Look: new account tiles with a tinted card, bigger avatar and name, and a coloured @username
- Look: short messages (like "You are up to date") are a small note at the bottom, without the dark cover
- Fixed: higher CPU use of the app in the background while the window is minimized

## 1.0.9

- New: Friends page lists the friends who are in a game, with a Join button for an account or a whole group
- New: a Friends button on every account and group tile joins a friend with that account or group
- New: joining a friend who is in a private server of one of your own accounts
- New: Auto rejoin add-on starts a game again after a crash (15 s wait, at most 5 tries in 10 minutes)
- Fixed: "Could not check for updates" with a certificate error on some PCs

## 1.0.8

- New: after Minimize the button becomes Restore and brings the game windows back
- Fixed: Stats chart bars stuck out of the chart on long play days
- Fixed: a stray "Version x.y.z" line in What's new
- Look: What's new and the update window show NEW / FIX / LOOK labels; the update window scrolls

## 1.0.7

- New: reordering accounts carries the whole tile with a glow, and it glides into its new place
- New: the window has a fixed size, so it can no longer be stretched or lag when resized
- Fixed: the app lagged when the window was resized (most of all with group tiles)
- Fixed: Settings were cut off in a narrow window and stuck to the left in a wide one
- Fixed: an account whose name equals its Roblox username showed "Roblox account" instead of @username
- New: Stats page with Today, 7 days and All time totals
- New: switch between the last 7 and 30 days
- New: one chart for all accounts, each in its own colour; point at a day to see who played and how long
- New: accounts in Stats are sorted by play time, with their avatars
- Look: new icons at the bottom in the style of the logo
- Look: Add-ons tab redesigned; an add-on's settings open inside its own card
- Look: new Auto clicker speed window; small windows have rounded corners
- Look: new New group / Edit group page, with avatars and a Save button that stays visible

## 1.0.6

- Fixed: after Kill, starting the same account again could crash Roblox right away
- Fixed: a game picked on the Roblox website could close right away while other accounts were playing
- Fixed: a game that Roblox reopened by itself (e.g. Reconnect) showed its account as Ready
- Fixed: Roblox's tray helper was counted as a running game
- New: tabs for Accounts, Groups and Add-ons (the auto clicker is the first add-on)
- New: groups are tiles with the game's picture and the avatars of their accounts
- New: loading screen for accounts and groups that stays until you are really in game
- New: "In launcher" shows that an account is open and waits for you to pick a game
- New: everything opens inside the app: Settings, What's new, Stats, questions and messages
- New: update card with a progress bar
- Look: new header with a logo and the avatars of the accounts that are playing
- Look: redesigned account tiles and an animated start screen
- Look: smooth animations for tabs, buttons, switches and pages

## 1.0.5

- Kill button on every account that is in game
- Go back to a previous version in Settings, just in case
- Accounts are now tiles, two per row: drag a whole tile to change the order
- Redesigned main window: cleaner header, softer corners, new bottom bar
- Groups are shown as one clean panel with small account avatars
- Redesigned Settings: icons for every option and clearer sections
- Settings and What's new never open bigger than the app window
- Faster start and fewer false antivirus warnings (new app build)
- Fixed avatars and usernames not appearing on the account cards
- Fixed the Profile section being called Accounts in Settings
- Multi Roblox is now open source (MIT License)

## 1.0.4

- Real Roblox avatars and usernames on the account cards
- Game windows show the account name (Roblox - Main)
- Play time statistics: today on each card, more under Stats
- Favourite games: save with the star, pick from the list
- Colour themes: Aurora, Neon, Ocean, Sunset and Minimal (Settings)
- Slim scrollbar in the theme colours
- Account order: drag accounts by their handle to reorder them
- The order decides where each game goes when arranging, and the launch order
- New layout: Main (the first account big on the left, the others on the right)
- Groups: set the launch order with arrows and mark a main account with a star
- After Play all, a group with a main account uses the Main + others layout
- While a group is playing, Play all is greyed out and Kill closes its games
- Coloured status badges and a cleaner account list
- Fixed the 'Failed to load Python DLL' error after an update

## 1.0.3

- Auto clicker (off by default): turn it on in Settings
- Clicks where your mouse is: only over Roblox games, or anywhere
- Shows a live click counter, or why it is paused
- Closing Multi Roblox can also close all Roblox games (Settings)
- Speed from 1 ms, with quick presets; F6 starts and stops it
- The What's new window now opens in the middle of the app

## 1.0.2

- Fixed updates being undone because the app was still closing
- The installer now closes Multi Roblox reliably and keeps a log

## 1.0.1

- Arrange: lay out all game windows on the screen with one click
- Layouts: grid, side by side, rows and cascade
- Games are arranged automatically after Play all (can be turned off)
- Version badge next to the title opens this window
- Footer buttons no longer disappear when the window is narrow

## 1.0.0

- First release
- Run several Roblox accounts at once, each with its own saved login
- Join by game ID or private server link
- Groups: launch several accounts one after another with Play all
- Games are recognised per account: Ready / Launching / In game
- Settings: start with Windows, your name, welcome screen
- Performance: low priority for games, free RAM, minimize all games
- Updates: an Update button appears when a new version is out
- What's new window with the list of changes
