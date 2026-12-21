const tips={
'＋ 新建思考':'打开输入区，写下问题或个人笔记。保存后自动收起。',
'收起':'暂时收起输入区，草稿自动保存在当前浏览器，清理站点数据会删除草稿。',
'继续编辑':'重新打开刚刚收起的草稿。',
'回答本课疑问':'打开协作中心，默认勾选未答问题，可继续调整。',
'批改练习':'选择保存为笔记的作答或导回的 PDF，附上需要批改的题目。',
'处理平板批注':'选择对应的导回件，说明本次希望处理哪些笔迹。',
'我学完了，安排下一课':'创建学习反馈任务，由 Agent 阅读作答后决定补习、回顾或续课。',
'Agent 协作':'勾选本课记录和导回的批注，生成本地任务并复制指令。粘贴到 DSH 或 Codex 后由 Agent 执行。',
'模型设置':'修改本机兼容 OpenAI 的模型服务端口。阅读器端口请用 ChangePort.bat 单独修改。',
'历史版本':'预览本课由阅读器保存的旧版本。恢复包括正文和全部问答，当前文件会先备份。',
'批注审阅':'浏览已导回的平板 PDF 批注页预览、标准批注与笔迹区域，按页勾选送入 Agent 协作或转为笔记。',
'导回批注':'选择本课导出后在平板上写过的 PDF。自动匹配页脚编号，保存原件、标准批注与疑似笔迹区域。不会覆盖课文或解释颜色。',
'☰':'显示或收起左侧课程目录。收起后正文会获得更多阅读空间。',
'在资源管理器中打开':'在 Windows 文件资源管理器中打开当前学习仓库的根目录，不切换课程或阅读位置。',
'打开文件夹':'切换到另一个学习仓库。选择包含 Markdown 课文的本地文件夹。阅读器会记住目录和阅读位置，不会移动课程文件。切换前会尝试保存思考草稿，回到原课可恢复。',
'全部展开':'切换到深入视图，展开本课已有的讲解和推导。不会调用模型或改写教材。可用左侧深度菜单重新折叠。',
'导出 PDF':'直接下载当前课程的彩色 PDF，保留已展开的内容、静态图和已保存的思考记录。交互实验不能在 PDF 中运行。分享前请检查个人记录。',
'思考栏':'打开或收起右侧的提问、笔记和历史记录。收起不会删除内容。停止输入两秒后自动保存思考草稿。',
'保存提问':'将问题原文、所选引用和当前关联的实验状态保存到这节课的 Markdown 中。不会立即调用模型，可稍后让 Agent 集中回答。',
'立即回答':'先保存提问，再请求本机配置端口的模型回答。成功后回答也写入课文。模型不可用时，原问题仍保留。',
'记笔记':'把输入框中的个人想法和当前引用保存到课文，不加入待回答问题。可在输入框粘贴截图。',
'删除草稿':'确认后清空尚未保存的输入、引用和实验状态。不会删除已经保存的问答，草稿不能通过撤销删除恢复。',
'继续追问':'把刚才的回答作为引用，在下方输入框继续提问。写完后可以保存或立即请求回答。',
'撤销删除':'恢复刚才删除的记录和关联回复。仅在当前课文没有后续改动且页面尚未刷新时可用。',
'追问':'引用这条记录继续提问。保存后，新问题会与原记录关联。',
'删除':'确认后从本课移除这条记录及下属回答和追问。可在下一次修改或刷新前撤销，原始附件仍保留。',
'提问 / 批注':'将选中的正文带到思考栏。输入后选择保存提问、立即回答或记笔记。',
'快速解释':'请本机模型简要解释选中文字。解释不会自动存入课文，可以在下方继续追问。',
'编辑':'只编辑当前段落的 Markdown 源文。双击文字仍可选词，修改后点击保存写入课文。',
'保存':'将本段修改写入原 Markdown 文件。若文件已在外部改动，保存会被拒绝，请先复制草稿。',
'取消':'放弃当前段落未保存的修改，恢复阅读视图。',
'◉':'定位到右侧思考栏里与这段文字关联的记录。'
}
const card=document.createElement('div')
card.id='tipCard';card.hidden=true;card.setAttribute('role','tooltip');document.body.append(card)
let activeTip,openedAt=0
function closeTip(){
 card.hidden=true;card.replaceChildren()
 activeTip?.setAttribute('aria-expanded','false')
 activeTip=null
}
function addTip(b){
 const label=b.textContent.trim()
 if(!Object.hasOwn(tips,label)||b.querySelector('.tip')||b.closest('nav,#templatePanel'))return
 const h=document.createElement('span')
 h.className='tip';h.tabIndex=0;h.setAttribute('role','button')
 h.setAttribute('aria-label',label+'的说明');h.setAttribute('aria-expanded','false')
 h.setAttribute('aria-controls',card.id)
 h.onmousedown=e=>e.preventDefault()
 h.onclick=e=>{
  e.preventDefault();e.stopPropagation()
  const same=activeTip===h;closeTip();if(same)return
  activeTip=h;openedAt=performance.now();h.setAttribute('aria-expanded','true')
  const title=document.createElement('b');title.textContent=label==='☰'?'课程目录':label==='◉'?'关联记录':label
  card.replaceChildren(title,document.createTextNode(tips[label]))
  card.hidden=false
  const r=h.getBoundingClientRect()
  card.style.left=Math.max(8,Math.min(innerWidth-card.offsetWidth-10,r.right-card.offsetWidth/2))+'px'
  card.style.top=Math.max(8,r.bottom+card.offsetHeight+16<innerHeight?r.bottom+8:r.top-card.offsetHeight-8)+'px'
 }
 h.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();e.stopPropagation();h.click()}}
 b.append(h)
}
document.querySelectorAll('header button,aside button,#pop button').forEach(addTip)
new MutationObserver(changes=>{
 for(const c of changes){
  if(c.target.tagName==='BUTTON'&&!c.target.disabled)addTip(c.target)
  for(const n of c.addedNodes)if(n.nodeType===1&&n.tagName==='BUTTON')addTip(n)
 }
 if(activeTip&&!activeTip.isConnected)closeTip()
}).observe(document.body,{childList:true,subtree:true})
document.addEventListener('click',e=>{if(!card.contains(e.target))closeTip()})
document.addEventListener('keydown',e=>{if(e.key==='Escape')closeTip()})
window.addEventListener('resize',closeTip)
document.addEventListener('scroll',e=>{if(e.target!==card&&performance.now()-openedAt>150)closeTip()},true)
