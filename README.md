# Gujaboss

A small always-on-top overlay for **Where Winds Meet** that shows the boss HP % and Qi %, runs a fight timer, and shows each teammate's DPS.

It works by **taking screenshots of your own screen** and reading the pixels and text in the areas you mark. It does not read or change the game's memory, files or network traffic, and it does not send anything anywhere.

## Features

- Boss **HP %** and **Qi %** shown on the bars
- **Fight timer** that starts when the boss icon (or the target name) appears and stops when the boss bar disappears
- **DPS** beside each teammate's name and a **Team DPS** box, from the in-game Total Damage panel
- **Save fight**: writes a graph (PNG), an interactive page (HTML) and the data (CSV) of the fight into a `Fights` folder
- Timer, HP % and Qi % can be dragged anywhere on screen
- Hotkeys for resetting the timer and saving the fight
- Optional text reader (needed for DPS and the name backup) that can be switched off

## Download

Get `Gujaboss.exe` and `SHA256SUMS.txt` from the [Releases](../../releases) page.

## Check the download (SHA-256)

Open PowerShell in the folder with the exe and run:

```powershell
Get-FileHash .\Gujaboss.exe -Algorithm SHA256
```

The `Hash` it prints must be the same as the one in `SHA256SUMS.txt` on the release page. If it is not, do not run the file.

What this proves: the file you have is exactly the file published on this page and was not changed on the way. It does not prove by itself that the exe matches the source code, because PyInstaller does not produce identical files on every build. To be sure, build it yourself (below) and read `gujaboss.py`, which is the whole program.

You can also upload the exe to [VirusTotal](https://www.virustotal.com). Programs made with PyInstaller are sometimes wrongly flagged by antivirus tools; the source here lets you check what it does.

## Build it yourself

1. Install **Python 3.12** (the text reader does not support newer versions yet) and tick "Add Python to PATH".
2. Download or clone this repository.
3. Double-click `build.bat`.
4. The program is created at `dist\Gujaboss.exe`, with its hash in `dist\SHA256SUMS.txt`.

To run from source without building: `python -m pip install -r requirements.txt` and then `python gujaboss.py`.

## Support

If you find it useful: https://ko-fi.com/gujanig

## License

All rights reserved. You may read the source and use the released program, but not copy, modify or redistribute them. See [LICENSE](LICENSE).
