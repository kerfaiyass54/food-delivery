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

export interface MealCandidate {
  id: number;
  name: string;
  type: string;
  stock: number;
  price: number | null;
  preferenceMatches: string[];
}

export interface QuantityPlanItem {
  productId: number;
  productName: string;
  category: string;
  quantity: number;
  unitPrice: number;
  lineTotal: number;
  matchedPreferences: string[];
}

export interface MealRecommendationResult {
  id: string;
  owner_id: number;
  client_id: number;
  command_id: number | null;
  created_at: string;
  schedule: {
    valid: boolean;
    date: string;
    startTime: string;
    endTime: string;
    durationMinutes: number;
    operatingDay: string;
  };
  existing_meals: {
    meals: MealCandidate[];
  };
  quantity_budget: {
    budget: number;
    currency: string;
    quantityPlan: QuantityPlanItem[];
    requestedPortions: number;
    plannedPortions: number;
    uncoveredPortions: number;
    estimatedTotal: number;
    remainingBudget: number;
    allocationNote: string;
  };
  recommendation: {
    summary: string;
    candidateMeals: MealCandidate[];
    quantityPlan: QuantityPlanItem[];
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
