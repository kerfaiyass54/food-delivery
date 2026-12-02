import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { DatePipe, DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Subject, debounceTime, distinctUntilChanged } from 'rxjs';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { OwnerDeliveryService } from '../../../core/services/owner/owner-delivery.service';
import { DeliveryManSearchResult, OwnerOrder } from '../../../shared/models/owner-order.model';

@Component({
  selector: 'app-owner-deliveries',
  standalone: true,
  imports: [DatePipe, DecimalPipe, FormsModule],
  templateUrl: './owner-deliveries.html',
  styleUrl: './owner-deliveries.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class OwnerDeliveriesComponent {
  private readonly api = inject(OwnerDeliveryService);
  private readonly deliverySearchChanges = new Subject<string>();

  readonly orders = signal<OwnerOrder[]>([]);
  readonly deliveryMen = signal<DeliveryManSearchResult[]>([]);
  readonly loading = signal(true);
  readonly searching = signal(false);
  readonly assigning = signal<number | null>(null);
  readonly error = signal<string | null>(null);
  readonly success = signal<string | null>(null);
  readonly status = signal('');
  readonly search = signal('');
  readonly orderSearch = signal('');
  readonly selectedOrder = signal<OwnerOrder | null>(null);

  readonly visibleOrders = computed(() => {
    const term = this.orderSearch().trim().toLocaleLowerCase();
    if (!term) return this.orders();

    return this.orders().filter(order =>
      [
        String(order.id),
        order.clientName,
        order.chefName,
        ...order.products.map(product => product.productName),
      ].some(value => value.toLocaleLowerCase().includes(term)),
    );
  });

  readonly pendingOrders = computed(
    () => this.orders().filter(order => !order.delivery && order.status.toLowerCase() !== 'cancelled').length,
  );
  readonly assignedOrders = computed(() => this.orders().filter(order => !!order.delivery).length);
  readonly revenue = computed(() => this.orders().reduce((sum, order) => sum + order.totalPrice, 0));

  constructor() {
    this.deliverySearchChanges
      .pipe(debounceTime(280), distinctUntilChanged(), takeUntilDestroyed())
      .subscribe(() => void this.findDeliveryMen());

    void this.load();
  }

  async load(): Promise<void> {
    this.loading.set(true);
    this.error.set(null);

    try {
      this.orders.set(await this.api.getOrders(this.status()));
    } catch {
      this.error.set('Unable to load restaurant orders. Please check the connection and retry.');
    } finally {
      this.loading.set(false);
    }
  }

  async filterStatus(value: string): Promise<void> {
    this.status.set(value);
    await this.load();
  }

  async openAssignment(order: OwnerOrder): Promise<void> {
    this.selectedOrder.set(order);
    this.search.set('');
    await this.findDeliveryMen();
  }

  onDeliverySearchChange(value: string): void {
    this.search.set(value);
    this.deliverySearchChanges.next(value);
  }

  async findDeliveryMen(): Promise<void> {
    this.searching.set(true);
    this.error.set(null);

    try {
      this.deliveryMen.set(await this.api.searchDeliveryMen(this.search().trim()));
    } catch {
      this.error.set('Delivery-partner search is unavailable. Please try again.');
      this.deliveryMen.set([]);
    } finally {
      this.searching.set(false);
    }
  }

  async assign(man: DeliveryManSearchResult): Promise<void> {
    const order = this.selectedOrder();
    if (!order) return;

    this.assigning.set(order.id);
    this.error.set(null);
    this.success.set(null);

    try {
      const updated = await this.api.assign(order.id, man.id);
      this.orders.update(rows => rows.map(row => row.id === updated.id ? updated : row));
      this.selectedOrder.set(null);
      this.success.set(`Delivery partner ${man.name} assigned to order #${order.id}.`);
    } catch (error: unknown) {
      const detail = (error as { error?: { detail?: string } })?.error?.detail;
      this.error.set(detail ?? 'Could not assign this delivery. Refresh the orders and try again.');
    } finally {
      this.assigning.set(null);
    }
  }

  productSummary(order: OwnerOrder): string {
    return order.products
      .map(product => `${product.quantity} × ${product.productName}`)
      .join(' · ');
  }

  closeDialog(): void {
    this.selectedOrder.set(null);
    this.deliveryMen.set([]);
  }
}
