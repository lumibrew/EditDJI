'use strict';
(()=>{
 const dialog=$('delivery'),scene=$('dlScene'),msg=$('dlMsg');
 let pool=[], picks=[], busy=false;
 for(let i=1;i<=16;i++){
   const n=String(i).padStart(2,'0');
   $('dlLook').add(new Option((english?"Look ":'风格 ')+n,'look'+n));
 }
 function open(here){
   pool=(tab===4?[]:results).filter(r=>!r.x.skip && r.f.start!=null && r.x.duration>=3)
    .map(({x,k,f})=>({x,k,start:f.start}));
   if(here){
     pool=pool.filter(r=>r.x!==cur);
     if(!cur.skip && isLive()) pool.unshift({x:cur,k:j,start:startMs/1000});
     else return;
     $('stage').querySelector('video')?.pause();
   }
   if(!pool.length)return toast(tr('当前没有可用的 3 秒选区，请进入 Live 候选或调整筛选'));
   picks=[pool[0]];
   $('dlThree').disabled=pool.filter(r=>r.x.w>=r.x.h).length<3;
   $('dlSDR').checked=false;
   $('dlPNG').value='';
   draw();dialog.showModal();dialog.scrollTop=0;
 }
 function draw(){
   const tri=picks.length===3, rows=$('dlRows');
   scene.className=tri?'stack':picks[0].x.h>picks[0].x.w?'portrait':'';
   rows.replaceChildren();scene.replaceChildren();
   msg.textContent='';
   $('dlOne').setAttribute('aria-pressed',String(!tri));
   $('dlThree').setAttribute('aria-pressed',String(tri));
   picks.forEach((r,n)=>{
     const img=new Image();
     img.alt=(english?"Middle ":'中间帧 ')+code(r.x);
     img.onerror=()=>{img.onerror=null;img.src=photo(r.x.frames[r.k])};
     img.src='/still?id='+r.x.id+'&j='+r.k+'&ms='+Math.round(r.start*1000);
     scene.append(img);
     const label=document.createElement('label'),sel=document.createElement('select');
     label.textContent=(tri?[tr('上格'),tr('中格'),tr('下格')][n]:tr('素材'))+'　'+time(r.start)+' – '+time(r.start+3);
     pool.forEach((o,i)=>{
       if(tri&&o.x.h>o.x.w)return;
       sel.add(new Option((o.x.star?'★ ':'')+code(o.x)+' · '+o.x.camera.replace('DJI Osmo ','')+' · '+tr(o.x.mode),i,false,o===r))
     });
     sel.title=r.x.name;
     sel.onchange=()=>{
       const next=pool[Number(sel.value)],other=picks.indexOf(next);
       if(other>=0)picks[other]=r;
       picks[n]=next;$('dlSDR').checked=false;draw();
     };
     label.append(sel);rows.append(label)
   });
   $('dlConfirm').hidden=!picks.some(r=>r.x.mode==='待确认');
   $('dlInfo').textContent=tri?tr('三格同时播放，选择已用镜头可互换。贴纸只在中格。'):tr('MP4 静音，JPG 取中间帧。')+($('dlThree').disabled?tr('三拼需当前结果中至少有三条横屏素材。'):'');
 }
 function png(){
   const f=$('dlPNG').files[0];
   if(!f)return null;
   if(f.size>5*1024*1024)throw Error(tr('请使用小于 5 MB 的透明 PNG'));
   return new Promise((ok,fail)=>{
     const r=new FileReader();r.onload=()=>ok(r.result.split(',')[1]);
     r.onerror=()=>fail(Error(tr('读取贴纸失败')));r.readAsDataURL(f)
   })
 }
 async function download(jpg){
   if(busy)return;
   if(!$('dlConfirm').hidden&&!$('dlSDR').checked){msg.textContent=tr('有素材缺少色彩标记，请核对拍摄模式。仅确认是 Rec.709 时勾选。');return}
   busy=true;
   const active=[...dialog.querySelectorAll('button,select,input')].filter(e=>!e.disabled);
   active.forEach(e=>e.disabled=true);
   msg.textContent=tr('正在本机渲染，请稍候…');
   try{
     const body={jpg,clips:picks.map(r=>({id:r.x.id,start:r.start})),look:$('dlLook').value,
       mark:$('dlMark').checked,sdr:$('dlSDR').checked,png:await png()};
     const res=await fetch('/make-live',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
     if(!res.ok)throw Error((await res.json()).message||tr('导出失败'));
     const a=document.createElement('a');a.href=URL.createObjectURL(await res.blob());
     a.download='EditDJI-'+(picks.length===3?tr('三拼'):tr('单幅'))+'-'+Date.now()+(jpg?'.jpg':'.mp4');
     a.click();setTimeout(()=>URL.revokeObjectURL(a.href),60000);
     msg.textContent=tr('已生成，请查看浏览器下载。');
   }catch(e){msg.textContent=localError(e.message)}
   finally{busy=false;active.forEach(e=>e.disabled=false)}
 }
 button('liveOpen',()=>open(false));button('liveHere',()=>open(true));
 button('dlClose',()=>dialog.close());dialog.oncancel=e=>{if(busy)e.preventDefault()};
 button('dlOne',()=>{picks=picks.slice(0,1);draw()});
 button('dlThree',()=>{picks=[...new Set([...picks,...pool])].filter(r=>r.x.w>=r.x.h).slice(0,3);$('dlSDR').checked=false;draw()});
 button('dlClear',()=>{$('dlPNG').value=''});
 button('dlJPG',()=>download(true));button('dlMP4',()=>download(false));
})();
