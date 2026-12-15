import { THREE } from "nicegui-scene";

export default class LightRig {
  create_mesh(state) {
    this.group = new THREE.Group();

    this.sun = new THREE.DirectionalLight(0xffffff, 0);
    this.sun.userData.rig = true;
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    const cam = this.sun.shadow.camera;
    cam.left = -5;
    cam.right = 5;
    cam.top = 5;
    cam.bottom = -5;
    cam.near = 0.5;
    cam.far = 40;
    this.sun.shadow.bias = -0.0004;
    this.sun.shadow.normalBias = 0.02;
    this.target = new THREE.Object3D();
    this.sun.target = this.target;

    this.hemi = new THREE.HemisphereLight(0xbfd6ff, 0x2e2a24, 0);
    this.hemi.userData.rig = true;
    this.hemi.position.set(0, 0, 1);

    this.lamp = new THREE.PointLight(0xffd9a0, 0, 9, 1.6);
    this.lamp.userData.rig = true;
    this.lamp.castShadow = true;
    this.lamp.shadow.mapSize.set(1024, 1024);

    this.group.add(this.sun, this.target, this.hemi, this.lamp);
    this.set_state(state);
    return this.group;
  }

  set_state(s) {
    const [tx, ty, tz] = s.target;
    const [dx, dy, dz] = s.sun_dir;
    this.target.position.set(tx, ty, tz);
    this.sun.position.set(tx + dx * 12, ty + dy * 12, tz + dz * 12);
    this.sun.intensity = s.sun_intensity;
    this.sun.color.set(s.sun_color);
    this.hemi.intensity = s.sky_intensity;
    this.hemi.color.set(s.sky_color);
    this.lamp.position.set(...s.lamp_pos);
    this.lamp.intensity = s.lamp_intensity;
  }
}
