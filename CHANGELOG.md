# 修改日志 / Changelog

## 2026-12-22 · 知识图谱与 PDF 资料索引 / Knowledge graph and PDF indexing

### 中文

- 在课程目录中新增知识图谱，可切换全局和一跳视图、展开章节、搜索课文、查看反向链接。支持拖动节点、平移和缩放。
- 正文和表格中的 `[[笔记名]]`、`[[笔记名|显示文本]]` 和相对 Markdown 链接可跨目录跳转。按 Alt + ← 返回原阅读位置。
- 已登记的 PDF 支持 `[[课件.pdf#page=36]]` 和 `[[课件.pdf]] p36-54, p68`。点击页段会在新标签页打开该段的第一页。讲义索引明确列出课件编号与文件名时，也可识别“课件2 p36”等简写。
- 新增 `pdf_sources.py`，用于登记本机 PDF、提取逐页文字及生成可点击的资料索引。为本地 AI 提供[建图指南](teaching/knowledge-graph.md)，涵盖资料阅读、概念整理、引用和核验。
- 升级后需重启阅读器服务。PDF 登记信息仅保存在本机，移动图谱或资料后需重新登记。Word 和 PowerPoint 的精确页码跳转依赖导出的 PDF 副本。

### English

- Open the knowledge graph from the course sidebar. Switch between the full graph and a one-hop view, expand sections, search lessons, inspect backlinks, drag nodes, pan, and zoom.
- Follow `[[Note]]`, `[[Note|Display text]]`, and relative Markdown links across folders in prose and tables. Press Alt + Left to return to the previous reading position.
- Open registered PDFs with `[[Slides.pdf#page=36]]` or `[[Slides.pdf]] p36-54, p68`. Each range opens at its first page in a new tab. The reader also resolves shorthand such as “课件2 p36” when a lecture index maps the number to a filename.
- Use `pdf_sources.py` to register local PDFs, extract text by page, and generate a clickable index. The [graph guide](teaching/knowledge-graph.md) gives local AI agents instructions for reviewing sources, organizing concepts, citing pages, and checking links.
- Restart the reader service after upgrading. PDF registrations are local to the machine. Register files again after moving a graph or its sources. Page links for Word and PowerPoint require exported PDF copies.
