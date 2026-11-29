import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { CargaComponent } from '../../components/carga.component';
import { ResultadoComponent } from '../../components/resultado.component';
import { Auditoria, ErrorApi, NOMBRES_TEMATICA } from '../../models/auditoria';
import { AuditoriaService } from '../../services/auditoria.service';

interface Ejemplo {
  nombre: string;
  url: string;
  tematica: string;
}

@Component({
  selector: 'app-auditar',
  imports: [FormsModule, CargaComponent, ResultadoComponent],
  templateUrl: './auditar.page.html',
})
export class AuditarPage implements OnInit {
  private readonly servicio = inject(AuditoriaService);

  protected url = '';
  protected tematica = '';
  protected readonly tematicas = signal<string[]>([]);
  protected readonly cargando = signal(false);
  protected readonly error = signal<ErrorApi | null>(null);
  protected readonly resultado = signal<Auditoria | null>(null);
  protected readonly nombres = NOMBRES_TEMATICA;

  // Páginas de prueba que sirve el propio servicio de agentes
  protected readonly ejemplos: Ejemplo[] = [
    { nombre: 'Clínica que cumple', url: 'http://localhost:8000/demo/clinica-ok.html', tematica: 'Salud' },
    { nombre: 'Clínica con fallas', url: 'http://localhost:8000/demo/clinica-fallas.html', tematica: 'Salud' },
    { nombre: 'Universidad (RDFa)', url: 'http://localhost:8000/demo/universidad-ok.html', tematica: 'EducacionUniversitaria' },
  ];

  ngOnInit(): void {
    this.servicio.tematicas().subscribe({
      next: (t) => {
        this.tematicas.set(t);
        this.tematica ||= t.includes('Salud') ? 'Salud' : (t[0] ?? '');
      },
      error: (e: ErrorApi) => this.error.set(e),
    });
  }

  protected usarEjemplo(e: Ejemplo): void {
    this.url = e.url;
    this.tematica = e.tematica;
  }

  protected auditar(): void {
    if (!this.url || !this.tematica || this.cargando()) return;
    this.cargando.set(true);
    this.error.set(null);
    this.resultado.set(null);
    this.servicio.auditar({ url: this.url.trim(), tematica: this.tematica }).subscribe({
      next: (r) => {
        this.resultado.set(r);
        this.cargando.set(false);
      },
      error: (e: ErrorApi) => {
        this.error.set(e);
        this.cargando.set(false);
      },
    });
  }
}
