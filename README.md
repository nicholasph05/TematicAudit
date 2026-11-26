# TematicAudit

Sistema multiagente que audita sitios web según su **temática** (Salud, Educación Universitaria): verifica las **entidades semánticas** que declaran sus metadatos (JSON-LD, Open Graph, RDFa) contra una ontología OWL y evalúa su **diseño visual** (paleta de colores y tipografía) con lógica difusa.

Proyecto final de Web Semántica.

## Arquitectura

| Capa | Componente | Tecnología | Entrega |
|---|---|---|---|
| Presentación | Dashboard web | Angular | 3 |
| Orquestación | API Gateway | Node.js + Express | 3 |
| Inteligencia | AgenteGateway, AgenteSemantico, AgenteDiseno | Python, SPADE, FIPA-ACL | 2 |
| Datos y conocimiento | Base documental, mensajería, ontología | MongoDB, Prosody (XMPP), OWL | 1 |

## Estado

- [x] **Entrega 1** — Cimientos, ontología e infraestructura base
- [ ] **Entrega 2** — Núcleo multiagente e inteligencia artificial
- [ ] **Entrega 3** — API Gateway, dashboard web e integración total

## Requisitos

- Docker Desktop con Docker Compose v2 (`docker compose`)
- Protégé 5.6 (solo para editar o validar la ontología)

## Despliegue

```bash
git clone https://github.com/nicholasph05/TematicAudit.git
cd TematicAudit
cp .env.example .env          # en PowerShell: copy .env.example .env
docker compose up -d
docker compose ps             # ta-mongo debe aparecer como (healthy)
```

> La guía del curso usa `docker-compose up -d` (Compose v1). Con Compose v2 el comando equivalente es `docker compose up -d`.

### Variables de entorno (`.env`)

| Variable | Uso |
|---|---|
| `XMPP_PASSWORD` | Contraseña de las tres cuentas XMPP de los agentes |

### Servicios

| Contenedor | Imagen | Puerto en el host | Descripción |
|---|---|---|---|
| `ta-mongo` | `mongo:7.0` | 27018 → 27017 | Base `tematicaudit` |
| `ta-xmpp` | Debian bookworm + Prosody 0.12 | 5222 | Servidor XMPP, dominio `localhost` |

## Verificación de la Entrega 1

```bash
# Cuentas XMPP de los agentes
docker exec ta-xmpp ls /var/lib/prosody/localhost/accounts
# → coordinador.dat  diseno.dat  semantico.dat

# Reglas temáticas cargadas por el seed
docker exec ta-mongo mongosh tematicaudit --quiet --eval "db.ReglasTematicas.find({}, {tematica:1, _id:0}).toArray()"

# El validador rechaza documentos fuera del modelo
docker exec ta-mongo mongosh tematicaudit --quiet --eval "db.ReglasTematicas.insertOne({tematica:'Prueba'})"
# → MongoServerError: Document failed validation
```

Para volver a ejecutar el seed hay que recrear el volumen: `docker compose down -v && docker compose up -d`.

## Ontología

Archivo: [`ontologia/tematicaudit.owl`](ontologia/tematicaudit.owl) (RDF/XML)
IRI: `https://nicholasph05.github.io/TematicAudit/ontologia`

```
Tematica            individuos: Salud, EducacionUniversitaria
SitioWeb
 ├─ SitioSalud               ≡ SitioWeb ⊓ ∃tieneTematica.{Salud}
 │   └─ SitioSaludCompleto   ≡ SitioSalud ⊓ ∃declaraEntidad.OrganizacionMedica
 │                              ⊓ ∃declaraEntidad.ServicioMedico ⊓ ∃declaraEntidad.PuntoContacto
 └─ SitioEducacion           ≡ SitioWeb ⊓ ∃tieneTematica.{EducacionUniversitaria}
     └─ SitioEducacionCompleto ≡ SitioEducacion ⊓ ∃declaraEntidad.Universidad
                                ⊓ ∃declaraEntidad.ProgramaAcademico ⊓ ∃declaraEntidad.PuntoContacto
Entidad
 ├─ EntidadComun      Organizacion, PuntoContacto, Direccion
 ├─ EntidadSalud      OrganizacionMedica, Medico, ServicioMedico, Especialidad
 └─ EntidadEducacion  Universidad, ProgramaAcademico, Curso, Docente
```

- **Propiedades de objeto:** `tieneTematica` (funcional), `declaraEntidad`, `tieneContacto`, `tieneDireccion`, `ofreceServicio`, `tieneEspecialidad`, `imparte`, `incluyeCurso`, `dictaCurso`.
- **Propiedades de datos:** `url`, `nombre`, `telefono`, `email`, `codigoSNIES`.
- **Anotaciones:** cada entidad terminal tiene `equivalenteSchema` (IRI de schema.org, para cruzarlo con el `@type` del JSON-LD) y `esObligatoria` (`xsd:boolean`).
- **Validación:** HermiT sin inconsistencias. Los individuos de ejemplo `sitioClinicaOK`, `sitioClinicaFallas` y `sitioUniOK` se clasifican como `SitioSaludCompleto`, `SitioSalud` y `SitioEducacionCompleto`.

> OWL trabaja con el supuesto de mundo abierto: que un sitio no declare una entidad no permite inferir que no la tenga. Por eso la ontología define **qué es obligatorio** y el AgenteSemantico detecta **qué falta** (mundo cerrado) en la Entrega 2.

## Modelo de `ReglasTematicas`

La colección se crea con un validador `$jsonSchema` (`validationLevel: strict`) definido en [`mongo/init/init-db.js`](mongo/init/init-db.js).

```jsonc
{
  "tematica": "Salud",
  "ontologiaIRI": "https://nicholasph05.github.io/TematicAudit/ontologia#Salud",
  "descripcion": "…",
  "paleta": {
    "recomendados": [{ "nombre": "Azul clínico", "hex": "#0077B6", "rol": "primario" }],
    "penalizados":  [{ "hex": "#FF0000", "motivo": "…" }]
  },
  "tipografia": {
    "recomendadas": ["Open Sans", "Roboto"],
    "penalizadas":  ["Comic Sans MS", "Papyrus"],
    "tamanoMinimoPx": 16
  },
  "entidadesRequeridas": [
    { "clase": "OrganizacionMedica", "iri": "…#OrganizacionMedica",
      "schema": "https://schema.org/MedicalOrganization", "obligatoria": true }
  ],
  "umbrales": {
    "distanciaColor":  { "cerca": 15, "lejos": 50 },
    "contrasteMinimo": 4.5,
    "puntaje":         { "inadecuadoMax": 45, "apropiadoMin": 75 }
  },
  "version": 1,
  "actualizado": "ISODate"
}
```

| Campo | Uso |
|---|---|
| `paleta`, `tipografia` | Entradas del motor difuso del AgenteDiseno |
| `entidadesRequeridas` | Mismos IRI de la ontología; las obligatorias coinciden con `esObligatoria = true` |
| `umbrales.distanciaColor` | Distancia ΔE (CIE76) entre los colores del sitio y la paleta recomendada |
| `umbrales.contrasteMinimo` | Contraste mínimo de texto según WCAG 2.x nivel AA (4.5:1) |
| `umbrales.puntaje` | Cortes entre *Inadecuado*, *Aceptable* y *Apropiado* |

## Decisiones técnicas

- **Prosody sobre Debian.** La imagen `prosody/prosody` no se actualiza desde 2021 (versión 0.11). Se construye sobre `debian:bookworm-slim` con el paquete mantenido de Prosody 0.12.
- **Usuarios XMPP en el entrypoint.** El script registra las tres cuentas en cada arranque de forma idempotente y ejecuta Prosody sin privilegios de root.
- **XMPP sin TLS.** Solo para desarrollo dentro de la red interna de Docker; en producción se habilitaría TLS con certificados.
- **Puerto 27018.** Evita el conflicto con una instalación local de MongoDB en el puerto 27017. Dentro de la red `ta-net` los servicios usan `mongo:27017`.
- **Red interna `ta-net`.** Declarada desde la Entrega 1 para conectar los 5 servicios de la entrega final.

## Estructura

```
TematicAudit/
├── docker-compose.yml
├── .env.example
├── mongo/init/init-db.js
├── xmpp/            Dockerfile, entrypoint.sh, prosody.cfg.lua
├── ontologia/       tematicaudit.owl
├── agentes/         (Entrega 2)
├── gateway/         (Entrega 3)
└── frontend/        (Entrega 3)
```

## Licencia

MIT