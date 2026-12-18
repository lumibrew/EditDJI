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
  let days=[...new Set(a.map(x=>x.date.slice(0,10)))];
  const preview=x?'<img alt="" src="'+photo(x.frames[k])+'"><img alt="" loading="lazy" src="/still?id='+x.id+'&j='+k+'">':'';
  const shots=[],pool=playable.filter(y=>y!==x).sort((a,b)=>heroRank(b)-heroRank(a));
  for(const y of pool){
   const sub=y.frames[y.best||0].subject;
   if(sub===tr('人物')||shots.some(z=>z.frames[z.best||0].subject===sub))continue;
   shots.push(y);if(shots.length===3)break
  }
  for(const y of pool){if(shots.length===3)break;if(!shots.includes(y))shots.push(y)}
  return '<button class="book" data-book="'+i+'"><div class="coverArt">'+preview+'<span>'+esc(days.length>1?days[0]+' — '+days.at(-1):days[0]||tr('无可读素材'))+'</span><b>'+esc(pretty(name))+'</b></div><div class="bookRow">'+shots.map(y=>'<img alt="" src="'+photo(y.frames[y.best||0])+'">').join('')+'</div><div class="bookStats">'+icon('film')+a.length+(english?" clips　":' 条素材　')+fmt(Math.round(a.reduce((n,x)=>n+x.duration,0)))+'<div class="push"></div>'+icon('live')+a.filter(x=>!x.skip&&x.frames.some(f=>f.live!=null)).length+(english?" Live picks ":' 条 Live 候选 ')+icon('right')+'</div></button>'
 }).join('')+(english?"<button id=\"newAlbum\">+ Import a folder</button>":'<button id="newAlbum">＋　导入新活动</button>');
 button('newAlbum',()=>$('importBtn').click())
}
button('home',()=>{home=true;scope.clear();closeNav();reset();cover();scrollTo(0,0)});
button('browseAll',()=>enter());
$('books').onclick=e=>{let b=e.target.closest('[data-book]');if(b)enter([albumNames()[+b.dataset.book]])};
$('albums').onclick=e=>{let b=e.target.closest('[data-album]');if(b)enter(+b.dataset.album?[albumNames()[+b.dataset.album-1]]:[])};
button('scopeBtn',()=>{
 $('checks').innerHTML=albumNames().map((name,i)=>'<label><input type="checkbox" value="'+i+'" '+(scope.has(name)?'checked':'')+'>'+esc(name)+'</label>').join('');
 $('chooseScope').showModal()
});
button('cancelScope',()=>$('chooseScope').close());
function changeScope(names){
 $('chooseScope').close();scope=new Set(names);page=0;day=group='';cover();render()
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
 if(busy){progressTimer=setTimeout(()=>poll(true).catch(()=>location.reload()),400);return}
 button('dismiss',()=>$('job').hidden=true);
 if(s.phase==='done'){
  home=true;scope.clear();reset();loadLibrary(await api('/library'));
  $('job').querySelector('span').textContent+=(english?" · Found ":' · 目录中 ')+(s.count||0)+(english?" videos,":' 条视频，')+(s.errors||0)+(english?" issues":' 条读取异常')
 }
}
poll().catch(()=>{});

const tips={
 home:tr('查看活动封面、数量和总时长'),browseAll:tr('进入全部活动的素材工作台'),newAlbum:tr('选择本机文件夹，原片保持原位'),
 briefOpen:tr('无需先选片，直接交给 AI 分析整个活动'),scopeBtn:tr('多选活动，限定搜索、筛选和导出范围'),semantic:tr('用本地模型找最相关的 40 条画面'),importBtn:tr('从电脑选择视频文件夹并增量分析'),export:tr('将当前筛选结果和时间码保存到 CSV'),refresh:tr('重新读取本地素材库'),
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

