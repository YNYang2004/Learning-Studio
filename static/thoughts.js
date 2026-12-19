const preview=document.createElement('div')
preview.id='imagePreview'
preview.hidden=true
document.body.append(preview)
function chip(path,raw){
 const tag=document.createElement('span'),img=new Image()
 tag.className='attachment';tag.contentEditable='false';tag.tabIndex=0
 tag.dataset.raw=raw;img.src=asset(path);img.alt=''
 tag.append(img,'image')
 function show(){
  const rect=tag.getBoundingClientRect()
  const pic=img.cloneNode();pic.alt='图片不可用'
  preview.replaceChildren(pic,document.createTextNode(path))
  preview.hidden=false
  preview.style.left=Math.max(6,Math.min(rect.left-120,innerWidth-preview.offsetWidth-12))+'px'
  preview.style.top=(rect.top>preview.offsetHeight+10?rect.top-preview.offsetHeight-6:rect.bottom+6)+'px'
 }
 tag.onmouseenter=tag.onfocus=show
 tag.onmouseleave=tag.onblur=()=>preview.hidden=true
 return tag
}
function attachments(where,text){
 where.replaceChildren()
 let pos=0
 for(const m of text.matchAll(/!\[[^\]\n]*\]\((images\/[^)\n]+)\)/g)){
  where.append(text.slice(pos,m.index),chip(m[1],m[0]));pos=m.index+m[0].length
 }
 where.append(text.slice(pos))
}
function answerView(where,text){
 where.classList.add('formatted')
 // Keep math intact through Markdown parsing.
 const math=[]
 let md=text.replace(/\2[^$]+?\2|\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\]/g,m=>{
  math.push(m);return 'LSMATH'+math.length+'END'
 })
 where.innerHTML=DOMPurify.sanitize(marked.parse(md),{SANITIZE_NAMED_PROPS:true,FORBID_TAGS:['style','form','button','input','video','audio','svg'],FORBID_ATTR:['style','srcset']})
 for(const img of where.querySelectorAll('img')){
  const path=img.getAttribute('src')||''
  if(path.startsWith('images/'))img.replaceWith(chip(path,'![]('+path+')'))
  else img.replaceWith(document.createTextNode(img.alt))
 }
 const walk=document.createTreeWalker(where,NodeFilter.SHOW_TEXT)
 let node
 while(node=walk.nextNode())node.data=node.data.replace(/LSMATH(\d+)END/g,(m,i)=>math[i-1]||m)
 renderMathInElement(where,{delimiters:['$$','$','\\(','\\['].map((left,i)=>({left,right:['$$','$','\\)','\\]'][i],display:i===0||i===3})),throwOnError:false})
}
const closedBranches=new Set()
function arrangeThreads(){
 const branches=new Map()
 for(const r of doc.records){
  const card=el(r.id),parent=el(r.parent)
  if(!r.parent||!parent?.classList.contains('entry')||card.contains(parent))continue
  if(!branches.has(r.parent)){
   const group=document.createElement('details'),summary=document.createElement('summary')
   group.className='thread';group.open=!closedBranches.has(r.parent)
   group.append(summary);parent.after(group)
   group.ontoggle=()=>{if(group.isConnected)group.open?closedBranches.delete(r.parent):closedBranches.add(r.parent)}
   branches.set(r.parent,group)
  }
  const group=branches.get(r.parent)
  group.append(card)
  group.firstChild.textContent='回答与追问 · '+group.querySelectorAll(':scope > .entry').length
 }
}
function reveal(card){
 for(let p=card.parentElement;p;p=p.parentElement)if(p.classList.contains('thread'))p.open=true
 card.scrollIntoView({block:'nearest'})
}
Object.defineProperty(draft,'value',{
 get(){
  const copy=draft.cloneNode(true)
  for(const tag of copy.querySelectorAll('.attachment'))tag.replaceWith(document.createTextNode(tag.dataset.raw))
  if(copy.lastChild?.nodeName==='BR')copy.lastChild.remove()
  for(const br of copy.querySelectorAll('br'))br.replaceWith('\n')
  for(const div of copy.querySelectorAll('div,p'))if(div.previousSibling)div.prepend('\n')
  return copy.textContent
 },
 set(t){attachments(draft,t)}
})
draft.ondrop=e=>e.preventDefault()
draft.onpaste=async e=>{
 e.preventDefault()
 const files=[...e.clipboardData.files].filter(f=>f.type.startsWith('image/'))
 if(!files.length){document.execCommand('insertText',false,e.clipboardData.getData('text/plain'));return}
 saveDraft()
 const range=getSelection().getRangeAt(0).cloneRange()
 if(!draft.contains(range.commonAncestorContainer))return
 range.deleteContents()
 for(const file of files){
  const marker=document.createElement('span');marker.textContent='上传中…';marker.className='uploading'
  range.insertNode(marker);range.setStartAfter(marker);range.collapse(true)
  const reader=new FileReader()
  reader.onload=async()=>{
   try{
    const r=await api('paste',{data:reader.result.split(',')[1]})
    const tag=chip(r.link.slice(r.link.indexOf('(')+1,-1),r.link)
    marker.replaceWith(tag)
    if(document.activeElement===draft&&tag.isConnected)getSelection().collapse(tag.parentNode,[...tag.parentNode.childNodes].indexOf(tag)+1)
   }catch{marker.remove()}
  }
  reader.onerror=()=>marker.remove()
  reader.readAsDataURL(file)
 }
}
document.addEventListener('scroll',()=>preview.hidden=true,true)
