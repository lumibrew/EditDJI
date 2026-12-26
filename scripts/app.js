'use strict';
const $=id=>document.getElementById(id);
const paths={
 menu:'M3 6h18M3 12h18M3 18h18',x:'M6 6l12 12M6 18 18 6',left:'M15 5l-7 7 7 7',right:'M9 5l7 7-7 7',
 grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
 live:'M12 2a10 10 0 1 0 .01 0M12 6a6 6 0 1 0 .01 0M12 10a2 2 0 1 0 .01 0',
 star:'M12 2l3 6.4 7 .9-5 5 1.15 7L12 18l-6.15 3.3L7 14.3l-5-5 7-.9Z',
 skip:'M12 2a10 10 0 1 0 .01 0M5 5l14 14',alert:'M12 3 2 21h20ZM12 10v4m0 3v.3',
 cal:'M3 5h18v16H3zM3 10h18M8 3v4m8-4v4',
 help:'M12 2a10 10 0 1 0 .01 0M9 9a3 3 0 1 1 4 3c-1 .5-1 1-1 2m0 3v.2',
 search:'M10.5 3a7.5 7.5 0 1 0 .01 0M16 16l5 5',
 spark:'M10 4q1 8 9 9-8 1-9 9-1-8-9-9 8-1 9-9ZM19 2v6m-3-3h6',
 down:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
 refresh:'M4 10a8.5 8.5 0 0 1 15-4l2 3m0-6v6h-6M20 14a8.5 8.5 0 0 1-15 4l-2-3m0 6v-6h6',
 image:'M3 4h18v16H3zM3 17l6-6 5 5 3-3 4 4M16 8v.5',
 layers:'M2 8l10-5 10 5-10 5zM2 12l10 5 10-5M2 16l10 5 10-5',
 tune:'M3 7h4m4 0h10M3 17h10m4 0h4M7 5h4v4H7zM13 15h4v4h-4z',
 sort:'M4 6h16M4 12h11M4 18h6',play:'M6 3l15 9-15 9z',folder:'M3 5h7l2 3h9v12H3z',
 film:'M3 4h18v16H3zM7 4v16M17 4v16M3 9h4m10 0h4M3 15h4m10 0h4',
 clock:'M12 2a10 10 0 1 0 .01 0M12 6v6l4 3'
};
const icon=(n,s=17)=>'<svg aria-hidden="true" viewBox="0 0 24 24" width="'+s+'" height="'+s+'" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[n]+'"/></svg>';
document.querySelectorAll('[data-icon]').forEach(e=>e.insertAdjacentHTML('afterbegin',icon(e.dataset.icon)));
const esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const fmt=t=>String(Math.floor(t/60)).padStart(2,'0')+':'+String(Math.floor(t%60)).padStart(2,'0');
const time=t=>fmt(t)+'.'+String(Math.floor(t*1000+.0001)%1000).padStart(3,'0');
const photo=f=>'/img/'+f.file;
const code=x=>x.name.match(/_(\d{4,})_[A-Z]\./)?.[1]||x.name;
const titles=[tr('全部素材'),tr('Live 候选'),tr('我的收藏'),tr('已排除'),tr('异常文件')];
const shots=['远景','全景','中景','近景','特写'], subjects=['自然','人物','建筑','街景','交通','动物','物件','美食','植物'];
const perPage=32;
let landscape=false,items=[],errors=[],results=[],visible=[],tab=0,page=0,cat='',day='',group='',fold=false,ranking=null,queryName='',choose=false,cur,j,request=0,ticket=0,videoUrl,toastTimer;
const saved=()=>{try{return JSON.parse(localStorage.getItem('covers')||'{}')}catch{return {}}};
const button=(id,fn)=>$(id).onclick=fn;
function toast(t){let e=$('toast');if($('modal').open)$('modal').append(e);else document.body.append(e);e.textContent=t;clearTimeout(toastTimer);toastTimer=setTimeout(()=>e.textContent='',2700)}
async function api(path,opt){let r=await fetch(path,opt);if(!r.ok)throw Error(tr('请求失败'));return r.json()}
const post=(path,data)=>api(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
function options(values,selected){return values.map(s=>'<option value="'+esc(s)+'" '+(s===selected?'selected':'')+'>'+esc(tr(s))+'</option>').join('')}
function filter(id,label,values){return '<select aria-label="'+label+'" id="'+id+'"><option value="">'+label+'</option>'+options([...new Set(values)])+'</select>'}
const source=()=>items.filter(inScope);
function shotDate(x){
 const value=x.date||'';
 return /^\d{4}-\d{2}-\d{2}/.test(value)?value.slice(0,16).replace('T',' ')+(value.endsWith('Z')?' UTC':''):tr('日期未知')
}
function cover(){
 const a=source(),key=scopeKey(),albums=new Set(a.map(x=>x.album));
 $('heading').textContent=albums.size===1?a[0].album.replace(/^\d+[-_]/,''):scope.size?(english?"Selected ":'已选 ')+scope.size+(english?" albums":' 个活动'):tr('全部活动');
 const dates=[...new Set(a.map(x=>x.date.slice(0,10)).filter(d=>/^\d{4}-\d{2}-\d{2}$/.test(d)))].sort();
 $('period').textContent=dates.length?[...new Set([dates[0],dates.at(-1)])].join(' — '):tr('日期未知');
 const months=[...new Set(dates.map(d=>d.slice(0,7)))];
 $('month').hidden=months.length<2;
 $('month').innerHTML='<option value="">'+tr('全部月份')+'</option>'+options(months,day.slice(0,7));
 $('facts').innerHTML=[['film',a.length+(english?" clips":' 条素材')],['clock',fmt(Math.round(a.reduce((n,x)=>n+x.duration,0)))+(english?" total":' 总时长')],['image',a.reduce((n,x)=>n+x.frames.length,0)+(english?" frames":' 张关键帧')]].map(([i,t])=>'<span>'+icon(i,15)+t+'</span>').join('');
 let [id,k]=saved()[key]||[],x=a.find(y=>y.id===id&&y.frames[k]);
 if(!x){x=a.filter(y=>y.frames.length).sort((u,v)=>heroRank(v)-heroRank(u))[0];k=x?.best||0}
 $('cover').hidden=!x;
 if(x){$('cover').src=photo(x.frames[k]);let img=new Image();img.onload=()=>{if((scopeKey())===key)$('cover').src=img.src};img.src='/still?id='+x.id+'&j='+k}
}
function heroRank(x){let f=x.frames[x.best||0];return (f?.beauty||0)+(x.tags.includes('沙滩')&&x.tags.includes('蓝天')?8:0)+(f?.shot==='远景'?8:0)+(f?.subject==='自然'?5:0)}
function navigation(){
 drawAlbums();
 let a=source(),counts=[a.filter(x=>!x.skip).length,a.filter(x=>!x.skip&&x.frames.some(f=>f.live!=null)).length,a.filter(x=>x.star&&!x.skip).length,a.filter(x=>x.skip).length,errors.filter(inScope).length];
 $('nav').innerHTML=titles.map((s,i)=>'<button data-tab="'+i+'" class="'+(!home&&tab===i?'on':'')+'">'+icon(['grid','live','star','skip','alert'][i])+s+'<em>'+counts[i]+'</em></button>').join('');
 let days={};for(let x of a){let d=x.date.slice(0,10);days[d]=(days[d]||0)+1}
 $('days').innerHTML=Object.entries(days).map(([d,n])=>'<button data-day="'+esc(d)+'" class="'+(day===d?'on':'')+'">'+icon('cal',15)+esc(d)+'<em>'+n+'</em></button>').join('');
}
function textMatch(x){
 let q=$('q').value.trim().toLowerCase(),s=[x.name,x.album,x.camera,x.lens,x.mode,x.memo,x.date,...x.tags,...x.tags.map(tr),...x.frames.flatMap(f=>[f.subject,f.shot,tr(f.subject),tr(f.shot)])].join(' ').toLowerCase()
 if(!q||s.includes(q))return true;
 for(const [a,b] of [['女孩','女生'],['人像','人物'],['海滩','沙滩'],['海景','海边'],['夜晚','夜景']])q=q.replaceAll(a,b);
 const tokens=q.split(/\s+/);
 return tokens.every(w=>s.includes(w)||x.tags.some(t=>w.startsWith(t)&&s.includes(w.slice(t.length))))
}
function score(f,order){if(!f)return 0;
 if(order===1)return f.beauty??-1;if(order===2)return f.quality??-1;if(order===3)return f.live??-1;if(order===7)return f.sharp;
 return .53*(f.beauty||0)+.27*(f.quality||0)+.2*(f.steady||0);
}
function selectFrame(x,order){
 let k=-1,best=-Infinity;
 x.frames.forEach((f,n)=>{
 if((tab===1&&f.live==null)||(cat&&f.subject!==cat)||($('shot').value&&f.shot!==$('shot').value)||($('min').value&&!(f.beauty>=Number($('min').value))))return;
 if(ranking&&ranking[x.id]?.[1]!==n&&!(tab===2&&x.pick))return;
 if((tab===2||tab===1&&x.startMs!=null&&!ranking)&&x.pick&&x.frames.some(a=>a.file===x.pick)&&f.file!==x.pick)return;
 let s=score(f,order);if(s>best){k=n;best=s}
 });return k
}
function findResults(unfold=false){
 let a=[],order=$('sort').selectedIndex;
 if(tab===1&&!order)order=3;
 for(let x of source()){
 if(landscape&&(x.tags.some(t=>['自拍','女生','人物'].includes(t))||x.frames.some(f=>f.subject==='人物')))continue;
 if(tab===3?!x.skip:x.skip||tab===2&&!x.star)continue;
 if(day&&!x.date.startsWith(day)||group&&group!==x.group||$('cam').value&&x.camera!==$('cam').value||$('color').value&&x.mode!==$('color').value)continue;
 if(ranking?!ranking[x.id]:!textMatch(x))continue;
 let k=selectFrame(x,order);
 if(k<0)continue;
 let f=displayFrame(x,k),rank=ranking?-ranking[x.id][0]:order===6?x.duration:score(f,order);
 a.push({x,k,f,rank});
 }
 if(!ranking&&(order===4||order===5))a.sort((a,b)=>(order===4?1:-1)*a.x.date.localeCompare(b.x.date));
 else a.sort((a,b)=>b.rank-a.rank);
 if(ranking&&queryName!==tr('相似画面'))a=a.slice(0,40);
 const groups=new Map();
 for(let r of a){let key=r.x.group||r.x.id;groups.set(key,(groups.get(key)||0)+1)}
 if(!unfold&&fold&&!group){const seen=new Set();a=a.filter(r=>{let key=r.x.group||r.x.id;if(seen.has(key))return false;seen.add(key);r.count=groups.get(key);return true})}
 if(!ranking&&!order&&tab!==1&&a.length<1500){
 // Mix subjects and groups in recommendation order without changing individual scores.
 let shown=[],chosen=new Set(),freq={};
 while(a.length){let high=-Infinity,idx=0;
 a.forEach((r,i)=>{let value=r.rank-(chosen.has(r.x.group)?12:0)-Math.min(12,(freq[r.f.subject]||0)*4);
 if(value>high){high=value;idx=i}});
 let r=a.splice(idx,1)[0];shown.push(r);chosen.add(r.x.group);freq[r.f.subject]=(freq[r.f.subject]||0)+1}
 a=shown
 }
 return a
}
function card({x,k,f,count}){
 const kind=tab===1||$('sort').selectedIndex===3?'Live':$('sort').selectedIndex===2?tr('技术'):tr('美学');
 const value=kind==='Live'?f.live:kind===tr('技术')?f.quality:f.beauty;
 const label=x.tags.slice(-2).map(tr).join(' · ')||[f.subject,f.shot].filter(Boolean).map(tr).join(' · ')||x.name;
 const title=esc(code(x));
 return '<article tabindex="0" data-i="'+x.i+(english?"\" aria-label=\"Open ":'" aria-label="打开 ')+title+'"><div class="photo"><img loading="lazy" src="'+photo(f)+'" alt="'+esc(label)+'"><button class="pin '+(x.star?'active':'')+'" data-star="'+x.i+'" aria-pressed="'+!!x.star+(english?"\" aria-label=\"Favorite ":'" aria-label="收藏 ')+title+'">'+icon('star')+'</button><span class="duration">'+(tab===1?'LIVE · 3s':fmt(x.duration))+'</span>'+(count>1?'<button class="group" data-group="'+x.group+'">'+icon('layers',14)+count+'</button>':'')+'</div><div class="info"><div class="line"><b>'+esc(label)+'</b><div class="push"></div><span class="rating" title="'+kind+(english?" score\"><small>":'参考分"><small>')+kind+'</small>'+icon('spark',14)+(value??'–')+'</span></div><div class="meta"><span>'+esc(tr(f.shot||tr('待分析')))+'</span>'+esc(tr(f.subject||''))+'<small>'+(tab===1?time(f.start)+' – '+time(f.stop):esc(x.camera.replace('DJI Osmo ',''))+' · '+title)+'</small></div><div class="taken">'+icon('cal',13)+esc(shotDate(x))+(x.mode==='D-Log M'?'<span>D-Log M</span>':'')+'</div></div></article>'
}
function render(){
 navigation();if(home){drawShelf();return}$('title').textContent=titles[tab];
 $('categories').innerHTML=['',...subjects.filter(s=>source().some(x=>x.frames.some(f=>f.subject===s)))].map(s=>'<button class="'+(cat===s?'on':'')+'" data-cat="'+s+'">'+(tr(s)||tr('全部'))+'</button>').join('');
 $('month').value=day.slice(0,7);
 $('month').disabled=tab===4;
 $('landscape').setAttribute('aria-pressed',String(landscape));
 $('collapse').setAttribute('aria-pressed',String(fold));
 $('categories').hidden=tab===4;
 for(let id of ['landscape','collapse','filters','sort','export'])$(id).disabled=tab===4;
 if(tab===4){$('more').hidden=true;$('filters').setAttribute('aria-expanded','false')}
 $('pages').innerHTML='';$('state').innerHTML='';
 if(tab===4){$('grid').innerHTML=errors.filter(inScope).map(e=>'<div class="error"><b>'+esc(e.name)+'</b><p>'+esc(tr(e.reason))+'</p></div>').join('')||(english?"<div class=\"empty\">No file issues</div>":'<div class="empty">没有异常文件</div>');$('total').textContent=errors.filter(inScope).length+(english?" items":' 条');results=[];return}
 results=findResults();const pages=Math.max(1,Math.ceil(results.length/perPage));page=Math.min(page,pages-1);
 $('total').textContent=results.length+(english?" items":' 条');
 const status=[choose?tr('点一张卡片设为活动封面'):'',day,cat,group?tr('同组画面'):'',ranking?(english?"Relevance · ":'相关度 · ')+queryName:'',...['shot','cam','color','min'].map(k=>$(k).value)].filter(Boolean);
 if(status.length||$('q').value||fold)$('state').innerHTML=esc(status.map(tr).join(' / '))+(english?"<button id=\"clear\">Clear filters</button>":'<button id="clear">清除条件</button>');
 visible=results.slice(page*perPage,(page+1)*perPage);
 $('grid').innerHTML=visible.map(card).join('')+'';
 if(!visible.length)$('grid').innerHTML='<div class="empty">'+(!items.length?tr('暂无素材，将活动目录拖到入库脚本开始分析。'):tab===2?tr('没有符合条件的收藏，点卡片上的星标即可收藏。'):tr('没有匹配的素材，试试其他条件。'))+'</div>';
 if(pages>1)$('pages').innerHTML='<button data-step="-1" '+(!page?'disabled':'')+(english?">Previous</button>":'>上一页</button>')+(page+1)+' / '+pages+'<button data-step="1" '+(page+1>=pages?'disabled':'')+(english?">Next</button>":'>下一页</button>');
}

function reset(keepTab=false){
 choose=false;landscape=false;request++;page=0;if(!keepTab)tab=0;ranking=null;day=cat=group='';fold=false;
 for(let id of ['shot','cam','color','q','min'])$(id).value='';
 $('sort').selectedIndex=0;render()
}
function closeNav(){$('side').classList.remove('open')}
button('menu',()=>$('side').classList.toggle('open'));button('shade',closeNav);
button('guide',()=>{closeNav();$('help').showModal()});button('exitHelp',()=>$('help').close());
$('month').onchange=()=>{day=$('month').value;page=0;if(tab===4)tab=0;render()};
button('filters',()=>{$('more').hidden=!$('more').hidden;$('filters').setAttribute('aria-expanded',String(!$('more').hidden))});
button('landscape',()=>{landscape=!landscape;page=0;if(landscape&&cat==='人物')cat='';render()});
button('collapse',()=>{fold=!fold;group='';page=0;render()});
button('chooseCover',()=>{if(tab===4)reset();choose=!choose;render()});
$('state').onclick=()=>reset(true);
$('days').onclick=e=>{let b=e.target.closest('button');if(b){showWork();day=b.dataset.day===day?'':b.dataset.day;if(tab===4)tab=0;closeNav();page=0;render()}};
$('nav').onclick=e=>{let b=e.target.closest('button');if(b){showWork();tab=+b.dataset.tab;closeNav();reset(true)}};
$('categories').onclick=e=>{if(e.target.dataset.cat!==undefined){cat=e.target.dataset.cat;page=0;render()}};
$('pages').onclick=e=>{let n=e.target.dataset.step;if(n){page+=Number(n);render();$('title').scrollIntoView({block:'center'})}};
$('grid').onclick=e=>{
 let b=e.target.closest('button'),a=e.target.closest('article');if(!a)return;
 let i=+a.dataset.i;
 if(b?.dataset.star!==undefined)return toggle(items[i],'star');
 if(b?.dataset.group){compareGroup(b.dataset.group);return}
 let r=results.find(r=>r.x.i===i);
 if(choose){let s=saved();s[scopeKey()]=[r.x.id,r.k];localStorage.setItem('covers',JSON.stringify(s));choose=false;cover();render();return}
 openItem(r)
};
$('grid').onkeydown=e=>{if(e.key==='Enter'&&e.target.matches('article'))e.target.click()};
$('sort').onchange=()=>{page=0;ranking=null;render()};
$('q').oninput=()=>{if(home){showWork();tab=0}request++;ranking=null;page=0;if(tab===4)tab=0;render()};
$('q').onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing&&!$('semantic').hidden)$('semantic').click()};
button('semantic',async()=>{
 if(home)showWork();const q=visualQuery($('q').value.trim());if(!q)return $('q').focus();
 const token=++request;$('semantic').disabled=true;$('semantic').textContent=tr('检索中…');
 try{let r=await api('/clip?q='+encodeURIComponent(q));if(token!==request)return;ranking=r;queryName=$('q').value.trim();page=0;group='';if(tab===4)tab=0;render()}
 catch{toast(tr('模型不可用，可用关键词检索'))}
 finally{$('semantic').disabled=false;$('semantic').innerHTML=icon('spark')+tr('画面搜索')}
});
function flags(){
 $('fav').innerHTML=icon('star')+(cur.star?(cur.pick!==cur.frames[j]?.file?tr('改选此帧'):isLive()&&cur.startMs!==startMs?tr('更新选区'):tr('已收藏')):tr('收藏'));$('fav').classList.toggle('active',!!cur.star);
 $('skip').textContent=cur.skip?tr('恢复'):tr('排除')
}
async function save(x){
 await post('/note',{id:x.id,star:x.star,skip:x.skip,memo:x.memo,pick:x.pick,startMs:x.startMs??null});
 render();if(cur===x)flags()
}
async function toggle(x,key){let old=x[key],pick=x.pick,prior=x.startMs;x[key]=+!old;
 if(key==='star')x.pick=x.star?($('modal').open?x.frames[j].file:results.find(r=>r.x===x)?.f.file):null;
 if(key==='star')x.startMs=!x.star?null:$('modal').open?(isLive()?startMs:null):tab===1?Math.round(results.find(r=>r.x===x).f.start*1000):null;
 try{await save(x)}catch{x.startMs=prior;x[key]=old;x.pick=pick;toast(tr('保存失败，请检查本地服务'))}}
function stop(){
 clearTimeout(delay);
 ticket++;if(videoUrl){URL.revokeObjectURL(videoUrl);videoUrl=null}
 $('stage').replaceChildren()
}
function frame(n){
 stop();j=n;let f=displayFrame(cur,j);setupRange(f);flags();
 $('fav').title=cur.pick===f.file?tr('已收藏当前时间点'):tr('收藏此时间点');
 $('stage').innerHTML=(english?"<img alt=\"Selected frame\" src=\"":'<img alt="所选采样帧" src="')+photo(f)+'">';
 if(!isLive()){let still=new Image(),token=ticket;
 still.onload=()=>{if(token===ticket)$('stage').replaceChildren(still)};
 still.alt=tr('所选采样帧');still.src='/still?id='+cur.id+'&j='+j;}
 $('strip').innerHTML=cur.frames.map((f,k)=>'<button data-frame="'+k+'" class="'+(k===j?'on':'')+'"><img alt="" src="'+photo(f)+'">'+time(f.t)+'</button>').join('');
 $('strip').querySelector('.on').scrollIntoView({block:'nearest',inline:'center'});
 $('desc').textContent=[shotDate(cur),cur.lens,tr(cur.mode),cur.lut||(cur.mode==='D-Log M'?(english?'Matching LUT missing':'缺少匹配还原 LUT'):''),cur.audio?tr('有声'):tr('无声'),...cur.tags.map(tr)].filter(Boolean).join(' · ');
 $('details').innerHTML=(english?"<div class=\"labels\"><select aria-label=\"Edit shot size\" id=\"fixShot\">":'<div class="labels"><select aria-label="修正景别" id="fixShot">')+options([...shots,'未分类'],f.shot)+(english?"</select><select aria-label=\"Edit subject\" id=\"fixType\">":'</select><select aria-label="修正主体" id="fixType">')+options([...subjects,'未分类'],f.subject)+(english?"</select><button id=\"correct\">Apply</button></div><div class=\"sub\">":'</select><button id="correct">修正</button></div><div class="sub">')+(f.corrected?tr('已人工修正'):tr('模型估计 · 可逐帧修正'))+'　'+time(f.t)+'</div>';
 $('scores').innerHTML=[[tr('美学参考'),f.beauty],[tr('技术质量'),f.quality],[tr('Live 适配'),f.live]].map(([label,v])=>'<div class="score"><span>'+label+'</span><div class="track"><div style="width:'+(v||0)+'%"></div></div><b>'+(v??'–')+'</b></div>').join('')+
 (english?"<div class=\"sub\">Balance ":'<div class="sub">画面平衡 ')+(f.balance??'–')+(english?"　Color ":'　色彩 ')+(f.color??'–')+(english?"　Exposure ":'　曝光 ')+(f.exposure??'–')+'</div>';
 $('live').innerHTML=f.live!=null?icon('live')+(english?"　Live · 3 s candidate<b>":'　Live · 3 秒候选<b>')+time(f.start)+' – '+time(f.stop)+(english?"</b><div class=\"sub\">Stability ":'</b><div class="sub">画面平稳度 ')+f.steady+(english?"　· Middle frame cover</div><button class=\"lime\" id=\"preview3\">":'　·　中间帧作封面</div><button class="lime" id="preview3">')+icon('play')+(english?"Play 3 seconds</button>":'播放这 3 秒</button>'):cur.duration<3?tr('原片不足 3 秒，保留为短镜头。'):tr('暂无连续采样数据');
 if($('preview3'))button('preview3',()=>{liveMode=true;frame(j)});
 if(isLive()){updateRange();play('live')}
 button('correct',async()=>{
 let shot=$('fixShot').value,subject=$('fixType').value;if([shot,subject].includes('未分类'))return toast(tr('请先选择主体和景别'));
 try{await post('/correct',{id:cur.id,file:f.file,shot,subject});Object.assign(cur.frames[j],{shot,subject,corrected:true});$('details').querySelector('.sub').textContent=(english?"Manually corrected　":'已人工修正　')+time(f.t);render();toast(tr('已保存本帧修正'))}catch{toast(tr('修正失败'))}
 })
}
function openItem(r){
 if(!r)return;
 cur=r.x;liveMode=tab===1||(tab===2&&cur.startMs!=null);$('name').textContent=cur.name;
 $('meta').textContent=[cur.camera,cur.w+' × '+cur.h,cur.fps+' fps',fmt(cur.duration)].join('　');
 $('memo').value=cur.memo;flags();if(!$('modal').open)$('modal').showModal();
 frame(r.k);$('modal').scrollTop=0
}
let livePreviewMuted=false;
async function play(mode=isLive()?'live':'full',muted=mode==='live'&&livePreviewMuted){
 const live=mode==='live';
 stop();let token=ticket;$('stage').textContent=tr('正在解码…');
 try{let r=await fetch('/preview?id='+cur.id+'&j='+j+(live?'&live=1&ms='+startMs:mode==='full'?'&full=1':isLive()?'&ms='+startMs:''));if(!r.ok)throw Error();
 let blob=await r.blob();if(token!==ticket)return;let v=document.createElement('video');videoUrl=URL.createObjectURL(blob);v.src=videoUrl;v.controls=true;v.playsInline=true;v.loop=live;v.muted=muted;if(live)v.onvolumechange=()=>{livePreviewMuted=v.muted};$('stage').replaceChildren(v);v.play().catch(()=>{})}
 catch{if(token===ticket)$('stage').textContent=tr('预览失败，请定位原片检查')}
}
function move(dir){
 if($('memo').value!==cur.memo&&!confirm(tr('备注未保存，放弃修改？')))return;
 let pos=results.findIndex(r=>r.x===cur);if(!results.length)return;
 openItem(results[(Math.max(0,pos)+dir+results.length)%results.length])
}
button('prev',()=>move(-1));button('next',()=>move(1));
button('close',()=>$('modal').close());$('modal').onclose=stop;
button('fav',async()=>{
 if(cur.star&&(cur.pick!==cur.frames[j].file||isLive()&&cur.startMs!==startMs)){let old=cur.pick,prior=cur.startMs;cur.pick=cur.frames[j].file;cur.startMs=isLive()?startMs:null;try{await save(cur);toast(tr('已更新收藏时间点'))}catch{cur.startMs=prior;cur.pick=old;toast(tr('保存失败'))}}
 else toggle(cur,'star')
});button('skip',()=>toggle(cur,'skip'));
button('save',async()=>{let x=cur,old=x.memo;x.memo=$('memo').value;try{await save(x);toast(tr('备注已保存'))}catch{x.memo=old;toast(tr('保存失败'))}});
$('strip').onclick=e=>{let b=e.target.closest('button');if(b)frame(+b.dataset.frame)};
button('play',()=>play());
button('similar',async()=>{try{let r=await api('/search?q='+cur.id+':'+j);$('modal').close();reset(tab===1);ranking=r;queryName=tr('相似画面');render();scrollTo(0,0)}catch{toast(tr('无法检索相似画面'))}});
button('locate',async()=>{try{await post('/locate',{id:cur.id})}catch{toast(tr('无法定位原片'))}});
button('export',()=>{
 if(!results.length)return toast(tr('当前没有可导出素材'));
 const rows=results.map(({x,f})=>[x.name,x.id,x.album,x.date,x.camera,tr(x.mode),f.t,tr(f.shot),tr(f.subject),f.beauty,f.quality,f.live,f.start,f.stop,x.star,x.memo,f.custom?tr('手动选区'):f.start!=null?tr('系统建议'):tr('无')]);
 rows.unshift([tr('原片'),'SHA256',tr('活动'),tr('日期'),tr('设备'),tr('色彩模式'),tr('关键帧秒'),tr('景别'),tr('主体'),tr('美学参考'),tr('技术参考'),tr('Live 参考'),tr('入点秒'),tr('出点秒'),tr('收藏'),tr('备注'),tr('区间来源')]);
 let csv=rows.map(row=>row.map(t=>'"'+String(t??'').replace(/^[=+@\-\t\r]/,"'$&").replaceAll('"','""')+'"').join(',')).join('\r\n');
 let a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff',csv],{type:'text/csv;charset=utf-8'}));a.download='EditDJI_'+titles[tab]+'_'+results.length+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
});
document.addEventListener('keydown',e=>{
 if(e.key==='Escape')closeNav();if(document.querySelector('dialog[open]:not(#modal)'))return;if(e.target.matches('input,textarea,select,video')||$('help').open)return;
 if($('modal').open){
 if(e.key==='ArrowRight')move(1);if(e.key==='ArrowLeft')move(-1);
 if(e.code==='Space'&&!e.target.matches('button')){e.preventDefault();let v=$('stage').querySelector('video');if(v)v.paused?v.play():v.pause();else play()}
 }else if(e.key==='/'){e.preventDefault();$('q').focus()}
});
function loadLibrary(data){
 items=data.items;errors=data.errors;items.forEach((x,i)=>x.i=i);$('semantic').hidden=!data.clip;
 $('more').innerHTML=filter('shot',tr('全部景别'),shots)+filter('cam',tr('全部设备'),items.map(x=>x.camera))+filter('color',tr('全部色彩'),items.map(x=>x.mode))+(english?"<select id=\"min\" aria-label=\"Minimum score\"><option value=\"\">All scores</option><option value=\"80\">Visual ≥ 80</option><option value=\"90\">Visual ≥ 90</option></select>":'<select id="min" aria-label="最低美学分"><option value="">全部分数</option><option value="80">美学 ≥ 80</option><option value="90">美学 ≥ 90</option></select>');
 $('more').onchange=()=>{page=0;render()};
 cover();render()
}
window.addEventListener('DOMContentLoaded',()=>api('/library').then(loadLibrary).catch(e=>{$('grid').innerHTML=(english?"<p class=\"empty\">Restart the local service and try again.</p>":'<p class="empty">读取失败，请重新启动本地服务。</p>');console.error(e)}))
