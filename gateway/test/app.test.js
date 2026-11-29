// Pruebas del API Gateway contra un servicio de agentes simulado.
import assert from 'node:assert/strict';
import http from 'node:http';
import { after, before, describe, test } from 'node:test';

import { crearApp, validarSolicitud } from '../src/app.js';

const AUDITORIA = { _id: 'a'.repeat(24), url: 'http://sitio.test/', tematica: 'Salud', alerta: 'verde' };
let agentes, gateway, base;

function escuchar(servidor) {
  return new Promise((ok) => servidor.listen(0, () => ok(servidor.address().port)));
}

before(async () => {
  // Simula el AgenteGateway (FastAPI)
  agentes = http.createServer((req, res) => {
    let cuerpo = '';
    req.on('data', (c) => (cuerpo += c));
    req.on('end', () => {
      const responder = (estado, datos) => {
        res.writeHead(estado, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify(datos));
      };
      if (req.url === '/auditar') {
        const { url } = JSON.parse(cuerpo);
        if (url.includes('caida')) {
          return responder(502, { detail: { error: 'URL_INACCESIBLE', detalle: 'No se pudo conectar' } });
        }
        if (url.includes('lenta')) return setTimeout(() => responder(200, AUDITORIA), 500);
        return responder(200, AUDITORIA);
      }
      if (req.url.startsWith('/auditorias?')) return responder(200, [AUDITORIA]);
      if (req.url === `/auditorias/${'b'.repeat(24)}`) {
        return responder(404, { detail: { error: 'NO_ENCONTRADA', detalle: 'No existe' } });
      }
      if (req.url === '/tematicas') return responder(200, ['EducacionUniversitaria', 'Salud']);
      return responder(404, { detail: 'Not Found' });
    });
  });
  const puertoAgentes = await escuchar(agentes);
  gateway = crearApp({ agentesUrl: `http://localhost:${puertoAgentes}`, timeoutMs: 200, registrar: false })
    .listen(0);
  await new Promise((ok) => gateway.once('listening', ok));
  base = `http://localhost:${gateway.address().port}/api`;
});

after(() => {
  gateway.close();
  agentes.close();
});

const auditar = (cuerpo) => fetch(`${base}/auditar`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: typeof cuerpo === 'string' ? cuerpo : JSON.stringify(cuerpo),
});

describe('validación', () => {
  test('acepta una solicitud correcta', () => {
    assert.deepEqual(validarSolicitud({ url: 'https://a.test', tematica: 'Salud' }),
      { url: 'https://a.test/', tematica: 'Salud' });
  });
  test('rechaza URL sin http(s)', () => {
    assert.throws(() => validarSolicitud({ url: 'ftp://a.test', tematica: 'Salud' }), { codigo: 'URL_INVALIDA' });
  });
  test('rechaza temática vacía', () => {
    assert.throws(() => validarSolicitud({ url: 'https://a.test' }), { codigo: 'TEMATICA_INVALIDA' });
  });
});

describe('POST /api/auditar', () => {
  test('201 con el JSON limpio (id en lugar de _id)', async () => {
    const r = await auditar({ url: 'http://sitio.test', tematica: 'Salud' });
    assert.equal(r.status, 201);
    const d = await r.json();
    assert.equal(d.id, 'a'.repeat(24));
    assert.equal(d._id, undefined);
  });
  test('400 si la URL es inválida', async () => {
    const r = await auditar({ url: 'no-es-url', tematica: 'Salud' });
    assert.equal(r.status, 400);
    assert.equal((await r.json()).error, 'URL_INVALIDA');
  });
  test('400 si el cuerpo no es JSON', async () => {
    const r = await auditar('{malo');
    assert.equal(r.status, 400);
  });
  test('502 si la URL está caída', async () => {
    const r = await auditar({ url: 'http://caida.test', tematica: 'Salud' });
    assert.equal(r.status, 502);
    assert.equal((await r.json()).error, 'URL_INACCESIBLE');
  });
  test('504 si los agentes tardan demasiado', async () => {
    const r = await auditar({ url: 'http://lenta.test', tematica: 'Salud' });
    assert.equal(r.status, 504);
    assert.equal((await r.json()).error, 'TIEMPO_AGOTADO');
  });
});

describe('historial', () => {
  test('GET /api/auditorias', async () => {
    const d = await (await fetch(`${base}/auditorias?limite=5`)).json();
    assert.equal(d[0].id, 'a'.repeat(24));
  });
  test('400 con un id inválido', async () => {
    assert.equal((await fetch(`${base}/auditorias/123`)).status, 400);
  });
  test('404 si la auditoría no existe', async () => {
    const r = await fetch(`${base}/auditorias/${'b'.repeat(24)}`);
    assert.equal(r.status, 404);
    assert.equal((await r.json()).error, 'NO_ENCONTRADA');
  });
});

test('503 si el servicio de agentes no responde', async () => {
  const sinAgentes = crearApp({ agentesUrl: 'http://localhost:1', registrar: false }).listen(0);
  await new Promise((ok) => sinAgentes.once('listening', ok));
  const r = await fetch(`http://localhost:${sinAgentes.address().port}/api/tematicas`);
  sinAgentes.close();
  assert.equal(r.status, 503);
});
