from __future__ import annotations

import argparse
from pathlib import Path

from idphoto.core import process_photo, ProcessOptions
from idphoto.sizes import PHOTO_SIZES
from idphoto.bg_colors import BG_COLORS


def build_parser() -> argparse.ArgumentParser:
    size_keys = list(PHOTO_SIZES.keys())
    color_keys = list(BG_COLORS.keys())

    parser = argparse.ArgumentParser(description="Create ID photos with AI background removal.")
    parser.add_argument("photos", nargs="+", type=Path, help="Photo file paths (jpg/png/bmp/webp)")
    parser.add_argument(
        "--size",
        choices=size_keys,
        default="1inch",
        help="ID photo size",
    )
    parser.add_argument(
        "--bg-color",
        choices=color_keys,
        default="blue",
        help="Background color",
    )
    parser.add_argument("--output-dir", "-o", type=Path, default=None, help="Output folder")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing output files")
    parser.add_argument(
        "--no-print-layout",
        action="store_true",
        help="Skip 6-inch print layout generation",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    failed = 0

    for photo_path in args.photos:
        if not photo_path.exists():
            print(f"FAIL: {photo_path}: file not found")
            failed += 1
            continue

        options = ProcessOptions(
            size_key=args.size,
            bg_color_key=args.bg_color,
            output_dir=args.output_dir,
            overwrite=args.overwrite,
            create_print_layout=not args.no_print_layout,
        )
        result = process_photo(photo_path, options)

        if result.success:
            msg = f"OK: {result.source} -> {result.photo_output}"
            if result.print_output:
                msg += f" (print layout: {result.print_output})"
            print(msg)
        else:
            failed += 1
            print(f"FAIL: {result.source}: {result.error}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
