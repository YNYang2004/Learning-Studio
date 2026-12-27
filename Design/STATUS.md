# 续接
先读 REQUIREMENTS.md 和 ISSUES.md。入口 Start.cmd、studio.py、static/index.html。隔离测试 C:\Python313\python.exe -X utf8 smoke.py 已通过。已支持本机续读、原文和实验提问、删除撤销、段落上下文定位、历史预览恢复、外部修改提示。PDF 直接导出后自动归档，mobile.py 提供按编号导回、标准批注提取、同版面差异、去重和版本提醒。
下一步优先做导回结果可视化与用户确认写回、实验快照恢复与比较。待做 Word、导出范围与关键图组、地图、测验、MCP。即时模型与粘贴尚未全链路验证。每轮记录已验结果与缺口。
品牌区使用 static/logo.jpg，顺序为头像、标题、目录。PDF 静态资源白名单包含 JPG。
已实现模型端口 GUI、ChangePort.bat、Agent 协作中心及课末快捷入口。smoke.py 覆盖任务创建与 CLI 读取完成；test_ports.py 验证端口占用与模拟问答。任务范围当前课，按引用读取，未自动发送。
模型设置在 Agent 协作中心内。复制包含说明，同版本同选择同说明的待处理任务复用，可修改说明或撤销。已撤销不删除文件。
思考栏记录分开展示引用和问题，测试仅在临时副本中剥离已有记录。
思考输入区默认隐藏，支持新建、收起、继续编辑。思考草稿在当前浏览器自动保存。
正文思考标记改为所选文字下方虚线。static/marks.js 按段落、偏移和上下文恢复，旧记录有多处匹配且缺偏移时跳过。隔离测试覆盖重复词与刷新。
追问输入框在原记录下方，协作中心支持全选和计数。已移除加入笔记，立即回答自动归档，快速解释仍为临时。
问答按 parent 构建折叠树，AI 回答净化后渲染 Markdown 和公式。截图在输入和历史中显示 image 标签及悬浮预览。smoke.py 已覆盖。

2026-12-18 删除与撤销仅重绘思考栏和正文标记，保留正文节点及右栏滚动位置。临时副本 smoke.py 通过，含双栏滚动回归。右栏内容缩短时受最大滚动距离限制。

2026-12-18 公开模板移至 examples/demo，启动时仅在私人示例不存在时复制。courses/ 全部忽略。新克隆按 README 启用提交前检查。

基础反相和同相放大器按网络匹配固定布局，其余继续走通用布线。验收需查看渲染结果，白底检查不能证明连线正确。

已接入电路布局检查、配图清单重绘、最终课文 review_lesson.py。视觉审核接口仅模拟验证。阅读器增加草稿恢复、图片对照、阅读设置、学习中心和截图答疑。smoke.py、test_ports.py、test_figures.py 使用临时副本。后续需真实视觉模型验证、长期批注定位、复杂拓扑与大目录测试。

本机模型试验阶段（未通过独立验收）。19500 端口 qwen4-35b-a3b-ud-q4_k_xl。benchmark_generation.py 六种标准连接表与成图复核 6/6，benchmark_vision.py 运放 9/12，benchmark_transfer.py 6/6。最终 18 张图放行或拒绝均正确，但旁路诊断漏报一次，两个元件交叠案例诊断分类不完整或含额外类别。保留逐图复核要求。下一步单独检查电气连通与版面，保留混合故障题，新增不同布局的独立样本。

阅读器已支持分课草稿、两栏拖宽和位置恢复、图片滚轮缩放及全屏、专注与深色模式、跳转返回。smoke.py 已覆盖 Chrome 桌面交互与窄屏工具栏。实验跨编辑保留依赖浏览器 moveBefore 支持，换课及整页刷新不保留实验运行状态。

课程首页使用 ?home，普通启动进入首页，显式 --folder 直达。reading.json 保存 pinned 与最近 5 个未固定目录。test_home.py 用 8 个临时目录验证去重、固定、切换、恢复位置与失效路径。

2026-12-21 模板一期：主页模板库、外部 AI 动态访谈引导、Markdown 导入导出、文献精读、课程快照、template CLI 与协作任务 teaching、Agent 清单审核。临时目录 test_templates.py、test_home.py、smoke.py 通过。外部模型实际访谈和教学质量未实测，未接入即时问答。
2026-12-21 打开文件夹用于切换仓库，阅读栏新增在资源管理器中打开当前仓库。test_home.py 模拟 Windows 启动调用核对路径，smoke.py 通过。
资源管理器按钮改用 pywin32 按目录匹配窗口并置前，临时目录实测新开和最小化恢复时前台句柄均匹配。
2026-12-22 三批体验与缺陷升级：1）修复正文与 AI 回答的美元符号公式预保护，Start.cmd 自动探测 .venv/C:\Python313/py/python，协作中心指令改用当前 sys.executable，PDF 导出与 /asset 补充 SVG 无脚本 CSP 白名单及多路径 Chrome/Edge 探测；2）首页新增“新建课程”向导（自动建目录、生成 00-课程地图与进度.md 并提供一键开课提示词），外部修改“重新加载”改为局部拉取重绘并保留运行中的交互实验；3）“已理解”状态落盘课程目录 .learning-progress.json（兼容旧 localStorage 自动迁移，已加入提交前隐私检查），支持通过 ?folder= 与请求级 workspace 实现多标签独立课程目录与资源隔离，左侧目录置顶 00- 地图页并实时显示待答/待确认角标。
2026-12-22 续批升级完成全部既定优化项：4）新增平板批注可视化审阅面板（static/review.js + reviews 接口，展示预览图、标准批注与笔迹页，支持按页勾选送入 Agent 协作或转为带预览链接的笔记）与零第三方依赖标准 stdio JSON-RPC MCP Server（mcp_server.py，封装 current/list_lessons/read_lesson/inbox/template/task/answer/done，已实测 JSONL 与 Content-Length 两种帧格式）；5）新增本机模型 SSE 流式接口（/ask-stream）、模型设置项（流式开关、附带当前段落上下文、附带课程教学模板、Qwen 关闭思考链可选项）与段落编辑实时 KaTeX 预览及 Ctrl+S/Esc 快捷键、非阻塞 toast 提示与平板导回快捷审阅按钮；6）新增无损中英文界面切换（static/i18n.js，含首页语言按钮及占位符/提示属性翻译，保留正文与笔记原文）、建课向导支持直接选择并绑定教学模板、拆分后端模块（storage.py、model_client.py、cli.py）及前端主脚本样式（static/app.js、static/base.css），顺带修复 static/help.js 点击视口边缘按钮触发滚动误关提示卡片的竞态。test_upgrades.py（全部 7 批）、smoke.py、test_home.py、test_templates.py、test_ports.py、test_figures.py 全量严格退出码校验通过。下一步可选：实验快照恢复与比较、Word 导出、超大课程目录搜索压测及真实本机大模型端到端验收。
<<<<<<< HEAD
示例验证使用独立的临时课程副本与演示问答。英文示例课文为临时翻译。已补齐建课表单、段落编辑按钮、实验快照和草稿保存提示的英文显示，复核双语截图。
=======
示例验证使用独立的临时课程副本与演示问答。英文示例课文为临时翻译，建课向导部分标签仍显示中文。
>>>>>>> b5a325dbac199fab454d40cf6058109ee40e4f92

2026-12-22 课程目录增加知识图谱（static/graph.js、graph.css），复用当前标签页 library 数据，解析正文 Markdown 相对链接与双链，支持全局、一跳、章节、搜索及反向链接。临时课程 Chrome test_graph.py 与 smoke.py 通过。正文双链渲染、布局持久化未实现，超大课程性能及平板触控未验证。

2026-12-22 更新：正文和表格已支持按文件名、相对路径打开双链及 Markdown 课文链接，复用 openDoc 与返回历史。临时副本验证跨层目录及 Alt+左键返回。缺失附件保留原文。

2026-12-22 PDF 资料定位与 AI 建图：pdf_sources.py 在本机分目录登记指定文件，支持 --pages 逐页文本及 --index 新建资料索引；static/pdf-links.js 支持 #page、双链后多页段、讲义编号与索引表。AI 入口见 AGENTS.md 和 teaching/knowledge-graph.md。test_graph.py、test_pdf_sources.py、smoke.py 通过；Chrome 临时副本实测第 36 页。Office 依赖导出 PDF，移动目录需重新登记，尚未做独立 AI 完整建图验收。
2026-12-22 图谱悬停预览直接相连的节点和边，移开恢复选择和搜索。test_graph.py 与 67 篇笔记的临时副本 Chrome 验证通过。

2026-12-23 内置 PDF 阅读器与伴生笔记落地（方向一）：离线引入 pdfjs-dist 4.10.38（`static/pdfjs/` 含 `pdf.min.mjs`、`pdf.worker.min.mjs`、`cmaps/`、`standard_fonts/`，`licenses/pdfjs.txt`），`studio.py` 注册 `.mjs` MIME 并新增 `pdfNote`、`pickPdf`、`registerPdfPath` 与 `/upload-pdf` 接口，`pdf_sources.py` 新增 `companion_note_name`/`ensure_note`/`save_uploaded_pdf` 与 `pdfMeta`，`model_client.py` 扩展扫描 `anchor` 与 `text` 中的裁剪图像供多模态模型读取。前端新增 `static/pdf-viewer.js` 与 `static/pdf-viewer.css`，接入 `#stage` 保留三栏壳层：点击课文内 PDF 链接默认切为课文与 PDF 左右分屏（可拖宽、可一键放大纯 PDF），支持按页惰性渲染、文本层划词提问、矩形框选高分屏裁剪截图提问、右侧思考栏在 PDF 伴生笔记（`pdf-notes/<stem>.md`）与课文笔记间切换、页内归一化坐标高亮与「回到原文」反向定位，以及左侧 `PDF 资料` 区选择、粘贴路径与拖拽导入。验证：`test_pdf_viewer.py`（7 项 E2E 含模拟视觉流式模型与伴生笔记/坐标回跳）、`test_pdf_sources.py`、`smoke.py`、`test_upgrades.py`、`test_home.py`、`test_graph.py`、`test_templates.py`、`test_ports.py`、`test_figures.py` 全量 9 项严格退出码 0 通过，分屏与纯 PDF 两张真实截图目检发现的标题截断与分屏编辑按钮右侧裁切已修复并复测通过。已知缺口：超大 200 页以上扫描件 PDF 内存与真实多款本地视觉模型端到端压测尚未执行；下一步可选方向二（同源可拖拽思考画布与 DAG 上下文汇编）。

2026-12-26 思考画布六阶段已接入。入口为顶栏「思考画布」，实现及排障见 [GraphicLLM-review.md](GraphicLLM-review.md) 末节。test_board.py 最终连续三次通过，既有十个测试脚本通过。使用模拟模型与临时课题，未验证真实模型输出、实体笔及超大课题。
