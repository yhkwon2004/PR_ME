import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { COLORS } from './materials.js';
import { onResize } from './schedule.js';

// 필름 패스: 색수차 · 전환 줌블러 · 비네팅 · 그레인 · 노출(페이드) · 읽기 모드(글을 읽는 장면에서 3D를 흐리게 · 밝게 — 글이 앞에 선다)
const FilmShader = {
  uniforms: {
    tDiffuse: { value: null },
    uTime: { value: 0 },
    uTransition: { value: 0 },
    uGrain: { value: 0.045 },
    uAberration: { value: 1.0 },
    uExposure: { value: 0 },
    uRes: { value: new THREE.Vector2(1, 1) },
    uTint: { value: new THREE.Color(0x5ef2ff) },
    uTintAmt: { value: 0 },
    uPulse: { value: 0 },
    uRead: { value: 0 },
  },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }
  `,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    uniform float uTime, uTransition, uGrain, uAberration, uExposure, uTintAmt, uPulse, uRead;
    uniform vec2 uRes;
    uniform vec3 uTint;
    varying vec2 vUv;
    float rand(vec2 co){ return fract(sin(dot(co, vec2(12.9898,78.233))) * 43758.5453); }
    void main(){
      vec2 uv = vUv;
      vec2 c = uv - 0.5;
      float d = length(c);
      vec2 dir = c * (0.0035 + 0.02 * uTransition) * uAberration;
      vec3 col;
      col.r = texture2D(tDiffuse, uv - dir).r;
      col.g = texture2D(tDiffuse, uv).g;
      col.b = texture2D(tDiffuse, uv + dir).b;
      if (uTransition > 0.01) {
        vec3 acc = vec3(0.0);
        for (int i = 1; i <= 6; i++) {
          float s = 1.0 - float(i) * 0.011 * uTransition;
          acc += texture2D(tDiffuse, c * s + 0.5).rgb;
        }
        col = mix(col, acc / 6.0, clamp(uTransition * 0.85, 0.0, 1.0));
      }
      // 읽기 모드: 렌즈 초점을 빼듯 3D를 흐린다 — 해바라기 나선으로 16점을 모으고, 점마다 각도를 흔들어 고리 무늬 대신 고운 결로
      if (uRead > 0.01) {
        float r = uRead * 0.016 * uRes.y;
        float rot = rand(uv * uRes) * 6.2831;
        vec3 acc = col;
        for (int i = 0; i < 16; i++) {
          float fi = float(i) + 0.5;
          float a = fi * 2.39996 + rot;
          acc += texture2D(tDiffuse, uv + vec2(cos(a), sin(a)) * sqrt(fi / 16.0) * r / uRes).rgb;
        }
        col = mix(col, acc / 17.0, smoothstep(0.0, 1.0, uRead));
      }
      // 카드 색 그레이드: 화면 전체를 그 색으로 살짝 물들이고, 카드가 바뀔 때 가장자리에 빛이 번진다
      float lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
      col = mix(col, col * (0.72 + 0.56 * uTint), uTintAmt * 0.2);
      col += uTint * uTintAmt * 0.012 * (1.0 - lum);
      col += uTint * uPulse * 0.12 * smoothstep(0.22, 0.85, d);
      float vig = smoothstep(0.92, 0.28, d);
      col *= mix(0.55 + 0.3 * uRead, 1.0, vig);
      // 읽기 모드 밝힘: 전체를 올리고 가장 어두운 곳은 검정 대신 남색으로 띄운다(밝은 곳은 덜 올려 하얗게 날리지 않게)
      col = col * (1.0 + 0.5 * uRead * (1.0 - 0.5 * lum)) + vec3(0.03, 0.045, 0.07) * uRead;
      float g = rand(uv * uRes * 0.5 + fract(uTime * 13.7)) - 0.5;
      col += g * uGrain;
      col *= uExposure;
      gl_FragColor = vec4(col, 1.0);
    }
  `,
};

export function createStage(canvas, { reducedMotion = false } = {}) {
  const isMobile = matchMedia('(max-width: 820px), (pointer: coarse)').matches;
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', alpha: false });
  } catch (e) {
    return null;
  }
  // 휴대폰은 화소 밀도가 높아(3x) 그대로 그리면 프레임이 떨어진다 — 1.25배로 그려 부드럽게
  const maxDpr = isMobile ? 1.25 : 1.75;
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, maxDpr));
  renderer.setSize(window.innerWidth, window.innerHeight, false);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(COLORS.horizon);
  scene.fog = new THREE.FogExp2(COLORS.horizon, 0.019);

  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.32;

  const camera = new THREE.PerspectiveCamera(38, window.innerWidth / window.innerHeight, 0.1, 400);
  camera.position.set(0, 1.4, 44);

  // 조명
  scene.add(new THREE.HemisphereLight(0x9cc4ff, 0x0b0d12, 0.55));
  const key = new THREE.DirectionalLight(0xdfe9ff, 1.5);
  key.position.set(-20, 40, 30);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0x5ef2ff, 0.6);
  rim.position.set(30, 10, -40);
  scene.add(rim);

  const sky = createSky();
  const ground = createGround();
  scene.add(sky);
  scene.add(ground);
  const dust = createDust(isMobile ? 900 : 1800);
  scene.add(dust.points);

  // 후처리
  const size = new THREE.Vector2(window.innerWidth, window.innerHeight);
  const rt = new THREE.WebGLRenderTarget(size.x, size.y, { type: THREE.HalfFloatType, samples: isMobile ? 2 : 4 });
  const composer = new EffectComposer(renderer, rt);
  composer.setPixelRatio(renderer.getPixelRatio());
  composer.addPass(new RenderPass(scene, camera));
  const bloom = new UnrealBloomPass(new THREE.Vector2(size.x / 2, size.y / 2), 0.85, 0.55, 0.82);
  // 블룸 버퍼 크기 배율(성능 단계) — 블룸은 받은 크기의 절반부터 다섯 단계로 흐리므로, 받는 크기를 줄이면 그만큼 가볍다
  let bloomScale = isMobile ? 0.6 : 1;
  const bloomSetSize = bloom.setSize.bind(bloom);
  bloom.setSize = (w, h) => bloomSetSize(Math.max(64, Math.round(w * bloomScale)), Math.max(64, Math.round(h * bloomScale)));
  composer.addPass(bloom);
  composer.addPass(new OutputPass());
  const film = new ShaderPass(FilmShader);
  film.uniforms.uGrain.value = reducedMotion ? 0.02 : 0.045;
  composer.addPass(film);

  function resize() {
    const w = window.innerWidth;
    const h = window.innerHeight;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h, false);
    composer.setSize(w, h);
    film.uniforms.uRes.value.set(w, h);
  }
  resize();
  // 창을 끌어 크기를 바꾸는 동안에는 버퍼(다중 샘플 · 블룸 단계)를 매번 새로 만들지 않는다 — 멈추고 150ms 뒤에 한 번.
  // 그동안 캔버스는 CSS로 화면에 맞춰 늘어난다(100% × 100%)
  let resizeT = 0;
  onResize(() => {
    clearTimeout(resizeT);
    resizeT = setTimeout(resize, 150);
  });

  // 성능 단계(perf.js)에 맞춘 화질: 화소 밀도 · 안티에일리어싱 · 블룸 · 먼지
  const dustCount = dust.points.geometry.getAttribute('position').count;
  function setQuality(q) {
    const dpr = Math.min(window.devicePixelRatio || 1, q.dpr);
    renderer.setPixelRatio(dpr);
    composer.setPixelRatio(dpr);
    // 다중 샘플 수가 바뀌면 버퍼를 새로 만든다(다음 그리기에서)
    [composer.renderTarget1, composer.renderTarget2].forEach((t) => {
      if (t.samples === q.samples) return;
      t.samples = q.samples;
      t.dispose();
    });
    bloom.enabled = q.bloom > 0;
    if (q.bloom > 0) bloomScale = q.bloom;
    dust.points.visible = q.dust > 0;
    dust.points.geometry.setDrawRange(0, Math.floor(dustCount * q.dust));
    resize();
  }

  // 분위기: 카드 색(amt 0~1)으로 지평선 빛 · 바닥 격자 · 안개 · 역광을 물들인다
  const base = {
    horizon: new THREE.Color(COLORS.horizon),
    glow: sky.material.uniforms.uGlow.value.clone(),
    major: ground.material.uniforms.uMajor.value.clone(),
    rim: rim.color.clone(),
  };
  const tmp = new THREE.Color();
  function setMood(tint, amt) {
    const su = sky.material.uniforms;
    const gu = ground.material.uniforms;
    tmp.copy(base.horizon).lerp(tint, 0.035 * amt);
    su.uHorizon.value.copy(tmp);
    gu.uFog.value.copy(tmp);
    scene.fog.color.copy(tmp);
    scene.background.copy(tmp);
    su.uGlow.value.copy(base.glow).lerp(tmp.copy(tint).multiplyScalar(0.24), 0.6 * amt);
    gu.uMajor.value.copy(base.major).lerp(tint, 0.55 * amt);
    rim.color.copy(base.rim).lerp(tint, 0.9 * amt);
  }

  return { renderer, scene, camera, composer, film, bloom, dust, resize, setQuality, setMood, isMobile };
}

function createSky() {
  const geo = new THREE.SphereGeometry(300, 32, 16);
  const mat = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    fog: false,
    uniforms: {
      uTop: { value: new THREE.Color(0x010204) },
      uHorizon: { value: new THREE.Color(COLORS.horizon) },
      uGlow: { value: new THREE.Color(0x16304a) },
    },
    vertexShader: /* glsl */ `
      varying vec3 vDir;
      void main(){ vDir = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }
    `,
    fragmentShader: /* glsl */ `
      uniform vec3 uTop, uHorizon, uGlow;
      varying vec3 vDir;
      float hash(vec3 p){ return fract(sin(dot(p, vec3(127.1,311.7,74.7))) * 43758.5453); }
      void main(){
        float h = vDir.y;
        vec3 col = mix(uHorizon, uTop, smoothstep(0.0, 0.55, h));
        col += uGlow * exp(-abs(h) * 9.0) * 0.6;
        // 희미한 별
        vec3 p = floor(vDir * 420.0);
        float s = step(0.9975, hash(p)) * smoothstep(0.12, 0.5, h);
        col += vec3(s) * 0.55;
        gl_FragColor = vec4(col, 1.0);
      }
    `,
  });
  const sky = new THREE.Mesh(geo, mat);
  sky.renderOrder = -10;
  return sky;
}

function createGround() {
  const geo = new THREE.PlaneGeometry(500, 500, 1, 1);
  geo.rotateX(-Math.PI / 2);
  const mat = new THREE.ShaderMaterial({
    fog: false,
    uniforms: {
      uBase: { value: new THREE.Color(0x070b11) },
      uFog: { value: new THREE.Color(COLORS.horizon) },
      uLine: { value: new THREE.Color(0x3a7f9a) },
      uMajor: { value: new THREE.Color(COLORS.cyan) },
    },
    vertexShader: /* glsl */ `
      varying vec3 vWorld;
      void main(){ vec4 w = modelMatrix * vec4(position,1.0); vWorld = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }
    `,
    fragmentShader: /* glsl */ `
      uniform vec3 uBase, uFog, uLine, uMajor;
      varying vec3 vWorld;
      float grid(vec2 p, float size){
        vec2 q = p / size;
        vec2 g = abs(fract(q - 0.5) - 0.5) / fwidth(q);
        return 1.0 - min(min(g.x, g.y), 1.0);
      }
      void main(){
        vec2 p = vWorld.xz;
        float minor = grid(p, 1.0);
        float major = grid(p, 8.0);
        float dist = length(vWorld - cameraPosition);
        float fade = exp(-dist * 0.024);
        float near = exp(-dist * 0.06);
        vec3 col = uBase;
        col += uLine * minor * 0.10 * (0.3 + near);
        col += uMajor * major * 0.16;
        col = mix(uFog, col, fade);
        gl_FragColor = vec4(col, 1.0);
      }
    `,
  });
  const ground = new THREE.Mesh(geo, mat);
  ground.renderOrder = -5;
  return ground;
}

function createDust(count) {
  const geo = new THREE.BufferGeometry();
  const pos = new Float32Array(count * 3);
  const seed = new Float32Array(count);
  for (let i = 0; i < count; i++) {
    pos[i * 3] = (Math.random() - 0.5) * 140;
    pos[i * 3 + 1] = Math.random() * 26;
    pos[i * 3 + 2] = (Math.random() - 0.5) * 140;
    seed[i] = Math.random();
  }
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('aSeed', new THREE.BufferAttribute(seed, 1));
  const mat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: { uTime: { value: 0 }, uPx: { value: Math.min(window.devicePixelRatio, 2) } },
    vertexShader: /* glsl */ `
      attribute float aSeed;
      uniform float uTime, uPx;
      varying float vA;
      void main(){
        vec3 p = position;
        p.y += sin(uTime * 0.2 + aSeed * 40.0) * 0.6;
        p.x += sin(uTime * 0.13 + aSeed * 20.0) * 0.8;
        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        gl_Position = projectionMatrix * mv;
        gl_PointSize = (1.2 + aSeed * 2.2) * uPx * (22.0 / -mv.z);
        vA = (0.25 + 0.75 * aSeed) * smoothstep(90.0, 8.0, -mv.z) * (0.5 + 0.5 * sin(uTime * (0.6 + aSeed) + aSeed * 60.0));
      }
    `,
    fragmentShader: /* glsl */ `
      varying float vA;
      void main(){
        float d = length(gl_PointCoord - 0.5);
        float a = smoothstep(0.5, 0.0, d) * vA;
        gl_FragColor = vec4(vec3(0.62, 0.9, 1.0) * a * 0.9, a);
      }
    `,
  });
  const points = new THREE.Points(geo, mat);
  points.frustumCulled = false;
  return { points, update: (t) => (mat.uniforms.uTime.value = t) };
}

// 무대 조명 같은 가짜 볼류메트릭 광원 원뿔
export function lightCone({ top = 0.15, bottom = 3, height = 12, color = 0xbfe9ff, opacity = 0.16 } = {}) {
  const geo = new THREE.CylinderGeometry(top, bottom, height, 48, 1, true);
  geo.translate(0, -height / 2, 0);
  const mat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    uniforms: { uColor: { value: new THREE.Color(color) }, uOpacity: { value: opacity }, uH: { value: height } },
    vertexShader: /* glsl */ `
      varying float vY; varying vec3 vN; varying vec3 vView;
      void main(){
        vY = position.y;
        vec4 mv = modelViewMatrix * vec4(position,1.0);
        vView = normalize(-mv.xyz);
        vN = normalize(normalMatrix * normal);
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform vec3 uColor; uniform float uOpacity, uH;
      varying float vY; varying vec3 vN; varying vec3 vView;
      void main(){
        float along = clamp(-vY / uH, 0.0, 1.0);
        float edge = pow(abs(dot(vN, vView)), 1.6);
        float a = uOpacity * edge * (1.0 - along * 0.85) * smoothstep(0.0, 0.08, along);
        gl_FragColor = vec4(uColor * a, a);
      }
    `,
  });
  const cone = new THREE.Mesh(geo, mat);
  cone.renderOrder = 5;
  return cone;
}
