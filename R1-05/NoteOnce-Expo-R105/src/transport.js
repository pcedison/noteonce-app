// Native side. One request at a time, with a round trip for every chunk.
// Keep arbitrary JSON bytes outside executable source. Never log the data.
const LIMIT = 16 * 1024 * 1024;
const CHARS = 64 * 1024;
const origin = 'https://noteonce-r110-device.invalid/';
function navigation(req) {
  return req.url===origin || req.url===origin.slice(0,-1) || req.url==='about:blank';
}
// 只有真的太大才說「超過上限」，格式不對是另一種錯，使用者看到的說明才會對。
// 結尾多出來的位元必須是 0，同一份內容才只有一種寫法，讀回比對才有意義。
function sizeOfBase64(s) {
  if(typeof s!=='string')throw Error('format');
  if(s.length>Math.ceil(LIMIT/3)*4)throw Error('limit');
  const pad=s.endsWith('==')?2:s.endsWith('=')?1:0;
  if(s.length%4||/[^A-Za-z0-9+/]/.test(pad?s.slice(0,-pad):s)||pad&&!(pad===2?'AQgw':'AEIMQUYcgkosw048').includes(s[s.length-pad-1]))throw Error('format');
  const size=s.length/4*3-pad;
  if(size>LIMIT)throw Error('limit');
  return size;
}
function transport({io,send,busy}) {
  let work=null,timer,live=true;
  const clear=()=>{clearTimeout(timer);work=null;if(live)busy(false)};
  const wait=()=>{clearTimeout(timer);timer=setTimeout(clear,45000)};
  function reply(id,index,params) {
    if(live)send('window.r105Reply('+JSON.stringify({id,index,...params})+');true;');
  }
  function deliver(id,index) {
    const start=index*CHARS;
    const data=work.b64.slice(start,start+CHARS);
    if(!/^[a-zA-Z0-9+/]*={0,2}$/.test(data))throw Error('chunk');
    const last=start+data.length===work.b64.length;
    const size=work.size;
    if(last)clear();else {work.next++;wait()}
    reply(id,index,{op:'chunk',data,size,last});
  }
  async function handle(x) {
    if(!live||x?.v!==2||!Number.isSafeInteger(x.id)||x.id<1||
      !Number.isInteger(x.index)||x.index<0||x.index>Math.ceil(LIMIT*4/3/CHARS))return;
    const {id,index}=x;
    if(work && (work.id!==id || work.locked))return reply(id,index,{op:'error'});
    try {
      if(!work) {
        if(index!==0 || !['pick','put'].includes(x.op))throw Error('sequence');
        work={id,next:0,op:x.op,parts:[],locked:false,size:0};
        busy(true);
      }
      if(work.next!==index)throw Error('sequence');
      if(x.op==='pick'&&work.op==='pick'&&index===0) {
        work.locked=true;
        const value=await io.pick();
        if(!live)return;
        if(value===null){clear();return reply(id,index,{op:'canceled'})}
        work.b64=value;work.size=sizeOfBase64(value);work.locked=false;
        return deliver(id,index);
      }
      if(x.op==='next'&&work.op==='pick'&&index>0)return deliver(id,index);
      if(x.op!=='put'||work.op!=='put'||typeof x.last!=='boolean'||typeof x.data!=='string'||
        !x.data.length||x.data.length>CHARS||(!x.last && (x.data.length!==CHARS||x.data.includes('=')))||
        !/^[a-zA-Z0-9+/]*={0,2}$/.test(x.data))throw Error('chunk');
      work.size+=sizeOfBase64(x.data);
      if(work.size>LIMIT)throw Error('limit');
      work.parts.push(x.data);
      if(!x.last){work.next++;wait();return reply(id,index,{op:'next'})}
      clearTimeout(timer);
      work.locked=true;
      const result=await io.save(work.parts.join(''));
      clear();
      reply(id,index,{op:result===true?'saved':'canceled'});
    } catch(e) {
      clear();
      reply(id,index,{op:e?.message==='limit'?'limit':'error'});
    }
  }
  return {handle,dispose(){live=false;clear()}};
}
module.exports={LIMIT,CHARS,origin,navigation,transport,sizeOfBase64};
