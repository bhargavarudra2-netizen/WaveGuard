// ============================================================
// RoomMonitoringView.tsx — Motion & Presence Monitoring View
// ============================================================

import OccupancyCard from '../OccupancyCard';
import DetectionPanel from '../DetectionPanel';
import type {
  OccupancyStatus,
  DetectionPayload,
  SystemInfo,
} from '../../types/dashboard';
import type { SimulationMode } from '../../types/api';
import './Views.css';

interface RoomMonitoringViewProps {
  occupancy: OccupancyStatus;
  detection: DetectionPayload;
  lastUpdated: Date;
  system: SystemInfo;
  onForceState: (mode: SimulationMode) => void;
}

export default function RoomMonitoringView({
  occupancy,
  detection,
  lastUpdated,
  system,
  onForceState,
}: RoomMonitoringViewProps) {
  return (
    <div className="view-page">
      <div className="view-header">
        <div>
          <span className="view-tag">TARGET SPACE DETECTION</span>
          <h2 className="view-title">Room Motion &amp; Presence Monitoring</h2>
        </div>
        <div className="view-pill">
          {system.data_source === 'hardware'
            ? `HARDWARE / LIVE (${system.serial_port || 'Serial'})`
            : system.data_source === 'replay'
            ? `REPLAY (${system.replay_file || 'HMS Log'})`
            : 'SIMULATED CSI'}
        </div>
      </div>

      <div className="view-two-col">
        <OccupancyCard
          status={occupancy}
          presenceState={detection.presence_state}
          confidence={detection.confidence}
          lastUpdated={lastUpdated}
          system={system}
          onForceState={onForceState}
        />
        <DetectionPanel detection={detection} system={system} />
      </div>
    </div>
  );
}
