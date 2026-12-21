# Learning Studio

[English](README.md) | 简体中文

Learning Studio 是一款面向 Windows 的本地学习工具，支持边阅读 Markdown 课程边操作交互实验，选中正文语句即可提问或记笔记，并可从右侧讨论栏回到原文对应位置。课文内容与问答记录保存在同一份 Markdown 文件中，整个课题文件夹可离线迁移。

## 快速开始

安装 Python 3.13、Git 和 Chrome 后，在 PowerShell 中执行以下命令。

```powershell
git clone https://github.com/YNYang2004/Learning-Studio.git
cd Learning-Studio
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -X utf8 studio.py
```

启动后浏览器会自动打开，默认地址为 `http://127.0.0.1:19510`。运行期间需保留终端窗口，结束时按 `Ctrl+C`。前端资源已随仓库提供，无需安装 npm。若通过双击 `Start.cmd` 启动，脚本默认调用 `C:\Python313\python.exe`，需确保该解释器同样已安装依赖。

## 使用示例体验学习流程

1. 首次启动时，程序会将 `examples/demo` 复制到私人目录 `courses/demo`，若目标目录已存在则直接跳过，不覆盖任何已有文件。
2. 打开 `01-inductor-current.md`，调整实验参数并观察电流曲线，选中正文即可记录问题或笔记。
3. 点击正文中的虚线可查看对应讨论，在右栏点击“回到原文”可定位回正文。删除与撤销批注时，左右两栏分别保留原有阅读位置。
4. 需要由 Agent 集中解答时，打开“Agent 协作”，勾选待分享内容并复制任务；也可以直接告知 Agent 工程路径，要求其先读取 `AGENTS.md`，再明确学习目标与保存位置。

阅读、笔记和 PDF 导出均无需语言模型，即时回答需另行启动本机 OpenAI 兼容服务。使用中仅打开可信课件，并避免对同一课文件同时写入。

## 文件结构与隐私

| 路径 | 用途 |
| --- | --- |
| `studio.py`、`static/` | 本地服务、命令行接口与浏览器阅读器 |
| `examples/demo/` | 公开课文模板、静态配图与交互实验 |
| `courses/` | 本地私人学习区，Git 默认忽略整个目录 |
| `teaching/`、`tools/` | Agent 教学指引与配图工具 |
| `collaboration.py` | Agent 协作任务管理 |
| `pdf_export.py`、`mobile.py` | PDF 导出与平板批注往返 |
| [Design](Design/) | 需求说明、开发进度与[已知限制](Design/ISSUES.md) |

**对外分享课题文件夹前，需检查课文末尾的个人记录、图片、`.learning-history/`、`.learning-tasks/` 和 `exports/`。** 个人学习资料应放在 `courses/` 或仓库外部，仓库外课题可通过“打开学习文件夹”选择，公开模板目录仅用于开发。编辑正文前应先保存草稿，文件在外部被修改后需刷新页面。

在工程根目录查看外部课题的待答问题，可运行以下命令。

```powershell
.\.venv\Scripts\python.exe -X utf8 studio.py --folder "D:\MyCourse" inbox
```

思考栏记录支持确认删除并一并删除关联子记录，支持立即撤销上一次删除，同时保留备份与附件。导出 PDF 直接下载当前课，借助本机 Chrome 或 Edge 与 Playwright 保留展开状态、已保存记录与彩色静态图，不弹出打印对话框。更新程序后需重启 `Start.cmd`。

程序启动时自动恢复上次打开的学习目录和课文，并按文件分别记录阅读位置；命令行显式传入 `--folder` 时优先使用指定路径。续读状态保存在 `%LOCALAPPDATA%/Learning Studio/reading.json`，目录移动后需重新选择。

## 平板批注往返

导出 PDF 后可将下载的文件拷贝至平板批注。电脑端在课文同级 `exports/编号` 目录下保留 `original.pdf`、`lesson.snapshot` 与记录页码和文字矩形的 `manifest.json`。批注完成后在同一课点击“导回批注”，若页脚文字缺失，可手动输入 `LS-` 后的 16 位编号。每个返回件按 SHA256 分目录归档，包含 `returned.pdf`、`review.json` 及相关页面预览，坐标采用 PDF 点单位。匹配依赖本地 `exports/` 目录，分享前需排查其中的私人记录。导回操作仅做归档而不自动代写问答，后续可向 Agent 指定归档目录及处理要求。

思考栏中的“历史版本”支持预览与恢复整份 Markdown 文件，涵盖正文与问答记录。外部修改触发提示后，应先保留本地草稿再重新加载。

## 端口与协作

`Start.cmd` 默认监听 19510 端口，发生冲突时可双击 `ChangePort.bat` 输入空闲端口后重启。模型设置在界面中单独配置本机 OpenAI 兼容 v1 服务端口，默认值为 19500。端口配置与续读信息均保存在 `%LOCALAPPDATA%/Learning Studio`。

Agent 协作流程为在协作中心选择本课资料与操作，创建并复制任务后粘贴给 Agent。任务文件存放在课文同级的 `.learning-tasks/` 目录，包含补充说明与位置信息，分享前需留意隐私。任务状态在 Agent 执行 `done` 后更新，重新打开协作中心即可查看，全程不自动对外发送。`test_ports.py` 运行时采用临时目录与模拟模型服务。

## 提交前隐私检查

每次新克隆仓库后，在根目录运行 `git config --local core.hooksPath .githooks` 启用提交前钩子，提交时环境需可调用 Python 3。钩子扫描暂存区内容，拦截私人目录、学习记录标记、常见导出文件与截图，提交前可用 `git diff --cached` 复核。钩子可能被手动跳过，且无法识别任意文件中的个人信息，私人学习区应另行备份。

## 开发测试

安装依赖和 Chrome 后，在工程根目录执行以下测试脚本，冒烟测试使用示例副本与临时端口，不影响真实课程。

```powershell
.\.venv\Scripts\python.exe -X utf8 smoke.py
.\.venv\Scripts\python.exe -X utf8 test_ports.py
```

## 许可证

项目原创代码采用 [Apache License 2.0](LICENSE)。随附的 [KaTeX](licenses/katex.txt)、[Marked](licenses/marked.md)、[Mermaid](licenses/mermaid.txt) 与 [DOMPurify](licenses/dompurify.txt) 保留各自许可与版权声明，DOMPurify 同时提供 Apache 2.0 许可。

## 教学模板

首页 → 教学模板 → 用 AI 创建。描述学习场景，选先问卷或先粗稿，复制引导词至自己的 AI 对话。用选项字母回答，确认草稿后复制定稿，通过“导入 AI 定稿”或“手动创建 / 导入”粘贴或打开 UTF-8 Markdown。核对后保存，在目标课程首页确认当前目录并绑定。已有文献精读模板可直接绑定或复制编辑。查看模板可导出 Markdown。

首行写 # 名称，后续自由描述教学方法，每条审核项以 `- [ ] ` 开头。个人库保存在 %LOCALAPPDATA%\Learning Studio\templates.json，课程副本为 .learning-template.json。更新库后重新绑定才会改变课程。分享前检查副本及任务中的个人偏好。Agent 协作任务读取创建时的副本，直接开课时请让 Agent 先读工程 AGENTS.md 并指定学习目录。审核由 Agent 按清单执行，程序不判定科学结论。即时问答暂不继承模板。
