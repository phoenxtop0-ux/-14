import { output } from './build.mjs';
import http from 'node:http';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const base = fileURLToPath(output);
const types = {'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8',
               '.js':'text/javascript; charset=utf-8','.jpg':'image/jpeg'};
const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://localhost');
  console.log(req.method, url.pathname);
  if (url.pathname.startsWith('/api/')) {
    const upstream = http.request({hostname:'127.0.0.1', port:8000, path:url.pathname+url.search,
      method:req.method, headers:req.headers}, response => {
        res.writeHead(response.statusCode, response.headers);
        response.pipe(res);
    });
    upstream.on('error', () => {
      res.writeHead(502, {'Content-Type':'application/json; charset=utf-8'});
      res.end(JSON.stringify({detail:'Сервер API недоступен'}));
    });
    req.pipe(upstream);
    return;
  }
  if (!['GET','HEAD'].includes(req.method)) {res.writeHead(405, {Allow:'GET, HEAD'});res.end();return;}
  try {
    const name = decodeURIComponent(url.pathname);
    const file = path.resolve(base, '.' + (name === '/' ? '/index.html' : name));
    if (!file.startsWith(base)) throw Error('outside');
    const data = await readFile(file);
    res.writeHead(200, {'Content-Type':types[path.extname(file)] || 'application/octet-stream'});
    res.end(req.method === 'HEAD' ? undefined : data);
  } catch {
    res.writeHead(404); res.end();
  }
});
server.listen(5173, '127.0.0.1', () => console.log('Каталог: http://127.0.0.1:5173'));
