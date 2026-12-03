import { spawn } from 'node:child_process';
import { resolve } from 'node:path';
import { createServer } from 'node:net';
import { setTimeout as delay } from 'node:timers/promises';

/**
 * Verificación de build apta para CI: no depende del repositorio corporativo
 * hermano, ni del Markdown de credenciales, ni de la instantánea local.
 *
 * Requiere que `npm run build` haya generado `dist/`.
 */

const checks = [];

const emptyResponse = () => ({
  status: 0,
  headers: new Headers(),
  text: async () => '',
  json: async () => null,
});

async function fetchSafe(url, timeoutMs = 30000, options = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } catch {
    return emptyResponse();
  } finally {
    clearTimeout(timer);
  }
}
function assert(name, passed, details) {
  checks.push({ name, passed: Boolean(passed), ...(details === undefined ? {} : { details }) });
  if (!passed) throw new Error(name);
}

async function freePort() {
  const server = createServer();
  await new Promise((resolveListen, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', resolveListen);
  });
  const { port } = server.address();
  await new Promise(resolveClose => server.close(resolveClose));
  return port;
}

const port = await freePort();
const base = `http://127.0.0.1:${port}`;
const child = spawn(process.execPath, [resolve('dist/server/entry.mjs')], {
  env: { ...process.env, HOST: '127.0.0.1', PORT: String(port), NODE_ENV: 'production', APP_COMMIT: 'ci' },
  stdio: ['ignore', 'pipe', 'pipe'],
});
let exited = false;
let launchError;
child.on('exit', () => {
  exited = true;
});
child.on('error', error => {
  launchError = error.code;
});
child.stdout.resume();
child.stderr.resume();

try {
  let home;
  for (let attempt = 0; attempt < 120; attempt += 1) {
    if (launchError || exited) throw new Error('BUILD_SERVER_DID_NOT_START');
    try {
      home = await fetchSafe(`${base}/`, 10000);
      if (home.status === 200) break;
    } catch {
      /* El servidor puede tardar en arrancar. */
    }
    await delay(500);
  }
  assert('El SSR standalone responde 200 en /', home?.status === 200);

  const health = await fetchSafe(`${base}/api/health.json`, 30000);
  const payload = await health.json().catch(() => null);
  assert('El endpoint de salud responde 200', health.status === 200);
  assert('El endpoint de salud informa status ok y revisión', payload?.status === 'ok' && payload?.revision === 'ci');
  assert('El endpoint de salud no se indexa', health.headers.get('x-robots-tag') === 'noindex, nofollow');

  for (const path of [
    '/api/catalog/products.json',
    '/api/catalog/cart.json?ids=1',
    '/api/design/categories.json',
    '/output/odoo/catalog-local.json',
    '/ODOO-API-TICKETING-CREDENCIALES.md',
    '/.env.local',
  ]) {
    const response = await fetchSafe(`${base}${path}`, 30000);
    assert(`Producción no expone ${path}`, response.status === 404);
  }

  const catalog = await fetchSafe(`${base}/productos`, 30000);
  assert('El catálogo de producción exige backend real', catalog.status === 503);

  const account = await fetchSafe(`${base}/api/account/request`, 30000, { method: 'POST' });
  assert('La autenticación no crea sesiones falsas', account.status === 501 && !account.headers.has('set-cookie'));

  const html = await home.text();
  const protectedPages = ['/carrito', '/login', '/registro', '/perfil', '/pedido/confirmacion?status=paid'];
  for (const path of protectedPages) {
    const response = await fetchSafe(`${base}${path}`, 30000);
    assert(`La interfaz compilada responde 200: ${path}`, response.status === 200);
  }
  const assets = new Set([
    '/brand/logo.png',
    '/favicon.ico',
    ...[...html.matchAll(/(?:src|href)="(\/_astro\/[^"?]+)/g)].map(match => match[1]),
  ]);
  for (const path of assets) {
    const response = await fetchSafe(`${base}${path}`, 30000);
    assert(`Activo compilado responde 200: ${path}`, response.status === 200);
  }
} finally {
  if (!exited) child.kill('SIGTERM');
  for (let attempt = 0; attempt < 20 && !exited; attempt += 1) await delay(100);
}

assert('El servidor temporal termina tras la verificación', exited);
console.log(JSON.stringify({ passed: true, checks: checks.length }, null, 2));
