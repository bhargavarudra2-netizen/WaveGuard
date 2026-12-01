// ============================================================
// SourceControlsBar.tsx — Source Mode & Acquisition Controls
// Supports Hardware (ESP32-S3 Serial), Replay (Saved HMS Log), and Simulator
// ============================================================

import { useState, useEffect } from 'react';
import { api } from '../services/api';
import type { SystemInfo } from '../types/dashboard';
import type {
  DataSourceType,
  SerialPortInfo,
  ReplayFileInfo,
  SourceSwitchRequest,
} from '../types/api';

interface SourceControlsBarProps {
  system: SystemInfo;
  isRunning: boolean;
  isTransitioning: boolean;
  onStart: () => void;
  onStop: () => void;
  onSwitchSource: (req: SourceSwitchRequest) => Promise<void>;
}

export default function SourceControlsBar({
  system,
  isRunning,
  isTransitioning,
  onStart,
  onStop,
  onSwitchSource,
}: SourceControlsBarProps) {
  const [selectedMode, setSelectedMode] = useState<DataSourceType>(system.data_source);
  const [serialPort, setSerialPort] = useState<string>(system.serial_port || '');
  const [baudrate, setBaudrate] = useState<number>(system.baudrate || 921600);
  const [replayFile, setReplayFile] = useState<string>(system.replay_file || '');
  const [replaySpeed, setReplaySpeed] = useState<number>(system.replay_speed || 1.0);
  const [replayLoop, setReplayLoop] = useState<boolean>(false);

  const [availablePorts, setAvailablePorts] = useState<SerialPortInfo[]>([]);
  const [availableFiles, setAvailableFiles] = useState<ReplayFileInfo[]>([]);
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    setSelectedMode(system.data_source);
    if (system.serial_port) setSerialPort(system.serial_port);
    if (system.replay_file) setReplayFile(system.replay_file);
  }, [system.data_source, system.serial_port, system.replay_file]);

  const refreshOptions = async () => {
    try {
      const [portsResp, filesResp] = await Promise.allSettled([
        api.getSerialPorts(),
        api.getReplayFiles(),
      ]);
      if (portsResp.status === 'fulfilled') {
        setAvailablePorts(portsResp.value.ports);
      }
      if (filesResp.status === 'fulfilled') {
        setAvailableFiles(filesResp.value.files);
        if (!replayFile && filesResp.value.files.length > 0) {
          setReplayFile(filesResp.value.files[0].path);
        }
      }
    } catch {
      // ignore discovery errors
    }
  };

  useEffect(() => {
    refreshOptions();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleApplySource = async () => {
    setActionError(null);
    try {
      if (selectedMode === 'hardware') {
        if (!serialPort.trim()) {
          setActionError('Select or enter a COM port before connecting hardware.');
          return;
        }
        await onSwitchSource({
          source: 'hardware',
          serial_port: serialPort.trim(),
          baudrate,
          auto_start: true,
        });
      } else if (selectedMode === 'replay') {
        if (!replayFile.trim()) {
          setActionError('Select or enter an HMS log file path for replay.');
          return;
        }
        await onSwitchSource({
          source: 'replay',
          replay_file: replayFile.trim(),
          replay_speed: replaySpeed,
          replay_loop: replayLoop,
          auto_start: true,
        });
      } else {
        await onSwitchSource({
          source: 'simulated',
          auto_start: true,
        });
      }
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Failed to switch source');
    }
  };

  const hardwareNoPortMsg =
    system.data_source === 'hardware' && system.device_connection_status === 'disconnected'
      ? system.last_error || 'No hardware connected on configured serial port.'
      : null;

  return (
    <div className="source-controls-bar" style={{
      background: 'var(--surface)',
      border: '1px solid var(--border)',
      borderRadius: 'var(--radius)',
      padding: '8px 12px',
      marginBottom: '10px',
      display: 'flex',
      flexDirection: 'column',
      gap: '8px',
      flexShrink: 0,
    }}>
      <div style={{
        display: 'flex',
        flexWrap: 'wrap',
        alignItems: 'center',
        justifyContent: 'space-between',
        gap: '10px',
      }}>
        {/* Mode Tabs */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <span style={{ fontSize: '10px', color: 'var(--muted)', fontWeight: 700, letterSpacing: '0.06em', marginRight: '4px' }}>
            SOURCE:
          </span>
          {(['replay', 'hardware', 'simulated'] as DataSourceType[]).map((mode) => (
            <button
              key={mode}
              type="button"
              disabled={isTransitioning}
              onClick={() => {
                setActionError(null);
                setSelectedMode(mode);
              }}
              className={`chip ${selectedMode === mode ? 'chip--selected' : ''}`}
              style={{
                padding: '4px 10px',
                fontSize: '11px',
                textTransform: 'uppercase',
                cursor: isTransitioning ? 'not-allowed' : 'pointer',
              }}
            >
              {mode === 'hardware' ? 'Hardware (Serial)' : mode === 'replay' ? 'Replay (HMS Log)' : 'Simulator'}
            </button>
          ))}
        </div>

        {/* Mode-specific parameters */}
        <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '8px', flex: 1, justifyContent: 'flex-end' }}>
          {selectedMode === 'hardware' && (
            <>
              <select
                aria-label="Serial COM port"
                disabled={isTransitioning}
                value={serialPort}
                onChange={(e) => setSerialPort(e.target.value)}
                style={{
                  background: '#0B1014',
                  color: 'var(--text)',
                  border: '1px solid var(--border)',
                  borderRadius: '2px',
                  padding: '4px 8px',
                  fontSize: '11px',
                  fontFamily: 'var(--font-mono)',
                }}
              >
                <option value="">-- Select COM port --</option>
                {availablePorts.map((p) => (
                  <option key={p.device} value={p.device}>
                    {p.device} {p.description ? `(${p.description.slice(0, 28)})` : ''}
                  </option>
                ))}
              </select>
              <input
                type="text"
                aria-label="Custom COM port"
                disabled={isTransitioning}
                placeholder="e.g. COM9"
                value={serialPort}
                onChange={(e) => setSerialPort(e.target.value)}
                style={{
                  width: '84px',
                  background: '#0B1014',
                  color: 'var(--text)',
                  border: '1px solid var(--border)',
                  borderRadius: '2px',
                  padding: '4px 8px',
                  fontSize: '11px',
                  fontFamily: 'var(--font-mono)',
                }}
              />
              <input
                type="number"
                aria-label="Baud rate"
                disabled={isTransitioning}
                value={baudrate}
                onChange={(e) => setBaudrate(Number(e.target.value) || 921600)}
                style={{
                  width: '78px',
                  background: '#0B1014',
                  color: 'var(--text)',
                  border: '1px solid var(--border)',
                  borderRadius: '2px',
                  padding: '4px 8px',
                  fontSize: '11px',
                  fontFamily: 'var(--font-mono)',
                }}
                title="Serial baud rate (firmware default: 921600)"
              />
              <button
                type="button"
                className="chip"
                disabled={isTransitioning}
                onClick={refreshOptions}
                title="Refresh serial port list"
                style={{ padding: '4px 8px', fontSize: '11px' }}
              >
                ↻
              </button>
            </>
          )}

          {selectedMode === 'replay' && (
            <>
              <select
                aria-label="Saved HMS replay log"
                disabled={isTransitioning}
                value={replayFile}
                onChange={(e) => setReplayFile(e.target.value)}
                style={{
                  maxWidth: '280px',
                  background: '#0B1014',
                  color: 'var(--text)',
                  border: '1px solid var(--border)',
                  borderRadius: '2px',
                  padding: '4px 8px',
                  fontSize: '11px',
                  fontFamily: 'var(--font-mono)',
                }}
              >
                <option value="">-- Select HMS log --</option>
                {availableFiles.map((f) => (
                  <option key={f.path} value={f.path}>
                    {f.path} ({Math.round(f.size_bytes / 1024)} KB)
                  </option>
                ))}
              </select>
              <select
                aria-label="Replay speed"
                disabled={isTransitioning}
                value={replaySpeed}
                onChange={(e) => setReplaySpeed(Number(e.target.value))}
                style={{
                  background: '#0B1014',
                  color: 'var(--text)',
                  border: '1px solid var(--border)',
                  borderRadius: '2px',
                  padding: '4px 6px',
                  fontSize: '11px',
                  fontFamily: 'var(--font-mono)',
                }}
              >
                <option value={0.5}>0.5x</option>
                <option value={1}>1.0x</option>
                <option value={2}>2.0x</option>
                <option value={5}>5.0x</option>
                <option value={10}>10.0x</option>
              </select>
              <label style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', fontSize: '11px', color: 'var(--muted)' }}>
                <input
                  type="checkbox"
                  disabled={isTransitioning}
                  checked={replayLoop}
                  onChange={(e) => setReplayLoop(e.target.checked)}
                />
                Loop
              </label>
            </>
          )}

          {/* Action Buttons */}
          <button
            type="button"
            disabled={isTransitioning}
            onClick={handleApplySource}
            style={{
              background: '#168BFF',
              color: '#060A0D',
              border: 'none',
              borderRadius: '2px',
              padding: '5px 12px',
              fontSize: '11px',
              fontWeight: 700,
              cursor: isTransitioning ? 'not-allowed' : 'pointer',
              opacity: isTransitioning ? 0.6 : 1,
            }}
          >
            {isTransitioning
              ? 'Switching...'
              : selectedMode === 'replay'
              ? 'Start Replay'
              : selectedMode === 'hardware'
              ? 'Connect Hardware'
              : 'Run Simulator'}
          </button>

          <button
            type="button"
            disabled={isTransitioning || isRunning}
            onClick={onStart}
            style={{
              background: isRunning ? 'rgba(0, 229, 160, 0.12)' : '#00E5A0',
              color: isRunning ? '#00E5A0' : '#060A0D',
              border: '1px solid rgba(0, 229, 160, 0.4)',
              borderRadius: '2px',
              padding: '4px 10px',
              fontSize: '11px',
              fontWeight: 700,
              cursor: isTransitioning || isRunning ? 'not-allowed' : 'pointer',
              opacity: isTransitioning || isRunning ? 0.6 : 1,
            }}
          >
            Start
          </button>

          <button
            type="button"
            disabled={isTransitioning || !isRunning}
            onClick={onStop}
            style={{
              background: !isRunning ? 'rgba(255, 69, 69, 0.08)' : 'rgba(255, 69, 69, 0.2)',
              color: '#FF6B6B',
              border: '1px solid rgba(255, 69, 69, 0.4)',
              borderRadius: '2px',
              padding: '4px 10px',
              fontSize: '11px',
              fontWeight: 700,
              cursor: isTransitioning || !isRunning ? 'not-allowed' : 'pointer',
              opacity: isTransitioning || !isRunning ? 0.5 : 1,
            }}
          >
            Stop
          </button>
        </div>
      </div>

      {/* Clear error / disconnected notification */}
      {(actionError || hardwareNoPortMsg) && (
        <div role="alert" style={{
          fontSize: '11px',
          color: '#FFB74D',
          background: 'rgba(255, 183, 77, 0.1)',
          borderLeft: '2px solid #FFB74D',
          padding: '4px 8px',
          fontFamily: 'var(--font-mono)',
        }}>
          {actionError || hardwareNoPortMsg}
        </div>
      )}
    </div>
  );
}
