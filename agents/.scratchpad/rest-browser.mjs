import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import http from 'node:http';
import {createRequire} from 'node:module';
const require=createRequire(new URL('../../web/source/frontend/package.json',import.meta.url));
const root='web/source/frontend/dist';
const status=JSON.parse(await fs.readFile('agents/.scratchpad/rest-capture.json','utf8'));
for(const key of ['puppet','puppet_right'])Object.assign(status[key],{mode:'ready',enabled:false,active:false,stop_pending:false,error:null});
for(const value of Object.values(status.presets.arms))Object.assign(value,{mode:'ready',active:false,role:null,error:null});
const posts=[];
const server=http.createServer(async(req,res)=>{
 try{
 if(req.method==='POST'){let text='';for await(const chunk of req)text+=chunk;posts.push({path:req.url,...JSON.parse(text)});res.setHeader('Content-Type','application/json');res.end('{}');return;}
 if(req.url==='/api/status'){res.setHeader('Content-Type','application/json');res.end(JSON.stringify(status));return;}
 if(req.url==='/api/recording/status'){res.setHeader('Content-Type','application/json');res.end('{"active":false}');return;}
 if(req.url.startsWith('/api/')||req.url.startsWith('/ws/')){res.writeHead(404);res.end();return;}
 const path=req.url==='/'?'/index.html':req.url.split('?')[0];res.setHeader('Content-Type',path.endsWith('.js')?'text/javascript':path.endsWith('.css')?'text/css':'text/html');res.end(await fs.readFile(root+path));
 }catch(error){console.error(error);res.writeHead(500);res.end(String(error));}
});await new Promise(resolve=>server.listen(46329,'127.0.0.1',resolve));
const browser=await require('puppeteer-core').launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--enable-unsafe-swiftshader']});
try{
 const page=await browser.newPage();await page.goto('http://127.0.0.1:46329');await page.waitForSelector('.control-launch');
 const click=async(text)=>page.$$eval('button',(nodes,text)=>nodes.find(n=>n.textContent.trim().startsWith(text)).click(),text);

 await click('Robot controls');
 const sections = await page.$$eval('details.preset-section, details.puppet-section', els => els.map(el => ({title:el.querySelector('h3').textContent, open:el.open})));
 assert.deepEqual(sections,[{title:'Up',open:false},{title:'Rest',open:false},{title:'Puppet mode',open:false}]);
 await page.$eval('[aria-label="Rest presets"]',el=>el.open=true);
 assert.equal(await page.$$eval('[aria-label="Rest presets"] button.preset-card',els=>els.length),4);
 for(const arm of Object.values(status.arms))arm.ready=true;
 status.presets.available=Object.keys(status.arms);
 for (const [role,title] of [['follower_left','Left follower'],['follower_right','Right follower'],['leader_left','Left leader'],['leader_right','Right leader']]) {
   await page.$eval('[aria-label="'+title+' rest"]',el=>el.click());
   await page.waitForFunction(()=>document.querySelector('.preset-card.moving'));
   await new Promise(r=>setTimeout(r,150));
   assert(posts.some(p=>p.action==='start'&&p.role===role&&p.preset==='rest'));
   const before=posts.filter(p=>p.action==='start').length;
   await page.$eval('[aria-label="'+title+' up"]',el=>el.click());
   assert.equal(posts.filter(p=>p.action==='start').length,before);
   await click('Stop all robots');
   await new Promise(r=>setTimeout(r,150));
 }
 for (const width of [1440,390]) {
   await page.setViewport({width,height:1000});
   assert(await page.$eval('dialog',el=>el.getBoundingClientRect().width <= innerWidth));
 }
 console.log("PASS: Up/Rest/Puppet collapsed; four Rest routes preserve role and preset; overlapping Up sends no start; desktop/mobile fit; motor requests mocked.");
}finally{await browser.close();server.closeAllConnections();await new Promise(r=>server.close(r));}
