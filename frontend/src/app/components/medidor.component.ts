import { DecimalPipe } from '@angular/common';
import { Component, computed, input } from '@angular/core';

/** Medidor semicircular de 0 a 100. El color sale de los cortes recibidos. */
@Component({
  selector: 'app-medidor',
  template: `
    <figure class="medidor" [attr.aria-label]="etiqueta() + ': ' + valor()">
      <svg viewBox="0 0 120 70" role="img">
        <path d="M10 60 A50 50 0 0 1 110 60" class="pista" />
        <path d="M10 60 A50 50 0 0 1 110 60" class="valor" [attr.stroke]="color()"
              [attr.stroke-dasharray]="longitud" [attr.stroke-dashoffset]="desplazamiento()" />
        <text x="60" y="56" text-anchor="middle" class="cifra">{{ valor() | number: '1.0-1' }}</text>
      </svg>
      <figcaption>{{ etiqueta() }}</figcaption>
    </figure>
  `,
  styles: `
    .medidor { margin: 0; text-align: center; }
    svg { width: 100%; max-width: 170px; }
    .pista { fill: none; stroke: var(--borde); stroke-width: 10; stroke-linecap: round; }
    .valor { fill: none; stroke-width: 10; stroke-linecap: round; transition: stroke-dashoffset .6s ease; }
    .cifra { font-size: 22px; font-weight: 700; fill: var(--texto); }
    figcaption { font-size: .85rem; color: var(--texto-suave); margin-top: -.2rem; }
  `,
  imports: [DecimalPipe],
})
export class MedidorComponent {
  readonly valor = input.required<number>();
  readonly etiqueta = input('Puntaje');
  readonly cortes = input<[number, number]>([45, 75]);

  protected readonly longitud = Math.PI * 50;
  protected readonly desplazamiento = computed(
    () => this.longitud * (1 - Math.min(Math.max(this.valor(), 0), 100) / 100),
  );
  protected readonly color = computed(() => {
    const [bajo, alto] = this.cortes();
    const v = this.valor();
    return v >= alto ? 'var(--verde)' : v > bajo ? 'var(--amarillo)' : 'var(--rojo)';
  });
}

