import pytest
import math
from backend.app.services.detection_engine import DetectionEngine
from backend.app.services.signal_processor import CsiSignalProcessor
from backend.app.simulation.base import CsiPacket
from backend.app.models.schemas import OccupancyState, MotionState


class ScenarioTester:
    def __init__(self):
        self.processor = CsiSignalProcessor(window_size=10)
        self.engine = DetectionEngine(motion_threshold_variance=6.0, occupancy_threshold_variance=1.8)

    def feed_packet(self, subcarriers, is_simulated=True):
        pkt = CsiPacket(subcarriers=subcarriers, is_simulated=is_simulated)
        features = self.processor.process_packet(pkt)
        return self.engine.evaluate(pkt, features)


def test_scenario_empty_room_stability():
    tester = ScenarioTester()
    states = []
    # 20 steady low-noise packets
    for i in range(20):
        # Thermal noise only: +/- 0.5 fluctuation across time
        subs = [50.0 + math.sin(i * 0.1 + j * 0.2) * 0.5 for j in range(64)]
        res = tester.feed_packet(subs)
        states.append(res)

    # After warm-up (3 packets), all states must be EMPTY and INACTIVE
    for res in states[3:]:
        assert res.occupancy == OccupancyState.EMPTY
        assert res.motion == MotionState.INACTIVE
        assert res.confidence >= 0.85


def test_scenario_stationary_presence():
    tester = ScenarioTester()
    states = []
    # 20 packets with stationary human micro-motions (breathing ~2.0 - 3.5 variance)
    for i in range(20):
        # Micro-movement amplitude 2.3 -> variance ~ 2.6 (above occupancy threshold 1.8)
        subs = [46.0 + math.sin(i * 0.7 + j * 0.2) * 2.3 for j in range(64)]
        res = tester.feed_packet(subs)
        states.append(res)

    # After rolling window fills (10 packets), room is detected as OCCUPIED but motion remains INACTIVE
    for res in states[10:]:
        assert res.occupancy == OccupancyState.OCCUPIED
        assert res.motion == MotionState.INACTIVE


def test_scenario_human_movement():
    tester = ScenarioTester()
    states = []
    # 20 packets with rapid high-variance motion (walking/gesturing)
    for i in range(20):
        subs = [50.0 + math.sin(i * 1.8 + j * 0.5) * 8.0 for j in range(64)]
        res = tester.feed_packet(subs)
        states.append(res)

    # Must detect both OCCUPIED and ACTIVE motion
    for res in states[4:]:
        assert res.occupancy == OccupancyState.OCCUPIED
        assert res.motion == MotionState.ACTIVE
        assert res.confidence >= 0.70


def test_scenario_empty_to_occupied_transition():
    tester = ScenarioTester()
    occupancy_history = []

    # 10 empty packets
    for i in range(10):
        subs = [50.0 + math.sin(i * 0.1 + j * 0.2) * 0.3 for j in range(64)]
        res = tester.feed_packet(subs)
        occupancy_history.append(res.occupancy)

    # Followed by 10 active movement packets
    for i in range(10):
        subs = [50.0 + math.sin(i * 1.8 + j * 0.5) * 9.0 for j in range(64)]
        res = tester.feed_packet(subs)
        occupancy_history.append(res.occupancy)

    # Initial was empty
    assert occupancy_history[9] == OccupancyState.EMPTY
    # Transition takes 2-3 packets to register
    assert occupancy_history[13] == OccupancyState.OCCUPIED


def test_scenario_occupied_to_empty_transition():
    tester = ScenarioTester()

    # 15 movement packets
    for i in range(15):
        subs = [50.0 + math.sin(i * 1.8 + j * 0.5) * 8.0 for j in range(64)]
        tester.feed_packet(subs)

    assert tester.engine.current_occupancy == OccupancyState.OCCUPIED
    assert tester.engine.current_motion == MotionState.ACTIVE

    # Now human leaves: 25 empty room packets
    decay_states = []
    for i in range(25):
        subs = [50.0 + math.sin(i * 0.1 + j * 0.2) * 0.2 for j in range(64)]
        res = tester.feed_packet(subs)
        decay_states.append((res.occupancy, res.motion))

    # Compound temporal smoothing (window 10 in processor + window 10 in engine)
    # requires ~16 packets for motion to clear and ~17 packets for occupancy to clear
    assert decay_states[17][1] == MotionState.INACTIVE
    assert decay_states[17][0] == OccupancyState.EMPTY
    assert decay_states[-1][0] == OccupancyState.EMPTY
    assert decay_states[-1][1] == MotionState.INACTIVE


def test_scenario_signal_interruption_staleness():
    """Verify behavior when no new packets arrive."""
    tester = ScenarioTester()

    res1 = tester.feed_packet([50.0] * 64)
    ts1 = res1.timestamp

    # If stream halts, engine last_update timestamp remains fixed
    assert tester.engine.last_update == ts1
    assert tester.engine.current_occupancy == OccupancyState.UNCERTAIN


def test_scenario_noisy_spike_resilience():
    tester = ScenarioTester()

    # Steady empty room for 10 packets
    for i in range(10):
        subs = [50.0 + math.sin(i * 0.1 + j * 0.2) * 0.2 for j in range(64)]
        tester.feed_packet(subs)

    assert tester.engine.current_occupancy == OccupancyState.EMPTY
    assert tester.engine.current_motion == MotionState.INACTIVE

    # Inject 1 single noise spike (e.g. electrical glitch or RF burst)
    spike = [50.0 + (15.0 if j % 2 == 0 else -15.0) for j in range(64)]
    spike_res = tester.feed_packet(spike)

    # A single isolated spike MUST NOT trigger active motion due to consecutive hit filter
    assert spike_res.motion == MotionState.INACTIVE

    # Next packet returns to normal
    next_res = tester.feed_packet([50.0 + math.sin(j * 0.2) * 0.2 for j in range(64)])
    assert next_res.motion == MotionState.INACTIVE
