'use strict';
let home=true,scope=new Set(),liveMode=false,startMs=0,delay,progressTimer;
const albumNames=()=>[...new Set([...items,...errors].map(x=>x.album))].sort().reverse();
const inScope=x=>!scope.size||scope.has(x.album);
const scopeKey=()=>scope.size===1?[...scope][0]:scope.size?JSON.stringify([...scope].sort()):'*';
const pretty=a=>a.replace(/^\d+[-_]/,'');
const isLive=()=>liveMode&&cur?.frames[j]?.live!=null;
function displayFrame(x,k){
 const f=x.frames[k];
 if(x.pick===f.file&&x.startMs!=null){
  return {...f,start:x.startMs/1000,stop:(x.startMs+3000)/1000,custom:true}
 }
 return f
}
function showWork(){home=false;setView()}
function setView(){
 $('shelf').hidden=!home;$('work').hidden=home;$('scopebar').hidden=home;
 $('home').classList.toggle('on',home);$('export').hidden=home
}
function drawAlbums(){
 setView();
 const names=albumNames();
 $('scopeBtn').innerHTML=icon('folder')+esc(scope.size?[...scope].map(pretty).join('、'):tr('全部活动'))+' ▾';
 $('scopeText').textContent=(english?"Scope · ":'搜索范围 · ')+(scope.size||names.length)+(english?((scope.size||names.length)===1?' album':' albums'):' 个活动');
 $('albums').innerHTML=['',...names].map((a,i)=>'<button data-album="'+i+'" class="'+(!home&&(a?scope.has(a):!scope.size)?'on':'')+'">'+icon(i?'folder':'grid',15)+'<span>'+esc(a?pretty(a):tr('全部活动'))+'</span><em>'+items.filter(x=>!a||x.album===a).length+'</em></button>').join('');
}
function enter(names=[]){
 scope=new Set(names);showWork();closeNav();reset();cover();scrollTo(0,0)
}
function drawShelf(){
 const names=albumNames();
 $('overview').textContent=names.length+(english?(names.length===1?" album / ":" albums / "):' 个活动　 /　 ')+items.length+(english?" readable clips /　 ":' 条可读素材　 /　 ')+fmt(Math.round(items.reduce((n,x)=>n+x.duration,0)))+(english?" total":' 总时长');
 $('books').innerHTML=names.map((name,i)=>{
  const a=items.filter(x=>x.album===name), playable=a.filter(x=>x.frames.length);
  let [id,k]=saved()[name]||[],x=playable.find(x=>x.id===id&&x.frames[k]);
  if(!x){x=playable.sort((u,v)=>heroRank(v)-heroRank(u))[0];k=x?.best||0}
  let days=[...new Set(a.map(x=>x.date.slice(0,10)).filter(d=>/^\d{4}-\d{2}-\d{2}$/.test(d)))].sort();
  const preview=x?'<img alt="" src="'+photo(x.frames[k])+'"><img alt="" loading="lazy" src="/still?id='+x.id+'&j='+k+'">':'';
  const shots=[],pool=playable.filter(y=>y!==x).sort((a,b)=>heroRank(b)-heroRank(a));
  for(const y of pool){
   const sub=y.frames[y.best||0].subject;
   if(sub===tr('人物')||shots.some(z=>z.frames[z.best||0].subject===sub))continue;
   shots.push(y);if(shots.length===3)break
  }
  for(const y of pool){if(shots.length===3)break;if(!shots.includes(y))shots.push(y)}
  return '<button class="book" data-book="'+i+'"><div class="coverArt">'+preview+'<span>'+esc(days.length>1?days[0]+' — '+days.at(-1):days[0]||tr(a.length?'日期未知':'无可读素材'))+'</span><b>'+esc(pretty(name))+'</b></div><div class="bookRow">'+shots.map(y=>'<img alt="" src="'+photo(y.frames[y.best||0])+'">').join('')+'</div><div class="bookStats">'+icon('film')+a.length+(english?" clips　":' 条素材　')+fmt(Math.round(a.reduce((n,x)=>n+x.duration,0)))+'<div class="push"></div>'+icon('live')+a.filter(x=>!x.skip&&x.frames.some(f=>f.live!=null)).length+(english?" Live picks ":' 条 Live 候选 ')+icon('right')+'</div></button>'
 }).join('')+(english?"<button id=\"newAlbum\">+ Import a folder</button>":'<button id="newAlbum">＋　导入新活动</button>');
 button('newAlbum',()=>$('importBtn').click())
}
button('home',()=>{home=true;scope.clear();closeNav();reset();cover();scrollTo(0,0)});
button('browseAll',()=>enter());
$('books').onclick=e=>{let b=e.target.closest('[data-book]');if(b)enter([albumNames()[+b.dataset.book]])};
$('albums').onclick=e=>{let b=e.target.closest('[data-album]');if(b)enter(+b.dataset.album?[albumNames()[+b.dataset.album-1]]:[])};
button('sparkOpen',()=>{
 const names=albumNames();
 if(!names.length){$('importBtn').click();return}
 if(names.length===1){enter(names);$('briefOpen').click();return}
 $('scopeBtn').click()
});
button('scopeBtn',()=>{
 $('checks').innerHTML=albumNames().map((name,i)=>'<label><input type="checkbox" value="'+i+'" '+(scope.has(name)?'checked':'')+'>'+esc(name)+'</label>').join('');
 $('chooseScope').showModal()
});
button('cancelScope',()=>$('chooseScope').close());
function changeScope(names){
 $('chooseScope').close();
 if(home){enter(names);$('briefOpen').click();return}
 scope=new Set(names);page=0;day=group='';cover();render()
}
button('allScopes',()=>changeScope([]));
button('applyScope',()=>changeScope([...$('checks').querySelectorAll(':checked')].map(x=>albumNames()[+x.value])));
function compareGroup(id){
 const a=findResults(true).filter(r=>r.x.group===id);
 $('pairs').innerHTML=a.map(({x,k,f},n)=>'<div><button class="inspectPair" data-pair="'+n+'"><img src="'+photo(f)+(english?"\" alt=\"View clip\">":'" alt="查看镜头">')+esc(code(x))+' · '+time(f.t)+(english?"　Visual ":'　美学 ')+(f.beauty??'–')+'</button><button data-pin="'+n+'">'+(x.star?tr('取消收藏'):tr('收藏此镜头'))+'</button></div>').join('');
 $('pairs').onclick=async e=>{
  const b=e.target.closest('button');if(!b)return;
  if(b.dataset.pair!=null){$('compare').close();group=id;page=0;render();openItem(a[+b.dataset.pair]);return}
  let {x,f}=a[+b.dataset.pin];const before={star:x.star,pick:x.pick,startMs:x.startMs};
  x.star=+!x.star;x.pick=x.star?f.file:null;x.startMs=x.star&&tab===1?Math.round(f.start*1000):null;
  try{await save(x);b.textContent=x.star?tr('取消收藏'):tr('收藏此镜头')}catch{Object.assign(x,before);b.textContent=tr('保存失败')}
 };
 $('compare').showModal()
}
button('endCompare',()=>$('compare').close());

// All times passed to the server are integer milliseconds in the original video.
function setupRange(f){
 clearTimeout(delay);
 const active=isLive();
 $('trim').hidden=!active;
 $('play').innerHTML=icon('play')+(active?tr('循环播放 3 秒'):tr('播放全片'));
 $('context').textContent=active?tr('查看前后画面'):tr('预览附近 6 秒');
 $('range').max=Math.max(0,Math.floor(cur.duration*1000)-3000);
 startMs=Math.min(+$('range').max,Math.round((f.start||0)*1000));
}
function updateRange(){
 const end=startMs+3000,t=startMs/1000;
 $('range').value=startMs;
 $('range').setAttribute('aria-valuetext',time(t)+(english?" to ":' 至 ')+time(end/1000));
 $('band').style.left=(100*t/cur.duration)+'%';
 $('band').style.width=(300/cur.duration)+'%';
 $('spanTime').textContent=time(t)+' – '+time(end/1000);
 $('middle').textContent=(english?"Middle ":'中间帧 ')+time(t+1.5);
 $('minus').disabled=!startMs;$('plus').disabled=startMs>=+$('range').max;
 $('live').innerHTML=icon('live')+(english?"　Live · 3 seconds<b>":'　Live · 固定 3 秒<b>')+time(t)+' – '+time(end/1000)+'</b><div class="sub">'+(startMs===Math.round(cur.frames[j].start*1000)?tr('推荐区间 · 以中间帧为封面'):tr('手动区间 · 评分仍对应原推荐帧'))+'</div>';
 flags()
}
function middle(){
 clearTimeout(delay);stop();let token=ticket;
 $('stage').textContent=tr('读取中间帧…');
 const img=new Image();img.alt=tr('当前 3 秒区间的中间帧');
 img.onload=()=>{if(token===ticket)$('stage').replaceChildren(img)};
 img.onerror=()=>{if(token===ticket)$('stage').textContent=tr('中间帧读取失败')};
 img.src='/still?id='+cur.id+'&j='+j+'&ms='+startMs
}
function adjust(ms){
 startMs=Math.max(0,Math.min(+$('range').max,ms));
 updateRange();clearTimeout(delay);delay=setTimeout(middle,140)
}
$('range').oninput=e=>adjust(+e.target.value);
let dragOffset=null;
function pointerMs(e){
 const r=$('rail').getBoundingClientRect();
 return Math.round((e.clientX-r.left)/r.width*cur.duration*1000)
}
$('range').onpointerdown=e=>{
 if(e.button!==0)return;
 e.preventDefault();$('range').focus();$('range').setPointerCapture(e.pointerId);
 const at=pointerMs(e);
 dragOffset=at>=startMs&&at<=startMs+3000?at-startMs:1500;
 adjust(at-dragOffset)
};
$('range').onpointermove=e=>{if(dragOffset!=null)adjust(pointerMs(e)-dragOffset)};
$('range').onlostpointercapture=()=>{dragOffset=null};
$('range').onpointerup=()=>{dragOffset=null};

button('minus',()=>adjust(startMs-100));button('plus',()=>adjust(startMs+100));
button('resetRange',()=>adjust(Math.round(cur.frames[j].start*1000)));
button('showMiddle',middle);button('context',()=>play('context'));

// Import runs in a separate local process. No browser file upload is involved.
button('importBtn',()=>$('importDialog').showModal());
button('cancelImport',()=>$('importDialog').close());
button('pickFolder',()=>beginImport(''));
button('runImport',()=>{let path=$('folderPath').value.trim();if(path)beginImport(path);else $('folderPath').focus()});
async function beginImport(folder){
 $('importDialog').close();
 try{await post('/import',{folder});scrollTo(0,0);await poll(true)}catch{toast(tr('未能启动入库，请检查本地服务'))}
}
async function poll(watch=false){
 clearTimeout(progressTimer);let s=await api('/progress');
 if(s.phase!=='running'&&!watch)return;
 const expanded=$('job').querySelector('details')?.open;
 const busy=s.phase==='running';$('importBtn').disabled=busy;$('job').hidden=false;
 $('job').innerHTML='<div class="line"><b>'+esc(s.album||tr('导入活动'))+'</b><span>'+esc(tr(s.message))+'</span><div class="push"></div>'+(busy?(s.step||0)+' / 6':(english?"<button id=\"dismiss\">Close</button>":'<button id="dismiss">关闭</button>'))+'</div>';
 const steps=document.createElement('div');steps.className='importSteps';
 const phases=['登记原片与查重','提取关键帧','分析画面变化','建立语义索引','分析运动与景别','更新素材清单'];
 phases.forEach((title,i)=>{
   const cell=document.createElement('div'),meter=document.createElement('progress');
   const skipped=i===3&&s.skipped;
   const pct=i+1<s.step?100:i+1===s.step?s.percent||0:0;
   cell.classList.toggle('current',i+1===s.step&&busy);
   meter.max=100;meter.value=skipped?0:pct;meter.setAttribute('aria-label',tr(title));
   cell.append(tr(title),meter,skipped?(english?'No model · skipped':'无模型 · 跳过'):pct+'%');
   steps.append(cell)
 });
 if(s.step){
   const why=document.createElement('details'),title=document.createElement('summary');
   title.textContent=english?'How local analysis works':'这六步在做什么？';
   why.open=!!expanded;
   why.append(title);
   const notes=english?[
     'Read camera and color metadata. Identify changed files and duplicates.',
     'Sample small reference images and measure brightness and detail.',
     'Compare composition and color. Sample extra frames when the view changes.',
     'An optional local model indexes images for visual search.',
     'Estimate stability, shot size and useful three-second windows.',
     'Combine the local index, groups and saved selections. The agent handles creative choices later.'
   ]:[
     '读取机型、色彩模式和时长，检查文件是否新增、变更或重复。',
     '抽取低清代表帧，记录明暗和细节。',
     '比较构图、颜色和边缘，在变化明显处补抽帧。',
     '用本机视觉模型建立画面搜索索引。未安装模型时跳过。',
     '估算稳定性和三秒选区，有模型时辅助判断主体与景别。',
     '合并相似组、收藏和手动选区，写入本地清单。创意取舍留给剪辑助手。'
   ];
   notes.forEach((line,i)=>{const p=document.createElement('div');p.textContent=(i+1)+' · '+line;why.append(p)});
   $('job').append(steps,why);
 }
 if(!busy&&s.phase!=='done')syncing=false;
 if(busy){progressTimer=setTimeout(()=>poll(true).catch(()=>location.reload()),400);return}
 button('dismiss',()=>$('job').hidden=true);
 if(s.phase==='done'){
  if(!syncing){home=true;scope.clear();reset()}
  const data=await api('/library');
  if(syncing){
   syncing=false;
   if(scope.size&&!data.items.some(inScope)){home=true;scope.clear()}
   ranking=null;group='';day='';page=0
  }
  loadLibrary(data);
  $('job').querySelector('span').textContent+=(english?" · Found ":' · 目录中 ')+(s.count||0)+(english?" videos,":' 条视频，')+(s.errors||0)+(english?" issues":' 条读取异常')
 }
}
let syncing=false,checking=false,changedItems=[],lastSeen=new Map(),snoozed=new Map()
const syncKey=folder=>'editdji.auto.'+folder
function drawSync(rows,manual){
 const list=$('syncItems')
 list.replaceChildren()
 $('syncLater').textContent=manual?tr('关闭'):tr('稍后提醒')
 $('syncDialog').dataset.manual=manual?'yes':'no'
 if(!rows.length)list.textContent=english?'No online folders to check.':'没有可检查的在线文件夹。'
 for(const row of rows){
  const box=document.createElement('section'),title=document.createElement('b'),summary=document.createElement('small')
  title.textContent=row.name;title.title=row.folder
  if(rows.some(x=>x!==row&&x.name===row.name))title.textContent=row.folder
  const delta=english?row.added+' added · '+row.changed+' changed · '+row.removed+' removed':
    '新增 '+row.added+' · 修改 '+row.changed+' · 移除 '+row.removed
  summary.textContent=row.settling?(english?'Waiting for files to finish copying…':'等待文件写入完成…'):row.token?delta:(english?'Up to date':'已是最新')
  const line=document.createElement('div'),label=document.createElement('label'),input=document.createElement('input')
  line.className='line';input.type='checkbox';input.checked=localStorage.getItem(syncKey(row.folder))==='1'
  label.append(input,english?'Auto-update this folder':'以后自动更新此文件夹')
  input.onchange=()=>{
   localStorage.setItem(syncKey(row.folder),input.checked?'1':'0')
   if(input.checked)snoozed.delete(row.folder+row.token)
  }
  line.append(label)
  if(row.token&&!row.settling){
   const go=document.createElement('button')
   go.className='lime';go.style.marginLeft='auto';go.textContent=english?'Update now':'立即更新'
   go.onclick=()=>{ $('syncDialog').close();syncFolder(row).catch(syncError) }
   line.append(go)
  }
  box.append(title,summary,line);list.append(box)
 }
 changedItems=rows;$('syncDialog').showModal()
}
function syncError(){toast(english?'Could not check folders. Restart the library.':'检查失败，请重新打开选片台。')}
async function syncFolder(row){
 const result=await post('/sync-folder',{folder:row.folder,token:row.token})
 if(!result.started){toast(english?'Folder changed. Checking again.':'文件夹有新变化，稍后重新检查。');return}
 syncing=true;snoozed.set(row.folder+row.token,Date.now()+600000)
 await poll(true)
}
async function checkFolders(manual=false){
 if(checking||$('importBtn').disabled||(!manual&&(document.hidden||document.querySelector('dialog[open]'))))return
 checking=true
 try{
  const rows=await api('/changes')
  if(document.querySelector('dialog[open]')||$('importBtn').disabled)return
  const stable=rows.filter(r=>r.token&&!r.settling&&lastSeen.get(r.folder)===r.token&&!(snoozed.get(r.folder+r.token)>Date.now()))
  for(const key of snoozed.keys()){
   if(!rows.some(r=>r.folder+r.token===key))snoozed.delete(key)
  }
  lastSeen=new Map(rows.map(r=>[r.folder,r.token]))
  if(manual){drawSync(rows,true);return}
  const auto=stable.find(r=>localStorage.getItem(syncKey(r.folder))==='1')
  if(auto)await syncFolder(auto)
  else if(stable.length)drawSync(stable,false)
 }catch{if(manual)syncError()}
 finally{checking=false}
}
function postpone(){
 for(const r of changedItems){
  if(r.token&&($('syncDialog').dataset.manual==='no'||localStorage.getItem(syncKey(r.folder))!=='1'))
   snoozed.set(r.folder+r.token,Date.now()+600000)
 }
 $('syncDialog').close()
}
button('syncClose',postpone);button('syncLater',postpone)
$('syncDialog').oncancel=postpone
button('syncRefresh',()=>location.reload())
button('refresh',()=>checkFolders(true))
poll().catch(()=>{})
window.addEventListener('load',()=>{checkFolders();setTimeout(()=>checkFolders(),9500)})
setInterval(()=>checkFolders(),30000)
document.addEventListener('visibilitychange',()=>{if(!document.hidden)checkFolders()});

const tips={
 home:tr('查看活动封面、数量和总时长'),browseAll:tr('进入全部活动的素材工作台'),newAlbum:tr('选择本机文件夹，原片保持原位'),
 briefOpen:tr('无需先选片，直接交给 AI 分析整个活动'),scopeBtn:tr('多选活动，限定搜索、筛选和导出范围'),semantic:tr('用本地模型找最相关的 40 条画面'),importBtn:tr('从电脑选择视频文件夹并增量分析'),export:tr('将当前筛选结果和时间码保存到 CSV'),refresh:tr('检查素材变化'),
 chooseCover:tr('点击一张素材卡片作为当前活动封面'),collapse:tr('相似镜头只显示一条，点数量标志并排比较'),filters:tr('按景别、设备、色彩模式和分数筛选'),landscape:tr('隐藏带人物标签的素材，分享前仍需核对'),
 similar:tr('按选中帧的颜色和构图寻找可替换的镜头'),locate:tr('在资源管理器中找到原始文件'),correct:tr('保存当前采样帧的景别和主体修正'),context:tr('查看附近最多 6 秒，方便对照动作前后'),preview3:tr('切换到 3 秒选区，循环检查动作'),
 play:'',resetRange:tr('回到当前关键帧的推荐区间'),minus:tr('选区向前移 0.1 秒'),plus:tr('选区向后移 0.1 秒'),showMiddle:tr('暂停并查看手机转换时的封面帧'),save:tr('将当前原片的备注保存在本机'),skip:tr('切换排除状态，原片不会被删除'),guide:tr('查看导入、搜索和预览说明'),
 clear:tr('清除筛选和相似排序，保留活动范围'),menu:tr('展开活动导航'),allScopes:tr('不限活动范围'),applyScope:tr('在选中的活动里查找素材'),pickFolder:tr('打开 Windows 文件夹选择窗口'),runImport:tr('分析上方输入的本机目录'),sort:tr('按所选指标重新排序')
};
function hint(el){
 const d=el.dataset;
 if(el.id==='play')return isLive()?tr('循环播放所选 3 秒，保留原声'):tr('按需解码完整时长的低清预览，可拖动播放进度');
 if(el.id==='fav')return el.textContent===tr('已收藏')?tr('取消这条素材的收藏'):isLive()?tr('保存当前 3 秒区间，替换同一素材旧选区'):tr('收藏当前采样点');
 if(d.group)return tr('并排对比这组相似镜头，可直接收藏');
 if(d.star!=null)return items[+d.star]?.star?tr('取消收藏'):tr('收藏当前镜头和推荐时间点');
 if(d.frame!=null)return tr('跳到该时间点，重新选择候选区间');
 if(d.cat!=null)return d.cat?tr('只显示包含此主体的片段'):tr('不限主体');
 if(d.tab!=null)return [tr('浏览当前范围的原片'),tr('只显示能截满 3 秒的素材'),tr('查看已保存的时间点和选区'),tr('查看排除的素材，可恢复'),tr('查看读取失败和离线的文件')][+d.tab];
 if(d.day)return tr('筛选当天，重复点击取消');
 if(d.album!=null||d.book!=null)return tr('进入此活动的素材工作台');
 return tips[el.id]||el.getAttribute('aria-label')||el.textContent.trim()
}
const tip=document.createElement('div');tip.id='tooltip';tip.setAttribute('role','tooltip');tip.hidden=true;
let hintTimer;
function hideHint(){clearTimeout(hintTimer);tip.hidden=true}
function hover(e){
 const el=e.target.closest('button,select');if(!el||el.contains(e.relatedTarget)||e.pointerType==='touch')return;
 hideHint();el.removeAttribute('title');
 hintTimer=setTimeout(()=>{
  if(!el.isConnected||!el.getClientRects().length)return;
  tip.textContent=hint(el);if(!tip.textContent)return;
  (el.closest('dialog')||document.body).append(tip);tip.hidden=false;
  const r=el.getBoundingClientRect();
  tip.style.left=Math.min(innerWidth-tip.offsetWidth-8,Math.max(8,r.left+(r.width-tip.offsetWidth)/2))+'px';
  tip.style.top=(r.bottom+tip.offsetHeight+12<innerHeight?r.bottom+7:r.top-tip.offsetHeight-7)+'px'
 },320)
}
document.addEventListener('pointerover',hover);
document.addEventListener('focusin',hover);
document.addEventListener('pointerout',e=>{if(!e.target.closest('button,select')?.contains(e.relatedTarget))hideHint()});
for(const event of ['click','scroll','keydown','focusout'])document.addEventListener(event,hideHint,true);

{
 const disk=$('diskDialog'),days=$('diskDays'),jobs=$('diskJobs'),clean=$('diskClean');
 const local=(zh,en)=>english?en:zh;
 const labels={
  projects:['剪辑项目','Edits'],logs:['日志与历史中间文件','Logs and older renders'],
  archive:['中间文件归档','Archived renders'],temp:['剪辑临时文件','Render files'],
  media:['本地素材','Local media'],library:['索引与选片缓存','Index and cache'],
  model:['模型','Models'],other:['工具、资源与其他','Tools and other files']
 };
 const colors=['#c5fa69','#80c2f6','#c4a1f4','#edae79','#86d4bf','#f194a7','#828ecd','#949ba4'];
 function size(n){
  let u=0;
  while(n>=1024&&u<4){n/=1024;u++}
  return n.toFixed(u?2:0)+' '+['B','KiB','MiB','GiB','TiB'][u]
 }
 function add(parent,tag,text=''){
  const el=document.createElement(tag);el.textContent=text;parent.append(el);return el
 }
 const selected=()=>[...jobs.querySelectorAll('input:checked')];
 function update(){
  const sum=selected().reduce((n,e)=>n+Number(e.dataset.bytes),0);
  clean.disabled=!selected().length;
  clean.textContent=tr('清理所选')+(sum?' · '+size(sum):'')
 }
 let busy=false;
 async function loadDisk(change){
  if(busy)return;
  busy=true;
  const status=$('diskState'),body=$('diskBody'),bar=$('diskBar'),legend=$('diskLegend');
  body.hidden=true;
  status.textContent=local('正在核对工作区…','Checking workspace…');
  try{
   const data=await (change?post('/storage',change):api('/storage'));
   const groups=Object.entries(data.groups).sort((a,b)=>b[1]-a[1]);
   const total=groups.reduce((n,x)=>n+x[1],0);
   $('diskTotal').textContent=size(total);
   bar.replaceChildren();legend.replaceChildren();jobs.replaceChildren();
   groups.forEach(([key,n],i)=>{
    const seg=add(bar,'span'),row=add(legend,'div');
    seg.style.flexGrow=n;seg.style.background=add(row,'i').style.background=colors[i];
    add(row,'span',labels[key][Number(english)]);add(row,'b',size(n))
   });
   $('diskFree').textContent=size(data.jobs.reduce((s,j)=>s+j.size,0));
   for(const job of data.jobs){
    const label=add(jobs,'label'),box=add(label,'input');
    box.type='checkbox';box.value=job.id;box.dataset.bytes=job.size;
    add(label,'span',job.title);add(label,'b',size(job.size))
   }
   clean.hidden=!data.jobs.length;update();days.value=data.days;
   const notes=[];
   if(data.partial)notes.push(local('部分目录无法读取，统计可能偏小。','Some folders could not be counted.'));
   if(change?.jobs)notes.push(local('已释放 ','Freed ')+size(data.freed));
   if(change?.jobs?.some(id=>data.jobs.some(j=>j.id===id)))notes.push(local('部分文件仍在使用。','Some files are still in use.'));
   if(change?.days)notes.push(local('将在启动选片台时清理到期文件。','Due files will be removed on startup.'));
   status.textContent=notes.join(' ');body.hidden=false
  }catch{status.textContent=local('无法完成操作，请关闭后重试。','Could not complete this action. Close and retry.')}
  finally{busy=false}
 }
 button('storageOpen',()=>{disk.showModal();loadDisk()});
 button('diskClose',()=>disk.close());
 jobs.onchange=update;
 days.onchange=()=>loadDisk({days:Number(days.value)});
 button('diskClean',()=>{
  const ids=selected().map(e=>e.value);
  if(ids.length&&confirm(local('永久删除所选临时文件？成片会保留。','Permanently remove selected render files? Exports will be kept.')))loadDisk({jobs:ids})
 })
}
