from __future__ import annotations

import ctypes
import os
import queue
import threading
import webbrowser
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
from tkinter import END, BOTH, LEFT, RIGHT, Y, filedialog, messagebox
import tkinter as tk
from tkinter import ttk

from idphoto.core import process_photo, ProcessOptions
from idphoto.sizes import PHOTO_SIZES, SIZE_LABELS_TO_KEY
from idphoto.bg_colors import BG_COLORS, COLOR_LABELS


COLORS = {
    "shell": "#0f172a",
    "surface": "#f4f7fb",
    "card": "#ffffff",
    "card_border": "#dbe4ef",
    "text": "#172033",
    "muted": "#64748b",
    "primary": "#2563eb",
    "primary_dark": "#1d4ed8",
    "accent": "#14b8a6",
    "log_bg": "#0b1220",
    "log_fg": "#d8e4f3",
}

FONT_UI = "Microsoft YaHei UI" if os.name == "nt" else "Noto Sans CJK SC"
FONT_MONO = "Microsoft YaHei UI" if os.name == "nt" else "Noto Sans Mono CJK SC"

COLOR_SWATCHES = {
    "blue": "#438EDB",
    "white": "#E8E8E8",
    "red": "#D9001B",
    "gradient_blue": "#6BA3E8",
}

SIZE_OPTIONS = [s.label for s in PHOTO_SIZES.values()]


class IDPhotoApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("IDPhoto Studio - 本地证件照制作器")
        self.geometry("1180x760")
        self.minsize(980, 680)

        self.photo_files: list[Path] = []
        self.output_dir = tk.StringVar(value="")
        self.size_label = tk.StringVar(value=SIZE_OPTIONS[0])
        self.overwrite_existing = tk.BooleanVar(value=False)
        self.create_print_layout = tk.BooleanVar(value=True)
        self.recursive_folder = tk.BooleanVar(value=False)
        self.status_text = tk.StringVar(value="就绪")
        self.file_count_text = tk.StringVar(value="0 张照片")
        self.event_queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self.worker: threading.Thread | None = None

        self._build_ui()
        self.after(100, self._poll_worker_events)

    def _build_ui(self) -> None:
        self._configure_styles()
        self.configure(bg=COLORS["surface"])

        root = ttk.Frame(self, style="App.TFrame", padding=(18, 16, 18, 12))
        root.pack(fill=BOTH, expand=True)

        hero = ttk.Frame(root, style="Hero.TFrame", padding=(22, 18))
        hero.pack(fill="x")

        hero_left = ttk.Frame(hero, style="Hero.TFrame")
        hero_left.pack(side=LEFT, fill="x", expand=True)
        ttk.Label(hero_left, text="IDPhoto Studio", style="HeroTitle.TLabel").pack(anchor="w")
        ttk.Label(
            hero_left,
            text="面向 Windows / Linux 的本地证件照制作工具。AI 抠图换底，文件不上传，免费不限量。",
            style="HeroSub.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        hero_badges = ttk.Frame(hero, style="Hero.TFrame")
        hero_badges.pack(side=RIGHT)
        self._hero_badge(hero_badges, "引擎", "AI 抠图").pack(side=LEFT, padx=(0, 10))
        self._hero_badge(hero_badges, "隐私", "仅本地处理").pack(side=LEFT)

        content = ttk.Frame(root, style="App.TFrame")
        content.pack(fill=BOTH, expand=True, pady=(16, 0))

        left = ttk.Frame(content, style="App.TFrame")
        left.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 14))

        right_shell = ttk.Frame(content, style="App.TFrame", width=370)
        right_shell.pack(side=RIGHT, fill=BOTH)
        right_shell.pack_propagate(False)

        right_canvas = tk.Canvas(right_shell, bg=COLORS["surface"], bd=0, highlightthickness=0)
        right_scrollbar = ttk.Scrollbar(right_shell, orient="vertical", command=right_canvas.yview)
        right = ttk.Frame(right_canvas, style="App.TFrame")
        right_window = right_canvas.create_window((0, 0), window=right, anchor="nw")
        right.bind("<Configure>", lambda event: right_canvas.configure(scrollregion=right_canvas.bbox("all")))
        right_canvas.bind("<Configure>", lambda event: right_canvas.itemconfigure(right_window, width=event.width))
        right_canvas.configure(yscrollcommand=right_scrollbar.set)
        right_canvas.pack(side=LEFT, fill=BOTH, expand=True)
        right_scrollbar.pack(side=RIGHT, fill=Y)

        file_card = self._card(left)
        file_card.pack(fill=BOTH, expand=True)
        file_head = ttk.Frame(file_card, style="Card.TFrame")
        file_head.pack(fill="x")
        ttk.Label(file_head, text="照片队列", style="CardTitle.TLabel").pack(side=LEFT)
        ttk.Label(file_head, textvariable=self.file_count_text, style="Pill.TLabel").pack(side=RIGHT)

        list_frame = ttk.Frame(file_card, style="Card.TFrame")
        list_frame.pack(fill=BOTH, expand=True, pady=(12, 0))

        self.file_list = tk.Listbox(
            list_frame,
            height=15,
            selectmode=tk.EXTENDED,
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["card_border"],
            highlightcolor=COLORS["primary"],
            activestyle="none",
            font=(FONT_UI, 10),
            bg="#fbfdff",
            fg=COLORS["text"],
            selectbackground=COLORS["primary"],
            selectforeground="#ffffff",
            exportselection=False,
        )
        self.file_list.pack(side=LEFT, fill=BOTH, expand=True)

        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.file_list.yview)
        scrollbar.pack(side=RIGHT, fill=Y)
        self.file_list.configure(yscrollcommand=scrollbar.set)

        file_buttons = ttk.Frame(file_card, style="Card.TFrame")
        file_buttons.pack(fill="x", pady=(12, 0))
        ttk.Button(file_buttons, text="添加照片", command=self.add_files, style="Secondary.TButton").pack(side=LEFT)
        ttk.Button(file_buttons, text="添加文件夹", command=self.add_folder, style="Secondary.TButton").pack(side=LEFT, padx=(8, 0))
        ttk.Button(file_buttons, text="移除", command=self.remove_selected, style="Ghost.TButton").pack(side=LEFT, padx=(8, 0))
        ttk.Button(file_buttons, text="上移", command=lambda: self.move_selected(-1), style="Ghost.TButton").pack(side=LEFT, padx=(8, 0))
        ttk.Button(file_buttons, text="下移", command=lambda: self.move_selected(1), style="Ghost.TButton").pack(side=LEFT, padx=(8, 0))
        ttk.Button(file_buttons, text="清空", command=self.clear_files, style="Ghost.TButton").pack(side=LEFT, padx=(8, 0))
        ttk.Checkbutton(file_buttons, text="包含子文件夹", variable=self.recursive_folder).pack(side=RIGHT)

        log_card = self._card(left)
        log_card.pack(fill=BOTH, expand=False, pady=(14, 0))
        ttk.Label(log_card, text="活动日志", style="CardTitle.TLabel").pack(anchor="w")
        self.log_text = tk.Text(
            log_card,
            height=9,
            wrap="word",
            state="disabled",
            bd=0,
            padx=12,
            pady=10,
            font=(FONT_MONO, 9),
            bg=COLORS["log_bg"],
            fg=COLORS["log_fg"],
            insertbackground=COLORS["log_fg"],
        )
        self.log_text.pack(fill=BOTH, expand=True, pady=(10, 0))

        size_card = self._card(right)
        size_card.pack(fill="x")
        ttk.Label(size_card, text="证件照尺寸", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(size_card, text="选择你要制作的证件照尺寸。", style="Muted.TLabel", wraplength=320).pack(anchor="w", pady=(4, 10))

        ttk.Label(size_card, text="尺寸规格", style="Field.TLabel").pack(anchor="w")
        self.size_combo = ttk.Combobox(
            size_card,
            textvariable=self.size_label,
            values=SIZE_OPTIONS,
            state="readonly",
        )
        self.size_combo.pack(fill="x", pady=(4, 0))
        self.size_combo.bind("<<ComboboxSelected>>", self._on_size_changed)

        self.size_info_label = ttk.Label(
            size_card, text="", style="Muted.TLabel", wraplength=320
        )
        self.size_info_label.pack(anchor="w", pady=(6, 0))
        self._update_size_info()

        bg_card = self._card(right)
        bg_card.pack(fill="x", pady=(14, 0))
        ttk.Label(bg_card, text="背景色", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(bg_card, text="选择证件照的背景颜色。", style="Muted.TLabel", wraplength=320).pack(anchor="w", pady=(4, 10))

        color_grid = ttk.Frame(bg_card, style="Card.TFrame")
        color_grid.pack(fill="x")
        self.color_buttons: dict[str, tk.Button] = {}
        for i, (ckey, color) in enumerate(BG_COLORS.items()):
            btn = tk.Button(
                color_grid,
                text=color.label,
                bg=COLOR_SWATCHES[ckey] if ckey != "white" else "#E8E8E8",
                fg="#1a1a1a" if ckey == "white" or ckey == "gradient_blue" else "#ffffff",
                relief="flat",
                bd=2,
                padx=10,
                pady=8,
                font=(FONT_UI, 9, "bold"),
                command=lambda k=ckey: self._select_color(k),
            )
            btn.grid(row=i // 2, column=i % 2, padx=(0, 6), pady=(0, 6), sticky="ew")
            self.color_buttons[ckey] = btn
            if ckey == list(BG_COLORS.keys())[0]:
                btn.configure(highlightbackground=COLORS["primary"], highlightthickness=2)
        color_grid.columnconfigure(0, weight=1)
        color_grid.columnconfigure(1, weight=1)

        self.selected_color_key = list(BG_COLORS.keys())[0]

        options_card = self._card(right)
        options_card.pack(fill="x", pady=(14, 0))
        ttk.Label(options_card, text="处理选项", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Checkbutton(options_card, text="生成 6寸排版打印图（可排多张证件照到一张照片纸上）", variable=self.create_print_layout).pack(
            anchor="w", pady=(10, 0)
        )
        ttk.Checkbutton(options_card, text="覆盖已有输出文件", variable=self.overwrite_existing).pack(
            anchor="w", pady=(6, 0)
        )

        output_card = self._card(right)
        output_card.pack(fill="x", pady=(14, 0))
        ttk.Label(output_card, text="输出位置", style="CardTitle.TLabel").pack(anchor="w")
        self.output_entry = ttk.Entry(output_card, textvariable=self.output_dir)
        self.output_entry.pack(fill="x", pady=(10, 8))
        output_buttons = ttk.Frame(output_card, style="Card.TFrame")
        output_buttons.pack(fill="x")
        ttk.Button(output_buttons, text="选择文件夹", command=self.choose_output_dir, style="Secondary.TButton").pack(
            side=LEFT
        )
        ttk.Button(output_buttons, text="打开", command=self.open_output_dir, style="Ghost.TButton").pack(
            side=LEFT, padx=(8, 0)
        )
        ttk.Label(output_card, text="留空则输出到原照片所在目录。", style="Muted.TLabel").pack(anchor="w", pady=(8, 0))

        action_card = self._card(right)
        action_card.pack(fill="x", pady=(14, 0))
        self.start_button = ttk.Button(
            action_card, text="开始制作", command=self.start_processing, style="Primary.TButton"
        )
        self.start_button.pack(fill="x")
        self.progress = ttk.Progressbar(
            action_card,
            orient="horizontal",
            mode="determinate",
            style="Accent.Horizontal.TProgressbar",
        )
        self.progress.pack(fill="x", pady=(12, 0))
        ttk.Label(action_card, textvariable=self.status_text, style="Status.TLabel", wraplength=320).pack(
            anchor="w", pady=(10, 0)
        )

        footer = ttk.Frame(root, style="App.TFrame")
        footer.pack(fill="x", pady=(10, 0))
        ttk.Label(
            footer,
            text="IDPhoto Studio 在 Windows / Linux 本地运行。AI 抠图基于 rembg，人脸检测基于 OpenCV。不上传、不联网、免费。",
            style="Footer.TLabel",
        ).pack(side=LEFT)

    def _configure_styles(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(".", font=(FONT_UI, 10))
        style.configure("App.TFrame", background=COLORS["surface"])
        style.configure("Hero.TFrame", background=COLORS["shell"])
        style.configure("Card.TFrame", background=COLORS["card"], relief="flat")
        style.configure(
            "HeroTitle.TLabel",
            background=COLORS["shell"],
            foreground="#ffffff",
            font=(FONT_UI, 24, "bold"),
        )
        style.configure(
            "HeroSub.TLabel",
            background=COLORS["shell"],
            foreground="#b8c4d9",
            font=(FONT_UI, 10),
        )
        style.configure(
            "BadgeTitle.TLabel",
            background=COLORS["shell"],
            foreground="#8ea0bf",
            font=(FONT_UI, 8, "bold"),
        )
        style.configure(
            "BadgeValue.TLabel",
            background=COLORS["shell"],
            foreground="#ffffff",
            font=(FONT_UI, 10, "bold"),
        )
        style.configure(
            "CardTitle.TLabel",
            background=COLORS["card"],
            foreground=COLORS["text"],
            font=(FONT_UI, 13, "bold"),
        )
        style.configure(
            "Muted.TLabel",
            background=COLORS["card"],
            foreground=COLORS["muted"],
            font=(FONT_UI, 9),
        )
        style.configure(
            "Footer.TLabel",
            background=COLORS["surface"],
            foreground=COLORS["muted"],
            font=(FONT_UI, 9),
        )
        style.configure(
            "Field.TLabel",
            background=COLORS["card"],
            foreground="#334155",
            font=(FONT_UI, 9, "bold"),
        )
        style.configure(
            "Pill.TLabel",
            background="#e8f0ff",
            foreground=COLORS["primary"],
            padding=(10, 4),
            font=(FONT_UI, 9, "bold"),
        )
        style.configure(
            "Status.TLabel",
            background=COLORS["card"],
            foreground=COLORS["muted"],
            font=(FONT_UI, 9, "bold"),
        )
        style.configure(
            "TEntry",
            fieldbackground="#fbfdff",
            bordercolor=COLORS["card_border"],
            lightcolor=COLORS["card_border"],
            darkcolor=COLORS["card_border"],
            padding=6,
        )
        style.configure(
            "TCombobox",
            fieldbackground="#fbfdff",
            bordercolor=COLORS["card_border"],
            padding=5,
        )
        style.configure(
            "Primary.TButton",
            background=COLORS["primary"],
            foreground="#ffffff",
            padding=(14, 9),
            font=(FONT_UI, 10, "bold"),
        )
        style.map(
            "Primary.TButton",
            background=[("active", COLORS["primary_dark"]), ("disabled", "#94a3b8")],
        )
        style.configure(
            "Secondary.TButton",
            background="#eaf1ff",
            foreground=COLORS["primary"],
            padding=(12, 8),
            font=(FONT_UI, 9, "bold"),
        )
        style.map("Secondary.TButton", background=[("active", "#dbeafe")])
        style.configure(
            "Ghost.TButton",
            background="#f8fafc",
            foreground="#475569",
            padding=(10, 8),
            font=(FONT_UI, 9),
        )
        style.map("Ghost.TButton", background=[("active", "#eef2f7")])
        style.configure(
            "Accent.Horizontal.TProgressbar",
            troughcolor="#e5edf7",
            background=COLORS["accent"],
            bordercolor="#e5edf7",
            lightcolor=COLORS["accent"],
            darkcolor=COLORS["accent"],
        )

    def _card(self, parent: tk.Widget) -> ttk.Frame:
        return ttk.Frame(parent, style="Card.TFrame", padding=16)

    def _hero_badge(self, parent: tk.Widget, title: str, value: str) -> ttk.Frame:
        badge = ttk.Frame(parent, style="Hero.TFrame", padding=(12, 8))
        ttk.Label(badge, text=title, style="BadgeTitle.TLabel").pack(anchor="e")
        ttk.Label(badge, text=value, style="BadgeValue.TLabel").pack(anchor="e")
        return badge

    def _on_size_changed(self, _event: object | None = None) -> None:
        self._update_size_info()

    def _update_size_info(self) -> None:
        label = self.size_label.get()
        key = SIZE_LABELS_TO_KEY.get(label)
        if key and key in PHOTO_SIZES:
            sz = PHOTO_SIZES[key]
            self.size_info_label.config(
                text=f"{sz.width_mm}×{sz.height_mm}mm  ({sz.width_px}×{sz.height_px}px  {sz.dpi}dpi)\n{sz.description}"
            )

    def _select_color(self, key: str) -> None:
        prev_key = self.selected_color_key
        if prev_key in self.color_buttons:
            self.color_buttons[prev_key].configure(highlightthickness=0)
        self.color_buttons[key].configure(
            highlightbackground=COLORS["primary"], highlightthickness=2
        )
        self.selected_color_key = key

    def add_files(self) -> None:
        paths = filedialog.askopenfilenames(
            title="选择照片",
            filetypes=[
                ("图片文件", "*.jpg *.jpeg *.png *.bmp *.webp"),
                ("所有文件", "*.*"),
            ],
        )
        self._add_paths(Path(path) for path in paths)

    def add_folder(self) -> None:
        folder = filedialog.askdirectory(title="选择包含照片的文件夹")
        if not folder:
            return
        folder_path = Path(folder)
        exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
        if hasattr(self, "recursive_folder") and self.recursive_folder.get():
            paths = sorted(
                path for path in folder_path.rglob("*") if path.suffix.lower() in exts
            )
        else:
            paths = sorted(
                path
                for path in folder_path.iterdir()
                if path.suffix.lower() in exts
            )
        self._add_paths(paths)

    def remove_selected(self) -> None:
        selected = set(self.file_list.curselection())
        if not selected:
            return
        self.photo_files = [
            path for index, path in enumerate(self.photo_files) if index not in selected
        ]
        self._refresh_file_list()

    def move_selected(self, direction: int) -> None:
        selected = list(self.file_list.curselection())
        if not selected:
            return
        indexes = selected if direction < 0 else list(reversed(selected))
        for index in indexes:
            new_index = index + direction
            if new_index < 0 or new_index >= len(self.photo_files):
                continue
            self.photo_files[index], self.photo_files[new_index] = (
                self.photo_files[new_index],
                self.photo_files[index],
            )
        self._refresh_file_list()
        for index in [
            item + direction
            for item in selected
            if 0 <= item + direction < len(self.photo_files)
        ]:
            self.file_list.selection_set(index)

    def clear_files(self) -> None:
        self.photo_files.clear()
        self._refresh_file_list()

    def choose_output_dir(self) -> None:
        folder = filedialog.askdirectory(title="选择输出文件夹")
        if folder:
            self.output_dir.set(folder)

    def open_output_dir(self) -> None:
        folder = self.output_dir.get().strip()
        if folder:
            path = Path(folder)
        elif self.photo_files:
            path = self.photo_files[0].parent
        else:
            path = Path.home()
        if not path.exists():
            messagebox.showwarning("找不到文件夹", f"文件夹不存在：\n{path}")
            return
        if os.name == "nt":
            os.startfile(path)
        else:
            webbrowser.open(path.as_uri())

    def start_processing(self) -> None:
        if self.worker and self.worker.is_alive():
            return
        if not self.photo_files:
            messagebox.showwarning("未添加照片", "请先添加至少一张照片。")
            return

        size_key = SIZE_LABELS_TO_KEY.get(self.size_label.get(), "1inch")
        bg_key = self.selected_color_key

        output_dir = self.output_dir.get().strip()
        output_path = Path(output_dir) if output_dir else None
        overwrite = self.overwrite_existing.get()
        create_layout = self.create_print_layout.get()

        self.start_button.configure(state="disabled")
        self.progress.configure(value=0, maximum=len(self.photo_files))
        self.status_text.set("处理中...")
        self._append_log(f"开始制作：{self.size_label.get()} | {COLOR_LABELS[bg_key]}底")
        if create_layout:
            self._append_log("排版打印图：已启用")

        files = list(self.photo_files)
        self.worker = threading.Thread(
            target=self._worker_process,
            args=(files, size_key, bg_key, output_path, overwrite, create_layout),
            daemon=True,
        )
        self.worker.start()

    def _worker_process(
        self,
        files: list[Path],
        size_key: str,
        bg_key: str,
        output_dir: Path | None,
        overwrite: bool,
        create_layout: bool,
    ) -> None:
        success_count = 0
        failed_count = 0

        for index, photo_path in enumerate(files, start=1):
            self.event_queue.put(("log", f"[{index}/{len(files)}] 处理：{photo_path.name}"))

            options = ProcessOptions(
                size_key=size_key,
                bg_color_key=bg_key,
                output_dir=output_dir,
                overwrite=overwrite,
                create_print_layout=create_layout,
            )
            result = process_photo(photo_path, options)

            if result.success:
                success_count += 1
                msg = f"成功 → {result.photo_output}"
                if result.print_output:
                    msg += f"  (排版图: {result.print_output.name})"
                self.event_queue.put(("log", msg))
            else:
                failed_count += 1
                self.event_queue.put(("log", f"失败：{photo_path.name}：{result.error}"))

            self.event_queue.put(("progress", index))

        self.event_queue.put(("done", (success_count, failed_count)))

    def _poll_worker_events(self) -> None:
        try:
            while True:
                event, payload = self.event_queue.get_nowait()
                if event == "log":
                    self._append_log(str(payload))
                elif event == "progress":
                    self.progress.configure(value=int(payload))
                elif event == "done":
                    success_count, failed_count = payload
                    self.start_button.configure(state="normal")
                    self.status_text.set(f"完成。成功：{success_count}，失败：{failed_count}")
                    self._append_log(f"处理完成。成功：{success_count}，失败：{failed_count}")
                    if failed_count:
                        messagebox.showwarning(
                            "处理完成但有错误",
                            f"成功：{success_count}\n失败：{failed_count}",
                        )
                    else:
                        messagebox.showinfo("处理完成", f"已完成 {success_count} 张照片的证件照制作。")
        except queue.Empty:
            pass

        self.after(100, self._poll_worker_events)

    def _add_paths(self, paths: Iterable[Path]) -> None:
        exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
        existing = {path.resolve() for path in self.photo_files if path.exists()}
        added = 0

        for raw_path in paths:
            path = Path(raw_path).expanduser()
            if path.suffix.lower() not in exts or not path.exists():
                continue
            resolved = path.resolve()
            if resolved in existing:
                continue
            self.photo_files.append(resolved)
            existing.add(resolved)
            added += 1

        self._refresh_file_list()
        if added:
            self.status_text.set(f"已添加 {added} 张照片。")

    def _refresh_file_list(self) -> None:
        self.file_list.delete(0, END)
        for path in self.photo_files:
            self.file_list.insert(END, str(path))
        count = len(self.photo_files)
        self.file_count_text.set(f"{count} 张照片")

    def _append_log(self, message: str) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.configure(state="normal")
        self.log_text.insert(END, f"[{timestamp}] {message}\n")
        self.log_text.see(END)
        self.log_text.configure(state="disabled")


def enable_windows_dpi_awareness() -> None:
    if os.name != "nt":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def main() -> None:
    enable_windows_dpi_awareness()
    app = IDPhotoApp()
    app.mainloop()


if __name__ == "__main__":
    main()
