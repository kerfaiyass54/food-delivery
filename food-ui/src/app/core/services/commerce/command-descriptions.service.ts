import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { ApiConfigService } from '../api-config.service';

export interface CommandDescription {
  id: string;
  command_id: number;
  client_id: number;
  owner_id: number;
  description: string;
  created_at: string;
  updated_at: string;
}

@Injectable({ providedIn: 'root' })
export class CommandDescriptionsService {
  private readonly http = inject(HttpClient);
  private readonly config = inject(ApiConfigService);

  async submit(commandId: number, clientId: number, description: string): Promise<CommandDescription> {
    const config = await this.config.get();
    const baseUrl = config.commandDescriptionServiceUrl ?? 'http://localhost:8015';
    return firstValueFrom(this.http.post<CommandDescription>(
      `${baseUrl}/api/v1/commands/${commandId}/description`,
      { clientId, ownerId: config.ownerId, description },
    ));
  }

  async getForOwner(ownerId: number): Promise<CommandDescription[]> {
    const config = await this.config.get();
    const baseUrl = config.commandDescriptionServiceUrl ?? 'http://localhost:8015';
    return firstValueFrom(this.http.get<CommandDescription[]>(
      `${baseUrl}/api/v1/owners/${ownerId}/command-descriptions`,
    ));
  }
}