const reviewBox=document.createElement('dialog')
reviewBox.id='reviewBox'
reviewBox.setAttribute('aria-label','平板批注审阅')
document.body.append(reviewBox)

async function openReviews(focusFolder=''){
 if(!doc||doc.workspace==='pdf')return
 const data=await api('reviews')
 const items=data.items||[]
 reviewBox.replaceChildren()
 const top=document.createElement('div');top.className='reviewTop'
 const h=document.createElement('h2');h.textContent='平板批注审阅'
 top.append(h);button('关闭',()=>reviewBox.close(),top)
 reviewBox.append(top)
 if(!items.length){
  const empty=document.createElement('p');empty.textContent='本课暂无导回的平板批注。可先点顶部“导出 PDF”在平板上手写，完成后点“导回批注”。'
  reviewBox.append(empty);reviewBox.showModal();return
 }
 const pick=document.createElement('select');pick.id='reviewSelect'
 items.forEach((it,idx)=>{
  const opt=document.createElement('option');opt.value=String(idx)
  const marks=it.pages.reduce((s,p)=>s+(p.marks?.length||0),0)
  const diffs=it.pages.filter(p=>p.changes?.length).length
  opt.textContent=`${new Date(it.mtime*1000).toLocaleString()} · 批注 ${marks} 条 · 笔迹 ${diffs} 页${it.changed?' · 课文已更新':''}`
  pick.append(opt)
 })
 const foundIdx=focusFolder?items.findIndex(x=>x.id===focusFolder):0
 if(foundIdx>=0)pick.selectedIndex=foundIdx
 reviewBox.append(pick)
 const body=document.createElement('div');body.id='reviewPages'
 const actions=document.createElement('div');actions.className='reviewActions'
 reviewBox.append(body,actions)

 function renderItem(){
  const item=items[Number(pick.value)||0]
  body.replaceChildren();actions.replaceChildren()
  if(item.changed){
   const warn=document.createElement('p');warn.className='reviewWarn'
   warn.textContent='提示：该导回件对应的课文在导出后已修改，请对照原快照核对。'
   body.append(warn)
  }
  const boxes=[]
  for(const pg of item.pages){
   const hasContent=(pg.marks?.length||0)>0||(pg.changes?.length||0)>0||!!pg.review
   const card=document.createElement('div');card.className='reviewPage'
   const head=document.createElement('label')
   const cb=document.createElement('input');cb.type='checkbox';cb.value=String(pg.page);cb.checked=hasContent
   boxes.push({cb,pg})
   head.append(cb,document.createTextNode(` 第 ${pg.page} 页 · 标准批注 ${pg.marks?.length||0} 条 · 笔迹区域 ${pg.changes?.length||0} 处`))
   card.append(head)
   if(pg.review){const w=document.createElement('small');w.textContent='核对提示：'+pg.review;card.append(w)}
   for(const m of pg.marks||[]){
    if(m.text){const q=document.createElement('blockquote');q.textContent=`[${m.type||'批注'}] ${m.text}`;card.append(q)}
   }
   if(pg.previewPath){
    const img=new Image();img.src=asset(pg.previewPath);img.alt=`第 ${pg.page} 页预览`
    img.onclick=()=>{
     if(typeof pinned!=='undefined'){
      if(!panel.isConnected)document.body.append(panel)
      pinned.src=img.src;zoom=100;scalePin(0);panel.hidden=false
     }
    }
    card.append(img)
   }
   body.append(card)
  }
  button('送入 Agent 协作',async()=>{
   const chosen=boxes.filter(x=>x.cb.checked).map(x=>x.pg.page)
   if(!chosen.length)return notify('请至少勾选一页批注')
   reviewBox.close()
   await centerOpen(2)
   for(const box of el('choices').querySelectorAll('input')){
    box.checked=(box.value===item.id)
   }
   syncBulk()
   el('extra').value=`请处理导回平板批注（${item.id}）中的第 ${chosen.join('、')} 页，核对标准批注与笔迹区域并给出逐条反馈。`
  },actions).className='go'
  button('选中页转为笔记',async()=>{
   const chosen=boxes.filter(x=>x.cb.checked)
   if(!chosen.length)return notify('请至少勾选一页批注')
   const lines=[`平板批注摘录（${item.id}）`]
   for(const {pg} of chosen){
    lines.push(`- 第 ${pg.page} 页：标准批注 ${pg.marks?.length||0} 条，疑似笔迹 ${pg.changes?.length||0} 处`)
    for(const m of pg.marks||[]){if(m.text)lines.push(`  批注：${m.text}`)}
    if(pg.previewPath)lines.push(`  ![第${pg.page}页预览](${pg.previewPath})`)
   }
   doc=await api('add',{kind:'N',text:lines.join('\n'),anchor:`平板批注 ${item.id}`,parent:'',state:null,source:null})
   refreshRecords()
   reviewBox.close()
   notify('已将选中批注页保存为笔记')
  },actions)
 }
 pick.onchange=renderItem
 renderItem()
 reviewBox.showModal()
}
