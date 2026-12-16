'use strict';
(() => {
 const dialog = $('brief');
 const value = name => $('br'+name).value.trim();
 let clips = [];
 function update() {
   const mode=value('Source'), live=value('Format').includes('Live');
   const rows=mode==='results' ? (tab===4?[]:results) : source().map(x=>{
     const f=x.frames.find(f=>f.file===x.pick)||x.frames[x.best||0];
     return {x,f:f&&displayFrame(x,x.frames.indexOf(f))};
   });
   clips=rows.filter(({x,f})=>!x.skip && f && (mode!=='stars'||x.star) &&
     (!live || (x.duration>=3 && f.start!=null))).map(({x,f})=>({
     id:x.id,album:x.album,name:x.name,date:x.date,mode:x.mode,camera:x.camera,
     favorite:!!x.star,point:f.t,start:f.start??null,stop:f.stop??null,manual:!!f.custom
   }));
   const names=[...new Set(clips.map(x=>x.album))];
   const unknown=clips.filter(c=>!c.mode||c.mode.includes('待确认')).length;
   $('briefCount').textContent=clips.length ? names.length+' 个活动 · '+clips.length+' 条候选 · '+clips.filter(c=>c.favorite).length+' 条收藏'+(unknown?' · '+unknown+' 条色彩待确认':'') :
     '没有符合条件的素材，请调整范围。已排除和无可用帧的素材都会跳过。';
   $('brFallback').hidden=true; $('brAgent').disabled=$('brFile').disabled=$('brCopy').disabled=!clips.length;
   $('brStatus').textContent='';
   $('brText').value=clips.length ? [
    '请按 EditDJI 的 AGENTS.md 帮我制作'+value('Format')+'。活动 '+JSON.stringify(names)+'，'+$('brSource').selectedOptions[0].text+'共 '+clips.length+' 条。'+(mode==='results'?'仅用随附选片清单，如缺失请先索取清单。':'读取本地素材库并跳过排除项。'),
    value('Story')||'请从可见动作和场景提出两个故事方向。',
    value('Route')?'行程线索为 '+value('Route')+'。':'日常片以动作和声音串联。旅行片可推测地点，存疑用泛称。',
    Object.entries({Ratio:'画幅',Look:'调色',Face:'人物',Steady:'防抖',Art:'手绘动效',Audio:'声音'}).map(([k,label])=>label+'「'+value(k)+'」').join('，')+'。',
    live?'先列候选和建议条数，逐条 3 秒整，中间帧作封面。':'先给故事、镜头节奏和代表帧试色。收藏优先，检查表情和切点。',
    (value('Art')==='不加'?'': '动效建议请说明出现位置、心情和动作。')+'先出方案等我确认，不直接渲染整片。'
   ].join('\n') : '';
 }
 button('briefOpen',()=>{ $('brSource').value=(tab===0&&!ranking&&!$('q').value&&results.length===source().filter(x=>!x.skip&&x.frames.length).length)?'album':'results';
   if(tab===1)$('brFormat').selectedIndex=2;
   else if(value('Format').includes('Live'))$('brFormat').selectedIndex=0;
   update(); dialog.showModal(); dialog.scrollTop=0; });
 button('briefClose',()=>dialog.close());
 dialog.addEventListener('input',update);
 button('brDaily',()=>{
   $('brStory').value='下楼散步，拍到路边的小花。想从抬头看天剪到低头看花，留一点风声，不用标地点。';
   for(const [key,index] of Object.entries({Look:2,Art:0,Audio:1,Steady:0}))
     $('br'+key).selectedIndex=index;
   $('brPrefs').open=true;update();
 });
 button('brExample',()=>{
   $('brStory').value='想拍假期里慢下来的感觉。用一个真实的动作串起出发和停留，字幕短一点。';
   for(const [key,index] of Object.entries({Look:1,Art:2,Audio:0,Steady:0}))
     $('br'+key).selectedIndex=index;
   $('brPrefs').open=true;update();
 });
 button('brClear',()=>{
   dialog.querySelectorAll('select:not(#brSource)').forEach(s=>s.selectedIndex=0);
   $('brStory').value=$('brRoute').value='';update();
 });
 button('brCopy',async()=>{
   try{await navigator.clipboard.writeText($('brText').value);$('brStatus').textContent='已复制。'+(value('Source')==='results'?'请一并下载选片清单交给助手。':'粘贴给助手即可开始提案。')}
   catch{$('brText').select();$('brStatus').textContent='已选中说明，请按 Ctrl+C 复制。'}
 });
 button('brAgent',async()=>{
   const brief=$('brText').value;
   $('brAgent').disabled=true;
   try{
     const {file}=await post('/handoff',{brief,clips});
     const command='请先读取本项目的 AGENTS.md，再打开 '+file+'。按 brief 提案，只使用 clips 列出的素材，保留手动选区。先核对素材是否在线，不要上传原片。';
     try{await navigator.clipboard.writeText(command);$('brStatus').textContent='已复制指令，粘贴给本地助手即可。清单保存在 '+file}
     catch{const t=$('brFallback'); t.hidden=false;t.value=command;t.select();$('brStatus').textContent='清单已保存，请复制上面的指令。'}
   }catch{$('brStatus').textContent='保存失败，请下载清单并附给助手。'}
   finally{$('brAgent').disabled=!clips.length}
 });
 button('brFile',()=>{
   const a=document.createElement('a');
   a.href=URL.createObjectURL(new Blob([JSON.stringify({version:1,brief:$('brText').value,clips},null,2)],{type:'application/json'}));
   a.download='EditDJI-选片清单.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
   $('brStatus').textContent='请把下载的 JSON 文件交给本地助手。';
 });
})();
