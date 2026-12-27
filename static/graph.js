function resolveLesson(source,raw,wiki,files,aliases) {
   let path = raw.split(/[?#]/)[0].trim()
   try { path = decodeURIComponent(path) } catch { return }
   if (!path && raw.startsWith("#")) return files.get(source)
   if (!path || /^(\/|\\)|[:\\]/.test(path)) return
   const parts = source.split('/').slice(0,-1)
   for (const part of path.split('/')) {
    if (part === '..') { if (!parts.length) return; parts.pop() }
    else if (part && part !== '.') parts.push(part)
   }
   const key = parts.join('/')
   return files.get(key) || files.get(key+'.md') ||
    (wiki && (files.get(path) || files.get(path+'.md') ||
     aliases.get(path.replace(/\.md$/i,'').toLowerCase())))
}

// Build a transient index from the current workspace's lesson bodies.
function lessonGraph(lessons) {
 const files = new Map(), aliases = new Map()
 function alias(key, node) {
  const k = key.toLowerCase()
  aliases.set(k, aliases.has(k) && aliases.get(k) !== node ? null : node)
 }
 for (const {name, body} of lessons) {
  const tokens = marked.lexer(body)
  const headings = tokens.filter(t => t.type === 'heading')
  const stem = name.split('/').pop().slice(0,-3)
  const title = headings.find(t => t.depth === 1)?.text || stem
  const node = {name,title,tokens,sections: headings.filter(t => t.depth > 1).map(t => t.text),
   incoming:new Set(), outgoing:new Set(), neighbors:new Set()}
  files.set(name,node)
  alias(stem,node)
  alias(title,node)
 }
 for (const node of files.values()) {
  function connect(raw, wiki) {
   const target = resolveLesson(node.name,raw,wiki,files,aliases)
   if (!target || target === node) return
   node.outgoing.add(target)
   target.incoming.add(node)
   node.neighbors.add(target)
   target.neighbors.add(node)
  }
  marked.walkTokens(node.tokens, t => {
   if (t.type === 'link') connect(t.href,false)
   if (t.type === 'text' && !t.tokens)
    for (const m of t.raw.matchAll(/(?<!!)\[\[([^\]|\n]+)(?:\|[^\]\n]*)?\]\]/g)) connect(m[1],true)
  })
  delete node.tokens
 }
 return files
}

async function openKnowledgeGraph() {
 const current = doc
 const tr = (zh,en) => uiLang === 'en' ? en : zh
 const dialog = document.createElement('dialog')
 dialog.id = 'knowledgeGraph'
 dialog.setAttribute('aria-label',tr('知识图谱','Knowledge graph'))
 document.body.append(dialog)
 dialog.onclose = () => dialog.remove()
 dialog.textContent = tr('正在读取课程…','Reading lessons…')
 dialog.showModal()
 let files
 try { files = lessonGraph((await api('library')).lessons) }
 catch (e) { dialog.close(); notify(e.message); return }
 if (!dialog.open || current !== doc) return dialog.close()
 let focus = files.get(doc.name) || files.values().next().value
 if (!focus) { dialog.close(); notify(tr('没有课文','No lessons')); return }
 dialog.innerHTML = '<div class="kg-tools"><strong></strong><input type="search"><label><input type="checkbox"></label></div><div class="kg-body"><div class="kg-stage"><svg width="100%" height="100%"><g/></svg><div class="kg-controls"></div></div><div class="kg-info"></div></div>'
 const tools = dialog.firstChild, search = tools.querySelector('input'), sections = tools.querySelector('label input')
 const svg = dialog.querySelector('svg'), layer = svg.firstChild, info = dialog.querySelector('.kg-info')
 tools.firstChild.textContent = tr('知识图谱','Knowledge graph')
 search.placeholder = tr('搜索标题或路径','Find title or path')
 search.setAttribute('aria-label',search.placeholder)
 sections.parentNode.append(tr('展开章节','Sections'))
 sections.checked = ![...files.values()].some(n => n.outgoing.size)
 let local = false
 const mode = button('', () => { local = !local; drawGraph() },tools)
 button(tr('关闭','Close'),()=>dialog.close(),tools)
 const controls = dialog.querySelector('.kg-controls')
 let scale, tx, ty, drag
 function transform() { layer.setAttribute('transform','translate('+tx+' '+ty+') scale('+scale+')') }
 function zoom(factor,x=svg.clientWidth/2,y=svg.clientHeight/2) {
  const next = Math.min(6,Math.max(.03,scale*factor))
  tx = x-(x-tx)*next/scale
  ty = y-(y-ty)*next/scale
  scale = next
  transform()
 }
 button('−',()=>zoom(.8),controls)
 button('+',()=>zoom(1.25),controls)
 button(tr('适应窗口','Fit'),fit,controls)
 button(tr('放入思考画布','Add to board'),()=>{dialog.close();window.thoughtBoard.document(focus.name)},controls)
 function fit() {
  const box = layer.getBBox()
  scale = Math.min(1.35,svg.clientWidth/(box.width+64),svg.clientHeight/(box.height+64))
  tx = svg.clientWidth/2-(box.x+box.width/2)*scale
  ty = svg.clientHeight/2-(box.y+box.height/2)*scale
  transform()
 }
 svg.onwheel = e => {
  e.preventDefault()
  const r = svg.getBoundingClientRect()
  zoom(e.deltaY<0?1.14:1/1.14,e.clientX-r.left,e.clientY-r.top)
 }
 function element(tag,parent,attrs={}) {
  const item = document.createElementNS(svg.namespaceURI,tag)
  for (const [k,v] of Object.entries(attrs)) item.setAttribute(k,v)
  parent.append(item)
  return item
 }
 function choose(n) {
  focus = n
  search.value = ''
  if (local) drawGraph()
  else highlight()
 }
 function details() {
  info.replaceChildren()
  function line(tag,text) {
   const item = document.createElement(tag)
   item.textContent = text
   info.append(item)
  }
  function list(title,items) {
   line('h4',title+' · '+items.size)
   for (const n of items) button(n.title,()=>choose(n),info).title=n.name
  }
  line('strong',focus.title)
  line('small',focus.name)
  button(tr('打开课文','Open lesson'),async()=>{
   dialog.close()
   if (focus.name !== doc.name) try { await openDoc(focus.name) } catch(e) { notify(e.message) }
  },info).className='kg-open'

  list(tr('反向链接','Backlinks'),focus.incoming)
  list(tr('指向','Outgoing'),focus.outgoing)
  line('p',tr('悬停查看直接关联，点击查看链接，拖动节点或画布，滚轮缩放。虚线连接章节。','Hover to preview neighbors. Click to inspect links. Drag nodes or pan, scroll to zoom. Dashed lines show sections.'))
  line('small',tr('在正文中使用 [[课文名]] 或 [标题](路径.md) 建立连接。','Link lessons with [[Title]] or [Title](path.md).'))
 }
 let nodes, edges, hovered
 // Preview visible edges only, independently of selection and search.
 function preview(node) {
  if (hovered === node) return
  hovered = node
  layer.toggleAttribute('data-preview', !!node)
  const adjacent = new Set()
  for (const {a,b,line} of edges) {
   const linked = a === node || b === node
   line.toggleAttribute('data-linked', linked)
   if (linked) adjacent.add(a === node ? b : a)
  }
  for (const n of nodes) {
   n.g.toggleAttribute('data-center', n === node)
   n.g.toggleAttribute('data-linked', adjacent.has(n))
  }
 }
 svg.onpointerleave = () => preview(null)

 function highlight() {
  for (const n of nodes) n.g.setAttribute('class',n===focus?'selected':n.owner?'section':focus.neighbors.has(n)?'neighbor':'')
  for (const {a,b,line} of edges) line.classList.toggle('active',a===focus||b===focus)
  details()
 }
 function position() {
  for (const n of nodes) n.g.setAttribute('transform','translate('+n.x+' '+n.y+')')
  for (const {a,b,line} of edges) {
   line.setAttribute('x1',a.x); line.setAttribute('y1',a.y)
   line.setAttribute('x2',b.x); line.setAttribute('y2',b.y)
  }
 }
 function drawGraph() {
  mode.textContent = local?tr('显示全局','Show all'):tr('仅看相邻','Local graph')
  hovered = null
  layer.removeAttribute('data-preview')
  layer.replaceChildren()
  const visible = local ? new Set([focus,...focus.neighbors]) : new Set(files.values())
  nodes = [...visible]
  edges = []
  for (const a of visible) {
   for (const b of a.outgoing) if (visible.has(b) && (!b.outgoing.has(a)||a.name<b.name))
    edges.push({a,b,line:element('line',layer)})
   if (sections.checked) for (const title of a.sections) {
    const b = {title,owner:a}
    nodes.push(b)
    edges.push({a,b,line:element('line',layer,{'stroke-dasharray':'4 5'})})
   }
  }
  nodes.forEach((n,i)=>{
   const g = n.g = element('g',layer)
   g.nodeData = n
   g.onpointerenter = e => { if (!drag && e.pointerType !== 'touch') preview(n) }
   g.onpointerleave = () => { if (hovered === n) preview(null) }
   const r = 75*Math.sqrt(i)
   n.x = r*Math.cos(i*2.4); n.y = r*Math.sin(i*2.4)
   const size = n.owner?5:10+Math.min(12,Math.sqrt(n.neighbors.size)*3)
   element('circle',g,{r:size})
   element('title',g).textContent = n.title+(n.name?'\n'+n.name:'')
   element('text',g,{y:size+17,'text-anchor':'middle'}).textContent = n.title.length>16?n.title.slice(0,15)+'…':n.title
  })
  // Relax springs with a spatial grid for short-range repulsion.
  for (let step=0;step<90;step++) {
   const grid = new Map()
   for (const n of nodes) {
    const x=Math.floor(n.x/180), y=Math.floor(n.y/180)
    for(let i=x-1;i<=x+1;i++) for(let j=y-1;j<=y+1;j++)
     for(const b of grid.get(i+','+j)||[]) {
      const dx=n.x-b.x, dy=n.y-b.y, d=Math.hypot(dx,dy)||1
      const push=Math.max(0,(Math.abs(dy)<55?175:100)-d)*.19/d
      n.x+=dx*push; n.y+=dy*push; b.x-=dx*push; b.y-=dy*push
     }
    const k=x+','+y
    if(!grid.has(k)) grid.set(k,[])
    grid.get(k).push(n)
   }
   for(const {a,b} of edges) {
    const dx=b.x-a.x,dy=b.y-a.y
    const pull=(1-(b.owner?100:155)/(Math.hypot(dx,dy)||1))*.065
    a.x+=dx*pull; a.y+=dy*pull; b.x-=dx*pull; b.y-=dy*pull
   }
  }
  position(); highlight(); fit()
  if(search.value) search.oninput()
 }
 svg.onpointerdown = e => {
  if(e.button!==0) return
  svg.setPointerCapture(e.pointerId)
  drag={x:e.clientX,y:e.clientY,n:e.target.closest('g')?.nodeData}
 }
 svg.onpointermove = e => {
  if(!drag) return
  const dx=e.clientX-drag.x,dy=e.clientY-drag.y
  if(!drag.moved && Math.hypot(dx,dy)<4) return
  drag.moved=true; drag.x=e.clientX; drag.y=e.clientY
  if(drag.n) { drag.n.x+=dx/scale; drag.n.y+=dy/scale; position() }
  else { tx+=dx; ty+=dy; transform() }
 }
 svg.onpointerup = () => {
  if(drag?.n && !drag.moved) choose(drag.n.owner||drag.n)
  drag=null
 }
 svg.onpointercancel = () => { drag=null }
 search.oninput = () => {
  const q=search.value.trim().toLowerCase()
  if(!q) { highlight(); return }
  info.replaceChildren()
  for(const n of nodes) {
   const match=(n.title+' '+(n.name||'')).toLowerCase().includes(q)
   n.g.classList.toggle('dim',!match)
   if(match) button(n.title+' · '+(n.owner||n).name,()=>choose(n.owner||n),info)
  }
  if(!info.childElementCount) info.textContent=tr('当前视图无匹配','No matches in this view')
 }
 sections.onchange=drawGraph
 drawGraph()
 const observer=new ResizeObserver(fit)
 observer.observe(svg)
 dialog.addEventListener('close',()=>observer.disconnect())
 search.focus()
}

// Resolve only names returned by the active workspace. Never navigate to a raw wiki path.
function readerLinks(lesson) {
 const files = new Map(), aliases = new Map()
 for (const name of lesson.files) {
  files.set(name,name)
  const stem = name.split('/').pop().slice(0,-3).toLowerCase()
  aliases.set(stem,aliases.has(stem) ? null : name)
 }
 function bind(a,target,raw) {
  a.className = 'lesson-link'
  a.title = target
  a.href = '#'
  a.onclick = async event => {
   event.preventDefault()
   if (editing || restoring) return
   const hash = raw.indexOf('#')
   if (target !== doc.name) {
    try { await openDoc(target) } catch (e) { notify(e.message); return }
    if (doc.name !== target) return
   } else rememberJump()
   if (hash < 0) { scrollTo(0,0); return }
   let heading = raw.slice(hash+1)
   try { heading = decodeURIComponent(heading) } catch {}
   const h = [...book.querySelectorAll('h1,h2,h3,h4,h5,h6')].find(el => el.textContent.trim() === heading)
   if (h) h.scrollIntoView({block:'center'})
  }
 }
 return box => {
  for (const a of box.querySelectorAll('a[href]')) {
   const raw = a.getAttribute('href')
   if (!/\.md(?:[?#]|$)/i.test(raw)) continue
   const target = resolveLesson(lesson.name,raw,false,files,aliases)
   if (target) bind(a,target,raw)
  }
  const walker = document.createTreeWalker(box,NodeFilter.SHOW_TEXT)
  const texts = []
  while (walker.nextNode()) {
   const t = walker.currentNode
   if (t.data.includes('[[') && !t.parentElement.closest('code,pre,a,button,textarea,.katex,svg,math')) texts.push(t)
  }
  for (const t of texts) {
   const frag = document.createDocumentFragment()
   let start = 0
   for (const m of t.data.matchAll(/(?<!!)\[\[([^\]|\n]+)(?:\|([^\]\n]*))?\]\]/g)) {
    const raw = m[1].trim()
    const target = resolveLesson(lesson.name,raw,true,files,aliases)
    if (!target) continue
    const a = document.createElement('a')
    a.textContent = m[2]?.trim() || raw.split('/').pop().replace(/\.md(?=#|$)/i,'')
    bind(a,target,raw)
    frag.append(t.data.slice(start,m.index),a)
    start = m.index+m[0].length
   }
   if (start) {
    frag.append(t.data.slice(start))
    t.replaceWith(frag)
   }
  }
 }
}
