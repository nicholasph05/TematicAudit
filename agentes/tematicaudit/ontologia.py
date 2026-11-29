"""Acceso a la ontología tematicaudit.owl con RDFLib y razonamiento OWL 2 RL (owlrl)."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import owlrl
from rdflib import OWL, RDF, RDFS, BNode, Graph, Literal, Namespace, URIRef

from . import config

ONTO = Namespace("https://nicholasph05.github.io/TematicAudit/ontologia#")
SCHEMA = "https://schema.org/"


@dataclass(frozen=True)
class ClaseEntidad:
    nombre: str          # OrganizacionMedica
    iri: str
    schema: str          # https://schema.org/MedicalOrganization
    obligatoria: bool
    rama: str            # EntidadComun | EntidadSalud | EntidadEducacion


class Ontologia:
    def __init__(self, ruta: Path):
        self.ruta = Path(ruta)
        self.grafo = Graph()
        self.grafo.parse(self.ruta)

    # ---------- Consultas sobre el modelo ----------
    def tematicas(self) -> list[str]:
        return sorted(self._local(s) for s in self.grafo.subjects(RDF.type, ONTO.Tematica))

    def clase(self, nombre: str) -> ClaseEntidad | None:
        iri = ONTO[nombre]
        if (iri, RDF.type, OWL.Class) not in self.grafo:
            return None
        schema = self.grafo.value(iri, ONTO.equivalenteSchema)
        oblig = self.grafo.value(iri, ONTO.esObligatoria)
        padre = self.grafo.value(iri, RDFS.subClassOf)
        return ClaseEntidad(
            nombre=nombre, iri=str(iri),
            schema=str(schema) if schema is not None else "",
            obligatoria=bool(oblig.toPython()) if isinstance(oblig, Literal) else False,
            rama=self._local(padre) if padre is not None else "",
        )

    def clases_con_schema(self) -> list[ClaseEntidad]:
        clases = []
        for s in self.grafo.subjects(ONTO.equivalenteSchema, None):
            c = self.clase(self._local(s))
            if c:
                clases.append(c)
        return sorted(clases, key=lambda c: c.nombre)

    # ---------- Razonamiento ----------
    def clasificar_sitio(self, tematica: str, clases_declaradas: list[str]) -> list[str]:
        """Crea un individuo SitioWeb con las entidades declaradas, razona con OWL 2 RL
        y devuelve las clases de sitio inferidas (p. ej. ['SitioSalud', 'SitioSaludCompleto'])."""
        g = Graph()
        for t in self.grafo:
            g.add(t)
        sitio = ONTO["sitioAuditado"]
        g.add((sitio, RDF.type, ONTO.SitioWeb))
        g.add((sitio, ONTO.tieneTematica, ONTO[tematica]))
        for i, nombre in enumerate(sorted(set(clases_declaradas))):
            ent = ONTO[f"entidadAuditada{i}"]
            g.add((ent, RDF.type, ONTO[nombre]))
            g.add((sitio, ONTO.declaraEntidad, ent))
        owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
        inferidas = [self._local(c) for c in g.objects(sitio, RDF.type)
                     if isinstance(c, URIRef) and str(c).startswith(str(ONTO)) and
                     self._local(c).startswith("Sitio")]
        # De la más general a la más específica: SitioWeb, SitioSalud, SitioSaludCompleto
        return sorted(set(inferidas), key=lambda n: (len(n), n))

    @staticmethod
    def _local(iri) -> str:
        if isinstance(iri, BNode):
            return ""
        return str(iri).split("#")[-1]


@lru_cache(maxsize=1)
def cargar() -> Ontologia:
    return Ontologia(config.ONTOLOGIA_PATH)
