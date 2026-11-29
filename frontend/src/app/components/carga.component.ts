import { Component, OnDestroy, OnInit, signal } from '@angular/core';

/** Indicador de carga mientras los agentes trabajan en paralelo. */
@Component({
  selector: 'app-carga',
  template: `
    <div class="carga" role="status" aria-live="polite">
      <div class="encabezado"><span class="giro" aria-hidden="true"></span>
        Analizando el sitio… <span class="tiempo">{{ segundos() }} s</span></div>
      <ol>
        <li class="hecho">AgenteGateway envió la solicitud (FIPA <code>request</code>) a los dos agentes</li>
        <li class="activo">AgenteSemantico: extrae JSON-LD, Open Graph y RDFa y los valida contra la ontología</li>
        <li class="activo">AgenteDiseno: extrae colores y tipografías y aplica la inferencia difusa</li>
      </ol>
      <p class="nota">Los dos análisis corren al mismo tiempo; la auditoría termina cuando ambos responden.</p>
    </div>
  `,
  styles: `
    .carga { padding: 1.25rem 1.5rem; }
    .encabezado { display: flex; align-items: center; gap: .6rem; font-weight: 600; font-size: 1.05rem; }
    .tiempo { margin-left: auto; color: var(--texto-suave); font-variant-numeric: tabular-nums; }
    .giro { width: 1.1rem; height: 1.1rem; border: 3px solid var(--borde); border-top-color: var(--primario);
            border-radius: 50%; animation: girar .8s linear infinite; }
    ol { margin: 1rem 0 .5rem; padding-left: 1.2rem; }
    li { margin: .45rem 0; color: var(--texto-suave); }
    li.hecho::marker { color: var(--verde); }
    li.activo { color: var(--texto); animation: latir 1.6s ease-in-out infinite; }
    .nota { font-size: .85rem; color: var(--texto-suave); margin: 0; }
    @keyframes girar { to { transform: rotate(360deg); } }
    @keyframes latir { 50% { opacity: .55; } }
  `,
})
export class CargaComponent implements OnInit, OnDestroy {
  protected readonly segundos = signal(0);
  private reloj?: ReturnType<typeof setInterval>;

  ngOnInit(): void {
    this.reloj = setInterval(() => this.segundos.update((s) => s + 1), 1000);
  }
  ngOnDestroy(): void {
    clearInterval(this.reloj);
  }
}
