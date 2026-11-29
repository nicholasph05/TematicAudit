import { DatePipe, DecimalPipe } from '@angular/common';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { EstadoComponent } from '../../components/estado.component';
import { AuditoriaResumen, ErrorApi, NOMBRES_TEMATICA } from '../../models/auditoria';
import { AuditoriaService } from '../../services/auditoria.service';

/** Auditorías guardadas en MongoDB; se consultan sin volver a escanear el sitio. */
@Component({
  selector: 'app-historial',
  imports: [DatePipe, DecimalPipe, FormsModule, RouterLink, EstadoComponent],
  templateUrl: './historial.page.html',
})
export class HistorialPage implements OnInit {
  private readonly servicio = inject(AuditoriaService);

  protected readonly auditorias = signal<AuditoriaResumen[]>([]);
  protected readonly cargando = signal(true);
  protected readonly error = signal<ErrorApi | null>(null);
  protected readonly filtro = signal('');
  protected readonly nombres = NOMBRES_TEMATICA;

  protected readonly visibles = computed(() => {
    const f = this.filtro().trim().toLowerCase();
    return f ? this.auditorias().filter((a) => a.url.toLowerCase().includes(f)) : this.auditorias();
  });

  ngOnInit(): void {
    this.servicio.historial().subscribe({
      next: (a) => {
        this.auditorias.set(a);
        this.cargando.set(false);
      },
      error: (e: ErrorApi) => {
        this.error.set(e);
        this.cargando.set(false);
      },
    });
  }
}
