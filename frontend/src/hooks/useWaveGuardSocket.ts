// ============================================================
// hooks/useWaveGuardSocket.ts — WebSocket Live Stream Hook
// Connects to ws://localhost:8000/ws/live
// Source of truth: backend/API_CONTRACT.md section 4
// ============================================================

import { useEffect, useRef, useState, useCallback } from 'react';
import type {
  WebSocketMessage,
  WebSocketInitialStateData,
  WebSocketLiveUpdateData,
  EventRecord,
} from '../types/api';

export type SocketStatus = 'connecting' | 'connected' | 'disconnected' | 'error';

interface UseWaveGuardSocketOptions {
  onInitialState?: (data: WebSocketInitialStateData) => void;
  onLiveUpdate?: (data: WebSocketLiveUpdateData) => void;
  onEvent?: (event: EventRecord) => void;
  enabled?: boolean;
}

export function useWaveGuardSocket({
  onInitialState,
  onLiveUpdate,
  onEvent,
  enabled = true,
}: UseWaveGuardSocketOptions) {
  const [status, setStatus] = useState<SocketStatus>('disconnected');
  const [lastMessageTimestamp, setLastMessageTimestamp] = useState<string | null>(null);

  const socketRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<number | null>(null);
  const pingIntervalRef = useRef<number | null>(null);
  const backoffRef = useRef(1000);

  // Stable callback refs updated in effect
  const onInitialStateRef = useRef(onInitialState);
  const onLiveUpdateRef = useRef(onLiveUpdate);
  const onEventRef = useRef(onEvent);

  useEffect(() => {
    onInitialStateRef.current = onInitialState;
    onLiveUpdateRef.current = onLiveUpdate;
    onEventRef.current = onEvent;
  }, [onInitialState, onLiveUpdate, onEvent]);

  const connectRef = useRef<() => void>(() => {});

  const connect = useCallback(() => {
    if (!enabled) return;

    const wsUrl = window.location.port === '8000'
      ? `ws://${window.location.host}/ws/live`
      : 'ws://localhost:8000/ws/live';

    setStatus('connecting');

    try {
      const ws = new WebSocket(wsUrl);
      socketRef.current = ws;

      ws.onopen = () => {
        setStatus('connected');
        backoffRef.current = 1000;

        if (pingIntervalRef.current) clearInterval(pingIntervalRef.current);
        pingIntervalRef.current = window.setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) {
            ws.send('ping');
          }
        }, 10000);
      };

      ws.onmessage = (event) => {
        try {
          const raw = event.data;
          if (typeof raw !== 'string') return;

          const msg: WebSocketMessage = JSON.parse(raw);
          setLastMessageTimestamp(msg.timestamp);

          if (msg.type === 'initial_state') {
            onInitialStateRef.current?.(msg.data as WebSocketInitialStateData);
          } else if (msg.type === 'live_update') {
            onLiveUpdateRef.current?.(msg.data as WebSocketLiveUpdateData);
          } else if (msg.type === 'event') {
            onEventRef.current?.(msg.data as EventRecord);
          }
        } catch (err) {
          console.warn('[WaveGuard WS] Error parsing message frame:', err);
        }
      };

      ws.onerror = (err) => {
        console.warn('[WaveGuard WS] WebSocket error:', err);
        setStatus('error');
      };

      ws.onclose = () => {
        setStatus('disconnected');
        if (pingIntervalRef.current) {
          clearInterval(pingIntervalRef.current);
          pingIntervalRef.current = null;
        }

        if (enabled) {
          const delay = backoffRef.current;
          backoffRef.current = Math.min(delay * 1.5, 5000);
          reconnectTimeoutRef.current = window.setTimeout(() => {
            connectRef.current();
          }, delay);
        }
      };
    } catch (err) {
      console.error('[WaveGuard WS] Failed to instantiate WebSocket:', err);
      setStatus('error');
    }
  }, [enabled]);

  useEffect(() => {
    connectRef.current = connect;
  }, [connect]);

  useEffect(() => {
    if (enabled) {
      connect();
    } else {
      if (socketRef.current) {
        socketRef.current.close();
        socketRef.current = null;
      }
    }

    return () => {
      if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);
      if (pingIntervalRef.current) clearInterval(pingIntervalRef.current);
      if (socketRef.current) {
        socketRef.current.onclose = null;
        socketRef.current.close();
        socketRef.current = null;
      }
    };
  }, [enabled, connect]);

  const send = useCallback((message: string) => {
    if (socketRef.current?.readyState === WebSocket.OPEN) {
      socketRef.current.send(message);
    }
  }, []);

  return {
    status,
    isConnected: status === 'connected',
    lastMessageTimestamp,
    send,
    reconnect: connect,
  };
}
