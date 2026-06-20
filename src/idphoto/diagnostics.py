from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path


def check_module(name: str, label: str | None = None) -> bool:
    display = label or name
    try:
        importlib.import_module(name)
        print(f"  ✅ {display}")
        return True
    except ImportError as exc:
        print(f"  ❌ {display}: {exc}")
        return False


def check_python_packages() -> None:
    print("\nPython 依赖检查：")
    deps = [
        ("PIL", "Pillow"),
        ("rembg", "rembg (AI 抠图)"),
        ("onnxruntime", "onnxruntime"),
        ("cv2", "opencv-python-headless (人脸检测)"),
        ("numpy", "numpy"),
    ]
    for mod, label in deps:
        check_module(mod, label)


def check_model() -> None:
    print("\nAI 模型检查：")
    possible_paths = [
        Path.home() / ".u2net" / "u2net.onnx",
        Path.home() / ".local" / "share" / ".u2net" / "u2net.onnx",
        Path(os.environ.get("U2NET_HOME", "")) / "u2net.onnx" if os.environ.get("U2NET_HOME") else None,
    ]
    model_path = None
    for p in possible_paths:
        if p and p.exists():
            model_path = p
            break
    if model_path:
        size_mb = model_path.stat().st_size / (1024 * 1024)
        print(f"  ✅ u2net.onnx ({size_mb:.0f} MB) @ {model_path}")
    else:
        print("  ❌ u2net.onnx 未下载")
        print("     首次使用时自动下载（约 170MB），只需下载一次")
        print("     也可运行: python -c 'from rembg import remove; remove(...)'")


def check_gui() -> None:
    print("\nGUI 环境检查：")
    try:
        import tkinter
        print("  ✅ tkinter 可用")
    except ImportError as exc:
        print(f"  ❌ tkinter: {exc}")
        print("     Linux: sudo pacman -S tk (Arch) / sudo apt install python3-tk (Debian)")


def check_platform() -> None:
    print(f"\n系统信息：")
    print(f"  OS: {os.name}")
    print(f"  Python: {sys.version}")
    print(f"  平台: {sys.platform}")


def main() -> int:
    print("=" * 50)
    print("IDPhoto Studio - 环境诊断")
    print("=" * 50)

    check_platform()
    check_python_packages()
    check_model()
    check_gui()

    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
