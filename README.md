# TematicAudit

Sistema multiagente que audita sitios web según su **temática** (Salud, Educación Universitaria). Verifica las **entidades semánticas** que declaran los metadatos de la página (JSON-LD, Open Graph, RDFa y microdatos) contra una ontología OWL, y evalúa su **diseño visual** (colores, tipografía y contraste) con lógica difusa. El resultado se muestra en un dashboard con semáforo, gráficas y recomendaciones de mantenimiento.

Proyecto final de Web Semántica.

![Dashboard](docs/img/dashboard.png)

## Arquitectura

```
 Navegador ──► frontend (Angular + nginx) :8080
                 │  /api
                 ▼
               gateway (Node.js + Express) :3000      valida y traduce errores HTTP
                 │  HTTP
                 ▼
               agentes (Python) :8000
               ├─ AgenteGateway  coordinador@localhost  ── FastAPI interna
               ├─ AgenteSemantico semantico@localhost   ── BeautifulSoup + RDFLib/OWL RL
               └─ AgenteDiseno    diseno@localhost      ── scikit-fuzzy
                 │ FIPA-ACL sobre XMPP        │ PyMongo
                 ▼                            ▼
               xmpp (Prosody) :5222         mongo :27018
                                            ReglasTematicas · Auditorias
```

| Capa | Componente | Tecnología | Entrega |
|---|---|---|---|
| Presentación | Dashboard web | Angular 22, nginx | 3 |
| Orquestación | API Gateway | Node.js 22, Express 5 | 3 |
| Inteligencia | AgenteGateway, AgenteSemantico, AgenteDiseno | Python, SPADE, FIPA-ACL, scikit-fuzzy, RDFLib | 2 |
| Datos y conocimiento | Base documental, mensajería, ontología | MongoDB, Prosody (XMPP), OWL | 1 |

## Estado

- [x] **Entrega 1:** cimientos, ontología e infraestructura base
- [x] **Entrega 2:** núcleo multiagente e inteligencia artificial
- [x] **Entrega 3:** API Gateway, dashboard web e integración total

## Requisitos

- Docker Desktop con Docker Compose v2 (`docker compose`)
- Protégé 5.6 (solo para editar o validar la ontología)

## Despliegue

```bash
git clone https://github.com/nicholasph05/TematicAudit.git
cd TematicAudit
cp .env.example .env          # en PowerShell: copy .env.example .env
docker compose up -d --build
docker compose ps             # los 5 contenedores en estado Up / healthy
```

Abrir **http://localhost:8080**.

> La guía del curso usa `docker-compose` (Compose v1). Con Compose v2 el comando equivalente es `docker compose`.

### Variables de entorno (`.env`)

| Variable | Uso |
|---|---|
| `XMPP_PASSWORD` | Contraseña de las tres cuentas XMPP de los agentes |

### Servicios

| Contenedor | Imagen | Puerto en el host | Descripción |
|---|---|---|---|
| `ta-frontend` | nginx + build de Angular | 8080 → 80 | Dashboard; redirige `/api` al gateway |
| `ta-gateway` | `node:22-alpine` | 3000 | API Gateway en Express |
| `ta-agentes` | `python:3.13-slim` | 8000 | 3 agentes SPADE + API interna + páginas demo |
| `ta-xmpp` | Debian bookworm + Prosody 0.12 | 5222 | Servidor XMPP, dominio `localhost` |
| `ta-mongo` | `mongo:7.0` | 27018 → 27017 | Base `tematicaudit` |

Todos comparten la red interna `ta-net`.

## Uso

1. En el dashboard, escribir una URL y elegir la temática.
2. Mientras los agentes trabajan en paralelo se muestra un indicador de carga.
3. El resultado incluye:
   - el semáforo de cumplimiento y el puntaje global;
   - las entidades presentes y faltantes, con la clasificación ontológica;
   - los grados de pertenencia difusos, los colores, las tipografías y el contraste;
   - las recomendaciones de mantenimiento y el diagrama de los mensajes FIPA-ACL.
4. **Historial** lista las auditorías guardadas en MongoDB; al abrir una se muestra sin volver a escanear el sitio.

**Páginas de prueba** (servidas por el contenedor de agentes; también tienen un acceso directo en el formulario):

| URL | Temática | Resultado esperado |
|---|---|---|
| `http://localhost:8000/demo/clinica-ok.html` | Salud | Verde: entidades completas (JSON-LD) y diseño *Apropiado* |
| `http://localhost:8000/demo/clinica-fallas.html` | Salud | Rojo: faltan entidades; colores, fuentes y contraste inadecuados |
| `http://localhost:8000/demo/universidad-ok.html` | EducacionUniversitaria | Verde: metadatos en RDFa |

## API

**API Gateway (Express), puerto 3000.** Es la que consume el frontend.

| Método | Ruta | Respuesta |
|---|---|---|
| `POST` | `/api/auditar` `{ "url", "tematica" }` | `201` auditoría completa · `400` datos inválidos · `502` URL caída · `503` agentes caídos · `504` tiempo agotado |
| `GET` | `/api/auditorias?limite=20` | Historial (resumen) |
| `GET` | `/api/auditorias/:id` | Auditoría completa · `404` si no existe |
| `GET` | `/api/tematicas` | Temáticas registradas en `ReglasTematicas` |
| `GET` | `/api/salud` | Estado del gateway, de los agentes y de MongoDB |

Los errores siempre tienen la forma `{ "error": "CODIGO", "mensaje": "texto legible" }`.

**Endpoint interno del AgenteGateway (FastAPI), puerto 8000.** Se puede probar con Postman, cURL o desde `http://localhost:8000/docs`:

```bash
curl -X POST http://localhost:8000/auditar -H "Content-Type: application/json" \
     -d '{"url":"http://localhost:8000/demo/clinica-fallas.html","tematica":"Salud"}'
```

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/auditar -ContentType "application/json" `
  -Body '{"url":"http://localhost:8000/demo/clinica-fallas.html","tematica":"Salud"}'
```

## Cómo funciona

### Agentes y protocolo FIPA-Request

```
AgenteGateway ──request──► AgenteSemantico      (en paralelo)
AgenteGateway ──request──► AgenteDiseno
AgenteGateway ◄──agree─── ambos                  aceptan de inmediato
AgenteGateway ◄──inform── ambos                  resultado (o failure si la URL no responde)
```

- El AgenteGateway lee las reglas de la temática en MongoDB una sola vez y las envía en el `request`, así los dos agentes trabajan con la misma versión.
- Cada mensaje lleva `performative`, `ontology=tematicaudit`, `language=json` y un `thread` (id de conversación).
- Si un agente no responde en `TIMEOUT_AGENTES` (45 s), la auditoría queda como `parcial` con el otro resultado. Si ninguno responde, el gateway devuelve `504`.
- Cada mensaje se registra en el log (`[ACL ENVIA]` / `[ACL RECIBE]`) y en el campo `bitacoraACL` de la auditoría.

### Motor semántico (AgenteSemantico)

1. **Extracción** con BeautifulSoup: los `@type` de JSON-LD (incluidos `@graph` y objetos anidados como `contactPoint`), RDFa (`typeof`), microdatos (`itemtype`), Open Graph (`og:*`) y las etiquetas HTML5.
2. **Validación ontológica** con RDFLib: cada entidad de `ReglasTematicas` se busca en el `.owl` y se compara con sus anotaciones `equivalenteSchema` y `esObligatoria` (la ontología manda). Los subtipos de schema.org cuentan como su tipo base; por ejemplo, `MedicalClinic` cuenta como `MedicalOrganization`.
3. **Clasificación** con razonamiento OWL 2 RL (`owlrl`): el sitio se agrega como individuo y el razonador lo clasifica, por ejemplo como `SitioSaludCompleto`.
4. **Faltantes** (mundo cerrado): son las obligatorias que no aparecen en la página.
5. **Puntaje (0-100)** = 70 % entidades obligatorias + 10 % opcionales + 10 % Open Graph + 10 % estructura HTML5.

### Motor difuso (AgenteDiseno)

Es un sistema Mamdani en scikit-fuzzy.

| Entrada | Cálculo | Conjuntos |
|---|---|---|
| Distancia de color (0-100) | ΔE CIE76 promedio, ponderado por uso, entre los colores con matiz del sitio y la paleta recomendada. Un color penalizado cuenta como lejano | cercana · media · lejana (cortes `umbrales.distanciaColor`) |
| Afinidad tipográfica (0-1) | Recomendada 1, genérica o de sistema 0.6, otra 0.4, penalizada 0 | baja · media · alta |
| Contraste (1-21) | Razón WCAG entre texto y fondo (el menor entre la del `body` y la mediana de los pares) | bajo · medio · alto (corte `umbrales.contrasteMinimo`) |

- **Salida:** puntaje de 0 a 100, con los conjuntos inadecuado, aceptable y apropiado, que se clasifica con `umbrales.puntaje`.
- **Base de reglas completa (27 combinaciones):** cada término aporta 0 (malo), 1 (regular) o 2 (bueno). Una suma de 5 o más da *apropiado*; de 3 o 4, *aceptable*; de 2 o menos, *inadecuado*.

Los estilos salen de los `<style>`, de los atributos `style`, de las hojas enlazadas (hasta 6) y de los enlaces a Google Fonts. Las variables CSS (`var(--x)`) se resuelven antes de analizar.

### Consolidación y semáforo

| Alerta | Condición |
|---|---|
| Verde | Ninguna entidad obligatoria falta y el diseño es *Apropiado* |
| Rojo | Cobertura de obligatorias < 50 %, diseño *Inadecuado* o ningún agente respondió |
| Amarillo | Cualquier otro caso |

La puntuación global es el promedio de los puntajes semántico y difuso. Las recomendaciones se ordenan por prioridad (alta, media, baja).

## Verificación

### Entrega 1

```bash
docker exec ta-xmpp ls /var/lib/prosody/localhost/accounts      # 3 cuentas
docker exec ta-mongo mongosh tematicaudit --quiet --eval "db.ReglasTematicas.countDocuments()"   # 2
docker exec ta-mongo mongosh tematicaudit --quiet --eval "db.ReglasTematicas.insertOne({tematica:'Prueba'})"
# → MongoServerError: Document failed validation
```

Para volver a ejecutar el seed hay que recrear el volumen: `docker compose down -v && docker compose up -d`.

### Entrega 2

```bash
docker compose logs agentes | grep "conectado"      # los 3 agentes conectados a xmpp:5222
# Auditoría por el endpoint interno (ver sección API) y luego:
docker compose logs agentes | grep "ACL"            # request → agree → inform
docker exec ta-mongo mongosh tematicaudit --quiet --eval "db.Auditorias.countDocuments()"
```

### Entrega 3

1. `docker compose up -d --build` levanta los 5 contenedores.
2. En http://localhost:8080, auditar `clinica-ok` (verde) y `clinica-fallas` (rojo).
3. Auditar una URL caída, por ejemplo `http://localhost:9/`, y comprobar que aparece el error `URL_INACCESIBLE` (502).
4. En **Historial**, abrir una auditoría anterior.

### Pruebas automatizadas

```bash
cd agentes && pip install -r requirements-dev.txt && pytest     # 21 pruebas: motores, consolidación
cd gateway && npm install && npm test                            # 12 pruebas: validación y errores HTTP
```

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

- **JID `@localhost` dentro de Docker.** El dominio de las cuentas es lógico (`coordinador@localhost`), pero la conexión de red va al host `xmpp` (`XMPP_HOST`). Es lo mismo que pasa con un correo: el dominio de la dirección no tiene que ser el nombre del servidor que lo entrega. Dentro de un contenedor, `localhost` apuntaría al propio contenedor.
- **Autenticación SCRAM sin TLS.** Prosody corre sin certificados dentro de la red interna. Los agentes usan SCRAM-SHA-1, un mecanismo de desafío-respuesta en el que la contraseña no viaja en claro. En producción se habilitaría TLS.
- **Prosody sobre Debian.** La imagen `prosody/prosody` no se actualiza desde 2021 (versión 0.11). Se usa el paquete mantenido de Debian (0.12), y un *entrypoint* registra las 3 cuentas en cada arranque.
- **Cada agente descarga la página.** Son independientes: si la descarga de uno falla, el otro puede responder igual y la auditoría queda `parcial`.
- **Tiempos límite escalonados:** agentes 45 s < Express 60 s < nginx 90 s. Así cada capa responde con su propio error antes de que la de afuera corte.
- **Gráficas en SVG propio.** El medidor, las barras de pertenencia y el diagrama de secuencia se dibujan con SVG en componentes de Angular, sin librerías de gráficas.
- **Puerto 27018** para MongoDB, para evitar el choque con una instalación local en el 27017.

## Estructura

```
TematicAudit/
├── docker-compose.yml          5 servicios en la red ta-net
├── .env.example
├── ontologia/tematicaudit.owl
├── mongo/init/init-db.js       seed + validador $jsonSchema
├── xmpp/                       Prosody: Dockerfile, entrypoint, configuración
├── agentes/                    Python
│   ├── tematicaudit/
│   │   ├── agentes/            coordinador.py (AgenteGateway), semantico.py, diseno.py, base.py
│   │   ├── extractor_semantico.py, motor_semantico.py, ontologia.py
│   │   ├── estilos.py, colores.py, motor_difuso.py
│   │   ├── consolidar.py, repositorio.py, descarga.py, api.py, main.py
│   │   └── demo/               páginas de prueba
│   └── tests/
├── gateway/                    Node.js + Express (src/app.js, test/)
└── frontend/                   Angular
    └── src/app/
        ├── models/             interfaces TypeScript
        ├── services/           AuditoriaService (HTTP)
        ├── components/         resultado, medidor, gráfica difusa, bitácora, estado, carga
        └── pages/              auditar, historial, detalle
```

## Licencia

MIT
