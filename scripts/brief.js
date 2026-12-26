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
 function setMode(inspire){
   $('brInspire').setAttribute('aria-pressed',inspire);
   $('brDirect').setAttribute('aria-pressed',!inspire);
 }
 button('brInspire',()=>{setMode(true);update()});
 button('brDirect',()=>{setMode(false);update()});
 const creative=()=>({inspiration:$('brInspire').getAttribute('aria-pressed')==='true'});
 function creativeText(){
   if(creative().inspiration&&deliveryChoice.kind!=='triptych'&&sound()!=='smart')return english?
    'Follow docs/director.md. Show four public visual styles. Skip music.':'按 docs/director.md 先看四种网络设计参考，跳过音乐。';
   if(creative().inspiration)return english?
    'Follow docs/director.md. Show four distinct public design references first, never my frames. Offer three music previews after selection. Allow refresh, personal references and skipping.':
    '按 docs/director.md 先给四个不同方向的网络设计参考，不用我的画面。选定后给三首试听。均可换一组、自带参考或跳过。';
   return english?'Follow docs/director.md. Choose creatively, render and verify.':'按 docs/director.md 自主构思，直接制作并质检。'
 }
 const sound=()=>deliveryChoice.kind==='triptych'?'mute':$('brOriginalSound').value;
 function audioText(){
   return (english?{
    smart:'Smart audio: follow docs/resources.md. Check only finalists for announcements and wind. Preserve dialogue and ambience.',
    original:'Original audio only. No cleanup or music.',mute:'Silent export. No audio track.'
   }:{
    smart:'智能原声，按 docs/resources.md 仅检查入围区间，避开景区广播和风噪，保护对话与环境声。',
    original:'仅保留原声，不降噪、不加配乐。',mute:'静音，成品不含音轨。'
   })[sound()]
 }
 const manifest=()=>({version:1,output,sound:sound(),creative:creative(),live:output.kind==='video'?undefined:{
   mute:sound()==='mute',skin:$('brSkin').checked,steady:'auto',look:'smart',sdr:false,mark:false},brief:brief+(narration?'\n'+(english?'Narrative captions (narration) · ':'叙事文案（narration）· ')+voice.selectedOptions[0].text:''),narration,clips,scope:value('Source'),
   task:creative().inspiration?'plan':'first-cut',language:english?'en':'zh'});
 function update() {
   const mode=value('Source'),live=deliveryChoice.kind!=='video',tri=deliveryChoice.kind==='triptych';
   $('brSound').hidden=$('brSoundTip').hidden=tri;
   $('brSoundTip').textContent=tr({smart:'保留环境声与对话，尽量避开广播和风噪。',original:'保留现场录音，不自动降噪或加配乐。',mute:'成品不含声音。'}[sound()]);
   $('brStage').textContent=creative().inspiration?
     (!tri&&sound()!=='smart'?(english?'Explore four designs in chat. Music is skipped.':'发送后先看四种设计，跳过音乐。'):tr('发送到 AI 对话后，先看四种设计，再听三首音乐。都可以跳过。')):
     tr('发送到 AI 对话后，助手会直接选片、制作并检查成品。');
   $('brStory').placeholder=live?tr('比如，多选海边的画面，颜色自然一点。'):tr('比如，喜欢港风街拍。没想法也可以留空。');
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
   const direct=!creative().inspiration;
   const auto=mode==='auto';
   const instruction=!direct?(english?'Start with the brief only.':'先看需求摘要。'):english?'Start with scripts/shortlist.py and the existing index. Review only shortlisted images, expand for gaps. Keep manual ranges fixed.':'先用 scripts/shortlist.py 读取已有索引，只看入围图，缺镜再补。保留手动选区。';
   const action=creativeText();
   if(live){
     const requested=english?output.count+(tri?' Live triptychs':' individual Live clips'):output.count+(tri?' 组 Live 三拼':' 张 Live 图');
     const skin=$('brSkin').checked;
     brief=(english?[
       'EditDJI · '+requested+' · '+JSON.stringify(names)+' · '+clips.length+' candidates.',
       instruction, 'Use only the attached manifest. Keep manual ranges and avoid reuse. Follow docs/live.md.',
       tri?'Match landscape shots by scale, palette and motion in seamless vertical 9:16 sets.':'Choose varied moments with natural motion and expressions.',
       'Verify color profiles, restore and grade per shot. Stabilize selectively. '+(skin?'Light retouch on verified faces only.':'No retouching.'),
       'One 3 s MP4 per item. No cover images.',audioText(),value('Story'),action
     ]:[
       '请用 EditDJI 从活动 '+JSON.stringify(names)+' 的 '+clips.length+' 条候选里选出 '+requested+'。',
       instruction, '按 docs/live.md 执行，仅用随附清单，不重复素材，保留手动选区。缺清单请先索取。',
       tri?'每组三条横屏素材，按远近景、色调和运动节奏搭配，上中下无缝拼成竖屏 9∶16。':'选动作和表情自然、场景有变化的瞬间。',
       '逐镜核实色彩还原，智能调色，按需防抖。'+(skin?'仅对确认的人脸轻美颜。':'不美颜。'),
       '每份只交付一个 3 秒 MP4，不另存封面图。',audioText(),value('Story'),action
     ]).filter(Boolean).join('\n');
     $('brText').value=brief;return
   }
   const format=output.seconds+(english?' s video':' 秒视频');
   if(english){
     brief=clips.length?[
       'Use EditDJI to make a '+format+' from '+JSON.stringify(names)+'. '+$('brSource').selectedOptions[0].text+' ('+clips.length+' clips).',
       instruction+(auto?'':' Use only the attached selection. If missing, ask for the manifest.'),
       value('Story')||'Choose a story supported by the footage.',
       value('Route')?'Scene hints — '+value('Route'):tr('日常片以动作和声音串联。旅行片可推测地点，存疑用泛称。'),
       ['Ratio','Look','Face','Steady','Art'].map((k,i)=>['Frame','Grade','People','Stabilization','Illustration'][i]+' — '+value(k)).join(', '),
       audioText(),'Check motion, faces, color and sound.',
       creativeText()
     ].join('\n'):'';
     $('brText').value=brief?brief+noteText():'';
     return;
   }
   brief=clips.length ? [
    instruction,
    tr('请按 EditDJI 的 AGENTS.md 帮我制作')+format+(english?". Albums  ":'。活动 ')+JSON.stringify(names)+'，'+$('brSource').selectedOptions[0].text+(english?",  ":'共 ')+clips.length+(english?"  clips. ":' 条。')+(mode!=='auto'?tr('仅用随附选片清单，如缺失请先索取清单。'):tr('读取本地素材库并跳过排除项。')),
    value('Story')||'按素材构思故事。',
    value('Route')?(english?"Scene hints  ":'行程线索为 ')+value('Route')+'。':tr('日常片以动作和声音串联。旅行片可推测地点，存疑用泛称。'),
    Object.entries({Ratio:tr('画幅'),Look:tr('调色'),Face:tr('人物'),Steady:tr('防抖'),Art:tr('手绘动效')}).map(([k,label])=>label+'「'+value(k)+'」').join('，')+'。',
    audioText(),'检查表情、节奏、切点和色彩。',
    creativeText()
   ].join('\n') : '';
   $('brText').value=brief?brief+noteText():'';
 }
 button('briefOpen',()=>{ $('brSource').value='auto'; setMode(true);
   deliveryChoice.select(tab===1?'live':'video');$('brSkin').checked=false;$('brOriginalSound').value='smart';
   $('brDone').hidden=true;$('brForm').hidden=false;$('brMore').open=false;
   update(); dialog.showModal(); dialog.scrollTop=0; });
 panel.addEventListener('toggle',()=>{if(drafts.has(draftKey))drafts.get(draftKey).open=panel.open});
 button('brBack',()=>{$('brForm').hidden=false;$('brDone').hidden=true;$('brAgent').focus()});
 button('briefClose',()=>dialog.close());
 dialog.addEventListener('input',update);
 button('brClear',()=>{
   const reset=()=>{
     drafts.delete(draftKey);
     intents.delete(intentKey);
     draftKey=intentKey=null;
     panel.open=false;
   };
   reset();setMode(true);$('brOriginalSound').value='smart';deliveryChoice.reset();
   dialog.querySelectorAll('select:not(#brSource)').forEach(s=>s.selectedIndex=0);
   $('brStory').value=$('brRoute').value='';if(panel.hidden){update();reset()}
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
     const guide=english?' Follow docs/director.md.':' 按 docs/director.md 执行。';
     const command=data.creative.inspiration?(english?
       'Read AGENTS.md and run '+run+'. Start with public visual inspiration only. Do not display or upload personal media.':
       '请读 AGENTS.md，运行 '+run+'，从网络视觉参考开始。不要展示或上传个人素材。'):english?
       'Read AGENTS.md. Run '+run+' first. Use its brief and original row numbers. Review the returned sheet or listed cache images first. Do not dump the full manifest or scan all media. Expand only for gaps. Keep scope, manual ranges and the requested stopping point. No uploads.':
       '请读 AGENTS.md，先运行 '+run+' 。按返回的需求和原清单行号执行，先看返回的拼图或列出的缓存图。不要展开整份清单、重跑入库或逐条看原片。仅缺镜时补看候选，保留范围、手动选区和停止点，不上传素材。';
     try{
       await navigator.clipboard.writeText(command+guide);
       $('brForm').hidden=true;$('brDone').hidden=false;
       $('brResult').textContent=data.creative.inspiration?$('brStage').textContent:tr('发送后，AI 会按你的要求制作并检查成品。');
       dialog.scrollTop=0;$('brBack').focus()
     }
     catch{const t=$('brFallback'); t.hidden=false;t.value=command+guide;t.select();$('brStatus').textContent=tr('清单已保存，请复制上面的指令。')}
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
