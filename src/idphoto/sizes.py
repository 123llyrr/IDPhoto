from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PhotoSize:
    key: str
    label: str
    width_mm: float
    height_mm: float
    dpi: int = 300
    description: str = ""

    @property
    def width_px(self) -> int:
        return round(self.width_mm / 25.4 * self.dpi)

    @property
    def height_px(self) -> int:
        return round(self.height_mm / 25.4 * self.dpi)

    def __repr__(self) -> str:
        return f"{self.label}（{self.width_mm}×{self.height_mm}mm / {self.width_px}×{self.height_px}px）"


PHOTO_SIZES: dict[str, PhotoSize] = {
    "1inch": PhotoSize("1inch", "1寸", 25, 35, 300, "身份证 / 驾照 / 毕业证"),
    "2inch": PhotoSize("2inch", "2寸", 35, 49, 300, "简历 / 部分护照"),
    "small1inch": PhotoSize("small1inch", "小1寸", 22, 32, 300, "驾驶证"),
    "small2inch": PhotoSize("small2inch", "小2寸", 35, 45, 300, "普通护照"),
    "big1inch": PhotoSize("big1inch", "大1寸", 33, 48, 300, "中国护照"),
    "passport": PhotoSize("passport", "护照通用", 35, 45, 300, "国际护照 / 签证"),
    "social_security": PhotoSize("social_security", "社保卡", 30, 37, 300, "社保卡 / 医保卡"),
    "visa": PhotoSize("visa", "签证", 51, 51, 300, "美国签证等方型照片"),
    "id_card": PhotoSize("id_card", "身份证", 26, 32, 300, "身份证"),
}

SIZE_LABELS = {size.key: size.label for size in PHOTO_SIZES.values()}
SIZE_LABELS_TO_KEY = {size.label: size.key for size in PHOTO_SIZES.values()}
