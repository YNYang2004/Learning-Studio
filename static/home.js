const courseHome=document.createElement('dialog')
courseHome.id='courseHome'
courseHome.setAttribute('aria-label','课程首页')
document.body.append(courseHome)
const courseButton=button('首页',showHome,headerBar)
courseButton.className='homeSwitch'
headerBar.querySelector('.brand').after(courseButton)
courseHome.oncancel=e=>{if(!doc)e.preventDefault()}
async function showHome(){
 if(editing||draft.querySelector('.uploading'))return alert('请先完成编辑或等待图片上传')
 if(draft.value&&!saveDraft())return
 await bookmark()
 renderHome(await api('home'))
 courseHome.showModal()
 courseHome.scrollTop=0
}
async function enterCourse(item){
 if(doc&&item.path===doc.workspace){courseHome.close();return}
 // api() already displays the server's message. Keep this dialog open on failure.
 const result=await api('openCourse',{path:item.path}).catch(()=>null)
 if(result?.reload)location.replace('/')
}
function renderHome(data){
 const top=courseHome.scrollTop
 courseHome.innerHTML='<div class="shelf"><div class="homeTop"><strong>Learning Studio</strong></div><div class="resume"></div><div class="coursePins"></div><div class="courseRecent"></div></div>'
 function add(parent,type,text){
  const node=document.createElement(type)
  node.textContent=text
  parent.append(node)
  return node
 }
 const bar=courseHome.querySelector('.homeTop')
 button('教学模板',openTemplates,bar)
 button('＋ 打开文件夹',choose,bar).className='go'
 if(doc)button('返回阅读',()=>courseHome.close(),bar)
 function pin(item,where){
  const b=button(item.pinned?'取消固定':'固定',async()=>{
   renderHome(await api('pinCourse',{path:item.path,pin:!item.pinned}))
  },where)
  b.setAttribute('aria-pressed',String(item.pinned))
 }
 const hero=courseHome.querySelector('.resume'),now=data.current
 add(hero,'small',doc?'正在阅读':'上次学习')
 add(hero,'h1',now.title)
 add(hero,'p',now.last||'打开目录，开始阅读第一篇课文')
 add(hero,'small',now.path)
 const actions=add(hero,'div','')
 button(now.last?'继续学习':'开始学习',()=>enterCourse(now),actions)
 pin(now,actions)
 function group(selector,title,items,empty){
  const list=courseHome.querySelector(selector)
  add(list,'h2',title)
  if(!items.length)add(list,'p',empty)
  for(const item of items){
   const row=add(list,'div','')
   row.className='courseRow'
   const open=button('',()=>enterCourse(item),row)
   add(open,'b',item.title)
   if(item.last)add(open,'span',item.last)
   add(open,'small',item.path)
   const meta=add(row,'div','')
   if(item.opened)add(meta,'small',new Date(item.opened*1000).toLocaleDateString('zh-CN'))
   if(item.visited)add(meta,'small','读过 '+item.visited+' 篇')
   pin(item,row)
   if(!item.pinned){
    const remove=button('移除',async()=>renderHome(await api('forgetCourse',{path:item.path})),row)
    remove.title='仅从最近列表移除，保留文件和阅读位置'
   }
  }
 }
 group('.coursePins','固定课程 · '+data.pinned.length,data.pinned,'点击课程旁的“固定”，常用目录会一直留在这里，不占最近记录。')
 group('.courseRecent','最近打开 · '+data.recent.length+' / 5',data.recent,'这里会显示最近打开的未固定课程目录。')
 courseHome.scrollTop=top
}
if(new URLSearchParams(location.search).has('home'))showHome()
else openDoc()
