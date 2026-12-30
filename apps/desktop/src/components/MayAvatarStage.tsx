import React, { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { VRM, VRMLoaderPlugin, VRMUtils } from "@pixiv/three-vrm";

export type MayMood = "neutral" | "playful" | "focused" | "sarcastic" | "surprised";

interface MayAvatarStageProps {
  mood: MayMood;
  speaking: boolean;
  energy: number;
  modelUrl: string;
}

export const MayAvatarStage: React.FC<MayAvatarStageProps> = ({
  mood,
  speaking,
  energy,
  modelUrl,
}) => {
  const mountRef = useRef<HTMLDivElement | null>(null);
  const vrmRef = useRef<VRM | null>(null);
  const moodRef = useRef<MayMood>(mood);
  const speakingRef = useRef<boolean>(speaking);
  const energyRef = useRef<number>(energy);
  const [status, setStatus] = useState<string>("Loading 3D May Avatar...");

  moodRef.current = mood;
  speakingRef.current = speaking;
  energyRef.current = energy;

  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(
      26,
      container.clientWidth / container.clientHeight,
      0.1,
      20
    );
    camera.position.set(0, 1.33, 1.18);
    camera.lookAt(0, 1.25, 0);

    const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(container.clientWidth, container.clientHeight);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    container.appendChild(renderer.domElement);

    // Dramatic obsidian + crimson studio lighting
    const ambient = new THREE.AmbientLight(0xffd6de, 0.55);
    scene.add(ambient);

    const keyLight = new THREE.DirectionalLight(0xfff1f4, 1.45);
    keyLight.position.set(0.8, 1.8, 1.6);
    scene.add(keyLight);

    const crimsonRim = new THREE.DirectionalLight(0xff1e42, 2.6);
    crimsonRim.position.set(-1.3, 1.5, -1.2);
    scene.add(crimsonRim);

    const crimsonFill = new THREE.PointLight(0xff1e42, 1.6, 5);
    crimsonFill.position.set(0.9, 1.0, 0.8);
    scene.add(crimsonFill);

    const lookTarget = new THREE.Object3D();
    lookTarget.position.set(0, 1.42, 1.5);
    scene.add(lookTarget);

    const onPointerMove = (e: PointerEvent) => {
      const nx = (e.clientX / window.innerWidth) * 2 - 1;
      const ny = -((e.clientY / window.innerHeight) * 2 - 1);
      lookTarget.position.set(nx * 0.65, 1.38 + ny * 0.35, 1.5);
    };
    window.addEventListener("pointermove", onPointerMove);

    const loader = new GLTFLoader();
    loader.register((parser) => new VRMLoaderPlugin(parser));

    let disposed = false;
    loader.load(
      modelUrl,
      (gltf) => {
        if (disposed) return;
        const vrm = gltf.userData.vrm as VRM | undefined;
        if (!vrm) {
          setStatus("Avatar loaded without VRM metadata");
          return;
        }
        VRMUtils.removeUnnecessaryVertices(gltf.scene);
        VRMUtils.combineSkeletons(gltf.scene);
        VRMUtils.rotateVRM0(vrm);

        vrm.scene.position.set(0, 0, 0);
        if (vrm.lookAt) {
          vrm.lookAt.target = lookTarget;
        }
        scene.add(vrm.scene);
        vrmRef.current = vrm;
        setStatus("");
      },
      undefined,
      (err) => {
        console.error(err);
        setStatus("3D model asset missing — run avatar build step");
      }
    );

    const onResize = () => {
      if (!container) return;
      camera.aspect = container.clientWidth / container.clientHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(container.clientWidth, container.clientHeight);
    };
    window.addEventListener("resize", onResize);

    const clock = new THREE.Clock();
    let blinkTimer = 0;
    let nextBlink = 2.6;
    let rafId = 0;

    const animate = () => {
      rafId = requestAnimationFrame(animate);
      const dt = Math.min(clock.getDelta(), 0.05);
      const elapsed = clock.elapsedTime;
      const vrm = vrmRef.current;

      if (vrm) {
        // Subtle natural breathing & idle posture
        const chest = vrm.humanoid?.getNormalizedBoneNode("upperChest") ?? vrm.humanoid?.getNormalizedBoneNode("chest");
        const head = vrm.humanoid?.getNormalizedBoneNode("head");
        const leftUpperArm = vrm.humanoid?.getNormalizedBoneNode("leftUpperArm");
        const rightUpperArm = vrm.humanoid?.getNormalizedBoneNode("rightUpperArm");

        if (chest) {
          chest.rotation.x = Math.sin(elapsed * 1.4) * 0.018;
        }
        if (head) {
          const moodTilt = moodRef.current === "playful" ? 0.06 : moodRef.current === "sarcastic" ? -0.05 : 0;
          head.rotation.z = moodTilt + Math.sin(elapsed * 0.85) * 0.03;
          head.rotation.y = Math.sin(elapsed * 0.52) * 0.05;
        }
        // Relaxed natural arms-down pose instead of T-pose
        const leftLowerArm = vrm.humanoid?.getNormalizedBoneNode("leftLowerArm");
        const rightLowerArm = vrm.humanoid?.getNormalizedBoneNode("rightLowerArm");
        if (leftUpperArm) leftUpperArm.rotation.z = 1.22 + Math.sin(elapsed * 1.4) * 0.012;
        if (rightUpperArm) rightUpperArm.rotation.z = -1.22 - Math.sin(elapsed * 1.4) * 0.012;
        if (leftLowerArm) leftLowerArm.rotation.y = -0.18;
        if (rightLowerArm) rightLowerArm.rotation.y = 0.18;

        // Natural blinking
        blinkTimer += dt;
        let blinkVal = 0;
        if (blinkTimer > nextBlink) {
          const phase = blinkTimer - nextBlink;
          if (phase < 0.16) {
            blinkVal = Math.sin((phase / 0.16) * Math.PI);
          } else {
            blinkTimer = 0;
            nextBlink = 2.4 + Math.random() * 2.8;
          }
        }

        const em = vrm.expressionManager;
        if (em) {
          em.setValue("blink", blinkVal);
          em.setValue("happy", moodRef.current === "playful" ? 0.55 : 0.0);
          em.setValue("angry", moodRef.current === "focused" ? 0.35 : 0.0);
          em.setValue("relaxed", moodRef.current === "sarcastic" ? 0.5 : 0.12);
          em.setValue("surprised", moodRef.current === "surprised" ? 0.65 : 0.0);

          // Lip-sync driven by speech audio energy
          if (speakingRef.current) {
            const lvl = Math.min(1, energyRef.current * 1.8);
            const waveA = Math.max(0, Math.sin(elapsed * 16) * 0.5 + 0.5) * lvl;
            const waveO = Math.max(0, Math.cos(elapsed * 11) * 0.4 + 0.3) * lvl;
            em.setValue("aa", waveA * 0.78);
            em.setValue("oh", waveO * 0.45);
            em.setValue("ih", (1 - waveA) * lvl * 0.32);
          } else {
            em.setValue("aa", 0);
            em.setValue("oh", 0);
            em.setValue("ih", 0);
          }
        }

        vrm.update(dt);
      }

      renderer.render(scene, camera);
    };
    animate();

    return () => {
      disposed = true;
      cancelAnimationFrame(rafId);
      window.removeEventListener("resize", onResize);
      window.removeEventListener("pointermove", onPointerMove);
      renderer.dispose();
      if (renderer.domElement.parentElement === container) {
        container.removeChild(renderer.domElement);
      }
    };
  }, [modelUrl]);

  return (
    <div className="avatar-canvas-wrap" ref={mountRef}>
      {status && <div className="loading-banner">{status}</div>}
    </div>
  );
};
