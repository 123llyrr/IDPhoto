# IDPhoto Studio

IDPhoto Studio is a cross-platform desktop tool for creating ID/passport photos with AI-powered background removal. All processing is done **locally on your machine** — no files uploaded, no internet required after model download.

**中文**：IDPhoto Studio 是一个跨平台本地证件照制作工具。AI 自动抠图换底，文件全程在本地处理，不上传、不联网。

## Features

- **AI Background Removal** — Powered by rembg (u2net), works on any background
- **Standard Photo Sizes** — 1寸, 2寸, 小1寸, 大1寸, 护照, 签证, 社保卡, 身份证
- **Background Colors** — Blue, white, red, gradient blue  
- **Auto Face Detection** — OpenCV-based face centering for consistent composition
- **Print Layout** — Automatically arrange multiple ID photos on 6-inch photo paper (8 per sheet for 1寸, 4 for 2寸)
- **Batch Processing** — Process multiple photos at once
- **Cross-Platform** — Windows and Linux
- **Privacy First** — All processing runs on your machine, zero data uploaded
- **CLI + GUI** — Both graphical and command-line interfaces

## Quick Start

### Linux

```bash
chmod +x run_linux.sh
./run_linux.sh
```

### Windows

Double-click `run_windows.bat`.

Both scripts automatically create a Python virtual environment, install dependencies, and launch the app.

### First Run

On first use, the AI model (u2net.onnx ~170MB) is automatically downloaded. This happens once.

## Command Line

```bash
# Install in venv first via run_linux.sh, then:
.venv/bin/idphoto photo.jpg --size 1inch --bg-color blue

# Multiple photos
.venv/bin/idphoto photo1.jpg photo2.jpg --size 2inch --bg-color red

# Custom output dir
.venv/bin/idphoto photo.jpg --size passport --bg-color white -o ./output --overwrite
```

### Options

| Option | Default | Description |
|--------|---------|-------------|
| `--size` | `1inch` | Photo size: `1inch`, `2inch`, `small1inch`, `small2inch`, `big1inch`, `passport`, `social_security`, `visa`, `id_card` |
| `--bg-color` | `blue` | Background color: `blue`, `white`, `red`, `gradient_blue` |
| `--output-dir` / `-o` | source folder | Output directory |
| `--overwrite` | off | Overwrite existing files |
| `--no-print-layout` | off | Skip 6-inch print layout generation |

## Print Layout

The tool can generate a print-ready layout on 6-inch photo paper (152×102mm):
- **1寸 photo**: 4 columns × 2 rows = **8 photos per sheet**
- **2寸 photo**: 2 columns × 2 rows = **4 photos per sheet**

Take the layout files to a photo printing shop or print at home.

## Screenshots

(TODO: add screenshots)

## Photo Sizes

| Key | Label | Size (mm) | Pixels @300dpi | Use Case |
|-----|-------|-----------|---------------|----------|
| `1inch` | 1寸 | 25×35 | 295×413 | ID card, driver's license, diploma |
| `2inch` | 2寸 | 35×49 | 413×579 | Resume, some passports |
| `small1inch` | 小1寸 | 22×32 | 260×378 | Driver's license |
| `small2inch` | 小2寸 | 35×45 | 413×531 | Regular passport |
| `big1inch` | 大1寸 | 33×48 | 390×567 | Chinese passport |
| `passport` | 护照通用 | 35×45 | 413×531 | International passport/visa |
| `social_security` | 社保卡 | 30×37 | 354×437 | Social security card |
| `visa` | 签证 | 51×51 | 602×602 | US visa and other square formats |
| `id_card` | 身份证 | 26×32 | 307×378 | National ID card |

## Background Colors

| Color | Hex | Use |
|-------|-----|-----|
| Blue | #438EDB | Standard ID photo |
| White | #FFFFFF | Standard ID photo |
| Red | #D9001B | Special occasions |
| Gradient Blue | #438EDB→fade | Some official requirements |

## Tech Stack

- Python 3.10+
- Tkinter (GUI)
- rembg + onnxruntime (AI background removal)
- OpenCV (face detection)
- Pillow (image processing)
- PyInstaller (Windows EXE packaging)

## Project Structure

```
IDPhoto/
├── pyproject.toml
├── requirements.txt
├── requirements-build.txt
├── run_linux.sh
├── run_windows.bat
├── build_windows.bat
├── LICENSE
├── README.md
├── 公众号推文.md
└── src/idphoto/
    ├── __init__.py
    ├── __main__.py
    ├── app.py         # Tkinter GUI
    ├── cli.py         # CLI
    ├── core.py        # Core processing logic
    ├── sizes.py       # Photo size definitions
    ├── bg_colors.py   # Background color definitions
    └── diagnostics.py # Environment diagnostics
```

## Build Windows EXE

```bat
build_windows.bat
```

Output: `dist/IDPhoto.exe`

## License

MIT
