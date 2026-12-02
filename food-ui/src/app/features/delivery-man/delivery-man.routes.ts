import { Routes } from '@angular/router';

export const DELIVERY_MAN_ROUTES: Routes = [
  {
    path: '',
    loadComponent: () =>
      import('./commands/delivery-man-commands').then(module => module.DeliveryManCommandsComponent),
  },
];
