// Question-only boundary. No notes, evidence index, model confidence or write tool.
const topicGuard=(()=>{
 const issued=new WeakSet(),pendingProofs=new WeakMap()
 const categories=Object.freeze({buy:Object.freeze(['配方奶','配方奶粉','奶粉']),visit:Object.freeze(['牙醫','牙科','洗牙']),remind:Object.freeze(['領貨','取件','快遞','包裹'])})
 const fold=s=>s.normalize('NFKC').toLowerCase()
 const topicKey=s=>fold(s).replace(/[\s，。、！？?！,.]/g,'')
 const generic=/^(?:\d+|今年|去年|上月|本月|這個月|上個月|本週|上週|今天|昨天|前天|總計|金額|多少錢|多少|花費|消費|購買|時間|帳單)$/
 const validTopic=s=>typeof s==='string'&&s.length<=64&&topicKey(s).length>=2&&/^[\p{L}\p{N}]+$/u.test(topicKey(s))&&!generic.test(topicKey(s))
 function readRaw(question,raw){
  if(raw==null)return Object.freeze({status:'absent'})
  if(typeof raw!=='string'||raw.length>512)return Object.freeze({status:'invalid'})
  try{
   const p=JSON.parse(raw)
   if(!p||Object.keys(p).sort().join()!=='intent,topic'||!['buy','visit','remind','text'].includes(p.intent)||!validTopic(p.topic)||!question.includes(p.topic))return Object.freeze({status:'invalid'})
   return Object.freeze({status:'valid',intent:p.intent,topic:p.topic})
  }catch{return Object.freeze({status:'invalid'})}
 }
 // Map normalized syntax back to the original UTF-16 span, including width changes.
 function view(question){
  let s='',at=0;const starts=[],ends=[]
  for(const c of question){
   const next=at+c.length
   if(!/\s/u.test(c))for(const x of fold(c)){s+=x;for(let i=0;i<x.length;i++){starts.push(at);ends.push(next)}}
   at=next
  }
  s=s.replace(/[?!。]+$/u,'')
  return {s,starts,ends}
 }
 function quotes(s){
  const pairs={'「':'」','『':'』','“':'”','"':'"'},closers=new Set(Object.values(pairs));let open=null,result=null,mask=s.split('')
  for(let i=0;i<s.length;i++){
   const c=s[i]
   if(open&&c===open.close){
    if(result)return null
    result={outerStart:open.at,outerEnd:i+1,start:open.at+1,end:i}
    for(let j=open.at;j<=i;j++)mask[j]='_'
    open=null
   }else if(pairs[c]){if(open||result)return null;open={at:i,close:pairs[c]}}
   else if(closers.has(c))return null
  }
  return open?null:{one:result,outside:mask.join('')}
 }
 function specFor(parsed,candidate,source){
  const topic=candidate?.topic||'',terms=!candidate?.quoted&&categories[parsed.intent]?.includes(topic)?categories[parsed.intent]:null
  const spec=Object.freeze({question:parsed.question,intent:parsed.intent,topic,span:Object.freeze(candidate?{start:candidate.start,end:candidate.end}:{start:0,end:0}),period:parsed.period,limit:parsed.limit,selector:parsed.selector,source,matcherMode:terms?'category':'literal',matcherTerms:terms||Object.freeze(topic?[topic]:[])})
  issued.add(spec);return spec
 }
 const templates=[
  ['buy','purchase-summary',/^(?:我)?(?:買過|買了|購買|買|補)的?(?<topic>.+?)[，,]?(?:到底|究竟)?(?:一共|總共|共)?(?:花了多少錢|花多少錢|花了多少|花多少|多少錢|花費多少|支出多少|幾次|多少次)(?:嗎|呢)?$/d],
  ['buy','purchase-summary',/^(?:我)?(?:買過|買了|購買|買)(?:幾次|多少次)(?<topic>.+?)(?:嗎|呢)?$/d],
  ['buy','purchase-summary',/^(?<topic>.+?)[，,]?(?:到底|究竟)?(?:一共|總共|共)?(?:花了多少錢|花多少錢|花了多少|花多少|多少錢|花費多少|總計多少錢)(?:嗎|呢)?$/d],
  ['buy','purchase-summary',/^(?:我)?(?:什麼時候|何時|哪天|哪一天)(?:買過|買了|購買|買|補)(?<topic>.+?)(?:嗎|呢)?$/d],
  ['buy','purchase-summary',/^(?:我)?(?:上次|最後一次|最近)(?:買過|買了|購買|買|補)(?<topic>.+?)(?:是)?(?:哪天|哪一天|什麼時候|何時)(?:嗎|呢)?$/d],
  ['visit','next-appointment',/^(?<next>下一次|下次)?(?<topic>.+?)(?<op>預約|掛號)(?:是)?(?:幾點|幾號|哪一天|哪天|什麼時候|何時)(?:嗎|呢)?$/d],
  ['text','literal-text',/^(?:請)?(?:幫我查|幫我找|查詢|查看|查|找)(?<topic>.+)$/d],
  ['text','literal-text',/^(?<topic>.+?)(?:寫了什麼|有什麼內容|記了什麼)(?:嗎|呢)?$/d],
  ['text','literal-text',/^(?<topic>.+)的記事$/d],
  ['remind','reminder-record',/^(?:我)?(?:最後一次|上一次|上次)?被?提醒(?<topic>.+?)(?:是)?(?:何時|什麼時候|幾點|哪天)(?:嗎|呢)?$/d],
  ['remind','reminder-record',/^(?<topic>.+?)(?:排定提醒|提醒)(?:是)?(?:何時|幾點|什麼時候)(?:嗎|呢)?$/d],
  ['text','bare-keyword',/^(?<topic>[\p{L}\p{N}]+)$/du],
 ]
 function assess(question,raw=null,limit=0){
  const rawAssessment=readRaw(typeof question==='string'?question:'',raw),source=rawAssessment.status==='valid'?'model':'rules'
  const stop=reason=>({mode:'blocked',source,reason,rawAssessment})
  if(typeof question!=='string'||!question.trim()||question.length>200)return stop('invalid-question')
  if(![0,30,90].includes(limit))return stop('invalid-range')
  const v=view(question),q=v.s,quoted=quotes(q)
  if(!quoted)return stop('ambiguous-quotes')
  if(/明天|後天|明日|後日|翌日|隔天|週末|周末|下星期|下禮拜|下周|下季|這季|每天|每日|每週|每周|每月|每年|(?:星期|禮拜|週|周)[一二三四五六日天]/.test(quoted.outside))return stop('unsupported-date')
  if(/以及|還有另一|分別|加起來各|或是|不含|扣掉|扣除|不算/.test(q)||/[、+＋&＆]/.test(question))return stop('compound-or-exclusion')
  const windows=q.match(/(?:最近|近|過去)(?:30|90)天/g)||[],withoutWindow=windows.length===1?q.replace(windows[0],''):q
  const dates=q.match(/上個月|上月|這個月|這月|本月|今年|去年|昨天|今天|前天|上週|本週|這週|上星期|這星期/g)||[]
  if(windows.length>1||dates.length>1||windows.length&&dates.length||/[零一二兩三四五六七八九十百半]+個?(?:月|年|天|週|星期)|禮拜|最近\d|本季|月初|月底|年初|年底|前幾|這幾|\d+[年月日天週]|上上|前年|上季|本季|去年底|去年初|下月|下個月|下週|明年|近幾|過去|上個禮拜|\d{4}[-/]/.test(withoutWindow))return stop('unsupported-date')
  if(/沒有(?!有)|沒買|沒去|不曾|未買|不是|別算|不要|排除|除了|尚未|取消|作廢/.test(q.replace(/有沒有|沒有完成/g,'')))return stop('negative-or-exclusion')
  if(/不計|未計|除去|除外|減去|剔除|撇除|去掉/.test(quoted.outside))return stop('negative-or-exclusion')
  let offset=q.startsWith('請問')?2:0,period=''
  const prefix=q.slice(offset).match(/^(?:我)?(?<period>(?:最近|近|過去)(?:30|90)天|上個月|上月|這個月|這月|本月|今年|去年|昨天|今天|前天|上週|本週|這週|上星期|這星期)/)
  if(prefix){offset+=prefix[0].length;if(windows.length)limit=Math.min(limit||90,Number(windows[0].match(/\d+/)[0]));else period=prefix.groups.period}
  if((windows.length||dates.length)&&!prefix)return stop('unsupported-date-position')
  const core=q.slice(offset)
  const pending=/^(?:幫我|整理|列出|查詢|查看|我|還有|有|哪些|什麼|幾件|事|事情|一直|的|項目|記事)*(?:待辦|沒做完|未完成|沒完成|沒有完成)(?:事項|項目|的|記事|事情|事|有哪些|清單|嗎|呢)*$/.test(core)
  if(pending){
   const parsed={question,intent:'pending',selector:'pending-literal',period,limit}
   return {mode:'direct',source:'rules',reason:'literal-pending',rawAssessment,spec:specFor(parsed,null,'rules')}
  }
  if(/還有|並且|同時|加上|各自|一起|再加/.test(quoted.outside))return stop('compound-or-exclusion')
  // These predicates are unsupported by the current fact schema. A topic click cannot add them.
  if(/現金|刷卡|信用卡|付款方式|含運|運費|未付款|已付款|只算|只計|僅算|(?:只|僅)(?:統計|計算|計入)|每次|單價|平均|幾包|幾罐|幾瓶|幾個|多少(?:包|罐|瓶|公斤|公克|克|毫升|公升)|[\d零一二兩三四五六七八九十百]+(?:包|罐|瓶|個|件|盒|組|款|公斤|公克|克|毫升|公升|元|塊)|現付|分期|折扣|折價|含稅|未稅|實際完成|送達|何時響|比較|比起|至少|至多|超過|以上|以下|介於|低於|高於|大於|小於/.test(quoted.outside))return stop('unsupported-condition')
  let parsed=null,match=null
  for(const [intent,selector,re] of templates){
   const m=re.exec(core)
   if(m){parsed={question,intent,selector,period,limit};match=m;break}
  }
  if(!parsed)return stop('unsupported-syntax')
  // Purchase facts have amount/date, not refund balances, promotion terms or
  // fulfillment/payment state. A noun-shaped capture cannot grant a missing
  // predicate. Quoted literal titles and ordinary text search retain their
  // separate literal meaning; conditions outside quotes still fail closed.
  if(parsed.intent==='buy'&&/退款|退貨|退費|退掉|退回|折抵|抵扣|扣點|點數|優惠|打折|折後|折讓|免運|拆封|取貨|收貨|付款|實付|應付|淨額|原價|特價|促銷|回饋|返現|稅前|稅後|去除|減掉|其中|當中|但|卻/.test(quoted.outside))return stop('unsupported-condition')
  if(parsed.selector==='bare-keyword'&&/買|購買|多少|幾次|什麼|何時|哪天|哪一天|幾點|提醒|預約是|掛號是|最後|上次|下次|最近|一共|總共/.test(core))return stop('unsupported-syntax')
  if(parsed.intent==='visit'&&/上次|上一次|最後一次/.test(quoted.outside))return stop('unsupported-visit-order')
  if(rawAssessment.status==='valid'&&rawAssessment.intent!==parsed.intent)return stop('intent-conflict')
  let [a,b]=match.indices.groups.topic;a+=offset;b+=offset
  const subject=q.slice(a,b)
  if(parsed.intent==='buy'){
   // A quote proves a literal name only when it covers the entire subject.
   // Never discard an outside clause to make that name confirmable.
   if(quoted.one){
    if(a!==quoted.one.outerStart||b!==quoted.one.outerEnd)return stop('unsupported-condition')
   }else{
    // Reserve grammatical constructions the fact schema cannot represent:
    // relative event time, nominalized aspect, and explicit state clauses.
    // These are subject boundaries, not bans on individual 過/好/在/未.
    const temporal=/(?:之前|之後|以前|以後|前|後)(?:的|(?:到底|究竟)?(?:一共|總共|共)?$)/u
    const aspect=/(?:完|過|了|著)[\p{L}\p{N}]*的/u
    const state=/(?:已經|尚未|仍未|還沒|還未|還在|仍在|正在)[\p{L}\p{N}]+/u
    if(temporal.test(subject)||aspect.test(subject)||state.test(subject))return stop('unsupported-condition')
   }
  }
  // A noun span must not silently absorb selection, purpose or extra operands.
  // Explicit quoted names can disambiguate these tokens as literal name content.
  if(!quoted.one&&/(?:只|僅|限|供|給|拿來|用作|用於|用在|作為|當作)/.test(subject))return stop('unsupported-condition')
  if(!quoted.one&&/.+(?:連同|連|附加|搭配|附贈|另加|加上).+/.test(subject))return stop('compound-topic')
  // Fee inclusion is an extra predicate, not part of an unquoted purchased name.
  // Check the captured subject, so a supported suffix such as 花費多少 is not a fee.
  if(!quoted.one&&/(?:含|包含|包括|加計|另計|另加|計入|連同).*(?:費|稅|成本)/.test(subject))return stop('unsupported-condition')
  const candidates=[]
  function add(start,end){
   if(quoted.one){
    if(start!==quoted.one.outerStart||end!==quoted.one.outerEnd)return false
    start=quoted.one.start;end=quoted.one.end
   }
   if(start>=end)return false
   const from=v.starts[start],to=v.ends[end-1],topic=question.slice(from,to)
   if(!validTopic(topic))return false
   if(!candidates.some(c=>c.start===from&&c.end===to))candidates.push(Object.freeze({topic,start:from,end:to,quoted:!!quoted.one}))
   return true
  }
  let ambiguous=false
  // Explicit outer notes framing may follow an explicitly quoted name.
  if(parsed.intent==='text'&&q.slice(a,b).endsWith('的記事')){
   if(quoted.one){b-=3}
   else{ambiguous=true;if(!add(a,b-3))return stop('invalid-topic')}
  }
  if(!add(a,b))return stop('invalid-topic')
  if(parsed.intent==='text'&&match[0]===match.groups.topic+'的記事'){
   if(!quoted.one){ambiguous=true;add(a,b+3)}
  }
  if(parsed.intent==='visit'&&!quoted.one){
   ambiguous=true
   const opEnd=offset+match.indices.groups.op[1]
   const options=[[a,opEnd]]
   if(match.groups.next)options.push([offset,b])
   const chosen=rawAssessment.status==='valid'&&options.find(([x,y])=>question.slice(v.starts[x],v.ends[y-1])===rawAssessment.topic)
   add(...(chosen||options[0]))
  }
  if(!quoted.one&&candidates.some(c=>/.[和與及或跟]./u.test(topicKey(c.topic))))return stop('compound-topic')
  if(!quoted.one&&parsed.intent==='buy'&&candidates.some(c=>/買|購買|花了|多少|幾次|上次|下次|預約|掛號/.test(topicKey(c.topic))))return stop('ambiguous-topic-syntax')
  const canonical=candidates[0]
  if(rawAssessment.status==='valid'&&rawAssessment.topic!==canonical.topic)ambiguous=true
  if(ambiguous){
   const r={mode:'confirm',source,reason:rawAssessment.status==='valid'&&rawAssessment.topic!==canonical.topic?'topic-mismatch':'topic-boundary',rawAssessment,candidates:Object.freeze(candidates.slice(0,2))}
   pendingProofs.set(r,parsed);return r
  }
  return {mode:'direct',source,reason:source==='model'?'complete-model-topic':'complete-rules-topic',rawAssessment,spec:specFor(parsed,canonical,source)}
 }
 function confirm(question,raw,topic,limit=0){
  const r=assess(question,raw,limit)
  const fail=reason=>({mode:'blocked',source:r.source,reason,rawAssessment:r.rawAssessment})
  if(r.mode!=='confirm'||typeof topic!=='string')return fail('not-confirmable')
  const candidate=r.candidates.find(c=>c.topic===topic)
  if(!candidate)return fail('invalid-confirmed-topic')
  // assess() just re-validated the whole original question, not only the selected text.
  const base=pendingProofs.get(r)
  if(!base)return fail('unsupported-syntax')
  return {mode:'direct',source:r.source,reason:'user-confirmed-topic',rawAssessment:r.rawAssessment,spec:specFor(base,candidate,'confirmed')}
 }
 return {assess,confirm,inspect:spec=>spec&&issued.has(spec)?spec:null}
})()
function assessQuery(question,raw=null,limit=0){return topicGuard.assess(question,raw,limit)}
function confirmQuery(question,raw,literalTopic,limit=0){return topicGuard.confirm(question,raw,literalTopic,limit)}
function querySpecDetails(spec){return topicGuard.inspect(spec)}
