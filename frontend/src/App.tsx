// ============================================================
// App.tsx — WAVEGUARD CSI Observatory
// Backend-Integrated Version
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

// Activity helpers
import {
  buildOccupancyEntry,
  buildMovementEntry,
  buildStartupEntry,
  MAX_ACTIVITY_ENTRIES,
  MAX_SIGNAL_POINTS,
} from './data/simulation';

// Type imports
import type {
  ActiveTab,
  OccupancyStatus,
  SignalDataPoint,
  DetectionPayload,
  ActivityEntry,
  SystemInfo,
  DetailedDetectionState,
} from './types/dashboard';

import './App.css';

// ============================================================
// CONFIGURATION
// ============================================================

const API_INTERVAL_MS = 1400;

// ============================================================
// INITIAL VALUES
// ============================================================

const INITIAL_DETECTION: DetectionPayload = {
  presence: false,
  movement: false,
  confidence: 0,
  mode: 'demo',
  signal: 0,
  state: 'EMPTY',
  variance: 0,
};

const INITIAL_SYSTEM_INFO: SystemInfo = {
  appStatus: 'OFFLINE',
  operatingMode: 'DEMO',
  esp32Connected: false,
  backendConnected: false,
  dataSource: 'SIMULATED',
};

// ============================================================
// MAIN APPLICATION
// ============================================================

export default function App() {

  // ----------------------------------------------------------
  // Navigation states
  // ----------------------------------------------------------

  const [activeTab, setActiveTab] = useState<ActiveTab>('command');

  const [isMobileSidebarOpen, setIsMobileSidebarOpen] =
    useState(false);

  const [isSidebarCollapsed, setIsSidebarCollapsed] =
    useState(false);

  // ----------------------------------------------------------
  // Backend connection and dashboard states
  // ----------------------------------------------------------

  const [isRunning, setIsRunning] = useState(true);

  const [occupancy, setOccupancy] =
    useState<OccupancyStatus>('EMPTY');

  const [detection, setDetection] =
    useState<DetectionPayload>(INITIAL_DETECTION);

  const [signalHistory, setSignalHistory] =
    useState<SignalDataPoint[]>([]);

  const [activityLog, setActivityLog] =
    useState<ActivityEntry[]>([buildStartupEntry()]);

  const [lastUpdated, setLastUpdated] =
    useState(new Date());

  const [systemInfo, setSystemInfo] =
    useState<SystemInfo>(INITIAL_SYSTEM_INFO);

  // ----------------------------------------------------------
  // References for activity tracking
  // ----------------------------------------------------------

  const previousOccupancy =
    useRef<OccupancyStatus>('EMPTY');

  const previousMovement = useRef(false);

  // ==========================================================
  // BACKEND API INTEGRATION
  // ==========================================================

  const fetchBackendData = useCallback(async () => {

    try {

      // Request data from all three backend endpoints.

      const [
        detectionResponse,
        waveformResponse,
        statusResponse,
      ] = await Promise.all([

        fetch('/api/v1/detection'),

        fetch('/api/v1/csi/waveform'),

        fetch('/api/v1/status'),

      ]);

      // Check API responses.

      if (
        !detectionResponse.ok ||
        !waveformResponse.ok ||
        !statusResponse.ok
      ) {
        throw new Error('Backend API request failed');
      }

      // Convert responses into JSON.

      const detectionData = await detectionResponse.json();

      const waveformData = await waveformResponse.json();

      const statusData = await statusResponse.json();

      // ------------------------------------------------------
      // 1. DETECTION DATA
      // ------------------------------------------------------

      const backendState: DetailedDetectionState =
        detectionData.state || 'EMPTY';

      const newOccupancy: OccupancyStatus =
        backendState === 'EMPTY'
          ? 'EMPTY'
          : 'OCCUPIED';

      const newDetection: DetectionPayload = {

        presence: detectionData.presence,

        movement: detectionData.movement,

        confidence: detectionData.confidence,

        mode: 'demo',

        signal: waveformData.rssi,

        state: backendState,

        variance: detectionData.mean_variance,

      };

      // ------------------------------------------------------
      // 2. WAVEFORM DATA
      // ------------------------------------------------------

      const amplitudes: number[] =
        waveformData.amplitudes || [];

      const maxAmplitude = Math.max(...amplitudes, 1);

      const currentTime = new Date().toLocaleTimeString(
        'en-US',
        { hour12: false }
      );

      const newSignalPoints: SignalDataPoint[] =
        amplitudes.map((value: number) => ({

          time: currentTime,

          rawAmplitude: value,

          // Normalize raw CSI amplitude for dashboard chart.

          amplitude:
            0.2 + (value / maxAmplitude) * 0.65,

          strength: waveformData.rssi,

        }));

      // ------------------------------------------------------
      // 3. UPDATE DASHBOARD STATES
      // ------------------------------------------------------

      setOccupancy(newOccupancy);

      setDetection(newDetection);

      setSignalHistory((previous) => {

        const updated = [
          ...previous,
          ...newSignalPoints,
        ];

        return updated.slice(-MAX_SIGNAL_POINTS);

      });

      // ------------------------------------------------------
      // 4. UPDATE SYSTEM STATUS
      // ------------------------------------------------------

      setSystemInfo({

        appStatus: statusData.appStatus || 'ONLINE',

        operatingMode: statusData.operatingMode || 'DEMO',

        esp32Connected:
          statusData.esp32Connected ?? false,

        backendConnected: true,

        dataSource: 'SIMULATED',

      });

      // ------------------------------------------------------
      // 5. ACTIVITY HISTORY
      // ------------------------------------------------------

      setActivityLog((previous) => {

        const entries = [...previous];

        // Record occupancy changes.

        if (
          newOccupancy !== previousOccupancy.current
        ) {

          entries.unshift(
            buildOccupancyEntry(newOccupancy)
          );

        }

        // Record movement changes.

        if (
          newDetection.movement !== previousMovement.current
        ) {

          entries.unshift(
            buildMovementEntry(newDetection.movement)
          );

        }

        return entries.slice(0, MAX_ACTIVITY_ENTRIES);

      });

      previousOccupancy.current = newOccupancy;

      previousMovement.current = newDetection.movement;

      setLastUpdated(new Date());

    } catch (error) {

      console.error(
        'WaveGuard backend connection error:',
        error
      );

      setSystemInfo((previous) => ({

        ...previous,

        appStatus: 'OFFLINE',

        backendConnected: false,

      }));

    }

  }, []);

  // ==========================================================
  // AUTOMATIC BACKEND POLLING
  // ==========================================================

  useEffect(() => {

    if (!isRunning) return;

    // Initial API request.

    fetchBackendData();

    // Repeat API requests every 1.4 seconds.

    const intervalId = window.setInterval(
      fetchBackendData,
      API_INTERVAL_MS
    );

    return () => {

      window.clearInterval(intervalId);

    };

  }, [isRunning, fetchBackendData]);

  // ==========================================================
  // HEADER CONTROLS
  // ==========================================================

  const handleToggleSimulation = useCallback(() => {

    setIsRunning((previous) => !previous);

  }, []);

  const handleToggleSidebar = useCallback(() => {

    if (window.innerWidth <= 900) {

      setIsMobileSidebarOpen((previous) => !previous);

    } else {

      setIsSidebarCollapsed((previous) => !previous);

    }

  }, []);

  // ==========================================================
  // MANUAL OCCUPANCY CONTROL
  // ==========================================================

  const handleForceState = useCallback(
    async (state: OccupancyStatus) => {

      // UNCERTAIN is not supported by the current backend.

      if (state === 'UNCERTAIN') {

        alert(
          'UNCERTAIN state is not currently supported by the backend.'
        );

        return;

      }

      // Convert frontend occupancy into backend state.

      const backendState =
        state === 'EMPTY'
          ? 'EMPTY'
          : 'OCCUPIED_STATIONARY';

      try {

        const response = await fetch(
          '/api/v1/simulation/state',
          {

            method: 'POST',

            headers: {

              'Content-Type': 'application/json',

            },

            body: JSON.stringify({

              state: backendState,

            }),

          }
        );

        if (!response.ok) {

          throw new Error(
            'Backend rejected manual state update'
          );

        }

        // Update local occupancy display.

        setOccupancy(state);

        previousOccupancy.current = state;

        // Record manual override.

        setActivityLog((previous) => {

          const entry = buildOccupancyEntry(state);

          entry.event =
            entry.event + ' [MANUAL OVERRIDE]';

          return [
            entry,
            ...previous,
          ].slice(0, MAX_ACTIVITY_ENTRIES);

        });

        setLastUpdated(new Date());

        // Refresh data from backend.

        await fetchBackendData();

      } catch (error) {

        console.error(
          'Manual state update failed:',
          error
        );

        alert(
          'Could not update backend state. Check the Python server.'
        );

      }

    },
    [fetchBackendData]
  );

  // ==========================================================
  // VIEW DISPATCHER
  // ==========================================================

  const renderActiveView = () => {

    switch (activeTab) {

      case 'command':

        return (

          <CommandCenter

            occupancy={occupancy}

            detection={detection}

            signalHistory={signalHistory}

            isRunning={isRunning}

            onForceState={handleForceState}

          />

        );

      case 'observatory':

        return (

          <SignalObservatoryView
            signalHistory={signalHistory}
          />

        );

      case 'monitoring':

        return (

          <RoomMonitoringView

            occupancy={occupancy}

            detection={detection}

            lastUpdated={lastUpdated}

            onForceState={handleForceState}

          />

        );

      case 'history':

        return (

          <ActivityHistoryView
            entries={activityLog}
          />

        );

      case 'analytics':

        return (

          <AnalyticsView
            signalHistory={signalHistory}
          />

        );

      case 'assistant':

        return <ClaudeAssistantView />;

      case 'settings':

        return (

          <SystemSettingsView
            system={systemInfo}
          />

        );

      case 'docs':

        return <DocumentationView />;

      default:

        return (

          <CommandCenter

            occupancy={occupancy}

            detection={detection}

            signalHistory={signalHistory}

            isRunning={isRunning}

            onForceState={handleForceState}

          />

        );

    }

  };

  // ==========================================================
  // MAIN APPLICATION LAYOUT
  // ==========================================================

  return (

    <div className="app-layout">

      {/* LEFT SIDEBAR */}

      <Sidebar

        activeTab={activeTab}

        onSelectTab={setActiveTab}

        isOpenMobile={isMobileSidebarOpen}

        onCloseMobile={() =>
          setIsMobileSidebarOpen(false)
        }

        isCollapsed={isSidebarCollapsed}

        onToggleCollapse={handleToggleSidebar}

        isSimulated={true}

      />

      {/* MAIN VIEWPORT */}

      <div className="main-viewport">

        {/* HEADER */}

        <Header

          activeTab={activeTab}

          isRunning={isRunning}

          onToggleSimulation={handleToggleSimulation}

          onToggleSidebar={handleToggleSidebar}

          isSidebarCollapsed={isSidebarCollapsed}

        />

        {/* ACTIVE VIEW */}

        <main
          className="view-content"
          role="main"
        >

          {renderActiveView()}

        </main>

      </div>

    </div>

  );

}