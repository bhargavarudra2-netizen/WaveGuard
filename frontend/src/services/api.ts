// ============================================================
// services/api.ts — WAVEGUARD Frontend REST API Client
// Source of truth: backend/API_CONTRACT.md
// ============================================================

import type {
  SystemStatusResponse,
  DetectionCurrentResponse,
  DetectionHistoryResponse,
  SignalInfoResponse,
  EventsResponse,
  DeviceInfoResponse,
  ModelMetricsResponse,
  SystemControlResponse,
  SimulationMode,
  SimulationScenarioResponse,
  SourceSwitchRequest,
  SourceSwitchResponse,
  SerialPortsResponse,
  ReplayFilesResponse,
} from '../types/api';

const API_BASE = '/api/v1';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${path}`;
  const response = await fetch(url, {
    ...options,
    headers: {
      Accept: 'application/json',
      ...options?.headers,
    },
  });

  if (!response.ok) {
    let errorDetail = `HTTP ${response.status} ${response.statusText}`;
    try {
      const errorJson = await response.json();
      if (errorJson.detail) {
        errorDetail =
          typeof errorJson.detail === 'string'
            ? errorJson.detail
            : JSON.stringify(errorJson.detail);
      }
    } catch {
      // Non-JSON error
    }
    throw new Error(errorDetail);
  }

  return response.json() as Promise<T>;
}

export const api = {
  /** GET /api/v1/system/status */
  getSystemStatus(): Promise<SystemStatusResponse> {
    return request<SystemStatusResponse>('/system/status');
  },

  /** GET /api/v1/detection/current */
  getCurrentDetection(): Promise<DetectionCurrentResponse> {
    return request<DetectionCurrentResponse>('/detection/current');
  },

  /** GET /api/v1/detection/history */
  getDetectionHistory(limit = 50): Promise<DetectionHistoryResponse> {
    return request<DetectionHistoryResponse>(`/detection/history?limit=${limit}`);
  },

  /** GET /api/v1/signal/latest */
  getLatestSignal(): Promise<SignalInfoResponse> {
    return request<SignalInfoResponse>('/signal/latest');
  },

  /** GET /api/v1/events */
  getEvents(limit = 50): Promise<EventsResponse> {
    return request<EventsResponse>(`/events?limit=${limit}`);
  },

  /** GET /api/v1/device/info */
  getDeviceInfo(): Promise<DeviceInfoResponse> {
    return request<DeviceInfoResponse>('/device/info');
  },

  /** GET /api/v1/device/ports */
  getSerialPorts(): Promise<SerialPortsResponse> {
    return request<SerialPortsResponse>('/device/ports');
  },

  /** GET /api/v1/model/metrics */
  getModelMetrics(): Promise<ModelMetricsResponse> {
    return request<ModelMetricsResponse>('/model/metrics');
  },

  /** POST /api/v1/system/start */
  startSystem(): Promise<SystemControlResponse> {
    return request<SystemControlResponse>('/system/start', {
      method: 'POST',
    });
  },

  /** POST /api/v1/system/stop */
  stopSystem(): Promise<SystemControlResponse> {
    return request<SystemControlResponse>('/system/stop', {
      method: 'POST',
    });
  },

  /** POST /api/v1/system/simulation/scenario?mode=... */
  setSimulationScenario(mode: SimulationMode): Promise<SimulationScenarioResponse> {
    return request<SimulationScenarioResponse>(
      `/system/simulation/scenario?mode=${encodeURIComponent(mode)}`,
      { method: 'POST' }
    );
  },

  /** POST /api/v1/system/source */
  switchSource(payload: SourceSwitchRequest): Promise<SourceSwitchResponse> {
    return request<SourceSwitchResponse>('/system/source', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(payload),
    });
  },

  /** GET /api/v1/system/replay/files */
  getReplayFiles(): Promise<ReplayFilesResponse> {
    return request<ReplayFilesResponse>('/system/replay/files');
  },
};
