#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -x ".venv/bin/python" ]; then
    python3 -m venv .venv
fi

. ".venv/bin/activate"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

if ! python - <<'PY'
try:
    import tkinter
except ImportError as exc:
    print("IDPhoto requires Tkinter, but it is not available:")
    print(f"  {exc}")
    print("")
    print("Install the Linux Tk package, then rerun ./run_linux.sh.")
    print("Arch Linux: sudo pacman -S tk")
    print("Debian/Ubuntu: sudo apt install python3-tk")
    print("Fedora: sudo dnf install python3-tkinter")
    raise SystemExit(1)
PY
then
    exit 1
fi

export PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}"
python -m idphoto
