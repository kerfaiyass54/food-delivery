import { CommonModule } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MealRecommendationService } from '../../../core/services/owner/meal-recommendation.service';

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
  readonly result = signal<any | null>(null);
  requestedDate = new Date().toISOString().slice(0, 10);
  startTime = '18:00';
  scheduleStart = '09:00';
  scheduleEnd = '22:00';
  durationMinutes = 120;
  clientId = 1;
  peopleCount = 4;
  preferences = '';

  async submit(): Promise<void> {
    this.loading.set(true);
    this.error.set('');
    this.result.set(null);
    try {
      const result = await this.api.create({
        clientId: Number(this.clientId),
        requestedDate: this.requestedDate,
        startTime: this.startTime,
        scheduleStart: this.scheduleStart,
        scheduleEnd: this.scheduleEnd,
        durationMinutes: Number(this.durationMinutes),
        peopleCount: Number(this.peopleCount),
        preferences: this.preferences.split(',').map(value => value.trim()).filter(Boolean),
      });
      this.result.set(result);
    } catch (error: any) {
      this.error.set(error?.error?.detail ?? 'The recommendation could not be generated. Check Kafka and the Python service.');
    } finally {
      this.loading.set(false);
    }
  }
}