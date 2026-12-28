/** Disposable Chrome and SQLite: tests never create real advertising statistics. */
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const out=path.join(root,'docs/qa/billboard');
await fs.mkdir(out,{recursive:true});
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const server=spawn(path.join(root,'.venv/bin/python'),['tests/billboard/serve_ui.py'],{cwd:root,env:{...process.env,PYTHONDONTWRITEBYTECODE:'1'},stdio:['ignore','pipe','pipe']});
let serverErrors=''; server.stderr.on('data',data=>{serverErrors+=data;});
const port=await new Promise((resolve,reject)=>{
 const timeout=setTimeout(()=>reject(new Error('Server timeout: '+serverErrors)),15000);
 server.once('error',reject);
 server.stdout.once('data',data=>{clearTimeout(timeout);resolve(parseInt(data.toString().trim(),10));});
});
const origin=`http://127.0.0.1:${port}`;
const profile=await fs.mkdtemp(path.join(os.tmpdir(),'kuantum-billboard-chrome-'));
const binary=process.env.CHROME_BIN || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const chrome=spawn(binary,['--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-extensions','--disable-component-update','--disable-sync','--no-proxy-server','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'],{stdio:'ignore'});
let socket;
try {
 let active;
 for(let i=0;i<100;i++) {try{active=(await fs.readFile(path.join(profile,'DevToolsActivePort'),'utf8')).trim().split('\n');break;}catch{await pause(100);}}
 assert(active,'Isolated Chrome did not start');
 socket=new WebSocket(`ws://127.0.0.1:${active[0]}${active[1]}`);
 await new Promise((resolve,reject)=>{socket.addEventListener('open',resolve,{once:true});socket.addEventListener('error',reject,{once:true});});
 let counter=0;const pending=new Map();const exceptions=[];
 socket.addEventListener('message',event=>{const message=JSON.parse(event.data);if(message.method==='Runtime.exceptionThrown')exceptions.push(message.params.exceptionDetails.text);if(!message.id)return;const entry=pending.get(message.id);if(!entry)return;pending.delete(message.id);clearTimeout(entry.timer);message.error?entry.reject(new Error(JSON.stringify(message.error))):entry.resolve(message.result);});
 const call=(method,params={},sessionId)=>new Promise((resolve,reject)=>{const id=++counter;const timer=setTimeout(()=>{pending.delete(id);reject(new Error(`Timeout ${method}`));},15000);pending.set(id,{resolve,reject,timer});socket.send(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})}));});
 const {browserContextId}=await call('Target.createBrowserContext');
 const {targetId}=await call('Target.createTarget',{url:'about:blank',browserContextId});
 const {sessionId}=await call('Target.attachToTarget',{targetId,flatten:true});
 const cdp=(method,params={})=>call(method,params,sessionId);
 await cdp('Page.enable');await cdp('Runtime.enable');await cdp('Network.enable');
 const evaluate=async expression=>{const result=await cdp('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(result.exceptionDetails)throw new Error(result.exceptionDetails.text);return result.result.value;};
 const until=async expression=>{for(let i=0;i<100;i++){if(await evaluate(expression))return;await pause(100);}throw new Error('Condition failed: '+expression+'; '+await evaluate('document.body.innerText.slice(0,500)'));};
 const viewport=async(width,height=900)=>cdp('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<760});
 const navigate=async route=>{await cdp('Page.navigate',{url:origin+route});await until('document.readyState === "complete"');await pause(100);};
 const screenshot=async name=>{const png=await cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.writeFile(path.join(out,name),Buffer.from(png.data,'base64'));};
 await viewport(1440);await navigate('/admin/login');
 assert(await evaluate('!!document.querySelector("input[autocomplete=username]")'));
 await screenshot('login-1440.png');
 await evaluate(`(()=>{document.querySelector('[name=username]').value='qa-admin';document.querySelector('[name=password]').value='local-browser-qa-password';document.querySelector('form').requestSubmit();return true;})()`);
 await until('location.pathname.startsWith("/admin/") && !!document.querySelector(".metrics")');
 const results=[];
 for(const width of [1440,390,320]){
  await viewport(width,width===1440?900:844);
  for(const [route,name] of [['/admin/','overview'],['/admin/reklam/qr','ads'],['/admin/reklam/1','detail'],['/admin/reklam/yeni','create'],['/admin/reklam/kampanyalar','campaigns']]){
   await navigate(route);
   assert(await evaluate('document.documentElement.scrollWidth <= innerWidth'),`Horizontal overflow: ${route} at ${width}`);
   assert(await evaluate('!!document.querySelector("h1") && !document.body.innerText.includes("Internal Server Error")'));
   if(name==='detail') {
    await until('document.querySelector("#conversion-form button[type=submit]")?.disabled === false');
    assert(await evaluate('document.querySelector("#conversion-form [name=messages]").value === "0"'));
   }
   if(width!==320)await screenshot(`${name}-${width}.png`);
   results.push({route,width,overflow:false});
  }
 }
 // Save an actual edit through the UI and verify it persists in the detail screen.
 await viewport(1440);await navigate('/admin/reklam/11/duzenle');
 await evaluate(`(()=>{document.querySelector('[name=location]').value='QA geçici konum';document.querySelector('[name=message]').value='Merhaba, sömestr bilgisi istiyorum.';document.querySelector('.editor').requestSubmit();return true;})()`);
 await until('location.pathname === "/admin/reklam/11" && document.body.innerText.includes("QA geçici konum")');
 assert(await evaluate('document.querySelector("#short-link").value.endsWith("/q/BB11")'));
 // Verify preview is a real decoded image in the browser.
 await until('document.querySelector(".qr-preview").complete && document.querySelector(".qr-preview").naturalWidth > 0');
 // Archive via real CSRF protected form; destination is preserved by the backend tests.
 await evaluate('document.querySelector("form[action$=arsiv]").requestSubmit()');
 await until('document.body.innerText.includes("Arşivden çıkar")');
 // Unknown code is a real error page, while no private management data is leaked.
 await navigate('/q/UNKNOWN');
 assert(await evaluate('document.body.innerText.includes("İşlem tamamlanamadı")'));
 assert.deepEqual(exceptions,[]);
 const evidence={checkedAt:new Date().toISOString(),passed:true,results,flows:['Login with CSRF','All navigation and 5 pages at 320/390/1440 px','Persistent edit with permanent BB11 link','SVG preview loads','Archive through form','Unknown code error'],javascriptErrors:exceptions,scope:'Disposable local SQLite only; no production data or fake interactions created.'};
 await fs.writeFile(path.join(out,'browser-evidence.json'),JSON.stringify(evidence,null,2)+'\n');
 console.log(JSON.stringify(evidence,null,2));
} finally {
 if(socket)socket.close();chrome.kill('SIGTERM');server.kill('SIGTERM');await pause(250);await fs.rm(profile,{recursive:true,force:true}).catch(()=>{});
}
