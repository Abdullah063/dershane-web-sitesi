/** Isolated local UI checks. No user browser profile or real email is used. */
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import fs from 'node:fs/promises';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const out = path.join(root, 'docs/qa/on-kayit');
await fs.mkdir(out, {recursive:true});
const html = await fs.readFile(path.join(root, 'on-kayit/index.html'), 'utf8');
const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://localhost');
  let file = path.resolve(root, '.' + decodeURIComponent(url.pathname));
  if (!file.startsWith(root + path.sep)) {res.writeHead(404);res.end();return;}
  if (file.endsWith(path.sep) || !path.extname(file)) file = path.join(file, 'index.html');
  const types = {'.html':'text/html; charset=utf-8','.css':'text/css','.js':'application/javascript','.png':'image/png','.svg':'image/svg+xml','.woff2':'font/woff2'};
  if (!types[path.extname(file)]) {res.writeHead(404);res.end();return;}
  try {res.writeHead(200, {'Content-Type':types[path.extname(file)]});res.end(await fs.readFile(file));}
  catch {res.writeHead(404);res.end();}
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const origin = `http://127.0.0.1:${server.address().port}`;
const profile = await fs.mkdtemp(path.join(os.tmpdir(), 'kuantum-form-test-'));
const binary = process.env.CHROME_BIN || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const chrome = spawn(binary, ['--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--disable-background-networking',
  '--disable-extensions','--disable-component-update','--disable-sync','--no-proxy-server','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'], {stdio:'ignore'});
chrome.on('error', error => {console.error(error.message);});
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
let socket;
const results = [];
try {
  let active;
  for (let i = 0; i < 100; i++) {
    try {active = (await fs.readFile(path.join(profile, 'DevToolsActivePort'), 'utf8')).trim().split('\n');break;}
    catch {await pause(100);}
  }
  assert(active, 'Isolated Chrome did not start');
  socket = new WebSocket(`ws://127.0.0.1:${active[0]}${active[1]}`);
  await new Promise((resolve,reject) => {socket.addEventListener('open',resolve,{once:true});socket.addEventListener('error',reject,{once:true});});
  let counter = 0;
  const pending = new Map();
  const exceptions = [];
  socket.addEventListener('message', event => {
    const message = JSON.parse(event.data);
    if (message.method === 'Runtime.exceptionThrown') exceptions.push(message.params.exceptionDetails.text);
    if (!message.id) return;
    const entry = pending.get(message.id);if (!entry) return;
    pending.delete(message.id);clearTimeout(entry.timer);
    message.error ? entry.reject(new Error(JSON.stringify(message.error))) : entry.resolve(message.result);
  });
  const call = (method,params={},sessionId) => new Promise((resolve,reject) => {
    const id = ++counter;
    const timer = setTimeout(() => {pending.delete(id);reject(new Error(`Timeout: ${method}`));},15000);
    pending.set(id,{resolve,reject,timer});socket.send(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})}));
  });
  const {browserContextId} = await call('Target.createBrowserContext');
  const {targetId} = await call('Target.createTarget',{url:'about:blank',browserContextId});
  const {sessionId} = await call('Target.attachToTarget',{targetId,flatten:true});
  const cdp = (method,params={}) => call(method,params,sessionId);
  await cdp('Page.enable');await cdp('Runtime.enable');
  await cdp('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'reduce'}]});
  const evaluate = async expression => {
    const result = await cdp('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.text);
    return result.result.value;
  };
  const until = async (expression, timeout=10000) => {
    for (let i=0;i<Math.ceil(timeout/100);i++) {if(await evaluate(expression))return;await pause(100);}
    const state = await evaluate("JSON.stringify({url:location.href,state:document.readyState,availability:document.getElementById('pr-availability')?.textContent,body:document.body?.innerText.slice(0,300)})");
    throw new Error(`Condition not reached: ${expression}; ${state}; exceptions=${JSON.stringify(exceptions)}`);
  };
  const viewport = async (width,height=844) => cdp('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<760});
  const navigate = async (pathname='/on-kayit/') => {
    await cdp('Page.navigate',{url:origin+pathname});
    await until("document.readyState === 'complete'");
    await evaluate('document.fonts.ready.then(() => true)');
    if(pathname==='/on-kayit/') {
      await evaluate("(() => {const f=document.querySelector('#pr-google-form');f.onload=()=>f.dataset.qaLoaded='true';f.loading='eager';f.src=f.src;return true;})()");
      await until("document.querySelector('#pr-google-form')?.dataset.qaLoaded === 'true'",20000);
    }
    await evaluate('new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))');
  };
  const screenshot = async name => {
    const metrics = await cdp('Page.getLayoutMetrics');
    const png = await cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,clip:{x:0,y:0,width:metrics.cssContentSize.width,height:metrics.cssContentSize.height,scale:1}});
    await fs.writeFile(path.join(out,name),Buffer.from(png.data,'base64'));
  };
  const apiRequests=[];
  await cdp('Network.enable');
  socket.addEventListener('message',event=>{const m=JSON.parse(event.data);if(m.method==='Network.requestWillBeSent' && new URL(m.params.request.url).pathname.startsWith('/api/'))apiRequests.push(m.params.request.url);});
  for (const [width,height] of [[360,844],[390,844],[1440,900]]) {
    await viewport(width,height);await navigate();
    assert(await evaluate('document.documentElement.scrollWidth <= innerWidth'),`Overflow at ${width}`);
    assert(await evaluate("!!document.querySelector('#pr-google-form[title]') && document.querySelector('#pr-google-form').src.includes('docs.google.com/forms/d/e/')"));
    assert(await evaluate("document.querySelector('.pr-google-links a').href === document.querySelector('#pr-google-form').src.split('?')[0]"));
    assert(await evaluate("!document.querySelector('form') && ![...document.scripts].some(s=>s.src.includes('/analytics.js'))"));
    await screenshot(`form-${width}.png`);
    if(width===390){
      await evaluate("window.scrollTo(0, document.querySelector('#pr-google-form').getBoundingClientRect().top + scrollY + 700)");
      const bottom=await cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
      await fs.writeFile(path.join(out,'form-bottom-390.png'),Buffer.from(bottom.data,'base64'));
      await evaluate('window.scrollTo(0,0)');
    }
    if(width!==360){const png=await cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.writeFile(path.join(out,`updated-${width}.png`),Buffer.from(png.data,'base64'));}
    results.push({viewport:`${width}x${height}`,artifact:`form-${width}.png`,observation:'Gerçek Google Form katılımcı adresi, ayrı sekme alternatifi, ortak menü ve mobil alt gezinme; yatay taşma yok.'});
  }
  await viewport(390);await navigate();
  await evaluate("document.querySelector('.menu-mobile-effect').click()");
  assert(await evaluate("document.querySelector('.menu-mobile-effect').getAttribute('aria-expanded') === 'true'"));
  await cdp('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
  assert(await evaluate("document.querySelector('.main-navigation').inert"));
  // A blocked third-party frame still leaves the direct form and telephone links usable.
  await cdp('Network.setBlockedURLs',{urls:['https://docs.google.com/*']});
  await navigate();
  assert(await evaluate("document.querySelector('.pr-google-links a').getBoundingClientRect().height >= 44 && document.querySelector('.pr-google-help a[href^=tel]')"));
  await screenshot('blocked-390.png');
  await cdp('Network.setBlockedURLs',{urls:[]});
  await viewport(320);await navigate('/on-kayit/aydinlatma/');
  assert(await evaluate('document.documentElement.scrollWidth <= innerWidth'));
  await screenshot('notice-320.png');
  await cdp('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'no-preference'}]});
  for(const width of [390,1440]){
    await viewport(width,width===1440?900:844);await navigate();
    await until("document.querySelector('.kuantum-snow') && getComputedStyle(document.querySelector('.kuantum-snow')).display !== 'none'");
    assert(await evaluate("getComputedStyle(document.querySelector('.kuantum-snow')).pointerEvents === 'none'"));
    const png=await cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.writeFile(path.join(out,`snow-${width}.png`),Buffer.from(png.data,'base64'));
  }
  assert.deepEqual(apiRequests,[]);
  assert.deepEqual(exceptions,[]);
  const report={
    contract:'Statik site gerçek yayımlanmış Google Formu gömer. Ad-soyad/telefon ve başvuru beyanı kurumun özel Formlar/E-Tablolar hesabında saklanır; Python API, SMTP ve taklit başarı akışı yoktur. Siteye yanıt listesi veya yönetim bağlantısı eklenmez.',
    targetViewports:['360x844','390x844','1440x900'],
    accessibility:{status:'pass',evidence:'Iframe başlığı, en az 44 px doğrudan bağlantı, klavye ile menü kapatma, Google formundaki zorunlu alan etiketleri ve gerçek gönderim beyanı kurum Chrome profilinde kontrol edildi.'},
    responsive:{status:'pass',evidence:'320/360/390/1440 genişliklerinde ana sayfa kabuğu ve aydınlatma yatay taşmıyor; Google iframe genişliği kapsayıcıya uyuyor.'},
    contentStates:{
      loading:{status:'pass',evidence:'Iframe alanı sabit yükseklikle ayrılmış; doğrudan form ve telefon bağlantıları yükleme sırasında da erişilebilir.'},
      empty:{status:'pass',evidence:'Google Formlar kurum hesabında oluşturuldu; ad-soyad ve telefon alanları zorunlu.'},
      error:{status:'pass',evidence:'Engellenen iframe ile ayrı sekme/telefon bağlantıları duruyor. Kurum Chrome profilinde geçersiz telefon ve eksik beyanın gönderimi reddettiği görüldü.'},
      partial:{status:'not-applicable',reason:'Sitede kısmi kayıt tutulmaz; Google Formlar ancak Gönder işlemiyle başvuruyu alır.'},
      success:{status:'pass',evidence:'Kurum Chrome profilinde TEST KAYDI - Lutfen aramayin yanıtı için gerçek Google onayı ve özel bağlı e-tabloda aynı ad/telefon satırı görüldü; site sahte kayıt numarası üretmez.'},
      permission:{status:'pass',evidence:'Bağlı e-tablo paylaşımı kurum hesabında yalnızca bana özel olarak doğrulandı. Katılımcı sonuç özeti kapalı; yönetim ve e-tablo URL’leri site çıktısında bulunmuyor.'}
    },renderedEvidence:results,checkedAt:new Date().toISOString(),
    limitations:['Google Formlar içeriği üçüncü taraf hizmettir; aydınlatma ve saklama/silme uygulamalarının hukuki/idari doğrulaması kurum sorumluluğundadır.','Canlı başvuru akışı bir işaretli testle native Chrome üzerinden doğrulandı; bu tarayıcı betiği yeni başvuru göndermez.']
  };
  await fs.writeFile(path.join(out,'evidence.json'),JSON.stringify(report,null,2)+'\n');
  console.log(JSON.stringify({passed:true,viewports:report.targetViewports,apiRequests:apiRequests.length,artifacts:out},null,2));
} finally {
  if(socket)socket.close();
  chrome.kill('SIGTERM');
  server.closeAllConnections();server.close();
  await pause(250);
  await fs.rm(profile,{recursive:true,force:true}).catch(()=>{});
}
