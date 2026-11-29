// ============================================================
// RoomMonitoringView.tsx — Dedicated Room Monitoring & Presences
// ============================================================

import OccupancyCard from '../OccupancyCard';
import DetectionPanel from '../DetectionPanel';
import type {
  OccupancyStatus,
  DetectionPayload,
} from '../../types/dashboard';
import './Views.css';

interface RoomMonitoringViewProps {
  occupancy: OccupancyStatus;
  detection: DetectionPayload;
  lastUpdated: Date;
  onForceState: (state: OccupancyStatus) => void;
}

export default function RoomMonitoringView({
  occupancy,
  detection,
  lastUpdated,
  onForceState,
}: RoomMonitoringViewProps) {
  return (
    <div className="view-page">
      <div className="view-header">
        <div>
          <span className="view-tag">TARGET SPACE DETECTION</span>
          <h2 className="view-title">Room Occupancy &amp; Human Presence</h2>
        </div>
        <div className="view-pill">Sensor Node 01 · Lab Environment</div>
      </div>

      <div className="view-two-col">
        <OccupancyCard
          status={occupancy}
          confidence={detection.confidence}
          lastUpdated={lastUpdated}
          onForceState={onForceState}
        />
        <DetectionPanel detection={detection} />
      </div>
    </div>
  );
}
