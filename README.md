# PDF Combiner

A simple, portable Windows app to merge multiple PDF files into one — with bookmarks created from each file's name, and the original PDF bookmarks nested underneath.

မြန်မာ UI ပါဝင်ပြီး Pyidaungsu font ကို bundle လုပ်ထားပါတယ်။ Python မရှိလည်း EXE ကို တိုက်ရိုက် run လို့ရပါတယ်။

## Features

- **Merge multiple PDFs** — add files in any order, reorder with Move Up / Move Down
- **Bookmarks** — each input file becomes a top-level bookmark (named after the file); the source PDF's own bookmarks are nested beneath it with correct page offsets
- **Burmese UI** — full Myanmar interface, rendered in Pyidaungsu (bundled in the EXE, no system font install needed)
- **Portable EXE** — Python, PyMuPDF, tkinter and the font are all inside one file
- **Duplicate protection** — the same file can't be added twice; the output path can't be an input file
- **Auto-install** — running the `.py` directly auto-installs PyMuPDF on first run if it is missing

## Download

Get the latest release from the [Releases](https://github.com/R4in8ow/pdf-combiner/releases) page, or grab `PDFCombiner.exe` from this repo.

No installation needed — just double-click `PDFCombiner.exe`.

## Usage

1. Click **Add PDFs** and pick one or more PDF files (or drag them in order).
2. Reorder with **Move Up** / **Move Down**, remove with **Remove** / **Clear**.
3. Choose the output path (defaults to `merged.pdf` in the first file's folder).
4. Tick **Bookmarks** (on by default) to include bookmarks from filenames.
5. Click **Merge PDFs**. On success you can open the output folder.

## Run from source

Requires Python 3.10+.

```bat
run_pdf_combiner.bat
```

Double-click it — it finds Python on any Windows PC (no hardcoded path) and runs the app. PyMuPDF is auto-installed on first run if missing.

Or manually:

```bash
pip install -r requirements.txt
python pdf_combiner.py
```

## Build the EXE (Windows)

```bat
build_exe.bat
```

Double-click it. It installs PyMuPDF + PyInstaller, then builds `dist\PDFCombiner.exe` with the bundled Pyidaungsu font. A full log is saved to `build.log`.

## Files

| File | Purpose |
|---|---|
| `PDFCombiner.exe` | Portable Windows app (no Python needed) |
| `pdf_combiner.py` | The app source (tkinter + PyMuPDF) |
| `requirements.txt` | Python dependency (`PyMuPDF>=1.24`) |
| `run_pdf_combiner.bat` | Double-click launcher for the `.py` |
| `build_exe.bat` | Builds the portable EXE with PyInstaller |
| `Pyidaungsu-Regular.ttf` | Bundled Myanmar font (add to this folder before building the EXE) |

> **Note:** `Pyidaungsu-Regular.ttf` is not in this repo. Place the font file next to `build_exe.bat` before building, or the EXE will fall back to the Windows system font (Myanmar Text).

## Requirements

- Windows 10/11 (64-bit) for the EXE
- Python 3.10+ for running from source

## License

MIT — see [LICENSE](LICENSE).

## Credits

Developed by **R4in8ow**.
