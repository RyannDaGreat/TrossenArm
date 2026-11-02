import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import http from 'node:http';
import {createRequire} from 'node:module';
const require=createRequire(new URL('../../web/source/frontend/package.json',import.meta.url));
const root='web/source/frontend/dist';
const status=await(await fetch('http://127.0.0.1/api/status')).json();
for(const key of ['puppet','puppet_right'])Object.assign(status[key],{mode:'ready',enabled:false,active:false,stop_pending:false,error:null});
for(const value of Object.values(status.presets.arms))Object.assign(value,{mode:'ready',active:false,role:null,error:null});
const posts=[];
const server=http.createServer(async(req,res)=>{
 try{
 if(req.method==='POST'){let text='';for await(const chunk of req)text+=chunk;const body=JSON.parse(text);posts.push({path:req.url,...body});if(req.url==='/api/puppet'){const pair=body.side==='right'?status.puppet_right:status.puppet;if(body.action==='arm')Object.assign(pair,{enabled:true,active:true});if(body.action==='stop')Object.assign(pair,{enabled:false,active:false});if(body.action==='unlimited')pair.unlimited=true;}res.setHeader('Content-Type','application/json');res.end('{}');return;}
 if(req.url==='/api/status'){res.setHeader('Content-Type','application/json');res.end(JSON.stringify(status));return;}
 if(req.url==='/api/recording/status'){res.setHeader('Content-Type','application/json');res.end('{"active":false}');return;}
 if(req.url.startsWith('/api/')||req.url.startsWith('/ws/')){res.writeHead(404);res.end();return;}
 const path=req.url==='/'?'/index.html':req.url.split('?')[0];res.setHeader('Content-Type',path.endsWith('.js')?'text/javascript':path.endsWith('.css')?'text/css':'text/html');res.end(await fs.readFile(root+path));
 }catch(error){console.error(error);res.writeHead(500);res.end(String(error));}
});await new Promise(resolve=>server.listen(46837,'127.0.0.1',resolve));
const browser=await require('puppeteer-core').launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--enable-unsafe-swiftshader']});
try{
 const page=await browser.newPage();await page.goto('http://127.0.0.1:46837');await page.waitForSelector('.control-launch');
 const click=async(text)=>page.$$eval('button',(nodes,text)=>nodes.find(n=>n.textContent.trim().startsWith(text)).click(),text);
 await click('Robot controls');await page.click('[aria-label="Puppet mode"] summary');
 await page.click('[aria-label="Enable left puppet mode"]');
 await page.waitForFunction(()=>document.querySelector('[aria-label="Enable left puppet mode"]').getAttribute('aria-checked')==='true');
 await new Promise(r=>setTimeout(r,700));
 assert.deepEqual(posts.map(p=>p.action),['arm']);
 await page.evaluate(()=>{window.dispatchEvent(new Event('blur'));window.dispatchEvent(new Event('pagehide'));});
 await new Promise(r=>setTimeout(r,150));assert.deepEqual(posts.map(p=>p.action),['arm']);
 await page.goto('about:blank');await page.close();
 await new Promise(r=>setTimeout(r,150));assert.deepEqual(posts.map(p=>p.action),['arm']);
 const fresh=await browser.newPage();await fresh.goto('http://127.0.0.1:46837');await fresh.waitForSelector('.controls-active');
 await fresh.$$eval('button',nodes=>nodes.find(n=>n.textContent.trim()==='Stop all robots').click());
 await new Promise(r=>setTimeout(r,150));assert(posts.some(p=>p.action==='stop'&&p.side==='left'));
 assert.notEqual(posts[0].client,posts.at(-1).client);
 console.log('PASS: puppet start sends no heartbeat; blur/pagehide/navigation/closure send no stop; new tab displays active and sends explicit Stop with new client.');
}finally{await browser.close();server.closeAllConnections();await new Promise(r=>server.close(r));}
