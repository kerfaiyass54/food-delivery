import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, signal } from '@angular/core';
import { DeliveryManCommandsService } from '../../../core/services/commerce/delivery-man-commands.service';
import { DeliveryManCommand } from '../../../shared/models/delivery-man-command.model';

@Component({
  selector: 'app-delivery-man-commands',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './delivery-man-commands.html',
  styleUrl: './delivery-man-commands.css',
})
export class DeliveryManCommandsComponent {
  readonly service = inject(DeliveryManCommandsService);
  readonly commands = signal<DeliveryManCommand[]>([]);
  readonly loading = signal(false);
  readonly updatingId = signal<number | null>(null);
  readonly pricingId = signal<number | null>(null);
  readonly priceDrafts = signal<Record<number, number>>({});
  readonly error = signal('');
  readonly filter = signal<'all' | 'pending' | 'done' | 'closed'>('all');
  readonly activeCount = computed(() =>
    this.commands().filter(item => item.delivery.status.toLowerCase() === 'pending').length,
  );
  readonly completedCount = computed(() =>
    this.commands().filter(item => item.delivery.status.toLowerCase() === 'done').length,
  );
  readonly filteredCommands = computed(() => {
    const filter = this.filter();
    if (filter === 'all') return this.commands();
    if (filter === 'pending') return this.commands().filter(item => item.delivery.status.toLowerCase() === 'pending');
    if (filter === 'done') return this.commands().filter(item => item.delivery.status.toLowerCase() === 'done');
    return this.commands().filter(item => ['broken', 'cancelled'].includes(item.delivery.status.toLowerCase()));
  });

  constructor() {
    void this.load();
  }

  async load(): Promise<void> {
    this.loading.set(true);
    this.error.set('');
    try {
      this.commands.set(await this.service.getAssignedCommands());
    } catch (error) {
      this.error.set(error instanceof HttpErrorResponse && error.error?.detail
        ? error.error.detail
        : 'Your assigned commands could not be loaded. Please try again.');
    } finally {
      this.loading.set(false);
    }
  }

  priceDraft(item: DeliveryManCommand): number {
    return this.priceDrafts()[item.delivery.id] ?? item.delivery.price ?? 0;
  }

  setPriceDraft(deliveryId: number, price: number): void {
    this.priceDrafts.update(values => ({ ...values, [deliveryId]: Number(price) }));
  }

  async savePrice(item: DeliveryManCommand): Promise<void> {
    const price = this.priceDraft(item);
    if (!Number.isFinite(price) || price <= 0) {
      this.error.set('Enter a delivery price greater than zero.');
      return;
    }

    this.error.set('');
    this.pricingId.set(item.delivery.id);
    try {
      const delivery = await this.service.setPrice(item.delivery.id, price);
      this.commands.update(items => items.map(current =>
        current.delivery.id === delivery.id ? { ...current, delivery } : current,
      ));
    } catch (error) {
      this.error.set(error instanceof HttpErrorResponse && error.error?.detail
        ? error.error.detail
        : 'The delivery price could not be saved. Please try again.');
    } finally {
      this.pricingId.set(null);
    }
  }

  async updateStatus(item: DeliveryManCommand, status: 'Done' | 'Broken' | 'Cancelled'): Promise<void> {
    this.error.set('');
    this.updatingId.set(item.delivery.id);
    const statusCode = status === 'Done' ? 1 : status === 'Broken' ? 2 : 3;
    try {
      const delivery = await this.service.updateStatus(item.delivery.id, statusCode);
      this.commands.update(items => items.map(current =>
        current.delivery.id === delivery.id ? { ...current, delivery } : current,
      ));
    } catch (error) {
      this.error.set(error instanceof HttpErrorResponse && error.error?.detail
        ? error.error.detail
        : 'The delivery status could not be updated. Refresh and try again.');
    } finally {
      this.updatingId.set(null);
    }
  }

  statusClass(status: string): string {
    return `delivery-status-${status.toLowerCase()}`;
  }
}
