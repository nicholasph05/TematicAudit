import { Component, computed, input } from '@angular/core';

import { EntradaACL } from '../models/auditoria';

const CARRILES = ['coordinador', 'semantico', 'diseno'] as const;
const X: Record<string, number> = { coordinador: 90, semantico: 300, diseno: 510 };
const NOMBRES: Record<string, string> = {
  coordinador: 'AgenteGateway', semantico: 'AgenteSemantico', diseno: 'AgenteDiseno',
};

/** Diagrama de secuencia de los mensajes FIPA-ACL de la auditoría. */
@Component({
  selector: 'app-bitacora',
  template: `
    <svg [attr.viewBox]="'0 0 600 ' + alto()" role="img" aria-label="Mensajes FIPA-ACL entre agentes">
      <defs>
        <marker id="flecha" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7"
                orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="var(--texto-suave)" /></marker>
      </defs>
      @for (c of carriles; track c) {
        <text [attr.x]="x(c)" y="18" text-anchor="middle" class="actor">{{ nombre(c) }}</text>
        <text [attr.x]="x(c)" y="34" text-anchor="middle" class="jid">{{ c }}&#64;localhost</text>
        <line [attr.x1]="x(c)" [attr.x2]="x(c)" y1="44" [attr.y2]="alto() - 8" class="vida" />
      }
      @for (m of mensajes(); track $index) {
        <line [attr.x1]="m.x1" [attr.x2]="m.x2" [attr.y1]="m.y" [attr.y2]="m.y" marker-end="url(#flecha)"
              [class]="'msg ' + m.performativa" />
        <text [attr.x]="(m.x1 + m.x2) / 2" [attr.y]="m.y - 6" text-anchor="middle"
              [class]="'etiqueta ' + m.performativa">{{ m.performativa }}</text>
      }
    </svg>
  `,
  styles: `
    svg { width: 100%; max-width: 640px; display: block; margin: 0 auto; }
    .actor { font-size: 13px; font-weight: 600; fill: var(--texto); }
    .jid { font-size: 10.5px; fill: var(--texto-suave); }
    .vida { stroke: var(--borde); stroke-dasharray: 4 4; }
    .msg { stroke: var(--texto-suave); stroke-width: 1.4; }
    .etiqueta { font-size: 11.5px; fill: var(--texto-suave); font-family: var(--mono); }
    .msg.inform { stroke: var(--verde); } .etiqueta.inform { fill: var(--verde-texto); }
    .msg.failure, .msg.timeout { stroke: var(--rojo); } .etiqueta.failure, .etiqueta.timeout { fill: var(--rojo-texto); }
  `,
})
export class BitacoraComponent {
  readonly entradas = input.required<EntradaACL[]>();
  protected readonly carriles = CARRILES;

  protected readonly mensajes = computed(() =>
    this.entradas().map((e, i) => {
      const de = e.de.split('@')[0];
      const para = e.para.split('@')[0];
      return { x1: X[de] ?? 90, x2: X[para] ?? 90, y: 66 + i * 30, performativa: e.performativa };
    }),
  );
  protected readonly alto = computed(() => 80 + this.entradas().length * 30);

  protected x(c: string): number {
    return X[c] ?? 0;
  }
  protected nombre(c: string): string {
    return NOMBRES[c] ?? c;
  }
}
