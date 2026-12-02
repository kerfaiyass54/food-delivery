import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { ApiConfigService } from '../api-config.service';

export interface MealRecommendationRequest {
  ownerId: number;
  clientId: number;
  requestedDate: string;
  startTime: string;
  scheduleStart: string;
  scheduleEnd: string;
  durationMinutes: number;
  peopleCount: number;
  budget: number;
  preferences: string[];
}

@Injectable({ providedIn: 'root' })
export class MealRecommendationService {
  private readonly http = inject(HttpClient);
  private readonly config = inject(ApiConfigService);

  async create(payload: Omit<MealRecommendationRequest, 'ownerId'>): Promise<any> {
    const config = await this.config.get();
    const baseUrl = config.mealRecommendationServiceUrl ?? 'http://localhost:8016';
    return firstValueFrom(this.http.post(
      `${baseUrl}/api/v1/recommendations`,
      { ...payload, ownerId: config.ownerId },
    ));
  }
}