"""AutoToolbox · Windows 本地文件工具箱。运行 python app.py 启动。"""

import os
import queue
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from toolbox import copy_plan, duplicates, plan, scan


NAVY, INK, FAINT = "#10263d", "#19344b", "#567086"
BG, WHITE, TEAL = "#edf3f7", "#ffffff", "#006d66"
FONT = "Microsoft YaHei UI"
MODES = {
    "sort": ("文件分类", "按扩展名将副本放入不同的文件夹。"),
    "rename": ("批量改名", "按原文件名排序，保留原扩展名。"),
    "check": ("重复检查", "按文件大小与 SHA-256 分组，只显示重复项。"),
}


def size_label(size):
    n = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:g} B" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


def demo_folder():
    folder = Path(tempfile.mkdtemp(prefix="AutoToolbox_Demo_"))
    data = {
        "01_巡检笔记.txt": "模拟电机 A01 已完成巡检。",
        "02_电机读数.csv": "id,temp\nA01,65\nA02,72\n",
        "03_温度曲线.svg": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 60"><path d="M0 50L30 18L60 30L90 12L120 44" fill="none" stroke="#008b80" stroke-width="4"/></svg>',
        "04_运行日志.log": "09:15 A01 OK",
        "05_巡检笔记（副本）.txt": "模拟电机 A01 已完成巡检。",
        "06_实验说明.md": "# 温度模拟实验\n",
        "07_模拟参数.ini": "[demo]\ninterval=2",
    }
    for name, value in data.items():
        (folder / name).write_text(value, encoding="utf-8")
    return folder


def label(parent, text, size=14, color=INK, bold=False, **opts):
    return tk.Label(parent, text=text, bg=parent["bg"], fg=color,
                    font=(FONT, -size, "bold" if bold else "normal"), **opts)


def button(parent, text, command, bg=TEAL, fg=WHITE):
    return tk.Button(parent, text=text, command=command, font=(FONT, -14, "bold"),
                     bg=bg, fg=fg, activebackground="#c4eae5", activeforeground=INK,
                     relief="flat", borderwidth=0, cursor="hand2", padx=18, pady=9,
                     disabledforeground="#859ba8")


class App:
    def __init__(self, root):
        self.root = root
        root.title("AutoToolbox   ·   文件工具箱")
        root.configure(bg=BG)
        root.geometry("940x660")
        root.minsize(790, 570)
        self.mode = "sort"
        self.files, self.items, self.groups = [], [], None
        self.folder = self.demo = self.output = None
        self.busy = False
        root.protocol("WM_DELETE_WINDOW", self.close)

        header = tk.Frame(root, bg=NAVY, padx=26, pady=17)
        header.pack(fill="x")
        logo = tk.Canvas(header, width=44, height=40, bg=NAVY, highlightthickness=0)
        logo.pack(side="left", padx=(0, 10))
        for y, color in [(20, "#358da5"), (13, "#45b9bc"), (6, "#69ebd2")]:
            logo.create_polygon(2, y+8, 21, y, 40, y+8, 21, y+16,
                                fill=color, outline=NAVY, width=2)
        label(header, "AutoToolbox", 24, WHITE, True).pack(side="left")
        label(header, "文件工具箱", 15, "#adc7dd").pack(side="left", padx=14)
        label(header, "●  本地处理    /    保留原件", 13, "#77e4ce").pack(side="right")

        body = tk.Frame(root, bg=BG)
        body.pack(fill="both", expand=True, padx=26, pady=20)
        selection = tk.Frame(body, bg=WHITE, padx=16, pady=12)
        selection.pack(fill="x")
        self.pick = button(selection, "选择文件夹", self.choose)
        self.pick.pack(side="right")
        self.sample = button(selection, "试用示例", self.load_demo, "#e7f3f3", TEAL)
        self.sample.pack(side="right", padx=10)
        label(selection, "来源", 14, FAINT).pack(side="left", padx=(0, 12))
        self.source = label(selection, "请选择文件夹，或先试用 7 个示例文件", 14, INK, True, anchor="w")
        self.source.pack(side="left", fill="x", expand=True)

        tools = tk.Frame(body, bg=BG)
        tools.pack(fill="x", pady=(18, 0))
        self.tabs = {}
        for code, (title, _) in MODES.items():
            tab = button(tools, title, lambda key=code: self.select(key), WHITE, INK)
            tab.pack(side="left", padx=(0, 6))
            self.tabs[code] = tab
        self.refresh = button(tools, "重新扫描", self.reload, BG, TEAL)
        self.refresh.pack(side="right")

        panel = tk.Frame(body, bg=WHITE, padx=16)
        panel.pack(fill="both", expand=True)
        row = tk.Frame(panel, bg=WHITE, height=54)
        row.pack(fill="x")
        row.pack_propagate(False)
        self.hint = label(row, "", 14, FAINT)
        self.hint.pack(side="left")
        self.settings = tk.Frame(row, bg=WHITE)
        label(self.settings, "名称前缀", 14).pack(side="left", padx=10)
        self.prefix = tk.StringVar(value="实验记录")
        self.entry = tk.Entry(self.settings, textvariable=self.prefix, width=18,
                              font=(FONT, -15), bg=BG, fg=INK, relief="flat")
        self.entry.pack(side="left", ipady=5)
        self.prefix.trace_add("write", lambda *_: self.render() if self.mode == "rename" else None)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("Treeview", rowheight=34, borderwidth=0, background=WHITE,
                        fieldbackground=WHITE, foreground=INK, font=(FONT, -14))
        style.map("Treeview", background=[("selected", "#c6ede5")], foreground=[("selected", INK)])
        style.configure("Treeview.Heading", background="#eaf1f6", foreground=FAINT,
                        relief="flat", borderwidth=0, padding=7, font=(FONT, -13, "bold"))
        grid = tk.Frame(panel, bg=WHITE)
        grid.pack(fill="both", expand=True, pady=(0, 12))
        self.table = ttk.Treeview(grid, columns=("file", "size", "result"), show="headings", height=6)
        for col, title, width in [("file", "原文件名", 290), ("size", "大小", 100),
                                  ("result", "副本位置", 320)]:
            self.table.heading(col, text=title, anchor="w")
            self.table.column(col, width=width, anchor="w", stretch=col != "size")
        self.table.tag_configure("alt", background="#f5f9fb")
        bar = ttk.Scrollbar(grid, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.table.pack(fill="both", expand=True, side="left")
        self.table.bind("<Double-1>", self.show_details)
        self.table.bind("<Return>", self.show_details)
        self.empty = label(grid, "选择文件夹后，这里会显示预览", 16, FAINT)

        bottom = tk.Frame(body, bg=BG)
        bottom.pack(fill="x", pady=(16, 0))
        self.action = button(bottom, "生成副本", self.confirm)
        self.action.pack(side="right")
        self.open_btn = button(bottom, "打开结果", self.open_result, WHITE, TEAL)
        self.status = label(bottom, "", 14, INK, True, anchor="w")
        self.status.pack(side="left", fill="x", expand=True)
        self.controls = [self.pick, self.sample, self.refresh, self.entry, *self.tabs.values()]
        self.select("sort")

    def choose(self):
        path = filedialog.askdirectory(title="选择需要整理的文件夹", mustexist=True)
        if path:
            self.load(Path(path).resolve())

    def load_demo(self):
        try:
            if not self.demo or not self.demo.exists():
                self.demo = demo_folder()
            self.load(self.demo)
        except OSError as err:
            messagebox.showerror("无法创建示例", str(err))

    def reload(self):
        if self.folder:
            self.load(self.folder)

    def show_details(self, event):
        row = self.table.identify_row(event.y) if event.keysym != "Return" else self.table.focus()
        if row:
            name, size, target = self.table.item(row, "values")
            messagebox.showinfo("文件详情", f"{self.folder / name}\n\n{size}\n{target}")

    def load(self, folder):
        self.folder = folder
        display = str(folder)
        if len(display) > 42:
            display = "…" + display[-41:]
        self.source.config(text="示例文件夹  /  模拟巡检资料" if folder == self.demo else display)
        self.groups, self.files = None, []
        self.output = None
        self.open_btn.pack_forget()
        self.run("正在读取当前文件夹…", lambda: scan(folder), self.loaded)

    def loaded(self, files):
        self.files = files
        self.select(self.mode)

    def select(self, mode):
        self.mode = mode
        for key, tab in self.tabs.items():
            tab.config(bg=NAVY if key == mode else WHITE, fg=WHITE if key == mode else INK)
        self.hint.config(text=MODES[mode][1])
        self.settings.pack_forget()
        if mode == "rename":
            self.settings.pack(side="right")
        self.table.heading("result", text={"sort":"副本位置", "rename":"副本名称", "check":"重复分组"}[mode])
        self.render()
        if mode == "check" and self.files and self.groups is None:
            self.run("正在比对文件内容…", lambda: duplicates(self.files), self.checked)

    def checked(self, groups):
        self.groups = groups
        self.render()

    def render(self):
        self.table.delete(*self.table.get_children())
        self.empty.place_forget()
        self.items = []
        rows = []
        empty = "当前层没有可处理的文件" if self.folder else "点击「试用示例」体验文件整理"
        info = "只读取当前层，跳过隐藏项和链接"
        self.refresh.config(state="normal" if self.folder else "disabled")
        if self.mode == "check":
            self.action.pack_forget()
            if self.groups is not None:
                for n, group in enumerate(self.groups, 1):
                    rows.extend((s, f"第 {n} 组   ·   {len(group)} 份") for s in group)
                empty = "没有检测到重复文件"
                info = f"检查 {len(self.files)} 个文件    /    重复 {len(self.groups)} 组，共 {len(rows)} 份"
        else:
            self.action.pack(side="right")
            if self.files:
                try:
                    self.items = plan(self.files, self.mode, self.prefix.get())
                    rows = [(item.source, str(item.target)) for item in self.items]
                    total = size_label(sum(s.size for s in self.files))
                    info = f"{len(rows)} 个文件    /    {total}    /    原文件保留"
                except ValueError as err:
                    empty = str(err)
        for i, (source, text) in enumerate(rows):
            self.table.insert("", "end", values=(source.path.name, size_label(source.size), text),
                              tags=("alt",) if i % 2 else ())
        if not rows:
            self.empty.config(text=empty)
            self.empty.place(relx=0.5, rely=0.56, anchor="center")
        self.status.config(text=info)
        self.action.config(state="normal" if self.items else "disabled")

    def run(self, text, task, done):
        self.busy = True
        for control in self.controls + [self.action]:
            control.config(state="disabled")
        self.status.config(text=text)
        results = queue.Queue()

        def worker():
            try:
                results.put(task())
            except Exception as err:
                results.put(err)

        def poll():
            if results.empty():
                self.root.after(60, poll)
                return
            result = results.get()
            self.busy = False
            for control in self.controls:
                control.config(state="normal")
            if isinstance(result, Exception):
                self.render()
                self.action.config(state="disabled")
                self.status.config(text="操作未完成，请重新扫描。")
                messagebox.showerror("操作未完成", f"{result}\n\n原文件未修改。复制中断时可能留有部分副本。")
            else:
                done(result)

        threading.Thread(target=worker, daemon=True).start()
        self.root.after(60, poll)

    def confirm(self):
        if not self.items or self.busy:
            return
        prompt = (f"在以下目录新建文件夹，按预览复制 {len(self.items)} 个文件？"
                  f"\n\n{self.folder}\n\n不会改名、移动或删除原文件。")
        if messagebox.askyesno("确认生成副本", prompt):
            self.run("正在复制文件…", lambda: copy_plan(self.folder, self.items), self.completed)

    def completed(self, output):
        self.output = output
        self.action.config(state="normal")
        self.open_btn.pack(side="right", padx=8)
        self.status.config(text=f"已生成 {len(self.items)} 个副本    /    {output.name}")

    def open_result(self):
        try:
            if sys.platform == "win32":
                os.startfile(self.output)
            else:
                subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(self.output)])
        except OSError as err:
            messagebox.showerror("无法打开文件夹", str(err))

    def close(self):
        if self.busy:
            messagebox.showinfo("正在处理", "请等待操作结束再关闭窗口。")
        else:
            self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
