// Fait tourner une fonction Supabase (Deno) sous Node 22, pour les essais : node deno_node.mjs <index.ts> <port>
// Les secrets se donnent dans l'environnement (Deno.env.get lit process.env).
import http from "node:http";
import { pathToFileURL } from "node:url";
const [, , fichier, port] = process.argv;
let servir;
globalThis.Deno = { env: { get: (k) => process.env[k] }, serve: (f) => { servir = f; } };
await import(pathToFileURL(fichier).href);
http.createServer(async (q, r) => {
  const corps = [];
  for await (const b of q) corps.push(b);
  const rep = await servir(new Request(`http://localhost:${port}${q.url}`, { method: q.method, headers: q.headers, body: corps.length ? Buffer.concat(corps) : undefined }));
  r.writeHead(rep.status, Object.fromEntries(rep.headers));
  r.end(Buffer.from(await rep.arrayBuffer()));
}).listen(Number(port), () => console.log("prête"));
