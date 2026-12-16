import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { Pause, Play, RotateCcw } from 'lucide-react';

export interface OrganMeta {
  id: string;
  name: string;
  endpoint: string;
  accent: string;
}

const ORGAN_CATALOG: Record<string, OrganMeta> = {
  brain: {
    id: 'brain',
    name: 'Brain & CNS',
    endpoint: 'Neurotoxicity',
    accent: '#38bdf8',
  },
  lungs: {
    id: 'lungs',
    name: 'Lungs & Airways',
    endpoint: 'Pulmonary / Respiratory',
    accent: '#f472b6',
  },
  heart: {
    id: 'heart',
    name: 'Heart & Great Vessels',
    endpoint: 'Cardiotoxicity',
    accent: '#ef4444',
  },
  liver: {
    id: 'liver',
    name: 'Liver',
    endpoint: 'Hepatotoxicity',
    accent: '#f97316',
  },
  stomach: {
    id: 'stomach',
    name: 'Stomach',
    endpoint: 'Gastrointestinal',
    accent: '#eab308',
  },
  kidneys: {
    id: 'kidneys',
    name: 'Kidneys & Renal Tract',
    endpoint: 'Nephrotoxicity',
    accent: '#22d3ee',
  },
  intestines: {
    id: 'intestines',
    name: 'Intestines & GI Tract',
    endpoint: 'GI Absorption / Oral',
    accent: '#f59e0b',
  },
};

type ViewPreset = 'front' | 'side' | 'back' | 'top';

const CAMERA_TARGET = new THREE.Vector3(0, -0.04, 0);

const CAMERA_PRESETS: Record<ViewPreset, THREE.Vector3> = {
  front: new THREE.Vector3(0, 0.08, 5.55),
  side: new THREE.Vector3(5.55, 0.08, 0),
  back: new THREE.Vector3(0, 0.08, -5.55),
  top: new THREE.Vector3(0, 5.1, 0.65),
};

const HOVER_BLUE = new THREE.Color('#38bdf8');
const SELECT_BLUE = new THREE.Color('#2563eb');
const ZERO_EMISSIVE = new THREE.Color('#000000');

const MUSCULAR_EXCLUDE = [
  'bursa',
  'bursae',
  'septum',
  'ligament',
  'sheath',
  'retinaculum',
  'diaphragm',
  'diaphragmatic fascia',
  'thoracolumbar fascia',
  'clavipectoral fascia',
  'iliopsoas fascia',
  'investing abdominal fascia',
  'pelvic floor',
  'levator ani',
];

const VISCERAL_EXCLUDE = [
  'pleura',
  'greater omentum',
  'lesser omentum',
  'mesocolon',
  'meso-appendix',
  'penis',
  'testis',
  'epididymis',
  'seminal gland',
  'prostate',
  'ductus deferens',
  'ejaculatory',
  'urethra',
  'gingiva',
  'tongue',
  'uvula',
  'soft palate',
  'parotid',
  'sublingual',
  'submandibular',
  'mucosa of nasal',
  'nasopharynx',
  'oropharynx',
  'laryngopharynx',
  'epiglottis',
  'pineal',
  'hypophysis',
  'thyroid',
  'parathyroid',
];

const HEART_INCLUDE = [
  'left ventricle',
  'right ventricle',
  'left atrium',
  'right atrium',
  'aortic arch',
  'ascending aorta',
  'thoracic aorta',
  'abdominal aorta',
  'pulmonary trunk',
  'bifurcation of pulmonary trunk',
  'superior vena cava',
  'inferior vena cava',
  'coronary artery',
  'coronary sinus',
  'circumflex artery of heart',
  'anterior interventricular artery',
  'great cardiac vein',
  'middle cardiac vein',
  'inferior vein of left ventricle',
  'brachiocephalic trunk',
];

const BRAIN_INCLUDE = [
  'gyr',
  'sulc',
  'lat_fis',
  'cereb',
  'pons',
  'medulla',
  'midbrain',
  'brain',
  'thalam',
  'hippo',
  'amygd',
  'corpus callosum',
  'fornix',
  'putamen',
  'caudate',
  'globus',
  'olive',
  'pyramid',
  'peduncle',
  'cuneus',
  'insula',
  'culmen',
  'declive',
  'folium',
  'tuber of vermis',
  'pyramis',
  'uvula of vermis',
  'nodule of vermis',
  'flocc',
  'lobule',
  'ventricle',
  'pole',
  'stria',
  'colliculus',
  'lentiform',
  'interpeduncular',
  'mamillary',
  'habenula',
  'commissure',
  'geniculate',
];

const BRAIN_EXCLUDE = [
  'nerve',
  'plexus',
  'ganglion',
  'tract',
  'fasciculus',
  'lemniscus',
  'root',
  'falx',
  'tentorium',
  'spinal',
  'olfactory bulb',
  'optic',
  'trigeminal',
  'facial',
  'vagus',
  'hypoglossal',
  'glossopharyngeal',
  'oculomotor',
  'trochlear',
  'abducens',
  'vestibulocochlear',
  'accessory',
];

function createBodyShellShaderMaterial(isDark: boolean): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    uniforms: {
      uColor: { value: new THREE.Color(isDark ? '#60a5fa' : '#2563eb') },
      uRimColor: { value: new THREE.Color(isDark ? '#bae6fd' : '#1d4ed8') },
      uLightDir: { value: new THREE.Vector3(0.45, 0.75, 0.5).normalize() },
      uBaseOpacity: { value: isDark ? 0.022 : 0.045 },
      uRimOpacity: { value: isDark ? 0.25 : 0.28 },
    },
    vertexShader: `
      varying vec3 vNormalWorld;
      varying vec3 vViewDir;
      void main() {
        vec4 worldPos = modelMatrix * vec4(position, 1.0);
        vNormalWorld = normalize(mat3(modelMatrix) * normal);
        vViewDir = normalize(cameraPosition - worldPos.xyz);
        gl_Position = projectionMatrix * viewMatrix * worldPos;
      }
    `,
    fragmentShader: `
      uniform vec3 uColor;
      uniform vec3 uRimColor;
      uniform vec3 uLightDir;
      uniform float uBaseOpacity;
      uniform float uRimOpacity;
      varying vec3 vNormalWorld;
      varying vec3 vViewDir;
      void main() {
        vec3 n = normalize(vNormalWorld);
        vec3 v = normalize(vViewDir);
        float ndotv = clamp(abs(dot(n, v)), 0.0, 1.0);
        float fresnel = pow(1.0 - ndotv, 2.35);
        float wrapLight = 0.55 + 0.45 * clamp(dot(n, uLightDir), -1.0, 1.0);
        vec3 col = mix(uColor * wrapLight, uRimColor, fresnel * 0.75);
        float alpha = mix(uBaseOpacity, uRimOpacity, fresnel);
        gl_FragColor = vec4(col, alpha);
      }
    `,
    transparent: true,
    depthWrite: false,
    side: THREE.FrontSide,
  });
}

function makeOrganMaterial(
  color: string,
  opts: {
    roughness?: number;
    clearcoat?: number;
    clearcoatRoughness?: number;
    opacity?: number;
    depthWrite?: boolean;
  } = {}
): THREE.MeshPhysicalMaterial {
  const opacity = opts.opacity ?? 1;
  return new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(color),
    roughness: opts.roughness ?? 0.36,
    metalness: 0.02,
    clearcoat: opts.clearcoat ?? 0.24,
    clearcoatRoughness: opts.clearcoatRoughness ?? 0.3,
    envMapIntensity: 0.42,
    emissive: new THREE.Color('#000000'),
    emissiveIntensity: 0,
    transparent: opacity < 1,
    opacity,
    depthWrite: opts.depthWrite ?? opacity >= 1,
  });
}

function getMeshDisplayName(obj: THREE.Object3D): string {
  return (obj.name || obj.parent?.name || '').trim();
}

function classifyVisceralMesh(name: string): { organId: string; subKind: string } | null {
  const nl = name.toLowerCase();
  if (!nl || VISCERAL_EXCLUDE.some((k) => nl.includes(k))) return null;

  if (nl.includes('trachea') || nl.includes('bronchus')) {
    return { organId: 'lungs', subKind: 'airway' };
  }
  if (nl.includes('lung')) {
    return { organId: 'lungs', subKind: 'lung' };
  }
  if (nl.includes('gallbladder') || nl.includes('bile duct')) {
    return { organId: 'liver', subKind: 'gallbladder' };
  }
  if (nl.includes('liver')) {
    return { organId: 'liver', subKind: 'liver' };
  }
  if (nl.includes('stomach') || nl.includes('oesophagus')) {
    return { organId: 'stomach', subKind: 'stomach' };
  }
  if (nl.includes('kidney')) {
    return { organId: 'kidneys', subKind: 'kidney' };
  }
  if (
    nl.includes('renal pelvis') ||
    nl.includes('ureter') ||
    nl.includes('urinary bladder') ||
    nl.includes('suprarenal')
  ) {
    return { organId: 'kidneys', subKind: 'tract' };
  }
  if (nl.includes('duodenum') || nl.includes('jejunum')) {
    return { organId: 'intestines', subKind: 'small' };
  }
  if (
    nl.includes('colon') ||
    nl.includes('vermiform appendix') ||
    nl.includes('taenia')
  ) {
    return { organId: 'intestines', subKind: 'colon' };
  }
  return null;
}

function classifyCardioMesh(name: string): 'chamber' | 'artery' | 'vein' | null {
  const nl = name.toLowerCase();
  if (!nl || !HEART_INCLUDE.some((k) => nl.includes(k))) return null;
  if (nl.includes('vena cava') || nl.includes('pulmonary trunk') || nl.includes('cardiac vein') || nl.includes('coronary sinus') || nl.includes('vein of left')) {
    return 'vein';
  }
  if (nl.includes('aorta') || nl.includes('aortic') || nl.includes('coronary') || nl.includes('interventricular') || nl.includes('circumflex') || nl.includes('brachiocephalic')) {
    return 'artery';
  }
  return 'chamber';
}

function classifyBrainMesh(name: string, worldY: number): 'cortex' | 'cerebellum' | 'stem' | null {
  if (worldY < 1.50) return null;
  const nl = name.toLowerCase();
  if (!nl || BRAIN_EXCLUDE.some((k) => nl.includes(k))) return null;
  if (!BRAIN_INCLUDE.some((k) => nl.includes(k))) return null;
  if (
    nl.includes('cerebell') ||
    nl.includes('culmen') ||
    nl.includes('declive') ||
    nl.includes('folium') ||
    nl.includes('vermis') ||
    nl.includes('lobule') ||
    nl.includes('flocculus') ||
    nl.includes('tonsil')
  ) {
    return 'cerebellum';
  }
  if (
    nl.includes('pons') ||
    nl.includes('medulla') ||
    nl.includes('midbrain') ||
    nl.includes('olive') ||
    nl.includes('pyramid') ||
    nl.includes('peduncle') ||
    nl.includes('colliculus')
  ) {
    return 'stem';
  }
  return 'cortex';
}

function disposeResourceTree(root: THREE.Object3D): void {
  root.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (mesh.isMesh) {
      mesh.geometry?.dispose();
      if (Array.isArray(mesh.material)) {
        mesh.material.forEach((m) => m.dispose());
      } else {
        mesh.material?.dispose();
      }
    }
  });
}

function pruneGLTFScene(
  scene: THREE.Group,
  decideMaterial: (mesh: THREE.Mesh, name: string, worldCenterY: number) => { organId?: string; material: THREE.Material } | null,
  renderOrder = 2
): THREE.Mesh[] {
  scene.updateMatrixWorld(true);
  const kept: THREE.Mesh[] = [];
  const drop: THREE.Mesh[] = [];
  const box = new THREE.Box3();
  const center = new THREE.Vector3();

  scene.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (!mesh.isMesh) return;
    const name = getMeshDisplayName(mesh);
    box.setFromObject(mesh);
    box.getCenter(center);
    const result = decideMaterial(mesh, name, center.y);
    if (!result) {
      drop.push(mesh);
      return;
    }
    mesh.material = result.material;
    mesh.renderOrder = renderOrder;
    mesh.castShadow = false;
    mesh.receiveShadow = false;
    if (result.organId) {
      mesh.userData.organId = result.organId;
    }
    kept.push(mesh);
  });

  for (const m of drop) {
    m.parent?.remove(m);
    m.geometry?.dispose();
    if (Array.isArray(m.material)) {
      m.material.forEach((mat) => mat.dispose());
    } else {
      m.material?.dispose();
    }
  }
  return kept;
}

export const OrganSilhouette: React.FC<{ className?: string; isDark?: boolean }> = ({
  className = '',
  isDark = true,
}) => {
  const mountRef = useRef<HTMLDivElement>(null);
  const [hoveredOrgan, setHoveredOrgan] = useState<OrganMeta | null>(null);
  const [selectedOrgan, setSelectedOrgan] = useState<OrganMeta | null>(null);
  const [isRotating, setIsRotating] = useState(true);
  const [activeView, setActiveView] = useState<ViewPreset>('front');
  const [isLoading, setIsLoading] = useState(true);
  const [loadFailed, setLoadFailed] = useState(false);

  const isRotatingRef = useRef(true);
  const isDarkRef = useRef(isDark);
  const selectedIdRef = useRef<string | null>(null);
  const hoveredIdRef = useRef<string | null>(null);
  const bodyShellRef = useRef<THREE.ShaderMaterial | null>(null);
  const skeletonMatRef = useRef<THREE.MeshPhysicalMaterial | null>(null);

  const viewPresetSetterRef = useRef<((preset: ViewPreset) => void) | null>(null);

  useEffect(() => {
    isRotatingRef.current = isRotating;
  }, [isRotating]);

  useEffect(() => {
    isDarkRef.current = isDark;
  }, [isDark]);

  useEffect(() => {
    selectedIdRef.current = selectedOrgan?.id ?? null;
  }, [selectedOrgan]);

  // Keep body shell & skeleton materials in sync with light/dark theme dynamically
  useEffect(() => {
    const shell = bodyShellRef.current;
    if (shell) {
      shell.uniforms.uColor.value.set(isDark ? '#60a5fa' : '#2563eb');
      shell.uniforms.uRimColor.value.set(isDark ? '#bae6fd' : '#1d4ed8');
      shell.uniforms.uBaseOpacity.value = isDark ? 0.022 : 0.045;
      shell.uniforms.uRimOpacity.value = isDark ? 0.25 : 0.28;
    }
    const skel = skeletonMatRef.current;
    if (skel) {
      skel.color.set(isDark ? '#93c5fd' : '#64748b');
      skel.opacity = isDark ? 0.075 : 0.12;
    }
  }, [isDark]);

  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    let disposed = false;
    const width = container.clientWidth || 380;
    const height = container.clientHeight || 355;

    const scene = new THREE.Scene();

    const camera = new THREE.PerspectiveCamera(34, width / height, 0.1, 40);
    camera.position.copy(CAMERA_PRESETS.front);

    const renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: true,
      powerPreference: 'high-performance',
    });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(width, height);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.16;
    renderer.domElement.style.display = 'block';
    renderer.domElement.style.width = '100%';
    renderer.domElement.style.height = '100%';
    container.appendChild(renderer.domElement);

    // Subtle medical studio reflections via RoomEnvironment PMREM
    const pmrem = new THREE.PMREMGenerator(renderer);
    const roomEnv = new RoomEnvironment();
    const envTarget = pmrem.fromScene(roomEnv, 0.04);
    scene.environment = envTarget.texture;
    roomEnv.dispose();
    pmrem.dispose();

    // Studio 3-point + hemisphere medical lighting tuned for rich tissue contrast
    const hemi = new THREE.HemisphereLight('#cbd5e1', '#0f172a', 0.62);
    scene.add(hemi);

    const keyLight = new THREE.DirectionalLight('#fff5eb', 1.38);
    keyLight.position.set(2.4, 3.8, 3.6);
    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight('#bfdbfe', 0.55);
    fillLight.position.set(-2.5, 0.8, 3.2);
    scene.add(fillLight);

    const rimLight = new THREE.DirectionalLight('#38bdf8', 1.15);
    rimLight.position.set(-1.6, 2.2, -3.5);
    scene.add(rimLight);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.07;
    controls.enablePan = false;
    controls.minDistance = 1.65;
    controls.maxDistance = 8.5;
    controls.minPolarAngle = 0.2;
    controls.maxPolarAngle = Math.PI - 0.15;
    controls.target.copy(CAMERA_TARGET);
    controls.update();

    // Subtle holographic base scan rings beneath the feet
    const baseGroup = new THREE.Group();
    baseGroup.position.set(0, -1.52, 0);
    const ringMatOuter = new THREE.MeshBasicMaterial({
      color: new THREE.Color('#38bdf8'),
      transparent: true,
      opacity: 0.24,
      side: THREE.DoubleSide,
      depthWrite: false,
    });
    const ringMatInner = new THREE.MeshBasicMaterial({
      color: new THREE.Color('#3b82f6'),
      transparent: true,
      opacity: 0.14,
      side: THREE.DoubleSide,
      depthWrite: false,
    });
    const outerRing = new THREE.Mesh(new THREE.RingGeometry(0.68, 0.705, 64), ringMatOuter);
    outerRing.rotation.x = -Math.PI / 2;
    const innerRing = new THREE.Mesh(new THREE.RingGeometry(0.42, 0.435, 48), ringMatInner);
    innerRing.rotation.x = -Math.PI / 2;
    baseGroup.add(outerRing, innerRing);
    scene.add(baseGroup);

    // Master assembly centered + scaled identically across all 5 Z-Anatomy systems
    const rootPivot = new THREE.Group();
    const anatomyRoot = new THREE.Group();
    rootPivot.add(anatomyRoot);
    scene.add(rootPivot);

    // Organ materials grouped by system for unified blue hover/select highlights
    const organMaterials: Record<string, THREE.MeshPhysicalMaterial[]> = {
      brain: [],
      lungs: [],
      heart: [],
      liver: [],
      stomach: [],
      kidneys: [],
      intestines: [],
    };

    const brainCortexMat = makeOrganMaterial('#e0998b', { roughness: 0.44, clearcoat: 0.18 });
    const brainCerebMat = makeOrganMaterial('#c77a6e', { roughness: 0.48, clearcoat: 0.15 });
    const brainStemMat = makeOrganMaterial('#d1b2a7', { roughness: 0.5, clearcoat: 0.12 });
    organMaterials.brain.push(brainCortexMat, brainCerebMat, brainStemMat);

    // Lungs rendered slightly translucent so mediastinal airways and crimson heart are distinct
    const lungParenchymaMat = makeOrganMaterial('#d4637d', {
      roughness: 0.48,
      clearcoat: 0.14,
      opacity: 0.72,
      depthWrite: false,
    });
    const airwayMat = makeOrganMaterial('#94a3b8', { roughness: 0.42, clearcoat: 0.2 });
    organMaterials.lungs.push(lungParenchymaMat, airwayMat);

    const heartMuscleMat = makeOrganMaterial('#b51a2e', { roughness: 0.28, clearcoat: 0.34 });
    const arteryMat = makeOrganMaterial('#c92a38', { roughness: 0.3, clearcoat: 0.3 });
    const veinMat = makeOrganMaterial('#3b5998', { roughness: 0.34, clearcoat: 0.26 });
    organMaterials.heart.push(heartMuscleMat, arteryMat, veinMat);

    const liverMat = makeOrganMaterial('#8a2319', { roughness: 0.26, clearcoat: 0.36, clearcoatRoughness: 0.2 });
    const gallbladderMat = makeOrganMaterial('#3e7036', { roughness: 0.3, clearcoat: 0.32 });
    organMaterials.liver.push(liverMat, gallbladderMat);

    const stomachMat = makeOrganMaterial('#db7c4c', { roughness: 0.36, clearcoat: 0.24 });
    organMaterials.stomach.push(stomachMat);

    const kidneyMat = makeOrganMaterial('#8c1d38', { roughness: 0.28, clearcoat: 0.32 });
    const urinaryTractMat = makeOrganMaterial('#cfa07a', { roughness: 0.38, clearcoat: 0.22 });
    organMaterials.kidneys.push(kidneyMat, urinaryTractMat);

    const smallIntestineMat = makeOrganMaterial('#de966d', { roughness: 0.38, clearcoat: 0.22 });
    const colonMat = makeOrganMaterial('#b8604c', { roughness: 0.42, clearcoat: 0.18 });
    organMaterials.intestines.push(smallIntestineMat, colonMat);

    const darkMode = isDarkRef.current;
    const bodyShellMat = createBodyShellShaderMaterial(darkMode);
    bodyShellRef.current = bodyShellMat;

    const skeletonMat = new THREE.MeshPhysicalMaterial({
      color: new THREE.Color(darkMode ? '#93c5fd' : '#64748b'),
      roughness: 0.65,
      metalness: 0.05,
      envMapIntensity: 0.25,
      transparent: true,
      opacity: darkMode ? 0.075 : 0.12,
      depthWrite: false,
    });
    skeletonMatRef.current = skeletonMat;

    const dracoLoader = new DRACOLoader();
    dracoLoader.setDecoderPath('/draco/gltf/');
    const gltfLoader = new GLTFLoader();
    gltfLoader.setDRACOLoader(dracoLoader);

    const loadGLTF = (url: string) =>
      new Promise<GLTF>((resolve, reject) => {
        gltfLoader.load(url, resolve, undefined, reject);
      });

    const interactiveMeshes: THREE.Mesh[] = [];
    let heartPivot: THREE.Group | null = null;
    const loadedScenes: THREE.Group[] = [];

    Promise.all([
      loadGLTF('/models/anatomy/muscular.glb'),
      loadGLTF('/models/anatomy/skeletal.glb'),
      loadGLTF('/models/anatomy/visceral.glb'),
      loadGLTF('/models/anatomy/cardiovascular.glb'),
      loadGLTF('/models/anatomy/nervous.glb'),
    ])
      .then(([muscular, skeletal, visceral, cardiovascular, nervous]) => {
        if (disposed) {
          [muscular, skeletal, visceral, cardiovascular, nervous].forEach((g) => disposeResourceTree(g.scene));
          return;
        }

        loadedScenes.push(
          muscular.scene,
          skeletal.scene,
          visceral.scene,
          cardiovascular.scene,
          nervous.scene
        );

        // Compute true full-body bounds before pruning so everything aligns identically
        muscular.scene.updateMatrixWorld(true);
        const bodyBox = new THREE.Box3().setFromObject(muscular.scene);
        const bodySize = new THREE.Vector3();
        const bodyCenter = new THREE.Vector3();
        bodyBox.getSize(bodySize);
        bodyBox.getCenter(bodyCenter);

        const targetHeight = 2.94;
        const uniformScale = targetHeight / Math.max(bodySize.y, 0.001);
        anatomyRoot.scale.setScalar(uniformScale);
        anatomyRoot.position.set(
          -bodyCenter.x * uniformScale,
          -bodyCenter.y * uniformScale,
          -bodyCenter.z * uniformScale
        );

        // 1. Muscular translucent anatomical body shell
        pruneGLTFScene(
          muscular.scene,
          (_mesh, name) => {
            const nl = name.toLowerCase();
            if (MUSCULAR_EXCLUDE.some((k) => nl.includes(k))) return null;
            return { material: bodyShellMat };
          },
          10
        );

        // 2. Subtle inner skeleton (skull, ribcage, spine, pelvis, limbs)
        pruneGLTFScene(skeletal.scene, () => ({ material: skeletonMat }), 8);

        // 3. Visceral organs (lungs, liver, stomach, kidneys, intestines)
        const visceralKept = pruneGLTFScene(
          visceral.scene,
          (_mesh, name) => {
            const hit = classifyVisceralMesh(name);
            if (!hit) return null;
            if (hit.subKind === 'lung') return { organId: 'lungs', material: lungParenchymaMat };
            if (hit.subKind === 'airway') return { organId: 'lungs', material: airwayMat };
            if (hit.subKind === 'liver') return { organId: 'liver', material: liverMat };
            if (hit.subKind === 'gallbladder') return { organId: 'liver', material: gallbladderMat };
            if (hit.subKind === 'stomach') return { organId: 'stomach', material: stomachMat };
            if (hit.subKind === 'kidney') return { organId: 'kidneys', material: kidneyMat };
            if (hit.subKind === 'tract') return { organId: 'kidneys', material: urinaryTractMat };
            if (hit.subKind === 'small') return { organId: 'intestines', material: smallIntestineMat };
            return { organId: 'intestines', material: colonMat };
          },
          3
        );
        interactiveMeshes.push(...visceralKept);

        // 4. Heart & great vessels from cardiovascular system
        const cardioKept = pruneGLTFScene(
          cardiovascular.scene,
          (_mesh, name) => {
            const kind = classifyCardioMesh(name);
            if (!kind) return null;
            if (kind === 'vein') return { organId: 'heart', material: veinMat };
            if (kind === 'artery') return { organId: 'heart', material: arteryMat };
            return { organId: 'heart', material: heartMuscleMat };
          },
          4
        );
        interactiveMeshes.push(...cardioKept);

        // Re-parent heart meshes around their shared anatomical centroid for physiological pulse
        const heartOnly = cardioKept.filter((m) => classifyCardioMesh(getMeshDisplayName(m)) === 'chamber');
        if (heartOnly.length > 0) {
          cardiovascular.scene.updateMatrixWorld(true);
          const hBox = new THREE.Box3();
          heartOnly.forEach((m) => hBox.expandByObject(m));
          const hCenter = new THREE.Vector3();
          hBox.getCenter(hCenter);
          heartPivot = new THREE.Group();
          heartPivot.position.copy(hCenter);
          cardiovascular.scene.add(heartPivot);
          heartPivot.updateMatrixWorld(true);
          heartOnly.forEach((m) => heartPivot?.attach(m));
        }

        // 5. Brain, cerebellum & brainstem from nervous system
        const brainKept = pruneGLTFScene(
          nervous.scene,
          (_mesh, name, worldY) => {
            const part = classifyBrainMesh(name, worldY);
            if (!part) return null;
            if (part === 'cerebellum') return { organId: 'brain', material: brainCerebMat };
            if (part === 'stem') return { organId: 'brain', material: brainStemMat };
            return { organId: 'brain', material: brainCortexMat };
          },
          5
        );
        interactiveMeshes.push(...brainKept);

        // Add systems back-to-front so transparent outer shell renders cleanly around organs
        anatomyRoot.add(visceral.scene);
        anatomyRoot.add(cardiovascular.scene);
        anatomyRoot.add(nervous.scene);
        anatomyRoot.add(skeletal.scene);
        anatomyRoot.add(muscular.scene);

        setIsLoading(false);
      })
      .catch(() => {
        if (!disposed) {
          setLoadFailed(true);
          setIsLoading(false);
        }
      });

    // Camera & pivot transition state
    let transitionProgress = 1;
    let pivotStartRotY = 0;
    const transitionStartPos = new THREE.Vector3();
    const transitionEndPos = new THREE.Vector3();

    viewPresetSetterRef.current = (preset: ViewPreset) => {
      transitionStartPos.copy(camera.position);
      transitionEndPos.copy(CAMERA_PRESETS[preset]);
      // Wrap current pivot rotation into [-PI, PI] for shortest return to canonical anatomy angle
      const twoPi = Math.PI * 2;
      pivotStartRotY = ((((rootPivot.rotation.y + Math.PI) % twoPi) + twoPi) % twoPi) - Math.PI;
      rootPivot.rotation.y = pivotStartRotY;
      controls.target.copy(CAMERA_TARGET);
      transitionProgress = 0;
    };

    // Raycasting for organ hover + click selection
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2(-99, -99);
    let pointerActive = false;

    const getHitOrganId = (clientX: number, clientY: number): string | null => {
      if (interactiveMeshes.length === 0) return null;
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(interactiveMeshes, false);
      for (const hit of hits) {
        const oid = hit.object.userData.organId as string | undefined;
        if (oid && ORGAN_CATALOG[oid]) return oid;
      }
      return null;
    };

    const handlePointerMove = (e: PointerEvent) => {
      pointerActive = true;
      const hitId = getHitOrganId(e.clientX, e.clientY);
      if (hitId !== hoveredIdRef.current) {
        hoveredIdRef.current = hitId;
        renderer.domElement.style.cursor = hitId ? 'pointer' : 'grab';
        setHoveredOrgan(hitId ? ORGAN_CATALOG[hitId] : null);
      }
    };

    const handlePointerLeave = () => {
      pointerActive = false;
      hoveredIdRef.current = null;
      renderer.domElement.style.cursor = 'grab';
      setHoveredOrgan(null);
    };

    let downPos = { x: 0, y: 0 };
    const handlePointerDown = (e: PointerEvent) => {
      downPos = { x: e.clientX, y: e.clientY };
      renderer.domElement.style.cursor = 'grabbing';
    };

    const handlePointerUp = (e: PointerEvent) => {
      const dist = Math.hypot(e.clientX - downPos.x, e.clientY - downPos.y);
      renderer.domElement.style.cursor = hoveredIdRef.current ? 'pointer' : 'grab';
      if (dist < 6) {
        const hitId = getHitOrganId(e.clientX, e.clientY);
        setSelectedOrgan((prev) => {
          if (!hitId) return null;
          return prev?.id === hitId ? null : ORGAN_CATALOG[hitId];
        });
      }
    };

    const canvas = renderer.domElement;
    canvas.style.cursor = 'grab';
    canvas.addEventListener('pointermove', handlePointerMove);
    canvas.addEventListener('pointerleave', handlePointerLeave);
    canvas.addEventListener('pointerdown', handlePointerDown);
    canvas.addEventListener('pointerup', handlePointerUp);

    const resizeObserver = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const w = Math.max(entry.contentRect.width, 1);
        const h = Math.max(entry.contentRect.height, 1);
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        renderer.setSize(w, h);
      }
    });
    resizeObserver.observe(container);

    let rafId = 0;
    const clock = new THREE.Clock();

    const animate = () => {
      rafId = requestAnimationFrame(animate);
      const dt = Math.min(clock.getDelta(), 0.05);
      const elapsed = clock.elapsedTime;

      if (transitionProgress < 1) {
        transitionProgress = Math.min(1, transitionProgress + dt * 3.2);
        const ease = 1 - Math.pow(1 - transitionProgress, 3);
        camera.position.lerpVectors(transitionStartPos, transitionEndPos, ease);
        rootPivot.rotation.y = pivotStartRotY * (1 - ease);
        camera.lookAt(CAMERA_TARGET);
      } else if (isRotatingRef.current && !pointerActive && !selectedIdRef.current) {
        rootPivot.rotation.y += dt * 0.24;
      }

      // Physiological cardiac cycle (~68 BPM)
      if (heartPivot) {
        const phase = (elapsed * 1.13) % 1;
        const beat = Math.exp(-Math.pow((phase - 0.16) / 0.075, 2)) + 0.45 * Math.exp(-Math.pow((phase - 0.36) / 0.085, 2));
        heartPivot.scale.setScalar(1 + beat * 0.045);
      }

        // Subtle blue hover / selection highlights preserving 3D tissue shading
      const activeHover = hoveredIdRef.current;
      const activeSelect = selectedIdRef.current;
      for (const [oid, mats] of Object.entries(organMaterials)) {
        const isSelected = activeSelect === oid;
        const isHovered = activeHover === oid;
        const targetColor = isSelected ? SELECT_BLUE : isHovered ? HOVER_BLUE : ZERO_EMISSIVE;
        const targetIntensity = isSelected ? 0.42 : isHovered ? 0.32 : 0;
        for (const mat of mats) {
          mat.emissive.lerp(targetColor, Math.min(1, dt * 10));
          mat.emissiveIntensity += (targetIntensity - mat.emissiveIntensity) * Math.min(1, dt * 10);
        }
      }

      outerRing.rotation.z = elapsed * 0.18;
      innerRing.rotation.z = -elapsed * 0.25;

      controls.update();
      renderer.render(scene, camera);
    };

    animate();

    return () => {
      disposed = true;
      cancelAnimationFrame(rafId);
      resizeObserver.disconnect();
      canvas.removeEventListener('pointermove', handlePointerMove);
      canvas.removeEventListener('pointerleave', handlePointerLeave);
      canvas.removeEventListener('pointerdown', handlePointerDown);
      canvas.removeEventListener('pointerup', handlePointerUp);

      controls.dispose();
      dracoLoader.dispose();
      envTarget.dispose();

      loadedScenes.forEach((sc) => disposeResourceTree(sc));
      disposeResourceTree(baseGroup);

      Object.values(organMaterials).forEach((list) => list.forEach((m) => m.dispose()));
      bodyShellMat.dispose();
      skeletonMat.dispose();
      ringMatOuter.dispose();
      ringMatInner.dispose();

      renderer.dispose();
      if (canvas.parentNode === container) {
        container.removeChild(canvas);
      }
    };
  }, []);

  const handleSelectView = (preset: ViewPreset) => {
    setActiveView(preset);
    viewPresetSetterRef.current?.(preset);
  };

  const handleReset = () => {
    setSelectedOrgan(null);
    setHoveredOrgan(null);
    setActiveView('front');
    setIsRotating(true);
    viewPresetSetterRef.current?.('front');
  };

  const displayOrgan = hoveredOrgan || selectedOrgan;

  return (
    <div className={`relative select-none ${className}`}>
      <div
        ref={mountRef}
        className="w-full h-full"
        title="Drag to rotate 360° • Scroll to zoom • Click an organ to highlight"
      />

      {isLoading && !loadFailed && (
        <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
          <div
            className={`px-3 py-1.5 rounded-full text-[11px] font-medium backdrop-blur-md border ${
              isDark
                ? 'bg-slate-900/75 border-sky-400/25 text-sky-200'
                : 'bg-white/85 border-blue-300/60 text-slate-700'
            }`}
          >
            Loading 3D Anatomy…
          </div>
        </div>
      )}

      {displayOrgan && (
        <div
          className={`pointer-events-none absolute top-4 left-2 px-2.5 py-1 rounded-full backdrop-blur-md border shadow-lg transition-all duration-150 flex items-center gap-1.5 whitespace-nowrap ${
            isDark
              ? 'bg-slate-900/85 border-sky-400/35 text-slate-100'
              : 'bg-white/90 border-blue-300/70 text-slate-800 shadow-blue-900/10'
          }`}
        >
          <span
            className="w-2 h-2 rounded-full shrink-0"
            style={{ backgroundColor: displayOrgan.accent, boxShadow: `0 0 8px ${displayOrgan.accent}` }}
          />
          <span className="text-[11px] font-semibold tracking-tight">{displayOrgan.name}</span>
          <span className="text-[10px] opacity-65">• {displayOrgan.endpoint}</span>
        </div>
      )}

      {/* Interactive 3D HUD controls */}
      <div
        className={`absolute bottom-1 left-1/2 -translate-x-1/2 flex items-center gap-1 px-2 py-1 rounded-full backdrop-blur-md border transition-colors ${
          isDark
            ? 'bg-slate-950/70 border-sky-400/20 text-slate-300'
            : 'bg-white/85 border-blue-200/80 text-slate-700 shadow-sm'
        }`}
      >
        {(['front', 'side', 'back', 'top'] as ViewPreset[]).map((preset) => (
          <button
            key={preset}
            type="button"
            onClick={() => handleSelectView(preset)}
            className={`px-2 py-0.5 rounded-full text-[10px] font-medium capitalize transition-colors ${
              activeView === preset
                ? isDark
                  ? 'bg-sky-500/25 text-sky-300 border border-sky-400/40'
                  : 'bg-blue-600 text-white'
                : 'hover:bg-sky-500/10'
            }`}
          >
            {preset}
          </button>
        ))}

        <span className={`w-px h-3 mx-0.5 ${isDark ? 'bg-slate-700' : 'bg-slate-300'}`} />

        <button
          type="button"
          onClick={() => setIsRotating((r) => !r)}
          className="p-1 rounded-full hover:bg-sky-500/15 transition-colors"
          title={isRotating ? 'Pause rotation' : 'Resume rotation'}
          aria-label={isRotating ? 'Pause rotation' : 'Resume rotation'}
        >
          {isRotating ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
        </button>

        <button
          type="button"
          onClick={handleReset}
          className="p-1 rounded-full hover:bg-sky-500/15 transition-colors"
          title="Reset 3D view"
          aria-label="Reset 3D view"
        >
          <RotateCcw className="w-3 h-3" />
        </button>
      </div>
    </div>
  );
};
