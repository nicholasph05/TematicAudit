"""Motor semántico: cruza los metadatos extraídos del HTML con la ontología y las reglas
de la temática, detecta entidades presentes y faltantes y clasifica el sitio con OWL 2 RL."""
from .extractor_semantico import extraer
from .ontologia import Ontologia

# Subtipos frecuentes de schema.org que equivalen a un tipo de la ontología.
# (p. ej. una clínica publica "MedicalClinic", que es una MedicalOrganization)
SUBTIPOS = {
    "MedicalOrganization": {"MedicalOrganization", "Hospital", "MedicalClinic", "Dentist",
                            "DiagnosticLab", "Pharmacy", "MedicalBusiness"},
    "MedicalProcedure": {"MedicalProcedure", "TherapeuticProcedure", "DiagnosticProcedure",
                         "SurgicalProcedure", "PhysicalExam", "MedicalTest", "MedicalTherapy"},
    "CollegeOrUniversity": {"CollegeOrUniversity"},
    "EducationalOccupationalProgram": {"EducationalOccupationalProgram", "WorkBasedProgram"},
    "Organization": {"Organization", "Corporation", "NGO", "LocalBusiness", "GovernmentOrganization",
                     "EducationalOrganization", "CollegeOrUniversity", "MedicalOrganization",
                     "Hospital", "MedicalClinic", "Dentist", "DiagnosticLab", "Pharmacy"},
}

PESOS = {"obligatorias": 70, "opcionales": 10, "openGraph": 10, "estructura": 10}


def _clases_para_tipo(tipo: str, entidades: list[dict]) -> list[str]:
    clases = []
    for e in entidades:
        base = e["schema"].rsplit("/", 1)[-1]
        if tipo == base or tipo in SUBTIPOS.get(base, set()):
            clases.append(e["clase"])
    return clases


def entidades_de_reglas(reglas: dict, onto: Ontologia) -> tuple[list[dict], list[str]]:
    """Valida cada entidad requerida de MongoDB contra el .owl. La ontología manda:
    si hay diferencias se usan sus valores y se informa la inconsistencia."""
    entidades, inconsistencias = [], []
    for r in reglas.get("entidadesRequeridas", []):
        c = onto.clase(r["clase"])
        if c is None:
            inconsistencias.append(f"La clase {r['clase']} de ReglasTematicas no existe en la ontología")
            continue
        if c.schema != r["schema"]:
            inconsistencias.append(f"{c.nombre}: schema en MongoDB ({r['schema']}) distinto al de la ontología ({c.schema})")
        if c.obligatoria != r["obligatoria"]:
            inconsistencias.append(f"{c.nombre}: obligatoriedad en MongoDB distinta a la de la ontología")
        entidades.append({"clase": c.nombre, "iri": c.iri, "schema": c.schema, "obligatoria": c.obligatoria})
    return entidades, inconsistencias


def analizar(html: str, tematica: str, reglas: dict, onto: Ontologia) -> dict:
    datos = extraer(html)
    entidades, inconsistencias = entidades_de_reglas(reglas, onto)

    detectados, sin_mapear = [], set()
    fuentes_por_clase: dict[str, set] = {}
    for t in datos["tipos"]:
        clases = _clases_para_tipo(t["tipo"], entidades)
        detectados.append({**t, "clases": clases})
        if not clases:
            sin_mapear.add(t["tipo"])
        for c in clases:
            fuentes_por_clase.setdefault(c, set()).add(t["fuente"])

    for e in entidades:
        e["presente"] = e["clase"] in fuentes_por_clase
        e["fuentes"] = sorted(fuentes_por_clase.get(e["clase"], []))

    oblig = [e for e in entidades if e["obligatoria"]]
    opc = [e for e in entidades if not e["obligatoria"]]
    presentes = [e["clase"] for e in entidades if e["presente"]]
    faltantes = [e["clase"] for e in oblig if not e["presente"]]
    faltantes_opc = [e["clase"] for e in opc if not e["presente"]]

    cobertura = (len(oblig) - len(faltantes)) / len(oblig) if oblig else 1.0
    cobertura_opc = (len(opc) - len(faltantes_opc)) / len(opc) if opc else 1.0
    og = datos["openGraph"]
    tiene_og = bool(og.get("og:title") and og.get("og:description"))
    html5 = datos["etiquetasHTML5"]
    estructura = sum(1 for e in ("header", "main", "footer") if html5.get(e)) / 3

    puntaje = round(PESOS["obligatorias"] * cobertura + PESOS["opcionales"] * cobertura_opc
                    + PESOS["openGraph"] * tiene_og + PESOS["estructura"] * estructura, 1)

    clasificacion = onto.clasificar_sitio(tematica, presentes)
    completo = any(c.endswith("Completo") for c in clasificacion)

    recomendaciones = []
    for e in oblig:
        if not e["presente"]:
            tipo = e["schema"].rsplit("/", 1)[-1]
            recomendaciones.append({"prioridad": "alta", "origen": "semantico",
                                    "mensaje": f"Falta la entidad obligatoria {e['clase']}: declare un objeto "
                                               f"\"@type\": \"{tipo}\" en un bloque JSON-LD o con RDFa."})
    for err in datos["errores"]:
        recomendaciones.append({"prioridad": "alta", "origen": "semantico", "mensaje": f"Corrija el {err}."})
    if not tiene_og:
        recomendaciones.append({"prioridad": "media", "origen": "semantico",
                                "mensaje": "Agregue etiquetas Open Graph (og:title, og:description, og:image) "
                                           "para que el sitio se muestre bien al compartirlo."})
    for c in faltantes_opc:
        e = next(x for x in opc if x["clase"] == c)
        recomendaciones.append({"prioridad": "baja", "origen": "semantico",
                                "mensaje": f"Opcional: declarar {c} (schema.org/{e['schema'].rsplit('/', 1)[-1]}) "
                                           f"enriquece los resultados de búsqueda."})
    if not html5.get("main"):
        recomendaciones.append({"prioridad": "baja", "origen": "semantico",
                                "mensaje": "Use la etiqueta <main> para marcar el contenido principal."})
    if not datos["idioma"]:
        recomendaciones.append({"prioridad": "baja", "origen": "semantico",
                                "mensaje": "Declare el idioma de la página con <html lang=\"es\">."})

    return {
        "tematica": tematica,
        "puntaje": puntaje,
        "cobertura": round(cobertura, 3),
        "entidades": entidades,
        "presentes": presentes,
        "faltantes": faltantes,
        "faltantesOpcionales": faltantes_opc,
        "tiposDetectados": detectados[:100],  # límite para no exceder el tamaño de un mensaje XMPP
        "tiposSinMapear": sorted(sin_mapear),
        "clasificacionOntologica": clasificacion,
        "completoSegunOntologia": completo,
        "metadatos": {"jsonld": datos["jsonldBloques"], "conteoPorFuente": datos["conteo"],
                      "openGraph": og},
        "etiquetasHTML5": html5,
        "titulo": datos["titulo"],
        "descripcion": datos["descripcion"],
        "idioma": datos["idioma"],
        "inconsistencias": inconsistencias,
        "recomendaciones": recomendaciones,
    }
