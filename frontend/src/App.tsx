// ============================================================
// App.tsx — WAVEGUARD CSI & HMS Observatory
// Supports Live ESP32-S3 HMS Serial, Saved HMS Replay, & CSI Simulator
// ============================================================

import { useState, useEffect, useRef, useCallback } from 'react';

// Navigation & Layout components
import Sidebar from './components/Sidebar';
import Header from './components/Header';
import CommandCenter from './components/CommandCenter';

// Tab Views
import SignalObservatoryView from './components/Views/SignalObservatoryView';
import RoomMonitoringView from './components/Views/RoomMonitoringView';
import ActivityHistoryView from './components/Views/ActivityHistoryView';
import AnalyticsView from './components/Views/AnalyticsView';
import ClaudeAssistantView from './components/Views/ClaudeAssistantView';
import SystemSettingsView from './components/Views/SystemSettingsView';
import DocumentationView from './components/Views/DocumentationView';

// API & WebSocket
import { api } from './services/api';
import { useWaveGuardSocket } from './hooks/useWaveGuardSocket';

// Helpers & Types
import {
  buildOccupancyEntry,
  buildMovementEntry,
  buildEventRecordEntry,
  buildStartupEntry,
  MAX_ACTIVITY_ENTRIES,
  MAX_SIGNAL_POINTS,
} from './data/simulation';

import type {
  ActiveTab,
  OccupancyStatus,
  SignalDataPoint,
  DetectionPayload,
  ActivityEntry,
  SystemInfo,
  DetailedDetectionState,
} from './types/dashboard';

import type {
  SystemStatusResponse,
  DetectionCurrentResponse,
  SignalInfoResponse,
  SimulationMode,
  SourceSwitchRequest,
  MotionLabel,
  PresenceState,
} from './types/api';

import './App.css';

// ============================================================
// INITIAL VALUES
// ============================================================

const INITIAL_DETECTION: DetectionPayload = {
  occupancy: 'uncertain',
  motion: 'inactive',
  motion_state: 'UNKNOWN',
  presence_state: 'UNKNOWN',
  confidence: null,
  timestamp: new Date().toISOString(),
  is_simulated: true,
  data_source: 'simulated',
  details: null,
  presence: false,
  movement: false,
  signal: null,
  variance: null,
  state: 'uncertain',
};

const INITIAL_SYSTEM_INFO: SystemInfo = {
  backend_status: 'running',
  device_connection_status: 'simulated',
  data_source: 'simulated',
  detection_engine_status: 'active',
  uptime_seconds: 0,
  started_at: new Date().toISOString(),
  data_stale: false,
  last_packet_received_at: null,
  seconds_since_last_packet: null,
  backendConnected: false,
  latestHms: null,
};

// ============================================================
// DATA CONVERSION HELPERS
// ============================================================

function parseDetection(resp: DetectionCurrentResponse, currentRssi: number | null = null): DetectionPayload {
  const presence = resp.occupancy === 'occupied';
  const movement = resp.motion === 'active';

  let detailedState: DetailedDetectionState = 'empty';
  if (resp.occupancy === 'occupied') {
    detailedState = movement ? 'occupied_moving' : 'occupied_stationary';
  } else if (resp.occupancy === 'uncertain') {
    detailedState = 'uncertain';
  }

  const variance =
    resp.details?.smoothed_variance !== undefined ? Number(resp.details.smoothed_variance) : null;

  const motionLabel: MotionLabel =
    resp.motion_state ??
    (resp.motion === 'active' ? 'ACTIVE' : resp.motion === 'inactive' ? 'INACTIVE' : 'UNKNOWN');

  const presenceLabel: PresenceState =
    resp.presence_state ??
    (resp.occupancy === 'occupied' ? 'PRESENT' : resp.occupancy === 'empty' ? 'ABSENT' : 'UNKNOWN');

  return {
    occupancy: resp.occupancy,
    motion: resp.motion,
    motion_state: motionLabel,
    presence_state: presenceLabel,
    confidence: resp.confidence,
    timestamp: resp.timestamp,
    is_simulated: resp.is_simulated,
    data_source: resp.data_source || 'simulated',
    details: resp.details,
    presence,
    movement,
    signal: currentRssi,
    variance,
    state: detailedState,
  };
}

function parseSignalPoint(signal: SignalInfoResponse): SignalDataPoint {
  const date = new Date(signal.timestamp);
  const timeStr = !Number.isNaN(date.getTime())
    ? date.toLocaleTimeString('en-US', { hour12: false })
    : new Date().toLocaleTimeString('en-US', { hour12: false });

  const hms = signal.hms_telemetry ?? null;
  const csi = signal.csi_features ?? null;

  return {
    time: timeStr,
    timestamp: signal.timestamp,
    dataSource: signal.data_source,
    isSimulated: signal.is_simulated,
    packetRate: signal.packet_rate_hz,
    amplitude: csi ? csi.mean_amplitude : null,
    variance: csi ? csi.variance : null,
    dynamicRatio: csi ? csi.dynamic_ratio : null,
    subcarrierCount: csi ? csi.subcarrier_count : null,
    strength: signal.rssi ?? null,
    jitterValue: hms ? hms.jitter_value : null,
    wanderValue: hms ? hms.wander_value : null,
    smoothScaled: hms ? hms.smooth_scaled : null,
    enterLevelScaled: hms ? hms.enter_level_scaled : null,
    exitLevelScaled: hms ? hms.exit_level_scaled : null,
  };
}

// ============================================================
// MAIN APPLICATION COMPONENT
// ============================================================

export default function App() {
  const [activeTab, setActiveTab] = useState<ActiveTab>('command');
  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState(false);
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);

  const [isRunning, setIsRunning] = useState(true);
  const [isTransitioning, setIsTransitioning] = useState(false);
  const [occupancy, setOccupancy] = useState<OccupancyStatus>('uncertain');
  const [detection, setDetection] = useState<DetectionPayload>(INITIAL_DETECTION);
  const [signalHistory, setSignalHistory] = useState<SignalDataPoint[]>([]);
  const [activityLog, setActivityLog] = useState<ActivityEntry[]>(() => [buildStartupEntry()]);
  const [lastUpdated, setLastUpdated] = useState(() => new Date());
  const [systemInfo, setSystemInfo] = useState<SystemInfo>(INITIAL_SYSTEM_INFO);

  const previousOccupancy = useRef<OccupancyStatus>('uncertain');
  const previousMovement = useRef<boolean>(false);
  const latestRssiRef = useRef<number | null>(null);
  const lastSignalTimestampRef = useRef<string | null>(null);

  const handleSystemUpdate = useCallback((sys: SystemStatusResponse) => {
    setIsRunning(sys.detection_engine_status === 'active');
    setSystemInfo((prev) => ({
      ...prev,
      backend_status: sys.backend_status,
      device_connection_status: sys.device_connection_status,
      data_source: sys.data_source,
      detection_engine_status: sys.detection_engine_status,
      uptime_seconds: sys.uptime_seconds,
      started_at: sys.started_at,
      data_stale: sys.data_stale,
      last_packet_received_at: sys.last_packet_received_at,
      seconds_since_last_packet: sys.seconds_since_last_packet,
      serial_port: sys.serial_port,
      baudrate: sys.baudrate,
      replay_file: sys.replay_file,
      replay_speed: sys.replay_speed,
      replay_state: sys.replay_state,
      replay_index: sys.replay_index,
      replay_total: sys.replay_total,
      last_error: sys.last_error,
      backendConnected: true,
    }));
  }, []);

  const handleSignalUpdate = useCallback((sig: SignalInfoResponse) => {
    if (sig.rssi !== null && sig.rssi !== undefined) {
      latestRssiRef.current = sig.rssi;
    } else if (sig.hms_telemetry) {
      latestRssiRef.current = null;
    }

    if (sig.hms_telemetry) {
      setSystemInfo((prev) => ({
        ...prev,
        latestHms: sig.hms_telemetry,
      }));
    }

    // Avoid appending duplicate point if timestamp hasn't changed and no new packet arrived
    if (sig.timestamp && sig.timestamp === lastSignalTimestampRef.current) {
      return;
    }
    lastSignalTimestampRef.current = sig.timestamp;

    // Only record signal chart points once actual features or HMS telemetry are present
    if (sig.hms_telemetry || sig.csi_features) {
      const point = parseSignalPoint(sig);
      setSignalHistory((prev) => [...prev, point].slice(-MAX_SIGNAL_POINTS));
    }
    setLastUpdated(new Date());
  }, []);

  const handleDetectionUpdate = useCallback((det: DetectionCurrentResponse) => {
    const parsed = parseDetection(det, latestRssiRef.current);
    setOccupancy(parsed.occupancy);
    setDetection(parsed);

    if (parsed.occupancy !== previousOccupancy.current && parsed.occupancy !== 'uncertain') {
      setActivityLog((prev) =>
        [buildOccupancyEntry(parsed.occupancy), ...prev].slice(0, MAX_ACTIVITY_ENTRIES)
      );
    }
    previousOccupancy.current = parsed.occupancy;

    if (parsed.movement !== previousMovement.current) {
      setActivityLog((prev) =>
        [buildMovementEntry(parsed.movement), ...prev].slice(0, MAX_ACTIVITY_ENTRIES)
      );
      previousMovement.current = parsed.movement;
    }

    setLastUpdated(new Date());
  }, []);

  // Always keep WebSocket open so user sees live updates, stale alerts, and replay start/stop
  const { isConnected } = useWaveGuardSocket({
    enabled: true,
    onInitialState: (data) => {
      if (data.system) handleSystemUpdate(data.system);
      if (data.signal) handleSignalUpdate(data.signal);
      if (data.detection) handleDetectionUpdate(data.detection);
    },
    onLiveUpdate: (data) => {
      if (data.system) handleSystemUpdate(data.system);
      if (data.signal) handleSignalUpdate(data.signal);
      if (data.detection) handleDetectionUpdate(data.detection);
    },
    onEvent: (event) => {
      const entry = buildEventRecordEntry(event);
      setActivityLog((prev) => {
        if (prev.some((existing) => existing.id === entry.id)) return prev;
        return [entry, ...prev].slice(0, MAX_ACTIVITY_ENTRIES);
      });
    },
  });

  useEffect(() => {
    setSystemInfo((prev) => ({
      ...prev,
      backendConnected: isConnected,
    }));
  }, [isConnected]);

  const fetchRestSnapshot = useCallback(async () => {
    try {
      const [sys, det, sig, eventsResp] = await Promise.allSettled([
        api.getSystemStatus(),
        api.getCurrentDetection(),
        api.getLatestSignal(),
        api.getEvents(25),
      ]);

      if (sys.status === 'fulfilled') handleSystemUpdate(sys.value);
      if (sig.status === 'fulfilled') handleSignalUpdate(sig.value);
      if (det.status === 'fulfilled') handleDetectionUpdate(det.value);
      if (eventsResp.status === 'fulfilled' && eventsResp.value.events.length > 0) {
        const mappedEntries = eventsResp.value.events.map(buildEventRecordEntry);
        setActivityLog((prev) => {
          const ids = new Set(prev.map((e) => e.id));
          const newOnes = mappedEntries.filter((e) => !ids.has(e.id));
          return [...newOnes, ...prev].slice(0, MAX_ACTIVITY_ENTRIES);
        });
      }
    } catch {
      setSystemInfo((prev) => ({ ...prev, backendConnected: false }));
    }
  }, [handleSystemUpdate, handleSignalUpdate, handleDetectionUpdate]);

  useEffect(() => {
    fetchRestSnapshot();
  }, [fetchRestSnapshot]);

  // Fallback poller only when WebSocket is disconnected
  useEffect(() => {
    if (isConnected) return;
    const interval = setInterval(() => {
      fetchRestSnapshot();
    }, 3000);
    return () => clearInterval(interval);
  }, [isConnected, fetchRestSnapshot]);

  const handleStartSystem = useCallback(async () => {
    setIsTransitioning(true);
    try {
      await api.startSystem();
      await fetchRestSnapshot();
    } finally {
      setIsTransitioning(false);
    }
  }, [fetchRestSnapshot]);

  const handleStopSystem = useCallback(async () => {
    setIsTransitioning(true);
    try {
      await api.stopSystem();
      await fetchRestSnapshot();
    } finally {
      setIsTransitioning(false);
    }
  }, [fetchRestSnapshot]);

  const handleToggleRunning = useCallback(async () => {
    if (isRunning) {
      await handleStopSystem();
    } else {
      await handleStartSystem();
    }
  }, [isRunning, handleStartSystem, handleStopSystem]);

  const handleSwitchSource = useCallback(
    async (req: SourceSwitchRequest) => {
      setIsTransitioning(true);
      try {
        setSignalHistory([]);
        lastSignalTimestampRef.current = null;
        setSystemInfo((prev) => ({ ...prev, latestHms: null }));
        await api.switchSource(req);
        await fetchRestSnapshot();
      } finally {
        setIsTransitioning(false);
      }
    },
    [fetchRestSnapshot]
  );

  const handleToggleSidebar = useCallback(() => {
    if (window.innerWidth <= 900) {
      setIsMobileSidebarOpen((prev) => !prev);
    } else {
      setIsSidebarCollapsed((prev) => !prev);
    }
  }, []);

  const handleForceState = useCallback(
    async (mode: SimulationMode) => {
      try {
        await api.setSimulationScenario(mode);
        const det = await api.getCurrentDetection();
        handleDetectionUpdate(det);
      } catch (err) {
        console.error('Failed to switch simulation scenario:', err);
      }
    },
    [handleDetectionUpdate]
  );

  const renderActiveView = () => {
    switch (activeTab) {
      case 'command':
        return (
          <CommandCenter
            occupancy={occupancy}
            detection={detection}
            signalHistory={signalHistory}
            system={systemInfo}
            isRunning={isRunning}
            isTransitioning={isTransitioning}
            onStart={handleStartSystem}
            onStop={handleStopSystem}
            onSwitchSource={handleSwitchSource}
            onForceState={handleForceState}
          />
        );

      case 'observatory':
        return <SignalObservatoryView signalHistory={signalHistory} system={systemInfo} />;

      case 'monitoring':
        return (
          <RoomMonitoringView
            occupancy={occupancy}
            detection={detection}
            lastUpdated={lastUpdated}
            system={systemInfo}
            onForceState={handleForceState}
          />
        );

      case 'history':
        return <ActivityHistoryView entries={activityLog} />;

      case 'analytics':
        return <AnalyticsView signalHistory={signalHistory} system={systemInfo} />;

      case 'assistant':
        return <ClaudeAssistantView />;

      case 'settings':
        return (
          <SystemSettingsView
            system={systemInfo}
            isRunning={isRunning}
            isTransitioning={isTransitioning}
            onStart={handleStartSystem}
            onStop={handleStopSystem}
            onSwitchSource={handleSwitchSource}
          />
        );

      case 'docs':
        return <DocumentationView />;

      default:
        return null;
    }
  };

  return (
    <div className="app-layout">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        isOpenMobile={isMobileSidebarOpen}
        onCloseMobile={() => setIsMobileSidebarOpen(false)}
        isCollapsed={isSidebarCollapsed}
        onToggleCollapse={handleToggleSidebar}
        dataSource={systemInfo.data_source}
        isOnline={systemInfo.backendConnected}
        dataStale={systemInfo.data_stale}
      />

      <div className="main-viewport">
        <Header
          activeTab={activeTab}
          isRunning={isRunning}
          isTransitioning={isTransitioning}
          onToggleSimulation={handleToggleRunning}
          onToggleSidebar={handleToggleSidebar}
          isSidebarCollapsed={isSidebarCollapsed}
          system={systemInfo}
        />

        <main className="view-content" role="main">
          {renderActiveView()}
        </main>
      </div>
    </div>
  );
}
