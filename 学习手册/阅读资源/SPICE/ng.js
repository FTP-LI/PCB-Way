// Load the pinned build only on explicit request. Execute each deck in a fresh worker.
(()=>{
const here=document.currentScript.src;
const cached=new URL('../../../资料归档/SPICE实验/实时仿真/本机引擎.js',here);
const remote='https://registry.npmjs.org/@o.z/ngspice-wasm/-/ngspice-wasm-0.0.0.tgz';
let moduleURL;
async function getModule(){
 let data;
 if(location.protocol==='file:'){
   if(!window.spiceBinary)await new Promise((ok,no)=>{
     const s=document.createElement('script');s.src=cached;s.onload=ok;s.onerror=()=>no(Error('本机缺少引擎包'));document.head.append(s);
   });
   data=Uint8Array.from(atob(window.spiceBinary),c=>c.charCodeAt(0));
 }else{
   const cache=await window.caches?.open('pcb-way-ngspice').catch(()=>null);
   const saved=await cache?.match(remote).catch(()=>null);
   if(saved)data=new Uint8Array(await saved.arrayBuffer());
   if(!data){
   const chunk=120000,total=2490677;
   data=new Uint8Array(total);
   let cursor=0;
   async function load(){
     while(cursor<total){
       const start=cursor,end=Math.min(total,start+chunk);
       cursor=end;
       for(let attempt=0;attempt<3;attempt++){
         try{
           const response=await fetch(remote,{credentials:'omit',headers:{Range:'bytes='+start+'-'+(end-1)},signal:AbortSignal.timeout(45000)});
           const slice=new Uint8Array(await response.arrayBuffer());
           if(response.status===200&&slice.length===total){data=slice;cursor=total;return}
           if(response.status!==206||slice.length!==end-start)throw Error('引擎分段不完整');
           data.set(slice,start);break;
         }catch(error){if(attempt===2)throw error}
       }
     }
   }
   await Promise.all(Array.from({length:8},load));
   }

 }
 const hash=async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
 if(await hash(data)!=='fdf6c2e257a4c9104b8df0bea35349fa18c13734b8cbbcf960f1c428d0664ca3')throw Error('引擎包校验失败');
 if(location.protocol==='https:'&&window.caches)try{const cache=await caches.open('pcb-way-ngspice');await cache.put(remote,new Response(data))}catch{}
 const raw=new Uint8Array(await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
 const read=(i,n)=>new TextDecoder().decode(raw.subarray(i,i+n)).split('\0')[0];
 for(let i=0;i<raw.length&&raw[i];){
   const size=parseInt(read(i+124,12),8);
   if(read(i,100)==='package/ngspice.js'){
     const source=raw.subarray(i+512,i+512+size);
     if(await hash(source)!=='b285fc2d5b19135ed9b775ab41a6ceeb9bb75482bc6b3a44956cc6c959406b93')throw Error('模块校验失败');
     return URL.createObjectURL(new Blob([new TextDecoder().decode(source).replaceAll("import.meta.url","self.location.href").replace("export default createNgspiceModule;",""),'\n('+workerMain.toString()+')();'],{type:'text/javascript'}));
   }
   i+=512*(1+Math.ceil(size/512));
 }
 throw Error('引擎包格式错误');
}
function workerMain(){
 self.onmessage=async e=>{
   const logs=[];
   try{
     const m=await createNgspiceModule({print:x=>logs.push(x),printErr:x=>logs.push(x)});
     m.FS.writeFile('/proc/meminfo','MemTotal: 524288 kB\nMemFree: 262144 kB\nMemAvailable: 262144 kB\n');
     m.FS.writeFile('/case.cir',e.data);
     const args=['ngspice','-n','-b','/case.cir'];
     const argv=m.stackAlloc((args.length+1)*4);
     args.forEach((s,j)=>{m.HEAPU32[(argv>>2)+j]=m.stringToUTF8OnStack(s)});
     m.HEAPU32[(argv>>2)+args.length]=0;
     try{m._main(args.length,argv)}catch(err){if(err.status!==0)throw err}
     if(logs.some(l=>/aborted|timestep too small/i.test(l)))throw Error('瞬态求解未完成');
     self.postMessage({wave:m.FS.readFile('/wave.dat',{encoding:'utf8'}),log:logs.slice(0,10)});
   }catch(ex){self.postMessage({error:String(ex)+' '+logs.slice(-20).join(' ')})}
 };
}
window.solveNg=async deck=>{
 if(!moduleURL)moduleURL=getModule().catch(err=>{moduleURL=null;throw err});
 const url=await moduleURL;
 return new Promise((resolve,reject)=>{
   const w=new Worker(url);
   const close=()=>{w.terminate();clearTimeout(timer)};
   const timer=setTimeout(()=>{close();reject(Error('求解超时'))},20000);
   w.onmessage=e=>{close();if(e.data.error)reject(Error(e.data.error));else resolve(e.data)};
   w.onerror=e=>{close();reject(Error(e.message||'浏览器未能启动求解器'))};
   w.postMessage(deck);
 });
};
})();