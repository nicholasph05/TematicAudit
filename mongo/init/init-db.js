// init-db.js — MongoDB lo ejecuta UNA sola vez, cuando se crea el volumen de datos.
// Crea la colección ReglasTematicas (con validación de esquema) y Auditorias.

db = db.getSiblingDB("tematicaudit");

const ONTO = "https://nicholasph05.github.io/TematicAudit/ontologia#";
const SCHEMA = "https://schema.org/";

// ---------- Esquema de validación ($jsonSchema) ----------
const color = {
  bsonType: "object",
  required: ["nombre", "hex", "rol"],
  additionalProperties: false,
  properties: {
    nombre: { bsonType: "string" },
    hex: { bsonType: "string", pattern: "^#[0-9A-Fa-f]{6}$" },
    rol: { enum: ["primario", "secundario", "acento", "fondo"] }
  }
};

const colorPenalizado = {
  bsonType: "object",
  required: ["hex", "motivo"],
  additionalProperties: false,
  properties: {
    hex: { bsonType: "string", pattern: "^#[0-9A-Fa-f]{6}$" },
    motivo: { bsonType: "string" }
  }
};

const entidad = {
  bsonType: "object",
  required: ["clase", "iri", "schema", "obligatoria"],
  additionalProperties: false,
  properties: {
    clase: { bsonType: "string" },
    iri: { bsonType: "string", pattern: "^https://" },
    schema: { bsonType: "string", pattern: "^https://schema.org/" },
    obligatoria: { bsonType: "bool" }
  }
};

db.createCollection("ReglasTematicas", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["tematica", "ontologiaIRI", "descripcion", "paleta", "tipografia",
                 "entidadesRequeridas", "umbrales", "version", "actualizado"],
      additionalProperties: false,
      properties: {
        _id: { bsonType: "objectId" },
        tematica: { bsonType: "string" },
        ontologiaIRI: { bsonType: "string", pattern: "^https://" },
        descripcion: { bsonType: "string" },
        paleta: {
          bsonType: "object",
          required: ["recomendados", "penalizados"],
          additionalProperties: false,
          properties: {
            recomendados: { bsonType: "array", minItems: 3, items: color },
            penalizados: { bsonType: "array", items: colorPenalizado }
          }
        },
        tipografia: {
          bsonType: "object",
          required: ["recomendadas", "penalizadas", "tamanoMinimoPx"],
          additionalProperties: false,
          properties: {
            recomendadas: { bsonType: "array", minItems: 1, items: { bsonType: "string" } },
            penalizadas: { bsonType: "array", items: { bsonType: "string" } },
            tamanoMinimoPx: { bsonType: "number", minimum: 10 }
          }
        },
        entidadesRequeridas: { bsonType: "array", minItems: 1, items: entidad },
        umbrales: {
          bsonType: "object",
          required: ["distanciaColor", "contrasteMinimo", "puntaje"],
          additionalProperties: false,
          properties: {
            distanciaColor: {
              bsonType: "object",
              required: ["cerca", "lejos"],
              additionalProperties: false,
              properties: {
                cerca: { bsonType: "number", minimum: 0 },
                lejos: { bsonType: "number", minimum: 0 }
              }
            },
            contrasteMinimo: { bsonType: "number", minimum: 1, maximum: 21 },
            puntaje: {
              bsonType: "object",
              required: ["inadecuadoMax", "apropiadoMin"],
              additionalProperties: false,
              properties: {
                inadecuadoMax: { bsonType: "number", minimum: 0, maximum: 100 },
                apropiadoMin: { bsonType: "number", minimum: 0, maximum: 100 }
              }
            }
          }
        },
        version: { bsonType: "number", minimum: 1 },
        actualizado: { bsonType: "date" }
      }
    }
  },
  validationLevel: "strict",
  validationAction: "error"
});

db.ReglasTematicas.createIndex({ tematica: 1 }, { unique: true });

// ---------- Datos iniciales (seed) ----------
const penalizadasComunes = ["Comic Sans MS", "Papyrus", "Impact", "Brush Script MT", "Chiller", "Jokerman"];

db.ReglasTematicas.insertMany([
  {
    tematica: "Salud",
    ontologiaIRI: ONTO + "Salud",
    descripcion: "Sitios de clínicas, hospitales y servicios médicos: transmiten confianza, calma y legibilidad.",
    paleta: {
      recomendados: [
        { nombre: "Azul clínico", hex: "#0077B6", rol: "primario" },
        { nombre: "Verde azulado", hex: "#00A896", rol: "secundario" },
        { nombre: "Celeste suave", hex: "#90E0EF", rol: "acento" },
        { nombre: "Blanco", hex: "#FFFFFF", rol: "fondo" }
      ],
      penalizados: [
        { hex: "#FF0000", motivo: "Rojo puro: asociado a alarma y emergencia." },
        { hex: "#FF00FF", motivo: "Magenta saturado: resta sobriedad." }
      ]
    },
    tipografia: {
      recomendadas: ["Open Sans", "Roboto", "Lato", "Source Sans 3", "Nunito Sans", "Arial", "Helvetica"],
      penalizadas: penalizadasComunes,
      tamanoMinimoPx: 16
    },
    entidadesRequeridas: [
      { clase: "OrganizacionMedica", iri: ONTO + "OrganizacionMedica", schema: SCHEMA + "MedicalOrganization", obligatoria: true },
      { clase: "ServicioMedico", iri: ONTO + "ServicioMedico", schema: SCHEMA + "MedicalProcedure", obligatoria: true },
      { clase: "PuntoContacto", iri: ONTO + "PuntoContacto", schema: SCHEMA + "ContactPoint", obligatoria: true },
      { clase: "Medico", iri: ONTO + "Medico", schema: SCHEMA + "Physician", obligatoria: false },
      { clase: "Especialidad", iri: ONTO + "Especialidad", schema: SCHEMA + "MedicalSpecialty", obligatoria: false },
      { clase: "Direccion", iri: ONTO + "Direccion", schema: SCHEMA + "PostalAddress", obligatoria: false }
    ],
    umbrales: {
      distanciaColor: { cerca: 15, lejos: 50 },
      contrasteMinimo: 4.5,
      puntaje: { inadecuadoMax: 45, apropiadoMin: 75 }
    },
    version: 1,
    actualizado: new Date()
  },
  {
    tematica: "EducacionUniversitaria",
    ontologiaIRI: ONTO + "EducacionUniversitaria",
    descripcion: "Sitios de universidades y programas académicos: transmiten tradición, seriedad y claridad.",
    paleta: {
      recomendados: [
        { nombre: "Azul marino", hex: "#1D3557", rol: "primario" },
        { nombre: "Vino institucional", hex: "#7B2D26", rol: "secundario" },
        { nombre: "Dorado", hex: "#E9C46A", rol: "acento" },
        { nombre: "Gris claro", hex: "#F8F9FA", rol: "fondo" }
      ],
      penalizados: [
        { hex: "#39FF14", motivo: "Verde neón: poco institucional." },
        { hex: "#FF00FF", motivo: "Magenta saturado: resta seriedad." }
      ]
    },
    tipografia: {
      recomendadas: ["Merriweather", "Georgia", "Source Serif 4", "Roboto", "Open Sans", "Montserrat", "Arial"],
      penalizadas: penalizadasComunes,
      tamanoMinimoPx: 16
    },
    entidadesRequeridas: [
      { clase: "Universidad", iri: ONTO + "Universidad", schema: SCHEMA + "CollegeOrUniversity", obligatoria: true },
      { clase: "ProgramaAcademico", iri: ONTO + "ProgramaAcademico", schema: SCHEMA + "EducationalOccupationalProgram", obligatoria: true },
      { clase: "PuntoContacto", iri: ONTO + "PuntoContacto", schema: SCHEMA + "ContactPoint", obligatoria: true },
      { clase: "Curso", iri: ONTO + "Curso", schema: SCHEMA + "Course", obligatoria: false },
      { clase: "Docente", iri: ONTO + "Docente", schema: SCHEMA + "Person", obligatoria: false },
      { clase: "Direccion", iri: ONTO + "Direccion", schema: SCHEMA + "PostalAddress", obligatoria: false }
    ],
    umbrales: {
      distanciaColor: { cerca: 20, lejos: 60 },
      contrasteMinimo: 4.5,
      puntaje: { inadecuadoMax: 40, apropiadoMin: 70 }
    },
    version: 1,
    actualizado: new Date()
  }
]);

// ---------- Colección de resultados ----------
db.createCollection("Auditorias");
db.Auditorias.createIndex({ fecha: -1 });
db.Auditorias.createIndex({ url: 1, fecha: -1 });

print("init-db.js: ReglasTematicas = " + db.ReglasTematicas.countDocuments() + " documentos");