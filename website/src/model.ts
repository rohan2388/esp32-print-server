import * as T from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
export function mount(root: HTMLElement) {
  const renderer = new T.WebGLRenderer({ alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new T.Scene(),
    camera = new T.OrthographicCamera(-5, 5, 5, -5, 0.1, 100);
  camera.position.z = 20;
  const body = new T.Group(),
    signal = new T.Group();
  scene.add(body, signal);
  // Fine molded texture and a soft directional highlight on the enclosure.
  const pixels = new Uint8Array(512 * 512);
  for (let i = 0; i < pixels.length; i++) pixels[i] = Math.random() * 255;
  const grain = new T.DataTexture(pixels, 512, 512, T.RedFormat);
  grain.wrapS = grain.wrapT = T.RepeatWrapping;
  grain.repeat.set(2, 3);
  grain.needsUpdate = true;
  function box(
    w: number,
    h: number,
    d: number,
    r: number,
    color: number,
    x: number,
    y: number,
    z: number,
  ) {
    const mesh = new T.Mesh(
      new RoundedBoxGeometry(w, h, d, 6, r),
      new T.MeshStandardMaterial({ color, roughness: 0.53 }),
    );
    if (w > 4) {
      mesh.material.bumpMap = grain;
      mesh.material.bumpScale = 0.006;
      mesh.material.roughness = 0.43;
    }
    mesh.position.set(x, y, z);
    body.add(mesh);
    return mesh;
  }
  box(4.66, 1.39, 6.87, 0.29, 0x242528, 0, -0.22, 0);
  box(4.61, 0.15, 6.81, 0.07, 0x080808, 0, 0.457, 0);
  box(4.66, 0.44, 6.87, 0.215, 0x292a2d, 0, 0.71, 0);
  for (const x of [-0.62, 0.62]) {
    box(1.095, 0.5, 0.52, 0.247, 0x77777a, x, -0.115, 3.44).scale.z = 0.04;
    const socket = box(1, 0.425, 0.44, 0.21, 0x080809, x, -0.115, 3.456);
    socket.scale.z = 0.045;
    box(0.72, 0.08, 0.09, 0.04, 0x575759, x, -0.115, 3.47);
    for (let i = -5; i <= 5; i++)
      box(0.022, 0.015, 0.01, 0.004, 0xd5ba8b, x + i * 0.052, -0.095, 3.516);
  }
  for (let i = 0; i < 13; i++) {
    const slot = box(
      0.145,
      0.61,
      0.12,
      0.06,
      0x0b0b0d,
      2.332,
      -0.225,
      -2.55 + i * 0.247,
    );
    slot.scale.x = 0.075;
  }
  function decal(
    text: string,
    w: number,
    h: number,
    x: number,
    y: number,
    z: number,
    top: boolean,
  ) {
    const c = document.createElement("canvas");
    c.width = 1024;
    c.height = 256;
    const ctx = c.getContext("2d")!;
    ctx.fillStyle = top ? "#ceced0" : "#c2c2c2";
    ctx.font = "bold 200px Arial";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(text, 512, 134, 980);
    const map = new T.CanvasTexture(c);
    map.colorSpace = T.SRGBColorSpace;
    map.anisotropy = 8;
    const plane = new T.Mesh(
      new T.PlaneGeometry(w, h),
      new T.MeshBasicMaterial({ map, transparent: true }),
    );
    plane.position.set(x, y, z);
    if (top) plane.rotation.x = -Math.PI / 2;
    body.add(plane);
  }
  decal("Printlink", 2.6, 0.72, 0, 0.933, 0, true);
  decal("POWER", 0.68, 0.17, -0.62, -0.55, 3.44, false);
  decal("PRINTER", 0.75, 0.17, 0.62, -0.55, 3.44, false);
  const led = box(0.54, 0.06, 0.13, 0.03, 0x00ee72, 0, 0.93, 2.7);
  led.material.emissive.setHex(0x55ff8a);
  const glow = new T.PointLight(0x09ff70, 0.035, 0.67);
  glow.position.set(0, 1.04, 2.7);
  body.add(glow);
  const black = new T.MeshStandardMaterial({
    color: 0x242321,
    roughness: 0.32,
  });
  function dot(x: number, y: number) {
    const mesh = new T.Mesh(new T.SphereGeometry(0.147, 32, 24), black);
    mesh.position.set(x, y, 0);
    signal.add(mesh);
  }
  dot(0, 0);
  for (const radius of [0.63, 1.19]) {
    const arc = new T.Mesh(
      new T.TorusGeometry(radius, 0.147, 24, 80, 1.65),
      black,
    );
    arc.rotation.z = Math.PI / 2 - 0.825;
    signal.add(arc);
    for (const side of [-1, 1])
      dot(side * radius * Math.sin(0.825), radius * Math.cos(0.825));
  }
  signal.position.set(-2.32, 2.21, 1);
  signal.rotation.z = 0.28;
  scene.add(new T.HemisphereLight(0xffffff, 0xffe2ba, 1.56));
  function light(x: number, y: number, z: number, p: number) {
    const l = new T.DirectionalLight(0xffffff, p);
    l.position.set(x, y, z);
    scene.add(l);
  }
  light(-4, 8, 3, 1.42);
  light(-5, 4, -6, 3.4);
  light(4, 3, -4, 1.55);
  light(5, 0, 3, 0.45);
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  const theme = root.closest("main")?.dataset.design;
  const poses: Record<string, number[]> = {
    orbit: [0.79, -0.65, 0.24, 2.3],
    paper: [1.22, 0.24, -0.44, -1.6],
    pulse: [0.52, -0.75, 0.18, 1.25],
    desktop: [0.76, 0.6, 0.02, -1.2],
    studio: [0.84, -0.69, -0.22, 2.6],
  };
  const pose = theme && poses[theme];
  if (pose) signal.visible = false;
  if (theme === "pulse" || theme === "orbit") {
    const rim = new T.DirectionalLight(
      theme === "pulse" ? 0x997fff : 0x85bdff,
      7,
    );
    rim.position.set(2, 1, -4);
    scene.add(rim);
  }
  function draw() {
    const t = motion.matches ? 0 : Math.min(1, scrollY / innerHeight);
    body.rotation.set(0.72 + t * 0.55, -0.71 + t * 1.6, -0.14 + t * 0.2, "ZXY");
    body.position.set(0.18, -0.42 + t * 0.8, 0);
    if (pose) {
      const [x, y, z, spin] = pose;
      body.rotation.set(x + t * 0.35, y + t * spin, z - t * 0.42, "ZXY");
      body.position.set(0, 0, 0);
    }
    signal.rotation.y = t * 2.4;
    signal.position.y = 2.21 + t * 1.7;
    renderer.render(scene, camera);
  }
  const resize = new ResizeObserver(() => {
    renderer.setSize(root.clientWidth, root.clientWidth);
    draw();
  });
  resize.observe(root);
  root.append(renderer.domElement);
  renderer.setSize(root.clientWidth, root.clientWidth);
  draw();
  root.classList.add("ready");
  window.addEventListener("scroll", draw, { passive: true });
  return () => {
    window.removeEventListener("scroll", draw);
    resize.disconnect();
    scene.traverse((obj) => {
      if (obj instanceof T.Mesh) {
        obj.geometry.dispose();
        obj.material.map?.dispose();
        obj.material.dispose();
      }
    });
    grain.dispose();
    renderer.dispose();
    renderer.domElement.remove();
  };
}
