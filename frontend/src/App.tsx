// ============================================================
// App.tsx — WAVEGUARD CSI Observatory Root Layout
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

// Data / simulation imports
import {
  generateSignalPoint,
  generateDetectionPayload,
  maybeTransitionOccupancy,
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
} from './types/dashboard';

import './App.css';

const SYSTEM_INFO: SystemInfo = {
  appStatus: 'ONLINE',
  operatingMode: 'DEMO',
  esp32Connected: false,     // Always honest: physical hardware is not connected
  backendConnected: true,
  dataSource: 'SIMULATED',
};

const TICK_INTERVAL_MS = 1400;

export default function App() {
  const [activeTab, setActiveTab] = useState<ActiveTab>('command');
  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState(false);
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
  const [isRunning, setIsRunning] = useState(true);

  const [occupancy, setOccupancy] = useState<OccupancyStatus>('OCCUPIED');
  const [detection, setDetection] = useState<DetectionPayload>({
    presence: true,
    movement: false,
    confidence: 0.94,
    mode: 'demo',
    signal: -50.5,
    state: 'OCCUPIED_STATIONARY',
    variance: 0.42,
  });

  const [signalHistory, setSignalHistory] = useState<SignalDataPoint[]>(() => {
    // Seed initial points for immediate smooth visual curve
    const pts: SignalDataPoint[] = [];
    const now = Date.now();
    for (let i = 24; i >= 0; i--) {
      const d = new Date(now - i * 1500);
      const timeStr = d.toLocaleTimeString('en-US', { hour12: false });
      const wave = Math.sin(i * 0.28) * 0.12;
      pts.push({
        time: timeStr,
        amplitude: parseFloat((0.48 + wave).toFixed(3)),
        strength: parseFloat((-50.5 + Math.sin(i * 0.1) * 1.5).toFixed(1)),
      });
    }
    return pts;
  });

  const [activityLog, setActivityLog] = useState<ActivityEntry[]>([
    buildStartupEntry(),
  ]);
  const [lastUpdated, setLastUpdated] = useState(new Date());

  const occupancyRef = useRef(occupancy);
  const detectionRef = useRef(detection);
  const isRunningRef = useRef(isRunning);

  useEffect(() => { occupancyRef.current = occupancy; }, [occupancy]);
  useEffect(() => { detectionRef.current = detection; }, [detection]);
  useEffect(() => { isRunningRef.current = isRunning; }, [isRunning]);

  // Main Simulation Loop
  useEffect(() => {
    const tick = () => {
      if (!isRunningRef.current) return;

      const prevOccupancy = occupancyRef.current;
      const prevDetection = detectionRef.current;

      const newOccupancy = maybeTransitionOccupancy(prevOccupancy);
      const newDetection = generateDetectionPayload(newOccupancy, prevDetection.confidence);

      setSignalHistory((prev) => {
        const latestAmp = prev.length > 0 ? prev[prev.length - 1].amplitude : 0.48;
        const newPoint = generateSignalPoint(newOccupancy, latestAmp);
        const updated = [...prev, newPoint];
        return updated.length > MAX_SIGNAL_POINTS
          ? updated.slice(updated.length - MAX_SIGNAL_POINTS)
          : updated;
      });

      setActivityLog((prev) => {
        const entries = [...prev];
        if (newOccupancy !== prevOccupancy) {
          entries.unshift(buildOccupancyEntry(newOccupancy));
        }
        if (newDetection.movement !== prevDetection.movement) {
          entries.unshift(buildMovementEntry(newDetection.movement));
        }
        return entries.slice(0, MAX_ACTIVITY_ENTRIES);
      });

      setOccupancy(newOccupancy);
      setDetection(newDetection);
      setLastUpdated(new Date());
    };

    const intervalId = setInterval(tick, TICK_INTERVAL_MS);
    return () => clearInterval(intervalId);
  }, []);

  const handleToggleSimulation = useCallback(() => {
    setIsRunning((prev) => !prev);
  }, []);

  const handleToggleSidebar = useCallback(() => {
    if (typeof window !== 'undefined' && window.innerWidth <= 900) {
      setIsMobileSidebarOpen((prev) => !prev);
    } else {
      setIsSidebarCollapsed((prev) => !prev);
    }
  }, []);

  const handleForceState = useCallback((state: OccupancyStatus) => {
    setOccupancy(state);
    setActivityLog((prev) => {
      const entry = buildOccupancyEntry(state);
      entry.event = entry.event.replace('—', '— [MANUAL OVERRIDE]');
      return [entry, ...prev].slice(0, MAX_ACTIVITY_ENTRIES);
    });
    setLastUpdated(new Date());
  }, []);

  // View dispatcher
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
        return <SignalObservatoryView signalHistory={signalHistory} />;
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
        return <ActivityHistoryView entries={activityLog} />;
      case 'analytics':
        return <AnalyticsView signalHistory={signalHistory} />;
      case 'assistant':
        return <ClaudeAssistantView />;
      case 'settings':
        return <SystemSettingsView system={SYSTEM_INFO} />;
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

  return (
    <div className="app-layout">
      {/* 1. Left Sidebar Navigation */}
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        isOpenMobile={isMobileSidebarOpen}
        onCloseMobile={() => setIsMobileSidebarOpen(false)}
        isCollapsed={isSidebarCollapsed}
        onToggleCollapse={handleToggleSidebar}
        isSimulated={true}
      />

      {/* 2. Main Viewport Container */}
      <div className="main-viewport">
        {/* Top Header Bar */}
        <Header
          activeTab={activeTab}
          isRunning={isRunning}
          onToggleSimulation={handleToggleSimulation}
          onToggleSidebar={handleToggleSidebar}
          isSidebarCollapsed={isSidebarCollapsed}
        />

        {/* Dynamic View Content */}
        <main className="view-content" role="main">
          {renderActiveView()}
        </main>
      </div>
    </div>
  );
}
