# Learning Studio

English | [简体中文](README.zh-CN.md)

Learning Studio is a local interactive AI learning workspace for Windows that brings structured AI explanations, lesson-by-lesson pacing, interactive experiments, side-panel Q&A threads, and active-recall feedback into one offline-friendly workspace. Every lesson, note, and Q&A record stays on your local disk in Markdown with built-in full-course search, customizable teaching templates, and lossless English/Chinese UI switching, so an entire course folder can be moved anywhere offline.

![Lesson outline, current curves, and a discussion linked to the underlined passage](docs/screenshots/reader-en.png)

**Ask as you read.** Highlight a passage and ask “Does doubling the inductance halve the current?” The discussion stays beside the graph. Click **Back to Text** to return to the highlighted sentence. The example exchange is illustrative.

## Why Learning in a Standard AI Chat Breaks Down

Many learners try to study a new subject directly in an AI chat window and quickly run into friction, because a linear chat interface works against how people actually build understanding:

- **Walls of text are hard to absorb and even harder to find later**: Ask one question and the model replies with several dense paragraphs; ask a follow-up and it returns an even longer wall of text. Every sentence sounds reasonable on its own, yet together they obscure what matters most. Most people end up skimming and may not grasp the idea on the spot; even when you do understand it, you are likely to forget it later, and tracking down that explanation means digging through a long chat history.
- **Probabilistic generation vs. sequential human understanding**: A language model generates an entire answer at once by probability without needing time to work through it, whereas human comprehension unfolds sequentially over time, moving step by step from intuition and concrete examples to formal derivation. Dumping every conclusion and edge case at once overwhelms working memory.
- **Isolated text instead of a cognitive map**: Understanding a subject means forming a mental map of how concepts connect and build on one another. Scattered paragraphs across a chat history rarely assemble into a coherent structure, leaving you unsure where a topic fits, what you truly know, and which prerequisites are still missing.
- **Follow-ups on unclear replies scatter the main thread**: Real studying is non-linear; whenever part of an AI reply is unclear, you pause to ask follow-up questions. In a single linear chat stream, those detours quickly push the main topic off screen and mix side questions with the core flow, making it hard to locate past discussions and easy to forget what your main learning thread was.
- **Reading answers hides what you do not know; recall and correction are missing**: Following an AI explanation feels easy, yet the most reliable way to see what you genuinely know versus where you are guessing is to restate concepts in your own words or work through problems while someone listens and corrects mistakes. That used to require a human tutor beside you; AI can now play that role, but a plain chat box keeps generating answers without structured recall checks or ongoing grading.
- **Unfamiliar terms interrupt your flow**: New terminology pops up constantly while reading, and you want to understand a term right where it appears rather than open a new tab, start a separate chat, and lose your place in the lesson.

## How Learning Studio Solves This

Learning Studio replaces one-shot chat threads with a structured local course workspace built around human pacing, local permanence, side-panel interaction, and active feedback:

- **Layered reading depth with local-first files and full-course search**: Each lesson keeps core intuition visible by default while folding derivations and advanced notes into `:::2` (Standard) and `:::3` (Deep) blocks. Switch between **Quick**, **Standard**, **Deep**, or **Expand All** locally without calling a model or altering the file. All lessons, notes, and Q&A records live locally as plain Markdown files inside your course folder, and **Learning Center · Search** lets you run global search across every lesson, question, answer, and note—filtered by **Unanswered**, **To Review**, **Understood**, or **Notes**—so whenever you forget something, you jump straight back to the exact passage instead of scrolling through chat logs.
- **Split-pane text anchoring with collapsible side-panel follow-ups**: The main lesson stays fixed in the left pane while any highlighted passage becomes an anchored question or note marked with a dashed underline. All answers and multi-turn follow-ups live exclusively in the right-hand **My Thoughts** sidebar as parent-child threads that can be collapsed or expanded at any time. Click any underline, **Back to Text**, or `Alt + Left` to jump cleanly between the lesson and its discussion, keeping your main learning thread intact and every follow-up easy to find.
- **Sequential, lesson-by-lesson pacing**: Following `teaching/interactive.md`, the Agent generates one focused lesson at a time, building intuition first before derivation and exercises rather than dumping an entire textbook at once. When you finish reading and answering, click **Done, Plan Next Lesson** so the Agent plans the next step from your actual responses, with automatic review rounds every 3 lessons to match how understanding develops over time.
- **Pinned course map and mastery tracking for a clear cognitive map**: Every course keeps `00-course-map.md` pinned at the top of the left sidebar to track the staged roadmap, lesson index, per-concept mastery status (read, practiced, verified), and weak spots, with review progress saved inside `.learning-progress.json` so your overall structure and progress remain clear at any time.
- **Active recall, rich Q&A interaction, and Agent grading as an on-demand tutor**: Every lesson closes with comprehension checks and exercises. Restate concepts, record derivations, paste screenshots for visual Q&A, or add follow-ups in **My Thoughts**; edit exercise blocks directly; or export to PDF to write by hand on a tablet and bring pages back via **Import Notes** and **Review Notes**. Use **Agent Collaboration** or the built-in stdio MCP server to send only your selected responses and questions to a file-editing Agent for line-by-line grading, misconception checks, and mastery updates written directly back into the lesson.
- **In-place Quick Explain for unfamiliar terms without leaving the page**: Highlight any unfamiliar term or equation and click **Quick Explain** to query a local OpenAI-compatible model with the surrounding paragraph as context right where you are reading, then continue immediately. When an explanation is worth keeping, click **Instant Answer** or **Save Question** to anchor it beneath that exact phrase with no new tab or separate chat required.
- **Interactive experiments and pinned visual figures**: Embed local interactive experiments right inside a lesson so you can adjust parameters and observe live curves or system responses, paired with schematics rendered by `tools/dual.py` and clickable floating **Pinned Figure** windows (zoom, pan, fullscreen, and **Switch Side**) to build visual intuition alongside equations.
- **Customizable teaching templates and reading preferences**: Use the built-in **Templates** library (such as the paper-reading template), run the AI interview wizard, or import Markdown templates to define each subject's teaching order, explanation style, exercise habits, and review checklist, bound independently per course. Customize font size, line height, content width, light/dark themes, resizable split panes, focus mode, and lossless English/Chinese UI switching to fit your study habits.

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

Click **New Course** on the home page. Name the course, describe what you want to do, then click **Create Course & Prompt**.

![Setting a goal for an analog electronics course in the New Course dialog](docs/screenshots/course-en.png)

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

The reader interface defaults to Chinese and can be switched to English via the **EN** button on Home or **English UI** in the sidebar. Return to `http://127.0.0.1:19510`, click **＋ 打开文件夹** (open folder) on Home, and choose `AnalogCircuits`. In the left sidebar (`课程目录`), open `01-inverting-amplifier`. While reading, **打开文件夹** next to **首页** (Home) switches courses and **在资源管理器中打开** opens the current folder in Windows File Explorer. To keep the course pinned on Home, open **首页** and click **固定** next to it.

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

**Ask about a specific result.** Move the slider from 10 μH to 20 μH and watch the green line flatten. Click the button beside **Reset** to include the current settings with your question.

![At 20 μH the current reaches 2.50 A. The question asks how long it would take to reach 5 A.](docs/screenshots/experiment-en.png)

<<<<<<< HEAD
The screenshots use an English adaptation of the bundled Chinese lesson.
=======
The screenshots use an English adaptation of the bundled Chinese lesson. Some interface labels remain in Chinese.
>>>>>>> b5a325dbac199fab454d40cf6058109ee40e4f92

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
| `studio.py`, `storage.py`, `model_client.py`, `cli.py`, `static/` | Local web server, course storage, local model streaming client, CLI dispatcher, and browser reader |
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

Collaboration flow: open Agent Collaboration, select lesson materials and actions, create and copy the task, then paste it to your Agent; alternatively, register `mcp_server.py` as a local stdio MCP server so MCP-capable Agents can call `learning_current`, `learning_list_lessons`, `learning_inbox`, `learning_task`, `learning_answer`, and `learning_done` directly:

```json
{
  "mcpServers": {
    "learning-studio": {
      "command": "C:\\Python313\\python.exe",
      "args": ["-X", "utf8", "C:\\path\\to\\Learning-Studio\\mcp_server.py"]
    }
  }
}
```

Tasks are saved under `.learning-tasks/` next to the lesson with instructions and positions; check for private content before sharing. Task status updates after the Agent runs `done` and can be checked by reopening the center. Nothing is sent automatically. `test_ports.py` runs with temporary directories and a mock model server.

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

## Knowledge graph

Choose **Knowledge graph** in the course sidebar. Links in lesson bodies such as `[Review](../Basics/Circuits.md)` and `[[Circuits|Review]]` connect lessons. Use explicit relative paths for duplicate names. The reader resolves wiki links by filename or path in prose and tables. Press Alt + Left to return. Select a node to inspect backlinks and outgoing links, open its lesson, or switch to the one-hop local graph. Dashed lines show optional sections. Drag to move nodes or pan, scroll to zoom. Reopening rebuilds the graph from disk without saving positions or indexing discussion records.

## Build a graph from PDFs

Point a local AI agent to this project's AGENTS.md and the selected documents. Follow [the graph workflow](teaching/knowledge-graph.md). Run `python -X utf8 pdf_sources.py --folder "graph folder" --index "slides.pdf"` to register a PDF and create a clickable page index. Omit --index for an existing index. After moving folders, register the files again. Use `[[slides.pdf#page=36]]` or `[[slides.pdf]] p36-54, p68` to open the original in a browser PDF viewer.
