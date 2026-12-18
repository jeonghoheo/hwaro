// src/materials.js — TypeGPU가 구운 텍스처를 three.js WebGPU 노드 재질로 포장
import * as THREE from 'three/webgpu';

function mkTex(pack, { srgb = false, repeat = [1, 1], aniso = 8 } = {}) {
  const t = new THREE.DataTexture(pack.data, pack.size, pack.size, THREE.RGBAFormat, THREE.UnsignedByteType);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = aniso;
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.repeat.set(repeat[0], repeat[1]);
  t.needsUpdate = true;
  return t;
}

export function buildMaterials(packs) {
  const clayNormal = mkTex(packs.clayNormal);
  const feltNormal = mkTex(packs.feltNormal);
  const feltAlbedo = mkTex(packs.feltAlbedo);
  const glitterNormal = mkTex(packs.glitterNormal);
  const glitterColor = mkTex(packs.glitterColor, { srgb: true });
  const woodNormal = mkTex(packs.woodNormal);
  const woodColor = mkTex(packs.woodColor, { srgb: true });

  const variant = (tex, rx, ry) => {
    if (rx === 1 && ry === 1) return tex;
    const t = tex.clone();
    t.repeat.set(rx, ry);
    t.needsUpdate = true;
    return t;
  };

  const clay = (color, opts = {}) => {
    const [rx, ry] = opts.repeat || [2, 2];
    const m = new THREE.MeshPhysicalNodeMaterial({
      color,
      roughness: opts.roughness ?? 0.62,
      metalness: opts.metalness ?? 0.0,
      normalMap: variant(clayNormal, rx, ry),
      clearcoat: opts.clearcoat ?? 0.10,
      clearcoatRoughness: opts.clearcoatRoughness ?? 0.55,
    });
    m.normalScale = new THREE.Vector2(opts.normalScale ?? 0.7, opts.normalScale ?? 0.7);
    if (opts.emissive) { m.emissive = new THREE.Color(opts.emissive); m.emissiveIntensity = opts.emissiveIntensity ?? 0.2; }
    return m;
  };

  const felt = (color, opts = {}) => {
    const [rx, ry] = opts.repeat || [3, 3];
    const col = new THREE.Color(color);
    const sheenMix = opts.sheenMix ?? 0.20;
    const sheen = col.clone().lerp(new THREE.Color('#ffffff'), sheenMix);
    const m = new THREE.MeshPhysicalNodeMaterial({
      color: col,
      roughness: 1.0,
      metalness: 0.0,
      map: variant(feltAlbedo, rx, ry),
      normalMap: variant(feltNormal, rx, ry),
      sheen: opts.sheen ?? 0.9,
      sheenColor: sheen,
      sheenRoughness: opts.sheenRoughness ?? 0.72,
    });
    m.normalScale = new THREE.Vector2(opts.normalScale ?? 1.05, opts.normalScale ?? 1.05);
    return m;
  };

  const glitter = (opts = {}) => {
    const [rx, ry] = opts.repeat || [3, 3];
    const m = new THREE.MeshStandardNodeMaterial({
      color: 0xffffff,
      map: variant(glitterColor, rx, ry),
      normalMap: variant(glitterNormal, rx, ry),
      metalness: opts.metalness ?? 0.72,
      roughness: opts.roughness ?? 0.26,
      emissive: new THREE.Color('#ffcf87'),
      emissiveIntensity: opts.emissiveIntensity ?? 0.12,
      emissiveMap: variant(glitterColor, rx, ry),
    });
    m.normalScale = new THREE.Vector2(1.0, 1.0);
    return m;
  };

  const wood = (opts = {}) => {
    const [rx, ry] = opts.repeat || [1, 1];
    const m = new THREE.MeshStandardNodeMaterial({
      color: opts.color ?? 0xffffff,
      map: variant(woodColor, rx, ry),
      normalMap: variant(woodNormal, rx, ry),
      roughness: opts.roughness ?? 0.52,
      metalness: 0.0,
    });
    m.normalScale = new THREE.Vector2(opts.normalScale ?? 0.5, opts.normalScale ?? 0.5);
    return m;
  };

  const glow = (r, g, b) => new THREE.MeshBasicNodeMaterial({ color: new THREE.Color().setRGB(r, g, b) });

  return { clay, felt, glitter, wood, glow, raw: { clayNormal, feltNormal, feltAlbedo, glitterNormal, glitterColor, woodNormal, woodColor } };
}
