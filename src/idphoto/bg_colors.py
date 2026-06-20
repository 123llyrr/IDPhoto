from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BgColor:
    key: str
    label: str
    hex: str
    rgb: tuple[int, int, int]
    description: str = ""


BG_COLORS: dict[str, BgColor] = {
    "blue": BgColor("blue", "蓝色", "#438EDB", (67, 142, 219), "通用证件照背景"),
    "white": BgColor("white", "白色", "#FFFFFF", (255, 255, 255), "通用证件照背景"),
    "red": BgColor("red", "红色", "#D9001B", (217, 0, 27), "特殊场合使用"),
    "gradient_blue": BgColor("gradient_blue", "渐变蓝", "#438EDB→淡蓝", (67, 142, 219), "部分场合要求"),
}

COLOR_LABELS = {color.key: color.label for color in BG_COLORS.values()}
COLOR_LABELS_TO_KEY = {color.label: color.key for color in BG_COLORS.values()}
