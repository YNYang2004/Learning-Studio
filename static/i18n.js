/* Lightweight lossless ZH <-> EN interface translator (leaves lesson content untouched). */
const EN_DICT = {
 '展开思考栏':'Expand thoughts','收起思考栏':'Collapse thoughts','设置':'Settings',
 '界面语言':'Language','外观':'Appearance','浅色':'Light','深色':'Dark','跟随系统':'System',
 '主题色':'Accent','青绿':'Teal','海蓝':'Blue','紫罗兰':'Violet','赤陶':'Terracotta',
 '自定义颜色':'Custom color','阅读底色':'Page tint','暖纸':'Warm paper','薄荷':'Mint','雾蓝':'Mist',
 '正文与排版':'Typography','正文字体':'Body font','无衬线':'Sans serif','衬线':'Serif',
 '字号':'Font size','行距':'Line spacing','正文宽度':'Text width','默认':'Default',
 '桌面启动布局':'Desktop startup layout','左侧课程目录':'Course sidebar','右侧思考栏':'Thoughts sidebar',
 '展开':'Open','收起侧栏':'Collapsed','重置本页设置':'Reset settings',
 '更改自动保存在此浏览器中。':'Changes are saved in this browser.',
 '文件':'File','导航':'Go','阅读':'View','工具':'Tools','阅读深度':'Reading depth',
 '知识图谱': 'Knowledge graph',
 '首页': 'Home',
 '打开文件夹': 'Open Folder',
 '在资源管理器中打开': 'Open in Explorer',
 '速成': 'Quick',
 '标准': 'Standard',
 '深入': 'Deep',
 '全部展开': 'Expand All',
 '导出 PDF': 'Export PDF',
 '导回批注': 'Import Notes',
 'Agent 协作': 'Agent Collab',
 '思考栏': 'Thoughts',
 '返回上处': 'Back',
 '专注': 'Focus',
 '退出专注': 'Exit Focus',
 '更多': 'More',
 '收起工具': 'Less',
 '课程目录': 'Lessons',
 '收起左侧栏':'Collapse sidebar','展开左侧栏':'Expand sidebar',
 '学习中心 · 搜索': 'Learning Center · Search',
 '阅读设置': 'Reading Settings',
 '深色模式': 'Dark Mode',
 '浅色模式': 'Light Mode',
 '我的思考': 'My Thoughts',
 '＋ 新建思考': '+ New Thought',
 '收起': 'Collapse',
 '继续编辑': 'Resume Draft',
 '选中正文即可提问': 'Select text in lesson to ask',
 '保存提问': 'Save Question',
 '立即回答': 'Instant Answer',
 '记笔记': 'Save Note',
 '删除草稿': 'Discard Draft',
 '继续追问': 'Follow Up',
 '撤销删除': 'Undo Delete',
 '历史版本': 'Version History',
 '批注审阅': 'Review Notes',
 '提问 / 批注': 'Ask / Note',
 '快速解释': 'Quick Explain',
 '重新加载': 'Reload',
 '关闭': 'Close',
 '恢复此版本': 'Restore Version',
 '我的问题': 'My Question',
 'AI 回答': 'AI Answer',
 '我的笔记': 'My Note',
 '引用内容': 'Quoted Passage',
 '引用上文': 'Previous Context',
 '回到原文': 'Back to Text',
 '删除': 'Delete',
 '追问': 'Follow Up',
 '编辑': 'Edit',
 '保存': 'Save',
 '取消': 'Cancel',
 '实时预览': 'Live Preview',
 '隐藏预览': 'Hide Preview',
 '地图': 'Map',
 '回答本课疑问': 'Answer Questions',
 '批改练习': 'Grade Exercises',
 '处理平板批注': 'Process Tablet Notes',
 '我学完了，安排下一课': 'Done, Plan Next Lesson',
 'Agent 协作中心': 'Agent Collaboration',
 '⚙ 模型设置': '⚙ Model Settings',
 '模型设置': 'Model Settings',
 '测试连接': 'Test Connection',
 '保存设置': 'Save Settings',
 '回答疑问': 'Answer Questions',
 '完成本课并安排后续学习': 'Finish Lesson & Plan Next',
 '自定义': 'Custom',
 '创建任务并复制指令': 'Create Task & Copy Prompt',
 '本课任务记录': 'Lesson Tasks',
 '教学模板': 'Templates',
 '＋ 新建课程': '+ New Course',
 '＋ 打开文件夹': '+ Open Folder',
 '返回阅读': 'Back to Lesson',
 '继续学习': 'Resume',
 '开始学习': 'Start',
 '固定': 'Pin',
 '取消固定': 'Unpin',
 '移除': 'Remove',
 '新标签': 'New Tab',
 '新建课程': 'New Course',
 '自动创建独立课程目录与 00-课程地图与进度.md，并生成可直接粘贴给 Agent 的开课提示词。': 'Create a course folder, a Markdown course map and progress tracker, and a prompt to paste into your agent.',
 '课程名称（将作为文件夹名）': 'Course name (also used as the folder name)',
 '存放位置': 'Save location',
 '工程私人学习区（courses/）': 'Private courses folder (courses/)',
 '自定义外部父目录': 'Custom parent folder',
 '已有基础与学习目标（可选）': 'Background and learning goals (optional)',
 '草稿待保存…': 'Saving draft…',
 '草稿已保存到此浏览器': 'Draft saved in this browser',
 '创建课程并生成提示词': 'Create Course & Prompt',
 '复制开课提示词': 'Copy Starter Prompt',
 '进入课程': 'Open Course',
 '选择父目录': 'Choose Parent',
 '学习中心': 'Learning Center',
 '全部课程': 'All Lessons',
 '待回答': 'Unanswered',
 '待确认': 'To Review',
 '已理解': 'Understood',
 '重新学习': 'Revisit',
 '笔记': 'Notes',
 '对照图': 'Pinned Figure',
 '缩小': 'Zoom Out',
 '放大': 'Zoom In',
 '换边': 'Switch Side',
 '全屏': 'Fullscreen',
 '还原': 'Restore',
 '平板批注审阅': 'Tablet Annotation Review',
 '送入 Agent 协作': 'Send to Agent Collab',
 '选中页转为笔记': 'Save Pages as Note',
 '启用流式输出': 'Enable streaming responses',
 '附带所在段落上下文': 'Include current paragraph context',
 '附带课程教学模板': 'Include course teaching template',
 '关闭模型思考链（仅 Qwen 兼容后端）': 'Disable thinking chain (Qwen-compatible backends)',
 '立即审阅': 'Review Now',
 '课文已局部刷新': 'Lesson refreshed in place',
 '段落已保存': 'Paragraph saved',
 '已将选中批注页保存为笔记': 'Selected annotation pages saved as note',
 '请先完成编辑或保存草稿': 'Finish editing or save draft first',
 '请先保存正文编辑': 'Save paragraph edits first',
 '请勾选资料或填写任务说明': 'Select items or enter instructions first',
 '写下疑问，或粘贴截图': 'Write a question or paste screenshots',
 '搜索当前目录的课文、笔记和问答': 'Search lessons, notes, and Q&A in this course',
 '补充说明，例如只处理紫色笔迹': 'Extra instructions, e.g. only grade exercise 2',
 '例如：模拟电子线路 或 AnalogCircuits': 'e.g. AnalogCircuits',
 '选择或填写父目录绝对路径': 'Choose or paste parent folder path',
 '例如：已有大学物理电路基础，目标能独立读懂并设计常见运放信号调理电路。': 'e.g. Know Ohm and Kirchhoff laws; want to design op-amp conditioning circuits.',
 '教学模板（可选）': 'Teaching template (optional)',
 '使用默认教学规则': 'Use default teaching rules',
 '划词': 'Select',
 '框选': 'Crop',
 '纯 PDF': 'Full PDF',
 '分屏对照': 'Split View',
 '新标签': 'New Tab',
 'PDF 资料': 'PDF Sources',
 '＋ 添加': '+ Add',
 '粘贴路径': 'Paste Path',
 '可点击添加或拖入 PDF': 'Add or drop PDF here',
 '框选提问 / 批注': 'Ask / Note Crop',
 '框选快速解释': 'Quick Explain Crop',
 '复制': 'Copy',
 '粘贴 PDF 路径': 'Paste PDF Path',
 '登记并打开': 'Register & Open',
 '在 PDF 中划词或框选即可提问': 'Highlight or crop in PDF to ask'
}

const origText = new WeakMap()
const origAttr = new WeakMap()
let uiLang = 'zh'
try { uiLang = localStorage.getItem('ls.reader.lang') === 'en' ? 'en' : 'zh' } catch {}

function translateAttrs(elNode, lang) {
 if (!elNode || elNode.nodeType !== 1 || elNode.closest('#knowledgeGraph,#book,.record-body,.record-origin,#pdfPages,#pdfTitle')) return
 for (const attr of elNode.matches('.paneIcon') ? ['title','aria-label'] : ['placeholder', 'data-hint']) {
  if (!elNode.hasAttribute(attr)) continue
  let map = origAttr.get(elNode)
  if (!map) { map = {}; origAttr.set(elNode, map) }
  if (!(attr in map)) {
   if (lang === 'en') map[attr] = elNode.getAttribute(attr)
   else continue
  }
  const base = map[attr]
  const target = lang === 'en' ? translateString(base) : base
  if (elNode.getAttribute(attr) !== target) elNode.setAttribute(attr, target)
 }
}

function translateString(zh) {
 const trimmed = zh.trim()
 if (Object.hasOwn(EN_DICT, trimmed)) return zh.replace(trimmed, EN_DICT[trimmed])
 let m
 if ((m = trimmed.match(/^待答 (\d+)$/))) return zh.replace(trimmed, 'Q ' + m[1])
 if ((m = trimmed.match(/^待确认 (\d+)$/))) return zh.replace(trimmed, 'Rev ' + m[1])
 if ((m = trimmed.match(/^回答与追问 · (\d+)$/))) return zh.replace(trimmed, 'Replies & Follow-ups · ' + m[1])
 if ((m = trimmed.match(/^固定课程 · (\d+)$/))) return zh.replace(trimmed, 'Pinned Courses · ' + m[1])
 if ((m = trimmed.match(/^最近打开 · (\d+) \/ 5$/))) return zh.replace(trimmed, 'Recent Courses · ' + m[1] + ' / 5')
 return zh
}

function skipNode(node) {
 const parent = node.parentElement
 if (!parent) return true
 if (parent.matches('#book section > button.edit')) return false
 return !!parent.closest('#knowledgeGraph,#book,.record-body,.record-origin,#verText,#starterPrompt,#instruction,#pdfPages,#pdfTitle,script,style')
}

function walkTranslate(root, lang) {
 if (!root) return
 if (root.nodeType === 1) {
  translateAttrs(root, lang)
  for (const elNode of root.querySelectorAll('[placeholder],[data-hint],.paneIcon')) translateAttrs(elNode, lang)
 }
 const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT)
 let node
 while (node = walker.nextNode()) {
  if (skipNode(node)) continue
  if (!origText.has(node)) {
   if (lang === 'en') origText.set(node, node.data)
   else continue
  }
  const base = origText.get(node)
  const target = lang === 'en' ? translateNode(node, base) : base
  if (node.data !== target) node.data = target
 }
}

function translateNode(node, base) {
 if (node.parentElement?.id === 'quote' && base.startsWith('实验快照 · {')) {
  return base.replace(/^实验快照/, 'Experiment snapshot')
 }
 return translateString(base)
}

const langObserver = new MutationObserver(records => {
 if (uiLang !== 'en') return
 for (const rec of records) {
  for (const n of rec.addedNodes) {
   if (n.nodeType === 1) walkTranslate(n, 'en')
   else if (n.nodeType === 3 && !skipNode(n)) {
    if (!origText.has(n)) origText.set(n, n.data)
    const t = translateNode(n, origText.get(n))
    if (n.data !== t) n.data = t
   }
  }
 }
})

const langBtn = button('English UI', () => setLang(uiLang === 'zh' ? 'en' : 'zh'), preferences)
langBtn.id = 'langToggle'

function setLang(next) {
 uiLang = next === 'en' ? 'en' : 'zh'
 try { localStorage.setItem('ls.reader.lang', uiLang) } catch {}
 document.documentElement.lang = uiLang
 langBtn.textContent = uiLang === 'en' ? '中文界面' : 'English UI'
 origText.set(langBtn.firstChild, langBtn.textContent)
 const homeBtn = el('homeLangToggle')
 if (homeBtn) {
  homeBtn.textContent = uiLang === 'en' ? '中文' : 'EN'
  if (homeBtn.firstChild) origText.set(homeBtn.firstChild, homeBtn.textContent)
 }
 if (uiLang === 'en') {
  walkTranslate(document.body, 'en')
  langObserver.observe(document.body, { childList: true, subtree: true })
 } else {
  langObserver.disconnect()
  walkTranslate(document.body, 'zh')
 }
}

if (uiLang === 'en') setLang('en')
