from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from idphoto.bg_colors import BG_COLORS, BgColor
from idphoto.sizes import PHOTO_SIZES, PhotoSize


class ModelNotReadyError(RuntimeError):
    pass


class NoFaceDetectedError(RuntimeError):
    pass


@dataclass(frozen=True)
class ProcessOptions:
    size_key: str
    bg_color_key: str
    output_dir: Path | None = None
    overwrite: bool = False
    create_print_layout: bool = True


@dataclass(frozen=True)
class ProcessResult:
    source: Path
    photo_output: Path | None = None
    print_output: Path | None = None
    success: bool = False
    duration_seconds: float = 0.0
    error: str | None = None


def process_photo(input_path: Path, options: ProcessOptions) -> ProcessResult:
    start = time.time()
    photo_size = PHOTO_SIZES[options.size_key]
    bg_color = BG_COLORS[options.bg_color_key]

    try:
        input_img = Image.open(input_path).convert("RGB")
    except Exception as exc:
        return ProcessResult(source=input_path, success=False, error=f"无法打开图片: {exc}")

    try:
        no_bg = _remove_background(input_img)
    except ModelNotReadyError:
        return ProcessResult(
            source=input_path, success=False,
            error="AI 模型尚未下载。首次使用需要下载约 170MB 模型文件，请确保网络连接后重试。",
        )
    except Exception as exc:
        return ProcessResult(source=input_path, success=False, error=f"背景去除失败: {exc}")

    try:
        face_box = _detect_face(np.array(input_img))
    except NoFaceDetectedError:
        face_box = None
    except Exception:
        face_box = None

    try:
        photo = _crop_and_resize_to_id_photo(no_bg, photo_size, face_box)
        composited = _apply_background(photo, bg_color)
    except Exception as exc:
        return ProcessResult(source=input_path, success=False, error=f"裁切/换底失败: {exc}")

    output_dir = options.output_dir or input_path.parent
    output_dir.mkdir(parents=True, exist_ok=True)

    stem = input_path.stem
    output_path = _resolve_path(output_dir / f"{stem}_{photo_size.key}_{bg_color.key}.png", options.overwrite)

    try:
        composited.save(output_path, "PNG")
    except Exception as exc:
        return ProcessResult(source=input_path, success=False, error=f"导出失败: {exc}")

    print_layout_path = None
    if options.create_print_layout:
        try:
            layout = _create_print_layout(composited, photo_size)
            layout_path = _resolve_path(output_dir / f"{stem}_{photo_size.key}_{bg_color.key}_排版.jpg", options.overwrite)
            layout.save(layout_path, "JPEG", quality=95)
            print_layout_path = layout_path
        except Exception:
            pass  # 排版图失败不影响主输出

    elapsed = time.time() - start
    return ProcessResult(
        source=input_path,
        photo_output=output_path,
        print_output=print_layout_path,
        success=True,
        duration_seconds=elapsed,
    )


def _remove_background(image: Image.Image) -> Image.Image:
    try:
        from rembg import remove
    except ImportError:
        raise ModelNotReadyError("rembg 未安装")

    try:
        result = remove(image, only_mask=False)
    except Exception as exc:
        exc_msg = str(exc).lower()
        if "download" in exc_msg or "onnx" in exc_msg or "model" in exc_msg:
            raise ModelNotReadyError(
                "AI 模型加载失败，可能尚未下载。请确保网络连接后重试。"
            )
        raise

    if result is None:
        raise RuntimeError("rembg 返回空结果")
    return result


def _detect_face(image_array: np.ndarray) -> tuple[int, int, int, int] | None:
    import cv2
    gray = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    face_cascade = cv2.CascadeClassifier(cascade_path)
    if face_cascade.empty():
        return None
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80))
    if len(faces) == 0:
        return None
    largest = max(faces, key=lambda f: f[2] * f[3])
    return tuple(largest)


def _crop_and_resize_to_id_photo(
    rgba_image: Image.Image,
    target_size: PhotoSize,
    face_box: tuple[int, int, int, int] | None,
) -> Image.Image:
    arr = np.array(rgba_image)
    if arr.shape[2] != 4:
        raise RuntimeError("抠图结果缺少透明通道")

    alpha = arr[:, :, 3]
    mask = alpha > 30
    rows = np.any(mask, axis=1)
    cols = np.any(mask, axis=0)

    if not rows.any() or not cols.any():
        raise RuntimeError("未检测到人物轮廓")

    y_top = int(np.argmax(rows))
    y_bottom = int(len(rows) - np.argmax(rows[::-1]))
    x_left = int(np.argmax(cols))
    x_right = int(len(cols) - np.argmax(cols[::-1]))

    head_height = y_bottom - y_top
    body_center_x = (x_left + x_right) // 2

    if face_box:
        fx, fy, fw, fh = face_box
        face_center_y = fy + fh // 2
        face_h = fh
    else:
        face_center_y = y_top + head_height * 3 // 10
        face_h = head_height * 2 // 3

    tw = target_size.width_px
    th = target_size.height_px
    target_aspect = tw / th

    face_ratio_in_photo = 0.65
    crop_h = int(face_h / face_ratio_in_photo)
    crop_w = int(crop_h * target_aspect)

    orig_h, orig_w = arr.shape[:2]
    if crop_w > orig_w:
        crop_w = orig_w
        crop_h = int(crop_w / target_aspect)
    if crop_h > orig_h:
        crop_h = orig_h
        crop_w = int(crop_h * target_aspect)

    face_to_top_ratio = 0.22
    desired_top = int(face_center_y - crop_h * face_to_top_ratio)
    desired_top = max(0, min(desired_top, orig_h - crop_h))

    desired_left = int(body_center_x - crop_w / 2)
    desired_left = max(0, min(desired_left, orig_w - crop_w))

    cropped = rgba_image.crop(
        (desired_left, desired_top, desired_left + crop_w, desired_top + crop_h)
    )

    return cropped.resize((tw, th), Image.LANCZOS)


def _apply_background(photo: Image.Image, bg_color: BgColor) -> Image.Image:
    tw, th = photo.size
    if bg_color.key == "gradient_blue":
        bg = Image.new("RGB", (tw, th))
        _draw_gradient(bg, BG_COLORS["blue"].rgb, (150, 200, 255))
    else:
        bg = Image.new("RGB", (tw, th), bg_color.rgb)

    if photo.mode == "RGBA":
        bg.paste(photo, (0, 0), photo)
    else:
        bg.paste(photo, (0, 0))

    return bg


def _draw_gradient(image: Image.Image, top_color: tuple[int, int, int], bottom_color: tuple[int, int, int]) -> None:
    w, h = image.size
    arr = np.array(image, dtype=np.float32)
    for y in range(h):
        ratio = y / h
        r = int(top_color[0] * (1 - ratio) + bottom_color[0] * ratio)
        g = int(top_color[1] * (1 - ratio) + bottom_color[1] * ratio)
        b = int(top_color[2] * (1 - ratio) + bottom_color[2] * ratio)
        arr[y, :] = [r, g, b]
    image_arr = Image.fromarray(arr.astype(np.uint8), "RGB")
    image.paste(image_arr)


def _create_print_layout(photo: Image.Image, photo_size: PhotoSize) -> Image.Image:
    pw, ph = photo.size
    mm_w = photo_size.width_mm
    mm_h = photo_size.height_mm
    dpi = photo_size.dpi

    paper_w = int(152 / 25.4 * dpi)
    paper_h = int(102 / 25.4 * dpi)

    margin_mm = 4
    margin_px = int(margin_mm / 25.4 * dpi)

    if mm_w > mm_h:
        cols = 2
        rows = 2
    elif mm_h >= 40:
        cols = 2
        rows = 2
    else:
        cols = 4
        rows = 2

    total_w = cols * pw + (cols - 1) * margin_px
    total_h = rows * ph + (rows - 1) * margin_px

    offset_x = max(0, (paper_w - total_w) // 2)
    offset_y = max(0, (paper_h - total_h) // 2)

    layout = Image.new("RGB", (paper_w, paper_h), (255, 255, 255))

    for row in range(rows):
        for col in range(cols):
            x = offset_x + col * (pw + margin_px)
            y = offset_y + row * (ph + margin_px)
            layout.paste(photo, (x, y))

    return layout


def _resolve_path(path: Path, overwrite: bool) -> Path:
    if overwrite or not path.exists():
        return path
    counter = 2
    while True:
        candidate = path.with_name(f"{path.stem}_{counter}{path.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1
