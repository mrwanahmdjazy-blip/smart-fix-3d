import { Suspense, useEffect, useMemo, useRef, useState, type MutableRefObject } from "react";
import { Canvas, useFrame, useLoader, useThree } from "@react-three/fiber";
import * as THREE from "three";
import gsap from "gsap";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { staticUrl } from "../api";
import { useI18n } from "../i18n";
import type { ComponentInfo, DeviceModelInfo } from "../types";
import { Icon } from "../components/Icons";
import MODEL_STYLES from "./model_styles.json";

const MODEL_PALETTES = MODEL_STYLES as Record<string, Record<string, string>>;

export type ViewMode = "normal" | "exploded" | "cutaway" | "xray" | "internal" | "isolated";
export type CameraPreset = "iso" | "front" | "side" | "top";

export interface SuspectMarker {
  slug: string;
  confidence: number;
}

interface Style { color: string; metalness: number; roughness: number; emissive?: string; emissiveIntensity?: number }

const STYLES: Record<string, Style> = {
  frame: { color: "#9ba7b6", metalness: 0.92, roughness: 0.26 },
  mid_frame: { color: "#8f9dad", metalness: 0.92, roughness: 0.28 },
  interior: { color: "#2b3441", metalness: 0.05, roughness: 0.85 },
  chassis: { color: "#9ba7b6", metalness: 0.9, roughness: 0.28 },
  screen_lid: { color: "#8e9aab", metalness: 0.9, roughness: 0.28 },
  back_glass: { color: "#0c1d33", metalness: 0.35, roughness: 0.1 },
  display: { color: "#07192f", metalness: 0.15, roughness: 0.1, emissive: "#0d5f9c", emissiveIntensity: 0.45 },
  display_panel: { color: "#07192f", metalness: 0.15, roughness: 0.1, emissive: "#0d5f9c", emissiveIntensity: 0.45 },
  windows: { color: "#09203a", metalness: 0.4, roughness: 0.08, emissive: "#0d4d7a", emissiveIntensity: 0.2 },
  battery: { color: "#1b2432", metalness: 0.25, roughness: 0.5 },
  logic_board: { color: "#0b3c35", metalness: 0.25, roughness: 0.48, emissive: "#0c6b63", emissiveIntensity: 0.12 },
  motherboard: { color: "#0b3040", metalness: 0.25, roughness: 0.48, emissive: "#0c566b", emissiveIntensity: 0.12 },
  control_board: { color: "#0b3c35", metalness: 0.25, roughness: 0.48, emissive: "#0c6b63", emissiveIntensity: 0.12 },
  rear_camera: { color: "#0d1119", metalness: 0.45, roughness: 0.3 },
  front_camera: { color: "#0d1119", metalness: 0.45, roughness: 0.3 },
  charging_port: { color: "#b9c4d0", metalness: 0.95, roughness: 0.22 },
  speaker: { color: "#2a3545", metalness: 0.6, roughness: 0.4 },
  speakers: { color: "#2a3545", metalness: 0.6, roughness: 0.4 },
  wireless_coil: { color: "#d9853f", metalness: 0.9, roughness: 0.3 },
  keyboard: { color: "#111a28", metalness: 0.25, roughness: 0.55 },
  trackpad: { color: "#0e1d31", metalness: 0.3, roughness: 0.12 },
  hinge: { color: "#374355", metalness: 0.8, roughness: 0.35 },
  cpu: { color: "#212d3d", metalness: 0.45, roughness: 0.3, emissive: "#24a6c9", emissiveIntensity: 0.12 },
  gpu: { color: "#1d2a3c", metalness: 0.45, roughness: 0.3, emissive: "#24a6c9", emissiveIntensity: 0.12 },
  ram: { color: "#0d4040", metalness: 0.25, roughness: 0.45 },
  ssd: { color: "#2b3a4d", metalness: 0.65, roughness: 0.35 },
  cooling_fan: { color: "#3a485c", metalness: 0.75, roughness: 0.35 },
  fan: { color: "#3a485c", metalness: 0.75, roughness: 0.35 },
  heat_pipes: { color: "#d9853f", metalness: 0.88, roughness: 0.3 },
  body: { color: "#0d3d6b", metalness: 0.78, roughness: 0.22 },
  wheels: { color: "#14181e", metalness: 0.2, roughness: 0.88 },
  brake_discs: { color: "#bcc7d3", metalness: 0.95, roughness: 0.22 },
  engine_block: { color: "#3a4658", metalness: 0.8, roughness: 0.36 },
  radiator: { color: "#8795a7", metalness: 0.85, roughness: 0.3 },
  coolant_reservoir: { color: "#cfe6f6", metalness: 0.1, roughness: 0.3, emissive: "#2a7fa8", emissiveIntensity: 0.08 },
  battery_12v: { color: "#1c2634", metalness: 0.35, roughness: 0.5 },
  alternator: { color: "#97a4b4", metalness: 0.9, roughness: 0.28 },
  transmission: { color: "#4a586b", metalness: 0.8, roughness: 0.35 },
  exhaust: { color: "#7b8797", metalness: 0.88, roughness: 0.3 },
  front_suspension: { color: "#d9853f", metalness: 0.85, roughness: 0.32 },
  steering_rack: { color: "#465468", metalness: 0.8, roughness: 0.35 },
  cabinet: { color: "#8b97a6", metalness: 0.86, roughness: 0.3 },
  doors: { color: "#96a2b1", metalness: 0.88, roughness: 0.28 },
  door_seal: { color: "#1c222b", metalness: 0.05, roughness: 0.85 },
  shelves: { color: "#d5e5f2", metalness: 0.1, roughness: 0.25 },
  compressor: { color: "#2e3a4a", metalness: 0.75, roughness: 0.4 },
  condenser_coils: { color: "#d9853f", metalness: 0.9, roughness: 0.3 },
  evaporator_coils: { color: "#c1ccd7", metalness: 0.92, roughness: 0.25 },
  defrost_heater: { color: "#e0763a", metalness: 0.7, roughness: 0.35, emissive: "#b93a12", emissiveIntensity: 0.12 },
  thermostat: { color: "#dbe7f1", metalness: 0.1, roughness: 0.4 },
};

const DEFAULT_STYLE: Style = { color: "#8898ad", metalness: 0.65, roughness: 0.4 };

// Visibility-tuned device finishes. These remain realistic device materials (metal, glass, plastic, PCB),
// not UI palette colours, but they are bright enough to read clearly on the dark laboratory stage.
const TUNED_COLORS: Record<string, string> = {
  frame: "#b9c3cf", chassis: "#b3bdc9", screen_lid: "#aab5c2", back_glass: "#1a2f49",
  display: "#0c2947", display_panel: "#0c2947", windows: "#143453", battery: "#303d4f",
  logic_board: "#125046", motherboard: "#114458", control_board: "#125046",
  rear_camera: "#222c3a", front_camera: "#222c3a", speaker: "#46546a", speakers: "#46546a",
  keyboard: "#222e3e", trackpad: "#1a2f48", cpu: "#2c3b4f", gpu: "#28374b", ram: "#135154",
  ssd: "#3a4b61", cooling_fan: "#4e5f77", fan: "#4e5f77", body: "#2066aa",
  wheels: "#262d37", engine_block: "#52627a", radiator: "#9aa9bb", battery_12v: "#324052",
  transmission: "#5d6d83", exhaust: "#8d9aaa", steering_rack: "#586980",
  cabinet: "#a9b5c4", doors: "#b8c3d1", door_seal: "#2a323e", compressor: "#3d4c60",
  shelves: "#e2eef8", thermostat: "#e7eff7", hinge: "#4d5c72", charging_port: "#c8d2dd",
  heat_pipes: "#e0904a", wireless_coil: "#e0904a", condenser_coils: "#e0904a",
  front_suspension: "#e0904a", defrost_heater: "#ef8a4a", brake_discs: "#cdd6df",
  alternator: "#a8b4c3", coolant_reservoir: "#d8ecfa", mid_frame: "#9aa8b8", interior: "#3a4352",
};
Object.entries(TUNED_COLORS).forEach(([slug, color]) => { const style = STYLES[slug]; if (style) style.color = color; });
const SCREEN_STYLE = STYLES.display;
if (SCREEN_STYLE) { SCREEN_STYLE.emissive = "#2f7fc2"; SCREEN_STYLE.emissiveIntensity = 0.32; }
const PANEL_STYLE = STYLES.display_panel;
if (PANEL_STYLE) { PANEL_STYLE.emissive = "#2f7fc2"; PANEL_STYLE.emissiveIntensity = 0.32; }
const GLASS_STYLE = STYLES.windows;
if (GLASS_STYLE) { GLASS_STYLE.emissive = "#2b628c"; GLASS_STYLE.emissiveIntensity = 0.28; }

interface PreparedPart {
  mesh: THREE.Mesh;
  material: THREE.MeshStandardMaterial;
  edges: THREE.LineSegments;
  comp: ComponentInfo;
  role: "shell" | "internal";
  base: THREE.Vector3;
  dir: THREE.Vector3;
  distance: number;
  explodePos: THREE.Vector3;
  localRadius: number;
  baseColor: string;
}

// Hand-tuned exploded layouts. Offsets are multiples of the model radius and are designed
// so parts line up like a technical diagram and no part hides behind another.
type ExplodeRow = [number, number, number];
const EXPLODE_PLANS: Record<string, Record<string, ExplodeRow>> = {
  // Flat devices fan out to the screen-right along a diagonal row so every layer stays visible.
  smartphone: {
    back_glass: [-1.62, 0, 1.2], wireless_coil: [-1.08, 0, 0.8], battery: [-0.54, 0, 0.4],
    rear_camera: [-0.81, 0.9, 0.6], logic_board: [0.06, 0.12, 0], frame: [0.54, 0, -0.4],
    speaker: [0.76, -0.95, -0.56], charging_port: [0.81, 0.95, -0.6],
    mid_frame: [-0.26, 0.03, 0.2], display: [1.08, 0, -0.8], front_camera: [1.35, 0.85, -1.0],
  },
  laptop: {
    chassis: [0, -0.46, 0], motherboard: [0, 0.14, 0], battery: [0, 0.16, 0.14],
    cpu: [-0.06, 0.34, 0], gpu: [0.06, 0.34, 0], ram: [0.06, 0.42, 0],
    ssd: [-0.06, 0.54, 0], cooling_fan: [0, 0.38, 0], heat_pipes: [0, 0.58, 0.04],
    speakers: [0, 0.62, 0], keyboard: [0, 0.68, 0.14], trackpad: [0, 0.68, 0.3],
    hinge: [0, 0, -0.24], screen_lid: [0, 0.1, -0.5], display_panel: [0, 0.1, -0.36],
  },
  car: {
    body: [0, 0.44, 0], windows: [0, 0.72, 0], interior: [0.34, 0.56, -0.34],
    wheels: [0, -0.3, 0], brake_discs: [0.38, -0.42, 0.26],
    engine_block: [0.34, -0.02, 0], radiator: [0.62, -0.02, 0],
    coolant_reservoir: [0.55, 0.22, 0.34], battery_12v: [0.25, 0.12, -0.36],
    alternator: [0.46, -0.1, -0.34], transmission: [-0.08, -0.2, 0],
    exhaust: [-0.02, -0.32, -0.3], front_suspension: [0.16, -0.4, 0],
    steering_rack: [0.3, -0.24, 0.12],
  },
  refrigerator: {
    condenser_coils: [-0.52, 0, 0.39], compressor: [-0.68, -0.62, 0.51], control_board: [-0.26, 0.75, 0.2],
    evaporator_coils: [0.31, 0.08, -0.23], fan: [0.31, 0.66, -0.23], defrost_heater: [0.31, -0.24, -0.23],
    shelves: [0.83, 0.04, -0.62], thermostat: [0.99, 0.62, -0.74],
    door_seal: [1.25, 0, -0.93], doors: [1.72, 0.02, -1.28],
  },
};

export default function Viewer3D({
  model, mode, selectedSlug, onSelect, suspects, preset, resetSignal, captureRef, onReady,
}: {
  model: DeviceModelInfo;
  mode: ViewMode;
  selectedSlug: string | null;
  onSelect: (slug: string | null) => void;
  suspects: SuspectMarker[];
  preset: CameraPreset;
  resetSignal: number;
  captureRef: MutableRefObject<(() => string | null) | null>;
  onReady?: () => void;
}) {
  const { t, tl, percent } = useI18n();
  const url = staticUrl(model.asset?.file_url);
  const [ready, setReady] = useState(false);
  const [, setRadius] = useState(2);
  const markerEls = useRef<Record<string, HTMLButtonElement | null>>({});
  const partsRef = useRef<PreparedPart[]>([]);
  const markerList = useMemo(() => {
    const list: { slug: string; confidence: number | null; selected: boolean }[] = suspects.map((s) => ({ slug: s.slug, confidence: s.confidence, selected: s.slug === selectedSlug }));
    if (selectedSlug && !list.some((m) => m.slug === selectedSlug)) list.push({ slug: selectedSlug, confidence: null, selected: true });
    return list.filter((m) => model.components.some((c) => c.slug === m.slug));
  }, [suspects, selectedSlug, model.components]);

  useEffect(() => { setReady(false); partsRef.current = []; }, [model.id, model.asset?.file_url]);

  return (
    <div className="viewer-shell">
      <Canvas
        shadows
        dpr={[1, 1.75]}
        performance={{ min: 0.5 }}
        camera={{ position: [3.2, 2.2, 4.0], fov: 38, near: 0.05, far: 120 }}
        gl={{ antialias: true, alpha: true, preserveDrawingBuffer: true, powerPreference: "high-performance", toneMapping: THREE.ACESFilmicToneMapping, toneMappingExposure: 1.2 }}
        onCreated={({ gl, scene, camera }) => {
          gl.outputColorSpace = THREE.SRGBColorSpace;
          gl.localClippingEnabled = true;
          captureRef.current = () => {
            try { gl.render(scene, camera); return gl.domElement.toDataURL("image/png"); } catch { return null; }
          };
        }}
        onPointerMissed={() => onSelect(null)}
      >
        <Suspense fallback={null}>
          {url ? (
            <ModelContent
              url={url} model={model} mode={mode} selectedSlug={selectedSlug} onSelect={onSelect} suspects={suspects}
              preset={preset} resetSignal={resetSignal} markerEls={markerEls} partsRef={partsRef}
              onLoaded={(r) => { setRadius(r); setReady(true); onReady?.(); }}
            />
          ) : null}
        </Suspense>
      </Canvas>

      {!ready && (
        <div className="viewer-loading">
          <span className="spinner" />
          <strong>{t("Loading 3D model…", "جارٍ تحميل النموذج ثلاثي الأبعاد…")}</strong>
          <small>{url ? t("Preparing geometry and materials", "تجهيز الهندسة والمواد") : t("No 3D asset is linked to this model", "لا يوجد أصل ثلاثي الأبعاد مرتبط بهذا الطراز")}</small>
        </div>
      )}

      <div className="viewer-markers" aria-label={t("Component markers", "علامات المكونات")}>
        {markerList.map((m, i) => {
          const comp = model.components.find((c) => c.slug === m.slug);
          if (!comp) return null;
          return (
            <button
              key={m.slug}
              ref={(el) => { markerEls.current[m.slug] = el; }}
              className={`v-marker ${m.selected ? "selected" : "suspect"} ${m.confidence !== null && m.confidence >= 0.65 ? "high" : ""}`}
              onClick={() => onSelect(m.slug)}
              title={tl(comp.name_en, comp.name_ar)}
            >
              <span className="v-marker-pin">{m.selected ? <Icon name="focus" size={13} /> : i + 1}</span>
              <span className="v-marker-label">
                <strong>{tl(comp.name_en, comp.name_ar)}</strong>
                {m.confidence !== null && <small>{t("suspect", "مشتبه به")} · {percent(m.confidence)}</small>}
              </span>
            </button>
          );
        })}
      </div>

    </div>
  );
}

function ModelContent({
  url, model, mode, selectedSlug, onSelect, suspects, preset, resetSignal, markerEls, partsRef, onLoaded,
}: {
  url: string; model: DeviceModelInfo; mode: ViewMode; selectedSlug: string | null; onSelect: (slug: string | null) => void;
  suspects: SuspectMarker[]; preset: CameraPreset; resetSignal: number;
  markerEls: MutableRefObject<Record<string, HTMLButtonElement | null>>; partsRef: MutableRefObject<PreparedPart[]>;
  onLoaded: (radius: number) => void;
}) {
  const gltf = useLoader(GLTFLoader, url);
  const clipPlane = useMemo(() => new THREE.Plane(new THREE.Vector3(1, 0, 0), 0.04), [model.id]);
  const onLoadedRef = useRef(onLoaded);
  onLoadedRef.current = onLoaded;

  const built = useMemo(() => {
    const clone = gltf.scene.clone(true);
    clone.updateMatrixWorld(true);
    const bounds = new THREE.Box3().setFromObject(clone);
    const center = bounds.getCenter(new THREE.Vector3());
    const size = bounds.getSize(new THREE.Vector3());
    const r = Math.max(0.1, bounds.getBoundingSphere(new THREE.Sphere()).radius);
    const found: { mesh: THREE.Mesh; comp: ComponentInfo }[] = [];
    clone.traverse((obj) => {
      const mesh = obj as THREE.Mesh;
      if (!mesh.isMesh) return;
      const rawName = mesh.name || mesh.parent?.name || "";
      const clean = rawName.replace(/_mesh$/, "");
      const comp = model.components.find((c) => c.node_name === rawName || c.slug === rawName || c.node_name === clean || c.slug === clean);
      if (comp) found.push({ mesh, comp });
    });
    const prepared: PreparedPart[] = [];
    const edgesOut: THREE.LineSegments[] = [];
    const plan = EXPLODE_PLANS[model.category_slug] || {};
    found.forEach(({ mesh, comp }, index) => {
      mesh.updateWorldMatrix(true, false);
      const world = mesh.matrixWorld.clone();
      mesh.removeFromParent();
      world.decompose(mesh.position, mesh.quaternion, mesh.scale);
      mesh.position.sub(center);
      if (mesh.geometry && !mesh.geometry.boundingBox) mesh.geometry.computeBoundingBox();
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      const style = STYLES[comp.slug] || DEFAULT_STYLE;
      const palette = MODEL_PALETTES[model.slug] || {};
      const keepScreenTone = comp.slug === "display" || comp.slug === "display_panel" || comp.slug === "windows";
      const baseColor = keepScreenTone ? style.color : (palette[comp.slug] || style.color);
      const material = new THREE.MeshStandardMaterial({
        color: baseColor, metalness: style.metalness, roughness: style.roughness,
        emissive: style.emissive || "#000000", emissiveIntensity: style.emissiveIntensity ?? 0, envMapIntensity: 1.15,
      });
      mesh.material = material;
      const edges = new THREE.LineSegments(
        new THREE.EdgesGeometry(mesh.geometry, 32),
        new THREE.LineBasicMaterial({ color: 0x3cc495, transparent: true, opacity: 0.3, depthWrite: false }),
      );
      edges.visible = false;
      edges.renderOrder = 2;
      edges.raycast = () => undefined;
      mesh.add(edges);
      edgesOut.push(edges);
      const role: "shell" | "internal" = (comp.specs?.role as string) === "shell" ? "shell" : "internal";
      const base = mesh.position.clone();
      const dir = base.clone();
      if (dir.length() < 0.04) dir.copy(role === "shell" ? new THREE.Vector3(0, 0, -1) : new THREE.Vector3(0, 0.2, 1));
      dir.normalize();
      const distance = r * (role === "internal" ? 0.52 : 0.1) * (0.72 + (index % 3) * 0.17);
      const row = plan[comp.slug];
      const explodePos = row
        ? base.clone().add(new THREE.Vector3(row[0] * r, row[1] * r, row[2] * r))
        : base.clone().addScaledVector(dir, distance);
      mesh.geometry.computeBoundingSphere();
      const localRadius = mesh.geometry.boundingSphere?.radius ?? r * 0.25;
      prepared.push({ mesh, material, edges, comp, role, base, dir, distance, explodePos, localRadius, baseColor });
    });
    partsRef.current = prepared;
    const eb = new THREE.Box3();
    prepared.forEach((p) => {
      const ext = p.localRadius * 0.85;
      eb.expandByPoint(p.explodePos.clone().addScalar(ext));
      eb.expandByPoint(p.explodePos.clone().addScalar(-ext));
    });
    const ebSphere = eb.getBoundingSphere(new THREE.Sphere());
    const explodedRadius = Math.max(0.1, ebSphere.radius);
    const explodedCenter = eb.getCenter(new THREE.Vector3());
    return { parts: prepared, edgesList: edgesOut, r, g: -size.y / 2 - r * 0.045, explodedRadius, explodedCenter, explodedMinY: eb.min.y };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [gltf, model.id, model.asset?.file_url]);
  const { parts, edgesList } = built;
  const [radius, setRadius] = useState(built.r);
  const [groundY, setGroundY] = useState(built.g);
  const exploded = mode === "exploded";

  // Notify the parent after commit, never during render.
  useEffect(() => {
    setRadius(built.r);
    setGroundY(built.g);
    partsRef.current = built.parts;
    onLoadedRef.current(built.r);
  }, [built, partsRef]);

  useEffect(() => {
    return () => {
      edgesList.forEach((e) => { e.geometry.dispose(); (e.material as THREE.Material).dispose(); });
      parts.forEach((p) => p.material.dispose());
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [edgesList]);

  return (
    <>
      <LightingRig />
      <CameraRig radius={exploded ? built.explodedRadius * 0.95 : radius} center={exploded ? built.explodedCenter : ZERO} preset={preset} resetSignal={resetSignal} />
      <group>
        {parts.map((part) => (
          <PartMesh
            key={part.comp.slug} part={part} mode={mode} selectedSlug={selectedSlug}
            suspect={suspects.find((s) => s.slug === part.comp.slug) || null}
            clipPlane={clipPlane} onSelect={onSelect}
          />
        ))}
      </group>
      <FaultPath parts={parts} suspects={suspects} radius={radius} />
      <Ground radius={exploded ? built.explodedRadius * 0.82 : radius} groundY={exploded ? Math.min(groundY, built.explodedMinY - radius * 0.03) : groundY} />
      <MarkerProjector parts={parts} markers={suspects} selectedSlug={selectedSlug} markerEls={markerEls} />
    </>
  );
}

const ZERO = new THREE.Vector3();

function LightingRig() {
  const { gl, scene } = useThree();
  useEffect(() => {
    const pmrem = new THREE.PMREMGenerator(gl);
    const room = new RoomEnvironment();
    const env = pmrem.fromScene(room, 0.04);
    scene.environment = env.texture;
    scene.environmentIntensity = 1.05;
    return () => { scene.environment = null; env.dispose(); pmrem.dispose(); };
  }, [gl, scene]);
  return (
    <>
      <hemisphereLight args={["#eef5e6", "#101712", 0.7]} />
      <ambientLight intensity={0.45} />
      <directionalLight position={[4.5, 7, 5]} intensity={2.9} color="#f7faf2" castShadow shadow-mapSize-width={1024} shadow-mapSize-height={1024} shadow-bias={-0.0004} />
      <directionalLight position={[-5, 2.5, -4]} intensity={1.5} color="#a8e0c4" />
      <pointLight position={[0, -1.0, 4]} intensity={10} color="#9fe0c0" distance={14} />
    </>
  );
}

function CameraRig({ radius, center, preset, resetSignal }: { radius: number; center: THREE.Vector3; preset: CameraPreset; resetSignal: number }) {
  const { camera, gl, size } = useThree();
  const controls = useMemo(() => new OrbitControls(camera, gl.domElement), [camera, gl]);
  useEffect(() => {
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.enablePan = true;
    controls.screenSpacePanning = true;
    controls.rotateSpeed = 0.78;
    controls.zoomSpeed = 0.85;
    controls.panSpeed = 0.75;
    controls.minDistance = radius * 0.35;
    controls.maxDistance = radius * 9;
    controls.minPolarAngle = 0.08;
    controls.maxPolarAngle = Math.PI - 0.08;
    controls.update();
    // Dispose only when the controls instance itself changes, never on radius/mode changes,
    // otherwise OrbitControls removes its pointer listeners and rotation stops working.
    return () => controls.dispose();
  }, [controls]);
  useEffect(() => {
    controls.minDistance = radius * 0.35;
    controls.maxDistance = radius * 9;
    controls.update();
  }, [controls, radius]);
  useFrame(() => controls.update());
  useEffect(() => {
    // Fit the whole bounding sphere inside the vertical and horizontal field of view.
    const cam = camera as THREE.PerspectiveCamera;
    const vFov = THREE.MathUtils.degToRad(cam.fov || 38);
    const aspect = cam.aspect || 1;
    const narrow = aspect < 0.85 ? 0.85 / Math.max(0.45, aspect) : 1;
    const dist = Math.max(radius * 1.5, (radius / Math.sin(vFov / 2)) * narrow * 1.08);
    const pos: Record<CameraPreset, [number, number, number]> = {
      iso: [dist * 0.6, dist * 0.38, dist * 0.72],
      front: [0, dist * 0.08, dist],
      side: [dist, dist * 0.08, 0.001],
      top: [0, dist, dist * 0.14],
    };
    const p = pos[preset] || pos.iso;
    const cx = center.x, cy = center.y, cz = center.z;
    gsap.to(camera.position, { x: cx + p[0], y: cy + p[1], z: cz + p[2], duration: 0.9, ease: "power3.inOut", overwrite: "auto", onUpdate: () => controls.update() });
    gsap.to(controls.target, { x: cx, y: cy, z: cz, duration: 0.9, ease: "power3.inOut", overwrite: "auto", onUpdate: () => controls.update() });
  }, [preset, resetSignal, radius, center.x, center.y, center.z, camera, controls, size.width, size.height]);
  return null;
}

function PartMesh({
  part, mode, selectedSlug, suspect, clipPlane, onSelect,
}: {
  part: PreparedPart; mode: ViewMode; selectedSlug: string | null; suspect: SuspectMarker | null;
  clipPlane: THREE.Plane; onSelect: (slug: string | null) => void;
}) {
  const { mesh, comp, role, base, material, edges, baseColor } = part;
  const slug = comp.slug;
  const isSelected = selectedSlug === slug;
  const suspectConfidence = suspect?.confidence ?? null;

  useEffect(() => {
    const style = STYLES[slug] || DEFAULT_STYLE;
    material.color.set(baseColor || style.color);
    material.metalness = style.metalness;
    material.roughness = style.roughness;
    material.emissive.set(style.emissive || "#000000");
    material.emissiveIntensity = style.emissiveIntensity ?? 0;
    material.transparent = false;
    material.opacity = 1;
    material.depthWrite = true;
    material.depthTest = true;
    material.clippingPlanes = [];
    material.envMapIntensity = 1.15;
    material.side = THREE.FrontSide;
    let visible = true;
    let edgeVisible = false;

    if (mode === "normal") {
      visible = role === "shell";
    } else if (mode === "exploded") {
      edgeVisible = true;
    } else if (mode === "internal") {
      if (role === "shell") { material.transparent = true; material.opacity = 0.18; material.depthWrite = false; }
      else { edgeVisible = true; }
    } else if (mode === "xray") {
      material.transparent = true; material.depthWrite = false;
      material.color.set(role === "shell" ? "#bfe98a" : "#9be36f"); material.metalness = 0.2; material.roughness = 0.2;
      material.emissive.set("#4d8a1f"); material.emissiveIntensity = role === "shell" ? 0.18 : 0.45;
      material.opacity = role === "shell" ? 0.12 : 0.55;
      edgeVisible = true;
    } else if (mode === "cutaway") {
      material.clippingPlanes = [clipPlane];
      material.clipShadows = true;
      material.side = THREE.DoubleSide;
    } else if (mode === "isolated") {
      if (selectedSlug && selectedSlug !== slug) {
        material.transparent = true; material.opacity = 0.1; material.depthWrite = false;
      } else if (!selectedSlug && role === "shell") {
        material.transparent = true; material.opacity = 0.1; material.depthWrite = false;
      }
    }

    if (isSelected) {
      visible = true;
      if (material.transparent && material.opacity < 0.3) { material.transparent = false; material.opacity = 1; material.depthWrite = true; }
      material.emissive.set("#3cc495");
      material.emissiveIntensity = 0.95;
      material.color.lerp(new THREE.Color("#b9ecd8"), 0.22);
      edgeVisible = true;
    } else if (suspectConfidence !== null && visible) {
      material.emissive.set("#e7a84b");
      material.emissiveIntensity = 0.45 + suspectConfidence * 0.45;
      material.color.lerp(new THREE.Color("#e7a84b"), 0.12);
    }

    mesh.visible = visible;
    edges.visible = visible && edgeVisible;
    (edges.material as THREE.LineBasicMaterial).opacity = isSelected ? 0.8 : mode === "xray" ? 0.4 : mode === "exploded" ? 0.26 : 0.2;
    material.needsUpdate = true;
  }, [mode, isSelected, suspectConfidence, clipPlane, material, edges, mesh, role, slug]);

  useEffect(() => {
    const target = mode === "exploded" ? part.explodePos : base;
    gsap.to(mesh.position, { x: target.x, y: target.y, z: target.z, duration: 0.85, ease: "power3.inOut", overwrite: "auto" });
  }, [mode, base, part.explodePos, mesh]);

  return (
    <primitive
      object={mesh}
      onClick={(e: { stopPropagation: () => void }) => { e.stopPropagation(); if (mesh.visible) onSelect(slug); }}
      onPointerOver={(e: { stopPropagation: () => void }) => { e.stopPropagation(); if (mesh.visible) document.body.style.cursor = "pointer"; }}
      onPointerOut={() => { document.body.style.cursor = ""; }}
    />
  );
}

function Ground({ radius, groundY }: { radius: number; groundY: number }) {
  const ringGeometry = useMemo(() => new THREE.RingGeometry(radius * 1.22, radius * 1.245, 96), [radius]);
  useEffect(() => () => ringGeometry.dispose(), [ringGeometry]);
  return (
    <group position={[0, groundY, 0]}>
      <mesh rotation-x={-Math.PI / 2} receiveShadow>
        <circleGeometry args={[radius * 3.4, 64]} />
        <meshStandardMaterial color="#cfe9df" roughness={0.92} metalness={0.05} transparent opacity={0.6} />
      </mesh>
      <mesh rotation-x={-Math.PI / 2} position-y={0.006} geometry={ringGeometry}>
        <meshBasicMaterial color="#3cc495" transparent opacity={0.26} side={THREE.DoubleSide} depthWrite={false} />
      </mesh>
    </group>
  );
}

function FaultPath({ parts, suspects, radius }: { parts: PreparedPart[]; suspects: SuspectMarker[]; radius: number }) {
  const line = useMemo(() => {
    const geometry = new THREE.BufferGeometry();
    const material = new THREE.LineDashedMaterial({ color: 0xe7a84b, dashSize: Math.max(0.04, radius * 0.055), gapSize: Math.max(0.025, radius * 0.035), transparent: true, opacity: 0.85, depthTest: false });
    const obj = new THREE.Line(geometry, material);
    obj.frustumCulled = false;
    obj.renderOrder = 5;
    return obj;
  }, [radius]);
  useEffect(() => () => { line.geometry.dispose(); (line.material as THREE.Material).dispose(); }, [line]);
  useFrame(() => {
    const active = suspects.map((s) => parts.find((p) => p.comp.slug === s.slug)).filter((p): p is PreparedPart => Boolean(p));
    if (!active.length) { line.visible = false; return; }
    const points = active.map((p) => {
      p.mesh.getWorldPosition(new THREE.Vector3());
      return p.mesh.getWorldPosition(new THREE.Vector3()).add(new THREE.Vector3(0, radius * 0.15, 0));
    });
    if (points.length === 1) points.unshift(new THREE.Vector3(0, radius * 1.08, 0));
    line.geometry.setFromPoints(points);
    line.computeLineDistances();
    line.visible = true;
  });
  return <primitive object={line} />;
}

function MarkerProjector({
  parts, markers, selectedSlug, markerEls,
}: {
  parts: PreparedPart[]; markers: SuspectMarker[]; selectedSlug: string | null;
  markerEls: MutableRefObject<Record<string, HTMLButtonElement | null>>;
}) {
  const { camera, size } = useThree();
  const vec = useMemo(() => new THREE.Vector3(), []);
  useFrame(() => {
    const list = markers.map((m) => m.slug);
    if (selectedSlug && !list.includes(selectedSlug)) list.push(selectedSlug);
    for (const slug of list) {
      const el = markerEls.current[slug];
      const part = parts.find((p) => p.comp.slug === slug);
      if (!el) continue;
      if (!part || !part.mesh.visible) { el.style.opacity = "0"; el.style.pointerEvents = "none"; continue; }
      part.mesh.getWorldPosition(vec);
      vec.y += (part.role === "internal" ? 0.02 : 0.04);
      vec.project(camera);
      if (vec.z > 1 || vec.z < -1) { el.style.opacity = "0"; el.style.pointerEvents = "none"; continue; }
      const x = (vec.x * 0.5 + 0.5) * size.width;
      const y = (-vec.y * 0.5 + 0.5) * size.height;
      el.style.opacity = "1";
      el.style.pointerEvents = "auto";
      el.style.transform = `translate(-50%, -50%) translate(${x}px, ${y}px)`;
    }
  });
  return null;
}
