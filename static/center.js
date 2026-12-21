document.body.insertAdjacentHTML('beforeend',`
<dialog id="settings"><button style="float:right" onclick="this.closest('dialog').close()">关闭</button><h2>模型设置</h2>
<label>本机模型地址　http://127.0.0.1:<input type="number" min="1" max="65535" id="modelPort">/v1/</label>
<p>用于立即回答、快速解释和网图质检。选择服务返回的第一个模型。</p>
<label><input type="checkbox" id="optStream"> 启用流式输出</label>
<label><input type="checkbox" id="optContext"> 附带所在段落上下文</label>
<label><input type="checkbox" id="optTemplate"> 附带课程教学模板</label>
<label><input type="checkbox" id="optNoThink"> 关闭模型思考链（仅 Qwen 兼容后端）</label>
<button onclick="modelAction('testModel')">测试连接</button> <button class="go" onclick="modelAction('saveModel')">保存设置</button>
<p id="modelResult"></p><small id="readerPort"></small></dialog>
<dialog id="center"><button style="float:right" onclick="this.closest('dialog').close()">关闭</button><h2>Agent 协作中心</h2><button style="float:right" onclick="settingsOpen()">⚙ 模型设置</button>
<strong id="currentLesson"></strong><small>选择要交给 Agent 的本课资料。任务保存到课文旁的 .learning-tasks，补充说明也会复制给 Agent。</small>
<label id="bulkRow"><input type="checkbox" id="bulk"> 全选 <small style="display:inline" id="count"></small></label><div id="choices"></div><hr>
<select id="purpose"><option>回答疑问</option><option>批改练习</option><option>处理平板批注</option><option>完成本课并安排后续学习</option><option>自定义</option></select>
<textarea id="extra" rows="3" placeholder="补充说明，例如只处理紫色笔迹"></textarea>
<button class="go" id="makeTask">创建任务并复制指令</button>
<small id="copyStatus"></small><textarea hidden readonly id="instruction" rows="5"></textarea>
<details><summary>本课任务记录</summary><div id="tasks"></div></details></dialog>`)
async function settingsOpen(){
 const r=await api('config')
 el('modelPort').value=r.model
 const o=r.opts||{}
 el('optStream').checked=o.stream!==false
 el('optContext').checked=o.context!==false
 el('optTemplate').checked=!!o.template
 el('optNoThink').checked=!!o.disable_thinking
 el('readerPort').textContent='阅读器端口 '+r.reader+' · 双击工程内 ChangePort.bat 可修改'
 el('modelResult').textContent=''
 el('settings').showModal()
}
async function modelAction(op){
 el('modelResult').textContent='正在处理…'
 try{
  const opts={stream:el('optStream').checked,context:el('optContext').checked,template:el('optTemplate').checked,disable_thinking:el('optNoThink').checked}
  let r=await api(op,{value:el('modelPort').value,opts})
  el('modelResult').textContent=r.ok?'已保存，下次请求生效':'已连接 · '+r.model
 }
 catch(e){el('modelResult').textContent='操作失败，请检查端口和本机服务'}
}
function syncBulk(){
 const boxes=[...el('choices').querySelectorAll('input')]
 const n=boxes.filter(b=>b.checked).length
 el('bulkRow').style.display=boxes.length?'block':'none'
 el('bulk').checked=n>0&&n===boxes.length
 el('bulk').indeterminate=n>0&&n<boxes.length
 el('count').textContent='已选 '+n+' / '+boxes.length
}
el('choices').onchange=syncBulk
el('bulk').onchange=()=>{
 for(const b of el('choices').querySelectorAll('input'))b.checked=el('bulk').checked
 syncBulk()
}
let context
async function copyTask(t){
 const py=context.python||'python'
 const pyCmd=/[\s'"]/.test(py)?`& '${py.replaceAll("'","''")}'`:py
 const text=['请先读工程 '+context.project+' 下的 AGENTS.md。','学习目录已确认：'+context.folder,'教学模板：'+(t.teaching?.title||'默认')+'，读取 task 的 teaching 并按任务范围审核。','任务：'+t.action,'补充说明（以任务文件最新内容为准）：\n'+(t.instructions||'无'),'请在工程根运行以下 PowerShell 命令，核对任务和当前课文，按任务范围执行。完成后将 task 换成 done 标记完成。',`${pyCmd} -X utf8 studio.py --folder '${context.folder.replaceAll("'","''")}' task ${t.id}`].join('\n')
 el('instruction').hidden=false;el('instruction').value=text
 try{await navigator.clipboard.writeText(text);el('copyStatus').textContent='指令已复制，请粘贴给 DSH 或 Codex。'}
 catch{el('instruction').select();el('copyStatus').textContent='请按 Ctrl+C 手动复制下方指令'}
}
function taskLine(t){
 el('task-'+t.id)?.remove()
 const line=document.createElement('div')
 line.id='task-'+t.id
 line.textContent=t.status+' · '+t.action+' · '+new Date(t.created*1000).toLocaleString()+' '
 const desc=document.createElement('div')
 desc.style.cssText='white-space:pre-wrap;overflow-wrap:anywhere;color:#306661'
 desc.textContent=t.instructions||'未填写补充说明'
 line.append(desc)
 if(t.status==='待处理'){
  button('复制指令',()=>copyTask(t),line)
  button('修改说明',()=>{
   if(line.querySelector('textarea'))return
   const box=document.createElement('textarea');box.value=t.instructions;line.append(box);box.focus()
   const save=button('保存并重新复制',async()=>{
    const updated=await api('modifyTask',{key:t.id,old:t.instructions,instructions:box.value})
    if(el('extra').value===t.instructions)el('extra').value=box.value
    taskLine(updated);await copyTask(updated)
   },line)
   button('取消',()=>taskLine(t),line)
  },line)
  button('撤销任务',async()=>{
   if(!confirm('撤销此任务？已发送给 Agent 的消息不会被收回。'))return
   taskLine(await api('modifyTask',{key:t.id,old:t.instructions,cancel:true}))
   el('instruction').hidden=true;el('copyStatus').textContent='任务已撤销，保留本地记录。'
  },line)
 }
 el('tasks').prepend(line)
}
async function centerOpen(action=0){
 el("purpose").selectedIndex=action
 if(editing)return notify('请先保存正文编辑')
 await bookmark()
 const next=await api('center')
 if(context && (context.folder!==next.folder || context.lesson!==doc.name))el('extra').value=''
 context={...next,lesson:doc.name}
 el('currentLesson').textContent=doc.name
 el('choices').replaceChildren();el('tasks').replaceChildren()
 el('copyStatus').textContent='';el('instruction').hidden=true
 for(let o of context.options){
 const l=document.createElement('label'),c=document.createElement('input')
 c.type='checkbox';c.value=o.id;l.append(c,document.createTextNode(' '+o.label));el('choices').append(l)
 }
 if(!context.options.length)el('choices').textContent='暂无待答问题、笔记或导回件，可安排下一课或自定义任务。'
 if(action===0||action===2){
  el('choices').querySelectorAll('input').forEach((box,i)=>{
   const o=context.options[i]
   box.checked=action===0?/^(未答问题|实验疑问)/.test(o.label):false
  })
 }
 syncBulk()
 context.tasks.reverse().forEach(taskLine)
 el('center').showModal()
}
el('makeTask').onclick=async function(){
 let ids=[...document.querySelectorAll('#choices input:checked')].map(x=>x.value)
 let instructions=el('extra').value
 if(!ids.length&&!instructions.trim()&&el('purpose').selectedIndex!==3)return notify('请勾选资料或填写任务说明')
 this.disabled=true
 try{
 let t=await api('createTask',{ids,instructions,action:el('purpose').value})
 taskLine(t);await copyTask(t);if(t.reused)el('copyStatus').textContent+=' 已复用相同的待处理任务。'
 }finally{this.disabled=false}
}

const shortcuts=document.createElement('div')
book.after(shortcuts)
for(const [i,t] of ['回答本课疑问','批改练习','处理平板批注','我学完了，安排下一课'].entries()){
 button(t,()=>centerOpen(i),shortcuts)
}
