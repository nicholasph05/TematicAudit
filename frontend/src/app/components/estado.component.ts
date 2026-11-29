import { Component, computed, input } from '@angular/core';

import { Alerta, TEXTO_ALERTA } from '../models/auditoria';

/** Semáforo de cumplimiento: verde, amarillo o rojo. */
@Component({
  selector: 'app-estado',
  template: `<span class="estado" [class]="'estado ' + alerta()" role="status">
    <span class="luz" aria-hidden="true"></span>{{ texto() }}</span>`,
  styles: `
    .estado { display: inline-flex; align-items: center; gap: .45rem; padding: .3rem .75rem;
              border-radius: 999px; font-weight: 600; font-size: .9rem; }
    .luz { width: .65rem; height: .65rem; border-radius: 50%; background: currentColor; }
    .verde { color: var(--verde-texto); background: var(--verde-fondo); }
    .amarillo { color: var(--amarillo-texto); background: var(--amarillo-fondo); }
    .rojo { color: var(--rojo-texto); background: var(--rojo-fondo); }
  `,
})
export class EstadoComponent {
  readonly alerta = input.required<Alerta>();
  protected readonly texto = computed(() => TEXTO_ALERTA[this.alerta()]);
}
