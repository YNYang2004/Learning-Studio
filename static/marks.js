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
 rememberJump();showSide()
 const card=el(marks[0].dataset.record)
 reveal(card)
 for(const m of marks)el(m.dataset.record).animate([{background:'#b9eee0'},{background:'white'}],1600)
})
