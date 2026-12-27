/* Offline PDF.js viewer with split/full reading, text highlight, box crop, and companion Markdown notes. */
(function () {
 const PDFJS_MODULE = '/static/pdfjs/pdf.min.mjs'
 const PDFJS_WORKER = '/static/pdfjs/pdf.worker.min.mjs'
 const CMAP_URL = '/static/pdfjs/cmaps/'
 const STD_FONT_URL = '/static/pdfjs/standard_fonts/'
 const MAX_RENDERED_PAGES = 14
 const RENDER_DPI_CAP = 2.25

 let pdfjsPromise = null
 async function loadPdfJs() {
  if (!pdfjsPromise) {
   pdfjsPromise = import(PDFJS_MODULE).then(mod => {
    mod.GlobalWorkerOptions.workerSrc = PDFJS_WORKER
    return mod
   })
  }
  return pdfjsPromise
 }

 const stage = document.getElementById('stage')
 const pdfPane = document.getElementById('pdfPane')
 const pdfSplitter = document.getElementById('pdfSplitter')
 const pdfTitle = document.getElementById('pdfTitle')
 const pdfNoteHint = document.getElementById('pdfNoteHint')
 const pdfScroll = document.getElementById('pdfScroll')
 const pdfPages = document.getElementById('pdfPages')
 const pdfPageInput = document.getElementById('pdfPageInput')
 const pdfPageTotal = document.getElementById('pdfPageTotal')
 const pdfPrev = document.getElementById('pdfPrev')
 const pdfNext = document.getElementById('pdfNext')
 const pdfZoomOut = document.getElementById('pdfZoomOut')
 const pdfZoomIn = document.getElementById('pdfZoomIn')
 const pdfFitWidth = document.getElementById('pdfFitWidth')
 const pdfSelectModeBtn = document.getElementById('pdfSelectMode')
 const pdfCropModeBtn = document.getElementById('pdfCropMode')
 const pdfToggleView = document.getElementById('pdfToggleView')
 const pdfExternalLink = document.getElementById('pdfExternalLink')
 const pdfClose = document.getElementById('pdfClose')
 const pdfPop = document.getElementById('pdfPop')
 const targetBar = document.getElementById('thoughtTargetBar')
 const targetPdfBtn = document.getElementById('targetPdfBtn')
 const targetLessonBtn = document.getElementById('targetLessonBtn')

 const state = {
  open: false,
  mode: 'split', // 'split' | 'full'
  target: 'lesson', // 'lesson' | 'pdf'
  pdf: '',
  workspace: '',
  pdfDoc: null,
  pageCount: 0,
  baseWidths: [],
  baseHeights: [],
  scale: 1,
  fitWidth: true,
  currentPage: 1,
  cropMode: false,
  noteDoc: null,
  noteExists: false,
  noteName: '',
  rendered: new Map(), // pageNum -> { task, textLayer, canvas, text, lastUsed }
  pendingPick: null,
  contextText: '',
  loadSeq: 0,
  io: null,
  saveTimer: null,
  flashTarget: null,
  splitLeftPct: 46,
 }

 try {
  const savedSplit = Number(localStorage.getItem('ls.pdf.splitLeft'))
  if (savedSplit >= 22 && savedSplit <= 75) state.splitLeftPct = savedSplit
 } catch {}

 function pdfPrefsKey(ws, name) {
  return 'ls.pdf.view.' + JSON.stringify([ws, name])
 }

 function loadPdfPrefs(ws, name) {
  try {
   return JSON.parse(localStorage.getItem(pdfPrefsKey(ws, name)) || 'null')
  } catch { return null }
 }

 function savePdfPrefs() {
  if (!state.open || !state.pdf || !state.workspace) return
  try {
   localStorage.setItem(pdfPrefsKey(state.workspace, state.pdf), JSON.stringify({
    page: state.currentPage,
    scale: Number(state.scale.toFixed(3)),
    fitWidth: state.fitWidth,
   }))
  } catch {}
 }

 function schedulePdfPrefs() {
  clearTimeout(state.saveTimer)
  state.saveTimer = setTimeout(savePdfPrefs, 350)
 }

 function isOpen() { return state.open }
 function isPdfTarget() { return state.open && state.target === 'pdf' && !!state.noteDoc }
 function getNoteDoc() { return state.noteDoc }
 function getContextText() { return state.contextText || '' }

 function setNoteDoc(next) {
  if (!next) return
  state.noteDoc = { ...next, exists: true }
  state.noteExists = true
  state.noteName = next.name
  if (typeof doc !== 'undefined' && doc && next.name === doc.name) {
   doc = next
  }
  updateTargetUI()
  renderAllMarks()
 }

 function updateTargetUI() {
  if (!state.open) {
   targetBar.hidden = true
   return
  }
  targetBar.hidden = false
  const pdfLabel = (typeof uiLang !== 'undefined' && uiLang === 'en' ? 'PDF Notes' : 'PDF 笔记') + ' · ' + state.pdf.replace(/\.pdf$/i, '')
  const lessonLabel = (typeof uiLang !== 'undefined' && uiLang === 'en' ? 'Lesson' : '课文') + ' · ' + (doc?.name ? doc.name.split('/').pop().replace(/\.md$/i, '') : '')
  targetPdfBtn.textContent = pdfLabel
  targetPdfBtn.title = state.noteName
  targetLessonBtn.textContent = lessonLabel
  targetLessonBtn.title = doc?.name || ''
  targetLessonBtn.hidden = state.mode === 'full'
  targetPdfBtn.classList.toggle('active', state.target === 'pdf')
  targetLessonBtn.classList.toggle('active', state.target === 'lesson')
  pdfNoteHint.textContent = state.noteExists ? state.noteName : (typeof uiLang !== 'undefined' && uiLang === 'en' ? 'Auto note on ask' : '提问时自动建笔记')
  pdfNoteHint.title = state.noteName
 }

 function switchThoughtTarget(nextTarget, opts = {}) {
  if (!state.open) return
  if (nextTarget === 'lesson' && state.mode === 'full') return
  if (state.target === nextTarget && !opts.force) return
  if (!opts.skipDraftCheck && typeof draft !== 'undefined' && draft.value && typeof saveDraft === 'function') {
   saveDraft()
  }
  state.target = nextTarget
  updateTargetUI()
  if (typeof syncSideForActiveTarget === 'function') syncSideForActiveTarget()
 }

 targetPdfBtn.onclick = () => switchThoughtTarget('pdf')
 targetLessonBtn.onclick = () => switchThoughtTarget('lesson')

 function applyStageMode() {
  stage.classList.toggle('pdf-split', state.open && state.mode === 'split')
  stage.classList.toggle('pdf-full', state.open && state.mode === 'full')
  stage.style.setProperty('--split-left', state.splitLeftPct + '%')
  pdfPane.hidden = !state.open
  pdfSplitter.hidden = !(state.open && state.mode === 'split')
  const isFull = state.mode === 'full'
  pdfToggleView.textContent = isFull ? '分屏对照' : '纯 PDF'
  pdfToggleView.title = isFull ? '切回课文与 PDF 左右分屏' : '一键放大为纯 PDF 阅读'
  if (isFull && state.target !== 'pdf') {
   state.target = 'pdf'
   if (typeof syncSideForActiveTarget === 'function') syncSideForActiveTarget()
  }
  updateTargetUI()
  if (state.open && state.pdfDoc && state.fitWidth) {
   requestAnimationFrame(() => updateFitWidth(true))
  }
 }

 const lassoBtn=document.getElementById('pdfLassoMode')
 let lassoMode=false
 lassoBtn.onclick=()=>setCropMode('lasso')
 function setCropMode(active) {
  lassoMode=active==='lasso'
  lassoBtn.classList.toggle('active',lassoMode)
  state.cropMode = !!active
  pdfSelectModeBtn.classList.toggle('active', !state.cropMode)
  pdfCropModeBtn.classList.toggle('active', state.cropMode&&!lassoMode)
  pdfPages.classList.toggle('crop-mode', state.cropMode)
  clearPendingCrop()
  hidePop()
 }

 pdfSelectModeBtn.onclick = () => setCropMode(false)
 pdfCropModeBtn.onclick = () => setCropMode(true)
 pdfToggleView.onclick = () => {
  if (!state.open) return
  state.mode = state.mode === 'split' ? 'full' : 'split'
  applyStageMode()
 }

 function hidePop() {
  pdfPop.hidden = true
 }

 function clearPendingCrop() {
  for (const box of pdfPages.querySelectorAll('.pdf-crop-box')) box.remove()
  if (state.pendingPick?.mode === 'rect') state.pendingPick = null
 }

 async function loadCompanionNote(pdfName, create = false) {
  const res = await api('pdfNote', { pdf: pdfName, create })
  if (doc) {
   doc.files = res.files
   doc.badges = res.badges
   doc.understood = res.understood
   if (res.pdfSources) doc.pdfSources = res.pdfSources
   if (res.pdfLectures) doc.pdfLectures = res.pdfLectures
   if (res.pdfMeta) doc.pdfMeta = res.pdfMeta
  }
  state.noteExists = !!res.exists
  state.noteName = res.note
  state.noteDoc = res.doc
   ? { ...res.doc, workspace: doc.workspace, exists: true }
   : { name: res.note, body: '', rev: null, records: [], workspace: doc.workspace, exists: false }
  if (create && typeof renderNavList === 'function') renderNavList()
  else if (typeof updateNavBadges === 'function') updateNavBadges()
  updateTargetUI()
  return state.noteDoc
 }

 async function ensureNoteFile() {
  if (state.noteExists && state.noteDoc?.rev) return state.noteDoc
  return loadCompanionNote(state.pdf, true)
 }

 function cleanupRendered() {
  if (state.io) { state.io.disconnect(); state.io = null }
  for (const entry of state.rendered.values()) {
   try { entry.task?.cancel() } catch {}
   try { entry.textLayer?.cancel() } catch {}
  }
  state.rendered.clear()
 }

 function closePdf() {
  if (!state.open) return
  savePdfPrefs()
  clearPendingCrop()
  hidePop()
  cleanupRendered()
  if (state.pdfDoc) {
   try { state.pdfDoc.destroy() } catch {}
   state.pdfDoc = null
  }
  state.open = false
  state.pdf = ''
  state.noteDoc = null
  state.noteExists = false
  state.target = 'lesson'
  pdfPages.replaceChildren()
  applyStageMode()
  if (typeof syncSideForActiveTarget === 'function') syncSideForActiveTarget()
  if (typeof updatePdfNavActive === 'function') updatePdfNavActive()
 }

 pdfClose.onclick = () => closePdf()

 function computeFitScale() {
  const w = state.baseWidths[0] || 612
  const avail = Math.max(260, pdfScroll.clientWidth - 36)
  return Math.max(0.45, Math.min(2.6, avail / w))
 }

 function updateZoomLabel() {
  pdfFitWidth.textContent = Math.round(state.scale * 100) + '%'
 }

 function applyScaleToShells(keepPage = true) {
  const anchorPage = keepPage ? state.currentPage : 1
  const wraps = [...pdfPages.querySelectorAll('.pdf-page-wrap')]
  for (let i = 0; i < wraps.length; i++) {
   const w = Math.round((state.baseWidths[i] || 612) * state.scale)
   const h = Math.round((state.baseHeights[i] || 792) * state.scale)
   wraps[i].style.width = w + 'px'
   wraps[i].style.height = h + 'px'
   wraps[i].style.setProperty('--scale-factor', String(state.scale))
  }
  updateZoomLabel()
  for (const [pageNum, entry] of state.rendered.entries()) {
   try { entry.task?.cancel() } catch {}
   try { entry.textLayer?.cancel() } catch {}
   const wrap = pdfPages.querySelector(`.pdf-page-wrap[data-page="${pageNum}"]`)
   if (wrap) {
    wrap.querySelector('canvas')?.remove()
    wrap.querySelector('.textLayer')?.replaceChildren()
   }
  }
  state.rendered.clear()
  if (keepPage) scrollToPage(anchorPage, false)
  renderVisiblePages()
  schedulePdfPrefs()
 }

 function updateFitWidth(keepPage = true) {
  if (!state.open || !state.pdfDoc) return
  const next = computeFitScale()
  if (Math.abs(next - state.scale) < 0.015) return
  state.scale = next
  applyScaleToShells(keepPage)
 }

 function setZoom(nextScale) {
  if (!state.pdfDoc) return
  state.fitWidth = false
  state.scale = Math.max(0.45, Math.min(3.0, nextScale))
  applyScaleToShells(true)
 }

 pdfZoomOut.onclick = () => setZoom(state.scale / 1.18)
 pdfZoomIn.onclick = () => setZoom(state.scale * 1.18)
 pdfFitWidth.onclick = () => {
  state.fitWidth = true
  updateFitWidth(true)
 }

 pdfScroll.addEventListener('wheel', e => {
  if (!e.ctrlKey || !state.open) return
  e.preventDefault()
  setZoom(e.deltaY < 0 ? state.scale * 1.12 : state.scale / 1.12)
 }, { passive: false })

 function evictDistantPages() {
  if (state.rendered.size <= MAX_RENDERED_PAGES) return
  const entries = [...state.rendered.entries()].sort((a, b) => a[1].lastUsed - b[1].lastUsed)
  while (entries.length > MAX_RENDERED_PAGES) {
   const [pageNum, entry] = entries.shift()
   if (Math.abs(pageNum - state.currentPage) <= 2) continue
   try { entry.task?.cancel() } catch {}
   try { entry.textLayer?.cancel() } catch {}
   const wrap = pdfPages.querySelector(`.pdf-page-wrap[data-page="${pageNum}"]`)
   if (wrap) {
    wrap.querySelector('canvas')?.remove()
    wrap.querySelector('.textLayer')?.replaceChildren()
   }
   state.rendered.delete(pageNum)
  }
 }

 async function renderPage(pageNum) {
  if (!state.pdfDoc || state.rendered.has(pageNum)) {
   const existing = state.rendered.get(pageNum)
   if (existing) existing.lastUsed = Date.now()
   return existing
  }
  const wrap = pdfPages.querySelector(`.pdf-page-wrap[data-page="${pageNum}"]`)
  if (!wrap) return null
  const seq = state.loadSeq
  const entry = { task: null, textLayer: null, canvas: null, text: '', lastUsed: Date.now() }
  state.rendered.set(pageNum, entry)
  try {
   const pdfjs = await loadPdfJs()
   const page = await state.pdfDoc.getPage(pageNum)
   if (seq !== state.loadSeq) return null
   const viewport = page.getViewport({ scale: state.scale })
   const dpr = Math.min(RENDER_DPI_CAP, Math.max(1.5, window.devicePixelRatio || 1))
   const canvas = document.createElement('canvas')
   canvas.width = Math.max(1, Math.floor(viewport.width * dpr))
   canvas.height = Math.max(1, Math.floor(viewport.height * dpr))
   const ctx = canvas.getContext('2d', { alpha: false })
   ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
   const oldCanvas = wrap.querySelector('canvas')
   if (oldCanvas) oldCanvas.replaceWith(canvas)
   else wrap.prepend(canvas)
   entry.canvas = canvas

   const task = page.render({ canvasContext: ctx, viewport })
   entry.task = task
   await task.promise
   if (seq !== state.loadSeq) return null

   const textLayerDiv = wrap.querySelector('.textLayer')
   textLayerDiv.replaceChildren()
   const textContent = await page.getTextContent()
   if (seq !== state.loadSeq) return null
   entry.text = textContent.items.map(it => it.str || '').join(' ').replace(/\s+/g, ' ').trim()
   const textLayer = new pdfjs.TextLayer({
    textContentSource: textContent,
    container: textLayerDiv,
    viewport,
   })
   entry.textLayer = textLayer
   await textLayer.render()
   renderPageMarks(pageNum, wrap)
   evictDistantPages()
   return entry
  } catch (err) {
   if (err?.name !== 'RenderingCancelledException') {
    state.rendered.delete(pageNum)
   }
   return null
  }
 }

 function renderVisiblePages() {
  if (!state.open || !state.pdfDoc) return
  const viewTop = pdfScroll.scrollTop - 650
  const viewBot = pdfScroll.scrollTop + pdfScroll.clientHeight + 650
  for (const wrap of pdfPages.querySelectorAll('.pdf-page-wrap')) {
   const top = wrap.offsetTop
   const bot = top + wrap.offsetHeight
   if (bot >= viewTop && top <= viewBot) {
    renderPage(Number(wrap.dataset.page))
   }
  }
 }

 function detectCurrentPage() {
  if (!state.open || !state.pageCount) return
  const probe = pdfScroll.scrollTop + Math.min(180, pdfScroll.clientHeight * 0.3)
  let best = 1
  for (const wrap of pdfPages.querySelectorAll('.pdf-page-wrap')) {
   if (wrap.offsetTop <= probe) best = Number(wrap.dataset.page)
   else break
  }
  if (best !== state.currentPage) {
   state.currentPage = best
   pdfPageInput.value = String(best)
   schedulePdfPrefs()
  }
 }

 let scrollRaf = 0
 pdfScroll.addEventListener('scroll', () => {
  hidePop()
  if (scrollRaf) return
  scrollRaf = requestAnimationFrame(() => {
   scrollRaf = 0
   detectCurrentPage()
   renderVisiblePages()
  })
 }, { passive: true })

 function scrollToPage(pageNum, smooth = true) {
  const clamped = Math.max(1, Math.min(state.pageCount || 1, Number(pageNum) || 1))
  const wrap = pdfPages.querySelector(`.pdf-page-wrap[data-page="${clamped}"]`)
  if (!wrap) return
  state.currentPage = clamped
  pdfPageInput.value = String(clamped)
  pdfScroll.scrollTo({ top: Math.max(0, wrap.offsetTop - 8), behavior: smooth ? 'smooth' : 'instant' })
  renderPage(clamped)
  if (clamped > 1) renderPage(clamped - 1)
  if (clamped < state.pageCount) renderPage(clamped + 1)
  schedulePdfPrefs()
 }

 pdfPrev.onclick = () => scrollToPage(state.currentPage - 1)
 pdfNext.onclick = () => scrollToPage(state.currentPage + 1)
 pdfPageInput.onchange = () => scrollToPage(Number(pdfPageInput.value))
 pdfPageInput.onkeydown = e => {
  if (e.key === 'Enter') { e.preventDefault(); scrollToPage(Number(pdfPageInput.value)) }
 }

 // Render saved Q/N highlights on a specific PDF page
 function pdfRootRecords() {
  const recs = state.noteDoc?.records || []
  const out = []
  let num = 0
  for (const r of recs) {
   if (r.parent || r.kind === 'A') continue
   if (r.source?.type !== 'pdf' || r.source.pdf !== state.pdf) continue
   num++
   out.push({ record: r, tag: (r.kind === 'Q' ? 'Q' : 'N') + num })
  }
  return out
 }

 function renderPageMarks(pageNum, wrap) {
  if (!wrap) wrap = pdfPages.querySelector(`.pdf-page-wrap[data-page="${pageNum}"]`)
  if (!wrap) return
  const layer = wrap.querySelector('.pdf-marks-layer')
  if (!layer) return
  layer.replaceChildren()
  const items = pdfRootRecords().filter(it => Number(it.record.source.page) === Number(pageNum))
  for (const { record: r, tag } of items) {
   const rects = Array.isArray(r.source.rects) && r.source.rects.length
    ? r.source.rects
    : (r.source.rect ? [r.source.rect] : [])
   rects.forEach((box, idx) => {
    const elBox = document.createElement('div')
    elBox.className = 'pdf-mark-rect' + (r.kind === 'N' ? ' pdf-mark-note' : '')
    elBox.dataset.record = r.id
    elBox.style.left = (box.x * 100) + '%'
    elBox.style.top = (box.y * 100) + '%'
    elBox.style.width = (box.w * 100) + '%'
    elBox.style.height = (box.h * 100) + '%'
    if(box.polygon)elBox.style.clipPath='polygon('+box.polygon.map(([x,y])=>x*100+'% '+y*100+'%').join(',')+')'
    elBox.title = tag + ' · ' + r.text.slice(0, 100)
    elBox.onclick = e => {
     if(state.cropMode)return
     e.stopPropagation()
     switchThoughtTarget('pdf')
     if (typeof jumpToRecord === 'function') jumpToRecord(r.id)
    }
    if (idx === 0) {
     const pill = document.createElement('span')
     pill.className = 'pdf-mark-pill'
     pill.textContent = tag
     elBox.append(pill)
    }
    if (state.flashTarget && state.flashTarget.recordId === r.id) {
     elBox.classList.add('pdf-mark-pulse')
    }
    layer.append(elBox)
   })
  }
 }

 function renderAllMarks() {
  if (!state.open) return
  for (const wrap of pdfPages.querySelectorAll('.pdf-page-wrap')) {
   renderPageMarks(Number(wrap.dataset.page), wrap)
  }
 }

 // Merge small per-span rects on the same visual line into clean highlight boxes
 function normalizeRects(clientRects, wrapRect) {
  const raw = []
  for (const r of clientRects) {
   if (r.width < 2 || r.height < 2) continue
   const x = Math.max(0, Math.min(1, (r.left - wrapRect.left) / wrapRect.width))
   const y = Math.max(0, Math.min(1, (r.top - wrapRect.top) / wrapRect.height))
   const x2 = Math.max(0, Math.min(1, (r.right - wrapRect.left) / wrapRect.width))
   const y2 = Math.max(0, Math.min(1, (r.bottom - wrapRect.top) / wrapRect.height))
   if (x2 - x > 0.002 && y2 - y > 0.002) raw.push({ x, y, x2, y2 })
  }
  raw.sort((a, b) => a.y - b.y || a.x - b.x)
  const merged = []
  for (const r of raw) {
   const prev = merged.at(-1)
   if (prev && Math.abs(prev.y - r.y) < 0.012 && Math.abs(prev.y2 - r.y2) < 0.014 && r.x <= prev.x2 + 0.025) {
    prev.x = Math.min(prev.x, r.x)
    prev.y = Math.min(prev.y, r.y)
    prev.x2 = Math.max(prev.x2, r.x2)
    prev.y2 = Math.max(prev.y2, r.y2)
   } else {
    merged.push({ ...r })
   }
  }
  return merged.map(m => ({
   x: Number(m.x.toFixed(4)),
   y: Number(m.y.toFixed(4)),
   w: Number((m.x2 - m.x).toFixed(4)),
   h: Number((m.y2 - m.y).toFixed(4)),
  }))
 }

 function unionRect(rects) {
  if (!rects.length) return null
  const x = Math.min(...rects.map(r => r.x))
  const y = Math.min(...rects.map(r => r.y))
  const x2 = Math.max(...rects.map(r => r.x + r.w))
  const y2 = Math.max(...rects.map(r => r.y + r.h))
  return { x: Number(x.toFixed(4)), y: Number(y.toFixed(4)), w: Number((x2 - x).toFixed(4)), h: Number((y2 - y).toFixed(4)) }
 }

 function showPdfPopover(clientX, clientY, mode) {
  pdfPop.replaceChildren()
  if (mode === 'rect') {
   const askBtn = document.createElement('button')
   askBtn.textContent = '框选提问 / 批注'
   askBtn.onclick = () => applyPendingPick(false)
   const quickBtn = document.createElement('button')
   quickBtn.textContent = '框选快速解释'
   quickBtn.onclick = () => applyPendingPick(true)
   const cancelBtn = document.createElement('button')
   cancelBtn.textContent = '取消'
   cancelBtn.onclick = () => { clearPendingCrop(); hidePop() }
   pdfPop.append(askBtn, quickBtn, cancelBtn)
  } else {
   const askBtn = document.createElement('button')
   askBtn.textContent = '提问 / 批注'
   askBtn.onclick = () => applyPendingPick(false)
   const quickBtn = document.createElement('button')
   quickBtn.textContent = '快速解释'
   quickBtn.onclick = () => applyPendingPick(true)
   const copyBtn = document.createElement('button')
   copyBtn.textContent = '复制'
   copyBtn.onclick = async () => {
    try { await navigator.clipboard.writeText(state.pendingPick?.text || '') } catch {}
    hidePop()
    notify('已复制选中文本')
   }
   pdfPop.append(askBtn, quickBtn, copyBtn)
  }
  button('放入画布', () => applyPendingPick(false, true), pdfPop)
  pdfPop.hidden = false
  const left = Math.max(8, Math.min(clientX - 20, window.innerWidth - pdfPop.offsetWidth - 12))
  const top = Math.max(8, Math.min(clientY + 10, window.innerHeight - pdfPop.offsetHeight - 12))
  pdfPop.style.left = left + 'px'
  pdfPop.style.top = top + 'px'
 }

 // Text highlight selection inside PDF textLayer
 pdfPages.addEventListener('mouseup', e => {
  if (!state.open || state.cropMode) return
  if (pdfPop.contains(e.target)) return
  const sel = window.getSelection()
  const text = sel ? sel.toString().trim() : ''
  if (!text || sel.isCollapsed) {
   hidePop()
   return
  }
  const range = sel.getRangeAt(0)
  const startEl = range.startContainer.nodeType === 1 ? range.startContainer : range.startContainer.parentElement
  const wrap = startEl?.closest('.pdf-page-wrap')
  if (!wrap || !pdfPages.contains(wrap)) return
  const pageNum = Number(wrap.dataset.page)
  const rects = normalizeRects(range.getClientRects(), wrap.getBoundingClientRect())
  const rect = unionRect(rects)
  const pageText = state.rendered.get(pageNum)?.text || ''
  state.pendingPick = { mode: 'text', pdf: state.pdf, page: pageNum, text, rects, rect, pageText, wrap }
  showPdfPopover(e.clientX, e.clientY, 'text')
 })

 pdfPages.addEventListener('pointercancel',()=>{cropDrag=null;clearPendingCrop()})
 // Box crop interaction inside PDF pages
 let cropDrag = null
 pdfPages.addEventListener('pointerdown', e => {
  if (!state.open || !state.cropMode || e.button !== 0) return
  const wrap = e.target.closest('.pdf-page-wrap')
  if (!wrap) return
  e.preventDefault()
  clearPendingCrop()
  hidePop()
  const rect = wrap.getBoundingClientRect()
  const layer = wrap.querySelector('.pdf-crop-layer')
  const box = document.createElement('div')
  box.className = 'pdf-crop-box'
  layer.append(box)
  cropDrag = {
   wrap,
   pageNum: Number(wrap.dataset.page),
   rect,
   box,
   x0: Math.max(0, Math.min(rect.width, e.clientX - rect.left)),
   y0: Math.max(0, Math.min(rect.height, e.clientY - rect.top)),
   x1: 0,
   y1: 0,
  }
  cropDrag.x1 = cropDrag.x0
  cropDrag.y1 = cropDrag.y0
  if(lassoMode){
   cropDrag.path=[[cropDrag.x0,cropDrag.y0]]
   Object.assign(box.style,{inset:'0',border:'none',background:'#087b7055'})
  }
  wrap.setPointerCapture(e.pointerId)
 })

 pdfPages.addEventListener('pointermove', e => {
  if (!cropDrag) return
  const r = cropDrag.rect
  cropDrag.x1 = Math.max(0, Math.min(r.width, e.clientX - r.left))
  cropDrag.y1 = Math.max(0, Math.min(r.height, e.clientY - r.top))
  if(cropDrag.path){
   cropDrag.path.push([cropDrag.x1,cropDrag.y1])
   cropDrag.box.style.clipPath='polygon('+cropDrag.path.map(([x,y])=>x+'px '+y+'px').join(',')+')'
   return
  }
  const left = Math.min(cropDrag.x0, cropDrag.x1)
  const top = Math.min(cropDrag.y0, cropDrag.y1)
  const w = Math.abs(cropDrag.x1 - cropDrag.x0)
  const h = Math.abs(cropDrag.y1 - cropDrag.y0)
  cropDrag.box.style.left = left + 'px'
  cropDrag.box.style.top = top + 'px'
  cropDrag.box.style.width = w + 'px'
  cropDrag.box.style.height = h + 'px'
 })

 pdfPages.addEventListener('pointerup', e => {
  if (!cropDrag) return
  const d = cropDrag
  cropDrag = null
  if(d.path){
   const xs=d.path.map(p=>p[0]),ys=d.path.map(p=>p[1])
   d.x0=Math.min(...xs);d.x1=Math.max(...xs);d.y0=Math.min(...ys);d.y1=Math.max(...ys)
  }
  const left = Math.min(d.x0, d.x1)
  const top = Math.min(d.y0, d.y1)
  const w = Math.abs(d.x1 - d.x0)
  const h = Math.abs(d.y1 - d.y0)
  if (w < 12 || h < 12) {
   d.box.remove()
   return
  }
  const norm = {
   x: Number((left / d.rect.width).toFixed(4)),
   y: Number((top / d.rect.height).toFixed(4)),
   w: Number((w / d.rect.width).toFixed(4)),
   h: Number((h / d.rect.height).toFixed(4)),
  }
  const pageText = state.rendered.get(d.pageNum)?.text || ''
  if(d.path)norm.polygon=d.path.map(([x,y])=>[(x-left)/w,(y-top)/h])
  const boxText = d.path?'':extractTextInRect(d.wrap, norm)
  state.pendingPick = { mode: 'rect', pdf: state.pdf, page: d.pageNum, rect: norm, rects: [norm], text: boxText, pageText, wrap: d.wrap }
  showPdfPopover(d.rect.left + left + w, d.rect.top + top + h, 'rect')
 })

 function extractTextInRect(wrap, norm) {
  const wrapRect = wrap.getBoundingClientRect()
  const bx1 = wrapRect.left + norm.x * wrapRect.width
  const by1 = wrapRect.top + norm.y * wrapRect.height
  const bx2 = bx1 + norm.w * wrapRect.width
  const by2 = by1 + norm.h * wrapRect.height
  const parts = []
  for (const span of wrap.querySelectorAll('.textLayer span')) {
   const txt = span.textContent
   if (!txt || !txt.trim()) continue
   const sr = span.getBoundingClientRect()
   const cx = (sr.left + sr.right) / 2
   const cy = (sr.top + sr.bottom) / 2
   if (cx >= bx1 && cx <= bx2 && cy >= by1 && cy <= by2) parts.push(txt)
  }
  return parts.join(' ').replace(/\s+/g, ' ').trim()
 }

 function cropCanvasToBase64(wrap, norm) {
  const srcCanvas = wrap.querySelector('canvas')
  if (!srcCanvas) throw Error('当前页尚未渲染完成，请稍后重试')
  const sx = Math.max(0, Math.floor(norm.x * srcCanvas.width))
  const sy = Math.max(0, Math.floor(norm.y * srcCanvas.height))
  const sw = Math.max(2, Math.min(srcCanvas.width - sx, Math.ceil(norm.w * srcCanvas.width)))
  const sh = Math.max(2, Math.min(srcCanvas.height - sy, Math.ceil(norm.h * srcCanvas.height)))
  const out = document.createElement('canvas')
  out.width = sw
  out.height = sh
  const ctx = out.getContext('2d')
  ctx.fillStyle = '#ffffff'
  ctx.fillRect(0, 0, sw, sh)
  if(norm.polygon){
   ctx.beginPath()
   norm.polygon.forEach(([x,y])=>ctx.lineTo(x*sw,y*sh))
   ctx.closePath();ctx.clip()
  }
  ctx.drawImage(srcCanvas, sx, sy, sw, sh, 0, 0, sw, sh)
  return out.toDataURL('image/png').split(',')[1]
 }

 async function applyPendingPick(quick, board = false) {
  const pick = state.pendingPick
  if (!pick) return
  hidePop()
  switchThoughtTarget('pdf')
  if (!board && typeof draft !== 'undefined' && draft.value) {
   showThought(true)
   notify('请先保存或删除当前草稿，再切换引用')
   return
  }
  state.contextText = (pick.pageText || '').slice(0, 1500)
  let anchorText = ''
  let pdfSource = {
   type: 'pdf',
   pdf: pick.pdf,
   page: pick.page,
   kind: pick.mode,
   rect: pick.rect,
   rects: pick.rects,
   quote: (pick.text || '').slice(0, 300),
  }
  if (pick.mode === 'rect') {
   uploadingCrop=true
   try {
    const noteDoc = await ensureNoteFile()
    const b64 = cropCanvasToBase64(pick.wrap, pick.rect)
    const uploaded = await api('paste', { name: noteDoc.name, rev: noteDoc.rev, data: b64 })
    anchorText = `${pick.pdf} · p${pick.page}\n${uploaded.link}` + (pick.text ? `\n${pick.text.slice(0, 240)}` : '')
   } catch (e) {
    notify('框选截图失败：' + e.message)
    return
   }finally{uploadingCrop=false}
   clearPendingCrop()
  } else {
   anchorText = `${pick.pdf} · p${pick.page}\n${pick.text}`
   window.getSelection()?.removeAllRanges()
  }
  state.pendingPick = null
  if (board) {
   const target = await ensureNoteFile()
   return window.thoughtBoard.extract(target, anchorText, pdfSource)
  }
  if (typeof focusAt === 'function') {
   focusAt(anchorText, '', null, null, '')
   source = pdfSource
  }
  if (quick && typeof instant === 'function') {
   instant(true, { withImages: pick.mode === 'rect' })
  }
 }

 async function openPdf(pdfName, opts = {}) {
  if (!doc || !pdfName) return
  if (!(doc.pdfSources || []).includes(pdfName)) {
   notify('该 PDF 未登记到当前课程')
   return
  }
  const samePdf = state.open && state.pdf === pdfName && state.workspace === doc.workspace
  const requestedMode = opts.mode || (state.open ? state.mode : 'split')
  const requestedPage = opts.page ? Number(opts.page) : null

  if (samePdf) {
   state.mode = requestedMode
   applyStageMode()
   switchThoughtTarget('pdf')
   if (requestedPage) scrollToPage(requestedPage, true)
   if (opts.flashRecordId) flashMark(requestedPage || state.currentPage, opts.flashRecordId)
   if (typeof updatePdfNavActive === 'function') updatePdfNavActive()
   return
  }

  savePdfPrefs()
  clearPendingCrop()
  hidePop()
  cleanupRendered()
  if (state.pdfDoc) {
   try { state.pdfDoc.destroy() } catch {}
   state.pdfDoc = null
  }

  const seq = ++state.loadSeq
  state.open = true
  state.mode = requestedMode
  state.pdf = pdfName
  state.workspace = doc.workspace
  state.target = 'pdf'
  pdfTitle.textContent = pdfName
  pdfTitle.title = pdfName
  const pdfUrl = '/source-pdf/' + encodeURIComponent(pdfName) + '?ws=' + encodeURIComponent(doc.workspace)
  pdfExternalLink.href = pdfUrl + '#page=' + (requestedPage || 1)
  pdfPages.innerHTML = '<div style="padding:32px;color:#526876">正在载入 PDF…</div>'
  applyStageMode()
  if (typeof updatePdfNavActive === 'function') updatePdfNavActive()

  try {
   const [pdfjs] = await Promise.all([loadPdfJs(), loadCompanionNote(pdfName, false)])
   if (seq !== state.loadSeq) return
   if (typeof syncSideForActiveTarget === 'function') syncSideForActiveTarget()

   const loadingTask = pdfjs.getDocument({
    url: pdfUrl,
    cMapUrl: CMAP_URL,
    cMapPacked: true,
    standardFontDataUrl: STD_FONT_URL,
   })
   const pdfDoc = await loadingTask.promise
   if (seq !== state.loadSeq) { pdfDoc.destroy(); return }
   state.pdfDoc = pdfDoc
   state.pageCount = pdfDoc.numPages
   pdfPageTotal.textContent = String(pdfDoc.numPages)
   pdfPageInput.max = String(pdfDoc.numPages)

   const firstPage = await pdfDoc.getPage(1)
   const firstVp = firstPage.getViewport({ scale: 1 })
   state.baseWidths = new Array(pdfDoc.numPages).fill(firstVp.width)
   state.baseHeights = new Array(pdfDoc.numPages).fill(firstVp.height)

   const prefs = loadPdfPrefs(doc.workspace, pdfName)
   if (prefs && !prefs.fitWidth && prefs.scale) {
    state.fitWidth = false
    state.scale = prefs.scale
   } else {
    state.fitWidth = true
    state.scale = computeFitScale()
   }
   updateZoomLabel()

   const frag = document.createDocumentFragment()
   for (let p = 1; p <= pdfDoc.numPages; p++) {
    const wrap = document.createElement('div')
    wrap.className = 'pdf-page-wrap'
    wrap.dataset.page = String(p)
    wrap.style.width = Math.round(state.baseWidths[p - 1] * state.scale) + 'px'
    wrap.style.height = Math.round(state.baseHeights[p - 1] * state.scale) + 'px'
    wrap.style.setProperty('--scale-factor', String(state.scale))
    wrap.innerHTML = `<div class="textLayer"></div><div class="pdf-marks-layer"></div><div class="pdf-crop-layer"></div><span class="pdf-page-badge">p.${p}</span>`
    frag.append(wrap)
   }
   pdfPages.replaceChildren(frag)

   const targetPage = requestedPage || prefs?.page || 1
   scrollToPage(targetPage, false)
   renderAllMarks()
   if (opts.flashRecordId) flashMark(targetPage, opts.flashRecordId)
  } catch (err) {
   if (seq !== state.loadSeq) return
   pdfPages.innerHTML = '<div style="padding:32px;color:#a33131">PDF 载入失败：' + String(err.message || err) + '</div>'
  }
 }

 function flashMark(pageNum, recordId) {
  state.flashTarget = { pageNum, recordId }
  const wrap = pdfPages.querySelector(`.pdf-page-wrap[data-page="${pageNum}"]`)
  if (wrap) {
   renderPageMarks(pageNum, wrap)
   const elBox = wrap.querySelector(`.pdf-mark-rect[data-record="${recordId}"]`)
   if (elBox) elBox.scrollIntoView({ block: 'center', behavior: 'smooth' })
  }
  setTimeout(() => {
   if (state.flashTarget?.recordId === recordId) state.flashTarget = null
  }, 2400)
 }

 async function jumpToSource(src, recordId) {
  if (!src || src.type !== 'pdf' || !src.pdf) return
  await openPdf(src.pdf, { page: src.page || 1, mode: state.open ? state.mode : 'split', flashRecordId: recordId })
 }

 // Resizable split handle between lesson article and PDF pane
 let splitDrag = null
 pdfSplitter.onpointerdown = e => {
  if (e.button !== 0 || !state.open || state.mode !== 'split') return
  pdfSplitter.setPointerCapture(e.pointerId)
  splitDrag = { startX: e.clientX, stageW: stage.clientWidth || 1, startPct: state.splitLeftPct }
  document.body.classList.add('resizing')
 }
 pdfSplitter.onpointermove = e => {
  if (!splitDrag) return
  const deltaPct = ((e.clientX - splitDrag.startX) / splitDrag.stageW) * 100
  state.splitLeftPct = Math.max(22, Math.min(75, splitDrag.startPct + deltaPct))
  stage.style.setProperty('--split-left', state.splitLeftPct + '%')
 }
 pdfSplitter.onlostpointercapture = () => {
  if (!splitDrag) return
  splitDrag = null
  document.body.classList.remove('resizing')
  try { localStorage.setItem('ls.pdf.splitLeft', String(Math.round(state.splitLeftPct))) } catch {}
  if (state.fitWidth) updateFitWidth(true)
 }
 pdfSplitter.ondblclick = () => {
  state.splitLeftPct = 46
  stage.style.setProperty('--split-left', '46%')
  try { localStorage.setItem('ls.pdf.splitLeft', '46') } catch {}
  if (state.fitWidth) updateFitWidth(true)
 }

 // Auto-refit PDF when container resizes (e.g. sidebar toggle)
 let resizeTimer = 0, uploadingCrop=false
 new ResizeObserver(() => {
  if (!state.open || !state.fitWidth) return
  clearTimeout(resizeTimer)
  function refitWhenIdle(){
   if(!state.open||!state.fitWidth)return
   if(cropDrag||!pdfPop.hidden||uploadingCrop){
    resizeTimer=setTimeout(refitWhenIdle,120)
    return
   }
   updateFitWidth(true)
  }
  resizeTimer = setTimeout(refitWhenIdle, 120)
 }).observe(pdfScroll)

 // Keyboard Escape exits crop mode or hides popover
 document.addEventListener('keydown', e => {
  if (!state.open || document.querySelector('dialog[open]')) return
  if (e.key === 'Escape') {
   if (!pdfPop.hidden) { hidePop(); clearPendingCrop(); e.preventDefault() }
   else if (state.cropMode) { setCropMode(false); e.preventDefault() }
  }
 })

 document.addEventListener('pointerdown', e => {
  if (!pdfPop.hidden && !pdfPop.contains(e.target) && !e.target.closest('.pdf-page-wrap')) {
   hidePop()
  }
 })

 // Register PDF helpers (OS picker, paste path, drag-and-drop upload)
 async function pickAndRegisterPdf() {
  try {
   const res = await api('pickPdf')
   if (res.cancel) return
   applyPdfRegistryUpdate(res)
  } catch (e) { notify('添加 PDF 失败：' + e.message) }
 }

 function openPdfPathDialog() {
  let dlg = document.getElementById('pdfPathDialog')
  if (!dlg) {
   dlg = document.createElement('dialog')
   dlg.id = 'pdfPathDialog'
   dlg.innerHTML = '<h2>粘贴 PDF 路径</h2><small>支持直接粘贴 Windows「复制为路径」内容，每行一个 PDF 文件。</small><textarea id="pdfPathInput" placeholder="例如：&quot;D:\\Papers\\review.pdf&quot;"></textarea><div class="pdf-dialog-actions"><button type="button" id="pdfPathCancel">取消</button><button type="button" class="go" id="pdfPathSubmit">登记并打开</button></div>'
   document.body.append(dlg)
   dlg.querySelector('#pdfPathCancel').onclick = () => dlg.close()
   dlg.querySelector('#pdfPathSubmit').onclick = async () => {
    const raw = dlg.querySelector('#pdfPathInput').value.trim()
    if (!raw) return notify('请粘贴 PDF 文件路径')
    try {
     const res = await api('registerPdfPath', { path: raw })
     dlg.close()
     applyPdfRegistryUpdate(res)
    } catch (e) { notify('登记失败：' + e.message) }
   }
  }
  dlg.querySelector('#pdfPathInput').value = ''
  dlg.showModal()
  dlg.querySelector('#pdfPathInput').focus()
 }

 async function uploadDroppedPdf(file) {
  if (!file || !file.name.toLowerCase().endsWith('.pdf')) return notify('请拖入 PDF 文件')
  const fd = new FormData()
  fd.set('workspace', doc.workspace)
  fd.set('pdf', file)
  try {
   const r = await (await fetch('/upload-pdf', { method: 'POST', body: fd })).json()
   if (r.error) throw Error(r.error)
   applyPdfRegistryUpdate(r)
  } catch (e) { notify('导入 PDF 失败：' + e.message) }
 }

 function applyPdfRegistryUpdate(res) {
  if (!doc) return
  doc.pdfSources = res.pdfSources || []
  doc.pdfLectures = res.pdfLectures || {}
  doc.pdfMeta = res.pdfMeta || {}
  if (typeof renderPdfNavSection === 'function') renderPdfNavSection()
  if (res.registered?.length) {
   notify('已添加 PDF：' + res.registered.join('、'))
   openPdf(res.registered[0], { mode: 'split' })
  }
 }

 async function refreshNote() {
  if (!state.open || !state.pdf) return
  await loadCompanionNote(state.pdf, false)
  renderAllMarks()
 }

 function ensureLessonVisible() {
  if (state.open && state.mode === 'full') {
   state.mode = 'split'
   applyStageMode()
  } else if (state.open) {
   updateTargetUI()
  }
 }

 window.pdfViewer = {
  openPdf,
  closePdf,
  isOpen,
  isPdfTarget,
  getNoteDoc,
  setNoteDoc,
  ensureNoteFile,
  refreshNote,
  ensureLessonVisible,
  switchThoughtTarget,
  renderAllMarks,
  jumpToSource,
  getContextText,
  pickAndRegisterPdf,
  openPdfPathDialog,
  uploadDroppedPdf,
  get activePdf() { return state.pdf },
  get mode() { return state.mode },
 }
})()
