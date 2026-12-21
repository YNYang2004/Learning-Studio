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

The browser opens automatically at `http://127.0.0.1:19510`. Keep the terminal window open and press `Ctrl+C` to stop the server. Frontend assets are bundled in the repository, so npm is not required. If you launch by double-clicking `Start.cmd`, it prefers `.venv\Scripts\python.exe` in the repository root and falls back to `C:\Python313\python.exe`, `py -3.13`, or `python` on `PATH`.

## Start your first course

This walkthrough uses **Analog Electronic Circuits** as a complete example, starting with ideal operational amplifiers and the inverting amplifier. It covers creating a course folder, generating an illustrated lesson, reading across depth levels with pinned schematics, highlighting text to ask questions, recording exercise answers, getting feedback through Agent Collaboration, and advancing to lesson two. Substitute your own subject, background, and goal to start any course without running the demo first.

### 1. Create a course folder

Each course lives in its own folder, either outside the repository or inside the private `courses/` directory, never inside the repository root or program folders. Leave the server running, open a second PowerShell window at the repository root, and run the following commands. The final two lines print the **project folder** and the **course folder** in order for the next step.

```powershell
$course = Join-Path $HOME 'Learning\AnalogCircuits'
New-Item -ItemType Directory -Force -Path $course | Out-Null
(Get-Location).Path
$course
```

**Create or save at least one Markdown lesson before opening the folder in the reader.** The folder picker requires at least one `.md` file in the directory. If you already have lessons, skip to step 3.

### 2. Generate lesson one: op-amp inverting amplifier

**With a file-editing Agent** such as Codex, DSH, or Claude Code, open the repository root as your workspace. Paste the following request into the Agent chat and replace both placeholders with the paths printed in step 1. Launching the reader itself does not generate lessons.

```text
Project folder: <first path from step 1>
My chosen course folder: <second path from step 1>
Read AGENTS.md in the project folder first. Save all course material in my chosen course folder and do not write into other project directories.
Teach me Analog Electronic Circuits in English. I know Ohm's law and Kirchhoff's laws from introductory physics, but I have not studied operational amplifiers or transistor amplifiers systematically.
My goal is to read and design common op-amp signal-conditioning circuits, including spotting supply-rail clipping and input-impedance mismatch.
First create 00-course-map.md with a staged roadmap, then write only lesson one as 01-inverting-amplifier.md covering virtual short, virtual open, and the inverting amplifier.
Build intuition first using R1 = 10 kΩ, R2 = 100 kΩ, Vin = 0.2 V, and ±12 V rails; then use :::2 Standard derivation for the nodal current derivation and :::3 Deep dive for finite open-loop gain error and input resistance.
Use tools/dual.py from the project folder to generate the inverting-amplifier schematic and an exercise circuit figure, embed them with relative links, and inspect the rendered PNGs according to teaching/review.md before finishing.
End with one numerical exercise that includes a supply-rail clipping check, wait for my answer, and tell me the saved file paths.
```

After generation, verify that your course folder contains a structure like the following:

```text
AnalogCircuits/
├── 00-course-map.md
├── 01-inverting-amplifier.md
└── images/
    └── ...png
```

**With a chat-only AI or your own notes**, ask for the lesson in plain Markdown with equations and a small component-parameter table in place of figures. Save the file in the course folder as `01-inverting-amplifier.md` with UTF-8 encoding. In Notepad, set **Save as type** to **All files** so Windows does not append `.txt`.

### 3. Open the lesson, switch depth, and inspect the schematic

The reader interface currently uses Chinese labels. Return to `http://127.0.0.1:19510`, click **＋ 打开文件夹** (open folder) on Home, and choose `AnalogCircuits`. In the left sidebar (`课程目录`), open `01-inverting-amplifier`. While reading, **打开文件夹** next to **首页** (Home) switches courses and **在资源管理器中打开** opens the current folder in Windows File Explorer. To keep the course pinned on Home, open **首页** and click **固定** next to it.

- **Switch reading depth**: Base paragraphs are always visible, while `:::2` and `:::3` blocks respond to the top depth menu (`速成` Quick / `标准` Standard / `深入` Deep) or **全部展开** (Expand all). Switching depth is purely local, calls no model, and does not alter the Markdown file.
- **Pin and zoom schematics**: While following the inverting-node KCL derivation, click the inverting-amplifier schematic in the lesson to open the floating **对照图** window. Scroll to zoom, drag to trace pins and the feedback path, click **换边** to move the window to the other side so it does not cover equations, and press `Esc` to close it.

### 4. Highlight to ask questions and record your exercise answer

- **Ask on a passage**: Highlight the sentence explaining virtual short or why the inverting input stays near `0 V`, then click **提问 / 批注** in the popup. The right-hand **我的思考** composer automatically attaches the selected text as a quote. Enter a concrete question such as "If the inverting input is near 0 V, why can I not wire it directly to ground, and what happens to Vout if I do?" and click **保存提问**. A dashed underline appears under the passage; clicking it locates your question in the right panel, and clicking **回到原文** jumps back and highlights the source text. If you have configured a local OpenAI-compatible model, you can also use **快速解释** for a temporary explanation or **立即回答** to save an immediate reply.
- **Record your exercise solution**: For the end-of-lesson problem—for example, given `R1 = 10 kΩ`, `R2 = 47 kΩ`, and `±12 V` rails, finding `Vout` at `Vin = 0.5 V` and `Vin = 3.0 V` and checking whether clipping occurs—you can record your work in three ways: click **＋ 新建思考** in the right panel and save your calculation with **记笔记**; hover over the exercise paragraph, click **编辑**, type your answer, and click **保存**; or click **导出 PDF** to write by hand on a tablet and archive it back with **导回批注**.

### 5. Use Agent Collaboration for feedback and advance to lesson two

- **Create a collaboration task**: After finishing the lesson and exercise, click the bottom shortcut **回答本课疑问** (Answer lesson questions) or **批改练习** (Grade exercises), or click **Agent 协作** in the top bar to open **Agent 协作中心**. Check your saved virtual-short question and exercise-answer note, pick `回答疑问` or `批改练习` in the action menu, add instructions in **补充说明** such as "Answer my virtual-short question first, then check both output voltages and my clipping judgment," and click **创建任务并复制指令**.
- **Run the task in your Agent chat**: The reader never sends data automatically. Paste the copied prompt into your file-editing Agent. It directs the Agent to read `AGENTS.md`, run `studio.py --folder "<course folder>" task <task-id>` from the repository root to inspect your selected passages and notes, append replies via `answer`, and replace `task` with `done` once verified. With a chat-only AI, paste the relevant excerpt and your answer manually and save the feedback as a note.
- **Reload, follow up, and mark understood**: Once the Agent writes back, a bottom banner warns that the file changed on disk (`磁盘上的课程已变化`). Save or copy any unfinished local edits first, then click **重新加载** (Reload). The Agent's reply appears nested under your original question in the right panel. Click **追问** on that thread to add follow-up questions such as "Since the inverting amplifier's input resistance equals R1, will a high-impedance sensor suffer voltage division?" When you understand an answer, open **学习中心 · 搜索** in the left sidebar, filter by **待确认**, and click **已理解**.
- **Move to lesson two and resume later**: Click **我学完了，安排下一课** at the bottom of the lesson and enter instructions in **补充说明** such as "Update mastery in 00-course-map.md based on my lesson-one answers, then create 02-noninverting-amplifier.md covering the non-inverting amplifier, voltage follower, and input-impedance comparison while keeping existing lessons and notes intact." Click **创建任务并复制指令** and paste it to your Agent. Refresh the reader after completion to see lesson two in **课程目录**. On your next visit, click **继续学习** on Home to restore the last lesson and scroll position.

## Optional demo

1. On first launch, `examples/demo` is copied into the private directory `courses/demo`. If that folder already exists, it is skipped without overwriting any files.
2. Open `01-inductor-current.md`, adjust the experiment parameters, and observe the current curve. Select any passage in the text to write a question or note.
3. Click a dashed underline in the lesson text to locate the linked discussion, or click "Back to text" in the right panel. Deleting and undoing annotations preserves the scroll position in both panes.
4. To have an Agent answer questions in batch, open "Agent Collaboration", choose the items to share, and copy the generated task. You can also give an Agent the repository path, ask it to read `AGENTS.md` first, and specify your learning goal and save directory.

Reading, note-taking, and PDF export require no language model. Instant answers require a local OpenAI-compatible server running separately. Only open trusted courseware, and avoid concurrent edits to the same lesson file.

## Teaching templates

To customize future lessons, open the template library on Home. Choose the built-in paper reading template, or use the AI wizard to copy an interview prompt into your own AI chat. Choose either a questionnaire first or a draft followed by questions. Review the result, then paste it back or import a UTF-8 Markdown file. Use a first line such as `# Analog electronic circuits` and one checklist item per line such as `- [ ] Verify the schematic, nodal current path, voltage gain, and supply-rail clipping before moving on`.

Save the template, verify the current course path and bind it. The personal library is in `%LOCALAPPDATA%/Learning Studio/templates.json`. Each course gets its own `.learning-template.json` snapshot. Bind again to apply library changes. New Agent tasks include the snapshot. Instant answers do not use it. Review snapshots before sharing.

## Reading and review

Home lists up to five recent folders plus any pinned courses. Removing a shortcut keeps the files and reading position. Select a moved folder again to restore access.

- Search lessons, questions, answers and notes from the course sidebar. Mark answers as understood or revisit them later.
- Adjust type size, spacing, width and theme in reading settings. Drag a divider to resize a pane or double-click to reset it. Press Esc to exit focus mode.
- Click a lesson image to pin it, scroll to zoom, drag to pan and double-click for full screen. Press Esc to close it.
- Press Alt + Left to return after a jump. The last 40 jumps are kept until refresh.
- Thought drafts autosave after two seconds of inactivity. Save lesson edits manually. Browser storage holds drafts and reading preferences, while understood review status is stored per course in `.learning-progress.json` so it travels offline with the course folder. Switching browsers or ports or clearing site data can make browser-stored drafts unavailable.
- Wait for screenshots to finish uploading. Immediate answers can send up to four pasted screenshots (8 MiB each) to a local vision model after confirmation.

See the [lesson review guide](teaching/review.md) for Agent checks. Run `python -X utf8 test_figures.py` to test figure review.

## Project Structure and Privacy

| Path | Purpose |
| --- | --- |
| `studio.py`, `storage.py`, `static/` | Local server, course storage helpers, CLI, and browser reader |
| `mcp_server.py` | Local stdio MCP Server wrapping course reading, inbox, task, answer, and done operations |
| `examples/demo/` | Public lesson template, static figure, and interactive experiment |
| `courses/` | Local private learning workspace, ignored by Git by default |
| `teaching/`, `tools/` | Agent teaching guidelines and figure utilities |
| `collaboration.py` | Agent collaboration task handling |
| `pdf_export.py`, `mobile.py` | PDF export and tablet annotation round-trip |
| [Design](Design/) | Requirements, progress status, and [known limitations](Design/ISSUES.md) |

**Before sharing any course folder, check personal records appended at the end of lessons, images, `.learning-history/`, `.learning-tasks/`, `.learning-progress.json`, and `exports/`.** Keep personal materials inside `courses/` or outside the repository. External course folders can be opened via "Open Folder". The public template directory is for development only. Save drafts before editing lesson text, and click Reload on the external-edit banner to refresh in place.

To list unanswered questions in an external course folder from the repository root, run:

```powershell
.\.venv\Scripts\python.exe -X utf8 studio.py --folder "D:\MyCourse" inbox
```

Records in the thought panel can be deleted with confirmation, including linked child records, with immediate undo for the last deletion while keeping backups and attachments intact. PDF export downloads the current lesson directly using local Chrome/Edge and Playwright without a print dialog, preserving expanded sections, saved records, and color static figures. Restart `Start.cmd` after updates.

On startup, the reader automatically restores the last opened folder and lesson, remembering scroll positions per file. An explicit `--folder` argument takes precedence. Reading state is stored in `%LOCALAPPDATA%/Learning Studio/reading.json`; if a folder is moved, select it again.

## Tablet Annotation Round-Trip

Export a lesson to PDF and annotate the downloaded file on a tablet. On the computer, `exports/<id>` next to the lesson stores `original.pdf`, `lesson.snapshot`, and `manifest.json` containing page numbers and text bounding boxes. When you bring the annotated PDF back, click "Import Annotations" in the same lesson. If the footer ID is missing, enter the 16-character ID following `LS-`. Each returned file is archived by SHA256 with `returned.pdf`, `review.json`, and page previews using PDF point coordinates. Open "Review Notes" in the right panel to inspect page previews, standard annotations, and handwriting regions, then send selected pages to Agent Collaboration or save them as a note. Keep `exports/` to allow matching, and check for private content before sharing.

"Version History" in the thought panel previews and restores the entire Markdown file including Q&A records. When prompted after an external edit, reload the lesson after saving any local draft.

## Ports and Collaboration

`Start.cmd` listens on port `19510` by default. If the port is occupied, double-click `ChangePort.bat`, enter a free port, and restart. Model settings configure the local OpenAI-compatible v1 endpoint separately, defaulting to port `19500`. Both port configurations and resume state are stored in `%LOCALAPPDATA%/Learning Studio`.

Collaboration flow: open Agent Collaboration, select lesson materials and actions, create and copy the task, then paste it to your Agent; alternatively, register `mcp_server.py` as a local stdio MCP server so MCP-capable Agents can call `learning_current`, `learning_list_lessons`, `learning_inbox`, `learning_task`, `learning_answer`, and `learning_done` directly. Tasks are saved under `.learning-tasks/` next to the lesson with instructions and positions; check for private content before sharing. Task status updates after the Agent runs `done` and can be checked by reopening the center. Nothing is sent automatically. `test_ports.py` runs with temporary directories and a mock model server.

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
