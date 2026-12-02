import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { ApiConfigService } from '../api-config.service';

export interface MealRecommendationRequest {
  ownerId: number;
  clientId: number;
  commandId?: number;
  requestedDate: string;
  startTime: string;
  durationMinutes: number;
  peopleCount: number;
  preferences: string[];
}

export interface MealRecommendationResult {
  id: string;
  owner_id: number;
  client_id: number;
  command_id: number | null;
  created_at: string;
  schedule: Record<string, unknown>;
  existing_meals: Record<string, unknown>;
  quantity_budget: Record<string, unknown>;
  recommendation: {
    summary: string;
    candidateMeals: unknown[];
    quantityPlan: unknown[];
    budget: number;
    estimatedTotal: number;
    remainingBudget: number;
    currency: string;
  };
}

@Injectable({ providedIn: 'root' })
export class MealRecommendationService {
  private readonly http = inject(HttpClient);
  private readonly config = inject(ApiConfigService);

  async create(payload: Omit<MealRecommendationRequest, 'ownerId'>): Promise<MealRecommendationResult> {
    const config = await this.config.get();
    const baseUrl = config.mealRecommendationServiceUrl ?? 'http://localhost:8016';
    return firstValueFrom(this.http.post<MealRecommendationResult>(
      `${baseUrl}/api/v1/recommendations`,
      { ...payload, ownerId: config.ownerId },
    ));
  }
}
