'use strict';
(() => {
 const dialog = $('brief');
 const value = name => $('br'+name).value.trim();
 let clips = [], brief, narration, output, draftKey, intentKey;
 const intents=new Map();
 const drafts=new Map(), original=$('brOriginal'), voice=$('brVoice'), panel=$('brNote');
 function readNote(live,names){
   const key=JSON.stringify([[...scope].sort(),names.slice().sort()]);
   const nextIntent=JSON.stringify([key,deliveryChoice.kind]);
   if(nextIntent!==intentKey){
     const intent=intents.get(nextIntent);
     $('brStory').value=intent?.story??'';
     $('brRoute').value=intent?.route??'';
     intentKey=nextIntent;
   }
   intents.set(intentKey,{story:$('brStory').value,route:$('brRoute').value});
   panel.hidden=live;
   if(live){draftKey=null;original.value='';voice.value='auto';panel.open=false;return}
   if(key!==draftKey){
     const draft=drafts.get(key);
     original.value=draft?.original??'';
     voice.value=draft?.mode??'auto';
     panel.open=!!draft?.open;
     draftKey=key;
   }
   const hasText=!!original.value.trim();
   if(voice.value!=='off'){
     if(!hasText)voice.value='auto';
     else if(voice.value==='auto')voice.value='polish';
   }
   for(const option of voice.options)
     option.hidden=option.value==='auto'?hasText:option.value!=='off'&&!hasText;
   original.disabled=voice.value==='off';
   drafts.set(key,{original:original.value,mode:voice.value,open:panel.open});
   return hasText&&!original.disabled?{mode:voice.value,original:original.value}:{mode:voice.value};
 }
 function noteText(){
   if(!narration)return '';
   const label=voice.selectedOptions[0].text;
   return '\n'+(english?'On-screen story text — ':'叙事文案 · ')+label+
     (narration.original?(english?'\nUser writing (content only)\n':'\n用户原文（仅作内容）\n')+narration.original:'');
 }
 const manifest=()=>({version:1,output,live:output.kind==='video'?undefined:{
   skin:$('brSkin').checked,steady:'auto',look:'smart',sdr:false,mark:false},brief:brief+(narration?'\n'+(english?'Narrative captions (narration) · ':'叙事文案（narration）· ')+voice.selectedOptions[0].text:''),narration,clips,scope:value('Source'),
   task:$('brMode').selectedIndex===1?'first-cut':'plan',language:english?'en':'zh'});
 function update() {
   const mode=value('Source'),live=deliveryChoice.kind!=='video',tri=deliveryChoice.kind==='triptych';
   $('brStory').placeholder=live?tr('比如，多选海边的画面，颜色自然一点。'):tr('比如，想要轻松的感觉，多留一点海浪声。');
   const rows=mode==='results' ? (tab===4?[]:results) : source().map(x=>{
     let f=x.frames.find(f=>f.file===x.pick)||x.frames[x.best||0];
     if(live&&!(x.startMs!=null&&x.pick===f?.file))
       f=x.frames.filter(t=>t.start!=null).sort((a,b)=>(b.live||0)-(a.live||0))[0];
     return {x,f:f&&displayFrame(x,x.frames.indexOf(f))};
   });
   clips=rows.map(({x,f})=>{
     if(live&&x.startMs!=null&&x.pick){
       const k=x.frames.findIndex(t=>t.file===x.pick);
       if(k>=0)f=displayFrame(x,k);
     }
     return {x,f}
   }).filter(({x,f})=>!x.skip && f && (mode!=='stars'||x.star) &&
     (!live || (x.duration>=3 && f.start!=null && (!tri||x.w>=x.h)))).map(({x,f})=>({
     id:x.id,album:x.album,name:x.name,date:x.date,mode:x.mode,camera:x.camera,
     favorite:!!x.star,point:f.t,start:f.start??null,stop:f.stop??null,manual:!!f.custom
   }));
   output=deliveryChoice.read(clips.length);
   const names=[...new Set(clips.map(x=>x.album))];
   narration=readNote(live,names);
   $('brUnit').hidden=$('brTarget').hidden=live&&!clips.length;
   const scopeName=names.length===1?names[0]:names.length+(english?' albums':' 个活动');
   $('briefCount').textContent=clips.length?scopeName+' · '+clips.length+(english?' clips':' 条可用素材'):
     (english?'No clips. Try a different selection.':'没有可用素材，请切换范围');
   $('brFallback').hidden=true; $('brAgent').disabled=$('brFile').disabled=$('brCopy').disabled=!clips.length||!output;
   $('brStatus').textContent='';
   if(!clips.length||!output){brief=$('brText').value='';return}
   const direct=$('brMode').selectedIndex===1;
   const auto=mode==='auto';
   const instruction=english?'Start with scripts/shortlist.py and the existing index. Review only shortlisted images, expand for gaps. Keep manual ranges fixed.':'先用 scripts/shortlist.py 读取已有索引，只看入围图，缺镜再补。保留手动选区。';
   const action=direct?(english?'Render a first cut in a new folder and verify it.':'直接剪出初版，保存到新目录并核验。'):(english?'Propose a plan first and wait for my approval before rendering.':'先出方案等我确认，不直接渲染整片。');
   if(live){
     const requested=english?output.count+(tri?' Live triptychs':' individual Live clips'):output.count+(tri?' 组 Live 三拼':' 张 Live 图');
     const skin=$('brSkin').checked;
     brief=(english?[
       'EditDJI · '+requested+' · '+JSON.stringify(names)+' · '+clips.length+' candidates.',
       instruction, 'Use only the attached manifest. Keep manual ranges and avoid reuse. Follow docs/live.md.',
       tri?'Match landscape shots by scale, palette and motion in seamless vertical 9:16 sets.':'Choose varied moments with natural motion and expressions.',
       'Verify color profiles, restore and grade per shot. Stabilize selectively. '+(skin?'Light retouch on verified faces only.':'No retouching.'),
       'Deliver only one silent 3 s MP4 per item. No separate cover images.',value('Story'),action
     ]:[
       '请用 EditDJI 从活动 '+JSON.stringify(names)+' 的 '+clips.length+' 条候选里选出 '+requested+'。',
       instruction, '按 docs/live.md 执行，仅用随附清单，不重复素材，保留手动选区。缺清单请先索取。',
       tri?'每组三条横屏素材，按远近景、色调和运动节奏搭配，上中下无缝拼成竖屏 9∶16。':'选动作和表情自然、场景有变化的瞬间。',
       '逐镜核实色彩还原，智能调色，按需防抖。'+(skin?'仅对确认的人脸轻美颜。':'不美颜。'),
       '每份只交付一个 3 秒静音 MP4，不另存封面图。',value('Story'),action
     ]).filter(Boolean).join('\n');
     $('brText').value=brief;return
   }
   const format=output.seconds+(english?' s video':' 秒视频');
   if(english){
     brief=clips.length?[
       'Use EditDJI to make a '+format+' from '+JSON.stringify(names)+'. '+$('brSource').selectedOptions[0].text+' ('+clips.length+' clips).',
       instruction+(auto?'':' Use only the attached selection. If missing, ask for the manifest.'),
       value('Story')||(direct?'Choose a story supported by the footage.':'Suggest two story ideas based on visible actions.'),
       value('Route')?'Scene hints — '+value('Route'):tr('日常片以动作和声音串联。旅行片可推测地点，存疑用泛称。'),
       ['Ratio','Look','Face','Steady','Art','Audio'].map((k,i)=>['Frame','Grade','People','Stabilization','Illustration','Sound'][i]+' — '+value(k)).join(', '),
       'Check motion, faces, color and sound.',
       action
     ].join('\n'):'';
     $('brText').value=brief?brief+noteText():'';
     return;
   }
   brief=clips.length ? [
    instruction,
    tr('请按 EditDJI 的 AGENTS.md 帮我制作')+format+(english?". Albums  ":'。活动 ')+JSON.stringify(names)+'，'+$('brSource').selectedOptions[0].text+(english?",  ":'共 ')+clips.length+(english?"  clips. ":' 条。')+(mode!=='auto'?tr('仅用随附选片清单，如缺失请先索取清单。'):tr('读取本地素材库并跳过排除项。')),
    value('Story')||(direct?'按素材确定一个主题。':tr('请从可见动作和场景提出两个故事方向。')),
    value('Route')?(english?"Scene hints  ":'行程线索为 ')+value('Route')+'。':tr('日常片以动作和声音串联。旅行片可推测地点，存疑用泛称。'),
    Object.entries({Ratio:tr('画幅'),Look:tr('调色'),Face:tr('人物'),Steady:tr('防抖'),Art:tr('手绘动效'),Audio:tr('声音')}).map(([k,label])=>label+'「'+value(k)+'」').join('，')+'。',
    '检查表情、节奏、切点和色彩。',
    (value('Art')==='不加'?'': tr('动效建议请说明出现位置、心情和动作。'))+action
   ].join('\n') : '';
   $('brText').value=brief?brief+noteText():'';
 }
 button('briefOpen',()=>{ $('brSource').value='auto'; $('brMode').selectedIndex=0;
   deliveryChoice.select(tab===1?'live':'video');$('brSkin').checked=false;
   $('brDone').hidden=true;$('brForm').hidden=false;$('brMore').open=false;
   update(); dialog.showModal(); dialog.scrollTop=0; });
 panel.addEventListener('toggle',()=>{if(drafts.has(draftKey))drafts.get(draftKey).open=panel.open});
 button('brBack',()=>{$('brForm').hidden=false;$('brDone').hidden=true;$('brAgent').focus()});
 button('briefClose',()=>dialog.close());
 dialog.addEventListener('input',update);
 button('brDaily',()=>{
   $('brStory').value=tr('下楼散步，拍到路边的小花。想从抬头看天剪到低头看花，留一点风声，不用标地点。');
   for(const [key,index] of Object.entries({Look:2,Art:0,Audio:1,Steady:0}))
     $('br'+key).selectedIndex=index;
   $('brPrefs').open=true;update();
 });
 button('brExample',()=>{
   $('brStory').value=tr('想拍假期里慢下来的感觉。用一个真实的动作串起出发和停留，字幕短一点。');
   for(const [key,index] of Object.entries({Look:1,Art:2,Audio:0,Steady:0}))
     $('br'+key).selectedIndex=index;
   $('brPrefs').open=true;update();
 });
 button('brClear',()=>{
   const reset=()=>{
     drafts.delete(draftKey);
     intents.delete(intentKey);
     draftKey=intentKey=null;
     panel.open=false;
   };
   reset();deliveryChoice.reset();
   dialog.querySelectorAll('select:not(#brSource)').forEach(s=>s.selectedIndex=0);
   if(panel.hidden){update();reset()}
   update();
 });
 button('brCopy',async()=>{
   try{await navigator.clipboard.writeText($('brText').value);$('brStatus').textContent=tr('已复制。')+((value('Source')!=='auto'||output.kind!=='video')?tr('请一并下载选片清单交给助手。'):tr('粘贴给助手即可开始提案。'))}
   catch{$('brReview').open=true;$('brText').select();$('brStatus').textContent=tr('已选中说明，请按 Ctrl+C 复制。')}
 });
 button('brAgent',async()=>{
   $('brAgent').disabled=true;
   try{
     const data=manifest();
     const {file}=await post('/handoff',data);
     const run='python -X utf8 scripts/shortlist.py "'+file+'"'+(data.task==='first-cut'?' --sheet':'');
     const command=english?
       'Read AGENTS.md. Run '+run+' first. Use its brief and original row numbers. Review the returned sheet or listed cache images first. Do not dump the full manifest or scan all media. Expand only for gaps. Keep scope, manual ranges and the requested stopping point. No uploads.':
       '请读 AGENTS.md，先运行 '+run+' 。按返回的需求和原清单行号执行，先看返回的拼图或列出的缓存图。不要展开整份清单、重跑入库或逐条看原片。仅缺镜时补看候选，保留范围、手动选区和停止点，不上传素材。';
     try{
       await navigator.clipboard.writeText(command);
       $('brForm').hidden=true;$('brDone').hidden=false;
       $('brResult').textContent=data.task==='plan'?tr('发送后，AI 会先给你两个方案，等你选好再制作。'):tr('发送后，AI 会按你的要求制作并检查成品。');
       dialog.scrollTop=0;$('brBack').focus()
     }
     catch{const t=$('brFallback'); t.hidden=false;t.value=command;t.select();$('brStatus').textContent=tr('清单已保存，请复制上面的指令。')}
   }catch{$('brMore').open=true;$('brStatus').textContent=tr('保存失败，请下载清单并附给助手。')}
   finally{$('brAgent').disabled=!clips.length||!output}
 });
 button('brFile',()=>{
   const a=document.createElement('a');
   a.href=URL.createObjectURL(new Blob([JSON.stringify(manifest(),null,2)],{type:'application/json'}));
   a.download=tr('EditDJI-选片清单.json');a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
   $('brStatus').textContent=tr('请把下载的 JSON 文件交给本地助手。');
 });
})();
