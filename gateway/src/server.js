import { crearApp } from './app.js';

const puerto = Number(process.env.PUERTO ?? 3000);
const agentesUrl = process.env.AGENTES_URL ?? 'http://localhost:8000';
const timeoutMs = Number(process.env.AUDITORIA_TIMEOUT_MS ?? 60000);

crearApp({ agentesUrl, timeoutMs }).listen(puerto, () => {
  console.log(`API Gateway en el puerto ${puerto} -> agentes en ${agentesUrl}`);
});
