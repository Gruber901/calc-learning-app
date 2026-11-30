# Calculus Practice

A desktop app for studying calculus and trigonometry, built with PySide6 (Qt) and matplotlib.

- **Learn:** short lessons with rendered math, worked examples, and practice questions.
- **Flashcards:** derivative, integral, and trig rules to flip and grade yourself on (Space to flip, → for correct, ← to go back).
- **Graphs:** interactive visuals such as the definition of the derivative, the unit circle, area under a curve, Riemann sums and Simpson's rule, and volumes of revolution.
- **Quiz:** mixed review by unit that focuses on the topics you miss.

> Status: early development. Some lessons are still marked "coming soon".

**Download:** <https://gruber901.github.io/calc-learning-app/> (Windows 10/11, 64-bit)

## Run from source

Requires Python 3.10 or newer.

```powershell
pip install -r requirements.txt
python main.py
```

Run commands from the project root, since modules import as `app.…`.

On first launch the app renders lesson math in the background and caches it in
`%LOCALAPPDATA%\CalcLearningApp\math_cache` (`~/.cache/CalcLearningApp` on other systems).
You can delete that folder at any time; it is rebuilt as needed.

## Build the Windows app

```powershell
pip install -r requirements-dev.txt
.\build.ps1
```

`build.ps1` checks the content, runs the tests, prerenders all lesson math (so the
built app doesn't have to), and builds with PyInstaller. Everything lands in `dist\`:

- `dist\CalcLearningApp\CalcLearningApp.exe`: the app folder (about 190 MB); run it directly to try it.
- `CalcLearningApp-<version>-win64.zip`: that folder zipped (about 90 MB).
- `CalcLearningApp-Setup-<version>.exe`: an installer with a Start-menu shortcut and
  uninstaller, built only if [Inno Setup 6](https://jrsoftware.org/isinfo.php) is installed.
  It installs for the current user, so no admin rights are needed.

Bump `__version__` in `app/__init__.py` before building a new release. The installer
upgrades an existing install in place.

To publish a release, run `.\build.ps1 -Release`. It needs the
[GitHub CLI](https://cli.github.com/) (`winget install GitHub.cli`, then `gh auth login`).
After the build it creates GitHub release `v<version>` with the installer and zip
uploaded as `CalcLearningApp-Setup.exe` and `CalcLearningApp-win64.zip`. These names
have no version in them, so the website's download links always get the newest
release. If that release already exists, it stops before building.

## Microsoft Store

The Store build is an MSIX package. The Store signs it after certification, so Store
installs show no SmartScreen warning, with no certificate to buy.

One-time setup:

1. Register as an individual developer in [Partner Center](https://storedeveloper.microsoft.com) (free).
2. Reserve the app name ("Calculus Practice"), then copy **Product identity** →
   `Package/Identity/Name`, `Package/Identity/Publisher` and
   `Package/Properties/PublisherDisplayName` into `msix/store_identity.json` (done).
   The package's display name in `msix/AppxManifest.xml` must match a reserved name.
3. Fill in the listing from `msix/STORE_LISTING.md` (text, screenshots, privacy URL, age rating).

Each version:

```powershell
.\build.ps1 -Msix
```

This builds `dist\CalcLearningApp-<version>.msix` (the version becomes `X.Y.Z.0`) with
`msix\pack.ps1`, which needs the Windows SDK (`makeappx`, `makepri`). To repackage an
existing build without rebuilding, run `.\msix\pack.ps1`. Upload the `.msix` in a new
Partner Center submission under **Packages**. Bump `__version__` first: the Store
rejects a version it has already seen.

To try the package locally, turn on Windows **Developer Mode**, then:

```powershell
Add-AppxPackage -Register build\msix_layout\AppxManifest.xml
```

Remove it again with `Get-AppxPackage *CalcLearningApp* | Remove-AppxPackage`.

Packaged, the app sees a merged view of `%LOCALAPPDATA%\CalcLearningApp` and its HKCU
settings. Anything already there from a direct-download install (your own cards, quiz
history, level, Custom deck) shows through, so on a PC that has both, the Store copy
starts with that data. New and changed files go to the package's private storage
(`%LOCALAPPDATA%\Packages\<package family>\LocalCache\Local\CalcLearningApp`), so the
direct-download copy doesn't see changes made in the Store copy. That private data is
removed on uninstall. A student who only has the Store version starts fresh.

The tile images in `msix/Assets/` come from `assets/icon.png`. After changing the icon,
run `python msix/make_logos.py`.

## The website

`site/` is the download page (plain HTML/CSS, no build step).
`.github/workflows/pages.yml` publishes it to GitHub Pages on every push to `main` that
changes it. The page reads the version and file sizes from the latest release.

To refresh the screenshots after a UI change:

```powershell
python -m tools.screenshots
```

This opens the app at 1280×800 and saves five PNGs to `site/screenshots/`. Your real
settings, quiz history and cards aren't touched. Commit the PNGs and push.

One-time setup: make the repo public, then set **Settings > Pages > Source** to **GitHub Actions**.

The installer isn't code-signed, so Windows SmartScreen shows "Windows protected your
PC" the first time. Click **More info**, then **Run anyway**. Tell testers this up front.

## Project layout

```
main.py                 entry point: fonts, stylesheet, main window
app/main_window.py      nav bar + the five screens
app/screens/            Home, Learn, Flashcards, Graphs, Quiz
app/widgets/            graphs, flip card, math rendering, lesson blocks
app/content/            topic cards (JSON), used by Flashcards and Learn
app/lessons/            lesson files (JSON) and outline.json (the Learn sidebar)
app/graph_registry.py   list of graphs shown on the Graphs screen
assets/fonts/           bundled Open Sans
```

### Adding content

- **A topic card:** add an entry to a file in `app/content/` with `id`, `name`, `category`,
  `formula`, `latex`, `explanation`, and `related`.
- **A lesson:** create `app/lessons/<lesson-id>.json` with a `blocks` list
  (`text`, `heading`, `topic`, `summary`, `question`, `example`) and add it to `outline.json`.
  Inline math goes between `$...$` and uses matplotlib mathtext, which supports a subset of LaTeX.
- **A graph:** write a widget in `app/widgets/` and register it in `app/graph_registry.py`.

### App icon

Put `icon.ico` (preferred on Windows) or `icon.png` in `assets/` and it is used for the window and taskbar.

### Receiving feedback

The **About / Feedback** button opens a form (type, message, optional contact). The app
adds where the user was (e.g. `Learn > Trig Substitution | v0.1.0`) and posts it to a
Google Form, so responses collect in your Google account. Students don't need an
account, and no password or key is stored in the app. Feedback that can't be sent
(offline, or no form set up yet) is saved in
`%LOCALAPPDATA%\CalcLearningApp\feedback_outbox.jsonl` and sent the next time the app starts.

To connect it:

1. Go to [forms.google.com](https://forms.google.com) and create a blank form, e.g.
   "Calc Learning App feedback".
2. Add four **Short answer** questions (make Message a **Paragraph**), in any order:
   `Type`, `Message`, `Where`, `Contact`. Leave them all optional.
3. In **Settings > Responses**, turn **off** "Collect email addresses" and
   "Restrict to users in ... and its trusted organizations" (the second one is on by
   default for school accounts). If it stays on, Google requires a sign-in and
   sending fails.
4. Open the **⋮** menu > **Get pre-filled link**. Type exactly `TYPE`, `MESSAGE`,
   `WHERE` and `CONTACT` as the answers, then click **Get link** > **Copy link**.
5. Paste that link into `FEEDBACK_PREFILL_URL` in `app/__init__.py`.
6. In the form's **Responses** tab, click the Sheets icon to collect responses in a
   spreadsheet, and use **⋮ > Get email notifications for new responses** to be
   emailed each time.

Test it by sending yourself a message from the app. It should appear in the Responses tab
within a few seconds.

## Development

```powershell
pip install -r requirements-dev.txt
```

## License

MIT. See [LICENSE](LICENSE). Open Sans (in `assets/fonts/`) is under the SIL Open Font License.
