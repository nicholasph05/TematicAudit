import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, throwError } from 'rxjs';

import { Auditoria, AuditoriaResumen, ErrorApi, SolicitudAuditoria } from '../models/auditoria';

/** Único punto de contacto con el API Gateway (Express). Las rutas /api las
 *  redirige nginx en producción y proxy.conf.json en desarrollo. */
@Injectable({ providedIn: 'root' })
export class AuditoriaService {
  private readonly http = inject(HttpClient);
  private readonly base = '/api';

  tematicas(): Observable<string[]> {
    return this.http.get<string[]>(`${this.base}/tematicas`).pipe(catchError(aErrorApi));
  }

  auditar(solicitud: SolicitudAuditoria): Observable<Auditoria> {
    return this.http.post<Auditoria>(`${this.base}/auditar`, solicitud).pipe(catchError(aErrorApi));
  }

  historial(limite = 50): Observable<AuditoriaResumen[]> {
    return this.http
      .get<AuditoriaResumen[]>(`${this.base}/auditorias`, { params: { limite } })
      .pipe(catchError(aErrorApi));
  }

  obtener(id: string): Observable<Auditoria> {
    return this.http.get<Auditoria>(`${this.base}/auditorias/${id}`).pipe(catchError(aErrorApi));
  }
}

/** Convierte cualquier error HTTP en { error, mensaje } legible para el usuario. */
function aErrorApi(e: HttpErrorResponse): Observable<never> {
  const cuerpo = e.error as Partial<ErrorApi> | null;
  if (cuerpo?.error && cuerpo.mensaje) {
    return throwError(() => ({ error: cuerpo.error, mensaje: cuerpo.mensaje }) as ErrorApi);
  }
  const mensaje =
    e.status === 0
      ? 'No hay conexión con el API Gateway.'
      : `El servidor respondió con el código ${e.status}.`;
  return throwError(() => ({ error: 'ERROR_RED', mensaje }) as ErrorApi);
}
