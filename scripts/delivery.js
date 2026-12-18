'use strict';
// Settings are local to this tab. Keep duration and batch sizes independent.
const deliveryChoice=(()=>{
 const buttons=[...$('brFormat').querySelectorAll('button')],amount=$('brAmount');
 amount.onfocus=()=>amount.select();
 const values={video:'60',live:'1',triptych:'1'};
 let kind='video';
 function select(next){
   kind=next;amount.value=values[kind];
   for(const b of buttons)b.setAttribute('aria-pressed',b.value===kind);
   const live=kind!=='video';
   for(const id of ['brPrefs','brExamples'])$(id).hidden=live;
   $('brBeauty').hidden=!live;
   if(!live)$('brSkin').checked=false;
   const quick=$('brQuick');
   quick.replaceChildren();
   for(let i=0;i<3;i++){
     const btn=document.createElement('button');
     btn.onclick=()=>{amount.value=btn.value;amount.dispatchEvent(new Event('input',{bubbles:true}))};
     quick.append(btn)
   }
   $('brMore').querySelector('summary').textContent=tr(live?'更多设置与美颜':'写几句感受或调整画面、音乐');
   $('brUnit').textContent=tr({video:'视频时长（秒）',live:'选出多少张',triptych:'选出多少组'}[kind]);
 }
 for(const b of buttons)b.onclick=()=>{
   select(b.value);amount.dispatchEvent(new Event('input',{bubbles:true}))
 };
 function read(total){
   const live=kind!=='video',tri=kind==='triptych';
   const max=live?Math.floor(total/(tri?3:1)):Number.MAX_SAFE_INTEGER;
   const n=amount.valueAsNumber;
   values[kind]=amount.value;
   amount.max=max;
   const options=live?(max<5?[1,2,3]:[1,3,5]):[15,30,60];
   [...$('brQuick').children].forEach((btn,i)=>{
     const v=options[i];
     btn.hidden=v>max;
     btn.value=v;
     btn.textContent=v+(live?(english?'':tri?' 组':' 张'):english?' s':' 秒');
     btn.setAttribute('aria-pressed',v===n)
   });
   const valid=Number.isSafeInteger(n)&&n>0&&n<=max;
   $('brCustom').classList.toggle('preset',valid&&options.includes(n));
   const limit=$('brLimit');
   limit.classList.toggle('invalid',!valid);
   limit.textContent=live?(tri?
     (english?'3 landscape clips per set · up to '+max+' sets · 9:16':'每组 3 条横屏素材，最多 '+max+' 组 · 竖屏 9∶16'):
     (english?'Up to '+max+' individual clips':'最多选 '+max+' 张，素材不重复'))+(english?' · 3 s each':' · 每条 3 秒'):'';
   if(!valid)limit.textContent+=english?' Enter a positive whole number in range.':' 请输入范围内的正整数。';
   if(!total)limit.textContent=tri?tr('三拼需要至少 3 条横屏素材。'):'';
   else if(!max)limit.textContent=tr('三拼需要至少 3 条横屏素材。');
   else if(!live&&valid)limit.textContent='';
   limit.hidden=!limit.textContent;
   return valid?(live?{kind,count:n,seconds:3}:{kind,seconds:n}):null
 }
 function reset(){
   Object.assign(values,{video:'60',live:'1',triptych:'1'});$('brSkin').checked=false;select('video')
 }
 return {select,read,reset,get kind(){return kind}}
})();
