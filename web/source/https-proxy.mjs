/** Local TLS entry point. Proxies to the existing sole hardware owner over loopback. */
import fs from 'node:fs';
import https from 'node:https';
import { createRequire } from 'node:module';
const require = createRequire(new URL('./frontend/package.json', import.meta.url));
const httpProxy = require('http-proxy');
const root = new URL('../../', import.meta.url);
const port = Number(process.env.TROSSEN_HTTPS_PORT || 443);
const target = `http://127.0.0.1:${process.env.TROSSEN_WEB_PORT || 80}`;
const proxy = httpProxy.createProxyServer({ target, ws: true, xfwd: true });
const server = https.createServer({
  cert: fs.readFileSync(new URL('agents/.scratchpad/tls/server.crt', root)),
  key: fs.readFileSync(new URL('agents/.scratchpad/tls/server.key', root)),
}, (request, response) => proxy.web(request, response));
server.on('upgrade', (request, socket, head) => proxy.ws(request, socket, head));
proxy.on('error', (error, request, response) => {
  console.error('HTTPS proxy failed:', error);
  if (typeof response.writeHead === 'function') {
    response.writeHead(502, { 'Content-Type': 'text/plain' });
    response.end('Dashboard backend unavailable');
  } else response.destroy(error);
});
server.listen(port, '0.0.0.0', () => console.log(`Local HTTPS listening on port ${port}; backend ${target}`));
for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, () => { proxy.close(); server.close(); });
