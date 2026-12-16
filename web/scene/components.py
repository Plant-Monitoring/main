"""Custom Three.js objects for the NiceGUI scene."""

from __future__ import annotations

from nicegui.elements.scene.scene_object3d import Object3D
from typing_extensions import Self


class Mesh(Object3D, component="mesh.js"):
    """Arbitrary triangle mesh built from Python-side vertices and faces."""

    def __init__(self, vertices: list[list[float]], faces: list[list[int]], shininess: float = 20,
                 depth_write: bool = True) -> None:
        super().__init__(vertices, faces, shininess, depth_write)

    def set_geometry(self, vertices: list[list[float]], faces: list[list[int]]) -> Self:
        self.args[0], self.args[1] = vertices, faces
        self.run_method("set_geometry", vertices, faces)
        return self


class LightRig(Object3D, component="light_rig.js"):
    """Sun (shadow-casting directional light), sky hemisphere light and ceiling lamp."""

    def __init__(self, state: dict) -> None:
        super().__init__(state)

    def set_state(self, state: dict) -> Self:
        self.args[0] = state
        self.run_method("set_state", state)
        return self


SCENE_JS = """
<script>
window.plantSceneSetup = (id, ambient) => {
  const el = getElement(id);
  if (!el || !el.renderer || !el.scene) return false;
  el.renderer.shadowMap.enabled = true;
  el.renderer.shadowMap.type = 2;
  el.scene.traverse((o) => {
    if (o.isAmbientLight && !o.userData.rig) o.intensity = ambient;
    if (o.isDirectionalLight && !o.userData.rig) o.intensity = 0;
    if (o.isMesh && o.material) {
      const m = Array.isArray(o.material) ? o.material[0] : o.material;
      o.castShadow = m.opacity > 0.95;
      o.receiveShadow = m.opacity > 0.5;
      m.needsUpdate = true;
    }
  });
  return true;
};
</script>
"""
