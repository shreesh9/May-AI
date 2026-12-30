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
    camera.position.set(0, 1.29, 1.22);
    camera.lookAt(0, 1.21, 0);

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
    let lastPointerTime = 0;
    let rafId = 0;
    let hipsBaseY: number | null = null;

    const onPointerTrack = () => {
      lastPointerTime = clock.elapsedTime;
    };
    window.addEventListener("pointermove", onPointerTrack);

    const animate = () => {
      rafId = requestAnimationFrame(animate);
      const dt = Math.min(clock.getDelta(), 0.05);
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

        // Slow Wuthering-Waves-style idle vertical bounce + organic breathing that drives Bust & Hair SpringBones
        if (hips) {
          if (hipsBaseY === null) hipsBaseY = hips.position.y;
          const bounceAmp = isAttentive ? 0.0055 : 0.0085;
          const bounceFreq = isAttentive ? 1.55 : 1.02;
          hips.position.y =
            hipsBaseY +
            Math.sin(elapsed * bounceFreq) * bounceAmp +
            Math.sin(elapsed * (bounceFreq * 2.0)) * (bounceAmp * 0.25);
          hips.rotation.z = Math.sin(elapsed * 0.45) * (isAttentive ? 0.008 : 0.018);
        }
        if (spine) {
          spine.rotation.x = Math.sin(elapsed * 1.02 - 0.5) * 0.018 + (isAttentive ? -0.015 : 0.01);
          spine.rotation.z = Math.sin(elapsed * 0.45) * (isAttentive ? -0.008 : -0.016);
        }
        if (chest) {
          chest.rotation.x = Math.sin(elapsed * 1.02 - 0.8) * 0.022 + (isAttentive ? -0.02 : 0.008);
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
            const moodTilt = moodRef.current === "playful" ? 0.07 : 0;
            neck.rotation.z = moodTilt * 0.35;
            head.rotation.z = moodTilt + Math.sin(elapsed * 0.9) * 0.025;
            head.rotation.x = -0.025 + Math.sin(elapsed * 1.4) * 0.015;
            head.rotation.y = Math.sin(elapsed * 0.55) * 0.035;
          } else {
            // Bored slight lazy tilt & slow sigh sway
            neck.rotation.z = -0.022;
            head.rotation.z = -0.048 + Math.sin(elapsed * 0.65) * 0.022;
            head.rotation.x = 0.035 + Math.sin(elapsed * 1.02) * 0.015;
            head.rotation.y = Math.sin(elapsed * 0.40) * 0.055;
          }
        }

        // Relaxed natural arms-down pose so off-shoulder sweater hugs shoulders cleanly
        if (leftShoulder) leftShoulder.rotation.z = -0.06;
        if (rightShoulder) rightShoulder.rotation.z = 0.06;
        if (leftUpperArm) {
          leftUpperArm.rotation.z = 1.24 + Math.sin(elapsed * 1.02) * 0.014;
          leftUpperArm.rotation.x = 0.05;
        }
        if (rightUpperArm) {
          rightUpperArm.rotation.z = -1.24 - Math.sin(elapsed * 1.02) * 0.014;
          rightUpperArm.rotation.x = 0.05;
        }
        if (leftLowerArm) leftLowerArm.rotation.y = -0.22;
        if (rightLowerArm) rightLowerArm.rotation.y = 0.22;

        // Half-lidded bored eyes when idle -> wide alert eyes when speaking/attentive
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
        const boredHalfLid = isAttentive ? 0.0 : moodRef.current === "sarcastic" ? 0.34 : 0.27;
        const blinkVal = Math.min(1, boredHalfLid + blinkWave * (1 - boredHalfLid));

        const em = vrm.expressionManager;
        if (em) {
          em.setValue("blink", blinkVal);
          em.setValue("happy", moodRef.current === "playful" ? 0.55 : 0.0);
          em.setValue("angry", moodRef.current === "focused" ? 0.32 : 0.0);
          em.setValue("relaxed", isAttentive ? 0.06 : moodRef.current === "sarcastic" ? 0.48 : 0.18);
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
      window.removeEventListener("pointermove", onPointerTrack);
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
