import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { 
  RotateCcw, 
  Sparkles
} from 'lucide-react';
import { useTheme } from '../contexts/ThemeContext';

interface StageNode {
  id: string;
  name: string;
  category: 'ingest' | 'security' | 'evolution' | 'verify' | 'benchmark' | 'pareto' | 'deploy';
  position: [number, number, number];
  color: number;
  description: string;
  metrics: { label: string; value: string }[];
}

const PIPELINE_NODES: StageNode[] = [
  {
    id: 'node-ast',
    name: '1. AST Source Ingestion',
    category: 'ingest',
    position: [-18, 0, 0],
    color: 0x38bdf8, // sky-400
    description: 'Deconstructs source code into abstract syntax tree nodes for semantic inspection.',
    metrics: [
      { label: 'Parser', value: 'Python 3.12+ AST' },
      { label: 'Tokens', value: '1,420 parsed' },
      { label: 'Syntax', value: 'Verified valid' },
    ],
  },
  {
    id: 'node-sandbox',
    name: '2. AST Security Sandbox Guard',
    category: 'security',
    position: [-12, 4, 3],
    color: 0x34d399, // emerald-400
    description: 'Enforces zero-trust isolation: intercepts forbidden modules (os, sys, socket), eval/exec, and dunder tampering.',
    metrics: [
      { label: 'Security Policy', value: 'Zero-Trust Strict' },
      { label: 'Blocked Modules', value: '18 forbidden' },
      { label: 'Isolation Status', value: 'Enforced' },
    ],
  },
  {
    id: 'node-mutator',
    name: '3. Genetic Recombination & Mutator',
    category: 'evolution',
    position: [-6, -2, -2],
    color: 0x818cf8, // indigo-400
    description: 'Applies AST transformations: threshold hyperparameter tuning, loop unrolling, and algorithmic template synthesis.',
    metrics: [
      { label: 'Population', value: '8 candidates' },
      { label: 'Mutation Rate', value: '0.40' },
      { label: 'Crossover', value: 'Dual-Parent AST' },
    ],
  },
  {
    id: 'node-verifier',
    name: '4. Differential Property Verifier',
    category: 'verify',
    position: [0, 3, 2],
    color: 0x10b981, // emerald-500
    description: 'Rigorous property-based testing against mathematical invariants. Incorrect implementations are rejected immediately.',
    metrics: [
      { label: 'Monotonicity', value: '100% Passed' },
      { label: 'Multiset Conservation', value: 'Valid' },
      { label: 'Differential Match', value: 'Ground Truth OK' },
    ],
  },
  {
    id: 'node-benchmark',
    name: '5. Nanosecond Empirical Profiler',
    category: 'benchmark',
    position: [6, -3, 0],
    color: 0x06b6d4, // cyan-500
    description: 'High-precision nanosecond latency measurement with warmup iterations, GC pauses, and heap memory tracing.',
    metrics: [
      { label: 'Timer', value: 'time.perf_counter_ns' },
      { label: 'Warmup Runs', value: '3 cycles' },
      { label: 'Memory Profiler', value: 'tracemalloc' },
    ],
  },
  {
    id: 'node-pareto',
    name: '6. Pareto Multi-Objective Selection',
    category: 'pareto',
    position: [12, 3, -2],
    color: 0xf59e0b, // amber-500
    description: 'Ranks valid candidates on the Pareto frontier balancing execution latency, peak memory, and asymptotic Big-O fit.',
    metrics: [
      { label: 'Objective', value: 'Speedup vs Memory' },
      { label: 'Elite Preserved', value: 'Top 2 Candidates' },
      { label: 'Complexity Fit', value: 'O(N log N) R² 0.998' },
    ],
  },
  {
    id: 'node-deploy',
    name: '7. Verified Algorithmic Artifact',
    category: 'deploy',
    position: [18, 0, 0],
    color: 0xec4899, // pink-500
    description: 'Generates hardened production-ready algorithm candidate with mathematical verification certificate.',
    metrics: [
      { label: 'Measured Speedup', value: '11.0x Peak' },
      { label: 'Verification Pass', value: '100% Guaranteed' },
      { label: 'Export Formats', value: 'Python / C++ / MD' },
    ],
  },
];

interface ThreeWorkflow3DProps {
  interactive?: boolean;
  heightClass?: string;
}

export const ThreeWorkflow3D: React.FC<ThreeWorkflow3DProps> = ({ 
  interactive: _interactive = true, 
  heightClass = 'h-[540px]' 
}) => {
  const mountRef = useRef<HTMLDivElement>(null);
  const { reducedMotion } = useTheme();
  const [selectedNode, setSelectedNode] = useState<StageNode | null>(PIPELINE_NODES[3]);
  const [autoRotate, setAutoRotate] = useState<boolean>(!reducedMotion);
  const [speedMultiplier, setSpeedMultiplier] = useState<number>(1);
  const [activePreset, setActivePreset] = useState<'pipeline' | 'swarm' | 'top'>('pipeline');

  const autoRotateRef = useRef<boolean>(autoRotate);
  const speedRef = useRef<number>(speedMultiplier);
  const reducedMotionRef = useRef<boolean>(reducedMotion);

  useEffect(() => {
    autoRotateRef.current = autoRotate && !reducedMotion;
  }, [autoRotate, reducedMotion]);

  useEffect(() => {
    speedRef.current = speedMultiplier;
  }, [speedMultiplier]);

  useEffect(() => {
    reducedMotionRef.current = reducedMotion;
  }, [reducedMotion]);

  // References for animation
  const sceneRef = useRef<THREE.Scene | null>(null);
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null);
  const rendererRef = useRef<THREE.WebGLRenderer | null>(null);
  const meshesRef = useRef<THREE.Mesh[]>([]);
  const particlesRef = useRef<THREE.Points | null>(null);
  const pulseRingsRef = useRef<THREE.Mesh[]>([]);
  const candidatesRef = useRef<{ mesh: THREE.Mesh; speed: number; orbitRadius: number; angle: number; yBase: number }[]>([]);

  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    const width = container.clientWidth;
    const height = container.clientHeight;

    // 1. Scene
    const scene = new THREE.Scene();
    sceneRef.current = scene;
    scene.fog = new THREE.FogExp2(0x020617, 0.02);

    // 2. Camera
    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
    cameraRef.current = camera;
    camera.position.set(0, 8, 34);

    // 3. Renderer
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    rendererRef.current = renderer;
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.2;
    container.replaceChildren(renderer.domElement);

    // 4. Lights
    const ambientLight = new THREE.AmbientLight(0xffffff, 0.7);
    scene.add(ambientLight);

    const dirLight1 = new THREE.DirectionalLight(0x06b6d4, 2.5);
    dirLight1.position.set(20, 30, 20);
    scene.add(dirLight1);

    const dirLight2 = new THREE.DirectionalLight(0xa855f7, 2.0);
    dirLight2.position.set(-20, -10, -20);
    scene.add(dirLight2);

    const pointLight = new THREE.PointLight(0x38bdf8, 3, 50);
    pointLight.position.set(0, 0, 5);
    scene.add(pointLight);

    // 5. Grid helper (Cyberpunk holographic floor)
    const gridHelper = new THREE.GridHelper(60, 40, 0x06b6d4, 0x1e293b);
    gridHelper.position.y = -8;
    scene.add(gridHelper);

    // 6. Create Pipeline Nodes
    const meshes: THREE.Mesh[] = [];
    const pulseRings: THREE.Mesh[] = [];

    PIPELINE_NODES.forEach((node) => {
      // Outer Glowing Ring / Cage
      const cageGeo = new THREE.IcosahedronGeometry(1.6, 1);
      const cageMat = new THREE.MeshStandardMaterial({
        color: node.color,
        wireframe: true,
        transparent: true,
        opacity: 0.45,
        emissive: node.color,
        emissiveIntensity: 0.3,
      });
      const cageMesh = new THREE.Mesh(cageGeo, cageMat);
      cageMesh.position.set(...node.position);
      cageMesh.userData = { nodeData: node, isCage: true };
      scene.add(cageMesh);

      // Core Solid Sphere
      const coreGeo = new THREE.SphereGeometry(0.9, 32, 32);
      const coreMat = new THREE.MeshStandardMaterial({
        color: node.color,
        roughness: 0.2,
        metalness: 0.8,
        emissive: node.color,
        emissiveIntensity: 0.5,
      });
      const coreMesh = new THREE.Mesh(coreGeo, coreMat);
      coreMesh.position.set(...node.position);
      coreMesh.userData = { nodeData: node, isCore: true };
      scene.add(coreMesh);
      meshes.push(coreMesh);

      // Pulse Disc
      const ringGeo = new THREE.RingGeometry(1.8, 2.1, 32);
      const ringMat = new THREE.MeshBasicMaterial({
        color: node.color,
        side: THREE.DoubleSide,
        transparent: true,
        opacity: 0.4,
      });
      const ringMesh = new THREE.Mesh(ringGeo, ringMat);
      ringMesh.position.set(...node.position);
      ringMesh.rotation.x = Math.PI / 2;
      scene.add(ringMesh);
      pulseRings.push(ringMesh);
    });
    meshesRef.current = meshes;
    pulseRingsRef.current = pulseRings;

    // 7. Connecting Spline Curves between nodes
    const curvePoints = PIPELINE_NODES.map((n) => new THREE.Vector3(...n.position));
    const curve = new THREE.CatmullRomCurve3(curvePoints);
    const tubeGeo = new THREE.TubeGeometry(curve, 120, 0.12, 8, false);
    const tubeMat = new THREE.MeshStandardMaterial({
      color: 0x0ea5e9,
      transparent: true,
      opacity: 0.35,
      emissive: 0x0284c7,
      emissiveIntensity: 0.2,
      wireframe: true,
    });
    const tubeMesh = new THREE.Mesh(tubeGeo, tubeMat);
    scene.add(tubeMesh);

    // 8. Dynamic Particle Stream along the curve
    const particleCount = 180;
    const particleGeo = new THREE.BufferGeometry();
    const particlePositions = new Float32Array(particleCount * 3);
    const particleOffsets = new Float32Array(particleCount);

    for (let i = 0; i < particleCount; i++) {
      const t = i / particleCount;
      const pt = curve.getPoint(t);
      particlePositions[i * 3] = pt.x;
      particlePositions[i * 3 + 1] = pt.y;
      particlePositions[i * 3 + 2] = pt.z;
      particleOffsets[i] = t;
    }

    particleGeo.setAttribute('position', new THREE.BufferAttribute(particlePositions, 3));
    const particleMat = new THREE.PointsMaterial({
      color: 0x38bdf8,
      size: 0.4,
      transparent: true,
      opacity: 0.9,
      blending: THREE.AdditiveBlending,
    });
    const particleSystem = new THREE.Points(particleGeo, particleMat);
    scene.add(particleSystem);
    particlesRef.current = particleSystem;

    // 9. Floating Algorithm Candidate Spheres
    const candidates: { mesh: THREE.Mesh; speed: number; orbitRadius: number; angle: number; yBase: number }[] = [];
    const candidateColors = [0x10b981, 0x06b6d4, 0xf59e0b, 0xec4899, 0x10b981, 0x3b82f6];

    for (let i = 0; i < 16; i++) {
      const col = candidateColors[i % candidateColors.length];
      const sphereGeo = new THREE.SphereGeometry(0.35, 16, 16);
      const sphereMat = new THREE.MeshStandardMaterial({
        color: col,
        emissive: col,
        emissiveIntensity: 0.6,
        roughness: 0.3,
      });
      const candMesh = new THREE.Mesh(sphereGeo, sphereMat);
      scene.add(candMesh);

      candidates.push({
        mesh: candMesh,
        speed: (0.5 + Math.random() * 0.8) * (Math.random() > 0.5 ? 1 : -1),
        orbitRadius: 2.5 + Math.random() * 5.5,
        angle: Math.random() * Math.PI * 2,
        yBase: -4 + Math.random() * 8,
      });
    }
    candidatesRef.current = candidates;

    // 10. Interactive Raycasting & Mouse Orbit
    const raycaster = new THREE.Raycaster();
    const mouse = new THREE.Vector2(-999, -999);
    let isMouseDown = false;
    let prevMouseX = 0;
    let prevMouseY = 0;
    let targetRotY = 0;
    let targetRotX = 0.15;

    const onPointerDown = (e: MouseEvent) => {
      isMouseDown = true;
      prevMouseX = e.clientX;
      prevMouseY = e.clientY;
    };

    const onPointerMove = (e: MouseEvent) => {
      const rect = container.getBoundingClientRect();
      mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;

      if (isMouseDown) {
        const deltaX = e.clientX - prevMouseX;
        const deltaY = e.clientY - prevMouseY;
        targetRotY += deltaX * 0.005;
        targetRotX += deltaY * 0.005;
        targetRotX = Math.max(-0.6, Math.min(0.8, targetRotX));
        prevMouseX = e.clientX;
        prevMouseY = e.clientY;
      }
    };

    const onPointerUp = () => {
      isMouseDown = false;
    };

    const onClick = () => {
      raycaster.setFromCamera(mouse, camera);
      const intersects = raycaster.intersectObjects(meshesRef.current);
      if (intersects.length > 0) {
        const targetNode = intersects[0].object.userData.nodeData as StageNode;
        if (targetNode) {
          setSelectedNode(targetNode);
        }
      }
    };

    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      camera.position.z += e.deltaY * 0.03;
      camera.position.z = Math.max(15, Math.min(60, camera.position.z));
    };

    const onTouchStart = (e: TouchEvent) => {
      if (e.touches.length === 1) {
        isMouseDown = true;
        prevMouseX = e.touches[0].clientX;
        prevMouseY = e.touches[0].clientY;
      }
    };

    const onTouchMove = (e: TouchEvent) => {
      if (isMouseDown && e.touches.length === 1) {
        const deltaX = e.touches[0].clientX - prevMouseX;
        const deltaY = e.touches[0].clientY - prevMouseY;
        targetRotY += deltaX * 0.005;
        targetRotX += deltaY * 0.005;
        targetRotX = Math.max(-0.6, Math.min(0.8, targetRotX));
        prevMouseX = e.touches[0].clientX;
        prevMouseY = e.touches[0].clientY;
      }
    };

    container.addEventListener('mousedown', onPointerDown);
    container.addEventListener('touchstart', onTouchStart, { passive: true });
    container.addEventListener('touchmove', onTouchMove, { passive: true });
    window.addEventListener('mousemove', onPointerMove);
    window.addEventListener('mouseup', onPointerUp);
    window.addEventListener('touchend', onPointerUp);
    container.addEventListener('click', onClick);
    container.addEventListener('wheel', onWheel, { passive: false });

    // Handle Window Resize
    const handleResize = () => {
      if (!container) return;
      const w = container.clientWidth;
      const h = container.clientHeight;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    window.addEventListener('resize', handleResize);

    // 11. Animation Loop
    let animationFrameId: number;
    let simTime = 0;
    let lastTs = performance.now();

    const animate = (now: number) => {
      animationFrameId = requestAnimationFrame(animate);
      const dt = Math.min(0.05, (now - lastTs) / 1000);
      lastTs = now;
      const spd = reducedMotionRef.current ? 0 : speedRef.current;
      simTime += dt * spd;
      const elapsed = simTime;

      // Camera Orbit Smoothing
      if (autoRotateRef.current && !isMouseDown) {
        targetRotY += 0.003 * spd;
      }
      scene.rotation.y += (targetRotY - scene.rotation.y) * 0.08;
      scene.rotation.x += (targetRotX - scene.rotation.x) * 0.08;

      // Pulse Nodes
      pulseRings.forEach((ring, idx) => {
        const scale = 1 + 0.15 * Math.sin(elapsed * 2.5 + idx);
        ring.scale.set(scale, scale, 1);
        const mat = ring.material as THREE.MeshBasicMaterial;
        mat.opacity = 0.25 + 0.2 * Math.cos(elapsed * 2.5 + idx);
      });

      // Animate stream particles along curve
      if (particlesRef.current) {
        const positions = particlesRef.current.geometry.attributes.position.array as Float32Array;
        for (let i = 0; i < particleCount; i++) {
          let t = (particleOffsets[i] + elapsed * 0.08) % 1.0;
          if (t < 0) t += 1.0;
          const pt = curve.getPoint(t);
          positions[i * 3] = pt.x;
          positions[i * 3 + 1] = pt.y;
          positions[i * 3 + 2] = pt.z;
        }
        particlesRef.current.geometry.attributes.position.needsUpdate = true;
      }

      // Animate Candidate Spheres
      candidates.forEach((cand, idx) => {
        cand.angle += cand.speed * 0.02 * spd;
        const targetNode = PIPELINE_NODES[idx % PIPELINE_NODES.length];
        const center = targetNode.position;
        cand.mesh.position.x = center[0] + Math.cos(cand.angle) * cand.orbitRadius;
        cand.mesh.position.z = center[2] + Math.sin(cand.angle) * cand.orbitRadius;
        cand.mesh.position.y = center[1] + Math.sin(elapsed * 2 + idx) * 1.5;
      });

      renderer.render(scene, camera);
    };

    animationFrameId = requestAnimationFrame(animate);

    return () => {
      cancelAnimationFrame(animationFrameId);
      container.removeEventListener('mousedown', onPointerDown);
      container.removeEventListener('touchstart', onTouchStart);
      container.removeEventListener('touchmove', onTouchMove);
      window.removeEventListener('mousemove', onPointerMove);
      window.removeEventListener('mouseup', onPointerUp);
      window.removeEventListener('touchend', onPointerUp);
      container.removeEventListener('click', onClick);
      container.removeEventListener('wheel', onWheel);
      window.removeEventListener('resize', handleResize);
      renderer.dispose();
    };
  }, []);

  // Preset camera transition
  const handlePreset = (preset: 'pipeline' | 'swarm' | 'top') => {
    setActivePreset(preset);
    if (!cameraRef.current || !sceneRef.current) return;
    if (preset === 'pipeline') {
      cameraRef.current.position.set(0, 8, 34);
      sceneRef.current.rotation.set(0.1, 0, 0);
    } else if (preset === 'swarm') {
      cameraRef.current.position.set(0, 2, 22);
      sceneRef.current.rotation.set(0.2, Math.PI / 4, 0);
    } else if (preset === 'top') {
      cameraRef.current.position.set(0, 32, 8);
      sceneRef.current.rotation.set(-Math.PI / 3, 0, 0);
    }
  };

  return (
    <div className={`relative w-full ${heightClass} rounded-2xl border border-cyan-500/30 bg-slate-950/90 overflow-hidden shadow-2xl shadow-cyan-950/40 select-none`}>
      {/* 3D WebGL Canvas Container */}
      <div ref={mountRef} className="w-full h-full cursor-grab active:cursor-grabbing" />

      {/* Floating Header Overlay */}
      <div className="absolute top-4 left-4 z-10 flex items-center gap-2 pointer-events-auto">
        <div className="px-3 py-1.5 rounded-lg bg-slate-900/80 backdrop-blur border border-slate-700/80 flex items-center gap-2 text-xs font-mono text-cyan-300 shadow-md">
          <Sparkles className="w-3.5 h-3.5 text-cyan-400 animate-spin" />
          <span className="font-bold">EvoCode 3D Holographic Pipeline</span>
        </div>

        <div className="px-2.5 py-1 rounded-md bg-emerald-500/10 border border-emerald-500/30 text-[10px] font-mono text-emerald-400 flex items-center gap-1.5">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-ping"></span>
          <span>LIVE 3D SIMULATION</span>
        </div>
      </div>

      {/* Floating Controls Bar (Bottom Left) */}
      <div className="absolute bottom-4 left-4 z-10 flex items-center gap-2 pointer-events-auto bg-slate-900/80 backdrop-blur px-3 py-2 rounded-xl border border-slate-800 text-xs text-slate-300">
        <button
          onClick={() => setAutoRotate(!autoRotate)}
          className={`px-2.5 py-1 rounded-md flex items-center gap-1.5 transition-colors font-mono text-[11px] ${
            autoRotate
              ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40'
              : 'bg-slate-800 text-slate-400 hover:text-white'
          }`}
        >
          <RotateCcw className="w-3 h-3" />
          <span>{autoRotate ? 'Auto Orbit: ON' : 'Orbit: OFF'}</span>
        </button>

        <div className="h-4 w-px bg-slate-800" />

        <div className="flex items-center gap-1.5">
          <button
            onClick={() => handlePreset('pipeline')}
            className={`px-2 py-0.5 rounded text-[10px] font-mono ${
              activePreset === 'pipeline' ? 'bg-cyan-500 text-slate-950 font-bold' : 'text-slate-400 hover:text-white'
            }`}
          >
            Pipeline
          </button>
          <button
            onClick={() => handlePreset('swarm')}
            className={`px-2 py-0.5 rounded text-[10px] font-mono ${
              activePreset === 'swarm' ? 'bg-cyan-500 text-slate-950 font-bold' : 'text-slate-400 hover:text-white'
            }`}
          >
            Swarm
          </button>
          <button
            onClick={() => handlePreset('top')}
            className={`px-2 py-0.5 rounded text-[10px] font-mono ${
              activePreset === 'top' ? 'bg-cyan-500 text-slate-950 font-bold' : 'text-slate-400 hover:text-white'
            }`}
          >
            Top-Down
          </button>
        </div>

        <div className="h-4 w-px bg-slate-800" />

        <div className="flex items-center gap-1.5 text-[10px] font-mono text-slate-400">
          <span>Speed:</span>
          <button
            onClick={() => setSpeedMultiplier(speedMultiplier === 1 ? 2 : speedMultiplier === 2 ? 0.5 : 1)}
            className="px-1.5 py-0.5 rounded bg-slate-800 text-cyan-400 font-bold"
          >
            {speedMultiplier}x
          </button>
        </div>
      </div>

      {/* Floating 3D Node Telemetry Inspector (Top Right) */}
      {selectedNode && (
        <div className="absolute top-4 right-4 z-10 w-80 max-w-[calc(100%-2rem)] bg-slate-900/90 backdrop-blur-md rounded-xl border border-cyan-500/40 p-4 shadow-2xl text-xs space-y-3 pointer-events-auto transition-all">
          <div className="flex items-start justify-between">
            <div>
              <div className="text-[10px] font-mono text-cyan-400 uppercase tracking-wider">
                STAGE INSPECTOR
              </div>
              <h3 className="text-sm font-bold text-white mt-0.5">{selectedNode.name}</h3>
            </div>
            <span
              className="w-3 h-3 rounded-full shadow-[0_0_8px_currentColor]"
              style={{ backgroundColor: `#${selectedNode.color.toString(16).padStart(6, '0')}`, color: `#${selectedNode.color.toString(16).padStart(6, '0')}` }}
            />
          </div>

          <p className="text-slate-300 text-[11px] leading-relaxed">
            {selectedNode.description}
          </p>

          <div className="p-2.5 rounded-lg bg-slate-950/80 border border-slate-800 space-y-1.5 font-mono text-[10px]">
            {selectedNode.metrics.map((m, idx) => (
              <div key={idx} className="flex items-center justify-between">
                <span className="text-slate-400">{m.label}:</span>
                <span className="text-cyan-300 font-semibold">{m.value}</span>
              </div>
            ))}
          </div>

          <div className="text-[10px] text-slate-500 flex items-center justify-between">
            <span>Click any 3D node to inspect</span>
            <span className="font-mono text-cyan-400">Drag to rotate • Scroll to zoom</span>
          </div>
        </div>
      )}
    </div>
  );
};
