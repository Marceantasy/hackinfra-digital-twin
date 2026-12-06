// Fuente de datos del mapa: API en vivo (WS /sim/stream) o mocks del contrato 0006.
//
// - Por defecto intenta la API en VITE_API_URL (http://localhost:8000). Si no responde, usa los mocks.
// - Se puede forzar con ?fuente=mock o ?fuente=vivo en la URL.
import { useCallback, useEffect, useRef, useState } from 'react';
// Respaldo sin API: el recorte de la demo (data/demo, generado por data/build_demo.py con el motor real).
import mockNetworkRaw from '../../../data/demo/network.geojson?raw';
import mockFramesRaw from '../../../data/demo/frames.jsonl?raw';
import mockSignalsRaw from '../../../data/demo/signals.json?raw';
import { prepareNetwork } from './network.js';

export const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '');
// VITE_WS_URL es opcional: por defecto se deriva de VITE_API_URL (ws://localhost:8000/sim/stream).
const WS_URL = import.meta.env.VITE_WS_URL || API_URL.replace(/^http/, 'ws') + '/sim/stream';
const HISTORY = 240;

function forcedSource() {
  const f = new URLSearchParams(window.location.search).get('fuente');
  return f === 'mock' || f === 'vivo' ? f : null;
}

async function fetchJSON(path, { timeout = 4000, ...opts } = {}) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeout);
  try {
    const res = await fetch(API_URL + path, { ...opts, signal: ctrl.signal });
    if (!res.ok) throw new Error(`${path} respondió ${res.status}`);
    return await res.json();
  } finally {
    clearTimeout(timer);
  }
}

const post = (path, body) =>
  fetchJSON(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });

function totalQueue(frame) {
  let q = 0;
  for (const e of frame.edges) q += e.queue || 0;
  return q;
}

export function useSimulation() {
  const [mode, setMode] = useState('probing'); // probing | live | mock
  const [link, setLink] = useState('connecting'); // connecting | open | retrying | error
  const [error, setError] = useState(null);
  const [network, setNetwork] = useState(null);
  const [signals, setSignals] = useState(null); // programación de semáforos (fases y movimientos)
  const [frame, setFrame] = useState(null);
  const [history, setHistory] = useState([]);
  const [playing, setPlaying] = useState(true);
  const [speed, setSpeedState] = useState(1);
  const [params, setParams] = useState({ demand_mult: 1, period: 'punta' });

  const pushFrame = useCallback((f) => {
    setFrame(f);
    setHistory((h) => {
      const next = h.length && f.t < h[h.length - 1].t ? [] : h; // la simulación se reinició
      return [...next.slice(-(HISTORY - 1)), { t: f.t, queue: totalQueue(f) }];
    });
  }, []);

  // 1) Elegir la fuente
  useEffect(() => {
    let cancelled = false;
    const forced = forcedSource();
    if (forced === 'mock') {
      setMode('mock');
      return;
    }
    fetchJSON('/health', { timeout: 1500 })
      .then(() => !cancelled && setMode('live'))
      .catch(() => {
        if (cancelled) return;
        if (forced === 'vivo') {
          setMode('live');
        } else {
          setMode('mock');
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // 1b) En respaldo (sin forzar), se reintenta la API cada 5 s: si vuelve, se pasa a vivo solo, sin recargar.
  useEffect(() => {
    if (mode !== 'mock' || forcedSource() === 'mock') return undefined;
    const id = setInterval(() => {
      fetchJSON('/health', { timeout: 1500 }).then(() => setMode('live')).catch(() => {});
    }, 5000);
    return () => clearInterval(id);
  }, [mode]);

  // 2a) Modo mock: red + frames precargados, reproducidos en bucle
  const mockFrames = useRef(null);
  const mockIndex = useRef(0);
  useEffect(() => {
    if (mode !== 'mock') return;
    try {
      setNetwork(prepareNetwork(JSON.parse(mockNetworkRaw)));
      setSignals(JSON.parse(mockSignalsRaw));
      mockFrames.current = mockFramesRaw.split('\n').filter(Boolean).map((l) => JSON.parse(l));
      mockIndex.current = 0;
      pushFrame(mockFrames.current[0]);
      setLink('open');
    } catch (err) {
      setError(`No se pudo cargar la simulación grabada: ${err.message}`);
      setLink('error');
    }
  }, [mode, pushFrame]);

  // Paso entre frames del respaldo en tiempo real (1× = tiempo simulado igual al del reloj).
  const mockStepMs = () => {
    const f = mockFrames.current;
    return f && f.length > 1 ? Math.max(50, (f[1].t - f[0].t) * 1000) : 500;
  };

  useEffect(() => {
    if (mode !== 'mock' || !playing || !mockFrames.current) return;
    const id = setInterval(() => {
      const frames = mockFrames.current;
      mockIndex.current = (mockIndex.current + 1) % frames.length;
      pushFrame(frames[mockIndex.current]);
    }, mockStepMs() / speed);
    return () => clearInterval(id);
  }, [mode, playing, speed, pushFrame]);

  // 2b) Modo en vivo: GET /network, estado inicial y WebSocket con reconexión
  useEffect(() => {
    if (mode !== 'live') return;
    let ws;
    let retry;
    let closed = false;

    fetchJSON('/network')
      .then((g) => setNetwork(prepareNetwork(g)))
      .then(() => fetchJSON('/signals'))
      .then((s) => setSignals(s))
      .catch((err) => {
        setError(`No se pudo cargar el mapa desde el servidor: ${err.message}`);
        setLink('error');
      });
    fetchJSON('/sim/state')
      .then((s) => {
        setPlaying(Boolean(s.running));
        setSpeedState(s.speed || 1);
        if (s.params) setParams({ demand_mult: s.params.demand_mult, period: s.params.period });
      })
      .catch(() => {});

    const connect = () => {
      ws = new WebSocket(WS_URL);
      ws.onopen = () => {
        setLink('open');
        setError(null);
      };
      ws.onmessage = (ev) => {
        try {
          pushFrame(JSON.parse(ev.data));
        } catch {
          /* frame corrupto: se ignora */
        }
      };
      ws.onclose = () => {
        if (closed) return;
        setLink('retrying');
        retry = setTimeout(connect, 1500);
      };
    };
    connect();

    return () => {
      closed = true;
      clearTimeout(retry);
      ws?.close();
    };
  }, [mode, pushFrame]);

  // Controles
  const control = useCallback(
    async (nextPlaying, nextSpeed) => {
      setPlaying(nextPlaying);
      setSpeedState(nextSpeed);
      if (mode !== 'live') return;
      try {
        await post('/sim/control', { action: nextPlaying ? 'play' : 'pause', speed: nextSpeed });
      } catch (err) {
        setError(`No se pudo enviar el control: ${err.message}`);
      }
    },
    [mode],
  );

  const restart = useCallback(
    async (next) => {
      const merged = { ...params, ...next };
      setParams(merged);
      setHistory([]);
      if (mode !== 'live') {
        mockIndex.current = 0;
        return;
      }
      try {
        await post('/sim/start', { ...merged, seed: 42 });
        await post('/sim/control', { action: playing ? 'play' : 'pause', speed });
      } catch (err) {
        setError(`No se pudo reiniciar la simulación: ${err.message}`);
      }
    },
    [mode, params, playing, speed],
  );

  return {
    mode,
    link,
    error,
    network,
    signals,
    frame,
    history,
    playing,
    speed,
    params,
    setPlaying: (p) => control(p, speed),
    setSpeed: (s) => control(playing, s),
    restart,
  };
}
