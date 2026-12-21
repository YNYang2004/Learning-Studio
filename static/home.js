const courseHome=document.createElement('dialog')
courseHome.id='courseHome'
courseHome.setAttribute('aria-label','课程首页')
document.body.append(courseHome)
const courseButton=button('首页',showHome,headerBar)
courseButton.className='homeSwitch'
headerBar.querySelector('.brand').after(courseButton)
courseHome.oncancel=e=>{if(!doc)e.preventDefault()}
async function showHome(){
 if(editing||draft.querySelector('.uploading'))return notify('请先完成编辑或等待图片上传')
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
 if(result?.reload)location.replace('/?folder='+encodeURIComponent(result.folder||item.path))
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
 const homeLang=button(typeof uiLang!=='undefined'&&uiLang==='en'?'中文':'EN',()=>{if(typeof setLang==='function')setLang(uiLang==='zh'?'en':'zh')},bar)
 homeLang.id='homeLangToggle'
 button('教学模板',openTemplates,bar)
 button('＋ 新建课程',openNewCourse,bar)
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
   const tabBtn=button('新标签',()=>window.open('/?folder='+encodeURIComponent(item.path),'_blank'),row)
   tabBtn.title='在独立浏览器标签页打开该课程，与其他标签互不干扰'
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
const newCourseBox=document.createElement('dialog')
newCourseBox.id='newCourseBox'
newCourseBox.setAttribute('aria-label','新建课程')
document.body.append(newCourseBox)
function openNewCourse(){
 newCourseBox.replaceChildren()
 const top=document.createElement('div')
 const h=document.createElement('h2');h.textContent='新建课程'
 top.append(h);button('关闭',()=>newCourseBox.close(),top)
 newCourseBox.append(top)
 const hint=document.createElement('p')
 hint.textContent='自动创建独立课程目录与 00-课程地图与进度.md，并生成可直接粘贴给 Agent 的开课提示词。'
 newCourseBox.append(hint)
 const nameLabel=document.createElement('label');nameLabel.textContent='课程名称（将作为文件夹名）'
 const nameInput=document.createElement('input');nameInput.id='newCourseName';nameInput.placeholder='例如：模拟电子线路 或 AnalogCircuits'
 nameLabel.append(nameInput);newCourseBox.append(nameLabel)
 const locLabel=document.createElement('label');locLabel.textContent='存放位置'
 const locSelect=document.createElement('select');locSelect.id='newCourseLoc'
 locSelect.innerHTML='<option value="courses">工程私人学习区（courses/）</option><option value="custom">自定义外部父目录</option>'
 locLabel.append(locSelect);newCourseBox.append(locLabel)
 const customRow=document.createElement('div');customRow.id='customParentRow';customRow.hidden=true
 const parentInput=document.createElement('input');parentInput.id='newCourseParent';parentInput.placeholder='选择或填写父目录绝对路径'
 customRow.append(parentInput)
 button('选择父目录',async()=>{
  const r=await api('pickParent')
  if(r.path)parentInput.value=r.path
 },customRow)
 newCourseBox.append(customRow)
 locSelect.onchange=()=>{customRow.hidden=locSelect.value!=='custom'}
 const goalLabel=document.createElement('label');goalLabel.textContent='已有基础与学习目标（可选）'
 const goalInput=document.createElement('textarea');goalInput.id='newCourseGoal';goalInput.rows=3
 goalInput.placeholder='例如：已有大学物理电路基础，目标能独立读懂并设计常见运放信号调理电路。'
 goalLabel.append(goalInput);newCourseBox.append(goalLabel)
 const tplLabel=document.createElement('label');tplLabel.textContent='教学模板（可选）'
 const tplSelect=document.createElement('select');tplSelect.id='newCourseTemplate'
 tplSelect.innerHTML='<option value="">使用默认教学规则</option>'
 tplLabel.append(tplSelect);newCourseBox.append(tplLabel)
 api('templates').then(td=>{
  for(const [k,item] of Object.entries(td.items||{})){
   const opt=document.createElement('option');opt.value=k;opt.textContent=item.title;tplSelect.append(opt)
  }
 }).catch(()=>{})
 const actionRow=document.createElement('div')
 let createdFolder=''
 const createBtn=button('创建课程并生成提示词',async()=>{
  createBtn.disabled=true
  try{
   const r=await api('createCourse',{name:nameInput.value,location:locSelect.value,parent:parentInput.value,goal:goalInput.value,templateKey:tplSelect.value})
   createdFolder=r.folder
   resultArea.hidden=false
   const tplLine=r.template?('教学模板已绑定：'+r.template.title+'，请先运行 studio.py --folder "'+r.folder+'" template 读取并按清单审核。'):''
   const promptText=[
    '工程目录：'+r.project,
    '我确认的课程保存目录：'+r.folder,
    '请先阅读工程目录下的 AGENTS.md，所有学习资料均保存在上述课程目录，不写入工程其他区域。',
    tplLine,
    '我想系统学习「'+r.title+'」。'+(r.goal?('我的已有基础与目标：'+r.goal):''),
    '请先完善目录内已有的 00-课程地图与进度.md 列出分阶段学习路线，本次只生成第一课并保存为 01-开篇.md，图和实验均使用相对路径并按 teaching/review.md 核对实际图片，课末留一道练习等我作答。'
   ].filter(Boolean).join('\n')
   promptBox.value=promptText
   createdPath.textContent='已创建课程目录：'+r.folder
   copyStatus.textContent=''
   renderHome(await api('home'))
  }finally{createBtn.disabled=false}
 },actionRow)
 createBtn.className='primary'
 newCourseBox.append(actionRow)
 const resultArea=document.createElement('section');resultArea.id='newCourseResult';resultArea.hidden=true
 const createdPath=document.createElement('small')
 const promptBox=document.createElement('textarea');promptBox.id='starterPrompt';promptBox.rows=6;promptBox.readOnly=true
 const copyStatus=document.createElement('small')
 const resultActions=document.createElement('div')
 button('复制开课提示词',async()=>{
  try{await navigator.clipboard.writeText(promptBox.value);copyStatus.textContent='开课提示词已复制，请粘贴给文件型 Agent。'}
  catch{promptBox.select();copyStatus.textContent='已选中，请按 Ctrl+C 复制'}
 },resultActions).className='primary'
 button('进入课程',()=>{newCourseBox.close();location.replace('/?folder='+encodeURIComponent(createdFolder))},resultActions)
 resultArea.append(createdPath,promptBox,resultActions,copyStatus)
 newCourseBox.append(resultArea)
 newCourseBox.showModal()
 nameInput.focus()
}
if(new URLSearchParams(location.search).has('home'))showHome()
else openDoc()
