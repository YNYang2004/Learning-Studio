{
 const bar=document.createElement('div')
 bar.className='menuBar'
 headerBar.querySelector(".openSide").before(bar)
 const command=fn=>headerBar.querySelector('[onclick^="'+fn+'"]')
 const graphLink=button('知识图谱',()=>openKnowledgeGraph(),headerBar)
 const depthRow=document.createElement('label')
 depthRow.append('阅读深度',depth)
 const groups=[
  ['文件',courseButton,command('choose'),el('revealCourse'),null,command('exportPdf'),command('el(')],
  ['导航',backBtn,null,command('openLibrary'),graphLink],
  ['阅读',depthRow,el('expand'),null,focusBtn],
  ['工具',command('centerOpen')],
  ['阅读设置',preferences]
 ]
 const settingsButton=button('设置',()=>{closeMenu();openReaderSettings()},bar)
 settingsButton.id='settingsButton'
 let current=null, openedByHover=false
 function closeMenu(restore=false){
  if(!current)return
  const {trigger,popup}=current
  current=null
  openedByHover=false
  popup.hidden=true
  trigger.setAttribute('aria-expanded','false')
  if(restore)trigger.focus({preventScroll:true})
 }
 function openMenu(item,byHover=false){
  closeMenu()
  current=item
  openedByHover=byHover
  const {trigger,popup}=item
  trigger.setAttribute('aria-expanded','true')
  popup.hidden=false
  const rect=trigger.getBoundingClientRect()
  popup.style.left=Math.max(6,Math.min(rect.left,document.documentElement.clientWidth-popup.offsetWidth-6))+'px'
  popup.style.top=rect.bottom+5+'px'
  popup.style.maxHeight=Math.max(60,innerHeight-rect.bottom-16)+'px'
 }
 const menus=groups.map(([name,...commands],i)=>{
  const trigger=button(name,()=>{
   if(current===item){
    if(openedByHover){openedByHover=false;return}
    closeMenu()
   }else openMenu(item)
  },bar)
  trigger.className='menuTab'
  if(name==='阅读设置')trigger.id='readingSettingsButton'
  const popup=document.createElement('div')
  popup.className='menuPopup'
  popup.id='readerMenu'+i
  popup.hidden=true
  trigger.setAttribute('aria-controls',popup.id)
  trigger.setAttribute('aria-expanded','false')
  bar.append(popup,settingsButton)
  const item={trigger,popup}
  for(const cmd of commands)popup.append(cmd===null?document.createElement('hr'):cmd)
  trigger.onpointerenter=e=>{
   if(current&&current!==item&&e.pointerType==='mouse')openMenu(item,true)
  }
  popup.addEventListener('click',e=>{
   if(e.target.closest('button')&&!e.target.closest('.tip'))closeMenu(true)
  },true)
  popup.onchange=()=>{if(!popup.contains(preferences))closeMenu(true)}
  return item
 })
 bar.onkeydown=e=>{
  if(e.target.closest('.tip')||e.altKey)return
  if(e.key==='Escape'&&current){e.preventDefault();closeMenu(true);return}
  if(e.target.tagName==='SELECT')return
  const index=menus.findIndex(m=>m.trigger===e.target||m.popup.contains(e.target))
  if(index<0)return
  if(['ArrowLeft','ArrowRight'].includes(e.key)){
   e.preventDefault()
   const next=menus[(index+(e.key==='ArrowRight'?1:-1)+menus.length)%menus.length]
   next.trigger.focus()
   if(current)openMenu(next)
  }else if(['ArrowUp','ArrowDown'].includes(e.key)){
   e.preventDefault()
   const menu=menus[index]
   if(current!==menu)openMenu(menu)
   const list=[...menu.popup.querySelectorAll('button:enabled,select')]
   const n=list.indexOf(e.target)
   list[n<0?(e.key==='ArrowUp'?list.length-1:0):(n+list.length+(e.key==='ArrowUp'?-1:1))].focus()
  }
 }
 for(const type of ['pointerdown','focusin'])document.addEventListener(type,e=>{
  if(!bar.contains(e.target))closeMenu()
 })
 window.addEventListener('resize',()=>closeMenu())
}
