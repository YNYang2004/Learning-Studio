const readerSettings=document.createElement('dialog')
readerSettings.id='readerSettings'
readerSettings.setAttribute('aria-labelledby','readerSettingsTitle')
document.body.append(readerSettings)
const accentPalette={teal:'#08796b',blue:'#2264c4',violet:'#8051c9',clay:'#b64e32'}
function applyStylePreferences(){
 const custom=setting('customColor')||'#2264c4'
 const color=setting('accent')==='custom'?custom:accentPalette[setting('accent')]
 rootStyle.setProperty('--reader-accent',/^#[0-9a-f]{6}$/i.test(color)?color:accentPalette.teal)
 document.body.dataset.tint=setting('tint')||''
 book.style.fontFamily=({sans:'system-ui, sans-serif',serif:'Georgia, "Songti SC", SimSun, serif'})[setting('font')]||''
}
applyStylePreferences()
function openReaderSettings(){
 const box=readerSettings
 box.innerHTML='<div class="settingsHead"><h2 id="readerSettingsTitle">设置</h2><button type="button">关闭</button></div>'
 box.querySelector('button').onclick=()=>box.close()
 function section(title){
  const heading=document.createElement('h3')
  heading.textContent=title
  box.append(heading)
 }
 function row(title,control){
  const label=document.createElement('label')
  label.append(title,control)
  box.append(label)
  return label
 }
 function choose(key,title,options,value,change){
  const select=document.createElement('select')
  select.name=key
  for(const [id,text] of Object.entries(options))select.add(new Option(text,id))
  select.value=value
  select.onchange=()=>{
   if(change)change(select.value)
   else {persist(key,select.value);keepPlace(applyStylePreferences)}
  }
  row(title,select)
  return select
 }
 choose('lang','界面语言',{zh:'简体中文',en:'English'},uiLang,setLang)
 choose('appearance','外观',{light:'浅色',dark:'深色',system:'跟随系统'},appearance,setAppearance)
 const accent=choose('accent','主题色',{teal:'青绿',blue:'海蓝',violet:'紫罗兰',clay:'赤陶',custom:'自定义'},setting('accent')||'teal')
 const picker=document.createElement('input')
 picker.type='color'
 picker.value=setting('customColor')||'#2264c4'
 picker.oninput=()=>{persist('customColor',picker.value);applyStylePreferences()}
 const customRow=row('自定义颜色',picker)
 const syncColor=()=>customRow.hidden=accent.value!=='custom'
 accent.addEventListener('change',syncColor)
 syncColor()
 choose('tint','阅读底色',{'':'默认',warm:'暖纸',mint:'薄荷',mist:'雾蓝'},setting('tint')||'')
 section('正文与排版')
 choose('font','正文字体',{'':'默认',sans:'无衬线',serif:'衬线'},setting('font')||'')
 const controls=[...preferences.querySelectorAll('select')]
 controls.forEach((control,i)=>{
  const options=Object.fromEntries([...control.options].map(o=>[o.value,o.value||'默认']))
  choose(['font-size','line-height','max-width'][i],['字号','行距','正文宽度'][i],options,control.value,v=>{
   control.value=v
   control.onchange()
  })
 })
 section('桌面启动布局')
 for(const [key,title] of [['startNav','左侧课程目录'],['startSide','右侧思考栏']]){
  choose(key,title,{show:'展开',hide:'收起侧栏'},setting(key)||'show',v=>persist(key,v))
 }
 const footer=document.createElement('div')
 footer.className='settingsFoot'
 footer.append('更改自动保存在此浏览器中。')
 button('重置本页设置',()=>{
  for(const key of ['accent','customColor','font','tint','startNav','startSide'])persist(key,'')
  for(const control of controls){control.value='';control.onchange()}
  setAppearance('light')
  setLang('zh')
  keepPlace(applyStylePreferences)
  openReaderSettings()
 },footer)
 box.append(footer)
 if(uiLang==='en')walkTranslate(box,'en')
 if(!box.open)box.showModal()
 box.scrollTop=0
}
