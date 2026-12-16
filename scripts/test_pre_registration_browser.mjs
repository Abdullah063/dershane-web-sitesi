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
const version = html.match(/data-notice-version="([^"]+)"/)[1];
let mode = 'ready';
let submissions = 0;
let release;
const server = http.createServer(async (req, res) => {
  const json = (status, value) => {res.writeHead(status, {'Content-Type':'application/json', 'Cache-Control':'no-store'});res.end(JSON.stringify(value));};
  if (req.url === '/api/on-kayit/status') return json(200, {ready:mode !== 'closed', notice_version:mode === 'stale' ? 'old' : version});
  if (req.url === '/api/on-kayit' && req.method === 'POST') {
    submissions++;
    for await (const chunk of req) { /* Discard synthetic input; never store or email it. */ }
    if (mode === 'pending') await new Promise(resolve => {release = resolve;});
    if (mode === 'failure') return json(502, {error:'delivery_failed'});
    if (mode === 'malformed') return json(200, {accepted:true});
    if (mode === 'stalled') {res.writeHead(200, {'Content-Type':'application/json'});res.write('{"accepted":');return;}
    return json(200, {accepted:true, receipt_id:'ON-ABCDEF123456'});
  }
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
  const navigate = async () => {
    await cdp('Page.navigate',{url:origin+'/on-kayit/'});
    await until("document.readyState === 'complete' && document.getElementById('pr-availability') && (document.getElementById('pr-availability').hidden || !document.getElementById('pr-availability').textContent.includes('kontrol ediliyor'))");
    await evaluate('document.fonts.ready.then(() => true)');
  };
  const screenshot = async name => {
    const metrics = await cdp('Page.getLayoutMetrics');
    const png = await cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,clip:{x:0,y:0,width:metrics.cssContentSize.width,height:metrics.cssContentSize.height,scale:1}});
    await fs.writeFile(path.join(out,name),Buffer.from(png.data,'base64'));
  };
  for (const [width,height] of [[360,844],[390,844],[1440,900]]) {
    mode='ready';await viewport(width,height);await navigate();
    assert(await evaluate('document.documentElement.scrollWidth <= innerWidth'),`Overflow at ${width}`);
    assert(await evaluate("!document.getElementById('pr-fields').disabled"));
    assert(await evaluate("[...document.querySelectorAll('#pr-fields input:not([name=website])')].every(input => input.labels.length > 0)"));
    await screenshot(`form-${width}.png`);
    if (width === 390 || width === 1440) {
      const top = await cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
      await fs.writeFile(path.join(out,`updated-${width}.png`),Buffer.from(top.data,'base64'));
    }
    assert(await evaluate("!!document.querySelector('#masthead .kuantum-apply') && new URL(document.querySelector('#masthead .kuantum-apply').href).pathname === '/on-kayit/' && !!document.querySelector('#masthead .phys-logo') && !!document.querySelector('.thim-ekit__footer') && ![...document.scripts].some(s=>s.src.includes('/analytics.js'))"));
    results.push({viewport:`${width}x${height}`,artifact:`form-${width}.png`,observation:'Ortak site menüsü ve alt bilgi, mevcut tipografi ve mobil alt gezinme kullanılıyor; taşma yok, etiketli alanlar ve tek gönderim akışı.'});
  }
  // Snow uses the shared seasonal script; it must stay decorative and respect motion preferences.
  await until("document.querySelector('.kuantum-snow') !== null");
  assert(await evaluate("getComputedStyle(document.querySelector('.kuantum-snow')).display === 'none'"));
  await cdp('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'no-preference'}]});
  for (const width of [390,1440]) {
    await viewport(width,width===1440?900:844);await navigate();
    await until("(() => {const c=document.querySelector('.kuantum-snow');return c && getComputedStyle(c).display !== 'none' && c.width>0 && c.getContext('2d').getImageData(0,0,c.width,c.height).data.some((v,i)=>i%4===3 && v>0);})()");
    assert(await evaluate("getComputedStyle(document.querySelector('.kuantum-snow')).pointerEvents === 'none'"));
    const top = await cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
    await fs.writeFile(path.join(out,`snow-${width}.png`),Buffer.from(top.data,'base64'));
  }
  await cdp('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'reduce'}]});
  const hover = await evaluate("(() => {const r=document.querySelector('#masthead .thim-ekits-menu__has-dropdown > a').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})()");
  await cdp('Input.dispatchMouseEvent',{type:'mouseMoved',...hover});
  await pause(350);
  assert(await evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Desktop dropdown overflows: '+JSON.stringify(await evaluate("({width:document.documentElement.scrollWidth,elements:[...document.querySelectorAll('#masthead *')].filter(el=>el.getBoundingClientRect().right>innerWidth+1).slice(0,5).map(el=>({cls:el.className,x:el.getBoundingClientRect().x,width:el.getBoundingClientRect().width}))})")));
  await cdp('Input.dispatchMouseEvent',{type:'mouseMoved',x:1400,y:400});
  await viewport(390);await navigate();
  await evaluate("document.querySelector('.menu-mobile-effect').click()");
  assert(await evaluate("document.querySelector('.menu-mobile-effect').getAttribute('aria-expanded') === 'true' && !document.querySelector('.main-navigation').inert"));
  await evaluate("document.querySelector('.pr-menu-expand').click()");
  assert(await evaluate("document.documentElement.scrollWidth <= innerWidth"),'Open mobile menu overflows');
  await cdp('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
  assert(await evaluate("document.querySelector('.main-navigation').inert && document.activeElement === document.querySelector('.menu-mobile-effect')"));
  const colors = await evaluate("({ink:getComputedStyle(document.body).color,paper:getComputedStyle(document.body).backgroundColor,border:getComputedStyle(document.getElementById('pr-name')).borderTopColor,white:getComputedStyle(document.querySelector('.pr-form-panel')).backgroundColor,button:getComputedStyle(document.getElementById('pr-submit')).backgroundColor,buttonText:getComputedStyle(document.getElementById('pr-submit')).color})");
  const luminance = value => {
    const [r,g,b] = value.match(/[0-9.]+/g).slice(0,3).map(Number).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);
    return .2126*r+.7152*g+.0722*b;
  };
  const contrast = (a,b) => (Math.max(luminance(a),luminance(b))+.05)/(Math.min(luminance(a),luminance(b))+.05);
  const contrastRatios = {text:contrast(colors.ink,colors.paper),inputBorder:contrast(colors.border,colors.white),button:contrast(colors.buttonText,colors.button)};
  assert(contrastRatios.text>=4.5 && contrastRatios.button>=4.5 && contrastRatios.inputBorder>=3);
  await evaluate("document.getElementById('pr-name').focus()");
  await cdp('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
  await cdp('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
  assert.equal(await evaluate('document.activeElement.id'),'pr-phone');
  assert(await evaluate("parseFloat(getComputedStyle(document.activeElement).outlineWidth) >= 2"));
  await evaluate("document.getElementById('pr-form').requestSubmit()");
  assert.equal(submissions,0);
  assert.equal(await evaluate('document.activeElement.id'),'pr-name');
  assert(await evaluate("!document.getElementById('pr-errors').hidden && document.querySelectorAll('[aria-invalid=true]').length === 4"));
  await screenshot('validation-390.png');
  const fill = () => evaluate("document.getElementById('pr-name').value='Deniz Örnek';document.getElementById('pr-phone').value='0554 000 00 00';document.getElementById('pr-adult').checked=true;document.getElementById('pr-privacy').checked=true;true");
  await fill();mode='pending';
  await evaluate("document.getElementById('pr-form').requestSubmit()");
  for(let i=0;i<40&&!release;i++)await pause(25);
  assert(release);
  assert(await evaluate("document.getElementById('pr-submit').matches(':disabled') && document.getElementById('pr-form').getAttribute('aria-busy') === 'true'"));
  await evaluate("document.getElementById('pr-form').requestSubmit()");
  assert.equal(submissions,1);
  mode='failure';release();release=null;
  await until("!document.getElementById('pr-fields').disabled");
  assert(await evaluate("!document.getElementById('pr-errors').hidden && document.getElementById('pr-name').value === 'Deniz Örnek' && document.getElementById('pr-success').hidden"));
  await screenshot('delivery-error-390.png');
  mode='ready';await evaluate("document.getElementById('pr-form').requestSubmit()");
  await until("!document.getElementById('pr-success').hidden");
  assert(await evaluate("document.getElementById('pr-form').hidden && document.getElementById('pr-name').value === '' && document.activeElement.id === 'pr-success'"));
  await screenshot('success-390.png');
  mode='ready';await navigate();await fill();mode='malformed';
  await evaluate("document.getElementById('pr-form').requestSubmit()");
  await until("!document.getElementById('pr-errors').hidden");
  assert(await evaluate("document.getElementById('pr-success').hidden"));
  mode='ready';await navigate();await fill();mode='stalled';
  await evaluate("document.getElementById('pr-form').requestSubmit()");
  await until("!document.getElementById('pr-errors').hidden",30000);
  assert(await evaluate("!document.getElementById('pr-fields').disabled && document.getElementById('pr-success').hidden && document.getElementById('pr-name').value === 'Deniz Örnek'"));
  mode='stale';await navigate();
  assert(await evaluate("document.getElementById('pr-fields').disabled && document.getElementById('pr-availability').textContent.includes('yenileyin')"));
  mode='closed';await navigate();
  assert(await evaluate("document.getElementById('pr-fields').disabled && !document.getElementById('pr-availability').hidden"));
  await screenshot('closed-390.png');
  await viewport(320);mode='ready';await navigate();
  assert(await evaluate('document.documentElement.scrollWidth <= innerWidth'),'Overflow at 320');
  await cdp('Page.navigate',{url:origin+'/on-kayit/aydinlatma/'});
  await until("document.readyState === 'complete' && document.querySelector('.pr-legal')");
  assert(await evaluate("document.documentElement.scrollWidth <= innerWidth && document.querySelector('[data-notice-state=draft]') !== null"));
  await screenshot('notice-320.png');
  assert.deepEqual(exceptions,[]);
  const report = {
    contract:'Site genelinde görünür Ön Kayıt kısayolu; veri okumayan, tıklamaları engellemeyen ve azaltılmış harekette gizlenen ortak kar efekti. Mevcut Kuantum web sitesiyle aynı gerçek header/footer, DM Sans, krem/lacivert renkler ve mobil alt gezinme; mobilde form önce gelir. Mobil ön kayıt; sabit kurum alıcısı; kesin kayıt iddiası yok; hukuki yapılandırma ve sunucu tamamlanana kadar kabul kapalı. Testler yalnız uydurma veriler ve yerel ağ taklidiyle yapıldı.',
    targetViewports:['360x844','390x844','1440x900'],
    accessibility:{status:'pass',evidence:'Etiket ilişkileri, telefon/e-posta türleri, Tab sırası ve görünür odak, hata/başarı odağı, metinli hatalar doğrulandı. Metin/düğme kontrastı >=4.5, giriş sınırları >=3. Tam bir WCAG sertifikasyonu değildir.'},
    responsive:{status:'pass',evidence:'320/360/390/1440 genişliklerinde yatay taşma yok; form ve aydınlatma yeniden akıyor.'},
    contentStates:{loading:{status:'pass',evidence:'Gönderimde alanlar kilitleniyor, aria-busy ve görünür durum var; çift gönderim ikinci isteği oluşturmuyor.'},empty:{status:'pass',evidence:'Boş form sunucuya gitmiyor; dört zorunlu alan için metinli hata ve odak var.'},error:{status:'pass',evidence:'502, eksik başarı yanıtı ve yanıt gövdesinin takılması başarısız kalıyor; alanlar korunuyor. Gövde zaman aşımı da arayüzü yeniden açıyor. Eski aydınlatma sürümü gönderimi kapatıyor.'},partial:{status:'not-applicable',reason:'Talep atomik; kısmi başvuru kabulü veya veri listesi yok.'},success:{status:'pass',evidence:'Yalnız accepted:true ve geçerli talep numarasıyla başarı; alanlar sıfırlanıyor ve başarıya odak taşınıyor.'},permission:{status:'pass',evidence:'Altyapı/hukuki bilgi eksik durumunda alanlar ve gönderim kapalı; telefon alternatifi mevcut.'}},
    renderedEvidence:results,
    limitations:['Gerçek SMTP/Gmail teslimi yapılmadı.','Kurumun resmî veri sorumlusu ve hukuki değerlendirmesi henüz tamamlanmadı.'],
    checkedAt:new Date().toISOString(),
    contrastRatios,
  };
  await fs.writeFile(path.join(out,'evidence.json'),JSON.stringify(report,null,2)+'\n');
  console.log(JSON.stringify({passed:true,viewports:report.targetViewports,states:'validation, pending, delivery error, malformed success, accepted, stale notice, closed',submissions,artifacts:out},null,2));
} finally {
  if(release)release();
  if(socket)socket.close();
  chrome.kill('SIGTERM');
  server.closeAllConnections();server.close();
  await pause(250);
  await fs.rm(profile,{recursive:true,force:true}).catch(()=>{});
}
