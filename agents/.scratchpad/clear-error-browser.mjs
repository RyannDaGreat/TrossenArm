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


 Object.assign(status.puppet_right,{can_reconnect:true,error:'Motor 3: Velocity limit exceeded',active:null});
 await page.waitForFunction(()=>[...document.querySelectorAll('button')].some(b=>b.textContent==='Clear error'&&!b.disabled));
 page.once('dialog',async d=>{assert(d.message().includes('Motor 3: Velocity limit exceeded'));await d.dismiss();});
 await click('Clear error');assert.equal(posts.length,0);
 page.once('dialog',async d=>{await d.accept();});await click('Clear error');
 await page.waitForFunction(()=>true);await new Promise(r=>setTimeout(r,200));
 assert.equal(posts.length,1);assert.equal(posts[0].action,'clear_error');assert.equal(posts[0].side,'right');
 Object.assign(status.puppet_right,{can_reconnect:false,error:null,active:false});
 await page.waitForFunction(()=>[...document.querySelectorAll('button')].find(b=>b.textContent==='Clear error').disabled);
 for(const width of [1440,390]){await page.setViewport({width,height:1000});assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));}
 console.log('PASS: header button, exact fault confirmation, cancel sends nothing, right-only reset, disabled after recovery, mobile/desktop fit; mock HTTP only');
}finally{await browser.close();server.closeAllConnections();await new Promise(r=>server.close(r));}
