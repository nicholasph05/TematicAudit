import { Component, inject, input, signal, effect } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ResultadoComponent } from '../../components/resultado.component';
import { Auditoria, ErrorApi } from '../../models/auditoria';
import { AuditoriaService } from '../../services/auditoria.service';

@Component({
  selector: 'app-detalle',
  imports: [RouterLink, ResultadoComponent],
  template: `
    <p><a routerLink="/historial" class="volver">← Volver al historial</a></p>
    @if (auditoria(); as a) {
      <app-resultado [auditoria]="a" />
    } @else if (error(); as e) {
      <section class="tarjeta aviso-error" role="alert"><strong>{{ e.mensaje }}</strong></section>
    } @else {
      <section class="tarjeta"><p>Cargando auditoría…</p></section>
    }
  `,
})
export class DetallePage {
  private readonly servicio = inject(AuditoriaService);
  /** Parámetro de la ruta /auditorias/:id (withComponentInputBinding) */
  readonly id = input.required<string>();

  protected readonly auditoria = signal<Auditoria | null>(null);
  protected readonly error = signal<ErrorApi | null>(null);

  constructor() {
    effect(() => {
      const id = this.id();
      this.auditoria.set(null);
      this.servicio.obtener(id).subscribe({
        next: (a) => this.auditoria.set(a),
        error: (e: ErrorApi) => this.error.set(e),
      });
    });
  }
}
