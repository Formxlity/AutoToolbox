# AutoToolbox · File organizer for Windows

[简体中文](README.md) · **English**

Sort a folder by file type, batch rename copies, or find files with identical contents. Preview each destination before copying. Your files stay on your computer and the originals keep their names and locations.

**[Download for Windows x64](https://github.com/Formxlity/AutoToolbox/releases/download/v1.0.0/AutoToolbox.exe)** · [Download the 16-second demo](https://github.com/Formxlity/AutoToolbox/releases/download/v1.0.0/AutoToolbox-demo.mp4) · [Release notes and SHA-256](https://github.com/Formxlity/AutoToolbox/releases/tag/v1.0.0)

The standalone executable is unsigned and runs without Python. The interface is in Simplified Chinese. You can also [run the source](#run-the-source).

![The sort preview shows seven sample files on the left and their destinations on the right](docs/sort.png)

## Try the sample folder

Click **试用示例** to generate seven sample files in a temporary folder. Double-click a row to inspect the full path.

| Button | What to try |
| --- | --- |
| 文件分类 · Sort | Check the proposed folders for the notes, spreadsheet, image and logs. |
| 批量改名 · Rename | Enter `Lab` to preview names such as `Lab_001.txt` and `Lab_002.csv`. The last extension is preserved. |
| 重复检查 · Find duplicates | The first and fifth notes have different names but identical contents. They appear together. |
| 生成副本 · Create copies | Confirm a sort or rename operation. Click **打开结果** to open the new folder. |

<details>
<summary>See the rename and duplicate previews</summary>

![Batch rename with an editable prefix](docs/rename.png)

![Two matching notes in a single duplicate group](docs/duplicates.png)

</details>

## Use your own folder

Click **选择文件夹** to choose a folder. Only regular files at the top level are scanned. Hidden files, system files, links and subfolders are skipped. Use **重新扫描** after changing a file.

- Sorting uses the extension. Renaming assigns numbers in filename order. Each operation creates its own output folder inside the selected folder.
- Duplicate detection compares sizes first and then reads matching candidates in chunks to compute SHA-256. It never deletes files.
- Copies need additional storage. The tool preserves contents and modification times, but some metadata and permissions may differ. An interrupted operation can leave partial copies.

## Run the source

Use Python 3.10 or later with Tkinter. From the project folder, run the app or its standard-library tests.

```bash
python app.py
python -m unittest -v
```

See [toolbox.py](toolbox.py) for scanning and copy plans, [app.py](app.py) for the desktop interface, and [test_toolbox.py](test_toolbox.py) for test cases.

## Build on Windows

```powershell
python -m pip install pyinstaller
python -m PyInstaller --onefile --windowed --name AutoToolbox app.py
```

The executable is written to `dist/AutoToolbox.exe`.
