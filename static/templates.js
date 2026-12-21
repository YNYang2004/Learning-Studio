const templatePanel=document.createElement('dialog')
templatePanel.id='templatePanel'
templatePanel.setAttribute('aria-label','教学模板')
document.body.append(templatePanel)
async function openTemplates(){
 const panel=templatePanel
 let data=await api('templates')
 function node(tag,text='',parent=panel){
  const e=document.createElement(tag)
  e.textContent=text
  parent.append(e)
  return e
 }
 function row(){return node('div')}
 function page(title,back){
  panel.replaceChildren()
  const top=row()
  node('h2',title,top)
  button(back?'返回模板库':'关闭',back||(()=>panel.close()),top)
  panel.scrollTop=0
  panel.oncancel=e=>{if(back){e.preventDefault();back()}}
 }
 async function update(action,key,body){
  data=await api('templates',{action,key,body,version:data.version})
  list()
 }
 function list(){
  page('教学模板')
  node('small','当前目录 · '+data.folder)
  const info=row()
  node('strong',data.current?.title||'使用默认教学规则',info)
  if(data.current){
   button('查看课程副本',()=>view(data.current),info)
   button('解除绑定',()=>confirm('恢复默认教学规则？已有教材和已创建的任务保持原样。')&&update('bind',null),info)
  }
  node('p','绑定会在当前目录保存独立副本。修改模板后可重新绑定，新建 Agent 任务会带上当时的副本。')
  const actions=row()
  button('用 AI 创建',wizard,actions).className='primary'
  button('手动创建 / 导入',()=>edit(),actions)
  for(const builtin of [false,true]){
   node('h3',builtin?'内置模板':'我的模板')
   const entries=Object.entries(data.items).filter(([k])=>(k==='paper')===builtin)
   if(!entries.length)node('p','可从下方内置模板复制，也可以让自己的 AI 设计一份问卷。')
   for(const [key,item] of entries){
    const line=row()
    node('strong',item.title,line)
    button('查看',()=>view(item,key),line)
    button(builtin?'复制编辑':'编辑',()=>edit(item.body,builtin?null:key),line)
    const active=data.current?.body===item.body
    button(active?'已绑定':'绑定课程',()=>confirm('将「'+item.title+'」绑定到以下目录？已有课程副本将被替换。\n'+data.folder)&&update('bind',key),line).disabled=active
    if(!builtin)button('删除',()=>confirm('从个人模板库删除「'+item.title+'」？课程副本保留。')&&update('delete',key),line)
   }
  }
 }
 function view(item,key){
  page(item.title,list)
  const actions=row()
  button('另存为副本',()=>edit(item.body),actions)
  button('导出 Markdown',()=>{
   const a=document.createElement('a')
   a.download=item.title.replace(/[\\/:*?"<>|]/g,'_')+'.md'
   a.href=URL.createObjectURL(new Blob([item.body],{type:'text/markdown'}))
   a.click()
   setTimeout(()=>URL.revokeObjectURL(a.href),30000)
  },actions)
  node('h3','Agent 审核项 · '+item.checks.length)
  for(const check of item.checks)node('p','□ '+check)
  node('pre',item.body)
 }
 function edit(initial='',key=null,back=list){
  const leave=()=>{if(box.value===initial||confirm('放弃尚未保存的修改？'))back()}
  page(key?'编辑模板':'创建或导入模板',leave)
  node('p','首行写 # 模板名称，后面填写教学要求。用 - [ ] 开头的行列出审核项。只导入你已核对的教学内容，去掉对话、隐私和操作命令。')
  const file=node('input')
  file.type='file';file.accept='.md,.txt'
  const box=node('textarea')
  box.rows=15;box.value=initial
  box.placeholder='# 模板名称\n\n教学目标、讲解顺序、表达偏好…\n\n## 验收清单\n- [ ] 重要概念有实例'
  file.onchange=async()=>{
   const f=file.files[0]
   if(f&&(!box.value||confirm('用文件内容替换编辑区？')))box.value=await f.text()
  }
  const status=node('small')
  box.oninput=()=>{
   const n=(box.value.match(/^\s*[-*] \[[ xX]\][ \t]+\S/gm)||[]).length
   status.textContent=n?'已识别 '+n+' 项审核要求':'未列出专属审核项，将使用通用检查'
  }
  box.oninput()
  const actions=row()
  button('保存到模板库',()=>update('save',key,box.value.trim().replace(/^```(?:markdown|md)?\s*\n([\s\S]*)\n```$/i,'$1')),actions).className='primary'
 }
 function wizard(){
  page('和自己的 AI 一起设计模板',list)
  node('p','① 写一句你想学什么，选择访谈方式。这里不调用模型，也不会自动发送课程资料。')
  const goal=node('textarea')
  goal.rows=3;goal.placeholder='例如：我想学会读懂论文中的电化学测试图，但不知道应该先看哪些数据。'
  const mode=node('select')
  for(const label of ['先做问卷，再生成模板','先看粗略模板，再用问卷调整'])node('option',label,mode)
  node('p','② 将下面的引导词发给常用 AI 或 Agent。在那边用选项字母回答，可多轮修改，满意后让它输出定稿。')
  const promptBox=node('textarea')
  promptBox.rows=8;promptBox.readOnly=true
  goal.oninput=mode.onchange=()=>{
   promptBox.value=`请担任我的教学模板设计师。只设计可复用的教学模板，暂不开课，不操作文件。
学习场景：${goal.value.trim()||'请先问我想学习什么、用什么材料、想达到什么目标。'}
访谈方式：${mode.value}。${mode.selectedIndex?'首轮先展示一份可修改的粗稿并针对其中的取舍提问。':'第一轮只出问卷，等我回答后再起草。'}
请根据我的具体学科和回答动态设计问题，避免照搬通用问卷。每轮 3–5 道简短选择题，标明单选或多选，提供具体例子、其他和不确定选项，允许用 1A 2BC 简答。优先确认影响讲解方式的分歧。用同一小段材料演示不同讲法让我选，按反馈追问，跳过已明确的偏好。
汇总已确认的偏好和待确认假设，展示草稿，允许我修改。经我确认后只输出一份可直接粘贴到 Learning Studio 的 Markdown，不含代码围栏、问卷或聊天记录。首行为 # 模板名称，接着写教学目标、适用场景、具体教学步骤、输出结构、示例和执行原则。最后写 ## 验收清单，每项独占一行，以“- [ ] ”开头，给出可逐条核对的学科专属标准。不要包含个人隐私、本机路径或操作命令。`
  }
  goal.oninput()
  const actions=row()
  button('复制引导词',async e=>{
   const b=e.currentTarget
   try{await navigator.clipboard.writeText(promptBox.value);b.textContent='已复制，去 AI 对话中粘贴'}
   catch{promptBox.select();b.textContent='已选中，请按 Ctrl+C'}
  },actions)
  node('p','③ 回到这里粘贴定稿或选择 .md 文件，核对后保存，再在模板库中绑定课程。离开后也可直接从「手动创建 / 导入」继续。')
  button('导入 AI 定稿',()=>edit('',null,wizard),row()).className='primary'
 }
 list()
 panel.showModal()
}