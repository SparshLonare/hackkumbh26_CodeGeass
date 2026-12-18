import { Canvas, useThree } from "@react-three/fiber";
import { Html, OrbitControls } from "@react-three/drei";
import { useEffect, useMemo, useState } from "react";
import "./AnatomyViewer.css";

type Layer = "Bones" | "Skin" | "Tissues";
type EvidenceLevel = "Primary" | "Reported" | "Uncommon";
type Shape = "sphere" | "capsule" | "cylinder" | "torus";

type DiseaseOption = {
  name: string;
  involvement: Record<string, EvidenceLevel>;
};

type Structure = {
  id: string;
  label: string;
  shape: Shape;
  position: [number, number, number];
  scale: [number, number, number];
  rotation?: [number, number, number];
  color: string;
  compartment?: string;
  simple: string;
  technical: string;
  function: string;
};

const STRUCTURES: Record<Layer, Structure[]> = {
  Bones: [
    {
      id: "skull",
      label: "Skull",
      shape: "sphere",
      position: [0, 2.28, 0],
      scale: [0.22, 0.27, 0.2],
      color: "#e5ddc8",
      simple: "The skull surrounds and protects the brain.",
      technical: "The cranium and facial skeleton form the bony framework of the head.",
      function: "Protection and structural support",
    },
    {
      id: "spine",
      label: "Spine",
      shape: "capsule",
      position: [0, 1.38, -0.04],
      scale: [0.075, 0.72, 0.075],
      color: "#d8d0ba",
      simple: "The spine supports the trunk and protects the spinal cord.",
      technical: "The vertebral column is a segmented axial structure extending from the skull to the pelvis.",
      function: "Support, movement and spinal-cord protection",
    },
    {
      id: "rib-cage",
      label: "Rib cage",
      shape: "torus",
      position: [0, 1.62, 0],
      scale: [0.44, 0.45, 0.13],
      color: "#e9e1cf",
      simple: "The ribs form a protective framework around the chest.",
      technical: "The thoracic cage includes ribs, costal cartilages, thoracic vertebrae and sternum.",
      function: "Protection of thoracic organs and support for breathing",
    },
    {
      id: "pelvis",
      label: "Pelvis",
      shape: "torus",
      position: [0, 0.77, 0],
      scale: [0.34, 0.2, 0.14],
      color: "#e2d9c2",
      simple: "The pelvis connects the spine to the legs.",
      technical: "The pelvic girdle transfers load between the axial skeleton and lower limbs.",
      function: "Weight transfer and protection of pelvic structures",
    },
    {
      id: "left-arm",
      label: "Left arm bones",
      shape: "capsule",
      position: [-0.62, 1.31, 0],
      scale: [0.07, 0.49, 0.07],
      rotation: [0, 0, -0.16],
      color: "#d8d0ba",
      simple: "The arm bones help the hand reach and handle objects.",
      technical: "The upper and lower limb skeleton includes the humerus, radius and ulna.",
      function: "Reach and upper-limb movement",
    },
    {
      id: "right-arm",
      label: "Right arm bones",
      shape: "capsule",
      position: [0.62, 1.31, 0],
      scale: [0.07, 0.49, 0.07],
      rotation: [0, 0, 0.16],
      color: "#d8d0ba",
      simple: "The arm bones help the hand reach and handle objects.",
      technical: "The upper and lower limb skeleton includes the humerus, radius and ulna.",
      function: "Reach and upper-limb movement",
    },
    {
      id: "left-leg",
      label: "Left leg bones",
      shape: "capsule",
      position: [-0.2, 0.34, 0],
      scale: [0.095, 0.48, 0.095],
      color: "#d8d0ba",
      simple: "The leg bones support standing and movement.",
      technical: "The lower limb skeleton includes the femur, tibia, fibula and patella.",
      function: "Support and locomotion",
    },
    {
      id: "right-leg",
      label: "Right leg bones",
      shape: "capsule",
      position: [0.2, 0.34, 0],
      scale: [0.095, 0.48, 0.095],
      color: "#d8d0ba",
      simple: "The leg bones support standing and movement.",
      technical: "The lower limb skeleton includes the femur, tibia, fibula and patella.",
      function: "Support and locomotion",
    },
  ],
  Skin: [
    {
      id: "head-surface",
      label: "Head surface",
      shape: "sphere",
      position: [0, 2.27, 0],
      scale: [0.24, 0.29, 0.22],
      color: "#ba9178",
      simple: "This simplified outer surface represents the head.",
      technical: "The surface is a schematic mesh and does not resolve facial or microscopic anatomy.",
      function: "External body covering",
    },
    {
      id: "torso-surface",
      label: "Torso surface",
      shape: "capsule",
      position: [0, 1.33, 0],
      scale: [0.38, 0.66, 0.23],
      color: "#c89b80",
      simple: "This simplified outer surface represents the trunk.",
      technical: "The surface is a schematic mesh and does not display epidermal or dermal layers.",
      function: "External body covering",
    },
    {
      id: "left-arm-surface",
      label: "Left arm surface",
      shape: "capsule",
      position: [-0.62, 1.29, 0],
      scale: [0.12, 0.49, 0.12],
      rotation: [0, 0, -0.16],
      color: "#bd9279",
      simple: "A simplified outer-surface view of the left arm.",
      technical: "The schematic does not show skin histology or individual anatomical variation.",
      function: "External body covering",
    },
    {
      id: "right-arm-surface",
      label: "Right arm surface",
      shape: "capsule",
      position: [0.62, 1.29, 0],
      scale: [0.12, 0.49, 0.12],
      rotation: [0, 0, 0.16],
      color: "#bd9279",
      simple: "A simplified outer-surface view of the right arm.",
      technical: "The schematic does not show skin histology or individual anatomical variation.",
      function: "External body covering",
    },
    {
      id: "left-leg-surface",
      label: "Left leg surface",
      shape: "capsule",
      position: [-0.2, 0.35, 0],
      scale: [0.15, 0.49, 0.15],
      color: "#c3977d",
      simple: "A simplified outer-surface view of the left leg.",
      technical: "The schematic does not show skin histology or individual anatomical variation.",
      function: "External body covering",
    },
    {
      id: "right-leg-surface",
      label: "Right leg surface",
      shape: "capsule",
      position: [0.2, 0.35, 0],
      scale: [0.15, 0.49, 0.15],
      color: "#c3977d",
      simple: "A simplified outer-surface view of the right leg.",
      technical: "The schematic does not show skin histology or individual anatomical variation.",
      function: "External body covering",
    },
  ],
  Tissues: [
    {
      id: "nasal-region",
      label: "Nasal region",
      shape: "sphere",
      position: [0, 2.05, 0.15],
      scale: [0.11, 0.1, 0.1],
      color: "#63b9aa",
      compartment: "Nasal",
      simple: "The nasal region is part of the upper respiratory tract.",
      technical: "Shown here as a location marker, not a detailed nasal cavity model.",
      function: "Air passage and upper respiratory mucosa",
    },
    {
      id: "brain",
      label: "Brain",
      shape: "sphere",
      position: [0, 2.28, 0],
      scale: [0.2, 0.18, 0.17],
      color: "#839bd0",
      compartment: "CNS",
      simple: "The brain is part of the central nervous system.",
      technical: "The central nervous system comprises the brain and spinal cord.",
      function: "Central processing and coordination",
    },
    {
      id: "spinal-cord",
      label: "Spinal cord",
      shape: "capsule",
      position: [0, 1.58, -0.1],
      scale: [0.045, 0.55, 0.045],
      color: "#91a4d5",
      compartment: "CNS",
      simple: "The spinal cord carries signals between the brain and body.",
      technical: "The spinal cord is a central nervous system structure within the vertebral canal.",
      function: "Neural communication and reflex pathways",
    },
    {
      id: "left-lung",
      label: "Left lung",
      shape: "sphere",
      position: [-0.2, 1.48, 0.08],
      scale: [0.18, 0.34, 0.14],
      color: "#e58c86",
      compartment: "Lung",
      simple: "The lungs exchange oxygen and carbon dioxide with the air.",
      technical: "The paired lungs contain branching airways and gas-exchanging alveoli.",
      function: "Gas exchange",
    },
    {
      id: "right-lung",
      label: "Right lung",
      shape: "sphere",
      position: [0.2, 1.48, 0.08],
      scale: [0.18, 0.34, 0.14],
      color: "#e58c86",
      compartment: "Lung",
      simple: "The lungs exchange oxygen and carbon dioxide with the air.",
      technical: "The paired lungs contain branching airways and gas-exchanging alveoli.",
      function: "Gas exchange",
    },
    {
      id: "heart",
      label: "Heart",
      shape: "sphere",
      position: [0, 1.39, 0.22],
      scale: [0.13, 0.16, 0.12],
      color: "#d76f74",
      simple: "The heart pumps blood through the circulatory system.",
      technical: "The heart is a muscular organ with four chambers in typical adult anatomy.",
      function: "Blood circulation",
    },
    {
      id: "liver",
      label: "Liver",
      shape: "sphere",
      position: [0.2, 1.03, 0.08],
      scale: [0.27, 0.15, 0.13],
      color: "#b87960",
      compartment: "Liver",
      simple: "The liver processes nutrients and produces bile.",
      technical: "The liver is a large metabolic organ in the upper abdomen.",
      function: "Metabolism, synthesis and detoxification",
    },
    {
      id: "gut",
      label: "Gastrointestinal tract",
      shape: "torus",
      position: [-0.04, 0.91, 0.13],
      scale: [0.19, 0.16, 0.1],
      color: "#d5a76d",
      compartment: "Gut",
      simple: "The gastrointestinal tract helps digest food and absorb nutrients.",
      technical: "This simplified ring is a location cue, not a representation of detailed bowel anatomy.",
      function: "Digestion and nutrient absorption",
    },
  ],
};

const EVIDENCE_COLORS: Record<EvidenceLevel | "Unknown", string> = {
  Primary: "#e47877",
  Reported: "#e6b968",
  Uncommon: "#72aee0",
  Unknown: "#8193a1",
};

const LABEL_OFFSETS: Partial<Record<string, [number, number, number]>> = {
  spine: [-10, 0, 0],
  pelvis: [0, 2.2, 0],
  "left-arm": [-1.8, 0.9, 0],
  "right-arm": [1.8, 0.9, 0],
  "left-leg": [-5, 1.1, 0],
  "right-leg": [5, 1.1, 0],
  "left-arm-surface": [-2, 0.9, 0],
  "right-arm-surface": [2, 0.9, 0],
  "left-leg-surface": [-5, 1.1, 0],
  "right-leg-surface": [5, 1.1, 0],
  "nasal-region": [0, -1.2, 0],
  "spinal-cord": [-10, 0, 0],
  "left-lung": [-2, 0.8, 0],
  "right-lung": [2, 0.8, 0],
  heart: [0, -2, 0],
  liver: [2.4, -0.3, 0],
  gut: [-1.6, -0.6, 0],
};

function PartMesh({
  part,
  selected,
  labelsVisible,
  color,
  opacity = 1,
  onSelect,
}: {
  part: Structure;
  selected: boolean;
  labelsVisible: boolean;
  color: string;
  opacity?: number;
  onSelect: (id: string) => void;
}) {
  const geometry = {
    sphere: <sphereGeometry args={[1, 24, 18]} />,
    capsule: <capsuleGeometry args={[0.72, 0.7, 5, 12]} />,
    cylinder: <cylinderGeometry args={[0.7, 0.7, 1, 16]} />,
    torus: <torusGeometry args={[0.75, 0.22, 10, 28]} />,
  }[part.shape];

  return (
    <mesh
      position={part.position}
      scale={part.scale}
      rotation={part.rotation}
      onClick={event => {
        event.stopPropagation();
        onSelect(part.id);
      }}
      castShadow
      receiveShadow
    >
      {geometry}
      <meshStandardMaterial
        color={color}
        roughness={0.58}
        metalness={0.02}
        transparent={opacity < 1}
        opacity={opacity}
        emissive={selected ? color : "#000000"}
        emissiveIntensity={selected ? 0.2 : 0}
      />
      {labelsVisible && (
        <Html center distanceFactor={8} position={LABEL_OFFSETS[part.id] ?? [0, 1.2, 0]} style={{ pointerEvents: "none" }}>
          <span className="anatomy-scene-label">{part.label}</span>
        </Html>
      )}
    </mesh>
  );
}

function AnatomyScene({
  layer,
  selectedId,
  labelsVisible,
  overlayVisible,
  disease,
  view,
  transparency,
  onSelect,
}: {
  layer: Layer;
  selectedId: string;
  labelsVisible: boolean;
  overlayVisible: boolean;
  disease: DiseaseOption;
  view: "front" | "back" | "left" | "right";
  transparency: number;
  onSelect: (id: string) => void;
}) {
  const parts = STRUCTURES[layer];
  const compactView = useThree(state => state.size.width < 560);
  const { camera } = useThree();

  useEffect(() => {
    const positions = {
      front: [0, 1.35, 4.7] as [number, number, number],
      back: [0, 1.35, -4.7] as [number, number, number],
      left: [-4.7, 1.35, 0] as [number, number, number],
      right: [4.7, 1.35, 0] as [number, number, number],
    };
    const destination = positions[view];
    const start = camera.position.clone();
    let frame = 0;
    let elapsed = 0;
    const duration = 420;
    const animate = (time: number) => {
      if (!elapsed) elapsed = time;
      const progress = Math.min((time - elapsed) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      camera.position.set(
        start.x + (destination[0] - start.x) * eased,
        start.y + (destination[1] - start.y) * eased,
        start.z + (destination[2] - start.z) * eased
      );
      camera.lookAt(0, 1.2, 0);
      if (progress < 1) frame = requestAnimationFrame(animate);
    };
    frame = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(frame);
  }, [camera, view]);

  return (
    <>
      <color attach="background" args={["#0c2030"]} />
      <ambientLight intensity={1.8} />
      <directionalLight position={[3, 5, 4]} intensity={2.2} />
      <directionalLight position={[-3, 2, -2]} intensity={0.8} color="#72cdbc" />
      <gridHelper args={[4, 12, "#315064", "#1a3547"]} position={[0, -0.08, 0]} />
      {layer === "Tissues" && (
        <group>
          <mesh position={[0, 2.26, -0.28]} scale={[0.25, 0.29, 0.16]}>
            <sphereGeometry args={[1, 24, 18]} />
            <meshBasicMaterial color="#78a1ac" transparent opacity={0.25} depthWrite={false} />
          </mesh>
          <mesh position={[0, 1.34, -0.28]} scale={[0.4, 0.68, 0.15]}>
            <capsuleGeometry args={[0.7, 0.65, 5, 12]} />
            <meshBasicMaterial color="#78a1ac" transparent opacity={0.2} depthWrite={false} />
          </mesh>
          {([-1, 1] as const).map(side => (
            <group key={side}>
              <mesh position={[side * 0.62, 1.3, -0.25]} rotation={[0, 0, side * 0.16]} scale={[0.12, 0.48, 0.12]}>
                <capsuleGeometry args={[0.7, 0.7, 5, 10]} />
                <meshBasicMaterial color="#78a1ac" transparent opacity={0.18} depthWrite={false} />
              </mesh>
              <mesh position={[side * 0.2, 0.35, -0.25]} scale={[0.14, 0.49, 0.14]}>
                <capsuleGeometry args={[0.7, 0.7, 5, 10]} />
                <meshBasicMaterial color="#78a1ac" transparent opacity={0.18} depthWrite={false} />
              </mesh>
            </group>
          ))}
        </group>
      )}
      {parts.map(part => {
        const level = part.compartment ? disease.involvement[part.compartment] ?? "Unknown" : undefined;
        const color = overlayVisible && level ? EVIDENCE_COLORS[level] : part.color;

        return (
          <PartMesh
            key={part.id}
            part={part}
            selected={selectedId === part.id}
            labelsVisible={labelsVisible && (!compactView || selectedId === part.id)}
            color={color}
            opacity={selectedId === part.id ? 1 : 1 - transparency * 0.45}
            onSelect={onSelect}
          />
        );
      })}
      <OrbitControls
        makeDefault
        target={[0, 1.2, 0]}
        enablePan
        enableZoom
        minDistance={2.3}
        maxDistance={8}
        maxPolarAngle={Math.PI * 0.92}
      />
    </>
  );
}

export default function AnatomyViewer({
  diseaseName,
  diseaseOptions,
  onDiseaseChange,
  isProfessional,
}: {
  diseaseName: string;
  diseaseOptions: DiseaseOption[];
  onDiseaseChange: (name: string) => void;
  isProfessional: boolean;
}) {
  const [layer, setLayer] = useState<Layer>("Tissues");
  const [selectedId, setSelectedId] = useState("left-lung");
  const [labelsVisible, setLabelsVisible] = useState(false);
  const [overlayVisible, setOverlayVisible] = useState(false);
  const [cameraVersion, setCameraVersion] = useState(0);
  const [viewerReady, setViewerReady] = useState(false);
  const [structureSearch, setStructureSearch] = useState("");
  const [view, setView] = useState<"front" | "back" | "left" | "right">("front");
  const [transparency, setTransparency] = useState(0);

  const disease = diseaseOptions.find(option => option.name === diseaseName) ?? diseaseOptions[0];
  const parts = STRUCTURES[layer];
  const selected = parts.find(part => part.id === selectedId) ?? parts[0];
  const evidence = selected.compartment
    ? disease.involvement[selected.compartment] ?? "Unknown"
    : null;
  const searchResults = useMemo(() => {
    const query = structureSearch.trim().toLowerCase();
    if (!query) return parts;
    return parts.filter(part =>
      `${part.label} ${part.simple} ${part.technical} ${part.function}`
        .toLowerCase()
        .includes(query)
    );
  }, [parts, structureSearch]);

  function changeLayer(nextLayer: Layer) {
    setLayer(nextLayer);
    setSelectedId(STRUCTURES[nextLayer][0].id);
    if (nextLayer !== "Tissues") setOverlayVisible(false);
  }

  return (
    <section className="anatomy-viewer" aria-label="Interactive anatomy schematic">
      <div className="anatomy-viewer-toolbar">
        <div className="anatomy-layer-tabs" role="group" aria-label="Anatomy layer">
          {(["Bones", "Skin", "Tissues"] as const).map(item => (
            <button
              key={item}
              type="button"
              className={layer === item ? "selected" : ""}
              aria-pressed={layer === item}
              onClick={() => changeLayer(item)}
            >
              {item}
            </button>
          ))}
        </div>
        <label className="anatomy-search">
          <span>Search structures</span>
          <input
            value={structureSearch}
            onChange={event => setStructureSearch(event.target.value)}
            placeholder="Search bone, organ or tissue..."
          />
        </label>
        <label className="anatomy-disease-select">
          <span>Disease evidence</span>
          <select value={diseaseName} onChange={event => onDiseaseChange(event.target.value)}>
            {diseaseOptions.map(option => <option key={option.name}>{option.name}</option>)}
          </select>
        </label>
      </div>

      <div className="anatomy-viewer-grid">
        <div className="anatomy-canvas-column">
          <div className="anatomy-canvas-frame">
            {!viewerReady && <div className="anatomy-loading" role="status">Preparing interactive 3D view…</div>}
            <Canvas
              key={cameraVersion}
              camera={{ position: [0, 1.35, 4.7], fov: 38 }}
              dpr={[1, 1.5]}
              fallback={<div className="anatomy-loading">WebGL is unavailable in this browser.</div>}
              onCreated={() => setViewerReady(true)}
            >
              <AnatomyScene
                layer={layer}
                selectedId={selected.id}
                labelsVisible={labelsVisible}
                overlayVisible={overlayVisible && layer === "Tissues"}
                disease={disease}
                view={view}
                transparency={transparency}
                onSelect={setSelectedId}
              />
            </Canvas>
          </div>

          <div className="anatomy-controls" role="group" aria-label="3D viewer controls">
            <button type="button" className="secondary-button" onClick={() => { setView("front"); setCameraVersion(value => value + 1); }}>
              Reset camera
            </button>
            {(["front", "back", "left", "right"] as const).map(viewName => (
              <button
                type="button"
                key={viewName}
                className={`secondary-button ${view === viewName ? "selected" : ""}`}
                aria-pressed={view === viewName}
                onClick={() => setView(viewName)}
              >
                {viewName[0].toUpperCase() + viewName.slice(1)}
              </button>
            ))}
            <button
              type="button"
              className={`secondary-button ${labelsVisible ? "selected" : ""}`}
              aria-pressed={labelsVisible}
              onClick={() => setLabelsVisible(value => !value)}
            >
              {labelsVisible ? "Hide labels" : "Show labels"}
            </button>
            <button
              type="button"
              className={`secondary-button ${overlayVisible ? "selected" : ""}`}
              aria-pressed={overlayVisible}
              disabled={layer !== "Tissues"}
              onClick={() => setOverlayVisible(value => !value)}
            >
              Disease overlay
            </button>
            <label className="anatomy-transparency">
              <span>Structure softness</span>
              <input
                type="range"
                min="0"
                max="0.7"
                step="0.1"
                value={transparency}
                onChange={event => setTransparency(Number(event.target.value))}
              />
            </label>
          </div>
          <p className="anatomy-control-hint">Drag to rotate · scroll to zoom · right-drag to pan. On narrow screens, labels show for the selected structure.</p>

          {overlayVisible && layer === "Tissues" && (
            <div className="anatomy-legend" aria-label="Disease evidence legend">
              {(["Primary", "Reported", "Uncommon", "Unknown"] as const).map(level => (
                <span key={level}>
                  <i style={{ backgroundColor: EVIDENCE_COLORS[level] }} />
                  {level}
                </span>
              ))}
            </div>
          )}
        </div>

        <aside className="anatomy-information">
          <span className="eyebrow">SELECTED STRUCTURE</span>
          <h2>{selected.label}</h2>
          <p>{isProfessional ? selected.technical : selected.simple}</p>
          <div className="anatomy-detail-row">
            <span>Function</span>
            <strong>{selected.function}</strong>
          </div>
          {layer === "Skin" && (
            <p className="anatomy-evidence-note">
              External surface schematic only. It does not show epidermis, dermis, or microscopic skin layers.
            </p>
          )}
          {selected.compartment && (
            <div className="anatomy-evidence-block">
              <span className="anatomy-evidence-title">
                {disease.name} · {selected.compartment} evidence
              </span>
              <strong className="anatomy-evidence-level" style={{ color: EVIDENCE_COLORS[evidence ?? "Unknown"] }}>
                {evidence}
              </strong>
              <p>
                This is a general evidence category, not an infection probability or proof of direct infection in this structure.
              </p>
            </div>
          )}
          <div className="anatomy-structure-list" aria-label={`Select a ${layer.toLowerCase()} structure`}>
            {searchResults.map(part => (
              <button
                key={part.id}
                type="button"
                className={selected.id === part.id ? "selected" : ""}
                aria-pressed={selected.id === part.id}
                onClick={() => setSelectedId(part.id)}
              >
                {part.label}
              </button>
            ))}
            {searchResults.length === 0 && (
              <p className="anatomy-evidence-note">No structures match this search in the {layer.toLowerCase()} layer.</p>
            )}
          </div>
          <div className="anatomy-asset-notice">
            <strong>Illustrative 3D schematic</strong>
            <span>
              This original geometry is for orientation only, not validated anatomical visualization. A rights-cleared detailed model is still pending.
            </span>
          </div>
        </aside>
      </div>
    </section>
  );
}
