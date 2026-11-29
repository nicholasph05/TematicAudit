import { DatePipe, DecimalPipe, PercentPipe } from '@angular/common';
import { Component, computed, input } from '@angular/core';

import { Auditoria, NOMBRES_TEMATICA, ReglaActivada } from '../models/auditoria';
import { BitacoraComponent } from './bitacora.component';
import { EstadoComponent } from './estado.component';
import { GraficaDifusaComponent } from './grafica-difusa.component';
import { MedidorComponent } from './medidor.component';

/** Dashboard completo de una auditoría: semáforo, semántica, diseño, recomendaciones y ACL. */
@Component({
  selector: 'app-resultado',
  imports: [DatePipe, DecimalPipe, PercentPipe, BitacoraComponent, EstadoComponent,
            GraficaDifusaComponent, MedidorComponent],
  templateUrl: './resultado.component.html',
})
export class ResultadoComponent {
  readonly auditoria = input.required<Auditoria>();

  protected readonly tematica = computed(
    () => NOMBRES_TEMATICA[this.auditoria().tematica] ?? this.auditoria().tematica,
  );
  protected readonly errores = computed(() => Object.entries(this.auditoria().errores ?? {}));
  protected readonly obligatorias = computed(() => {
    const ents = this.auditoria().semantico?.entidades ?? [];
    const oblig = ents.filter((e) => e.obligatoria);
    return { total: oblig.length, presentes: oblig.filter((e) => e.presente).length };
  });
  protected readonly fuentesMetadatos = computed(() => {
    const c = this.auditoria().semantico?.metadatos.conteoPorFuente ?? {};
    return ['JSON-LD', 'RDFa', 'Microdatos'].map((f) => ({ fuente: f, n: c[f] ?? 0 }));
  });
  protected readonly etiquetasHtml5 = computed(() =>
    Object.entries(this.auditoria().semantico?.etiquetasHTML5 ?? {}).map(([etiqueta, n]) => ({ etiqueta, n })),
  );
  protected readonly tieneOpenGraph = computed(
    () => Object.keys(this.auditoria().semantico?.metadatos.openGraph ?? {}).length > 0,
  );
  protected readonly penalizados = computed(
    () => new Set((this.auditoria().diseno?.detalle.coloresPenalizados ?? []).map((c) => c.hex)),
  );

  protected tipoSchema(iri: string): string {
    return iri.split('/').pop() ?? iri;
  }
  protected etiquetaFuente(valor: number): string {
    return valor === 1 ? 'recomendada' : valor === 0 ? 'penalizada' : valor >= 0.6 ? 'genérica' : 'neutra';
  }
  protected textoRegla(r: ReglaActivada): string {
    return `SI distancia es ${r.distancia} Y afinidad es ${r.afinidad} Y contraste es ${r.contraste} ENTONCES ${r.salida}`;
  }
}
