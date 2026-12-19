const draftStatus=document.createElement('small')
draftStatus.setAttribute('role','status')
draft.after(draftStatus)
function draftKey(){return 'ls.draft.'+JSON.stringify([doc.workspace,doc.name])}
function saveDraft(){
 if(!doc||doc.workspace==='pdf'||draft.querySelector('.uploading'))return
 try{
  const text=draft.value
  if(text)localStorage.setItem(draftKey(),JSON.stringify({text,anchor,parentID,source,state,inlineAfter}))
  else localStorage.removeItem(draftKey())
  draftStatus.textContent=text?'草稿已保存到此浏览器':''
 }catch{draftStatus.textContent='浏览器存储不可用，请复制草稿备份'}
}
function restoreDraft(){
 draftStatus.textContent=''
 if(doc.workspace==='pdf')return
 try{
  const saved=JSON.parse(localStorage.getItem(draftKey()))
  if(!saved?.text)return
  draft.value=saved.text
  anchor=saved.anchor||''
  source=saved.source
  state=saved.state
  parentID=doc.records.some(r=>r.id===saved.parentID)?saved.parentID:''
  inlineAfter=parentID
  attachments(quote,anchor||'选中正文即可提问')
  showThought(true)
  draftStatus.textContent=saved.parentID&&!parentID?'原追问对象已删除，已恢复为独立草稿':'已恢复上次草稿'
 }catch{draftStatus.textContent='无法载入草稿，请检查浏览器存储'}
}
draft.addEventListener('input',saveDraft)
new MutationObserver(saveDraft).observe(draft,{childList:true,subtree:true})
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
 if(!e.ctrlKey)return
 e.preventDefault()
 scalePin(e.deltaY<0?25:-25)
}
book.addEventListener('click',e=>{
 if(!e.target.matches('img')||e.target.closest('a,button,.thought-mark'))return
 if(!panel.isConnected)document.body.append(panel)
 pinned.src=e.target.src
 zoom=100
 scalePin(0)
 panel.hidden=false
})
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&!document.querySelector('dialog[open]'))panel.hidden=true
})
const library=document.createElement('dialog')
library.id='library'
library.innerHTML='<form method="dialog"><button style="float:right">关闭</button></form><h2>学习中心</h2><input type="search" placeholder="搜索当前目录的课文、笔记和问答" aria-label="搜索学习资料"><select aria-label="内容范围"><option>全部课程</option><option>待回答</option><option>待确认</option><option>已理解</option><option>笔记</option></select><p></p><div></div>'
document.body.append(library)
async function openLibrary(){
 const {lessons}=await api('library')
 const search=library.querySelector('input'),filter=library.querySelector('select'),results=library.querySelector('div')
 function list(){
  results.replaceChildren()
  const q=search.value.trim().toLowerCase(),mode=filter.selectedIndex
  let total=0
  for(const lesson of lessons){
   const name=lesson.name
   function row(title,record,line){
    total++
    const entry=document.createElement('div')
    results.append(entry)
    button(title,async()=>{
     if(editing||draft.value)return alert('请先保存当前编辑或草稿')
     library.close()
     if(doc.name!==name)await openDoc(name)
     if(record){
      side.hidden=false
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
    return entry
   }
   if(!mode){
    if(!q||name.toLowerCase().includes(q))row(name)
    if(q)for(const line of lesson.body.split('\n')){
     if(line.toLowerCase().includes(q))row(name+' · '+line.slice(0,140),null,line.trim())
    }
   }
   for(const r of lesson.records){
    const key='ls.understood.'+JSON.stringify([doc.workspace,name,r.id])
    const answered=lesson.records.some(a=>a.kind==='A'&&a.parent===r.id)
    const status=r.kind==='N'?4:r.kind==='Q'?(localStorage.getItem(key)?3:answered?2:1):0
    if(mode?status!==mode:!q)continue
    if(!(r.text+' '+(r.anchor||'')).toLowerCase().includes(q))continue
    const item=row(name+' · '+(status?filter.options[status].text:'回答')+' · '+r.text.slice(0,110),r)
    if(r.kind==='Q')button(status===3?'重新学习':'已理解',()=>{
     if(status===3)localStorage.removeItem(key)
     else localStorage.setItem(key,'1')
     list()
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
 const apply=()=>{book.style.setProperty(key,choices.value);book.style.marginInline='auto'}
 try{choices.value=localStorage.getItem('ls.reader.'+key)||''}catch{}
 choices.onchange=()=>{apply();try{localStorage.setItem('ls.reader.'+key,choices.value)}catch{}}
 apply()
}
