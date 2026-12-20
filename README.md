# AutoToolbox · Windows 文件工具箱

**简体中文** · [English](README.en.md)

把混在一起的课件、照片和实验记录按类型整理，给副本批量编号，或找出内容相同的文件。处理过程在本地完成，原件保留。

**[下载 Windows x64 版](https://github.com/Formxlity/AutoToolbox/releases/download/v1.0.0/AutoToolbox.exe)** · [下载 16 秒演示视频](https://github.com/Formxlity/AutoToolbox/releases/download/v1.0.0/AutoToolbox-demo.mp4) · [版本说明与 SHA-256](https://github.com/Formxlity/AutoToolbox/releases/tag/v1.0.0)

Windows 版可直接运行，无需安装 Python。当前版本未签名，也可以[从源码运行](#从源码运行)。

![文件分类预览，左列为 7 个示例文件，右列为分类后的副本位置](docs/sort.png)

## 先用示例试一次

1. 点击 **试用示例**。程序会在系统临时目录新建一个文件夹，写入 7 个模拟巡检文件。
2. 在 **文件分类** 中查看文档、表格、图片、配置与日志的去向。双击一行可查看完整路径。
3. 切到 **批量改名**，输入前缀 `电工实验`。预览会随输入更新。
4. 切到 **重复检查**。第 1 和第 5 份笔记文件名不同，内容相同，应该出现在同一组。

| 原文件 | 文件分类预览 | 批量改名预览 |
| --- | --- | --- |
| `01_巡检笔记.txt` | `文档/01_巡检笔记.txt` | `电工实验_001.txt` |
| `02_电机读数.csv` | `表格/02_电机读数.csv` | `电工实验_002.csv` |
| `03_温度曲线.svg` | `图片/03_温度曲线.svg` | `电工实验_003.svg` |

<details>
<summary>查看批量改名和重复检查的运行截图</summary>

![批量改名预览，前缀为电工实验](docs/rename.png)

![重复检查显示一组相同内容的笔记](docs/duplicates.png)

</details>

## 整理自己的文件

- 点击 **选择文件夹**。只扫描当前层，子目录、隐藏项、系统文件和符号链接会跳过。分类依据是文件扩展名。
- 分类和改名是两种独立操作。点击 **生成副本** 并确认，程序会在所选目录中新建带时间和随机后缀的文件夹。每次运行使用独立目录，完成后可点 **打开结果**。
- 批量改名按照原文件名的文本顺序编号，保留最后一个扩展名。前缀最多 48 个字符。
- 重复检查先按大小筛选，再分块计算 SHA-256。只展示结果，不删除文件。文件夹内容变动后，请点 **重新扫描**。

生成副本需要额外磁盘空间。程序复制文件内容和修改时间，不保留完整权限、扩展属性或所有元数据。若中途失败，输出目录可能留有部分副本。工具无需联网，建议先在小文件夹上试用。

## 从源码运行

使用带 Tkinter 的 Python 3.10 或更高版本，在项目目录执行下面的命令。程序只用 Python 标准库。

```bash
python app.py
```

先读 [toolbox.py](toolbox.py) 的 `scan()` 和 `plan()`。它们负责收集文件和计算副本路径。只有点击确认后，界面才会调用 `copy_plan()`。窗口和后台任务在 [app.py](app.py) 中。

可以给 `TYPES` 增加一类 CAD 图纸，放入 `dwg dxf`，再参考 [test_toolbox.py](test_toolbox.py) 写一个测试。

运行自动化测试

```bash
python -m unittest -v
```

## Windows 打包

需要独立运行的 EXE 时，在 Windows 的 Python 环境中执行以下命令。生成的文件位于 `dist/AutoToolbox.exe`。

```powershell
python -m pip install pyinstaller
python -m PyInstaller --onefile --windowed --name AutoToolbox app.py
```
