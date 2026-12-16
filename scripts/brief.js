'use strict';
(() => {
 const dialog = $('brief');
 const value = name => $('br'+name).value.trim();
 let clips = [];
 const manifest=()=>({version:1,brief:$('brText').value,clips,scope:value('Source'),
   task:$('brMode').selectedIndex===1?'first-cut':'plan',language:english?'en':'zh'});
 function update() {
   const mode=value('Source'), live=value('Format').includes('Live');
   $('autoHint').hidden=mode!=='auto';
   const rows=mode==='results' ? (tab===4?[]:results) : source().map(x=>{
     let f=x.frames.find(f=>f.file===x.pick)||x.frames[x.best||0];
     if(live&&f?.start==null)f=x.frames.find(t=>t.start!=null);
     return {x,f:f&&displayFrame(x,x.frames.indexOf(f))};
   });
   clips=rows.filter(({x,f})=>!x.skip && f && (mode!=='stars'||x.star) &&
     (!live || (x.duration>=3 && f.start!=null))).map(({x,f})=>({
     id:x.id,album:x.album,name:x.name,date:x.date,mode:x.mode,camera:x.camera,
     favorite:!!x.star,point:f.t,start:f.start??null,stop:f.stop??null,manual:!!f.custom
   }));
   const names=[...new Set(clips.map(x=>x.album))];
   const unknown=clips.filter(c=>!c.mode||c.mode.includes('待确认')).length;
   $('briefCount').textContent=clips.length ? names.length+(english?(names.length===1?" album · ":" albums · "):' 个活动 · ')+clips.length+(english?" candidates · ":' 条候选 · ')+clips.filter(c=>c.favorite).length+(english?" favorites":' 条收藏')+(unknown?' · '+unknown+(english?" unknown profiles":' 条色彩待确认'):'') :
     tr('没有符合条件的素材，请调整范围。已排除和无可用帧的素材都会跳过。');
   $('brFallback').hidden=true; $('brAgent').disabled=$('brFile').disabled=$('brCopy').disabled=!clips.length;
   $('brStatus').textContent='';
   const direct=$('brMode').selectedIndex===1;
   const auto=mode==='auto';
   const instruction=auto? (english?'Review all eligible clips in these albums, including other cached frames. Pick the shots and edit points yourself. Only manual ranges are fixed.':'请自动分析所选活动里的全部可用素材，自行比较其他采样帧、选镜头和剪辑点。仅手动选区固定，推荐时间点可调整。'):'';
   const action=direct?(english?'Render a first cut in a new folder and verify it.':'直接剪出初版，保存到新目录并核验。'):(english?'Propose a plan first and wait for my approval before rendering.':'先出方案等我确认，不直接渲染整片。');
   if(english){
     $('brText').value=clips.length?[
       'Use EditDJI to make a '+value('Format')+' from '+JSON.stringify(names)+'. '+$('brSource').selectedOptions[0].text+' ('+clips.length+' clips).',
       auto?instruction:'Use only the attached selection. If missing, ask for the manifest.',
       value('Story')||(direct?'Choose a story supported by the footage.':'Suggest two story ideas based on visible actions.'),
       value('Route')?'Scene hints — '+value('Route'):tr('日常片以动作和声音串联。旅行片可推测地点，存疑用泛称。'),
       ['Ratio','Look','Face','Steady','Art','Audio'].map((k,i)=>['Frame','Grade','People','Stabilization','Illustration','Sound'][i]+' — '+value(k)).join(', '),
       live?'3 seconds per clip. Use the middle frame as cover.':'Check motion, faces, color and sound.',
       action
     ].join('\n'):'';
     return;
   }
   $('brText').value=clips.length ? [
    instruction,
    tr('请按 EditDJI 的 AGENTS.md 帮我制作')+value('Format')+(english?". Albums  ":'。活动 ')+JSON.stringify(names)+'，'+$('brSource').selectedOptions[0].text+(english?",  ":'共 ')+clips.length+(english?"  clips. ":' 条。')+(mode!=='auto'?tr('仅用随附选片清单，如缺失请先索取清单。'):tr('读取本地素材库并跳过排除项。')),
    value('Story')||(direct?'按素材确定一个主题。':tr('请从可见动作和场景提出两个故事方向。')),
    value('Route')?(english?"Scene hints  ":'行程线索为 ')+value('Route')+'。':tr('日常片以动作和声音串联。旅行片可推测地点，存疑用泛称。'),
    Object.entries({Ratio:tr('画幅'),Look:tr('调色'),Face:tr('人物'),Steady:tr('防抖'),Art:tr('手绘动效'),Audio:tr('声音')}).map(([k,label])=>label+'「'+value(k)+'」').join('，')+'。',
    live?'逐条 3 秒整，中间帧作封面。':'检查表情、节奏、切点和色彩。',
    (value('Art')==='不加'?'': tr('动效建议请说明出现位置、心情和动作。'))+action
   ].join('\n') : '';
 }
 button('briefOpen',()=>{ $('brSource').value='auto'; $('brMode').selectedIndex=0;
   if(tab===1){$('brFormat').selectedIndex=2;$('brSource').value='results'}
   else if(value('Format').includes('Live'))$('brFormat').selectedIndex=0;
   update(); dialog.showModal(); dialog.scrollTop=0; });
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
   dialog.querySelectorAll('select:not(#brSource)').forEach(s=>s.selectedIndex=0);
   $('brStory').value=$('brRoute').value='';update();
 });
 button('brCopy',async()=>{
   try{await navigator.clipboard.writeText($('brText').value);$('brStatus').textContent=tr('已复制。')+(value('Source')!=='auto'?tr('请一并下载选片清单交给助手。'):tr('粘贴给助手即可开始提案。'))}
   catch{$('brText').select();$('brStatus').textContent=tr('已选中说明，请按 Ctrl+C 复制。')}
 });
 button('brAgent',async()=>{
   $('brAgent').disabled=true;
   try{
     const {file}=await post('/handoff',manifest());
     const command=(english?"Read AGENTS.md and docs/guide.en.md, then open ":'请先读取本项目的 AGENTS.md，再打开 ')+file+tr('。按 brief 中的剪辑方式执行，只使用 clips 列出的素材，保留手动选区。先核对素材是否在线，不要上传原片。');
     try{await navigator.clipboard.writeText(command);$('brStatus').textContent=(english?"Prompt copied. Paste it into your assistant. Saved to ":'已复制指令，粘贴给本地助手即可。清单保存在 ')+file}
     catch{const t=$('brFallback'); t.hidden=false;t.value=command;t.select();$('brStatus').textContent=tr('清单已保存，请复制上面的指令。')}
   }catch{$('brStatus').textContent=tr('保存失败，请下载清单并附给助手。')}
   finally{$('brAgent').disabled=!clips.length}
 });
 button('brFile',()=>{
   const a=document.createElement('a');
   a.href=URL.createObjectURL(new Blob([JSON.stringify(manifest(),null,2)],{type:'application/json'}));
   a.download=tr('EditDJI-选片清单.json');a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
   $('brStatus').textContent=tr('请把下载的 JSON 文件交给本地助手。');
 });
})();
