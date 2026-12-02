import { HttpErrorResponse } from '@angular/common/http';
import { CommonModule } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import {
  MealRecommendationResult,
  MealRecommendationService,
} from '../../../core/services/owner/meal-recommendation.service';

@Component({
  selector: 'app-owner-meal-recommendation',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './meal-recommendation.html',
  styleUrl: './meal-recommendation.css',
})
export class OwnerMealRecommendationComponent {
  private readonly api = inject(MealRecommendationService);

  readonly loading = signal(false);
  readonly error = signal('');
  readonly result = signal<MealRecommendationResult | null>(null);

  private readonly today = new Date();
  requestedDate = [this.today.getFullYear(), String(this.today.getMonth() + 1).padStart(2, '0'), String(this.today.getDate()).padStart(2, '0')].join('-');
  startTime = '18:00';
  durationMinutes = 120;
  clientId = 0;
  peopleCount = 4;
  preferences = '';

  async submit(): Promise<void> {
    if (!Number.isInteger(this.clientId) || this.clientId <= 0) {
      this.error.set('Enter a valid client ID.');
      return;
    }

    this.loading.set(true);
    this.error.set('');
    this.result.set(null);

    try {
      const recommendation = await this.api.create({
        clientId: this.clientId,
        requestedDate: this.requestedDate,
        startTime: this.startTime,
        durationMinutes: Number(this.durationMinutes),
        peopleCount: Number(this.peopleCount),
        preferences: this.preferences.split(',').map(value => value.trim()).filter(Boolean),
      });
      this.result.set(recommendation);
    } catch (error: unknown) {
      const message = error instanceof HttpErrorResponse
        ? error.error?.detail ?? error.message
        : 'The recommendation could not be generated. Check the Kafka bridge and AI service.';
      this.error.set(message);
    } finally {
      this.loading.set(false);
    }
  }
}
