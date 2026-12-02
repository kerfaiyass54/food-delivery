import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, OnDestroy, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import {
  DeliveryMovementAnalyticsService,
  MovementAnalysis,
  MovementMetrics,
  MovementOverview,
} from '../../../core/services/analytics/delivery-movement-analytics.service';

@Component({
  selector: 'app-delivery-man-movement-analytics',
  standalone: true,
  imports: [CommonModule, RouterLink],
  templateUrl: './delivery-man-movement-analytics.html',
  styleUrl: './delivery-man-movement-analytics.css',
})
export class DeliveryManMovementAnalyticsComponent implements OnDestroy {
  private readonly service = inject(DeliveryMovementAnalyticsService);
  private watchId: number | null = null;
  private lastPointSentAt = 0;
  private pointQueue: Promise<unknown> = Promise.resolve();

  readonly overview = signal<MovementOverview | null>(null);
  readonly analysis = signal<MovementAnalysis | null>(null);
  readonly liveCoordinates = signal<[number, number][]>([]);
  readonly selectedDeliveryId = signal<number | null>(null);
  readonly selectedDays = signal<7 | 30 | 90>(30);
  readonly loading = signal(true);
  readonly analysing = signal(false);
  readonly starting = signal(false);
  readonly stopping = signal(false);
  readonly trackingSessionId = signal<string | null>(null);
  readonly locationMessage = signal('Location is off. Start a delivery to begin recording.');
  readonly error = signal('');
  readonly info = signal('');

  readonly pendingAssignments = computed(() =>
    (this.overview()?.assignments ?? []).filter(item => item.delivery_status.toLowerCase() === 'pending'),
  );
  readonly activePreviousSession = computed(() =>
    (this.overview()?.recent_sessions ?? []).find(item => item.status === 'active') ?? null,
  );
  readonly currentMetrics = computed<MovementMetrics | null>(() => {
    if (this.trackingSessionId()) return null;
    return this.analysis()?.metrics ?? this.overview()?.latest_route?.metrics ?? null;
  });
  readonly routeCoordinates = computed(() => {
    if (this.trackingSessionId()) return this.liveCoordinates();
    if (this.analysis()) return this.analysis()?.route?.coordinates ?? [];
    return this.overview()?.latest_route?.geojson?.coordinates ?? [];
  });
  readonly routeSvgPoints = computed(() => {
    const coordinates = this.routeCoordinates();
    if (!coordinates.length) return '';
    const longitudes = coordinates.map(point => point[0]);
    const latitudes = coordinates.map(point => point[1]);
    const minLon = Math.min(...longitudes);
    const maxLon = Math.max(...longitudes);
    const minLat = Math.min(...latitudes);
    const maxLat = Math.max(...latitudes);
    const lonSpan = Math.max(maxLon - minLon, 0.00001);
    const latSpan = Math.max(maxLat - minLat, 0.00001);
    return coordinates.map(([lon, lat]) => {
      const x = 70 + ((lon - minLon) / lonSpan) * 620;
      const y = 265 - ((lat - minLat) / latSpan) * 210;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    }).join(' ');
  });
  readonly routeStartPoint = computed(() => this.routeSvgPoints().split(' ')[0] ?? '');
  readonly routeEndPoint = computed(() => {
    const points = this.routeSvgPoints().split(' ');
    return points[points.length - 1] ?? '';
  });
  readonly maxSessionDistance = computed(() =>
    Math.max(1, ...(this.overview()?.recent_sessions ?? []).map(item => item.metrics.path_distance_km)),
  );

  constructor() {
    void this.load();
  }

  async load(): Promise<void> {
    this.loading.set(true);
    this.error.set('');
    try {
      const overview = await this.service.getOverview();
      this.overview.set(overview);
      if (this.selectedDeliveryId() === null) {
        this.selectedDeliveryId.set(this.pendingAssignments()[0]?.delivery_id ?? null);
      }
      if (this.activePreviousSession() && !this.trackingSessionId()) {
        this.info.set('An earlier tracking session is still open. Stop it before starting another journey.');
      }
    } catch (error) {
      this.error.set(this.errorMessage(error, 'Movement analytics could not be loaded. Check that the Python service and databases are running.'));
    } finally {
      this.loading.set(false);
    }
  }

  async startTracking(): Promise<void> {
    const deliveryId = this.selectedDeliveryId();
    if (!deliveryId || this.starting() || this.trackingSessionId()) return;
    if (!navigator.geolocation) {
      this.error.set('This browser does not support GPS location.');
      return;
    }

    this.starting.set(true);
    this.error.set('');
    this.info.set('');
    try {
      const session = await this.service.startTracking(deliveryId);
      this.trackingSessionId.set(session.id);
      this.analysis.set(null);
      this.liveCoordinates.set([]);
      this.locationMessage.set('Requesting location permission…');
      this.lastPointSentAt = 0;
      this.watchId = navigator.geolocation.watchPosition(
        position => this.onLocation(position),
        error => this.onLocationError(error),
        { enableHighAccuracy: true, maximumAge: 5000, timeout: 15000 },
      );
      this.info.set('Tracking started. GPS is recorded only for this active delivery.');
    } catch (error) {
      this.error.set(this.errorMessage(error, 'Could not start movement tracking.'));
    } finally {
      this.starting.set(false);
    }
  }

  private onLocation(position: GeolocationPosition): void {
    const sessionId = this.trackingSessionId();
    if (!sessionId) return;
    if (position.coords.accuracy > 100) {
      this.locationMessage.set(`GPS accuracy is ${Math.round(position.coords.accuracy)} m. Waiting for a clearer reading…`);
      return;
    }
    const now = Date.now();
    if (now - this.lastPointSentAt < 10000) return;
    this.lastPointSentAt = now;
    this.liveCoordinates.update(points => [...points, [position.coords.longitude, position.coords.latitude]]);
    this.locationMessage.set('GPS signal active · recording movement securely');
    const payload = {
      latitude: position.coords.latitude,
      longitude: position.coords.longitude,
      accuracy_m: position.coords.accuracy,
      captured_at: new Date(position.timestamp).toISOString(),
      speed_mps: position.coords.speed,
      heading_deg: position.coords.heading,
    };
    this.pointQueue = this.pointQueue.then(() => this.service.recordPoint(sessionId, payload)).catch(error => {
      this.error.set(this.errorMessage(error, 'A GPS point could not be saved.'));
    });
  }

  private onLocationError(error: GeolocationPositionError): void {
    const messages: Record<number, string> = {
      1: 'Location permission was denied. Allow location access in your browser to track this delivery.',
      2: 'Your device could not determine a location. Move to an area with a clearer GPS signal.',
      3: 'GPS request timed out. Waiting for the next location update.',
    };
    this.locationMessage.set(messages[error.code] ?? 'GPS location is temporarily unavailable.');
  }

  async stopTracking(): Promise<void> {
    const sessionId = this.trackingSessionId() ?? this.activePreviousSession()?.id ?? null;
    if (!sessionId || this.stopping()) return;
    this.clearWatch();
    await this.pointQueue;
    this.stopping.set(true);
    this.error.set('');
    try {
      const result = await this.service.stopTracking(sessionId);
      this.analysis.set(result);
      this.trackingSessionId.set(null);
      this.locationMessage.set('Tracking stopped. Your journey analysis is ready.');
      this.info.set('Journey saved to PostgreSQL and Elasticsearch.');
      await this.load();
    } catch (error) {
      this.error.set(this.errorMessage(error, 'Could not stop the tracking session.'));
    } finally {
      this.stopping.set(false);
    }
  }

  async runAnalysis(): Promise<void> {
    if (this.analysing()) return;
    this.analysing.set(true);
    this.error.set('');
    this.info.set('');
    try {
      this.analysis.set(await this.service.analyse(this.selectedDays()));
      this.info.set('AI movement analysis completed and saved.');
    } catch (error) {
      this.error.set(this.errorMessage(error, 'Movement analysis could not be generated.'));
    } finally {
      this.analysing.set(false);
    }
  }

  selectDelivery(value: string): void {
    this.selectedDeliveryId.set(value ? Number(value) : null);
  }

  selectDays(value: string): void {
    const days = Number(value);
    if (days === 7 || days === 30 || days === 90) this.selectedDays.set(days);
  }

  sessionBarWidth(distance: number): number {
    return Math.max(4, Math.min(100, distance / this.maxSessionDistance() * 100));
  }

  formatMinutes(value: number): string {
    const hours = Math.floor(value / 60);
    const minutes = Math.round(value % 60);
    return hours ? `${hours}h ${minutes}m` : `${minutes}m`;
  }

  private errorMessage(error: unknown, fallback: string): string {
    return error instanceof HttpErrorResponse
      ? (error.error?.detail ?? error.error?.message ?? fallback)
      : fallback;
  }

  private clearWatch(): void {
    if (this.watchId !== null && navigator.geolocation) {
      navigator.geolocation.clearWatch(this.watchId);
      this.watchId = null;
    }
  }

  ngOnDestroy(): void {
    this.clearWatch();
    const sessionId = this.trackingSessionId();
    if (sessionId) void this.pointQueue.then(() => this.service.stopTracking(sessionId)).catch(() => undefined);
  }
}
