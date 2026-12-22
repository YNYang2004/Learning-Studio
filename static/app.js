const el = id => document.getElementById(id)
for (let id of ['nav', 'side', 'book', 'quote', 'draft', 'reply', 'historyList', 'depth', 'actions', 'pop', 'paper']) {
 window[id] = el(id)
}

let toastTimer
function notify(msg, ms = 3400, actionLabel = '', actionFn = null) {
 const box = el('toast')
 if (!box) return alert(msg)
 box.replaceChildren(document.createTextNode(msg))
 if (actionLabel && actionFn) {
  const b = document.createElement('button')
  b.className = 'toast-action'
  b.textContent = actionLabel
  b.onclick = () => { box.hidden = true; actionFn() }
  box.append(b)
 }
 box.hidden = false
 clearTimeout(toastTimer)
 toastTimer = setTimeout(() => { box.hidden = true }, ms)
}

let doc, anchor = '', parentID = '', state = null, selected = '', editing = false
const tabWorkspace = new URLSearchParams(location.search).get('folder') || ''

async function api(op, args = {}) {
 let r = await fetch('/api', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ op, workspace: doc?.workspace || tabWorkspace || undefined, name: doc?.name, rev: doc?.rev, ...args })
 })
 let data = await r.json()
 if (data.error) { alert(data.error); throw Error(data.error) }
 return data
}

async function choose() {
 if (editing || draft.querySelector('.uploading') || (draft.value && !saveDraft())) return notify('请先完成编辑或保存草稿')
 await bookmark()
 let r = await api('choose')
 if (r.reload) location.replace('/?folder=' + encodeURIComponent(r.folder || ''))
}

function button(label, fn, node) {
 let b = document.createElement('button')
 b.textContent = label
 b.onclick = fn
 node.append(b)
 return b
}

let source = null, selectionBlock = null
function describeBlock(node) {
 let list = sections(), i = list.indexOf(node)
 if (i < 0) return null
 return { i, key: node.dataset.block, prev: list[i - 1]?.dataset.block, next: list[i + 1]?.dataset.block }
}

function findBlock(r) {
 const blocks = sections(), src = r.source
 let matches = src ? blocks.filter(b => b.dataset.block === src.key) : []
 if (!matches.length && r.anchor) matches = blocks.filter(b => b.textContent.includes(r.anchor))
 if (matches.length === 1) return matches[0]
 if (!src || !matches.length) return null
 let ranks = matches
  .map(b => { let d = describeBlock(b); return [b, Number(d.prev === src.prev) + Number(d.next === src.next)] })
  .sort((a, b) => b[1] - a[1])
 if (ranks[0][1] > ranks[1][1]) return ranks[0][0]
 return matches.find(b => blocks.indexOf(b) === src.i && b.dataset.block === src.key)
}

const composer = el('composer')
let inlineAfter = ''
function placeComposer() {
 const ref = inlineAfter && el(inlineAfter)
 if (ref) ref.after(composer)
 else reply.before(composer)
 quote.hidden = !!ref
}

function showThought(open) {
 if (!open && !draft.value && !anchor) inlineAfter = ''
 placeComposer()
 el('composer').hidden = !open
 const btn = el('newThought')
 btn.setAttribute('aria-expanded', String(open))
 btn.textContent = open ? '收起' : draft.value || anchor ? '继续编辑' : '＋ 新建思考'
 if (open) {
  showSide()
  draft.focus({ preventScroll: true })
  if (inlineAfter) composer.scrollIntoView({ block: 'nearest' })
  else side.scrollTop = 0
 }
}

function toggleThought() { showThought(el('composer').hidden) }

function focusAt(t, id = '', st = null, node = null, after = id) {
 if (draft.value && (t !== anchor || after !== inlineAfter)) {
  showThought(true)
  return notify('请先保存或删除当前草稿，再切换引用')
 }
 inlineAfter = after
 showThought(true)
 source = describeBlock(node)
 anchor = t
 parentID = id
 state = st
 attachments(quote, t + (st ? ' · ' + JSON.stringify(st) : ''))
 draft.focus()
}

function discardDraft() {
 if (draft.value && !confirm('删除未保存的草稿并清除当前引用？已保存的记录不受影响。')) return
 draft.value = ''
 anchor = parentID = selected = ''
 state = null
 source = null
 showThought(false)
 quote.textContent = '选中正文即可提问'
 pop.hidden = true
 getSelection().removeAllRanges()
}

function pick() {
 pop.hidden = true
 if (draft.value) { showThought(true); return false }
 focusAt(selected, '', null, selectionBlock)
 if (pendingSlices.length) source = { ...pendingSlices[0], slices: pendingSlices }
 return true
}

document.onmouseup = e => {
 if (pop.contains(e.target) || e.target.closest('#tipCard,.tip')) return
 pop.hidden = true
 selected = getSelection().toString()
 if (selected.trim() && book.contains(e.target) && !editing) {
  const start = getSelection().getRangeAt(0).startContainer
  pendingSlices = captureSlices(getSelection().getRangeAt(0))
  selectionBlock = (start.nodeType === 1 ? start : start.parentElement)?.closest('section')
  pop.style.left = Math.min(e.clientX, innerWidth - 290) + 'px'
  pop.style.top = Math.min(e.clientY + 8, innerHeight - 70) + 'px'
  pop.hidden = false
 }
}

function asset(path) {
 const base = '/asset/' + doc.name.split('/').slice(0, -1).concat(path).join('/')
 return doc?.workspace && doc.workspace !== 'pdf' ? base + '?ws=' + encodeURIComponent(doc.workspace) : base
}

function protectMath(text) {
 const math = []
 const md = text.replace(
  /(^|\n)(`{3,}|~{3,})[^\n]*\n[\s\S]*?\n\2[ \t]*(?=\n|$)|`[^`\n]+`|\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|(?<!\\)\$(?!\s)(?:\\.|[^$\\\n])+(?<!\s)\$/g,
  m => {
   if (m.startsWith('`') || m.startsWith('~') || m.startsWith('\n`') || m.startsWith('\n~')) return m
   math.push(m)
   return 'LSMATH' + (math.length - 1) + 'END'
  }
 )
 return [md, math]
}

function restoreMath(box, math) {
 if (!math.length) return
 const walk = document.createTreeWalker(box, NodeFilter.SHOW_TEXT)
 let node
 while (node = walk.nextNode()) node.data = node.data.replace(/LSMATH(\d+)END/g, (m, i) => math[i] ?? m)
}

function markup(box, text) {
 const [md, math] = protectMath(text)
 box.innerHTML = DOMPurify.sanitize(marked.parse(md), { SANITIZE_NAMED_PROPS: true })
 for (let img of box.querySelectorAll('img')) img.src = asset(img.getAttribute('src'))
 restoreMath(box, math)
 renderMathInElement(box, {
  delimiters: [
   { left: '$$', right: '$$', display: true },
   { left: '$', right: '$', display: false },
   { left: '\\(', right: '\\)', display: false },
   { left: '\\[', right: '\\]', display: true }
  ],
  throwOnError: false
 })
}

let previous = null
async function removeRecord(r) {
 if (editing) return notify('请先完成正文编辑')
 let ids = new Set([r.id])
 for (let x of doc.records) if (ids.has(x.parent)) ids.add(x.id)
 if (!confirm('删除这条记录' + (ids.size > 1 ? '及关联的 ' + (ids.size - 1) + ' 条回答或追问' : '') + '？删除后可立即撤销。')) return
 let old = doc.rev
 doc = await api('delete', { id: r.id })
 if (doc.rev === old) return notify('删除没有生效，请重启 Learning Studio 后再试')
 previous = { old, rev: doc.rev, name: doc.name }
 if (ids.has(parentID)) { parentID = ''; inlineAfter = '' }
 reply.textContent = ''
 actions.hidden = true
 refreshRecords()
}

async function undoDelete() {
 if (editing) return notify('请先完成正文编辑')
 doc = await api('undo', { previous: previous.old })
 previous = null
 refreshRecords()
}

async function versions() {
 let data = await api('versions'), list = el('versionsList'), save = el('restoreVersion')
 list.textContent = data.items.length ? '' : '暂无历史版本'
 save.hidden = true
 el('verText').textContent = ''
 el('versionsBox').showModal()
 for (let v of data.items) button(v.date + ' · ' + v.size + ' B · ' + v.rev.slice(0, 7), async () => {
  let result = await api('preview', { previous: v.rev })
  el('verText').textContent = result.text
  save.hidden = false
  save.onclick = async () => {
   if (editing || draft.value) return notify('请先保存草稿')
   if (!confirm('整篇恢复为预览版本，包括问答记录？当前版本会保留备份。')) return
   doc = await api('undo', { previous: v.rev })
   el('versionsBox').close()
   redrawLesson()
  }
 }, list)
}

async function reloadLesson() {
 if (editing) return notify('请先保存或取消当前段落编辑，再重新加载')
 if (draft.querySelector('.uploading')) return notify('请等待截图上传完成')
 try {
  const prevBody = doc.body, prevFiles = JSON.stringify(doc.files || [])
  const next = await api('read', { name: doc.name })
  if (parentID && !next.records.some(r => r.id === parentID)) { parentID = ''; inlineAfter = '' }
  const sameBody = next.body === prevBody && JSON.stringify(next.files || []) === prevFiles
  doc = next
  el('stale').hidden = true
  if (sameBody) refreshRecords()
  else await redrawLesson()
  notify('课文已局部刷新')
 } catch { location.reload() }
}

setInterval(async () => {
 if (!doc || doc.workspace === 'pdf' || document.hidden) return
 let current = doc
 try {
  let res = await fetch('/api', {
   method: 'POST',
   headers: { 'Content-Type': 'application/json' },
   body: JSON.stringify({ op: 'revision', workspace: doc.workspace, name: doc.name })
  })
  let data = await res.json()
  if (current === doc) {
   const changed = data.rev !== doc.rev
   const filesChanged = Array.isArray(data.files) && JSON.stringify(data.files) !== JSON.stringify(doc.files || [])
   el('stale').hidden = !(changed || filesChanged)
  }
 } catch {}
}, 5000)

async function mobileImport(input) {
 const file = input.files[0]
 input.value = ''
 if (!file) return
 const data = new FormData()
 data.set('pdf', file)
 data.set('name', doc.name)
 data.set('workspace', doc.workspace)
 async function submit() { return (await fetch('/import-pdf', { method: 'POST', body: data })).json() }
 try {
  let r = await submit()
  if (r.error?.includes('16位')) {
   let key = prompt(r.error)
   if (!key) return
   data.set('key', key)
   r = await submit()
  }
  if (r.error) throw Error(r.error)
  const summary = r.duplicate
   ? '已导入过此平板批注文件'
   : '已归档平板批注：标准批注 ' + r.marks + ' 条，疑似笔迹页 ' + (r.diff.join(', ') || '无') + (r.changed ? '，课文已更新请核对快照' : '')
  notify(summary, 7000, '立即审阅', () => openReviews(r.folder))
 } catch (e) { notify('导回失败：' + e.message, 5000) }
}

async function exportPdf(btn) {
 if (editing) return notify('请先保存正文')
 btn.disabled = true
 btn.textContent = '正在生成…'
 try {
  let filename = doc.name.split('/').pop().replace(/\.md$/i, '.pdf')
  let r = await fetch('/api', {
   method: 'POST',
   headers: { 'Content-Type': 'application/json' },
   body: JSON.stringify({ op: 'pdf', workspace: doc.workspace, name: doc.name, rev: doc.rev, opened: [...book.querySelectorAll('details')].map(d => d.open) })
  })
  if (!r.ok) throw Error((await r.json()).error)
  if (!r.headers.get('Content-Type').includes('application/pdf')) throw Error('请重启 Learning Studio 加载新版服务')
  let a = document.createElement('a')
  a.download = filename
  a.href = URL.createObjectURL(await r.blob())
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 60000)
  notify('PDF 已导出：' + filename)
 } catch (e) { alert('导出失败：' + e.message) }
 finally { btn.disabled = false; btn.textContent = '导出 PDF' }
}

async function redrawLesson() {
 const position = locationSnapshot()
 const opened = [...book.querySelectorAll('details')].map(node => node.open)
 draw(true)
 book.querySelectorAll('details').forEach((node, i) => node.open = opened[i] ?? node.open)
 const current = doc
 await Promise.all([...book.querySelectorAll('img')].map(img => img.decode().catch(() => {})))
 if (current === doc) position.restore()
}

function isMapFile(f) { return /^00[-_ ]|课程地图|course-map/i.test(f.split('/').pop()) }

function updateNavBadges() {
 const badges = doc?.badges || {}
 for (const btn of nav.querySelectorAll('button.nav-lesson')) {
  const f = btn.dataset.lesson
  const wrap = btn.querySelector('.nav-badges')
  if (!wrap) continue
  wrap.replaceChildren()
  if (isMapFile(f)) { const m = document.createElement('span'); m.className = 'badge-map'; m.textContent = '地图'; wrap.append(m) }
  const b = badges[f]
  if (b?.unanswered) { const q = document.createElement('span'); q.className = 'badge-q'; q.title = '待答问题'; q.textContent = '待答 ' + b.unanswered; wrap.append(q) }
  if (b?.pending) { const a = document.createElement('span'); a.className = 'badge-a'; a.title = '待确认回答'; a.textContent = '待确认 ' + b.pending; wrap.append(a) }
  wrap.hidden = !wrap.childElementCount
 }
}

function draw(preserve = false) {
 const old = [...book.children]
 const frames = preserve ? [...book.querySelectorAll('iframe')] : []
 delete book.dataset.exercise
 nav.innerHTML = '<b>课程目录</b>'
 nav.title = doc.workspace
 button('学习中心 · 搜索', openLibrary, nav)
 button('知识图谱', openKnowledgeGraph, nav).id = 'openGraph'
 nav.append(preferences)
 const ordered = [...doc.files.filter(isMapFile), ...doc.files.filter(f => !isMapFile(f))]
 for (let f of ordered) {
  const btn = button('', () => openDoc(f), nav)
  btn.className = 'nav-lesson' + (isMapFile(f) ? ' nav-map' : '') + (f === doc.name ? ' nav-active' : '')
  btn.dataset.lesson = f
  const title = document.createElement('span'); title.className = 'nav-title'; title.textContent = f.replace(/\.md$/i, '')
  const wrap = document.createElement('span'); wrap.className = 'nav-badges'; wrap.hidden = true
  btn.append(title, wrap)
 }
 updateNavBadges()
 nav.append(document.createElement('hr'))
 const linkLesson = readerLinks(doc)
 const linkPDF = pdfLinker(doc)
 let pos = 0
 for (let tok of marked.lexer(doc.body.replaceAll('\r\n', '\n'))) {
  let start = pos; pos += tok.raw.length; let end = pos
  if (!tok.raw.trim()) continue
  let box = document.createElement('section')
  book.append(box)
  box.dataset.block = tok.raw.trim().slice(0, 320)
  let match = tok.raw.match(/^:::([123]) (.+)\n([\s\S]+)/)
  if (match) {
   let d = document.createElement('details'); d.dataset.level = match[1]
   let sum = document.createElement('summary'); sum.textContent = match[2]; d.append(sum)
   let inner = document.createElement('div'); markup(inner, match[3]); d.append(inner)
   box.append(d)
  } else markup(box, tok.raw)
  linkPDF(box)
  linkLesson(box)
  let h = box.querySelector('h2')
  if (h && book.dataset.exercise) { let area = document.createElement('div'); area.className = 'space'; box.before(area); delete book.dataset.exercise }
  if (h) button(h.textContent, () => { rememberJump(); box.scrollIntoView(); if (narrow.matches) nav.hidden = true }, nav)
  for (let a of box.querySelectorAll('a')) {
   let href = a.getAttribute('href') || ''
   if (!href.endsWith('.html') || href.includes(':')) continue
   a.href = asset(href); a.target = '_blank'
   const i = frames.findIndex(f => f.src === a.href)
   if (i >= 0 && a.parentNode.moveBefore) { a.parentNode.moveBefore(frames.splice(i, 1)[0], a.nextSibling); continue }
   let frame = document.createElement('iframe'); frame.sandbox = 'allow-scripts'; frame.src = a.href; a.after(frame)
  }
  button('编辑', () => {
   if (editing) return
   if (doc.body.replaceAll('\r\n', '\n').slice(start, end) !== tok.raw) return alert('段落位置已变化，请使用外部编辑器')
   editing = true
   let t = document.createElement('textarea'); t.rows = 7; t.value = tok.raw
   let previewBox = document.createElement('div'); previewBox.className = 'edit-preview'; previewBox.hidden = true
   let renderPrev = () => { if (!previewBox.hidden) markup(previewBox, t.value) }
   t.addEventListener('input', renderPrev)
   for (const child of box.children) child.hidden = true
   box.append(t, previewBox)
   const doSave = async () => {
    let s = doc.body.replaceAll('\r\n', '\n')
    doc = await api('edit', { body: s.slice(0, start) + t.value + s.slice(end) })
    editing = false
    await redrawLesson()
    notify('段落已保存')
   }
   const doCancel = () => { editing = false; redrawLesson() }
   t.addEventListener('keydown', e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') { e.preventDefault(); doSave() }
    else if (e.key === 'Escape') { e.preventDefault(); doCancel() }
   })
   button('保存', doSave, box)
   button('取消', doCancel, box)
   const prevBtn = button('实时预览', () => {
    previewBox.hidden = !previewBox.hidden
    prevBtn.textContent = previewBox.hidden ? '实时预览' : '隐藏预览'
    renderPrev()
   }, box)
   t.focus()
  }, box).className = 'edit'
  if (/^## .*练习/.test(tok.raw)) book.dataset.exercise = '1'
 }
 if (book.dataset.exercise) { let a = document.createElement('div'); a.className = 'space'; book.append(a) }
 old.forEach(node => node.remove())
 drawRecords()
 depth.onchange()
}

function refreshRecords() {
 const top = side.scrollTop
 for (const mark of book.querySelectorAll('.thought-mark[data-record]')) {
  mark.replaceWith(...mark.childNodes)
 }
 drawRecords()
 updateNavBadges()
 side.scrollTop = top
}

function drawRecords() {
 historyList.replaceChildren()
 el('undoBtn').hidden = !(previous && previous.name === doc.name && previous.rev === doc.rev)
 for (let r of doc.records) {
  let div = document.createElement('div'); div.className = 'entry'; div.id = r.id
  function part(where, cls, text) {
   let item = document.createElement('div'); item.className = cls; item.textContent = text; where.append(item); return item
  }
  part(div, 'record-time', r.time)
  if (r.anchor && !r.parent) {
   const ref = part(div, 'record-ref', '')
   part(ref, 'record-label', r.parent ? '引用上文' : '引用内容')
   attachments(part(ref, 'record-origin', ''), r.anchor)
  }
  part(div, 'record-title', ({ Q: '我的问题', A: 'AI 回答', N: '我的笔记' })[r.kind])
  const content = part(div, 'record-body', '')
  if (r.kind === 'A') answerView(content, r.text); else attachments(content, r.text)
  if (r.state) part(div, 'record-ref', JSON.stringify(r.state))
  let target = findBlock(r)
  if (!target && r.source?.slices) target = findBlock({ source: r.source, anchor: r.source.text })
  if (target && r.kind != 'A') {
   const markedText = markRecord(r, target)
   button('回到原文', () => {
    rememberJump()
    if (narrow.matches) side.hidden = true
    target.querySelectorAll('details').forEach(d => d.open = true);
    (markedText || target).scrollIntoView({ block: 'center' });
    (markedText || target).animate([{ background: '#fff0b8' }, { background: 'transparent' }], 1800)
   }, div)
  }
  historyList.append(div)
  button('删除', () => removeRecord(r), div)
  button('追问', () => focusAt(r.text, r.id, r.state), div)
 }
 arrangeThreads()
 placeComposer()
 paper.textContent = '自由思考区\n\n\n\n\n' + doc.records.map(r => r.anchor + '\n' + r.text).join('\n\n')
}

depth.onchange = () => book.querySelectorAll('details').forEach(d => d.open = Number(d.dataset.level) <= depth.selectedIndex + 1)
el('expand').onclick = () => { depth.selectedIndex = 2; depth.onchange() }
history.scrollRestoration = 'manual'
let restoring = false, timer
function sections() { return [...book.children].filter(x => x.tagName === 'SECTION') }
function keyOf(node) { return node.textContent.replace(/编辑|◉/g, '').trim().slice(0, 90) }

function bookmark() {
 clearTimeout(timer)
 if (!doc || editing || restoring || doc.workspace === 'pdf') return
 let blocks = sections(), line = document.querySelector('header').getBoundingClientRect().bottom
 let index = blocks.findIndex(b => b.getBoundingClientRect().bottom > line)
 let node = blocks[index]
 let position = {
  y: scrollY, side: side.scrollTop, nav: nav.scrollTop, index,
  key: node ? keyOf(node) : '', offset: node ? node.getBoundingClientRect().top - line : 0,
  depth: depth.selectedIndex, open: [...book.querySelectorAll('details')].map(d => d.open)
 }
 return fetch('/api', {
  method: 'POST', keepalive: true, headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ op: 'position', workspace: doc.workspace, name: doc.name, position })
 }).catch(() => {})
}

function schedule() { if (!restoring) { clearTimeout(timer); timer = setTimeout(bookmark, 350) } }
addEventListener('scroll', schedule, { passive: true })
addEventListener('pagehide', bookmark)
for (const pane of [side, nav]) pane.addEventListener('scroll', schedule, { passive: true })
document.addEventListener('visibilitychange', () => { if (document.hidden) bookmark() })
depth.addEventListener('change', schedule)
book.addEventListener('toggle', schedule, true)

async function resumePage() {
 let p = doc.position
 if (p) {
  depth.selectedIndex = p.depth
  book.querySelectorAll('details').forEach((d, i) => d.open = p.open[i] ?? d.open)
 }
 await Promise.all([document.fonts.ready, ...[...book.querySelectorAll('img')].map(i => i.decode().catch(() => {}))])
 let y = p?.y || 0
 if (y && p.key) {
  let blocks = sections(), node = blocks[p.index]
  if (!node || keyOf(node) !== p.key) node = blocks.find(b => keyOf(b) === p.key)
  if (node) y = scrollY + node.getBoundingClientRect().top - document.querySelector('header').getBoundingClientRect().bottom - p.offset
 }
 scrollTo(0, y)
 side.scrollTop = p?.side || 0
 nav.scrollTop = p?.nav || 0
 restoring = false
}

async function openDoc(name, back = false) {
 if (restoring || editing || draft.querySelector('.uploading')) return notify('请先完成编辑或等待页面加载')
 if (draft.value && !saveDraft()) return notify('草稿无法自动保存，请先保存提问或笔记')
 if (!back && name !== doc?.name) rememberJump()
 await bookmark()
 restoring = true
 try { doc = await api('read', { name }) } catch (e) { restoring = false; throw e }
 draftObserver.disconnect()
 draft.value = ''; inlineAfter = anchor = parentID = ''; state = null; source = null
 actions.hidden = true; reply.textContent = ''; showThought(false)
 quote.textContent = '选中正文即可提问'; panel.hidden = true
 draw()
 if (narrow.matches) nav.hidden = true
 await resumePage()
 restoreDraft()
 observeDraft()
}

async function record(kind) {
 if (editing) return
 if (draft.querySelector('.uploading')) return notify('请等待截图上传完成')
 let text = draft.value
 if (!text.trim()) return
 doc = await api('add', { kind, text, anchor, parent: parentID, state, source })
 if (draft.value === text) { draft.value = ''; discardDraft() }
 refreshRecords()
 return doc.records.at(-1)
}

async function instant(quick) {
 const withImages = !quick && !!draft.querySelector('.attachment') && confirm('将本次问题中的截图一并交给本机视觉模型？取消则只发送文字。')
 let orig = doc.name, blockNode = findBlock({ source, anchor }), ctxText = blockNode ? blockNode.textContent.replace(/编辑|◉/g, '').trim().slice(0, 1500) : ''
 let q = quick ? null : await record('Q')
 if (!quick && !q) return
 let context = q?.anchor ?? anchor
 actions.hidden = true
 reply.textContent = '正在查询本地模型…'
 try {
  const res = await fetch('/ask-stream', {
   method: 'POST',
   headers: { 'Content-Type': 'application/json' },
   body: JSON.stringify({ workspace: doc.workspace, name: doc.name, withImages, anchor: context, context: ctxText, text: q?.text || '用两句话解释这个术语' })
  })
  if (!res.ok || !res.body) throw Error('stream unavailable')
  const reader = res.body.getReader(), decoder = new TextDecoder()
  let buf = '', acc = '', finalAns = null, lastDraw = 0
  while (true) {
   const { done, value } = await reader.read()
   if (done) break
   buf += decoder.decode(value, { stream: true })
   let idx
   while ((idx = buf.indexOf('\n\n')) >= 0) {
    const line = buf.slice(0, idx).trim(); buf = buf.slice(idx + 2)
    if (!line.startsWith('data:')) continue
    const evt = JSON.parse(line.slice(5).trim())
    if (evt.error) throw Error(evt.error)
    if (evt.delta) {
     acc += evt.delta
     if (orig === doc.name && Date.now() - lastDraw > 60) { answerView(reply, acc); lastDraw = Date.now() }
    }
    if (evt.done) finalAns = evt.answer ?? acc
   }
  }
  const answer = finalAns ?? acc
  if (orig !== doc.name || !answer) return
  if (quick) { reply.dataset.raw = answer; answerView(reply, answer); actions.hidden = false }
  if (q) { doc = await api('add', { kind: 'A', text: answer, anchor: q.anchor, parent: q.id }); reply.textContent = ''; actions.hidden = true; refreshRecords() }
 } catch { reply.textContent = quick ? '暂时无法解释' : '问题已保留，请稍后查看收件箱' }
}

function follow() { focusAt(reply.dataset.raw || reply.textContent, '', null, null, 'actions') }

onmessage = e => {
 if ([...book.querySelectorAll('iframe')].some(f => f.contentWindow === e.source) && e.data.type === 'snapshot') {
  focusAt('实验快照', '', e.data.state, [...book.querySelectorAll('iframe')].find(f => f.contentWindow === e.source).closest('section'))
 }
}
