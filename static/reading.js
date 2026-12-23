const draftStatus=document.createElement('small')
draftStatus.setAttribute('role','status')
draft.after(draftStatus)
function draftKey(){return 'ls.draft.'+JSON.stringify([doc.workspace,doc.name])}
function saveDraft(){
 clearTimeout(draftTimer)
 if(restoring||!doc||doc.workspace==='pdf'||draft.querySelector('.uploading'))return
 try{
  const text=draft.value
  if(text)localStorage.setItem(draftKey(),JSON.stringify({text,anchor,parentID,source,state,inlineAfter}))
  else localStorage.removeItem(draftKey())
  draftStatus.textContent=text?'草稿已保存到此浏览器':''
  return true
 }catch{draftStatus.textContent='浏览器存储不可用，请复制草稿备份'}
}
function restoreDraft(){
 draftStatus.textContent=''
 if(doc.workspace==='pdf')return
 try{
  const saved=JSON.parse(localStorage.getItem(draftKey()))
  if(!saved?.text)return
  draftObserver.disconnect()
  draft.value=saved.text
  observeDraft()
  anchor=saved.anchor||''
  source=saved.source
  state=saved.state
  parentID=doc.records.some(r=>r.id===saved.parentID)?saved.parentID:''
  inlineAfter=parentID
  attachments(quote,anchor||'选中正文即可提问')
  const top=side.scrollTop
  showThought(true)
  if(doc.position?.side!=null)side.scrollTop=top
  draftStatus.textContent=saved.parentID&&!parentID?'原追问对象已删除，已恢复为独立草稿':'已恢复上次草稿'
 }catch{draftStatus.textContent='无法载入草稿，请检查浏览器存储'}
}
let draftTimer
function queueDraft(){
 clearTimeout(draftTimer)
 if(!draft.value){saveDraft();return}
 draftStatus.textContent='草稿待保存…'
 draftTimer=setTimeout(saveDraft,2000)
}
draft.addEventListener('input',queueDraft)
const draftObserver=new MutationObserver(queueDraft)
function observeDraft(){draftObserver.observe(draft,{childList:true,subtree:true})}
addEventListener('pagehide',saveDraft)
document.addEventListener('visibilitychange',()=>{if(document.hidden)saveDraft()})
const panel=document.createElement('div')
panel.id='pinFigure'
panel.hidden=true
panel.innerHTML='<div><b>对照图</b> <button>缩小</button> <button>放大</button> <button>换边</button> <button>关闭</button></div><section><img alt="对照图"></section>'

const pinned=panel.querySelector('img')
let zoom=100
function scalePin(step){
 zoom=Math.max(50,Math.min(450,zoom+step))
 pinned.style.width=zoom+'%'
}
const controls=panel.querySelectorAll('button')
controls[0].onclick=()=>scalePin(-25)
controls[1].onclick=()=>scalePin(25)
controls[2].onclick=()=>panel.classList.toggle('left')
controls[3].onclick=()=>panel.hidden=true
panel.querySelector('section').onwheel=e=>{
 if(!e.deltaY)return
 e.preventDefault()
 const box=pinned.getBoundingClientRect()
 const fractionX=(e.clientX-box.left)/box.width,fractionY=(e.clientY-box.top)/box.height
 scalePin(e.deltaY<0?25:-25)
 const next=pinned.getBoundingClientRect()
 viewport.scrollBy(next.left+fractionX*next.width-e.clientX,next.top+fractionY*next.height-e.clientY)
}
book.addEventListener('click',e=>{
 if(!e.target.matches('img')||e.target.closest('a,button,.thought-mark'))return
 if(!panel.isConnected)document.body.append(panel)
 pinned.src=e.target.src
 zoom=100
 scalePin(0)
 panel.hidden=false
 viewport.scrollTo(0,0)
})
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&!panel.hidden&&!document.querySelector('dialog[open]')){
  panel.hidden=true;e.preventDefault()
 }
})
const library=document.createElement('dialog')
library.id='library'
library.innerHTML='<form method="dialog"><button style="float:right">关闭</button></form><h2>学习中心</h2><input type="search" placeholder="搜索当前目录的课文、笔记和问答" aria-label="搜索学习资料"><select aria-label="内容范围"><option>全部课程</option><option>待回答</option><option>待确认</option><option>已理解</option><option>笔记</option></select><p></p><div></div>'
document.body.append(library)
async function openLibrary(){
 const data=await api('library')
 const {lessons}=data
 const understood=Object.fromEntries(Object.entries(data.understood||{}).map(([k,v])=>[k,new Set(v)]))
 // Seamlessly migrate any legacy localStorage understood flags into the course folder.
 const migrate=[]
 try{
  for(const lesson of lessons){
   for(const r of lesson.records){
    if(r.kind!=='Q')continue
    const legacyKey='ls.understood.'+JSON.stringify([doc.workspace,lesson.name,r.id])
    if(localStorage.getItem(legacyKey)){
     if(!understood[lesson.name])understood[lesson.name]=new Set()
     if(!understood[lesson.name].has(r.id)){
      understood[lesson.name].add(r.id)
      migrate.push({name:lesson.name,id:r.id})
     }
     localStorage.removeItem(legacyKey)
    }
   }
  }
 }catch{}
 if(migrate.length){
  api('understood',{items:migrate}).then(res=>{
   if(doc){doc.understood=res.understood;doc.badges=res.badges;if(typeof updateNavBadges==='function')updateNavBadges()}
  }).catch(()=>{})
 }
 const search=library.querySelector('input'),filter=library.querySelector('select'),results=library.querySelector('div')
 function list(){
  results.replaceChildren()
  const q=search.value.trim().toLowerCase(),mode=filter.selectedIndex
  let total=0
  for(const lesson of lessons){
   const name=lesson.name
   function row(title,record,line,context=''){
    total++
    const entry=document.createElement('div')
    results.append(entry)
    const hit=button('',async()=>{
     if(editing||draft.querySelector('.uploading'))return notify('请先完成编辑或等待图片上传')
     library.close()
     if(doc.name!==name)await openDoc(name)
     else rememberJump()
     if(doc.name!==name)return
     if(record){
      showSide()
      const card=el(record.id)
      if(card)reveal(card)
     }else if(line){
      const block=sections().find(b=>b.dataset.block?.includes(line.slice(0,40))||b.textContent.includes(line))
      if(block){
       block.querySelectorAll('details').forEach(d=>d.open=true)
       block.scrollIntoView({block:'center'})
      }
     }
    },entry)
    function highlight(value,parent){
     if(!q){parent.append(value);return}
     const pattern=new RegExp(q.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'),'gi')
     let start=0
     for(const match of value.matchAll(pattern)){
      const mark=document.createElement('mark')
      mark.textContent=match[0]
      parent.append(value.slice(start,match.index),mark)
      start=match.index+match[0].length
     }
     parent.append(value.slice(start))
    }
    highlight(title,hit)
    if(context){
     const snippet=document.createElement('span')
     snippet.className='search-context'
     const i=Math.max(0,context.toLowerCase().indexOf(q))
     const left=Math.max(0,i-55),right=i+q.length+85
     highlight((left?'…':'')+context.slice(left,right)+(right<context.length?'…':''),snippet)
     hit.append(snippet)
    }
    return entry
   }
   if(!mode){
    if(!q||name.toLowerCase().includes(q))row(name)
    if(q)for(const line of lesson.body.split('\n')){
     if(line.toLowerCase().includes(q))row(name,null,line.trim(),line)
    }
   }
   for(const r of lesson.records){
    const answered=lesson.records.some(a=>a.kind==='A'&&a.parent===r.id)
    const done=!!understood[name]?.has(r.id)
    const status=r.kind==='N'?4:r.kind==='Q'?(done?3:answered?2:1):0
    if(mode?status!==mode:!q)continue
    const context=[r.text,r.anchor].find(t=>t&&t.toLowerCase().includes(q))
    if(q&&!context)continue
    const item=row(name+' · '+(status?filter.options[status].text:'回答'),r,null,context)
    if(r.kind==='Q')button(status===3?'重新学习':'已理解',async()=>{
     const nextVal=status!==3
     if(!understood[name])understood[name]=new Set()
     if(nextVal)understood[name].add(r.id)
     else understood[name].delete(r.id)
     list()
     try{
      const res=await api('understood',{name,id:r.id,value:nextVal})
      if(doc){doc.understood=res.understood;doc.badges=res.badges;if(typeof updateNavBadges==='function')updateNavBadges()}
     }catch{
      if(nextVal)understood[name].delete(r.id)
      else understood[name].add(r.id)
      list()
     }
    },item)
   }
  }
  library.querySelector('p').textContent=lessons.length+' 篇课文 · '+total+' 项结果'
 }
 search.oninput=filter.onchange=list
 list()
 library.showModal()
 search.focus()
}
const preferences=document.createElement('details')
preferences.innerHTML='<summary>阅读设置</summary>'
for(const [label,key,values,unit] of [
 ['字号','font-size',[14,16,18,20,22,24],'px'],
 ['行距','line-height',[1.4,1.6,1.85,2,2.3],''],
 ['正文宽度','max-width',[600,720,840,960,1200],'px']
]){
 const row=document.createElement('label'), choices=document.createElement('select')
 row.append(label+' ',choices)
 row.style.cssText='display:block;margin:8px 0'
 preferences.append(row)
 choices.add(new Option('默认',''))
 for(const val of values)choices.add(new Option(val+unit,val+unit))
 const apply=()=>{book.style.setProperty(key,choices.value);book.style.marginInline='auto';if(key==='max-width')document.querySelector('article').style.setProperty('--article',choices.value?'calc('+choices.value+' + 108px)':'900px')}
 try{choices.value=localStorage.getItem('ls.reader.'+key)||''}catch{}
 choices.onchange=()=>{keepPlace(apply);try{localStorage.setItem('ls.reader.'+key,choices.value)}catch{}}
 apply()
}
