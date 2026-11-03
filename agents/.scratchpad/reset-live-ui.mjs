import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
const require=createRequire(new URL('../../web/source/frontend/package.json',import.meta.url));
const browser=await require('puppeteer-core').launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,args:['--enable-unsafe-swiftshader']});
try {
 const page=await browser.newPage();await page.goto('http://127.0.0.1');
 await page.waitForFunction(()=>window.__observatory.status?.puppet_right?.mode==='ready');
 assert(await page.$eval('header',e=>e.textContent.includes('Clear error')));
 await page.screenshot({path:'agents/.scratchpad/reset-header.png'});
 console.log('PASS: deployed header includes Clear error; live right pair ready. No control requests sent.');
} finally {await browser.close();}
