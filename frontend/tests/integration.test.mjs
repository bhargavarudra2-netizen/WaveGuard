// ============================================================
// frontend/tests/integration.test.mjs
// End-to-End Verification: Backend, Simulator, Saved HMS Replay, & WebSocket
// ============================================================

import { spawn } from 'node:child_process';
import assert from 'node:assert';

const BASE_URL = 'http://127.0.0.1:8000';
const WS_URL = 'ws://127.0.0.1:8000/ws/live';

console.log('--- WAVEGUARD Full Integration Verification ---');

const pythonPath = 'D:\\rudra\\WAVEGUARD\\data_pipeline\\venv\\Scripts\\python.exe';
const server = spawn(pythonPath, [
  '-m', 'uvicorn',
  'backend.app.main:app',
  '--host', '127.0.0.1',
  '--port', '8000',
], {
  cwd: 'D:\\rudra\\WAVEGUARD',
  stdio: ['ignore', 'pipe', 'pipe'],
});

let serverExited = false;
server.on('exit', () => {
  serverExited = true;
});

async function waitForServer(maxAttempts = 30) {
  for (let i = 0; i < maxAttempts; i++) {
    try {
      const res = await fetch(`${BASE_URL}/api/v1/system/status`);
      if (res.ok) {
        console.log('✓ Backend server is healthy on port 8000');
        return true;
      }
    } catch {
      // waiting
    }
    await new Promise((r) => setTimeout(r, 400));
  }
  throw new Error('Backend failed to start within timeout');
}

async function runTests() {
  try {
    await waitForServer();

    // 1. Simulator endpoints
    console.log('[1/4] Verifying simulator REST endpoints...');
    const statusRes = await fetch(`${BASE_URL}/api/v1/system/status`);
    assert.strictEqual(statusRes.status, 200);
    const statusData = await statusRes.json();
    assert.strictEqual(statusData.data_source, 'simulated');

    const detRes = await fetch(`${BASE_URL}/api/v1/detection/current`);
    assert.strictEqual(detRes.status, 200);
    const detData = await detRes.json();
    assert.strictEqual(detData.is_simulated, true);

    const portsRes = await fetch(`${BASE_URL}/api/v1/device/ports`);
    assert.strictEqual(portsRes.status, 200);
    const portsData = await portsRes.json();
    assert.ok(Array.isArray(portsData.ports));
    console.log(`  ✓ GET /api/v1/device/ports verified (${portsData.total} ports enumerated)`);

    const filesRes = await fetch(`${BASE_URL}/api/v1/system/replay/files`);
    assert.strictEqual(filesRes.status, 200);
    const filesData = await filesRes.json();
    assert.ok(Array.isArray(filesData.files));
    const waveguardLog = filesData.files.find((f) => f.path.includes('waveguard_test.txt'));
    assert.ok(waveguardLog, 'waveguard_test.txt must be discovered for replay');
    console.log(`  ✓ GET /api/v1/system/replay/files discovered: ${waveguardLog.path}`);

    // 2. Connect WebSocket & test real HMS Replay of waveguard_test.txt
    console.log('[2/4] Verifying live WebSocket & real HMS Replay (waveguard_test.txt)...');
    await new Promise((resolve, reject) => {
      const ws = new WebSocket(WS_URL);
      let gotInitial = false;
      let gotPong = false;
      let gotHmsReplayFrame = false;

      const timer = setTimeout(() => {
        ws.close();
        reject(new Error('WebSocket replay test timed out'));
      }, 15000);

      ws.onopen = async () => {
        ws.send('ping');
        // Switch backend into replay mode with real waveguard_test.txt log
        try {
          const switchRes = await fetch(`${BASE_URL}/api/v1/system/source`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              source: 'replay',
              replay_file: waveguardLog.path,
              replay_speed: 25.0,
              replay_loop: false,
              auto_start: true,
            }),
          });
          assert.strictEqual(switchRes.status, 200);
          const switchBody = await switchRes.json();
          assert.strictEqual(switchBody.data_source, 'replay');
          assert.strictEqual(switchBody.device_connection_status, 'replay');
          console.log(`  ✓ Switched to HMS Replay: ${switchBody.message}`);
        } catch (err) {
          clearTimeout(timer);
          ws.close();
          reject(err);
        }
      };

      ws.onmessage = (evt) => {
        try {
          const msg = JSON.parse(evt.data);
          if (msg.type === 'initial_state') {
            gotInitial = true;
          } else if (msg.type === 'pong') {
            gotPong = true;
          } else if (msg.type === 'live_update') {
            const sig = msg.data?.signal;
            const det = msg.data?.detection;
            if (sig?.hms_telemetry && sig?.data_source === 'replay') {
              assert.strictEqual(sig.is_simulated, true);
              assert.strictEqual(typeof sig.hms_telemetry.jitter_value, 'number');
              assert.strictEqual(typeof sig.hms_telemetry.smooth_scaled, 'number');
              assert.strictEqual(det.confidence, null, 'HMS presence confidence must stay null when uncalibrated');
              assert.strictEqual(det.presence_state, 'UNKNOWN', 'HMS presence must stay UNKNOWN when train_thresholds_valid=false');
              gotHmsReplayFrame = true;
            }
          }

          if (gotInitial && gotPong && gotHmsReplayFrame) {
            clearTimeout(timer);
            ws.close();
            resolve();
          }
        } catch (err) {
          clearTimeout(timer);
          ws.close();
          reject(err);
        }
      };

      ws.onerror = (err) => {
        clearTimeout(timer);
        reject(err);
      };
    });
    console.log('  ✓ Real waveguard_test.txt HMS frames verified on /ws/live with strict presence separation');

    // 3. Verify Hardware error handling when port unavailable & return to Simulator
    console.log('[3/4] Verifying unavailable hardware error handling & returning to simulator...');
    const hwRes = await fetch(`${BASE_URL}/api/v1/system/source`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        source: 'hardware',
        serial_port: 'COM250',
        baudrate: 921600,
        auto_start: true,
      }),
    });
    assert.strictEqual(hwRes.status, 200);
    const hwData = await hwRes.json();
    assert.strictEqual(hwData.device_connection_status, 'disconnected');
    console.log('  ✓ Hardware unavailable handled gracefully:', hwData.message);

    const simBackRes = await fetch(`${BASE_URL}/api/v1/system/source`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ source: 'simulated', auto_start: true }),
    });
    assert.strictEqual(simBackRes.status, 200);
    assert.strictEqual((await simBackRes.json()).data_source, 'simulated');
    console.log('  ✓ Returned cleanly to synthetic simulator mode');

    console.log('[4/4] ALL END-TO-END INTEGRATION CHECKS PASSED!');
  } finally {
    if (!serverExited) {
      server.kill('SIGINT');
      await new Promise((r) => setTimeout(r, 1000));
      if (!serverExited) server.kill('SIGTERM');
    }
  }
}

runTests().catch((err) => {
  console.error('❌ Integration Test FAILED:', err);
  if (!serverExited) server.kill();
  process.exit(1);
});
