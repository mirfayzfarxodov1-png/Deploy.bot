'use strict'
const $=id=>document.getElementById(id), all=s=>[...document.querySelectorAll(s)]
const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e}
const btn=(text,f,cls='border',sym='')=>{const b=el('button',null,cls);b.type='button';if(sym)b.innerHTML=icon(sym);if(text)b.append(text);b.onclick=()=>run(f);return b}
const link=(label,url)=>{let a=el('a',label,'subtle wide');a.href=url;a.target='_blank';a.rel='noopener';return a}
const field=(id,value='',placeholder='',area=false)=>{let x=el(area?'textarea':'input');x.id=id;x.value=value;x.placeholder=placeholder;x.autocomplete='off';if(area)x.rows=4;return x}
function formField(title,x){let l=el('label',title);l.htmlFor=x.id;return [l,x]}
const m=$('modal'), box=$('content')
let timer,ideas=[],user='',bots=[],signed=false,project=null,choice,steps=[],testItems=new Map(),notes=[],dirty=false,raw=false,pendingAction=null,opened='home',rawDirty=false,localDraft=null
let cloud=false,program=null,sessionState={},guestVersion=0,computing=false,worker=null
const sensitive=s=>/(?:gsk_|sk-)[a-zA-Z0-9_-]{22,}|\d{5,16}:[a-zA-Z0-9_-]{25,}/.test(s)
function toast(s){clearTimeout(timer);$('toast').textContent=s;$('toast').hidden=false;timer=setTimeout(()=>$('toast').hidden=true,3500)}
function showError(e){const target=m.open?'error':'errors';$(target).textContent=e.message||'Xatolik yuz berdi.';if(!m.open)toast($(target).textContent)}
async function run(fn){$('error').textContent='';$('errors').textContent='';try{await fn()}catch(e){showError(e)}}
function modal(title,...children){$('dialogTitle').textContent=title;box.replaceChildren(...children);$('error').textContent='';if(!m.open)m.showModal();m.scrollTop=0}
function closeModal(){m.close();box.replaceChildren()}
$('close').onclick=closeModal
m.addEventListener('cancel',()=>box.replaceChildren())
function bind(id,f){$(id).onclick=()=>run(f)}
function read(k,d){try{return JSON.parse(localStorage.getItem('bm:'+k))??d}catch{return d}}
function write(k,v){localStorage.setItem('bm:'+k,JSON.stringify(v))}
function theme(dark){document.documentElement.classList.toggle('dark',dark);$('theme').innerHTML=icon(dark?'sun':'moon')}
theme(read('dark',false))
bind('theme',()=>{let d=!document.documentElement.classList.contains('dark');theme(d);write('dark',d)})
function sidebar(open){$('sidebar').classList.toggle('open',open);$('shade').hidden=!open}
bind('shade',()=>sidebar(false));bind('hamburger',()=>sidebar(true))
document.addEventListener('keydown',e=>{if(e.key==='Escape')sidebar(false)})
function page(name){
 sidebar(false);opened=name
 const url=new URL(location.href)
 if(name==='lab')url.searchParams.set('ai','1')
 else url.searchParams.delete('ai')
 window.history.replaceState(null,'',url)
 for(let k of ['home','lab','mine','gallery','saved'])$(k).hidden=name!==k
 for(let b of all('nav [data-page]')){
  b.classList.toggle('active',b.dataset.page===name)
  if(b.dataset.page===name)$('path').textContent=b.childNodes[1].textContent
 }
 for(const b of all('.dock [data-page]'))b.classList.toggle('active',b.dataset.page===name)
 if(name==='gallery')gallery()
 if(name==='saved')drawDrafts()
 if(name==='mine')drawBots()
 window.scrollTo(0,0)
}
bind('dockChats',()=>{sidebar(true);$('recent').scrollIntoView({block:'start'})})
bind('pickTemplate',()=>page('gallery'))
for(let b of all('[data-page]'))b.onclick=()=>page(b.dataset.page)
function tab(mode){
 $('workspace').classList.toggle('view',mode==='preview')
 for(let b of all('[data-pane]'))b.classList.toggle('active',b.dataset.pane===mode)
}
for(let b of all('[data-pane]'))b.onclick=()=>run(async()=>{if(raw&&rawDirty)await applyCode();tab(b.dataset.pane)})
let miniSession=''
const mini=location.pathname==='/mini'
async function post(url,data,blob=false){
 let r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json',...(miniSession&&url==='/api'?{'X-Mini-Session':miniSession}:{})},credentials:mini?'omit':'same-origin',body:JSON.stringify(data)})
 if(r.status===401){signed=false;bots=[];drawAuth();throw Error('Kirish kodi xato yoki seans tugagan. /panel dan yangi kod oling.')}
 if(!r.ok){let j=await r.json().catch(()=>({}));throw Object.assign(Error(j.detail||'Amal bajarilmadi. Qayta urinib ko‘ring.'),{status:r.status})}
 return blob?r.blob():r.json()
}
const api=(op,data={})=>post('/api',{op,...data})
function file(name,data){
 const a=el('a');a.download=name;a.href=URL.createObjectURL(data instanceof Blob?data:new Blob([data],{type:'text/plain;charset=utf-8'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
function tile(i,detail=false){
 let n=themeOf(i.id),a=btn('',()=>select(i),'tile')
 a.style.setProperty('--pale',themes[n][0]);a.style.setProperty('--end',themes[n][1])
 a.innerHTML=art(n)
 if(detail){a.append(el('small',i.group));a.title=i.intro;a.setAttribute('aria-label',i.name+' · '+i.intro)}
 else if(i.id===choice.id){a.classList.add('chosen');let tick=el('span',null,'tick');tick.innerHTML=icon('check');a.append(tick)}
 a.append(el('strong',i.name));return a
}
function topTiles(){
 let ids=[1,2,3,4,5]
 if(!ids.includes(choice.id))ids[0]=choice.id
 $('top').replaceChildren(...ids.map(k=>tile(ideas[k-1])))
}
const normalize=t=>t.toLowerCase().replace(/[‘'’ʻʼ]/g,'')
function gallery(){
 let q=normalize($('search').value.trim()),g=$('group').value
 const r=ideas.filter(i=>(!g||g===i.group)&&normalize(i.name+' '+i.group+' '+i.buttons.map(x=>x[0]).join(' ')).includes(q))
 $('result').textContent=r.length?r.length+' ta shablon':'Topilmadi. Boshqa so‘z bilan qidiring.'
 $('all').replaceChildren(...r.map(i=>tile(i,true)))
}
$('group').onchange=$('search').oninput=gallery
function confirmEdit(){return !(dirty||rawDirty)||confirm('Saqlanmagan o‘zgarishlarni almashtirasizmi?')}
function select(i,force=false,visual=false){
 if(!force&&!confirmEdit())return
 project=null;localDraft=null;choice=i
 if(!visual&&i.src){
  loadEditor({src:i.src,program:true,buttons:[...i.buttons.map(x=>x[0]),...Object.keys(shortcuts)],msg:i.name+' · '+i.intro,state:{}})
  return
 }
 $('greet').value=i.name+' botiga xush kelibsiz! 👋\nQuyidagi menyudan tanlang.'
 $('help').value='/katalog • /find so‘z • /random\n/save matn • /list • /forget matn\n/xabar matn — bot egasiga xabar.'
 $('fallback').value='Menyudan tanlang yoki /find orqali qidiring.'
 steps=i.buttons.filter(p=>p[1]).map(p=>p.slice())
 loadEditor()
}
function loadEditor(data=null){
 program=data?.program?data:null
 guestVersion++
 $('programNote').hidden=!program
 if(program){$('src').value=data.src;steps=[]}
 dirty=false;rawDirty=false;rawMode(Boolean(program));tab('edit');page('home')
 $('launch').querySelector('span').textContent=project?'Yangilash':'Ishga tushirish'
 $('botName').textContent=project?.name||(program&&program.src!==choice.src?'Python bot':choice.name+' bot')
 $('avatar').style.background=themes[themeOf(choice.id)][0];$('avatar').innerHTML=art(themeOf(choice.id))
 testItems.clear();notes=[];topTiles();drawSteps();restart()
}
bind('new',()=>{sidebar(false);if(confirmEdit())select(ideas[0],true,true)})
function rawMode(v){
 raw=v;$('form').hidden=v;$('codeBox').hidden=!v
 $('visual').classList.toggle('active',!v);$('raw').classList.toggle('active',v)
}
const reserved=['/add','/del','/save','/list','/forget','/find','/xabar','/katalog','/random','/start','/yordam']
function rules(){return [['/start',$('greet').value],...steps,['/yordam',$('help').value]]}
function src(){
 if(program||(raw&&rawDirty))return $('src').value
 let a=['def reply(text):']
 for(let [k,v] of rules())a.push('    if text == '+JSON.stringify(k)+':','        return '+JSON.stringify(v))
 a.push('    return '+JSON.stringify($('fallback').value))
 return a.join('\n')+'\n'
}
async function build(code=src(),zip=false){
 if(sensitive(code))throw Error('Tokenni kodga yozmang.')
 if(new Blob([code]).size>65536)throw Error('Kod 64 KB dan oshmasin.')
 return post('/build',{src:code,zip},zip)
}
function openData(data){
 if(!data.program)fromPairs(data.pairs)
 loadEditor(data)
}
function fromPairs(pairs){
 let r=new Map(pairs);$('greet').value=r.get('/start');$('fallback').value=r.get(null)
 $('help').value=r.get('/yordam')||'/katalog · /find · /save · /list'
 steps=pairs.filter(([k])=>k!==null&&!['/start','/yordam'].includes(k))
}
async function applyCode(){
 const data=await build();program=data.program?data:null;guestVersion++;$('programNote').hidden=!program
 if(!program)fromPairs(data.pairs);else steps=[]
 $('botName').textContent=project?.name||(program&&program.src!==choice.src?'Python bot':choice.name+' bot')
 $('src').value=data.src;rawDirty=false;dirty=true;drawSteps();restart()
}
bind('raw',()=>{if(!raw){$('src').value=src();rawMode(true)}})
bind('visual',async()=>{if(rawDirty)await applyCode();if(program)throw Error('Erkin Python kodini faqat Kod oynasida tahrirlang.');rawMode(false)})
bind('check',async()=>{await applyCode();toast('Kod tekshirildi va qo‘llandi.')})
bind('copy',async()=>{await navigator.clipboard.writeText(src());toast('Kod nusxalandi.')})
$('src').oninput=()=>{rawDirty=true;dirty=true}
for(let k of ['greet','help','fallback'])$(k).oninput=()=>{dirty=true;restart()}
function drawSteps(){
 $('rows').replaceChildren()
 const update=()=>{dirty=true;drawSteps();restart()}
 steps.forEach(([k],idx)=>{
  const row=el('div',null,'row')
  row.append(el('b',k))
  const cmd=(title,svg,fn)=>{let b=btn('',fn,'icon',svg);b.title=title;b.setAttribute('aria-label',title+' '+k);row.append(b)}
  if(idx>0)cmd('Yuqoriga','up',()=>{steps.splice(idx-1,0,steps.splice(idx,1)[0]);update()})
  if(idx<steps.length-1)cmd('Pastga','down',()=>{steps.splice(idx+1,0,steps.splice(idx,1)[0]);update()})
  cmd('Tahrirlash','edit',()=>buttonEditor(idx))
  cmd('O‘chirish','trash',()=>{if(confirm(k+' tugmasi o‘chirilsinmi?')){steps.splice(idx,1);update()}})
  $('rows').append(row)
 })
 if(!steps.length)$('rows').append(el('p','Birinchi tugmani qo‘shing.'))
}
function buttonEditor(idx=-1){
 const [k,v]=steps[idx]||['',''],title=field('buttonName',k,'Masalan, 📞 Aloqa'),reply=field('buttonReply',v,'Bot nimani yuborsin?',true)
 title.maxLength=64;reply.maxLength=1800
 function save(){
  let key=title.value.trim(),val=reply.value.trim()
  if(!key||!val||sensitive(key+val)||reserved.includes(key.split(' ')[0])||steps.some((p,n)=>n!==idx&&p[0]===key))throw Error('Noyob tugma nomi va javob kiriting. Tizim buyruqlari band.')
  if(idx<0&&steps.length>=20)throw Error('Menyuga 20 tagacha tugma qo‘shiladi.')
  steps[idx<0?steps.length:idx]=[key,val];dirty=true;drawSteps();restart();closeModal()
 }
 modal(idx<0?'Yangi tugma':'Tugmani tahrirlash',...formField('Tugma nomi',title),...formField('Javob',reply),btn('Saqlash',save,'primary wide','check'))
 title.focus()
}
bind('add',()=>buttonEditor())
function bubble(t,me=false){
 let x=el('div',t,'bubble'+(me?' mine':''));x.append(el('time',new Date().toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'})+(me?' ✓✓':'')))
 $('feed').append(x);while($('feed').children.length>80)$('feed').firstChild.remove();$('feed').scrollTop=$('feed').scrollHeight
}
const shortcuts={'🔎 Qidirish':'/find','📚 Katalog':'/katalog','🎲 Tasodifiy':'/random','⭐ Saqlash':'/save','🗂 Saqlanganlar':'/list','✉️ Murojaat':'/xabar','🗑 Qayddan o‘chirish':'/forget','❔ Yordam':'/yordam','🏠 Bosh menyu':'/start'}
let nextAction=''
async function talk(t){
 if(computing)return
 if(rawDirty)await applyCode()
 
 if(!t)return
 if(sensitive(t))throw Error('Bu yerga token kiritmang.')
 bubble(t,true)
 t=shortcuts[t]||t
 if(t==='🎞 Film topish')t='/find'
 if(t==='🍿 Kechki tanlov')t='/random'
 if(nextAction&&!t.startsWith('/')&&!program?.buttons.includes(t)&&!steps.some(p=>p[0]===t))t=nextAction+' '+t
 nextAction=''
 if(['/save','/find','/forget'].includes(t)){nextAction=t;bubble(t==='/find'?'Qidiriladigan nomni yozing.':'Matn yuboring.');return}
 if(t==='/random'&&!testItems.size){
  const picks=steps.filter(p=>p[1].startsWith('Tavsiya —'))
  if(picks.length){bubble(picks[Math.floor(Math.random()*picks.length)][1]);return}
 }
 const [cmd,...rest]=t.split(' '),arg=rest.join(' ').trim(),k=arg.toLowerCase()
 let a=new Map(rules()).get(t)??testItems.get(t.toLowerCase())??$('fallback').value
 if(cmd==='/add'){
  let [name,...v]=arg.split('|'),val=v.join('|').trim();a='/add Nomi | Tavsif'
  if(name.trim()&&val){testItems.set(name.trim().toLowerCase(),val);a='Katalogga qo‘shildi.'}
 }
 if(cmd==='/del'){testItems.delete(k);a='Katalog yangilandi.'}
 if(cmd==='/save'&&arg){notes=[...new Set([...notes,arg])];a='Saqlandi.'}
 if(cmd==='/forget'){notes=notes.filter(v=>v!==arg);a='Ro‘yxat yangilandi.'}
 if(cmd==='/tasdiq'||cmd==='/bekor'){sessionState.receipt='';bubble(cmd==='/tasdiq'?'Sinov rejimida so‘rov yuborilmaydi.':'So‘rov bekor qilindi.');return}
 if(cmd==='/xabar')a='Sinov rejimida xabar egasiga yuborilmaydi.'
 if(cmd==='/list')a=notes.join('\n')||'Hozircha bo‘sh.'
 if(['/katalog','/find'].includes(cmd))a=[...testItems.keys()].filter(x=>x.includes(k)).join('\n')||'Katalog bo‘sh. /add Nomi | Tavsif bilan yozuv kiriting.'
 if(cmd==='/random')a=[...testItems.values()][Math.floor(Math.random()*testItems.size)]||'Katalog hozircha bo‘sh.'
 if(program&&!testItems.size){
  if(program.buttons.includes('🎥 Film izlash')&&cmd==='/random')t='🍿 Bugungi film'
  if(program.buttons.includes('🎥 Film izlash')&&cmd==='/katalog')t='🎦 Filmlar'
  if(cmd==='/katalog'&&['🍽 Taomlar','🛍 Mahsulotlar'].includes(program.buttons[0]))t=program.buttons[0]
 }
 if(program&&(t!==[cmd,...rest].join(' ')||(cmd==='/find'&&program.buttons.includes('🎥 Film izlash')&&![...testItems.keys()].some(x=>x.includes(k)))||!['/add','/save','/forget','/del','/list','/katalog','/random','/find','/xabar'].includes(cmd))&&!testItems.has(t.toLowerCase())){
  if(t==='/reset'){sessionState={};bubble('Suhbat tozalandi.');return}
  const ver=guestVersion;computing=true
  try{
   let data=await post('/build',{src:program.src,text:t,state:sessionState})
   if(guestVersion!==ver)return
   a=data.msg??new Map(data.pairs).get(t);sessionState=data.state||{}
  }finally{computing=false}
 }
 bubble(a)
}
function restart(){
 nextAction='';$('feed').replaceChildren();guestVersion++
 if(program){
  sessionState=program.state||{}
  bubble('/start',true);bubble(program.msg)
  $('keyboard').replaceChildren(...program.buttons.map(k=>btn(k,()=>talk(k),'')))
  return
 }
 run(()=>talk('/start'))
 $('keyboard').replaceChildren(...[...steps.map(p=>p[0]).filter(k=>k.length<=64).slice(0,20),...Object.keys(shortcuts)].map(k=>btn(k,()=>talk(k),'')))
}
bind('restart',restart)
$('say').onsubmit=e=>{e.preventDefault();run(async()=>{if(rawDirty)await applyCode();await talk($('text').value.trim());$('text').value=''})}
function promptBuilder(){
 let x=field('prompt','','Kino bot kerak\nSalom: Film izlash uchun tugmani bosing\nPremyeralar = Juma kuni yangi filmlar chiqadi\nAloqa = @kanalim',true)
 x.rows=6;x.maxLength=8000
 const go=()=>{
  const lines=x.value.trim().split('\n').map(t=>t.trim()).filter(Boolean)
  if(!lines.length||sensitive(x.value))throw Error('G‘oyani tokensiz yozing.')
  const title=normalize(lines[0])
  const found=ideas.filter(i=>title.includes(normalize(i.name))).sort((a,b)=>b.name.length-a.name.length)[0]
  const pairs=[],seen=new Set();let greeting=''
  for(let line of lines){
   if(/^salom:/i.test(line)){greeting=line.slice(6).trim();continue}
   if(!line.includes('='))continue
   let [k,...v]=line.split('=');k=k.trim();let answer=v.join('=').trim()
   if(!k||!answer||k.length>64||answer.length>1800||seen.has(k)||reserved.includes(k)||pairs.length>=20)throw Error('Har tugma uchun noyob nom va javob yozing. Limit 20 ta.')
   pairs.push([k,answer]);seen.add(k)
  }
  if(!found&&!pairs.length)throw Error('Shablon nomi topilmadi. Masalan, Anime deb yozing yoki “Tugma = Javob” qatorlarini qo‘shing.')
  if(!confirmEdit())return
  closeModal();select(found||ideas[0],true,!!pairs.length||!!greeting)
  if(greeting)$('greet').value=greeting.slice(0,1800)
  else if(!found)$('greet').value='Xush kelibsiz! 👋'
  if(pairs.length)steps=pairs
  dirty=true;drawSteps();restart();toast('Matndan menyu va Python kodi yaratildi.')
 }
 modal('Matndan bot yaratish',el('p','Birinchi qatorda shablon nomini yozing. Maxsus menyu uchun har qatorda “Tugma = Javob” yozing. Ular tayyor tugmalarni almashtiradi.'),x,btn('Botni yaratish',go,'primary wide','spark'))
}
bind('fromText',promptBuilder);bind('smart',promptBuilder)
function download(){
 const code=src()
 modal('Kodni olish',el('p','Python 3.12, o‘z bot tokeningiz va Telegram ID kerak. Erkin Python botlari uchun ZIP ichidagi requirements.txt ni ham o‘rnating.'),
 btn('To‘liq loyiha · ZIP',async()=>{file('BotMakon.zip',await build(code,true));closeModal()},'primary wide','download'),
 btn('BotMakon uchun · reply.py',async()=>{file('reply.py',(await build(code)).src);closeModal()},'border wide','code'),
 el('p','ZIP ichida bot.py, reply.py, start.cmd va yo‘riqnoma bor. Maxfiy kalit va serverdagi ma’lumotlar kiritilmaydi.','mini'))
}
bind('download',download)
bind('importBtn',()=>{sidebar(false);$('file').click()})
$('file').onchange=()=>run(async()=>{
 const f=$('file').files[0];$('file').value='';if(!f||!confirmEdit())return
 if(f.size>65536||!f.name.endsWith('.py'))throw Error('64 KB gacha reply.py faylini tanlang.')
 const d=await build(await f.text())
 if(opened!=='home')project=null
 openData(d);dirty=true;toast(d.adapted?'Matn handlerlari moslashtirildi. Javoblarni tekshiring.':'Kod yuklandi.')
})
function saveDraft(){
 const code=src()
 if(sensitive(code))throw Error('Tokenni kodga kiritmang.')
 if(code.length>65536)throw Error('Qoralama juda katta.')
 const list=read('drafts',[]),id=localDraft||Date.now()
 const title=prompt('Qoralama nomi',list.find(x=>x.id===id)?.title||project?.name||choice.name)
 if(!title?.trim())return
 write('drafts',[{id,title:title.trim().slice(0,80),idea:choice.id,code,at:Date.now()},...list.filter(x=>x.id!==id)])
 localDraft=id;dirty=false;toast('Qoralama shu brauzerda saqlandi.')
}
bind('draft',saveDraft)
function drawDrafts(){
 const list=read('drafts',[]);$('drafts').replaceChildren()
 if(!list.length)$('drafts').append(empty('Hali saqlangan qoralama yo‘q.',btn('Ustaxonaga o‘tish',()=>page('home'),'primary')))
 for(let x of list){
  let a=el('article',null,'pad'),t=el('div',null,'tools')
  t.append(btn('Ochish',async()=>{if(!confirmEdit())return
   project=null;choice=ideas[x.idea-1]||ideas[0];localDraft=x.id
   try{openData(await build(x.code))}catch{select(choice,true);$('src').value=x.code;rawMode(true);rawDirty=true;localDraft=x.id}
  },'primary','edit'),btn('Yuklab olish',()=>file('reply.py',x.code),'border','download'),btn('O‘chirish',()=>{if(confirm('Qoralama o‘chirilsinmi?')){write('drafts',list.filter(d=>d.id!==x.id));drawDrafts()}}))
  a.append(el('h2',x.title),el('p',new Date(x.at).toLocaleString()),t);$('drafts').append(a)
 }
}
function drawAuth(){
 $('auth').innerHTML=icon(signed?'exit':'plane')
 $('auth').append(el('span',mini?'Yopish':signed?'Chiqish':'Kirish'))
}
async function loadBots(){
 bots=await api('list');signed=true;drawAuth();drawBots()
}
function login(next){
 if(!user)throw Error('Telegram ulanmoqda. Sahifani birozdan keyin yangilang.')
 const code=field('otp','','Kirish kodi');code.autocomplete='one-time-code'
 const go=btn('Kirish',async()=>{
  go.disabled=true
  const requested=next===askAI?$('ask').value:null
  try{bots=await api('login',{code:code.value.trim()});signed=true;drawAuth();drawBots();await loadHistory(next===askAI);closeModal();if(next===askAI&&requested!==$('ask').value)return;if(next)await next();else toast('Telegram orqali kirdingiz.')}
  finally{go.disabled=false}
 },'primary wide','plane')
 code.onkeydown=e=>{if(e.key==='Enter')go.click()}
 modal('Telegram orqali kirish',el('p','Bosh botda /panel ni bosing. Uch daqiqalik kirish kodini shu yerga yozing. Bot tokenini kiritmang.'),link('@'+user+' ↗','https://t.me/'+user),...formField('Bir martalik kod',code),go)
}
bind('auth',async()=>{
 if(mini){if(await flushChat())window.Telegram?.WebApp?.close();return}
 if(!signed)return login()
 if(!confirm('Hisobdan chiqasizmi? Saqlanmagan tahrirlar yo‘qoladi.'))return
 if(waiting||!await flushChat())return
 await api('logout');location.reload()
})
async function launch(){
 if(!signed&&mini)throw Error('Telegramda /app orqali Mini App’ni qayta oching.')
 if(!signed)return login(launch)
 let clean=(await build()).src
 const id=project?.id||0
 const token=field('token','','BotFather tokeni');token.type='password';token.autocomplete='new-password'
 const submit=btn(id?'Yangilash':'Botni ulash',async()=>{
  submit.disabled=true
  try{
   const prior=bots.map(x=>x.id)
   bots=await api('save',{id,src:clean,v:project?.v,token:token.value.trim()})
   token.value='';dirty=false;rawDirty=false
   const own=bots.find(x=>id?x.id===id:!prior.includes(x.id))
   project=own||null;drawBots()
   modal(id?'Yangi versiya saqlandi':'Bot ulandi',el('p',own?own.name+' · v'+own.v+' · '+own.state:'Botlarim bo‘limini tekshiring.'),
    ...(own?[link('Telegramda ochish ↗','https://t.me/'+own.name.slice(1))]:[]),
    ...(own?[btn('Admin panel',()=>admin(own),'subtle wide','tune')]:[]),btn('Botlarim',()=>{closeModal();page('mine')},'primary wide'))
   $('launch').querySelector('span').textContent='Yangilash'
   if(own)$('botName').textContent=own.name
  }finally{submit.disabled=false}
 },'primary wide','rocket')
 modal(id?'Botni yangilash':'Telegramga chiqarish',...(id?[el('p',project.name+' uchun yangi kod saqlanadi. Katalog va yozuvlar saqlanib qoladi.')]:[
 el('p','Yangi botni @BotFather orqali yarating. Platforma tokenni shifrlab saqlaydi va botingizni boshqaradi. Faqat o‘zingizga tegishli botni ulang.'),
 link('@BotFather ↗','https://t.me/BotFather'),...formField('Yangi bot tokeni',token)]),submit)
}
bind('launch',launch)
function empty(text,button){let a=el('article',null,'pad'),t=el('div',null,'tools');t.append(button);a.append(el('h2',text),t);return a}
async function showBackup(){
 const target=$('backupState')
 target.textContent='Zaxira tekshirilmoqda…'
 try{
  const response=await fetch('/healthz',{cache:'no-store'})
  if(!response.ok)throw Error()
  const {backup}=await response.json()
  if(!backup?.verified_at)throw Error()
  const when=new Date(backup.verified_at*1000)
  const ago=Date.now()-when.getTime()
  const label=when.toLocaleString('uz-UZ',{year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit'})
  target.textContent=(backup.external?'Alohida bazadagi zaxira':'Asosiy baza ichidagi zaxira')+' · '+label+
   (ago>86400000?' · Zaxira bir kundan eski.':'')+(backup.external?'':' · Tashqi zaxira ulanmagan.')
 }catch{target.textContent='Zaxira hali tasdiqlanmadi.'}
}
function drawBots(){
 $('backupState').hidden=!signed
 if(signed&&opened==='mine')showBackup()
 const owned=$('owned');owned.replaceChildren()
 if(!signed)return owned.append(empty('Botlaringizni ko‘rish uchun kiring.',btn('Telegram orqali kirish',()=>login(),'primary','plane')))
 if(!bots.length)return owned.append(empty('Birinchi botingizni yarating',btn('Shablon tanlash',()=>page('gallery'),'primary')))
 for(let x of bots){
  let a=el('article',null,'pad'),head=el('div',null,'cardtop'),stats=el('p','v'+x.v+'   ·   '+x.messages+' ta xabar (24 soat)   ·   Katalogda '+x.catalog+' ta yozuv'),tools=el('div',null,'tools'),more=el('details'),advanced=el('div',null,'tools')
  const name=link(x.name+' ↗','https://t.me/'+x.name.slice(1));name.className=''
  head.append(name,el('span',x.state,'state'))
  const id=x.id
  const action=async(op,data={})=>{
   bots=await api(op,{id,...data});drawBots();closeModal();toast('Bajarildi.')
  }
  tools.append(btn('Tahrirlash',()=>openBot(x),'primary','edit'),btn('Admin panel',()=>admin(x),'subtle','tune'),btn('Katalog',()=>catalog(x),'border','book'),btn('Versiyalar',()=>historyPanel(x),'border','restart'),btn(x.active?'To‘xtatish':'Ishga tushirish',()=>action('toggle')))
  more.append(el('summary','Zaxira va ulanish'),advanced)
  let input=field('restore'+x.id);input.type='file';input.accept='.bm';input.hidden=true
  input.onchange=()=>run(async()=>{let f=input.files[0];input.value='';if(!f)return
   if(f.size>6900000)throw Error('Nusxa juda katta.')
   if(confirm('Nusxadagi kodni tiklab, yetishmagan yozuvlarni qo‘shaymi?'))await action('restore',{data:await f.text()})})
  advanced.append(input,btn('Nusxa olish',async()=>file('BotMakon-'+id+'-v'+x.v+'.bm',(await api('backup',{id})).data)),btn('Tiklash',()=>input.click()),btn('Tokenni almashtirish',()=>{
    let tk=field('nextToken','','Yangi token');tk.type='password';tk.autocomplete='new-password'
    modal('Tokenni almashtirish',el('p','Faqat '+x.name+' botining yangi tokenini kiriting.'),tk,btn('Ulash',()=>action('reconnect',{token:tk.value.trim()}),'primary wide'))
  }),btn('Python ZIP',async()=>file('BotMakon-'+id+'.zip',await build(x.src,true))))
  a.append(head,stats,tools,more);owned.append(a)
 }
}
async function openBot(x,code=x.src){
 if(!confirmEdit())return
 const data=await build(code)
 choice=ideas.find(i=>data.pairs?.[0]?.[1]?.startsWith(i.name+' botiga'))||ideas[0]
 project=x;localDraft=null;closeModal();openData(data);dirty=code!==x.src
}
async function historyPanel(x){
 let hist=await api('history',{id:x.id})
 let nodes=hist.map(h=>btn('v'+h.v+(x.v===h.v?' · hozirgi':'')+' — tahrirda ochish',()=>openBot(x,h.src),'border wide','code'))
 modal('Versiyalar',el('p','Oldingi kodni ochib tekshiring va “Yangilash” orqali qayta chiqaring. Katalog saqlanadi.'),...nodes)
}
async function catalog(x){
 let id=x.id,rows=await api('catalog',{id})
 let name=field('key','','Nomi'),value=field('value','','Tavsif yoki havola',true),filter=field('searchItems','','Katalogdan izlash'),list=el('div')
 name.maxLength=60;value.maxLength=1800
 function refresh(){
  list.replaceChildren()
  for(let item of rows.filter(i=>normalize(i.key).includes(normalize(filter.value))).slice(0,60)){
   let row=el('div',null,'row')
   row.append(el('b',item.key),btn('Ochish',()=>{name.value=item.key;value.value=item.value;name.focus()},'link'),
     btn('O‘chirish',async()=>{if(confirm(item.key+' o‘chirilsinmi?')){rows=await api('remove',{id,key:item.key});refresh();await loadBots()}},'link'))
   list.append(row)
  }
  if(!list.children.length)list.append(el('p','Yozuv yo‘q.'))
 }
 filter.oninput=refresh;refresh()
 modal(x.name+' katalogi',el('p','Video uchun botingizga /add Nomi izohi bilan video jo‘nating.'),...formField('Nomi',name),...formField('Tavsif',value),
 btn('Katalogga saqlash',async()=>{
  if(rows.some(i=>i.key===name.value.toLowerCase().trim())&&!confirm('Eski tavsif yoki video almashtirilsinmi?'))return
  rows=await api('put',{id,key:name.value,value:value.value});name.value='';value.value='';filter.value='';refresh();await loadBots()
 },'primary wide'),...formField('Qidirish',filter),list)
}
bind('refresh',()=>signed?loadBots():login())
bind('guide',()=>{
 sidebar(false)
 const parts=[
 ['AI qanday ishlaydi?','AI bilan yaratish tugmasini bosing. Model birinchi safar qurilmaga yuklanadi. Kodni ishga tushirishdan oldin tekshiring. AI xato qilishi mumkin.'],
 ['Tayyor Python fayli','reply(text, state) matn qaytaradi. state har bir foydalanuvchiga alohida saqlanadi. Oddiy TeleBot va aiogram matnli handlerlar moslashtiriladi. Tashqi paketlar, tarmoq va polling serverda ishlamaydi. Fayldan tokenni o‘chirib yuklang.'],
 ['Admin va obuna','Botlarim → Admin panel. Avval botni kanalda admin qiling. O‘z botingizda /admin orqali ham boshqaring. Faqat egasi admin va kanallarni o‘zgartira oladi.'],
 ['Botni qanday yarataman?','Shablon tanlang. Salomlashuv va tugmalarni o‘zgartiring. Suhbatda natijani tekshiring. Sinov yozuvlari Telegramga ko‘chmaydi.'],
 ['Qanday kod yoziladi?','Matndan yaratish shablon nomini taniydi va “Tugma = Javob” qatorlarini Python qoidalariga aylantiradi. O‘zingiz yozgan reply.py faylini ham yuklay olasiz. Ixtiyoriy skript va tashqi kutubxonalar hostingda ishlamaydi.'],
 ['Telegramga ulash','/panel yordamida kiring. @BotFather orqali alohida bot yarating. Ishga tushirishni bosing va yangi botning tokenini kiriting. Tokenni kodga yozmang.'],
 ['Katalog va murojaatlar','/add Nomi | Tavsif — qo‘shish. Video izohiga /add Nomi yozing. /del Nomi — o‘chirish. /katalog, /find so‘z, /random — qidirish. /save matn, /forget matn, /list — shaxsiy yozuvlar. /xabar matn — Telegram ID bilan bot egasiga yuborish.'],
 ['Zaxira va hosting','Botlarim → Zaxira va ulanish. .bm faylini bir xil bot, egasi va server kaliti yordamida tiklang. Video ID saqlanadi. Bepul server uyqudan kechikib uyg‘onishi mumkin. Bepul baza 30 kunlik, muddat tugashidan oldin nusxa oling.']
 ].map(([title,body])=>{let d=el('details');d.append(el('summary',title),el('p',body));return d})
 parts[0].open=true;modal('Qo‘llanma',...parts)
})
async function init(){
 const startAI=mini||new URLSearchParams(location.search).has('ai')
 const r=await fetch('/studio')
 if(!r.ok)throw Error('Sahifani yangilang.')
 const data=await r.json();ideas=data.ideas;user=data.username;cloud=data.cloud;setupLab()
 $('telegram').href='https://t.me/'+(user||'BotMakonRasmiy_bot')
 for(let group of new Set(ideas.map(i=>i.group)))$('group').append(new Option(group,group))
 const id=Number(new URLSearchParams(location.search).get('idea'))
 select(ideas[id-1]||ideas[0],true)
 if(startAI)page('lab')
 lock(true)
 if(mini){
  for(const brand of all('a.brand'))brand.onclick=e=>{e.preventDefault();page('home')}
  drawAuth()
  const web=window.Telegram?.WebApp
  if(web){
   web.ready();web.expand();theme(web.colorScheme==='dark')
   web.onEvent('themeChanged',()=>theme(web.colorScheme==='dark'))
   web.BackButton.onClick(()=>{if($('sidebar').classList.contains('open'))sidebar(false);else if(opened!=='lab')page('lab');else web.close()})
   web.BackButton.show()
  }
  if(web?.initData){
   try{miniSession=(await post('/mini/session',{initData:web.initData})).session;await loadBots()}
   catch{toast('Mini App’ni Telegram menyusidan qayta oching.')}
  }
 }else try{await loadBots()}catch{drawAuth()}
 if(!user)setTimeout(async()=>{try{const r=await fetch('/studio');user=(await r.json()).username}catch{}},4000)
 await loadHistory()
 if(opened==='lab'&&innerWidth>950)$('ask').focus({preventScroll:true})
}

async function admin(x){
 const id=x.id,data=await api('controls',{id})
 let team=field('team',data.admins.join(', '),'123456789, 987654321')
 let channels=field('channels',data.channels.join(', '),'@kanal1, @kanal2')
 const split=x=>x.value.split(/[,\s]+/).filter(Boolean)
 let save=btn('Sozlamalarni saqlash',async()=>{
  save.disabled=true
  try{
   await api('configure',{id,admins:split(team),channels:split(channels)})
   closeModal();toast('Admin va obuna sozlamalari saqlandi.')
  }finally{save.disabled=false}
 },'primary wide','check')
 modal('Admin panel · '+x.name,el('p','Bot egasi sozlamalarni boshqaradi. Adminlar katalogga matn va video qo‘shishi yoki o‘chirishi mumkin.'),
  ...formField('Adminlar · 8 tagacha Telegram ID',team),el('p','ID olish uchun bosh botga /id yuboring.','mini'),
  ...formField('Majburiy obuna · 4 tagacha ochiq kanal',channels),
  el('p','Botni har bir kanalda administrator qiling. A’zolik har xabarda tekshiriladi. Egasi va adminlar bundan ozod. Bo‘sh qoldirsangiz, majburiy obuna o‘chadi.','mini'),save)
}
bind('uploadHero',()=>$('file').click())
const chat=[],versions=[]
let versionIndex=-1,currentPath='',waiting=false
const projectNow=()=>versions[versionIndex]
function setupLab(){
 if(cloud){$('engine').append(new Option('Groq · server','cloud'));$('engine').value='cloud'}
 hint();resetLab()
}
function hint(){
 $('noticeAI').textContent=$('engine').value==='cloud'?'Suhbat va kod Groq’ga yuboriladi. Token yozmang.':'Qwen birinchi safar ≈650 MB yuklaydi. Token yubormang.'
}
function message(role,text,track=true){
 const row=el('div',text,'talk '+role)
 if(track){$('thread').querySelector('.welcome')?.remove();chat.push({role,content:text})}
 $('thread').append(row);$('thread').scrollTop=$('thread').scrollHeight
 return row
}
function resetLab(){
 chat.length=0;versions.length=0;versionIndex=-1
 $('thread').replaceChildren();$('revision').replaceChildren();$('ask').value=''
 const box=el('div',null,'welcome')
 box.append(el('strong','Qanday bot yaratamiz?'),el('span','G‘oyangizni yozing yoki birini tanlab moslang.'))
 for(const [label,prompt,icon] of [
  ['Buyurtma va yetkazish','Pishiriqlar do‘koni uchun bot yoz. Tort turini, porsiya sonini, yetkazish vaqtini va manzilni so‘ra. Yakuniy narxni hisoblab, tasdiqdan keyin egasiga yubor.','plane'],
  ['Kino va anime qidiruvi','Kino va anime katalogi yarat. Janr, nom va yil bo‘yicha qidiruv, baholash, sevimlilar va keyingi qismni saqlash bo‘lsin.','grid'],
  ['Test va natijalar','Ingliz tilidan 15 savol bilan test bot yarat. Xatolarni tushuntirsin, takrorlashga bersin va eng yaxshi natijamni saqlasin.','book']
 ])box.append(btn(label,()=>{$('ask').value=prompt;changedChat();$('ask').focus()},'border',icon))
 $('thread').append(box)
 drawFiles();lock(false)
}

function lock(on){
 waiting=on
 for(let id of ['sendAI','fresh','engine','revision','ask','createAI','newChat','reloadChats','auth','importThread','exportThread','editAI'])$(id).disabled=on
 $('purpose').disabled=on||versions.length>0
 for(let id of ['saveAI','copyAI','openAI','zipAI'])$(id).disabled=on||!projectNow()||(id==='zipAI'&&!!projectNow()?.error)
}
function showPath(k){
 currentPath=k
 $('sourceAI').value=projectNow()?.files[k]||''
 for(let b of $('fileTabs').children)b.classList.toggle('chosenFile',b.textContent===k)
 $('sourceAI').scrollTop=0
}
function drawFiles(){
 const v=projectNow()
 $('emptyProject').hidden=!!v
 for(const node of [$('fileTabs'),$('sourceAI'),$('diffAI'),document.querySelector('.filespace .tools')])node.hidden=!v
 $('fileTabs').replaceChildren(...Object.keys(v?.files||{}).map(k=>btn(k,()=>{showPath(k);changedChat()},'')))
 showPath(v?.path||'')
 $('revision').hidden=!v
 $('openAI').hidden=!!v?.full
 $('zipAI').disabled=!v||!!v.error
 $('diffAI').textContent=v?.error||v?.diff||'Hozircha fayl yo‘q.'
 $('diffAI').classList.toggle('bad',!!v?.error)
}
$('revision').onchange=()=>{versionIndex=Number($('revision').value);drawFiles();changedChat()}
function deviceChat(task,history,src,full,progress){
 return new Promise((resolve,reject)=>{
  const w=new Worker('/assets/infer.js',{type:'module'})
  w.onerror=()=>{w.terminate();reject(Error('Qwen yuklanmadi. Internet va brauzer xotirasini tekshiring.'))}
  w.onmessage=({data})=>{
   progress.textContent=data.status
   if(data.failed||data.code)w.terminate()
   if(data.failed)reject(Error(data.status))
   else if(data.code){
    let python=/^(def |import |from |BUTTONS\s*=)/m.test(data.code)
    resolve({answer:python?'Qwen yangi kod yozdi. Natijani tekshiring.':data.code,code:python?data.code:''})
   }
  }
  w.postMessage({task,history,src,full})
 })
}
async function askAI(){
 const task=$('ask').value.trim(),server=$('engine').value==='cloud'
 if(waiting||!task)return
 if(sensitive(task))throw Error('Token yoki kalit yubormang.')
 if(mini&&server&&!signed)throw Error('Telegramda /app orqali Mini App’ni qayta oching.')
 if(server&&!signed)return login(askAI)
 if(!tid)throw Error('Avval suhbatni oching.')
 const full=$('purpose').value==='full',prior=projectNow(),history=chat.slice(-16),src=prior?.src||''
 if(prior&&prior.history)history.splice(0,history.length,...prior.history)
 changedChat(true);lock(true);$('ask').value=''
 message('user',task)
 const response=message('assistant','AI javob tayyorlamoqda…',false)
 try{
  const res=server?await api('chat',{prompt:task,history,src,full}):await deviceChat(task,history,src,full,response)
  if(sensitive(res.code||'')||sensitive(res.answer||''))throw Error('Natijada kalitga o‘xshash qiymat bor. Boshqa so‘rov yozing.')
  response.textContent=res.answer
  const follow=[...history,{role:'user',content:task},{role:'assistant',content:res.answer}].slice(-16)
  chat.push({role:'assistant',content:res.answer})
  if(!res.code||res.code.trim()===src.trim()){
   if(prior)prior.history=follow
   if(res.code)response.textContent+='\nKod o‘zgarmadi.'
   return
  }
  const path=full?'bot.py':'reply.py'
  let files,error=''
  try{files=await post('/project',{src:res.code,full})}
  catch(e){error=e.message;files={[path]:res.code};response.textContent+='\nTekshiruv: '+error;follow.at(-1).content+=' Validation failed: '+error}
  const old=src.split('\n'),next=res.code.split('\n')
  const changes=(a,b)=>{const remaining=b.slice();return a.filter(l=>{let i=remaining.indexOf(l);if(i<0)return true;remaining.splice(i,1);return false}).length}
  let diff=prior?'v'+(versionIndex+1)+' ga nisbatan  +'+changes(next,old)+'  −'+changes(old,next)+' qator':next.length+' qator'
  versions.push({src:res.code,path,files,error,full,history:follow,diff:diff+' · '+Object.keys(files).length+' ta fayl'})
  versionIndex=versions.length-1;$('revision').append(new Option('v'+versions.length,versionIndex));$('revision').value=versionIndex
  drawFiles()
  if(innerWidth<=950)response.append(btn('Kodni ko‘rish',()=>document.querySelector('.filespace').scrollIntoView(),'link'))
 }catch(e){response.textContent=e.message;$('ask').value=task;chat.pop()}
 finally{changedChat(true);lock(false);$('zipAI').disabled=!projectNow()||!!projectNow()?.error;$('thread').scrollTop=$('thread').scrollHeight}
}
bind('createAI',async()=>{
 const text=$('aiText').value.trim()
 if(waiting||!owner)return
 if(text){await switchChat('');if(dirtyChat)return;$('ask').value=text;changedChat()}
 page('lab');$('ask').focus()
 if(text&&$('engine').value==='cloud')return askAI()
})
bind('editAI',async()=>{
 if(waiting||!owner)return
 const code=src()
 if(sensitive(code)||code.length>18000)throw Error('Tokenni olib tashlang. AI tahriri uchun 18 000 belgigacha kod tanlang.')
 const files=await post('/project',{src:code,full:false})
 await switchChat('')
 if(dirtyChat||waiting)return
 const title=project?.name||(program?.src===choice.src?choice.name:'Python')
 message('user',title+' botini tahrirlash')
 message('assistant','Loyiha v1 sifatida ochildi. Qaysi funksiyani qo‘shamiz yoki o‘zgartiramiz?')
 versions.push({src:code,path:'reply.py',files,error:'',full:false,history:chat.slice(),diff:code.split('\n').length+' qator · '+Object.keys(files).length+' ta fayl'})
 versionIndex=0;$('revision').append(new Option('v1',0));drawFiles();lock(false);changedChat(true);$('ask').focus()
})
bind('sendAI',askAI)
$('ask').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing&&innerWidth>740){e.preventDefault();run(askAI)}}
bind('saveAI',()=>file(currentPath,$('sourceAI').value))
bind('copyAI',async()=>{await navigator.clipboard.writeText($('sourceAI').value);toast('Kod nusxalandi.')})
bind('zipAI',async()=>{let {src,full}=projectNow();file('BotMakon-v'+(versionIndex+1)+'.zip',await post('/project',{src,full,zip:true},true))})
bind('openAI',async()=>{let data=await build(projectNow().src);if(!confirmEdit())return;choice=ideas[0];project=null;localDraft=null;openData(data);dirty=true})
// One active editor. Writes are serialized; never replace a newer remote revision.
let owner='',recent=[],tid='',rev=0,dirtyChat=false,saving=null,saveTimer,change=0
const pendingKey=()=> 'bm:pending:'+owner
const lastKey=()=> 'lastChat:'+owner
const snapshot=()=>({chat,versions,versionIndex,currentPath,engine:$('engine').value,purpose:$('purpose').value,draft:$('ask').value})
function statusChat(text,retry=false){
 $('syncState').classList.toggle('saved',text==='Hisobga saqlandi')
 $('syncState').classList.toggle('failed',retry)
 $('syncState').textContent=text
 $('retrySave').hidden=!retry
}
function synced(){
 statusChat(owner==='guest'?'Faqat shu brauzerda saqlanadi':rev?'Hisobga saqlandi':'Telegram hisobiga saqlanadi')
}
function renderChats(){
 const list=$('chatList'),query=$('filterChats').value.trim().toLowerCase()
 list.replaceChildren()
 recent.sort((a,b)=>b.at-a.at)
 for(const item of recent){
  if(!item.title.toLowerCase().includes(query))continue
  const b=btn('',()=>switchChat(item.key),'')
  b.title=item.title
  b.setAttribute('aria-current',String(item.key===tid))
  const date=new Date(item.at),day=date.getDate()+' '+['yan','fev','mar','apr','may','iyn','iyl','avg','sen','okt','noy','dek'][date.getMonth()]
  b.append(el('span',item.title),el('time',day+' · '+new Date(item.at).toTimeString().slice(0,5)))
  list.append(b)
 }
 if(!list.children.length)list.append(el('p',query?'Suhbat topilmadi':'Hozircha suhbat yo‘q'))
}
function indexChat(item){
 recent=[item,...recent.filter(i=>i.key!==item.key)]
 renderChats()
 try{write(lastKey(),tid)}catch{}
}
function cachePending(){
 try{sessionStorage.setItem(pendingKey(),JSON.stringify({key:tid,rev,data:snapshot()}))}catch{}
}
function changedChat(now=false){
 if(!owner||!tid||(!rev&&!chat.length&&!$('ask').value&&!dirtyChat))return
 clearTimeout(saveTimer)
 if(sensitive($('ask').value)){statusChat('Kalit yoki token saqlanmaydi. Uni olib tashlang.');return}
 dirtyChat=true;change++
 statusChat('Saqlanmoqda…')
 if(owner==='guest'){
  try{
   const data=snapshot()
   write('guest:'+tid,{data,rev:rev+1})
   const item={key:tid,at:Date.now(),rev:++rev,title:(chat[0]?.content||data.draft).trim().slice(0,90)||'Qoralama'}
   indexChat(item);write('guestList',recent);dirtyChat=false;synced()
  }catch{statusChat('Brauzer xotirasi yetarli emas. ZIP oling.',true)}
  return
 }
 cachePending()
 if(now)flushChat()
 else saveTimer=setTimeout(flushChat,600)
}
async function flushChat(){
 clearTimeout(saveTimer)
 if(saving)return saving
 if(!dirtyChat)return true
 if(sensitive($('ask').value))return false
 if(owner==='guest'){changedChat();return !dirtyChat}
 saving=(async()=>{
  try{
   while(dirtyChat){
    if(sensitive($('ask').value))return false
    const seq=change
    let item
    try{item=await api('saveThread',{uid:owner,key:tid,rev,data:snapshot()})}
    catch(e){
     if(e.status!==409)throw e
     tid=crypto.randomUUID();rev=0;cachePending()
     toast('Boshqa qurilmada tahrir bor. Sizning nusxangiz alohida saqlanadi.')
     continue
    }
    rev=item.rev;indexChat(item)
    dirtyChat=seq!==change
    if(dirtyChat)cachePending()
   }
   try{sessionStorage.removeItem(pendingKey())}catch{}
   synced();return true
  }catch(e){statusChat('Saqlanmadi. '+e.message,true);return false}
 })()
 try{return await saving}finally{saving=null}
}
function restoreChat(key,record){
 tid=key||crypto.randomUUID();rev=record?.rev||0
 resetLab()
 const d=record?.data
 $('purpose').value=d?.purpose==='full'?'full':'host'
 if(d?.engine&&[...$('engine').options].some(o=>o.value===d.engine))$('engine').value=d.engine
 hint()
 if(d){
  $('ask').value=d.draft||''
  if(d.versions.length)$('thread').querySelector('.welcome')?.remove()
  for(const m of d.chat)message(m.role,m.content)
  for(const v of d.versions){
   $('revision').append(new Option('v'+(versions.length+1),versions.length))
   versions.push(v)
  }
  versionIndex=versions[d.versionIndex]?d.versionIndex:versions.length-1
  $('revision').value=versionIndex;drawFiles()
  if(projectNow()?.files[d.currentPath])showPath(d.currentPath)
 }
 try{write(lastKey(),key)}catch{}
 renderChats();synced()
 requestAnimationFrame(()=>{$('thread').scrollTop=$('thread').scrollHeight})
}
async function openRecord(key){
 const record=!key?null:owner==='guest'?read('guest:'+key,null):await api('thread',{uid:owner,key})
 if(key&&!record)throw Error('Suhbat topilmadi.')
 restoreChat(key,record)
}
async function loadHistory(continueGuest=false){
 clearTimeout(saveTimer)
 const carry=continueGuest&&owner==='guest'?JSON.parse(JSON.stringify(snapshot())):null
 lock(true)
 try{
  const list=signed?await api('threads'):{uid:'guest',items:read('guestList',[])}
  const same=owner===list.uid
  owner=list.uid;recent=list.items
  if(same&&dirtyChat){await flushChat();renderChats();return}
  if(!same){resetLab();tid='';rev=0;renderChats()}
  dirtyChat=false
  let pending
  try{pending=JSON.parse(sessionStorage.getItem(pendingKey()))}catch{}
  if(pending){
   const item=recent.find(t=>t.key===pending.key)
   const remote=item&&item.rev>pending.rev?await api('thread',{uid:owner,key:pending.key}):null
   if(remote&&JSON.stringify(remote.data)===JSON.stringify(pending.data)){
    restoreChat(pending.key,remote)
    sessionStorage.removeItem(pendingKey())
   }else{restoreChat(pending.key,pending);changedChat(true)}
  }else if(carry){
   restoreChat('',{data:carry});changedChat(true)
  }else{
   const last=read(lastKey(),null)
   await openRecord(recent.find(t=>t.key===last)?.key||recent[0]?.key||'')
  }
 }catch(e){statusChat('Tarix yuklanmadi. '+e.message);throw e}
 finally{lock(false)}
}
async function switchChat(key){
 if(waiting||!owner)return
 lock(true)
 try{
  if(!await flushChat())return
  await openRecord(key)
  $('filterChats').value='';renderChats();page('lab')
  if(!key&&innerWidth>740)$('ask').focus()
 }finally{lock(false)}
}
bind('fresh',()=>switchChat(''))
bind('newChat',()=>switchChat(''))
bind('pastChats',()=>{sidebar(true);$('recent').scrollIntoView({block:'start'})})
bind('reloadChats',async()=>{if(waiting)return;if(!signed&&owner!=='guest')return login();await loadHistory()})
bind('retrySave',()=>signed||owner==='guest'?flushChat():login())
$('filterChats').oninput=renderChats
$('ask').oninput=()=>changedChat()
$('purpose').onchange=()=>changedChat()
$('engine').onchange=()=>{hint();changedChat()}
window.addEventListener('online',()=>{if(dirtyChat)flushChat()})
document.addEventListener('visibilitychange',()=>{if(document.hidden&&dirtyChat)flushChat()})
bind('exportThread',()=>{
 if(waiting||!owner)return
 const data=JSON.stringify({format:'botmakon-1',data:snapshot()})
 if(sensitive(data))throw Error('Maxfiy kalitni olib tashlang.')
 if(!chat.length&&!versions.length&&!$('ask').value)throw Error('Suhbat hali bo‘sh.')
 file('BotMakon-'+tid.slice(0,8)+'.json',new Blob([data],{type:'application/json'}))
})
bind('importThread',()=>$('chatFile').click())
$('chatFile').onchange=()=>run(async()=>{
 const input=$('chatFile'),f=input.files[0]
 input.value=''
 if(!f||waiting||!owner)return
 if(f.size>4100000)throw Error('4 MB gacha suhbat nusxasini tanlang.')
 let d
 try{
  const raw=await f.text(),backup=JSON.parse(raw)
  if(backup.format!=='botmakon-1'||sensitive(raw))throw Error()
  d=backup.data
  const turn=m=>m&&['user','assistant'].includes(m.role)&&typeof m.content==='string'
  const valid=v=>v&&typeof v.src==='string'&&v.full===(d.purpose==='full')&&
   v.path===(v.full?'bot.py':'reply.py')&&v.files&&typeof v.files[v.path]==='string'&&
   Object.entries(v.files).every(([k,text])=>/^[a-zA-Z0-9_.-]{1,80}$/.test(k)&&typeof text==='string')&&
   Array.isArray(v.history)&&v.history.every(turn)
  if(!Array.isArray(d.chat)||!d.chat.every(turn)||d.chat.length>5000||typeof d.draft!=='string'||
     !Array.isArray(d.versions)||!d.versions.every(valid)||!Number.isInteger(d.versionIndex)||
     (d.versions.length&&!d.versions[d.versionIndex]))throw Error()
 }catch{throw Error('BotMakon suhbat nusxasi xato yoki maxfiy kalit bor.')}
 if(!confirm('Yozishmalar va kodni yangi suhbatga tiklaysizmi? Faqat ishonchli faylni oching.'))return
 if(waiting||!await flushChat())return
 restoreChat('',{data:d})
 changedChat(true);page('lab')
})
lock(true)
run(init)

