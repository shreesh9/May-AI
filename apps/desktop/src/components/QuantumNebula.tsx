import { useEffect, useRef } from "react";
import * as THREE from "three";

const config = {
  particles: {
    count: 2600,
    size: 1.55,
    boxSize: 9.5,
  },
  colors: {
    baseHue: 357,
    hueVariance: 24,
    saturation: 0.96,
    lightness: 0.56,
  },
  simulation: {
    noiseSpeed: 0.09,
    noiseScale: 0.9,
    curlStrength: 0.0028,
    mouseRepulsion: 0.05,
    mouseRadius: 1.9,
    friction: 0.965,
  },
  camera: {
    fov: 68,
    initialDistance: 5.5,
    parallaxIntensity: 0.42,
  },
};

/**
 * Adapted 21st.dev QuantumNebula (red obsidian variant).
 * Runs flat Float32Arrays with zero per-frame allocations and pointer z=0 repulsion
 * behind May's 3D stage without competing with WebGL VRM framerate.
 */
export function QuantumNebula() {
  const mountRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const mount = mountRef.current;
    if (!mount) return;

    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const width = Math.max(1, mount.clientWidth);
    const height = Math.max(1, mount.clientHeight);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(config.camera.fov, width / height, 0.1, 100);
    camera.position.z = config.camera.initialDistance;

    const renderer = new THREE.WebGLRenderer({
      antialias: false,
      alpha: true,
      powerPreference: "high-performance",
    });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
    renderer.setSize(width, height);
    renderer.setClearColor(0x000000, 0);
    mount.appendChild(renderer.domElement);

    const count = config.particles.count;
    const positions = new Float32Array(count * 3);
    const velocities = new Float32Array(count * 3);
    const colors = new Float32Array(count * 3);
    const tmpColor = new THREE.Color();
    const half = config.particles.boxSize / 2;

    for (let i = 0; i < count; i++) {
      const i3 = i * 3;
      positions[i3] = (Math.random() - 0.5) * config.particles.boxSize;
      positions[i3 + 1] = (Math.random() - 0.5) * config.particles.boxSize;
      positions[i3 + 2] = (Math.random() - 0.5) * config.particles.boxSize;

      const hue =
        (config.colors.baseHue + (Math.random() - 0.5) * config.colors.hueVariance) / 360;
      tmpColor.setHSL(
        (hue + 1) % 1,
        config.colors.saturation,
        config.colors.lightness * (0.5 + Math.random() * 0.55)
      );
      colors[i3] = tmpColor.r;
      colors[i3 + 1] = tmpColor.g;
      colors[i3 + 2] = tmpColor.b;
    }

    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    geometry.setAttribute("color", new THREE.BufferAttribute(colors, 3));

    const material = new THREE.ShaderMaterial({
      uniforms: {
        u_pointSize: { value: config.particles.size * renderer.getPixelRatio() },
      },
      vertexShader: /* glsl */ `
        attribute vec3 color;
        varying vec3 vColor;
        uniform float u_pointSize;
        void main() {
          vColor = color;
          vec4 mvPosition = modelViewMatrix * vec4(position, 1.0);
          gl_PointSize = u_pointSize * (10.0 / max(1.0, -mvPosition.z));
          gl_Position = projectionMatrix * mvPosition;
        }
      `,
      fragmentShader: /* glsl */ `
        varying vec3 vColor;
        void main() {
          float d = distance(gl_PointCoord, vec2(0.5));
          float a = (1.0 - smoothstep(0.08, 0.5, d)) * 0.58;
          if (a < 0.01) discard;
          gl_FragColor = vec4(vColor, a);
        }
      `,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });

    const points = new THREE.Points(geometry, material);
    scene.add(points);

    const pointer = { x: -999, y: -999, active: false };
    const ndc = new THREE.Vector2();
    const raycaster = new THREE.Raycaster();
    const plane = new THREE.Plane(new THREE.Vector3(0, 0, 1), 0);
    const hit = new THREE.Vector3();

    const onPointerMove = (e: PointerEvent) => {
      ndc.x = (e.clientX / window.innerWidth) * 2 - 1;
      ndc.y = -(e.clientY / window.innerHeight) * 2 + 1;
      raycaster.setFromCamera(ndc, camera);
      if (raycaster.ray.intersectPlane(plane, hit)) {
        pointer.x = hit.x;
        pointer.y = hit.y;
        pointer.active = true;
      }
    };
    const onPointerLeave = () => {
      pointer.active = false;
    };

    const onResize = () => {
      const w = Math.max(1, mount.clientWidth);
      const h = Math.max(1, mount.clientHeight);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };

    window.addEventListener("pointermove", onPointerMove, { passive: true });
    window.addEventListener("pointerleave", onPointerLeave);
    window.addEventListener("resize", onResize);

    const clock = new THREE.Clock();
    const {
      noiseScale,
      noiseSpeed,
      curlStrength,
      friction,
      mouseRadius,
      mouseRepulsion,
    } = config.simulation;
    const radiusSq = mouseRadius * mouseRadius;

    let frameId = 0;
    let disposed = false;

    const tick = () => {
      if (disposed) return;
      const t = reduced ? 0 : clock.getElapsedTime() * noiseSpeed;

      for (let i = 0; i < count; i++) {
        const i3 = i * 3;
        let x = positions[i3];
        let y = positions[i3 + 1];
        let z = positions[i3 + 2];

        const cx = Math.sin(y * noiseScale + t);
        const cy = Math.cos(z * noiseScale + t * 1.1);
        const cz = Math.sin(x * noiseScale + t * 0.9);
        const inv = 1 / (Math.sqrt(cx * cx + cy * cy + cz * cz) + 1e-6);

        let vx = velocities[i3] + cx * inv * curlStrength;
        let vy = velocities[i3 + 1] + cy * inv * curlStrength;
        let vz = velocities[i3 + 2] + cz * inv * curlStrength;

        if (pointer.active) {
          const dx = x - pointer.x;
          const dy = y - pointer.y;
          const d2 = dx * dx + dy * dy;
          if (d2 < radiusSq) {
            const d = Math.sqrt(d2) + 1e-3;
            const f = (1 - d / mouseRadius) * mouseRepulsion;
            vx += (dx / d) * f;
            vy += (dy / d) * f;
          }
        }

        vx *= friction;
        vy *= friction;
        vz *= friction;

        x += vx;
        y += vy;
        z += vz;

        if (x > half) x -= config.particles.boxSize;
        else if (x < -half) x += config.particles.boxSize;
        if (y > half) y -= config.particles.boxSize;
        else if (y < -half) y += config.particles.boxSize;
        if (z > half) z -= config.particles.boxSize;
        else if (z < -half) z += config.particles.boxSize;

        positions[i3] = x;
        positions[i3 + 1] = y;
        positions[i3 + 2] = z;
        velocities[i3] = vx;
        velocities[i3 + 1] = vy;
        velocities[i3 + 2] = vz;
      }

      geometry.attributes.position.needsUpdate = true;

      camera.position.x += (ndc.x * config.camera.parallaxIntensity - camera.position.x) * 0.025;
      camera.position.y += (ndc.y * config.camera.parallaxIntensity - camera.position.y) * 0.025;
      camera.lookAt(scene.position);

      renderer.render(scene, camera);
      frameId = requestAnimationFrame(tick);
    };

    frameId = requestAnimationFrame(tick);

    return () => {
      disposed = true;
      cancelAnimationFrame(frameId);
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("pointerleave", onPointerLeave);
      window.removeEventListener("resize", onResize);
      geometry.dispose();
      material.dispose();
      renderer.dispose();
      if (renderer.domElement.parentElement === mount) {
        mount.removeChild(renderer.domElement);
      }
    };
  }, []);

  return <div ref={mountRef} className="nebula-layer" aria-hidden="true" />;
}
