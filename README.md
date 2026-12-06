# Raxay Sprite Craft Studio

A local, browser-based sprite sheet and animation editor for pixel art — draw frames, arrange scenes, filter the art, and export sprite sheets or MP4 clips. Everything runs on your machine; there is no account and no telemetry.

![Raxay Sprite Craft Studio editor](docs/screenshot-editor.png)

## Features

- **Frame-by-frame animation** — add, duplicate and reorder frames, organise them into scenes, and generate batches of frames at once.
- **Drawing tools** — move, select, pan, lasso, pencil, line, arrow, shapes, text, eraser, fill and colour picker.
- **Transform and arrange** — flip horizontally/vertically, opacity, sprite boundaries, and precise pixel stepping.
- **Filters** — brightness, contrast, saturation, hue, blur, and a four-edge fade mix, with one-click reset.
- **Styling** — stroke/fill colours, sharp contour outline, text size/font/effects.
- **Media library** — browse the bundled Emoji and Graphs Mix categories, or import your own images by upload or drag-and-drop.
- **Export** — sprite sheet or ZIP of frames, plus MP4 animation export (requires FFmpeg on `PATH`).
- **Projects** — SQLite-backed projects with chunked saving for large sprite sheets.
- **Runs offline** — a single Flask process serves the editor at `http://localhost:5000`.

## Download

Grab the latest Windows build from the [Releases page](../../releases/latest):

1. Download `Raxay-Sprite-Craft-Studio-Windows-x64.zip`.
2. Extract it anywhere.
3. Run `RaxayStudio.exe`.

The app stores its data in `instance/` next to the executable.

## Run from source

Requires **Python 3.10+** (tested with 3.13).

```bash
git clone https://github.com/rayanraxay/raxay-sprite-craft-studio.git
cd raxay-sprite-craft-studio

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
python run.py
```

Open <http://localhost:5000>. For MP4 export, install [FFmpeg](https://ffmpeg.org/) and make sure `ffmpeg` is on your `PATH`.

## Build the Windows app

```bash
pip install pyinstaller
pyinstaller RaxayStudio.spec
```

`build_exe.bat` wraps the same command. The executable is written to `dist/RaxayStudio.exe`.

## Project structure

```
├── app.py                  Flask app, REST API and export endpoints
├── run.py                  Development entry point (creates folders, starts the server)
├── main.py                 Frozen-app entry point
├── config.py               App configuration (paths, uploads, limits)
├── models.py               SQLAlchemy project model
├── templates/index.html    The editor UI (single page)
├── static/                 Fonts, favicon and logo
├── media/                  Bundled image library (Emojis, Graphs Mix)
├── RaxayStudio.spec        PyInstaller build spec
└── docs/                   Screenshots
```

## Data and storage

| Path | Purpose |
| --- | --- |
| `instance/app.db` | SQLite database of projects (created on first run) |
| `instance/uploads/` | Imported sprites and generated exports |
| `media/<category>/` | Image library shown in the editor sidebar |
| `settings.json` | Editor preferences |

These runtime files are git-ignored; a fresh clone creates them on first launch.

## API overview

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/api/projects` | List projects |
| `GET/POST/PUT/DELETE` | `/api/projects[/<id>]` | Read, create, update and delete projects |
| `POST` | `/api/projects/<id>/chunked-save` | Save large projects in 10 MB chunks |
| `POST` | `/api/upload-image` | Import an image |
| `POST` | `/api/save-pasted-image` | Save an image pasted into the editor |
| `GET` | `/api/media/categories` | List media categories |
| `GET` | `/api/media/categories/<name>/images` | List images in a category |
| `POST` | `/api/export/mp4` | Render frames to MP4 (FFmpeg) |
| `POST` | `/api/export/zip` | Download frames as a ZIP |
| `GET/POST` | `/api/settings` | Read and save editor settings |

## License

[MIT](LICENSE)
