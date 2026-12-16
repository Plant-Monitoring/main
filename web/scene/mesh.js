import { THREE } from "nicegui-scene";

function build(vertices, faces) {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(vertices.flat(), 3));
  geometry.setIndex(faces.flat());
  geometry.computeVertexNormals();
  return geometry;
}

export default class Mesh {
  create_mesh(vertices, faces, shininess, depth_write) {
    const material = new THREE.MeshPhongMaterial({
      transparent: true,
      shininess: shininess ?? 20,
      depthWrite: depth_write ?? true,
    });
    this.mesh = new THREE.Mesh(build(vertices, faces), material);
    return this.mesh;
  }

  set_geometry(vertices, faces) {
    const old = this.mesh.geometry;
    this.mesh.geometry = build(vertices, faces);
    old.dispose();
  }
}
