import { Component, inject } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { SidebarNavComponent } from '../../../shared/components/sidebar-nav/sidebar-nav';
import { OwnerRestaurantService } from '../../../core/services/owner/owner-restaurant.service';

@Component({
  selector: 'app-owner-shell',
  standalone: true,
  imports: [RouterOutlet, SidebarNavComponent],
  templateUrl: './owner-shell.html',
  styleUrl: './owner-shell.css',
})
export class OwnerShellComponent {
  readonly data = inject(OwnerRestaurantService);
  readonly navigation = [
    { label: 'Restaurant', icon: 'shop', route: '/owner/restaurant' },
    { label: 'Chefs', icon: 'users', route: '/owner/chefs' },
    { label: 'Tickets', icon: 'ticket', route: '/owner/tickets' },
    { label: 'Event lifecycle', icon: 'calendar', route: '/owner/event-lifecycle' },
    { label: 'Organize events', icon: 'calendar', route: '/owner/organize-events' },
    { label: 'Events', icon: 'calendar', route: '/owner/events' },
    { label: 'Candidatures', icon: 'receipt', route: '/owner/candidatures' },
    { label: 'Meal recommendation', icon: 'chart', route: '/owner/meal-recommendation' },
    { label: 'Command descriptions', icon: 'menu', route: '/owner/command-descriptions' },
    { label: 'Orders & deliveries', icon: 'truck', route: '/owner/deliveries' },
  ];

  constructor() { void this.data.initialize(); }
}