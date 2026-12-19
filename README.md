# Learning Studio

English | [简体中文](README.zh-CN.md)

Learning Studio is a local interactive learning workspace for Windows. You can read Markdown lessons alongside interactive experiments, highlight a sentence to ask questions or take notes, and jump back from the right-hand discussion panel to the exact source passage. Lesson content and Q&A records are stored in the same Markdown file so an entire course folder can be moved offline.

## Quick Start

Install Python 3.13, Git, and Chrome, then run the following commands in PowerShell:

```powershell
git clone https://github.com/YNYang2004/Learning-Studio.git
cd Learning-Studio
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -X utf8 studio.py
```

The browser opens automatically at `http://127.0.0.1:19510`. Keep the terminal window open and press `Ctrl+C` to stop the server. Frontend assets are bundled in the repository, so npm is not required. If you launch by double-clicking `Start.cmd`, it invokes `C:\Python313\python.exe` by default; make sure dependencies are installed in that interpreter as well.

## Try the Learning Workflow with the Demo

1. On first launch, `examples/demo` is copied into the private directory `courses/demo`. If that folder already exists, it is skipped without overwriting any files.
2. Open `01-inductor-current.md`, adjust the experiment parameters, and observe the current curve. Select any passage in the text to write a question or note.
3. Click a dashed underline in the lesson text to locate the linked discussion, or click "Back to text" in the right panel. Deleting and undoing annotations preserves the scroll position in both panes.
4. To have an Agent answer questions in batch, open "Agent Collaboration", choose the items to share, and copy the generated task. You can also give an Agent the repository path, ask it to read `AGENTS.md` first, and specify your learning goal and save directory.

Reading, note-taking, and PDF export require no language model. Instant answers require a local OpenAI-compatible server running separately. Only open trusted courseware, and avoid concurrent edits to the same lesson file.

## Project Structure and Privacy

| Path | Purpose |
| --- | --- |
| `studio.py`, `static/` | Local server, CLI, and browser reader |
| `examples/demo/` | Public lesson template, static figure, and interactive experiment |
| `courses/` | Local private learning workspace, ignored by Git by default |
| `teaching/`, `tools/` | Agent teaching guidelines and figure utilities |
| `collaboration.py` | Agent collaboration task handling |
| `pdf_export.py`, `mobile.py` | PDF export and tablet annotation round-trip |
| [Design](Design/) | Requirements, progress status, and [known limitations](Design/ISSUES.md) |

**Before sharing any course folder, check personal records appended at the end of lessons, images, `.learning-history/`, `.learning-tasks/`, and `exports/`.** Keep personal materials inside `courses/` or outside the repository. External course folders can be opened via "Open Learning Folder". The public template directory is for development only. Save drafts before editing lesson text, and reload the page after external edits.

To list unanswered questions in an external course folder from the repository root, run:

```powershell
.\.venv\Scripts\python.exe -X utf8 studio.py --folder "D:\MyCourse" inbox
```

Records in the thought panel can be deleted with confirmation, including linked child records, with immediate undo for the last deletion while keeping backups and attachments intact. PDF export downloads the current lesson directly using local Chrome/Edge and Playwright without a print dialog, preserving expanded sections, saved records, and color static figures. Restart `Start.cmd` after updates.

On startup, the reader automatically restores the last opened folder and lesson, remembering scroll positions per file. An explicit `--folder` argument takes precedence. Reading state is stored in `%LOCALAPPDATA%/Learning Studio/reading.json`; if a folder is moved, select it again.

## Tablet Annotation Round-Trip

Export a lesson to PDF and annotate the downloaded file on a tablet. On the computer, `exports/<id>` next to the lesson stores `original.pdf`, `lesson.snapshot`, and `manifest.json` containing page numbers and text bounding boxes. When you bring the annotated PDF back, click "Import Annotations" in the same lesson. If the footer ID is missing, enter the 16-character ID following `LS-`. Each returned file is archived by SHA256 with `returned.pdf`, `review.json`, and page previews using PDF point coordinates. Keep `exports/` to allow matching, and check for private content before sharing. Importing only archives annotations and does not auto-write answers; point your Agent to the archived directory and specify what to process.

"Version History" in the thought panel previews and restores the entire Markdown file including Q&A records. When prompted after an external edit, reload the lesson after saving any local draft.

## Ports and Collaboration

`Start.cmd` listens on port `19510` by default. If the port is occupied, double-click `ChangePort.bat`, enter a free port, and restart. Model settings configure the local OpenAI-compatible v1 endpoint separately, defaulting to port `19500`. Both port configurations and resume state are stored in `%LOCALAPPDATA%/Learning Studio`.

Collaboration flow: open Agent Collaboration, select lesson materials and actions, create and copy the task, then paste it to your Agent. Tasks are saved under `.learning-tasks/` next to the lesson with instructions and positions; check for private content before sharing. Task status updates after the Agent runs `done` and can be checked by reopening the center. Nothing is sent automatically. `test_ports.py` runs with temporary directories and a mock model server.

## Pre-Commit Privacy Hook

After every fresh clone, run `git config --local core.hooksPath .githooks` at the repository root to enable the hook. Python 3 must be available at commit time. The hook inspects staged changes and blocks private directories, learning record markers, common export artifacts, and screenshots. Review staged files with `git diff --cached`. Hooks can be bypassed and cannot detect arbitrary personal information; back up your private learning workspace separately.

## Development and Testing

After installing dependencies and Chrome, run the test scripts from the repository root. The smoke test uses a temporary copy of the demo course and an ephemeral port.

```powershell
.\.venv\Scripts\python.exe -X utf8 smoke.py
.\.venv\Scripts\python.exe -X utf8 test_ports.py
```

## License

Original project code is licensed under [Apache License 2.0](LICENSE). Bundled third-party libraries [KaTeX](licenses/katex.txt), [Marked](licenses/marked.md), [Mermaid](licenses/mermaid.txt), and [DOMPurify](licenses/dompurify.txt) retain their respective licenses and copyright notices; DOMPurify is also available under Apache 2.0.

## 课程首页

普通启动先显示课程首页。点击“继续学习”恢复上次课文和阅读位置。使用 `--folder` 指定目录启动时直接阅读。阅读过程中可点顶部“首页”切换课程，点“返回阅读”回到当前页面。

- 课程按文件夹区分。通过“打开学习文件夹”选择具体课题目录，同一目录重复打开会排到最近列表首位。
- 最近打开最多显示 5 个未固定目录，固定课程单独保存，不占这 5 个位置。取消固定会将目录放回最近列表首位。
- “移除”仅移除快捷入口，保留课文、批注和续读位置。目录移动后请重新选择。固定和最近列表保存在本机的 reading.json。旧版未保存打开时间，首次升级按上次目录和已有记录顺序初始化。

## 阅读与复习

在目录打开“学习中心 · 搜索”，查找当前学习文件夹的正文、提问、回答和笔记。已回答的问题仍处于待确认状态，你可以标为已理解，之后也可以重新学习。

- 目录中的“阅读设置”可调整字号、行距、正文宽度和深浅配色。桌面上拖动目录或思考栏内侧的竖线调宽，双击恢复默认。也可聚焦竖线后按左右方向键。
- 点击“专注”隐藏侧栏与多余工具，按 Esc 退出。窄屏通过“更多”展开工具。
- 点击正文中的普通图片可固定对照，滚轮缩放，拖动查看细节，双击切换全屏。点击“换边”避免遮挡正文。Esc 优先关闭图片。
- 从目录、搜索或批注跳转后，用“返回上处”或 Alt + 左方向键返回。当前标签页保留最近 40 次跳转，刷新后清空。
- 停止输入两秒后自动保存思考草稿，换课和离开页面时也会尝试保存。刷新前请等待截图上传完成。正文编辑仍需手动保存。

思考草稿（含引用和已上传截图的链接）、理解状态和阅读设置保存在本机浏览器的站点存储。清除数据、更换浏览器或端口后可能无法恢复。共用电脑请使用独立的浏览器配置。只有选择“立即回答”并确认后，才会将本次粘贴的截图随问题发给本机模型，最多四张，每张不超过 8 MiB。模型需要支持图片输入。

## 教材审核

参见[审核流程](teaching/review.md)。运行 `python -X utf8 test_figures.py` 验证电路绘图检查和整课图片复核。
