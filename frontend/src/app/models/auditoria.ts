// Contratos de datos con el API Gateway (/api). Reflejan el documento de la colección Auditorias.

export type Alerta = 'verde' | 'amarillo' | 'rojo';
export type EstadoAuditoria = 'completada' | 'parcial' | 'fallida';
export type ClasificacionDiseno = 'Apropiado' | 'Aceptable' | 'Inadecuado';
export type Prioridad = 'alta' | 'media' | 'baja';
export type Grados = Record<string, number>;

export interface SolicitudAuditoria {
  url: string;
  tematica: string;
}

export interface Recomendacion {
  prioridad: Prioridad;
  origen: 'semantico' | 'diseno';
  mensaje: string;
}

export interface EntidadEvaluada {
  clase: string;
  iri: string;
  schema: string;
  obligatoria: boolean;
  presente: boolean;
  fuentes: string[];
}

export interface TipoDetectado {
  tipo: string;
  fuente: string;
  clases: string[];
}

export interface ResultadoSemantico {
  tematica: string;
  puntaje: number;
  cobertura: number;
  entidades: EntidadEvaluada[];
  presentes: string[];
  faltantes: string[];
  faltantesOpcionales: string[];
  tiposDetectados: TipoDetectado[];
  tiposSinMapear: string[];
  clasificacionOntologica: string[];
  completoSegunOntologia: boolean;
  metadatos: {
    jsonld: number;
    conteoPorFuente: Record<string, number>;
    openGraph: Record<string, string>;
  };
  etiquetasHTML5: Record<string, number>;
  titulo: string;
  descripcion: string;
  idioma: string;
  inconsistencias: string[];
  recomendaciones: Recomendacion[];
}

export interface ReglaActivada {
  distancia: string;
  afinidad: string;
  contraste: string;
  salida: string;
  fuerza: number;
}

export interface ColorEvaluado {
  hex: string;
  usos: number;
  distancia: number;
}

export interface FuenteEvaluada {
  familia: string;
  usos: number;
  valor: number;
}

export interface ParContraste {
  selector: string;
  texto: string;
  fondo: string;
  contraste: number;
}

export interface ResultadoDiseno {
  puntaje: number;
  clasificacion: ClasificacionDiseno;
  membresias: { distancia: Grados; afinidad: Grados; contraste: Grados };
  salida: Grados;
  reglasActivadas: ReglaActivada[];
  entradas: { distancia: number; afinidad: number; contraste: number };
  detalle: {
    detalleColores: ColorEvaluado[];
    detalleFuentes: FuenteEvaluada[];
    coloresPenalizados: { hex: string; parecidoA: string; motivo: string }[];
    fuentesPenalizadas: string[];
  };
  estilos: {
    colores: { hex: string; usos: number }[];
    fuentes: { familia: string; usos: number }[];
    pares: ParContraste[];
    contrasteBase: number;
    contrasteMediana: number;
    contrasteMinimo: number;
    tamanoBasePx: number | null;
  };
  recomendaciones: Recomendacion[];
}

export interface EntradaACL {
  hora: string | null;
  de: string;
  para: string;
  performativa: string;
  conversacion: string;
}

export interface Auditoria {
  id: string;
  url: string;
  tematica: string;
  fecha: string;
  duracionMs: number;
  estado: EstadoAuditoria;
  alerta: Alerta;
  puntuacionGlobal: number;
  semantico: ResultadoSemantico | null;
  diseno: ResultadoDiseno | null;
  recomendaciones: Recomendacion[];
  errores: Record<string, string>;
  reglasVersion: number | null;
  conversacion: string;
  bitacoraACL: EntradaACL[];
}

export interface AuditoriaResumen {
  id: string;
  url: string;
  tematica: string;
  fecha: string;
  duracionMs: number;
  estado: EstadoAuditoria;
  alerta: Alerta;
  puntuacionGlobal: number;
  semantico?: { puntaje: number; faltantes: string[] };
  diseno?: { puntaje: number; clasificacion: ClasificacionDiseno };
}

export interface ErrorApi {
  error: string;
  mensaje: string;
}

export const NOMBRES_TEMATICA: Record<string, string> = {
  Salud: 'Salud',
  EducacionUniversitaria: 'Educación universitaria',
};

export const TEXTO_ALERTA: Record<Alerta, string> = {
  verde: 'Cumple',
  amarillo: 'Cumple parcialmente',
  rojo: 'No cumple',
};
