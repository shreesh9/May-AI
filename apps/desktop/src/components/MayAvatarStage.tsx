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
  impulseTick?: number;
  onPoke?: () => void;
}

export const MayAvatarStage: React.FC<MayAvatarStageProps> = ({
  mood,
  speaking,
  energy,
  modelUrl,
  impulseTick = 0,
  onPoke,
}) => {
  const mountRef = useRef<HTMLDivElement | null>(null);
  const vrmRef = useRef<VRM | null>(null);
  const moodRef = useRef<MayMood>(mood);
  const speakingRef = useRef<boolean>(speaking);
  const energyRef = useRef<number>(energy);
  const impulseStartRef = useRef<number>(-10);
  const [status, setStatus] = useState<string>("Loading 3D May Avatar...");

  moodRef.current = mood;
  speakingRef.current = speaking;
  energyRef.current = energy;

  useEffect(() => {
    if (impulseTick > 0) {
      impulseStartRef.current = performance.now() / 1000;
    }
  }, [impulseTick]);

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
    // Frame entire head/hair crown, choker, Om pendant cleavage, and crimson sweater cleanly
    camera.position.set(0, 1.28, 1.88);
    camera.lookAt(0, 1.20, 0);

    const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(container.clientWidth, container.clientHeight);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    container.appendChild(renderer.domElement);

    // Balanced studio lighting keeping pale porcelain skin crisp & sweater rich crimson
    const ambient = new THREE.AmbientLight(0xf6eef2, 0.72);
    scene.add(ambient);

    const keyLight = new THREE.DirectionalLight(0xfffaf8, 0.92);
    keyLight.position.set(0.6, 1.8, 1.8);
    scene.add(keyLight);

    const crimsonRim = new THREE.DirectionalLight(0xff1e42, 1.85);
    crimsonRim.position.set(-1.2, 1.5, -1.3);
    scene.add(crimsonRim);

    const subtleFill = new THREE.PointLight(0xff8ca0, 0.35, 4);
    subtleFill.position.set(0.8, 1.0, 1.1);
    scene.add(subtleFill);

    const lookTarget = new THREE.Object3D();
    lookTarget.position.set(0, 1.38, 1.5);
    scene.add(lookTarget);

    const onPointerMove = (e: PointerEvent) => {
      const nx = (e.clientX / window.innerWidth) * 2 - 1;
      const ny = -((e.clientY / window.innerHeight) * 2 - 1);
      lookTarget.position.set(nx * 0.65, 1.36 + ny * 0.35, 1.5);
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
        try {
          VRMUtils.removeUnnecessaryVertices(gltf.scene);
          VRMUtils.combineSkeletons(gltf.scene);
          VRMUtils.rotateVRM0(vrm);
        } catch (vrmErr) {
          console.error(vrmErr);
        }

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
    let lastPointerTime = 0;
    let rafId = 0;
    let hipsBaseY: number | null = null;

    const onPointerTrack = () => {
      lastPointerTime = clock.elapsedTime;
    };
    window.addEventListener("pointermove", onPointerTrack);

    const animate = () => {
      rafId = requestAnimationFrame(animate);
      const dt = Math.min(clock.getDelta(), 0.025);
      const elapsed = clock.elapsedTime;
      const vrm = vrmRef.current;

      if (vrm) {
        const isAttentive =
          speakingRef.current ||
          moodRef.current === "focused" ||
          moodRef.current === "playful" ||
          moodRef.current === "surprised";

        const hips = vrm.humanoid?.getNormalizedBoneNode("hips");
        const spine = vrm.humanoid?.getNormalizedBoneNode("spine");
        const chest =
          vrm.humanoid?.getNormalizedBoneNode("upperChest") ??
          vrm.humanoid?.getNormalizedBoneNode("chest");
        const neck = vrm.humanoid?.getNormalizedBoneNode("neck");
        const head = vrm.humanoid?.getNormalizedBoneNode("head");
        const leftShoulder = vrm.humanoid?.getNormalizedBoneNode("leftShoulder");
        const rightShoulder = vrm.humanoid?.getNormalizedBoneNode("rightShoulder");
        const leftUpperArm = vrm.humanoid?.getNormalizedBoneNode("leftUpperArm");
        const rightUpperArm = vrm.humanoid?.getNormalizedBoneNode("rightUpperArm");
        const leftLowerArm = vrm.humanoid?.getNormalizedBoneNode("leftLowerArm");
        const rightLowerArm = vrm.humanoid?.getNormalizedBoneNode("rightLowerArm");

        // Decaying physics bounce impulse when poked / waking / speaking
        const sinceImpulse = performance.now() / 1000 - impulseStartRef.current;
        const jiggleY =
          sinceImpulse >= 0 && sinceImpulse < 1.8
            ? Math.exp(-sinceImpulse * 3.4) * Math.sin(sinceImpulse * 16.0) * 0.028
            : 0;
        const jiggleTilt =
          sinceImpulse >= 0 && sinceImpulse < 1.8
            ? Math.exp(-sinceImpulse * 3.6) * Math.cos(sinceImpulse * 13.0) * 0.045
            : 0;

        // Smooth Wuthering-Waves-style idle breath + subtle bounce driving Bust & Hair SpringBones
        const freq = isAttentive ? 1.85 : 1.15;
        const amp = isAttentive ? 0.011 : 0.016;
        if (hips) {
          if (hipsBaseY === null) hipsBaseY = hips.position.y;
          hips.position.y =
            hipsBaseY +
            Math.sin(elapsed * freq) * amp +
            Math.sin(elapsed * (freq * 2.0)) * (amp * 0.25) +
            jiggleY;
          hips.rotation.z = Math.sin(elapsed * 0.55) * (isAttentive ? 0.012 : 0.024);
        }
        if (spine) {
          spine.rotation.x =
            Math.sin(elapsed * freq - 0.5) * 0.024 + (isAttentive ? -0.018 : 0.012) + jiggleTilt;
          spine.rotation.z = Math.sin(elapsed * 0.55) * (isAttentive ? -0.010 : -0.022);
        }
        if (chest) {
          chest.rotation.x =
            Math.sin(elapsed * freq - 0.85) * 0.032 + (isAttentive ? -0.022 : 0.010) - jiggleTilt * 0.5;
        }

        // Bored head drift vs locked-in attentive posture
        if (!isAttentive && elapsed - lastPointerTime > 2.5) {
          lookTarget.position.set(
            Math.sin(elapsed * 0.35) * 0.38,
            1.33 + Math.sin(elapsed * 0.55) * 0.08,
            1.5
          );
        } else if (isAttentive && elapsed - lastPointerTime > 2.5) {
          lookTarget.position.set(0, 1.38, 1.5);
        }

        if (neck && head) {
          if (isAttentive) {
            const moodTilt =
              moodRef.current === "playful"
                ? 0.075
                : moodRef.current === "sarcastic"
                  ? -0.055
                  : 0;
            neck.rotation.z = moodTilt * 0.35;
            head.rotation.z = moodTilt + Math.sin(elapsed * 1.1) * 0.03;
            head.rotation.x = -0.022 + Math.sin(elapsed * 1.5) * 0.018;
            head.rotation.y = Math.sin(elapsed * 0.6) * 0.04;
          } else {
            const idleTilt = moodRef.current === "sarcastic" ? -0.068 : -0.048;
            neck.rotation.z = -0.025;
            head.rotation.z = idleTilt + Math.sin(elapsed * 0.7) * 0.028;
            head.rotation.x = 0.028 + Math.sin(elapsed * 1.15) * 0.018;
            head.rotation.y = Math.sin(elapsed * 0.45) * 0.065;
          }
        }

        // Relaxed natural arms-down pose so off-shoulder sweater hugs shoulders cleanly
        if (leftShoulder) leftShoulder.rotation.z = -0.06;
        if (rightShoulder) rightShoulder.rotation.z = 0.06;
        if (leftUpperArm) {
          leftUpperArm.rotation.z = 1.24 + Math.sin(elapsed * freq) * 0.018;
          leftUpperArm.rotation.x = 0.05;
        }
        if (rightUpperArm) {
          rightUpperArm.rotation.z = -1.24 - Math.sin(elapsed * freq) * 0.018;
          rightUpperArm.rotation.x = 0.05;
        }
        if (leftLowerArm) leftLowerArm.rotation.y = -0.22;
        if (rightLowerArm) rightLowerArm.rotation.y = 0.22;

        // Expressive eye lid openness & knowing teasing smirk by mood
        blinkTimer += dt;
        let blinkWave = 0;
        if (blinkTimer > nextBlink) {
          const phase = blinkTimer - nextBlink;
          if (phase < 0.16) {
            blinkWave = Math.sin((phase / 0.16) * Math.PI);
          } else {
            blinkTimer = 0;
            nextBlink = isAttentive ? 2.8 + Math.random() * 2.5 : 2.1 + Math.random() * 2.2;
          }
        }
        const restingLid = isAttentive
          ? 0.0
          : moodRef.current === "sarcastic"
            ? 0.29
            : 0.22;
        const blinkVal = Math.min(1, restingLid + blinkWave * (1 - restingLid));

        const em = vrm.expressionManager;
        if (em) {
          const m = moodRef.current;
          em.setValue("blink", blinkVal);
          em.setValue(
            "happy",
            m === "playful" ? 0.58 : m === "sarcastic" ? 0.22 : 0.0
          );
          em.setValue("angry", m === "focused" ? 0.34 : 0.0);
          em.setValue(
            "relaxed",
            m === "sarcastic" ? 0.44 : isAttentive ? 0.06 : 0.20
          );
          em.setValue("surprised", m === "surprised" ? 0.65 : 0.0);

          if (speakingRef.current) {
            const lvl = Math.min(1, energyRef.current * 2.2);
            const waveA = Math.max(0, Math.sin(elapsed * 16) * 0.5 + 0.5) * lvl;
            const waveO = Math.max(0, Math.cos(elapsed * 11) * 0.4 + 0.3) * lvl;
            em.setValue("aa", waveA * 0.85);
            em.setValue("oh", waveO * 0.52);
            em.setValue("ih", (1 - waveA) * lvl * 0.35);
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
      window.removeEventListener("pointermove", onPointerTrack);
      renderer.dispose();
      if (renderer.domElement.parentElement === container) {
        container.removeChild(renderer.domElement);
      }
    };
  }, [modelUrl]);

  return (
    <div className="avatar-canvas-wrap" onClick={onPoke}>
      <div className="avatar-canvas-host" ref={mountRef} />
      {status && <div className="loading-banner">{status}</div>}
    </div>
  );
};
