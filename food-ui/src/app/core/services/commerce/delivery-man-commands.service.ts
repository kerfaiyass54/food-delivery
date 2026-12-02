import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { ApiConfigService } from '../api-config.service';
import { DeliveryManCommand } from '../../../shared/models/delivery-man-command.model';

export type DeliveryStatusUpdate = 1 | 2 | 3;

@Injectable({ providedIn: 'root' })
export class DeliveryManCommandsService {
  private readonly http = inject(HttpClient);
  private readonly config = inject(ApiConfigService);

  async setPrice(deliveryId: number, price: number): Promise<DeliveryManCommand['delivery']> {
    const { apiBaseUrl, deliveryManId } = await this.config.get();
    const id = deliveryManId ?? 1;
    return firstValueFrom(
      this.http.patch<DeliveryManCommand['delivery']>(
        `${apiBaseUrl}/delivery-men/${id}/commands/${deliveryId}/price`,
        { price },
      ),
    );
  }

  async updateStatus(deliveryId: number, status: DeliveryStatusUpdate): Promise<DeliveryManCommand['delivery']> {
    const { apiBaseUrl, deliveryManId } = await this.config.get();
    const id = deliveryManId ?? 1;
    return firstValueFrom(
      this.http.patch<DeliveryManCommand['delivery']>(
        `${apiBaseUrl}/delivery-men/${id}/commands/${deliveryId}/status`,
        { status },
      ),
    );
  }

  async getAssignedCommands(): Promise<DeliveryManCommand[]> {
    const { apiBaseUrl, deliveryManId } = await this.config.get();
    const id = deliveryManId ?? 1;
    return firstValueFrom(
      this.http.get<DeliveryManCommand[]>(`${apiBaseUrl}/delivery-men/${id}/commands`),
    );
  }
}
