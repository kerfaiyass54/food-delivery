import { Routes } from '@angular/router';
import { OwnerShellComponent } from './owner-shell/owner-shell';

export const OWNER_ROUTES: Routes = [
  {
    path: '',
    component: OwnerShellComponent,
    children: [
      { path: '', pathMatch: 'full', redirectTo: 'restaurant' },
      { path: 'restaurant', loadComponent: () => import('./restaurant-details/restaurant-details').then(module => module.RestaurantDetailsComponent) },
      { path: 'chefs', loadComponent: () => import('./chefs/chefs').then(module => module.ChefsComponent) },
      { path: 'tickets', loadComponent: () => import('./event-tickets/events').then(module => module.EventTicketsComponent) },
      { path: 'event-lifecycle', loadComponent: () => import('./event-lifecycle/events').then(module => module.EventLifecycleComponent) },
      { path: 'organize-events', loadComponent: () => import('./organize-events/events').then(module => module.OrganizeEventsComponent) },
      { path: 'events', loadComponent: () => import('./events/events').then(module => module.OwnerEventsComponent) },
      { path: 'deliveries', loadComponent: () => import('./deliveries/owner-deliveries').then(module => module.OwnerDeliveriesComponent) },
      { path: 'candidatures', loadComponent: () => import('./candidatures/candidatures').then(module => module.CandidaturesComponent) },
      { path: 'meal-recommendation', loadComponent: () => import('./meal-recommendation/meal-recommendation').then(module => module.OwnerMealRecommendationComponent) },
      { path: 'command-descriptions', loadComponent: () => import('./command-descriptions/command-descriptions').then(module => module.OwnerCommandDescriptionsComponent) },
    ],
  },
];