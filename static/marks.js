let pendingSlices=[]
function textParts(box){
 const walk=document.createTreeWalker(box,NodeFilter.SHOW_TEXT)
 let nodes=[],text='',node
 while(node=walk.nextNode()){
  if(node.parentElement.closest('button,textarea,.katex-mathml,script,style'))continue
  nodes.push({node,start:text.length})
  text+=node.data
 }
 return {nodes,text}
}
function captureSlices(range){
 const result=[]
 for(const box of sections()){
  if(!range.intersectsNode(box))continue
  const {nodes,text}=textParts(box)
  let lo=Infinity,hi=0
  for(const {node,start} of nodes){
   if(!range.intersectsNode(node))continue
   const a=node===range.startContainer?range.startOffset:0
   const b=node===range.endContainer?range.endOffset:node.length
   if(b<=a)continue
   lo=Math.min(lo,start+a);hi=Math.max(hi,start+b)
  }
  if(hi>lo&&text.slice(lo,hi).trim())result.push({...describeBlock(box),lo,text:text.slice(lo,hi),left:text.slice(Math.max(0,lo-28),lo),right:text.slice(hi,hi+28)})
 }
 return result
}
function markRecord(r,target){
 const refs=r.source?.slices||[{text:r.anchor}]
 let first
 for(const ref of refs){
  const box=ref.key?findBlock({source:ref,anchor:ref.text}):target
  if(!box||!ref.text)continue
  const {nodes,text}=textParts(box)
  let lo=text.indexOf(ref.text)
  if(lo<0)continue
  if(text.indexOf(ref.text,lo+1)>=0){
   if(ref.lo===undefined)continue
   if(box.dataset.block===ref.key&&text.startsWith(ref.text,ref.lo))lo=ref.lo
   else{
    const token=ref.left+ref.text+ref.right
    if(text.indexOf(token)<0||text.indexOf(token)!==text.lastIndexOf(token))continue
    lo=text.indexOf(token)+ref.left.length
   }
  }
  for(const {node,start} of nodes){
   let a=Math.max(0,lo-start),b=Math.min(node.length,lo+ref.text.length-start)
   if(a>=b)continue
   const range=new Range()
   range.setStart(node,a);range.setEnd(node,b)
   const mark=document.createElement('span')
   mark.className='thought-mark';mark.dataset.record=r.id
   mark.title=r.kind==='Q'?'查看我的问题':'查看我的笔记'
   range.surroundContents(mark)
   first??=mark
  }
 }
 return first
}
book.addEventListener('click',e=>{
 if(!getSelection().isCollapsed||editing)return
 const marks=[]
 for(let m=e.target.closest('.thought-mark');m;m=m.parentElement.closest('.thought-mark'))marks.push(m)
 if(!marks.length)return
 jumpToRecord(marks[0].dataset.record)
})

function jumpToRecord(id){
 if(document.body.matches('.tbSplit,.tbFull'))return window.thoughtBoard.locate(activeNoteDoc().name,id)
 const card=el(id)
 if(!card||editing)return
 rememberJump()
 showSide()
 reveal(card)
 card.animate([{boxShadow:'inset 0 0 0 3px #16ae96',backgroundColor:'#16ae9633'},{boxShadow:'inset 0 0 0 0 transparent'}],2100)
}

function linkRecordSources(){
 const targetDoc=activeNoteDoc()
 const records=new Map(targetDoc.records.map(r=>[r.id,r]))
 const locations=new Map()
 const pdfLocations=new Map()
 const isPdfSide=!!window.pdfViewer?.isPdfTarget()
 let number=0
 let pdfNum=0
 for(const r of targetDoc.records){
  if(r.parent||r.kind==='A')continue
  if(r.source?.type==='pdf'){
   pdfNum++
   pdfLocations.set(r.id,{source:r.source,tag:(r.kind==='Q'?'Q':'N')+pdfNum})
   continue
  }
  if(isPdfSide)continue
  const target=findBlock(r)||findBlock({source:r.source,anchor:r.source?.text})
  const mark=markRecord(r,target)
  const section=mark?.closest('section')||target
  if(section)locations.set(r.id,{section,mark})
 }
 for(const r of targetDoc.records){
  let root=r
  const seen=new Set()
  while(root.parent&&records.has(root.parent)&&!seen.has(root.id)){
   seen.add(root.id)
   root=records.get(root.parent)
  }
  const pdfLoc=pdfLocations.get(root.id)
  if(pdfLoc){
   const card=el(r.id)
   if(r.id===root.id){
    const prefix=pdfLoc.tag+' · p.'+(pdfLoc.source.page||1)+' · '
    card.querySelector('.record-time').prepend(prefix)
   }
   const back=button('回到原文',()=>{
    if(editing)return
    if(narrow.matches)side.hidden=true
    window.pdfViewer?.jumpToSource(pdfLoc.source,root.id)
   },card)
   card.insertBefore(back,card.querySelector(':scope > button'))
   continue
  }
  const loc=locations.get(root.id)
  if(!loc)continue
  const {section,mark}=loc
  const card=el(r.id)
  if(r.kind==='Q'||(!mark&&r.kind==='N'&&!r.parent)){
   const tag=(r.kind==='Q'?'Q':'N')+(++number)
   const link=button(tag,()=>jumpToRecord(r.id),section)
   link.className='record-jump'
   link.title=r.text.slice(0,100)
   link.setAttribute('aria-label',tag+' · '+link.title)
   card.querySelector('.record-time').prepend(tag+' · ')
  }
  const back=button('回到原文',()=>{
   if(editing)return
   rememberJump()
   if(narrow.matches)side.hidden=true
   const parts=[...book.querySelectorAll('.thought-mark')].filter(m=>m.dataset.record===root.id)
   for(const node of parts.length?parts:[section]){
    for(let d=node.closest('details');d;d=d.parentElement.closest('details'))d.open=true
    node.animate([{backgroundColor:'#ffce54',color:'#302400'},{backgroundColor:'#ffce5466',offset:.75},{}],2300)
   }
   if(!mark)section.querySelectorAll('details').forEach(d=>d.open=true)
   ;(mark||section).scrollIntoView({block:'center'})
  },card)
  card.insertBefore(back,card.querySelector(':scope > button'))
 }
}
