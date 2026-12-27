const headerBar=document.querySelector('header')
const trail=[]
const backBtn=button('返回上处',async()=>{
 const last=trail.at(-1)
 if(!last||editing)return
 if(doc.name!==last.name){
  await openDoc(last.name,true)
  if(doc.name!==last.name)return
 }
 trail.pop()
 backBtn.disabled=!trail.length
 last.restore()
},headerBar)
backBtn.disabled=true
backBtn.title='返回跳转前的阅读位置（Alt + ←）'
function locationSnapshot(){
 const y=scrollY,top=side.scrollTop,left=navScroller().scrollTop
 const line=headerBar.offsetHeight
 const index=sections().findIndex(s=>s.getBoundingClientRect().bottom>line)
 const block=sections()[index],key=block?.dataset.block
 const offset=block?.getBoundingClientRect().top-line
 const name=doc?.name
 return {name,restore(){
  if(name!==doc?.name)return
  const node=sections()[index]
  const target=node&&node.dataset.block===key?node:sections().find(s=>s.dataset.block===key)
  scrollTo(0,target?scrollY+target.getBoundingClientRect().top-headerBar.offsetHeight-offset:y)
  side.scrollTop=top;navScroller().scrollTop=left
 }}
}
function rememberJump(){
 if(!doc||restoring)return
 trail.push(locationSnapshot())
 if(trail.length>40)trail.shift()
 backBtn.disabled=false
}
function keepPlace(fn){
 const pos=locationSnapshot()
 fn()
 pos.restore()
}
const focusBtn=button('专注',()=>toggleFocus(),headerBar)
function toggleFocus(){
 keepPlace(()=>{
  const active=document.body.classList.toggle('focused')
  focusBtn.textContent=active?'退出专注':'专注'
  focusBtn.setAttribute('aria-pressed',String(active))
 })
}
focusBtn.className='focusSwitch'
backBtn.className='returnSwitch'
document.addEventListener('keydown',e=>{
 if(e.defaultPrevented||document.querySelector('dialog[open]'))return
 if(e.key==='Escape'&&document.body.classList.contains('focused')&&panel.hidden)toggleFocus()
 if(e.altKey&&e.key==='ArrowLeft'&&!backBtn.disabled){e.preventDefault();backBtn.click()}
})
const rootStyle=document.documentElement.style
function persist(key,value){
 try{localStorage.setItem('ls.reader.'+key,value)}catch{}
}
function setting(key){
 try{return localStorage.getItem('ls.reader.'+key)}catch{return null}
}
preferences.append(document.createElement('hr'))
const themeBtn=button('深色模式',()=>setAppearance(document.body.classList.contains('night')?'light':'dark'),preferences)
function theme(active){
 document.body.classList.toggle('night',active)
 themeBtn.textContent=active?'浅色模式':'深色模式'
 persist('night',String(active))
}
const systemDark=matchMedia('(prefers-color-scheme: dark)')
let appearance=setting('appearance')||(setting('night')==='true'?'dark':'light')
function setAppearance(mode){
 appearance=mode
 persist('appearance',mode)
 theme(mode==='system'?systemDark.matches:mode==='dark')
}
systemDark.addEventListener('change',()=>{if(appearance==='system')theme(systemDark.matches)})
setAppearance(appearance)
new ResizeObserver(()=>rootStyle.setProperty('--bar',headerBar.offsetHeight+'px')).observe(headerBar)
for(const [node,key,min,max,base,sign] of [[nav,'directory',165,440,240,1],[side,'thoughts',290,700,340,-1]]){
 const grip=document.createElement('div')
 grip.className='divider'
 grip.tabIndex=0
 grip.setAttribute('role','separator')
 grip.setAttribute('aria-orientation','vertical')
 grip.setAttribute('aria-label',node===nav?'调整目录宽度':'调整思考栏宽度')
 grip.title='拖动调整宽度，双击重置'
 if(node===nav)nav.after(grip)
 else side.before(grip)
 let size
 function setWidth(px){
  size=Math.max(min,Math.min(max,px))
  node.style.setProperty('--width',size+'px')
  grip.setAttribute('aria-valuenow',size)
  grip.setAttribute('aria-valuemin',min)
  grip.setAttribute('aria-valuemax',max)
 }
 setWidth(Number(setting(key))||base)
 let drag
 grip.onpointerdown=e=>{
  if(e.button!==0)return
  grip.setPointerCapture(e.pointerId)
  drag={x:e.clientX,width:node.offsetWidth,position:locationSnapshot()}
  document.body.classList.add('resizing')
 }
 grip.onpointermove=e=>{
  if(!drag)return
  setWidth(drag.width+sign*(e.clientX-drag.x))
  drag.position.restore()
 }
 grip.onlostpointercapture=()=>{
  drag=null
  document.body.classList.remove('resizing')
  persist(key,size)
 }
 grip.ondblclick=()=>keepPlace(()=>{setWidth(base);persist(key,size)})
 grip.onkeydown=e=>{
  if(!['ArrowLeft','ArrowRight'].includes(e.key))return
  e.preventDefault()
  keepPlace(()=>{setWidth(size+sign*(e.key==='ArrowLeft'?-16:16));persist(key,size)})
 }
}
const fullscreen=button('全屏',()=>{
 panel.classList.toggle('wide')
 fullscreen.textContent=panel.classList.contains('wide')?'还原':'全屏'
},panel.firstChild)
controls[3].before(fullscreen)
panel.querySelector('section').ondblclick=()=>fullscreen.click()
const narrow=matchMedia('(max-width:920px)')
function compactLayout(){
 nav.hidden=narrow.matches||setting('startNav')==='hide'
 side.hidden=narrow.matches||setting('startSide')==='hide'
}
compactLayout()
narrow.addEventListener('change',compactLayout)
function togglePane(node){
 const wasFocused=document.body.classList.contains('focused')
 if(wasFocused)toggleFocus()
 const show=wasFocused||node.hidden
 keepPlace(()=>{
  node.hidden=!show
  if(narrow.matches&&show)(node===nav?side:nav).hidden=true
 })
}
function showSide(){
 window.thoughtBoard?.close()
 if(document.body.classList.contains('focused'))toggleFocus()
 if(narrow.matches)nav.hidden=true
 side.hidden=false
}

const viewport=panel.querySelector('section')
pinned.draggable=false
let imageDrag
pinned.onpointerdown=e=>{
 if(e.button!==0||e.pointerType==='touch')return
 pinned.setPointerCapture(e.pointerId)
 imageDrag=[e.clientX+viewport.scrollLeft,e.clientY+viewport.scrollTop]
}
pinned.onpointermove=e=>{
 if(imageDrag)viewport.scrollTo(imageDrag[0]-e.clientX,imageDrag[1]-e.clientY)
}
pinned.onlostpointercapture=()=>imageDrag=null
