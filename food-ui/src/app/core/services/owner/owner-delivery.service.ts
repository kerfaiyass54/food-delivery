import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { ApiConfigService } from '../api-config.service';
import { DeliveryManSearchResult, OwnerDelivery, OwnerOrder } from '../../../shared/models/owner-order.model';

@Injectable({ providedIn: 'root' })
export class OwnerDeliveryService {
  private readonly http = inject(HttpClient);
  private readonly config = inject(ApiConfigService);

  async getOrders(status = ''): Promise<OwnerOrder[]> {
    const { apiBaseUrl, ownerId } = await this.config.get();
    let params = new HttpParams();
    if (status) params = params.set('status', status);

    return firstValueFrom(
      this.http.get<OwnerOrder[]>(`${apiBaseUrl}/owners/${ownerId}/orders`, { params }),
    );
  }

  async getDeliveries(): Promise<OwnerDelivery[]> {
    const { apiBaseUrl, ownerId } = await this.config.get();
    return firstValueFrom(
      this.http.get<OwnerDelivery[]>(`${apiBaseUrl}/owners/${ownerId}/deliveries`),
    );
  }

  async searchDeliveryMen(q = ''): Promise<DeliveryManSearchResult[]> {
    const { apiBaseUrl, ownerId } = await this.config.get();
    const params = new HttpParams().set('q', q).set('availableOnly', 'true');
    return firstValueFrom(
      this.http.get<DeliveryManSearchResult[]>(
        `${apiBaseUrl}/owners/${ownerId}/delivery-men`,
        { params },
      ),
    );
  }

  async createDelivery(deliveryManId: number): Promise<OwnerDelivery> {
    const { apiBaseUrl, ownerId } = await this.config.get();
    return firstValueFrom(
      this.http.post<OwnerDelivery>(
        `${apiBaseUrl}/owners/${ownerId}/deliveries`,
        { deliveryManId },
      ),
    );
  }

  async updateDeliveryStatus(deliveryId: number, status: string): Promise<OwnerDelivery> {
    const { apiBaseUrl, ownerId } = await this.config.get();
    return firstValueFrom(
      this.http.patch<OwnerDelivery>(
        `${apiBaseUrl}/owners/${ownerId}/deliveries/${deliveryId}/status`,
        { status },
      ),
    );
  }
}
