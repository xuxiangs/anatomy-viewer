AV.module('scene', function (Scene) {
  // ---------- 场景 ----------
  'use strict';
  var $ = AV.$;
  Scene.keepPrograms = keepPrograms; Scene.placeLights = placeLights; Scene.scatterOf = scatterOf;
  var stage = $('stage'); Scene.stage = stage;
  Scene.renderer = undefined;
  var HIDPI = (window.devicePixelRatio || 1) >= 1.5; Scene.HIDPI = HIDPI;
  try { Scene.renderer = new THREE.WebGLRenderer({ antialias: !HIDPI, alpha: true, powerPreference: 'high-performance' }); } catch (e) { AV.fail(); return; }
  // 显卡信息：看浏览器实际用的是哪块显卡，是不是退回了软件渲染
  var GPU = { name: '', soft: false }; Scene.GPU = GPU;
  try {
    var gl0 = Scene.renderer.getContext(), dbg = gl0.getExtension('WEBGL_debug_renderer_info');
    GPU.name = String(dbg ? gl0.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl0.getParameter(gl0.RENDERER));
    GPU.soft = /swiftshader|llvmpipe|softpipe|software|basic render|microsoft basic/i.test(GPU.name);
  } catch (e) {}
  // 手机上像素密度封顶 1.5，片元着色的开销约少一半
  var DPR = Math.min(window.devicePixelRatio || 1, Math.min(window.innerWidth, window.innerHeight) < 700 ? 1.5 : 2); Scene.DPR = DPR;
  Scene.renderer.setPixelRatio(DPR);
  Scene.renderer.outputEncoding = THREE.sRGBEncoding;
  // 胶片式色调映射：高光柔和地收住，暗部保留层次
  Scene.renderer.toneMapping = THREE.ACESFilmicToneMapping; Scene.renderer.toneMappingExposure = 0.8;
  Scene.renderer.shadowMap.enabled = true; Scene.renderer.shadowMap.type = THREE.PCFSoftShadowMap; Scene.renderer.shadowMap.autoUpdate = false;
  stage.insertBefore(Scene.renderer.domElement, stage.firstChild);
  var scene = new THREE.Scene(); Scene.scene = scene;
  var camera = new THREE.PerspectiveCamera(32, 1, 1.5, 9000); Scene.camera = camera;
  var TARGET = new THREE.Vector3(4, 14, -6), HEART = new THREE.Vector3(8, 0, -8); Scene.TARGET = TARGET; Scene.HEART = HEART;
  camera.position.set(40, 40, 470);
  scene.add(camera);
  // 光照：摄影棚式环境光（反射和柔和的漫射）+ 相对镜头固定在左上方的主光（投影）+ 右下的轮廓光
  var hemi = new THREE.HemisphereLight(0xffffff, 0x6f747c, 0.2); Scene.hemi = hemi; scene.add(hemi);
  var key = new THREE.DirectionalLight(0xfff7ee, 0.95); Scene.key = key; scene.add(key); scene.add(key.target);
  var rim = new THREE.DirectionalLight(0xeef3ff, 0.2); Scene.rim = rim; scene.add(rim); scene.add(rim.target);
  var KEY_DIR = new THREE.Vector3(-0.55, 0.75, 0.62).normalize(), RIM_DIR = new THREE.Vector3(0.8, -0.3, -0.35).normalize();
  key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -0.0006; key.shadow.normalBias = 0.9; key.shadow.radius = 2.5;
  function studioEnv() {
    var env = new THREE.Scene(), box = new THREE.BoxGeometry(), wall = new THREE.MeshStandardMaterial({ side: THREE.BackSide, color: 0xbfc3c8 }), stand = new THREE.MeshStandardMaterial({ color: 0x8a8d92 });
    var pl = new THREE.PointLight(0xffffff, 5.0, 28, 2); pl.position.set(0.4, 16.2, 0.3); env.add(pl);
    var room = new THREE.Mesh(box, wall); room.position.set(-0.76, 13.2, 0.72); room.scale.set(31.7, 28.3, 28.6); env.add(room);
    [[-10.9, 2.0, 1.8, 2.3, 7.9, 4.7], [6.2, 0.9, 7.8, 3.9, 6.3, 3.7], [-2.2, -0.4, -5.5, 3.9, 3.5, 3.0]].forEach(function (b) {
      var m = new THREE.Mesh(box, stand); m.position.set(b[0], b[1], b[2]); m.scale.set(b[3], b[4], b[5]); env.add(m);
    });
    function panel(I, p, sc) { var m = new THREE.MeshBasicMaterial(); m.color.setScalar(I); var o = new THREE.Mesh(box, m); o.position.set(p[0], p[1], p[2]); o.scale.set(sc[0], sc[1], sc[2]); env.add(o); }
    panel(50, [-16.1, 14.4, 8.2], [0.1, 2.4, 2.7]); panel(50, [-16.1, 18.0, -8.2], [0.1, 2.4, 2.8]); panel(17, [14.9, 12.2, -1.8], [0.15, 4.3, 6.3]);
    panel(43, [-0.5, 8.9, 14.5], [4.4, 5.4, 0.09]); panel(20, [3.2, 11.5, -12.5], [2.5, 2.0, 0.1]); panel(100, [0, 20, 0], [1, 0.1, 1]);
    var pm = new THREE.PMREMGenerator(Scene.renderer), tex = pm.fromScene(env, 0.04).texture; pm.dispose();
    return tex;
  }
  try { scene.environment = studioEnv(); } catch (e) { scene.environment = null; hemi.intensity = 0.5; }
  function keepPrograms() {
    var ps = Scene.renderer.info.programs;
    for (var i = 0; i < ps.length; i++) if (!ps[i].kept) { ps[i].kept = true; ps[i].usedTimes++; }
  }
  var renderRaw = Scene.renderer.render.bind(Scene.renderer);
  Scene.renderer.render = function (s, c) { renderRaw(s, c); keepPrograms(); };
  // 主光和轮廓光的方向跟着镜头转，阴影相机只框住画面里看得到的范围
  var KEY_J = new THREE.Vector3();
  function placeLights(jx, jy) {
    var t = controls.target, q = camera.quaternion, d = camera.position.distanceTo(t);
    var r = Math.min(1100, Math.max(40, d * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * Math.max(1, camera.aspect) * 1.25)), L = Math.max(900, r * 2.2), dep = Math.max(650, r * 1.6);
    KEY_J.copy(KEY_DIR); if (jx || jy) { KEY_J.x += jx; KEY_J.y += jy; KEY_J.normalize(); }
    key.position.copy(KEY_J).applyQuaternion(q).multiplyScalar(L).add(t); key.target.position.copy(t);
    rim.position.copy(RIM_DIR).applyQuaternion(q).multiplyScalar(L).add(t); rim.target.position.copy(t);
    var sc = key.shadow.camera; sc.left = -r; sc.right = r; sc.top = r; sc.bottom = -r; sc.near = Math.max(10, L - dep); sc.far = L + dep; sc.updateProjectionMatrix();
    key.target.updateMatrixWorld(); rim.target.updateMatrixWorld();
  }
  var controls = new THREE.OrbitControls(camera, Scene.renderer.domElement); Scene.controls = controls;
  var SCATTER = { 1: [0.45, [1.0, 0.36, 0.28]], 2: [0.6, [1.0, 0.86, 0.62]], 3: [0.45, [1.0, 0.38, 0.3]], 4: [0.42, [1.0, 0.42, 0.36]], 5: [0.42, [0.62, 0.52, 0.95]],
    6: [0.55, [1.0, 0.58, 0.52]], 7: [0.45, [0.95, 0.8, 0.72]], 8: [0.5, [0.85, 0.9, 0.95]], 9: [0.22, [1.0, 0.9, 0.74]], 10: [0.45, [1.0, 0.45, 0.38]],
    11: [0.5, [1.0, 0.78, 0.62]], 12: [0.5, [1.0, 0.92, 0.6]], 13: [0.45, [1.0, 0.38, 0.3]], 14: [0.6, [1.0, 0.92, 0.82]], 15: [0.0, [0, 0, 0]],
    16: [0.45, [1.0, 0.36, 0.28]], 17: [0.55, [1.0, 0.48, 0.36]], 18: [0.38, [0.92, 0.42, 0.36]] };
  function scatterOf(kind) { return SCATTER[kind] || [0.3, [1.0, 0.7, 0.6]]; }
  controls.target.copy(TARGET); controls.enableDamping = true; controls.dampingFactor = 0.12;
  controls.minDistance = 14; controls.maxDistance = 5200;
  var clipPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0); Scene.clipPlane = clipPlane;
  var root = new THREE.Group(); Scene.root = root; scene.add(root);

});
