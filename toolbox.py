"""文件操作核心。预览只读，整理只在新建目录里写入副本。"""

import hashlib
import os
import re
import shutil
import stat
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from tempfile import mkdtemp


TYPES = {
    "文档": "pdf doc docx txt md rtf ppt pptx odt wps",
    "表格": "csv tsv xls xlsx et ods",
    "图片": "jpg jpeg png gif bmp webp svg heic tiff",
    "音视频": "mp4 mkv mov avi webm flac mp3 wav aac m4a",
    "压缩包": "zip rar 7z tar gz bz2 xz",
    "代码": "py java c h cpp js ts html css sql ipynb",
    "配置与日志": "ini toml yaml yml json log xml",
}
CATEGORIES = {ext: group for group, exts in TYPES.items() for ext in exts.split()}


@dataclass(frozen=True)
class Source:
    path: Path
    size: int
    modified: int
    identity: tuple


@dataclass(frozen=True)
class Item:
    source: Source
    target: Path


def snapshot(path):
    info = path.lstat()
    attributes = getattr(info, "st_file_attributes", 0)
    if not stat.S_ISREG(info.st_mode) or attributes & (
        stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_SYSTEM | stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        return None
    return Source(path, info.st_size, info.st_mtime_ns, (info.st_dev, info.st_ino))


def scan(folder):
    """仅读取当前层，跳过隐藏项、子目录和链接。"""
    result = []
    for path in sorted(Path(folder).iterdir(), key=lambda p: (p.name.casefold(), p.name)):
        if path.name.startswith((".", "~$")):
            continue
        source = snapshot(path)
        if source:
            result.append(source)
    return result


def plan(files, mode, prefix=""):
    prefix = prefix.strip()
    if mode not in ("sort", "rename"):
        raise ValueError("请选择分类或改名")
    if mode == "rename" and not re.fullmatch(r"[\w \-（）()]{1,48}", prefix):
        raise ValueError("前缀限 1 到 48 个字，可用中英文、数字、空格、括号、短横线和下划线。")
    items = []
    for i, source in enumerate(files, 1):
        path = source.path
        if mode == "sort":
            category = CATEGORIES.get(path.suffix[1:].lower(), "其他")
            target = Path(category) / path.name
        else:
            target = Path(f"{prefix}_{i:03d}{path.suffix}")
        items.append(Item(source, target))
    return items


def verify(source):
    if snapshot(source.path) != source:
        raise ValueError(f"{source.path.name} 已更改，请重新预览。")


def duplicates(files):
    """先比较大小，再分块读取同样大小的文件。"""
    sizes = defaultdict(list)
    for source in files:
        sizes[source.size].append(source)
    groups = []
    for same_size in sizes.values():
        if len(same_size) < 2:
            continue
        matches = defaultdict(list)
        for source in same_size:
            verify(source)
            digest = hashlib.sha256()
            with source.path.open("rb") as stream:
                while block := stream.read(1024 * 1024):
                    digest.update(block)
            verify(source)
            matches[digest.digest()].append(source)
        groups.extend(group for group in matches.values() if len(group) > 1)
    return groups


def copy_plan(folder, items):
    if not items:
        raise ValueError("没有需要复制的文件。")
    folder = Path(folder)
    for item in items:
        if (item.source.path.parent != folder or item.target.anchor
                or ".." in item.target.parts or len(item.target.parts) not in (1, 2)):
            raise ValueError("路径无效，请重新预览。")
        verify(item.source)
    if sum(i.source.size for i in items) > shutil.disk_usage(folder).free:
        raise OSError("剩余空间不足，请换一个文件夹。")
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = Path(mkdtemp(prefix=f"AutoToolbox_{stamp}_", dir=folder))
    for item in items:
        source = item.source
        verify(source)
        dest = out / item.target
        dest.parent.mkdir(exist_ok=True)
        if dest.parent.resolve() != dest.parent.absolute():
            raise ValueError("输出目录包含链接，已停止。")
        with source.path.open("rb") as src, dest.open("xb") as dst:
            shutil.copyfileobj(src, dst, length=1024 * 1024)
        verify(source)
        os.utime(dest, ns=(source.modified, source.modified))
    return out
