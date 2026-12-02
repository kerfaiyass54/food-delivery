import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ClientsService } from '../../../core/services/commerce/clients';
import { CommandDescriptionsService } from '../../../core/services/commerce/command-descriptions.service';
import { ProductDto } from '../../../shared/models/product.dto';

@Component({
  selector: 'app-client-shop',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './shop.html',
  styleUrl: './shop.css',
})
export class ClientShopComponent {
  readonly data = inject(ClientsService);
  private readonly descriptions = inject(CommandDescriptionsService);
  commandDescription = '';
  readonly products = signal<ProductDto[]>([]);
  readonly loading = signal(false);
  readonly actionProductId = signal<number | null>(null);
  readonly placingOrder = signal(false);
  readonly error = signal('');
  readonly success = signal('');
  readonly quantities = signal<Record<number, number>>({});
  readonly cart = signal<Record<number, number>>({});
  readonly cartItems = computed(() =>
    this.products()
      .filter(product => (this.cart()[product.id] ?? 0) > 0)
      .map(product => ({ product, quantity: this.cart()[product.id] })),
  );
  readonly cartCount = computed(() => this.cartItems().reduce((sum, item) => sum + item.quantity, 0));
  readonly cartTotal = computed(() =>
    this.cartItems().reduce((sum, item) => sum + (item.product.price ?? 0) * item.quantity, 0),
  );
  readonly cartChefId = computed(() => this.cartItems()[0]?.product.chefId ?? null);
  orderTime = '19:00';

  constructor() {
    void this.load();
  }

  async load(): Promise<void> {
    this.loading.set(true);
    this.error.set('');
    try {
      await this.data.initializeClient();
      this.products.set(await this.data.getProducts());
    } catch (error) {
      this.error.set(this.message(error, 'The menu could not be loaded.'));
    } finally {
      this.loading.set(false);
    }
  }

  quantity(productId: number): number {
    return this.quantities()[productId] ?? 1;
  }

  setQuantity(productId: number, quantity: number): void {
    const product = this.products().find(item => item.id === productId);
    const safeQuantity = Math.min(product?.stock ?? 1, Math.max(1, Number(quantity) || 1));
    this.quantities.update(values => ({ ...values, [productId]: safeQuantity }));
  }

  addToCart(product: ProductDto): void {
    this.error.set('');
    this.success.set('');
    if (!this.data.clientId()) {
      this.error.set('Create your client profile before placing an order.');
      return;
    }
    if (product.price === null || product.price <= 0) {
      this.error.set('This product has no price yet. Ask the chef to set its price before ordering.');
      return;
    }
    if (this.cartChefId() !== null && this.cartChefId() !== product.chefId) {
      this.error.set('A command can contain products from one chef only. Place the current command first.');
      return;
    }
    const nextQuantity = (this.cart()[product.id] ?? 0) + this.quantity(product.id);
    if (nextQuantity > product.stock) {
      this.error.set(`Only ${product.stock} unit(s) of ${product.name} are available.`);
      return;
    }
    this.cart.update(items => ({ ...items, [product.id]: nextQuantity }));
    this.success.set(`${product.name} added to your command.`);
  }

  updateCartQuantity(productId: number, quantity: number): void {
    const product = this.products().find(item => item.id === productId);
    if (!product) return;
    const safeQuantity = Math.min(product.stock, Math.max(1, Number(quantity) || 1));
    this.cart.update(items => ({ ...items, [productId]: safeQuantity }));
  }

  removeFromCart(productId: number): void {
    this.cart.update(items => {
      const next = { ...items };
      delete next[productId];
      return next;
    });
  }

  async buy(product: ProductDto): Promise<void> {
    const clientId = this.data.clientId();
    const quantity = this.quantity(product.id);
    if (!clientId) {
      this.error.set('Create your client profile before making a purchase.');
      return;
    }
    if (product.price === null || product.price <= 0) {
      this.error.set('This product has no price yet. Ask the chef to set its price before purchasing.');
      return;
    }
    if (quantity > product.stock) {
      this.error.set(`Only ${product.stock} unit(s) are currently available.`);
      return;
    }

    this.beginAction(product.id);
    try {
      await this.data.purchase(clientId, { productId: product.id, quantity });
      this.success.set(`${product.name} has been added to your purchases.`);
      await this.refreshProducts();
    } catch (error) {
      this.error.set(this.message(error, 'The purchase could not be completed.'));
    } finally {
      this.actionProductId.set(null);
    }
  }

  async placeCommand(): Promise<void> {
    const clientId = this.data.clientId();
    const items = this.cartItems();
    if (!clientId) {
      this.error.set('Create your client profile before placing an order.');
      return;
    }
    if (!items.length) {
      this.error.set('Add at least one product to your command.');
      return;
    }
    if (items.some(item => item.quantity > item.product.stock || item.product.price === null || item.product.price <= 0)) {
      this.error.set('One or more products are no longer available at the displayed price. Refresh the menu and review your command.');
      await this.refreshProducts();
      return;
    }

    this.error.set('');
    this.success.set('');
    this.placingOrder.set(true);
    try {
      const created = await this.data.createOrder(clientId, {
        products: items.map(item => ({ productId: item.product.id, quantity: item.quantity })),
        time: `${this.orderTime}:00`,
      });
      const description = this.commandDescription.trim();
      let descriptionSaved = true;
      if (description) {
        try {
          await this.descriptions.submit(created.id, clientId, description);
        } catch {
          descriptionSaved = false;
        }
      }
      this.cart.set({});
      this.commandDescription = '';
      this.success.set(descriptionSaved
        ? 'Your command has been sent to the chef. You can follow its status in Orders.'
        : 'Your command was placed, but its description could not be saved. Please contact the owner.');
      await this.refreshProducts();
    } catch (error) {
      this.error.set(this.message(error, 'The command could not be placed.'));
    } finally {
      this.placingOrder.set(false);
    }
  }

  private beginAction(productId: number): void {
    this.error.set('');
    this.success.set('');
    this.actionProductId.set(productId);
  }

  private async refreshProducts(): Promise<void> {
    this.products.set(await this.data.getProducts());
  }

  private message(error: unknown, fallback: string): string {
    return error instanceof HttpErrorResponse && error.error?.detail ? error.error.detail : fallback;
  }
}
