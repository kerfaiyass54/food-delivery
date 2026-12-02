import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { DatePipe, DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Subject, debounceTime, distinctUntilChanged } from 'rxjs';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { OwnerDeliveryService } from '../../../core/services/owner/owner-delivery.service';
import { DeliveryManSearchResult, OwnerDelivery, OwnerOrder } from '../../../shared/models/owner-order.model';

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
  private readonly searchChanges = new Subject<string>();

  readonly orders = signal<OwnerOrder[]>([]);
  readonly deliveries = signal<OwnerDelivery[]>([]);
  readonly deliveryMen = signal<DeliveryManSearchResult[]>([]);
  readonly selectedOrder = signal<OwnerOrder | null>(null);
  readonly loading = signal(true);
  readonly searching = signal(false);
  readonly creating = signal(false);
  readonly updatingDeliveryId = signal<number | null>(null);
  readonly error = signal<string | null>(null);
  readonly success = signal<string | null>(null);
  readonly orderStatus = signal('');
  readonly orderSearch = signal('');
  readonly deliverySearch = signal('');
  readonly assignmentDialogOpen = signal(false);

  readonly visibleOrders = computed(() => {
    const term = this.orderSearch().trim().toLocaleLowerCase();
    if (!term) return this.orders();
    return this.orders().filter(order =>
      [String(order.id), String(order.clientId), String(order.chefId),
        ...order.products.map(product => product.productName)]
        .some(value => value.toLocaleLowerCase().includes(term)));
  });

  readonly pendingDeliveries = computed(
    () => this.deliveries().filter(delivery => delivery.status === 'Pending').length);
  readonly completedDeliveries = computed(
    () => this.deliveries().filter(delivery => delivery.status === 'Done').length);

  constructor() {
    this.searchChanges.pipe(
      debounceTime(280), distinctUntilChanged(), takeUntilDestroyed()
    ).subscribe(() => void this.findDeliveryMen());
    void this.load();
  }

  async load(): Promise<void> {
    this.loading.set(true);
    this.error.set(null);
    try {
      const [orders, deliveries] = await Promise.all([
        this.api.getOrders(this.orderStatus()), this.api.getDeliveries()
      ]);
      const deliveryByOrder = new Map(deliveries.map(delivery => [delivery.foodOrderId, delivery]));
      this.orders.set(orders.map(order => ({
        ...order,
        delivery: deliveryByOrder.get(order.id) ?? null,
      })));
      this.deliveries.set(deliveries);
    } catch {
      this.error.set('Unable to load restaurant orders and deliveries. Check the connection and retry.');
    } finally {
      this.loading.set(false);
    }
  }

  async filterOrderStatus(value: string): Promise<void> {
    this.orderStatus.set(value);
    await this.load();
  }

  openAssign(order: OwnerOrder): void {
    this.selectedOrder.set(order);
    this.assignmentDialogOpen.set(true);
    this.deliverySearch.set('');
    this.error.set(null);
    void this.findDeliveryMen();
  }

  closeDialog(): void {
    this.assignmentDialogOpen.set(false);
    this.selectedOrder.set(null);
    this.deliveryMen.set([]);
  }

  onDeliverySearchChange(value: string): void {
    this.deliverySearch.set(value);
    this.searchChanges.next(value);
  }

  async findDeliveryMen(): Promise<void> {
    this.searching.set(true);
    try {
      this.deliveryMen.set(await this.api.searchDeliveryMen(this.deliverySearch().trim()));
    } catch {
      this.error.set('Deliveryman search is unavailable. Please try again.');
      this.deliveryMen.set([]);
    } finally {
      this.searching.set(false);
    }
  }

  async assignDelivery(man: DeliveryManSearchResult): Promise<void> {
    const order = this.selectedOrder();
    if (!order) return;
    this.creating.set(true);
    this.error.set(null);
    this.success.set(null);
    try {
      const delivery = await this.api.createDelivery(order.id, man.id);
      this.deliveries.update(rows => [delivery, ...rows]);
      this.orders.update(rows => rows.map(row => row.id === order.id ? { ...row, delivery } : row));
      this.closeDialog();
      this.success.set(`Delivery for order #${order.id} assigned to ${man.name}.`);
    } catch (error: unknown) {
      const detail = (error as { error?: { detail?: string } })?.error?.detail;
      this.error.set(detail ?? 'Could not assign this deliveryman. Refresh and try again.');
    } finally {
      this.creating.set(false);
    }
  }

  async finishDelivery(delivery: OwnerDelivery, status: 'Done' | 'Broken' | 'Cancelled'): Promise<void> {
    this.updatingDeliveryId.set(delivery.id);
    this.error.set(null);
    this.success.set(null);
    try {
      const updated = await this.api.updateDeliveryStatus(delivery.id, status);
      this.deliveries.update(rows => rows.map(row => row.id === updated.id ? updated : row));
      this.orders.update(rows => rows.map(row => row.id === updated.foodOrderId ? { ...row, delivery: updated } : row));
      this.success.set(`Delivery for order #${updated.foodOrderId} marked as ${status.toLowerCase()}.`);
    } catch (error: unknown) {
      const detail = (error as { error?: { detail?: string } })?.error?.detail;
      this.error.set(detail ?? 'Could not update this delivery. Refresh and try again.');
    } finally {
      this.updatingDeliveryId.set(null);
    }
  }

  productSummary(order: OwnerOrder): string {
    return order.products.map(product => `${product.quantity} × ${product.productName}`).join(' · ');
  }
}
