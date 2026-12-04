import { Suspense, useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";
import * as THREE from "three";
import BikeModel, { BikeContext } from "./BikeModel.jsx";
import Rider from "./Rider.jsx";
import Icon from "../components/Icon.jsx";
import { createRideSound } from "./sound.js";
import { CaptureBridge, Motion, NEON_THEMES, NeonScene, RouteScene, StudioEnvironment, StudioScene, TerrainRig, TrailScene } from "./scenes.jsx";
import { ACCESSORIES, PARTS, VIEWS, anchorFor, explainFor, partsFor, specLinesFor } from "./parts.js";
import { bikeVariant } from "./variant.js";

const NEON_VIEW = { position: [-1.9, 0.75, 2.3], target: [0.25, 0.55, 0] };
const SCENE_VIEWS = {
  route: { position: [-2.7, 1.35, 2.7], target: [0.2, 0.75, 0] },
  trail: { position: [2.5, 1.25, 2.7], target: [0.05, 0.7, 0] },
};
const DEFAULT_SPEED = { route: 28, trail: 16 };

function webglAvailable() {
  try {
    const canvas = document.createElement("canvas");
    return Boolean(window.WebGLRenderingContext && (canvas.getContext("webgl2") || canvas.getContext("webgl")));
  } catch {
    return false;
  }
}

function download(url, name) {
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
}

// Projects each marker's 3D anchor (moved with its part in the exploded view) to screen space
// and positions plain DOM buttons over the canvas: accessible, keyboard-focusable markers.
function MarkerTracker({ parts, groups, buttons, variant }) {
  const { camera, size } = useThree();
  const v = useMemo(() => new THREE.Vector3(), []);
  useFrame(() => {
    for (const p of parts) {
      const el = buttons.current.get(p.id);
      if (!el) continue;
      const g = groups.get(p.id);
      const a = anchorFor(p, variant);
      v.set(a[0], a[1] + (variant?.lift || 0), a[2]);
      if (g) v.add(g.position);
      v.project(camera);
      const hidden = v.z > 1 || v.x < -1.05 || v.x > 1.05 || v.y < -1.05 || v.y > 1.05;
      el.style.visibility = hidden ? "hidden" : "visible";
      el.style.transform = `translate(${((v.x + 1) / 2) * size.width}px, ${((1 - v.y) / 2) * size.height}px) translate(-50%, -50%)`;
    }
  });
  return null;
}

// Beam of the (demo) front light at dusk; the target object must live in the scene graph.
function HeadLight() {
  const target = useMemo(() => new THREE.Object3D(), []);
  return (
    <>
      <primitive object={target} position={[4, 0, 0.1]} />
      <spotLight position={[0.52, 0.95, 0.075]} target={target} angle={0.42} penumbra={0.6} intensity={25} distance={16} decay={1.2} color="#fff3c4" />
    </>
  );
}

// Smoothly moves the camera to a preset; any user drag cancels the move.
function CameraRig({ goalKey, preset, scale, reducedMotion }) {
  const { camera, controls } = useThree();
  const goal = useRef(null);
  useEffect(() => {
    const target = new THREE.Vector3(...preset.target);
    const position = new THREE.Vector3(...preset.position).sub(target).multiplyScalar(scale).add(target);
    goal.current = { position, target };
  }, [goalKey]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!controls) return undefined;
    const cancel = () => {
      goal.current = null;
    };
    controls.addEventListener("start", cancel);
    return () => controls.removeEventListener("start", cancel);
  }, [controls]);
  useFrame((_, dt) => {
    if (!goal.current || !controls) return;
    const k = reducedMotion ? 1 : 1 - Math.exp(-dt * 3.5);
    camera.position.lerp(goal.current.position, k);
    controls.target.lerp(goal.current.target, k);
    controls.update();
    if (camera.position.distanceTo(goal.current.position) < 0.002) goal.current = null;
  });
  return null;
}

// Tone of a part from the reviews that name it (counted from the data, never invented).
function partTone(stat) {
  if (!stat || !stat.count) return "none";
  if (stat.critical > 0 && stat.critical >= stat.positive) return "bad";
  if (stat.critical > 0) return "mixed";
  return stat.positive > 0 ? "good" : "none";
}

function PartReviews({ stat, total, t, noTitle = false }) {
  if (!total) return null;
  return (
    <div className="part-reviews">
      {!noTitle && <p className="sug-eyebrow">{t("partReviews")}</p>}
      {!stat || !stat.count ? (
        <p className="small muted">{t("partNoReviews")}</p>
      ) : (
        <>
          <p className="part-reviews__count">
            {stat.positive > 0 && <span className="stance stance--positive">{stat.positive} {t("diagGood")}</span>}
            {stat.critical > 0 && <span className="stance stance--critical">{stat.critical} {t("diagBad")}</span>}
            {stat.neutral > 0 && <span className="stance stance--neutral">{stat.neutral} {t("legMixed")}</span>}
          </p>
          <ul className="part-reviews__list">
            {stat.reviews.map((s) => (
              <li key={s.review.review_id} className={`review review--${s.stance}`}>
                <strong>{"★".repeat(Math.round(s.review.rating))}{s.review.title ? ` ${s.review.title}` : ""}</strong>
                <p>{s.review.text}</p>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

function PartPanel({ selectedId, level, facts, suggestions, lang, t, onClose, variant, partReviews, reviewsTotal, staticLayout = false, showReviews = true }) {
  if (!selectedId) return null;
  const cls = `part-panel${staticLayout ? " part-panel--static" : ""}`;
  const head = (title, n) => (
    <div className="part-panel__head">
      <h3>
        {n ? <span className="part-panel__n">{n}</span> : null} {title}
      </h3>
      {onClose ? <button type="button" className="icon-btn" onClick={onClose} aria-label={t("close")}>×</button> : null}
    </div>
  );
  if (selectedId.startsWith("sugg:")) {
    const s = (suggestions || []).find((x) => `sugg:${x.id}` === selectedId);
    if (!s) return null;
    return (
      <aside className={`${cls} part-panel--sugg`} aria-live="polite">
        <p className="sug-eyebrow"><span className="spark" aria-hidden="true">✦</span> {t("sugEyebrow")}</p>
        {head(s.title)}
        <p>
          <span className={`prio prio--${s.priority}`}>{t(`prio_${s.priority}`)}</span> <span className="tag">{t("aiSuggested")}</span>
        </p>
        <p>{s.reason}</p>
        {s.grounded_on?.length ? (
          <>
            <p className="part-panel__src">{t("groundedOn")}</p>
            <ul className="part-panel__specs">
              {s.grounded_on.map((g) => (
                <li key={g}>{g}</li>
              ))}
            </ul>
          </>
        ) : null}
        <p className="small muted">{t("notIncluded")}</p>
      </aside>
    );
  }
  if (selectedId.startsWith("acc:")) {
    const acc = ACCESSORIES.find((a) => `acc:${a.id}` === selectedId);
    if (!acc) return null;
    return (
      <aside className={cls} aria-live="polite">
        {head(acc.name[lang])}
        <p className="tag tag--warn">{t("notIncluded")}</p>
        <p>{t("accessoriesNote")}</p>
      </aside>
    );
  }
  const part = PARTS.find((p) => p.id === selectedId);
  if (!part) return null;
  const lines = specLinesFor(part, facts);
  return (
    <aside className={cls} aria-live="polite">
      {head(part.name[lang], part.n)}
      <p>{explainFor(part, variant, lang)}</p>
      {lines.length > 0 ? (
        <>
          <p className="part-panel__src">{t("fromSheet")}</p>
          <ul className="part-panel__specs">
            {(level !== "amateur" ? lines : lines.slice(0, 1)).map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </>
      ) : (
        <p className="muted">{t("notInSheet")}</p>
      )}
      {showReviews && <PartReviews stat={partReviews?.[part.id]} total={reviewsTotal} t={t} />}
    </aside>
  );
}

// Review inspector for one part (diagnostic section): counts come from the reviews that name the part.
function DiagPanel({ part, stat, total, lang, t }) {
  if (!part) return null;
  const tone = partTone(stat);
  const share = stat?.count ? Math.round((stat.positive / stat.count) * 100) : null;
  return (
    <aside className="part-panel part-panel--static diag-panel" aria-live="polite">
      <div className="diag-panel__top">
        <span className="sug-eyebrow">{t("inspector")}</span>
        {tone !== "none" && <span className={`stance stance--${tone === "good" ? "positive" : tone === "bad" ? "critical" : "neutral"}`}>{t(`leg_${tone}`)}</span>}
      </div>
      <h3><span className="part-panel__n">{part.n}</span> {part.name[lang]}</h3>
      {share !== null && (
        <div className="diag__score diag__score--inline" role="group" aria-label={t("partSatisfaction")}>
          <span className="diag__score-n">{share}<small>%</small></span>
          <span className="diag__score-l">{t("partSatisfaction")}</span>
          <span className="diag__bar" aria-hidden="true"><span style={{ width: `${share}%` }} /></span>
        </div>
      )}
      {total ? <PartReviews stat={stat} total={total} t={t} noTitle /> : <p className="small muted">{t("noReviewsYet")}</p>}
    </aside>
  );
}

// Live read-out of the animated suspension (DOM text updated without re-rendering React).
function SuspGauge({ motion, variant, el, t }) {
  useFrame(() => {
    if (!el.current) return;
    const m = motion.current;
    const parts = [];
    if (variant.fork_travel_mm) parts.push(`${t("forkWord")} ${Math.round((m.suspFUsed || 0) * 1000)} / ${variant.fork_travel_mm} mm`);
    if (variant.rear_travel_mm) parts.push(`${t("shockWord")} ${Math.round((m.suspRUsed || 0) * 1000)} / ${variant.rear_travel_mm} mm`);
    el.current.textContent = parts.join(" · ");
  });
  return null;
}

export default function BikeViewer({ facts, level, lang, t, frameColor, images, reducedMotion, suggestions, x3d, night, partReviews, reviewsTotal = 0, mode = "atelier", cta = null, children = null }) {
  const variant = useMemo(() => bikeVariant(x3d), [x3d]);
  const gaugeEl = useRef(null);
  const [hasWebgl] = useState(webglAvailable);
  const [scene, setScene] = useState(mode === "terrain" ? "route" : "studio");
  const [view, setView] = useState(mode === "terrain" ? "follow" : "all");
  const [autoRotate, setAutoRotate] = useState(false);
  const [zoom, setZoom] = useState(1);
  const [toolsOpen, setToolsOpen] = useState(false);
  const [tone, setTone] = useState("all");
  const [selected, setSelected] = useState(null);
  const [hovered, setHovered] = useState(null);
  const [explode, setExplode] = useState(false);
  const [riding, setRiding] = useState(false);
  const [showMarkers, setShowMarkers] = useState(true);
  const [accessories, setAccessories] = useState(false);
  const [duskPick, setDusk] = useState(false);
  const [neonTheme, setNeonTheme] = useState("alpine"); // terrain section: sleek night scenes
  const dusk = duskPick || !!night; // dark theme = night ride
  const [soundOn, setSoundOn] = useState(false);
  const soundRef = useRef(null);
  const [speedKmh, setSpeedKmh] = useState(DEFAULT_SPEED.route);
  const [recording, setRecording] = useState(false);
  const [busy, setBusy] = useState(false);
  const motion = useRef({ s: 0, speed: 0 });
  const capture = useRef(null);

  const studio = scene === "studio";
  const moving = !studio || riding;
  const speed = studio ? 4 : speedKmh / 3.6;

  // Ride ambience: created only after the user presses the sound button.
  useEffect(() => {
    if (!soundOn) return undefined;
    const s = createRideSound();
    soundRef.current = s;
    return () => {
      s?.close();
      soundRef.current = null;
    };
  }, [soundOn]);
  useEffect(() => {
    soundRef.current?.update({ speed: studio && !riding ? 0 : speed, scene, night: dusk });
  }, [soundOn, speed, scene, studio, riding, dusk]);

  const visibleParts = useMemo(() => partsFor(level, variant), [level, variant]);
  const offsets = useMemo(() => Object.fromEntries(PARTS.map((p) => [p.id, p.offset])), []);
  const accessoryOffsets = useMemo(() => Object.fromEntries(ACCESSORIES.map((a) => [a.id, a.offset])), []);
  const groups = useMemo(() => new Map(), []);
  const markerEls = useRef(new Map());

  const choose = (id, fromList = false) => {
    setSelected((cur) => (cur === id && !fromList ? null : id));
    if (id === "sugg:lights") setAccessories(true);
    if (fromList && studio) {
      const part = PARTS.find((p) => p.id === id);
      if (part) setView(part.view);
    }
  };

  const switchScene = (next) => {
    setScene(next);
    setSelected(null);
    setExplode(false);
    setView(next === "studio" ? "all" : "follow");
    if (next !== "studio") setSpeedKmh(DEFAULT_SPEED[next]);
  };

  const pickTerrain = (id) => setNeonTheme(id);

  const basePreset = mode === "terrain" ? NEON_VIEW : view === "follow" ? SCENE_VIEWS[scene] || VIEWS.all : VIEWS[view] || VIEWS.all;
  // Full-bleed hero: keep the bike clear of the overlay panels (title and parts on the left, CTA at the bottom).
  const preset = useMemo(
    () => (studio && view === "all" && mode === "atelier" ? { position: [basePreset.position[0] - 0.07, basePreset.position[1] - 0.02, basePreset.position[2]], target: [basePreset.target[0] - 0.07, basePreset.target[1] - 0.02, basePreset.target[2]] } : basePreset),
    [basePreset, studio, view, mode],
  );
  const goalKey = `${scene}:${view}:${explode}:${zoom}`;

  const ctx = {
    selected,
    hovered,
    onSelect: (id) => choose(id),
    onHover: setHovered,
    explode: studio && explode,
    motion,
    accessories,
    reducedMotion,
    focusMode: studio && explode,
    groups,
    variant,
    neon: mode === "terrain" ? NEON_THEMES[neonTheme].neon : null,
  };

  const shoot4k = () => {
    if (!capture.current) return;
    setBusy(true);
    // let React paint the busy state before the heavy render
    setTimeout(() => {
      try {
        download(capture.current.capture(3840, 2160), `grvl-af-${scene}-4k.png`);
      } finally {
        setBusy(false);
      }
    }, 30);
  };

  const record = () => {
    const canvas = capture.current?.canvas;
    if (!canvas || recording || typeof MediaRecorder === "undefined" || !canvas.captureStream) return;
    const type = ["video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"].find((m) => MediaRecorder.isTypeSupported(m));
    const recorder = new MediaRecorder(canvas.captureStream(30), type ? { mimeType: type, videoBitsPerSecond: 12_000_000 } : undefined);
    const chunks = [];
    recorder.ondataavailable = (e) => e.data.size && chunks.push(e.data);
    recorder.onstop = () => {
      const url = URL.createObjectURL(new Blob(chunks, { type: "video/webm" }));
      download(url, `grvl-af-${scene}.webm`);
      setTimeout(() => URL.revokeObjectURL(url), 5000);
      setRecording(false);
    };
    setRecording(true);
    recorder.start();
    setTimeout(() => recorder.state !== "inactive" && recorder.stop(), 6000);
  };

  const canRecord = typeof window !== "undefined" && typeof window.MediaRecorder !== "undefined";
  const isFull = mode === "atelier" || mode === "terrain";
  const isSplit = mode === "details" || mode === "diagnostic";
  // The spec card / inspector always shows a part, even before the first click.
  const activeId = selected || (mode !== "terrain" ? visibleParts[0]?.id : null);
  const activePart = PARTS.find((p) => p.id === activeId);
  const cameraViews = studio
    ? []
    : [["follow", t("viewFollow")], ["all", t("viewAll")], ["drive", t("viewDrive")], ["brakes", t("viewBrakes")]];
  const dimmed = (id) => mode === "diagnostic" && tone !== "all" && partTone(partReviews?.[id]) !== tone;

  const toolsButtons = (
    <>
      {mode === "atelier" && (
        <>
          <label className="switch"><input type="checkbox" checked={showMarkers} onChange={(e) => setShowMarkers(e.target.checked)} /><span>{t("markers")}</span></label>
          <label className="switch"><input type="checkbox" checked={riding} disabled={reducedMotion} onChange={(e) => setRiding(e.target.checked)} /><span>{t("ride")}</span></label>
        </>
      )}
      {mode === "terrain" && scene === "route" && (
        <label className="switch"><input type="checkbox" checked={dusk} disabled={!!night} onChange={(e) => setDusk(e.target.checked)} /><span>{t("dusk")}</span></label>
      )}
      <label className="switch"><input type="checkbox" checked={accessories} onChange={(e) => setAccessories(e.target.checked)} /><span>{t("accessories")}</span></label>
      {mode === "terrain" && (
        <button type="button" className="btn btn--small btn--sound" aria-pressed={soundOn} title={t("soundHelp")} onClick={() => setSoundOn((o) => !o)}>
          <Icon name={soundOn ? "volume" : "mute"} size={15} /> {soundOn ? t("soundOn") : t("sound")}
        </button>
      )}
      <button type="button" className="btn btn--small" onClick={shoot4k} disabled={!hasWebgl || busy}>
        <Icon name="camera" size={15} /> {busy ? t("loading") : t("capture4k")}
      </button>
      {canRecord && (
        <button type="button" className="btn btn--small" onClick={record} disabled={!hasWebgl || recording}>
          <Icon name="video" size={15} /> {recording ? t("recording") : t("record")}
        </button>
      )}
    </>
  );

  const toolsMenu = (
    <div className="vz__tools">
      <button type="button" className={`vz__btn${toolsOpen ? " vz__btn--on" : ""}`} aria-expanded={toolsOpen} onClick={() => setToolsOpen((o) => !o)}>
        <Icon name="tool" size={16} /> {t("tools")}
      </button>
      {toolsOpen && <div className="vz__pop" role="group" aria-label={t("tools")}>{toolsButtons}</div>}
    </div>
  );

  return (
    <section className={`viewer vz vz--${mode}`} aria-label={t("viewer")}>
      {mode === "details" && (
        <div className="vz__chips" role="group" aria-label={t("parts")}>
          {visibleParts.map((p) => (
            <button key={p.id} type="button" className={`chip${activeId === p.id ? " chip--on" : ""}`} aria-pressed={activeId === p.id} onClick={() => choose(p.id, true)}>
              <span className="part-btn__n">{p.n}</span> {p.name[lang]}
            </button>
          ))}
          <label className="switch vz__switch"><input type="checkbox" checked={explode} onChange={(e) => setExplode(e.target.checked)} /><span>{t("explode")}</span></label>
        </div>
      )}
      {mode === "diagnostic" && (
        <div className="vz__chips" role="group" aria-label={t("diagFilter")}>
          {[["all", t("diagAllParts")], ["good", t("diagGood")], ["bad", t("diagBad")]].map(([id, label]) => (
            <button key={id} type="button" className={`chip chip--${id}${tone === id ? " chip--on" : ""}`} aria-pressed={tone === id} onClick={() => setTone(id)}>{label}</button>
          ))}
          <span className="vz__sep" aria-hidden="true" />
          {visibleParts.map((p) => (
            <button key={p.id} type="button" className={`chip chip--part${activeId === p.id ? " chip--on" : ""}`} aria-pressed={activeId === p.id} onClick={() => choose(p.id, true)} disabled={dimmed(p.id)}>
              <span className={`legend__dot legend__dot--${partTone(partReviews?.[p.id])}`} aria-hidden="true" /> {p.name[lang]}
            </button>
          ))}
        </div>
      )}

      <div className={`vz__body${isSplit ? " vz__body--split" : ""}`}>
        <div className={`viewer__stage viewer__stage--${scene}`}>
          {hasWebgl ? (
            <Canvas
              shadows
              dpr={[1, 2]}
              camera={{ position: VIEWS.all.position, fov: 35, near: 0.01, far: 200 }}
              gl={{ antialias: true, alpha: true, preserveDrawingBuffer: true, toneMapping: THREE.ACESFilmicToneMapping, outputColorSpace: THREE.SRGBColorSpace }}
              onPointerMissed={() => setSelected(null)}
              aria-label={t("viewerHelp")}
              role="img"
              style={{ cursor: hovered ? "pointer" : "grab" }}
            >
              <StudioEnvironment intensity={scene === "studio" ? 1 : mode === "terrain" ? 0.3 : dusk ? 0.25 : 0.6} />
              <Motion motion={motion} speed={speed} paused={!moving || reducedMotion} />
              <Suspense fallback={null}>
                {scene === "studio" && <StudioScene />}
                {mode === "terrain" && <NeonScene motion={motion} theme={neonTheme} />}
                {mode !== "terrain" && scene === "route" && <RouteScene motion={motion} dusk={dusk} />}
                {mode !== "terrain" && scene === "trail" && <TrailScene motion={motion} night={!!night} />}
                <TerrainRig motion={motion} active={mode !== "terrain" && scene === "trail"} variant={variant}>
                  <BikeContext.Provider value={ctx}>
                    <BikeModel frameColor={frameColor} offsets={offsets} accessoryOffsets={accessoryOffsets} />
                  </BikeContext.Provider>
                  {!studio && mode !== "terrain" && <Rider motion={motion} selected={selected} onSelect={(id) => choose(id)} variant={variant} />}
                  {!studio && mode !== "terrain" && dusk && accessories && <HeadLight />}
                </TerrainRig>
              </Suspense>
              <OrbitControls makeDefault enableZoom={false} enableDamping autoRotate={autoRotate && !reducedMotion} autoRotateSpeed={1.6} minDistance={0.35} maxDistance={studio ? 4 : 7} maxPolarAngle={Math.PI / 2 - 0.03} target={VIEWS.all.target} />
              <CameraRig goalKey={goalKey} preset={preset} scale={(studio && explode && view === "all" ? 1.3 : 1) * (view === "all" || view === "follow" ? (mode === "atelier" ? 1.3 : 1.12) : 1.08) * zoom} reducedMotion={reducedMotion} />
              {studio && showMarkers && <MarkerTracker parts={visibleParts} groups={groups} buttons={markerEls} variant={variant} />}
              <CaptureBridge apiRef={capture} />
              {scene === "trail" && (variant.forkTravel > 0 || variant.rearTravel > 0) && <SuspGauge motion={motion} variant={variant} el={gaugeEl} t={t} />}
            </Canvas>
          ) : (
            <div className="viewer__fallback">
              <p>{t("noWebgl")}</p>
              <div className="gallery gallery--small">
                {(images || []).slice(0, 4).map((src) => (
                  <img key={src} src={src} alt="" loading="lazy" />
                ))}
              </div>
            </div>
          )}

          {hasWebgl && studio && showMarkers && (
            <div className="markers">
              {visibleParts.map((p) => {
                const label = `${p.name[lang]}${partReviews?.[p.id]?.count ? ` — ${t(`leg_${partTone(partReviews[p.id])}`)}` : ""}`;
                return (
                  <button
                    key={p.id}
                    ref={(el) => {
                      if (el) markerEls.current.set(p.id, el);
                      else markerEls.current.delete(p.id);
                    }}
                    type="button"
                    className={`marker marker--${mode === "diagnostic" || mode === "atelier" ? partTone(partReviews?.[p.id]) : "none"}${activeId === p.id ? " marker--active" : ""}${dimmed(p.id) ? " marker--dim" : ""}`}
                    style={{ visibility: "hidden" }}
                    onClick={() => choose(p.id)}
                    aria-label={label}
                    title={label}
                  >
                    {p.n}
                  </button>
                );
              })}
            </div>
          )}

          {isFull && mode !== "terrain" && (
            <div className="vz__left">
              {children}
            </div>
          )}

          {mode === "atelier" && activePart && (
            <div className="vz__right vz__right--part">
              <PartPanel selectedId={activeId} level={level} facts={facts} suggestions={suggestions} lang={lang} t={t} onClose={selected ? () => setSelected(null) : null} variant={variant} partReviews={partReviews} reviewsTotal={reviewsTotal} staticLayout showReviews={false} />
            </div>
          )}

          {mode === "terrain" && (
            <div className="vz__scenes" role="group" aria-label={t("scenes")}>
              {[["alpine", t("terrainRoute")], ["gravel", t("terrainTrail")], ["city", t("terrainCity")]].map(([id, label]) => (
                <button key={id} type="button" className={`vz__btn${neonTheme === id ? " vz__btn--on" : ""}`} aria-pressed={neonTheme === id} onClick={() => pickTerrain(id)}>{label}</button>
              ))}
            </div>
          )}

          {isFull && mode !== "terrain" && (
            <div className="vz__dock">
              {mode === "atelier" ? (
                <>
                  <div className="vz__group" role="group" aria-label={t("explode")}>
                    <button type="button" className={`vz__btn${explode ? " vz__btn--on" : ""}`} aria-pressed={explode} onClick={() => setExplode(true)}>{t("explodeBtn")}</button>
                    <button type="button" className={`vz__btn${!explode ? " vz__btn--on" : ""}`} aria-pressed={!explode} onClick={() => setExplode(false)}>{t("assembleBtn")}</button>
                  </div>
                  <button type="button" className={`vz__btn${autoRotate ? " vz__btn--on" : ""}`} aria-pressed={autoRotate} disabled={reducedMotion} onClick={() => setAutoRotate((r) => !r)}>
                    <Icon name="studio" size={16} /> {t("rotate360")}
                  </button>
                  <div className="vz__group">
                    <button type="button" className="vz__btn vz__btn--sq" aria-label={t("zoomOut")} title={t("zoomOut")} onClick={() => setZoom((z) => Math.min(1.6, +(z + 0.15).toFixed(2)))}>−</button>
                    <button type="button" className="vz__btn vz__btn--sq" aria-label={t("zoomIn")} title={t("zoomIn")} onClick={() => setZoom((z) => Math.max(0.55, +(z - 0.15).toFixed(2)))}>+</button>
                  </div>
                </>
              ) : (
                <>
                  <div className="vz__group" role="group" aria-label={t("scenes")}>
                    {[["route", t("sceneRoute"), "flag"], ["trail", t("sceneTrail"), "mountain"]].map(([id, label, icon]) => (
                      <button key={id} type="button" className={`vz__btn${scene === id ? " vz__btn--on" : ""}`} aria-pressed={scene === id} onClick={() => switchScene(id)}>
                        <Icon name={icon} size={16} /> {label}
                      </button>
                    ))}
                  </div>
                  <label className="range range--dock">
                    <span>{t("speed")} : <strong>{speedKmh} km/h</strong></span>
                    <input type="range" min="0" max={scene === "route" ? 45 : 30} step="1" value={speedKmh} disabled={reducedMotion} onChange={(e) => setSpeedKmh(Number(e.target.value))} />
                  </label>
                </>
              )}
              {toolsMenu}
            </div>
          )}

          {mode === "atelier" && cta && <div className="vz__cta">{cta}</div>}
          {recording && <p className="rec" role="status">● {t("recording")}</p>}

          {mode === "diagnostic" && hasWebgl && showMarkers && partReviews && Object.keys(partReviews).length > 0 && (
            <ul className="legend legend--static" aria-label={t("legTitle")}>
              {["good", "mixed", "bad", "none"].map((k) => (
                <li key={k}><span className={`legend__dot legend__dot--${k}`} aria-hidden="true" />{t(`leg_${k}`)}</li>
              ))}
            </ul>
          )}
        </div>

        {mode === "details" && (
          <PartPanel selectedId={activeId} level={level} facts={facts} suggestions={suggestions} lang={lang} t={t} onClose={selected ? () => setSelected(null) : null} variant={variant} partReviews={partReviews} reviewsTotal={reviewsTotal} staticLayout showReviews={false} />
        )}
        {mode === "diagnostic" && <DiagPanel part={activePart} stat={partReviews?.[activePart?.id]} total={reviewsTotal} lang={lang} t={t} />}
      </div>
      {reducedMotion && mode === "terrain" ? <p className="small muted vz__note">{t("motionOff")}</p> : null}
    </section>
  );
}
