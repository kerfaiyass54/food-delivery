import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { ApiConfigService } from '../api-config.service';

export interface GeoJsonLineString {
  type: 'LineString';
  coordinates: [number, number][];
}

export interface MovementMetrics {
  point_count: number;
  path_distance_km: number;
  straight_distance_km: number;
  average_speed_kmh: number;
  max_speed_kmh: number;
  active_duration_minutes: number;
  idle_duration_minutes: number;
  stop_count: number;
  route_efficiency_pct: number;
  start?: { latitude: number; longitude: number };
  end?: { latitude: number; longitude: number };
}

export interface MovementAssignment {
  delivery_id: number;
  order_id: number;
  delivery_status: string;
  order_status: string;
  delivery_date: string;
  order_time: string;
  order_total: number;
  movement_sessions: number;
}

export interface MovementSessionSummary {
  id: string;
  delivery_id: number;
  started_at: string;
  ended_at: string | null;
  status: string;
  metrics: MovementMetrics;
  route: GeoJsonLineString | null;
}

export interface MovementOverview {
  delivery_man_id: number;
  assignment_count: number;
  active_assignments: number;
  completed_assignments: number;
  recorded_sessions: number;
  total_distance_km: number;
  average_speed_kmh: number;
  total_active_minutes: number;
  total_idle_minutes: number;
  total_stops: number;
  assignments: MovementAssignment[];
  recent_sessions: MovementSessionSummary[];
  latest_route: {
    session_id: string;
    delivery_id: number;
    geojson: GeoJsonLineString;
    metrics: MovementMetrics;
  } | null;
}

export interface MovementPointPayload {
  latitude: number;
  longitude: number;
  accuracy_m: number;
  captured_at: string;
  speed_mps: number | null;
  heading_deg: number | null;
}

export interface MovementAnalysis {
  analysis_id: string;
  delivery_man_id: number;
  created_at: string;
  period_start: string;
  period_end: string;
  metrics: MovementMetrics;
  anomalies: Array<{
    captured_at: string;
    type: string;
    speed_kmh: number;
    distance_m: number;
    model_score: number;
    severity: string;
    explanation: string;
  }>;
  insights: Array<{
    kind: string;
    title: string;
    detail: string;
    confidence: string;
  }>;
  route: GeoJsonLineString | null;
}

@Injectable({ providedIn: 'root' })
export class DeliveryMovementAnalyticsService {
  private readonly http = inject(HttpClient);
  private readonly config = inject(ApiConfigService);

  private async endpoint(): Promise<{ base: string; deliveryManId: number }> {
    const config = await this.config.get();
    return {
      base: (config.analyticsBaseUrl || 'http://localhost:8011/api/v1').replace(/\/$/, ''),
      deliveryManId: config.deliveryManId ?? 1,
    };
  }

  async getOverview(): Promise<MovementOverview> {
    const { base, deliveryManId } = await this.endpoint();
    return firstValueFrom(this.http.get<MovementOverview>(
      `${base}/delivery-men/${deliveryManId}/movement/overview`,
    ));
  }

  async startTracking(deliveryId: number): Promise<{ id: string; delivery_id: number; started_at: string; status: string }> {
    const { base, deliveryManId } = await this.endpoint();
    return firstValueFrom(this.http.post<{ id: string; delivery_id: number; started_at: string; status: string }>(
      `${base}/delivery-men/${deliveryManId}/tracking/sessions`,
      { delivery_id: deliveryId },
    ));
  }

  async recordPoint(sessionId: string, point: MovementPointPayload): Promise<{ accepted: boolean; reason?: string }> {
    const { base, deliveryManId } = await this.endpoint();
    return firstValueFrom(this.http.post<{ accepted: boolean; reason?: string }>(
      `${base}/delivery-men/${deliveryManId}/tracking/sessions/${sessionId}/points`,
      point,
    ));
  }

  async stopTracking(sessionId: string): Promise<MovementAnalysis & { session_id: string; delivery_id: number }> {
    const { base, deliveryManId } = await this.endpoint();
    return firstValueFrom(this.http.post<MovementAnalysis & { session_id: string; delivery_id: number }>(
      `${base}/delivery-men/${deliveryManId}/tracking/sessions/${sessionId}/stop`,
      {},
    ));
  }

  async analyse(days: number): Promise<MovementAnalysis> {
    const { base, deliveryManId } = await this.endpoint();
    return firstValueFrom(this.http.post<MovementAnalysis>(
      `${base}/delivery-men/${deliveryManId}/movement/analyse?days=${days}`,
      {},
    ));
  }
}
