import { DecimalPipe } from '@angular/common';
import { Component, computed, input } from '@angular/core';

import { Grados, ResultadoDiseno } from '../models/auditoria';

interface Grupo {
  titulo: string;
  valor: string;
  barras: { termino: string; grado: number }[];
}

/** Grados de pertenencia de cada entrada a sus conjuntos difusos y de la salida. */
@Component({
  selector: 'app-grafica-difusa',
  imports: [DecimalPipe],
  template: `
    <div class="grupos">
      @for (g of grupos(); track g.titulo) {
        <section class="grupo">
          <h4>{{ g.titulo }} <span class="crisp">{{ g.valor }}</span></h4>
          @for (b of g.barras; track b.termino) {
            <div class="fila">
              <span class="termino">{{ b.termino }}</span>
              <span class="barra"><span class="relleno" [style.width.%]="b.grado * 100"
                [class.activo]="b.grado > 0"></span></span>
              <span class="grado">{{ b.grado | number: '1.2-2' }}</span>
            </div>
          }
        </section>
      }
    </div>
  `,
  styles: `
    .grupos { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 1rem; }
    h4 { margin: 0 0 .4rem; font-size: .85rem; color: var(--texto-suave); font-weight: 600; }
    .crisp { float: right; color: var(--texto); font-variant-numeric: tabular-nums; }
    .fila { display: grid; grid-template-columns: 5.5rem 1fr 2.6rem; align-items: center; gap: .4rem;
            font-size: .82rem; margin: .25rem 0; }
    .termino { text-transform: capitalize; }
    .barra { height: .55rem; background: var(--borde); border-radius: 4px; overflow: hidden; }
    .relleno { display: block; height: 100%; background: var(--texto-suave); border-radius: 4px; }
    .relleno.activo { background: var(--primario); }
    .grado { text-align: right; font-variant-numeric: tabular-nums; color: var(--texto-suave); }
  `,
})
export class GraficaDifusaComponent {
  readonly diseno = input.required<ResultadoDiseno>();

  protected readonly grupos = computed<Grupo[]>(() => {
    const d = this.diseno();
    const barras = (g: Grados) => Object.entries(g).map(([termino, grado]) => ({ termino, grado }));
    return [
      { titulo: 'Distancia de color (ΔE)', valor: d.entradas.distancia.toFixed(1), barras: barras(d.membresias.distancia) },
      { titulo: 'Afinidad tipográfica', valor: d.entradas.afinidad.toFixed(2), barras: barras(d.membresias.afinidad) },
      { titulo: 'Contraste (WCAG)', valor: `${d.entradas.contraste.toFixed(1)}:1`, barras: barras(d.membresias.contraste) },
      { titulo: 'Salida: puntaje', valor: d.puntaje.toFixed(1), barras: barras(d.salida) },
    ];
  });
}
