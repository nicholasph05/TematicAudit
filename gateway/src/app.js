// API Gateway (capa de orquestación): valida lo que llega del frontend, delega la
// auditoría al AgenteGateway (FastAPI, Python) y traduce los errores a respuestas HTTP claras.
import express from 'express';
import morgan from 'morgan';

const ID_MONGO = /^[a-f0-9]{24}$/i;
const NOMBRE_TEMATICA = /^[A-Za-zÁÉÍÓÚáéíóúÑñ]{2,60}$/;

export class ErrorHttp extends Error {
  constructor(estado, codigo, mensaje) {
    super(mensaje);
    this.estado = estado;
    this.codigo = codigo;
  }
}

export function validarSolicitud(cuerpo) {
  const { url, tematica } = cuerpo ?? {};
  if (typeof url !== 'string' || !url.trim()) {
    throw new ErrorHttp(400, 'URL_REQUERIDA', 'El campo "url" es obligatorio.');
  }
  let destino;
  try {
    destino = new URL(url.trim());
  } catch {
    throw new ErrorHttp(400, 'URL_INVALIDA', 'La URL no tiene un formato válido.');
  }
  if (!['http:', 'https:'].includes(destino.protocol)) {
    throw new ErrorHttp(400, 'URL_INVALIDA', 'La URL debe empezar por http:// o https://.');
  }
  if (url.length > 2048) {
    throw new ErrorHttp(400, 'URL_INVALIDA', 'La URL supera los 2048 caracteres.');
  }
  if (typeof tematica !== 'string' || !NOMBRE_TEMATICA.test(tematica)) {
    throw new ErrorHttp(400, 'TEMATICA_INVALIDA', 'El campo "tematica" es obligatorio (p. ej. "Salud").');
  }
  return { url: destino.toString(), tematica };
}

// Respuesta limpia para el frontend: "id" en lugar de "_id" de MongoDB
export function limpiar(doc) {
  if (Array.isArray(doc)) return doc.map(limpiar);
  if (!doc || typeof doc !== 'object') return doc;
  const { _id, ...resto } = doc;
  return _id ? { id: _id, ...resto } : resto;
}

export function crearApp({ agentesUrl, timeoutMs = 60000, registrar = true } = {}) {
  const app = express();
  app.disable('x-powered-by');
  app.use(express.json({ limit: '10kb' }));
  if (registrar) app.use(morgan(':method :url :status :response-time ms'));

  // Llamada al AgenteGateway con tiempo límite y traducción de errores
  async function agentes(ruta, opciones = {}) {
    const control = new AbortController();
    const temporizador = setTimeout(() => control.abort(), opciones.timeoutMs ?? 10000);
    let respuesta;
    try {
      respuesta = await fetch(`${agentesUrl}${ruta}`, {
        ...opciones,
        signal: control.signal,
        headers: { 'Content-Type': 'application/json' },
      });
    } catch (e) {
      if (e.name === 'AbortError') {
        throw new ErrorHttp(504, 'TIEMPO_AGOTADO', 'Los agentes no terminaron el análisis a tiempo.');
      }
      throw new ErrorHttp(503, 'AGENTES_NO_DISPONIBLES', 'No hay conexión con el servicio de agentes.');
    } finally {
      clearTimeout(temporizador);
    }
    const datos = await respuesta.json().catch(() => ({}));
    if (!respuesta.ok) {
      const d = datos.detail;
      if (d && typeof d === 'object' && !Array.isArray(d)) {
        throw new ErrorHttp(respuesta.status, d.error ?? 'ERROR_AGENTES', d.detalle ?? 'Error en los agentes.');
      }
      throw new ErrorHttp(respuesta.status >= 500 ? 502 : respuesta.status, 'ERROR_AGENTES',
        typeof d === 'string' ? d : 'Solicitud rechazada por el servicio de agentes.');
    }
    return datos;
  }

  // Vivo: solo indica que Express responde (lo usa el healthcheck de Docker)
  app.get('/api/vivo', (_req, res) => res.json({ ok: true }));

  app.get('/api/salud', async (_req, res) => {
    try {
      res.json({ gateway: 'ok', agentes: await agentes('/salud') });
    } catch (e) {
      res.status(503).json({ gateway: 'ok', agentes: null, error: e.codigo });
    }
  });

  app.get('/api/tematicas', async (_req, res) => {
    res.json(await agentes('/tematicas'));
  });

  app.post('/api/auditar', async (req, res) => {
    const solicitud = validarSolicitud(req.body);
    const resultado = await agentes('/auditar', {
      method: 'POST',
      body: JSON.stringify(solicitud),
      timeoutMs,
    });
    res.status(201).json(limpiar(resultado));
  });

  app.get('/api/auditorias', async (req, res) => {
    const limite = Math.min(Math.max(parseInt(req.query.limite ?? '20', 10) || 20, 1), 100);
    const params = new URLSearchParams({ limite: String(limite) });
    if (typeof req.query.url === 'string' && req.query.url) params.set('url', req.query.url);
    res.json(limpiar(await agentes(`/auditorias?${params}`)));
  });

  app.get('/api/auditorias/:id', async (req, res) => {
    if (!ID_MONGO.test(req.params.id)) {
      throw new ErrorHttp(400, 'ID_INVALIDO', 'El identificador de la auditoría no es válido.');
    }
    res.json(limpiar(await agentes(`/auditorias/${req.params.id}`)));
  });

  app.use('/api', (_req, _res) => {
    throw new ErrorHttp(404, 'RUTA_NO_ENCONTRADA', 'La ruta solicitada no existe.');
  });

  // Manejador central de errores: siempre JSON con { error, mensaje }
  app.use((err, _req, res, _next) => {
    if (err.type === 'entity.parse.failed') {
      return res.status(400).json({ error: 'JSON_INVALIDO', mensaje: 'El cuerpo no es JSON válido.' });
    }
    const estado = err instanceof ErrorHttp ? err.estado : 500;
    if (estado === 500) console.error(err);
    res.status(estado).json({
      error: err.codigo ?? 'ERROR_INTERNO',
      mensaje: estado === 500 ? 'Error interno del API Gateway.' : err.message,
    });
  });

  return app;
}
