import { Routes } from '@angular/router';

export const DELIVERY_MAN_ROUTES: Routes = [
  {
    path: 'commands',
    loadComponent: () =>
      import('./commands/delivery-man-commands').then(module => module.DeliveryManCommandsComponent),
  },
  {
    path: 'movement-analytics',
    loadComponent: () =>
      import('./movement-analytics/delivery-man-movement-analytics')
        .then(module => module.DeliveryManMovementAnalyticsComponent),
  },
  { path: '', pathMatch: 'full', redirectTo: 'commands' },
];
