// The server supplies only PDF filenames registered for this workspace.
function pdfLinker(lesson) {
 const names = new Set(lesson.pdfSources || [])
 const lectures = new Map(Object.entries(lesson.pdfLectures || {}))
 let lecture = ''
 function resolve(raw) {
  let path = raw.split('#')[0]
  try { path = decodeURIComponent(path) } catch { return }
  const name = path.split(/[\\/]/).pop()
  if (names.has(name)) return name
 }
 function anchor(name,page,label) {
  const a = document.createElement('a')
  a.className = 'lesson-link pdf-source'
  a.href = '/source-pdf/'+encodeURIComponent(name)+'?ws='+encodeURIComponent(lesson.workspace)+'#page='+page
  a.target = '_blank'
  a.rel = 'noopener noreferrer'
  a.title = name+' · p'+page
  a.textContent = label
  a.onclick = event => {
   if (event.ctrlKey || event.metaKey || event.shiftKey || event.button !== 0) return
   if (!window.pdfViewer) return
   event.preventDefault()
   window.pdfViewer.openPdf(name, { page: Number(page) || 1, mode: 'split' })
  }
  return a
 }
 function ranges(text) {
  const result = []
  const pattern = /(?:^\s*|[\s,，、;；]+)pp?\.?\s*([1-9]\d*)(?:\s*[-–—~至]\s*\d+)?/iy
  let m
  while ((m=pattern.exec(text))) result.push({start:m.index+m[0].search(/p/i),end:pattern.lastIndex,page:m[1]})
  return result
 }
 function renderNumbered(t) {
  const frag = document.createDocumentFragment()
  let start = 0
  for (const m of t.data.matchAll(/课件\s*(\d+)\s*(?:第\s*(\d+)(?:[到至-]\d+)?页)?/g)) {
   const name = lectures.get(m[1])
   if (!name || !names.has(name)) continue
   const end = m.index+m[0].length
   if (m[2]) {
    frag.append(t.data.slice(start,m.index),anchor(name,m[2],m[0]))
    start = end
   } else {
    for (const span of ranges(t.data.slice(end))) {
     frag.append(t.data.slice(start,end+span.start),anchor(name,span.page,t.data.slice(end+span.start,end+span.end)))
     start = end+span.end
    }
   }
  }
  if (start) {
   frag.append(t.data.slice(start))
   t.replaceWith(frag)
  }
 }
 function renderText(t) {
  const frag = document.createDocumentFragment()
  let start = 0
  const pattern = /(?<!!)\[\[([^\]|\n]+\.pdf)(?:#page=([1-9]\d*))?(?:\|([^\]\n]+))?\]\]/gi
  for (const m of t.data.matchAll(pattern)) {
   const name = resolve(m[1])
   if (!name) continue
   const end = m.index+m[0].length
   const spans = ranges(t.data.slice(end))
   frag.append(t.data.slice(start,m.index),anchor(name,m[2]||spans[0]?.page||1,m[3]||name+(m[2]?' · p'+m[2]:'')))
   start = end
   for (const span of spans) {
    frag.append(t.data.slice(start,end+span.start),anchor(name,span.page,t.data.slice(end+span.start,end+span.end)))
    start = end+span.end
   }
  }
  if (start) {
   frag.append(t.data.slice(start))
   t.replaceWith(frag)
  }
 }
 return box => {
  if (!names.size) return
  for (const a of box.querySelectorAll('a[href]')) {
   const href = a.getAttribute('href')
   if (/^(?:https?:|\/\/)/i.test(href)) continue
   const name = resolve(href) || (href==='' && resolve(a.textContent))
   if (name) a.replaceWith(anchor(name,href.match(/#page=([1-9]\d*)/i)?.[1]||1,a.textContent))
  }
  const walker = document.createTreeWalker(box,NodeFilter.SHOW_TEXT)
  const texts = []
  while (walker.nextNode()) {
   const t = walker.currentNode
   if ((t.data.includes('[[') || t.data.includes('课件')) && !t.parentElement.closest('code,pre,a,button,textarea,.katex,svg,math')) texts.push(t)
  }
  for (const t of texts) {
   renderText(t)
   if (t.parentNode && t.data.includes('课件')) renderNumbered(t)
  }
  // A lecture number is usable only when the document itself maps it to a PDF.
  const heading = box.querySelector('h1,h2,h3,h4,h5,h6')
  if (heading) lecture = heading.textContent.match(/^第\s*(\d+)\s*讲/)?.[1]
  for (const row of box.querySelectorAll('tbody tr')) {
   const first = row.cells[0]
   const key = first?.textContent.match(/^第\s*(\d+)\s*讲/)?.[1]
   for (const cell of row.cells) {
    const name = cell.textContent.trim()
    if (!names.has(name)) continue
    if (key) lectures.set(key,name)
    if (!cell.children.length) cell.replaceChildren(anchor(name,1,name))
   }
   const name = lectures.get(lecture)
   if (!name || !first || first.children.length || row.closest('table').querySelector('th')?.textContent.trim()!=='页码') continue
   const label = first.textContent.trim()
   const page = label.match(/^(\d+)(?:\s*[-–—~至]\s*\d+)?$/)?.[1]
   if (page) first.replaceChildren(anchor(name,page,label))
  }
 }
}
