import { useEffect, useMemo, useRef } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import * as THREE from "three";
import SockSilhouette from "../components/SockSilhouette.jsx";

const CAMERA_POSITION = [2.9, 1.8, 4.4];
const CAMERA_TARGET = [0, 0.82, 0];

function CameraFocus() {
  const { camera, size } = useThree();
  const position = useMemo(() => (
    size.width < 600
      ? CAMERA_POSITION.map((coordinate, index) => CAMERA_TARGET[index] + (coordinate - CAMERA_TARGET[index]) * 1.25)
      : CAMERA_POSITION
  ), [size.width]);

  useEffect(() => {
    camera.position.set(...position);
    camera.lookAt(...CAMERA_TARGET);
  }, [camera, position]);

  return null;
}

function SockSurface({ color, children, ...props }) {
  return (
    <mesh {...props} castShadow receiveShadow>
      {children}
      <meshStandardMaterial color={color} roughness={0.82} metalness={0.02} side={THREE.DoubleSide} />
    </mesh>
  );
}

function SockLeg({ side, color, darker, motionRef }) {
  const leg = useRef(null);
  motionRef.current[side] = leg;

  return (
    <group ref={leg} position={[side === "left" ? -0.36 : 0.36, 0, 0]} rotation={[0, side === "left" ? -0.08 : 0.08, 0]}>
      <mesh position={[0, 1.52, 0]} castShadow>
        <cylinderGeometry args={[0.125, 0.15, 0.48, 16]} />
        <meshStandardMaterial color="#b98568" roughness={0.88} />
      </mesh>

      <SockSurface color={color} position={[0, 0.83, 0]}>
        <cylinderGeometry args={[0.17, 0.19, 0.9, 20, 1, true]} />
      </SockSurface>
      <SockSurface color={color} position={[0, 1.28, 0]}>
        <cylinderGeometry args={[0.18, 0.18, 0.1, 20]} />
      </SockSurface>

      {[1.19, 1.23, 1.27].map((y) => (
        <SockSurface key={y} color={darker} position={[0, y, 0]} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[0.176, 0.009, 7, 24]} />
        </SockSurface>
      ))}

      <SockSurface color={darker} position={[0, 0.41, 0.02]} rotation={[Math.PI / 2, 0, 0]}>
        <torusGeometry args={[0.177, 0.018, 8, 24]} />
      </SockSurface>

      <SockSurface color={color} position={[0, 0.3, 0.19]} scale={[0.17, 0.12, 0.49]}>
        <sphereGeometry args={[1, 20, 16]} />
      </SockSurface>
      <SockSurface color={darker} position={[0, 0.3, -0.12]} scale={[0.17, 0.115, 0.16]}>
        <sphereGeometry args={[1, 16, 12]} />
      </SockSurface>
      <SockSurface color={darker} position={[0, 0.29, 0.61]} scale={[0.15, 0.1, 0.13]}>
        <sphereGeometry args={[1, 16, 12]} />
      </SockSurface>
      <SockSurface color={color} position={[0, 0.18, 0.18]} scale={[0.155, 0.035, 0.35]}>
        <sphereGeometry args={[1, 16, 10]} />
      </SockSurface>
    </group>
  );
}

function SockPair({ color, reducedMotion }) {
  const root = useRef(null);
  const motionRef = useRef({});
  const darker = useMemo(() => new THREE.Color(color).multiplyScalar(0.72), [color]);

  useFrame(({ clock }) => {
    const time = clock.elapsedTime;
    for (const [index, side] of ["left", "right"].entries()) {
      const leg = motionRef.current[side]?.current;
      if (!leg) continue;
      if (reducedMotion) {
        leg.position.y = 0;
        leg.rotation.x = 0;
        continue;
      }
      const step = Math.sin(time * 2.7 + index * Math.PI);
      leg.position.y = Math.max(0, step) * 0.07;
      leg.rotation.x = step * 0.12;
    }
    if (root.current) root.current.position.y = -0.18;
  });

  return (
    <group ref={root} position={[0, -0.18, 0]}>
      <SockLeg side="left" color={color} darker={darker} motionRef={motionRef} />
      <SockLeg side="right" color={color} darker={darker} motionRef={motionRef} />
    </group>
  );
}

function TennisCourt() {
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.035, -1.5]} receiveShadow>
        <planeGeometry args={[12, 28]} />
        <meshStandardMaterial color="#153e59" roughness={0.84} />
      </mesh>
      {[-2.2, 0, 2.2].map((x) => (
        <mesh key={`x-${x}`} position={[x, -0.025, -1.5]}>
          <boxGeometry args={[0.018, 0.012, 16]} />
          <meshBasicMaterial color="#d5f7ff" transparent opacity={0.72} />
        </mesh>
      ))}
      {[-5, 2].map((z) => (
        <mesh key={`z-${z}`} position={[0, -0.025, z]}>
          <boxGeometry args={[4.4, 0.012, 0.018]} />
          <meshBasicMaterial color="#d5f7ff" transparent opacity={0.72} />
        </mesh>
      ))}
    </group>
  );
}

export default function SockViewer({ color = "#f4f4f4", reducedMotion = false, label }) {
  return (
    <div className="sock-viewer sock-viewer--terrain" role="img" aria-label={label}>
      <Canvas
        fallback={<SockSilhouette color={color} title={label} />}
        dpr={[1, 1.5]}
        camera={{ position: CAMERA_POSITION, fov: 38 }}
        gl={{ antialias: true, alpha: true }}
      >
        <ambientLight intensity={0.9} />
        <directionalLight position={[4, 6, 5]} intensity={1.6} />
        <pointLight position={[-3, 2.5, -2]} color="#22d3ee" intensity={1.6} distance={10} />
        <TennisCourt />
        <SockPair color={color} reducedMotion={reducedMotion} />
        <CameraFocus />
      </Canvas>
    </div>
  );
}
