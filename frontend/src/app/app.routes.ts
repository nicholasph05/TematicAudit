import { Routes } from '@angular/router';

import { AuditarPage } from './pages/auditar/auditar.page';
import { DetallePage } from './pages/detalle/detalle.page';
import { HistorialPage } from './pages/historial/historial.page';

export const routes: Routes = [
  { path: '', component: AuditarPage, title: 'Auditar · TematicAudit' },
  { path: 'historial', component: HistorialPage, title: 'Historial · TematicAudit' },
  { path: 'auditorias/:id', component: DetallePage, title: 'Auditoría · TematicAudit' },
  { path: '**', redirectTo: '' },
];
