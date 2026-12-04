// Procedural ride ambience (Web Audio, no audio files): wind, tyre roar, freewheel ticks, gravel and birdsong.
// It only starts after the user presses "Son" (browsers block audio before a click).
export function createRideSound() {
  const AC = typeof window !== "undefined" ? window.AudioContext || window.webkitAudioContext : null;
  if (!AC) return null;
  const ctx = new AC();
  const master = ctx.createGain();
  master.gain.value = 0.0;
  master.connect(ctx.destination);
  master.gain.setTargetAtTime(0.7, ctx.currentTime, 0.2);

  const len = ctx.sampleRate * 2;
  const buf = ctx.createBuffer(1, len, ctx.sampleRate);
  const data = buf.getChannelData(0);
  for (let i = 0; i < len; i += 1) data[i] = Math.random() * 2 - 1;

  const layer = (type, freq, q) => {
    const src = ctx.createBufferSource();
    src.buffer = buf;
    src.loop = true;
    const filter = ctx.createBiquadFilter();
    filter.type = type;
    filter.frequency.value = freq;
    filter.Q.value = q;
    const gain = ctx.createGain();
    gain.gain.value = 0;
    src.connect(filter).connect(gain).connect(master);
    src.start();
    return { filter, gain };
  };
  const wind = layer("bandpass", 700, 0.5);
  const tyre = layer("lowpass", 260, 0.7);
  const gravel = layer("highpass", 2600, 0.4);

  let speed = 0;
  let scene = "studio";
  let night = false;
  let alive = true;
  const timers = new Set();
  const later = (fn, ms) => {
    const id = setTimeout(() => {
      timers.delete(id);
      if (alive) fn();
    }, ms);
    timers.add(id);
  };

  const tick = () => {
    if (speed > 0.5) {
      const t0 = ctx.currentTime;
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = "square";
      osc.frequency.value = 2400 + Math.random() * 500;
      g.gain.setValueAtTime(0.05, t0);
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + 0.012);
      osc.connect(g).connect(master);
      osc.start(t0);
      osc.stop(t0 + 0.02);
    }
    later(tick, Math.max(40, 230 - speed * 12));
  };
  const bird = () => {
    if (scene === "trail" && !night && speed > 0) {
      const t0 = ctx.currentTime;
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = "sine";
      const base = 2400 + Math.random() * 1600;
      osc.frequency.setValueAtTime(base, t0);
      osc.frequency.exponentialRampToValueAtTime(base * 1.5, t0 + 0.09);
      osc.frequency.exponentialRampToValueAtTime(base * 0.9, t0 + 0.18);
      g.gain.setValueAtTime(0.0001, t0);
      g.gain.exponentialRampToValueAtTime(0.05, t0 + 0.03);
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + 0.2);
      osc.connect(g).connect(master);
      osc.start(t0);
      osc.stop(t0 + 0.22);
    }
    later(bird, 1200 + Math.random() * 3200);
  };
  tick();
  bird();

  return {
    update(next) {
      if (typeof next.speed === "number") speed = next.speed;
      if (next.scene) scene = next.scene;
      if (typeof next.night === "boolean") night = next.night;
      const t = ctx.currentTime;
      const v = Math.min(speed / 13, 1);
      wind.gain.gain.setTargetAtTime(0.05 + v * 0.5, t, 0.2);
      wind.filter.frequency.setTargetAtTime(500 + v * 1400, t, 0.3);
      tyre.gain.gain.setTargetAtTime(scene === "studio" ? v * 0.15 : v * 0.55, t, 0.2);
      gravel.gain.gain.setTargetAtTime(scene === "trail" ? 0.02 + v * 0.18 : 0, t, 0.2);
      if (ctx.state === "suspended") ctx.resume().catch(() => {});
    },
    close() {
      alive = false;
      timers.forEach(clearTimeout);
      master.gain.setTargetAtTime(0, ctx.currentTime, 0.05);
      setTimeout(() => ctx.close().catch(() => {}), 250);
    },
  };
}
