// 日期換算。模型不算日期，只有這裡算。同一份檔在 Node、App 頁面與 Mac 的 JavaScriptCore 都能跑。
(function(A){
'use strict';
const DAY=86400000,pad=n=>String(n).padStart(2,'0');
const utc=k=>Date.UTC(+k.slice(0,4),+k.slice(5,7)-1,+k.slice(8,10));
const key=(y,m,d)=>new Date(Date.UTC(y,m,d)).toISOString().slice(0,10);
const add=(k,n)=>new Date(utc(k)+n*DAY).toISOString().slice(0,10);
const diff=(a,b)=>Math.round((utc(a)-utc(b))/DAY);
const dow=k=>new Date(utc(k)).getUTCDay();
const Y=k=>+k.slice(0,4),M=k=>+k.slice(5,7)-1,D=k=>+k.slice(8,10);
const real=(y,m,d)=>{const k=key(y,m,d);return Y(k)===y&&M(k)===m&&D(k)===d?k:null};
const end=(y,m)=>key(y,m+1,0);
const month=(y,m)=>[key(y,m,1),end(y,m)];
const monday=k=>add(k,-((dow(k)+6)%7));
const local=d=>d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());
const DIGIT={'〇':0,'零':0,'一':1,'二':2,'兩':2,'两':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9};
function num(s){
 if(/^\d+$/.test(s))return +s;
 const small={a:1,an:1,one:1,two:2,three:3,four:4,five:5,six:6,seven:7,eight:8,nine:9,ten:10};
 if(s.toLowerCase() in small)return small[s.toLowerCase()];
 if(s==='半')return .5;
 const m=/^([一二兩两三四五六七八九])?(十)?([一二三四五六七八九])?$/.exec(s);
 if(!m||!s)return NaN;
 return m[2]?(m[1]?DIGIT[m[1]]:1)*10+(m[3]?DIGIT[m[3]]:0):DIGIT[m[1]??m[3]]
}
// 沒寫年份時，記事偏向之後的日子，問題偏向之前的日子。
function year(base,m,d,past){
 for(const y of [Y(base),Y(base)+1,Y(base)-1]){
  const k=real(y,m,d);if(!k)continue;
  const gap=diff(k,base);
  if(past?gap>-300&&gap<=65:gap>=-60&&gap<306)return k
 }
 return null
}
const N='(\\d{1,3}|[一二兩两三四五六七八九十半]{1,3})',W='[日天一二三四五六七]',WEEK='(?:週|周|星期|禮拜|礼拜)';
const WD=c=>({日:0,天:0,七:0,一:1,二:2,三:3,四:4,五:5,六:6})[c];
const EN='(sun|mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?)(?:day)?',ENWD=s=>['su','mo','tu','we','th','fr','sa'].indexOf(s.toLowerCase().slice(0,2));
const MON='(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\\.?',ENM=s=>['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec'].indexOf(s.toLowerCase().slice(0,3));
const EN_N='(\\d{1,3}|an?|one|two|three|four|five|six|seven|eight|nine|ten)';
const one=k=>k&&[k,k];
const shift=w=>/^(上上|前)/.test(w)?-2:/^上/.test(w)?-1:/^下下/.test(w)?2:/^下/.test(w)?1:0;
const inWeek=(b,n,day)=>add(monday(b),n*7+(day+6)%7);
function near(b,day,past){const g=(day-dow(b)+7)%7;return add(b,past?(g?g-7:0):g)}
function months(b,n){const y=Y(b),m=M(b)+n,last=D(end(y,m));return key(y,m,Math.min(D(b),last))}
const season=(b,a,z,past)=>{let y=Y(b);const from=y=>key(y,a,1),to=y=>end(a>z?y+1:y,z);if(past&&from(y)>b)y--;if(!past&&to(y)<b)y++;return [from(y),to(y)]};
const RULES=[
 ['(\\d{4})[-/.年](\\d{1,2})[-/.月](\\d{1,2})[日號号]?',m=>one(real(+m[1],m[2]-1,+m[3]))],
 ['(\\d{4})年(\\d{1,2})月',m=>month(+m[1],m[2]-1)],
 ['(\\d{4})年',m=>[m[1]+'-01-01',m[1]+'-12-31']],
 ['大後天|大后天',(m,b)=>one(add(b,3))],['大前天',(m,b)=>one(add(b,-3))],
 ['後天|后天|day after tomorrow',(m,b)=>one(add(b,2))],['前天|day before yesterday',(m,b)=>one(add(b,-2))],
 ['明天|明日|明早|明晚|tomorrow',(m,b)=>one(add(b,1))],['昨天|昨日|昨晚|yesterday|last night',(m,b)=>one(add(b,-1))],
 ['今天|今日|今晚|今早|today|tonight|this (?:morning|afternoon|evening)',(m,b)=>one(b)],
 // 期間
 ['(?:最近|近|過去|过去|這|这|前)'+N+'(?:個|个)?(天|日|週|周|星期|禮拜|礼拜|月|年)(?!前|後|后)(?:內|内|以來|以来|來|来)?',(m,b)=>{const n=num(m[1]);return n>0?[/月/.test(m[2])?months(b,-n):/年/.test(m[2])?months(b,-12*n):add(b,-Math.round(n*(/天|日/.test(m[2])?1:7))),b]:null}],
 ['(?:last|past|previous) '+EN_N+' (day|week|month|year)s?',(m,b)=>{const n=num(m[1]),u=m[2].toLowerCase();return [u==='month'?months(b,-n):u==='year'?months(b,-12*n):add(b,-n*(u==='day'?1:7)),b]}],
 ['(?:未來|未来|接下來|接下来)'+N+'(?:個|个)?(天|週|周|星期|禮拜|礼拜|月)',(m,b)=>{const n=num(m[1]);return [b,/月/.test(m[2])?months(b,n):add(b,Math.round(n*(/天/.test(m[2])?1:7)))]}],
 [N+'(?:個|个)?(天|日|週|周|星期|禮拜|礼拜|月|年)(前|後|后|內|内)',(m,b)=>{const n=num(m[1]),s=m[3]==='前'?-1:1,to=/月/.test(m[2])?months(b,s*n):/年/.test(m[2])?months(b,s*12*n):add(b,Math.round(s*n*(/天|日/.test(m[2])?1:7)));return !(n>0)?null:/內|内/.test(m[3])?[b,to]:/月/.test(m[2])?[add(to,-10),add(to,10)]:/年/.test(m[2])?[add(to,-45),add(to,45)]:/天|日/.test(m[2])?one(to):[add(to,-3),add(to,3)]}],
 [EN_N+' (day|week|month|year)s? ago',(m,b)=>{const n=num(m[1]),u=m[2].toLowerCase();if(u==='day')return one(add(b,-n));if(u==='week')return [add(b,-7*n-3),add(b,-7*n+3)];const t=months(b,-n*(u==='year'?12:1)),w=u==='year'?45:10;return [add(t,-w),add(t,w)]}],
 ['(?:in|within) '+EN_N+' (day|week|month)s?',(m,b)=>{const n=num(m[1]),u=m[2].toLowerCase();return one(u==='month'?months(b,n):add(b,n*(u==='day'?1:7)))}],
 // 星期
 ['(上上|下下|上|下|這|这|本)(?:一)?(?:個|个)?'+WEEK+'('+W+')',(m,b)=>one(inWeek(b,shift(m[1]),WD(m[2])))],
 ['(上上|下下|上|下|這|这|本)(?:一)?(?:個|个)?'+WEEK+'(?:末)',(m,b)=>[inWeek(b,shift(m[1]),6),inWeek(b,shift(m[1]),0)]],
 ['(上上|下下|上|下|這|这|本)(?:一)?(?:個|个)?'+WEEK,(m,b)=>[inWeek(b,shift(m[1]),1),inWeek(b,shift(m[1]),0)]],
 ['週末|周末|weekend',(m,b,p)=>{const s=near(b,6,p);return [s,add(s,1)]}],
 ['(?<!每|每個|每个)'+WEEK+'('+W+')',(m,b,p)=>one(near(b,WD(m[1]),p))],
 ['(last|next|this) '+EN+'\\b',(m,b)=>{const d=ENWD(m[2]),w=m[1].toLowerCase();return one(w==='last'?add(near(add(b,-1),d,true),0):inWeek(b,w==='next'?1:0,d))}],
 ['(last|next|this) week',(m,b)=>{const n={last:-1,next:1,this:0}[m[1].toLowerCase()];return [inWeek(b,n,1),inWeek(b,n,0)]}],
 ['(?<!every |each )\\b'+EN+'\\b(?!s)',(m,b,p)=>/^(sun|mon|sat|wed|fri)$/i.test(m[0])&&!/^[A-Z]/.test(m[0])?null:one(near(b,ENWD(m[1]),p))],
 // 月
 ['(上上|下下|上|下|這|这|本)(?:一)?(?:個|个)?月(?:的)?(\\d{1,2})[日號号]?',(m,b)=>one(real(...ym(b,shift(m[1])),+m[2]))],
 ['(上上|下下|上|下|這|这|本)(?:一)?(?:個|个)?月(?:的)?底',(m,b)=>{const [y,x]=ym(b,shift(m[1]));return [add(end(y,x),-4),end(y,x)]}],
 ['(上上|下下|上|下|這|这|本)(?:一)?(?:個|个)?月(?:的)?初',(m,b)=>{const [y,x]=ym(b,shift(m[1]));return [key(y,x,1),key(y,x,7)]}],
 ['(上上|下下|上|下|這|这|本)(?:一)?(?:個|个)?月',(m,b)=>month(...ym(b,shift(m[1])))],
 ['(last|next|this) month',(m,b)=>month(...ym(b,{last:-1,next:1,this:0}[m[1].toLowerCase()]))],
 ['(去年|今年|明年|前年)(?:的)?(\\d{1,2}|[一二三四五六七八九十]{1,2})月(?:(\\d{1,2})[日號号])?',(m,b)=>{const y=Y(b)+{去年:-1,今年:0,明年:1,前年:-2}[m[1]],x=num(m[2])-1;return x<0||x>11?null:m[3]?one(real(y,x,+m[3])):month(y,x)}],
 ['(\\d{1,2}|[一二三四五六七八九十]{1,2})月(\\d{1,2}|[一二三四五六七八九十]{1,3})[日號号]?',(m,b,p)=>one(year(b,num(m[1])-1,num(m[2]),p))],
 ['(\\d{1,2}|[一二三四五六七八九十]{1,2})月(底|初|中)',(m,b,p)=>{const k=year(b,num(m[1])-1,15,p);if(!k)return null;const e=end(Y(k),M(k));return m[2]==='底'?[add(e,-4),e]:m[2]==='初'?[key(Y(k),M(k),1),key(Y(k),M(k),7)]:[key(Y(k),M(k),11),key(Y(k),M(k),20)]}],
 ['(?<!\\d|個|个)(\\d{1,2}|[一二三四五六七八九十]{1,2})月(?:份)?(?!前|後|后|內|内)',(m,b,p)=>{const k=year(b,num(m[1])-1,15,p);return k&&month(Y(k),M(k))}],
 ['(?<![\\d/.])(\\d{1,2})/(\\d{1,2})(?![\\d/]|\\s*(?:包|杯|匙|斤|顆|颗|盒|cup))',(m,b,p)=>+m[1]<1||+m[1]>12?null:one(year(b,m[1]-1,+m[2],p))],
 [MON+'\\s+(\\d{1,2})(?:st|nd|rd|th)?\\b',(m,b,p)=>one(year(b,ENM(m[1]),+m[2],p))],
 ['(\\d{1,2})(?:st|nd|rd|th)?\\s+(?:of\\s+)?'+MON+'\\b',(m,b,p)=>one(year(b,ENM(m[2]),+m[1],p))],
 ['(?:in|since|during|last|this|of|from) '+MON+'\\b',(m,b,p)=>{const k=year(b,ENM(m[1]),15,p);return k&&month(Y(k),M(k))}],
 ['月底|end of (?:the|this) month',(m,b)=>{const e=end(Y(b),M(b));return [add(e,-4),e]}],
 ['月初',(m,b,p)=>{const x=D(b)>10&&!p?ym(b,1):ym(b,0);return [key(...x,1),key(...x,7)]}],
 ['(?<![\\d月/])(\\d{1,2})[號号日](?!電池|电池|出口|線|线|球|店|房|門|门|車|车)|\\bthe (\\d{1,2})(?:st|nd|rd|th)\\b',(m,b,p)=>{const d=+(m[1]||m[2]);let k=real(...ym(b,0),d);if(!k||(p?k>b:k<b))k=real(...ym(b,p?-1:1),d)||k;return one(k)}],
 // 年與季節
 ['去年|last year',(m,b)=>[(Y(b)-1)+'-01-01',(Y(b)-1)+'-12-31']],['今年|this year',(m,b)=>[Y(b)+'-01-01',Y(b)+'-12-31']],
 ['明年|next year',(m,b)=>[(Y(b)+1)+'-01-01',(Y(b)+1)+'-12-31']],['前年',(m,b)=>[(Y(b)-2)+'-01-01',(Y(b)-2)+'-12-31']],
 ['暑假|summer (?:break|holiday)',(m,b,p)=>season(b,6,7,p)],['夏天|夏季|summer',(m,b,p)=>season(b,5,8,p)],
 ['秋天|秋季|autumn|\\bfall\\b',(m,b,p)=>season(b,8,10,p)],['春天|春季|spring',(m,b,p)=>season(b,2,4,p)],['冬天|冬季|winter',(m,b,p)=>season(b,11,1,p)],
].map(([re,fn])=>[new RegExp(re,'giu'),fn]);
function ym(b,n){const m=M(b)+n;return [Y(b)+Math.floor(m/12),((m%12)+12)%12]}
// 找出文字裡所有日期。重疊時留先出現、較長的那個。
function all(text,base,past=false){
 const t=String(text).normalize('NFKC'),hits=[];
 for(const [re,fn] of RULES){
  re.lastIndex=0;
  for(let m;(m=re.exec(t));){
   const r=fn(m,base,past);
   if(r&&r[0]&&r[1])hits.push({phrase:m[0],at:m.index,from:r[0],to:r[1]});
   if(!m[0])re.lastIndex++
  }
 }
 hits.sort((a,b)=>a.at-b.at||b.phrase.length-a.phrase.length);
 const out=[];
 for(const h of hits){
  const clash=out.findIndex(o=>h.at<o.at+o.phrase.length&&o.at<h.at+h.phrase.length);
  if(clash<0)out.push(h);else if(h.phrase.length>out[clash].phrase.length)out[clash]=h
 }
 return out.sort((a,b)=>a.at-b.at)
}
A.dates={add,diff,dow,all,local,months,end,Y,M,D,num};
})(globalThis.NoteAI??={});
