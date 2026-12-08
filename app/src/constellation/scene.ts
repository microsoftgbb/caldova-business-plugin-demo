// The constellation: the Caldova Sales plugin at the core, its skills and the Work IQ and Web IQ sources on three
// orbits, drawn with three.js on a transparent canvas over the rail's night sky. The rail drives it with the agent's
// tool calls: a source the agent is reading flares, a finished call sends a comet into the core, Discover sends a
// shockwave through the plugin, and an answer draws everything it used into the core. It renders only while visible,
// slows when idle, and with reduced motion draws still frames on each change instead of animating.
import {
  AdditiveBlending, BufferAttribute, BufferGeometry, Color, DoubleSide, Group, LineBasicMaterial, LineLoop, MathUtils,
  Mesh, MeshBasicMaterial, PerspectiveCamera, Points, RingGeometry, Scene, ShaderMaterial, Vector3, WebGLRenderer,
} from 'three'
import { NODES, type Group as NodeGroup, type NodeId } from './nodes.ts'

export interface Projected {
  id: NodeId
  // CSS pixels from the canvas's top-left corner.
  x: number
  y: number
  // 0 nearest to the camera, 1 farthest, across the constellation.
  depth: number
}

export interface SceneOptions {
  reducedMotion: boolean
  // Each rendered frame: where the nodes are, and the canvas's size in CSS pixels.
  onFrame: (nodes: readonly Projected[], width: number, height: number) => void
}

export interface ConstellationScene {
  start(): void
  touch(node: NodeId, state: 'running' | 'completed' | 'failed'): void
  discover(): void
  finish(status: 'answered' | 'needs-consent' | 'failed'): void
  hover(node?: NodeId): void
  dispose(): void
}

const ORBIT_RADII = [0, 1.18, 2.02, 2.86]
const GROUP_COLORS: Readonly<Record<NodeGroup, string>> = {
  plugin: '#ffe9c2',
  skill: '#b9a1ff',
  work: '#7fa8ff',
  web: '#ffc46b',
}
const FAILED_COLOR = '#ff8a7a'
const CONSENT_COLOR = '#ffcf7a'
const NODE_SIZES: Readonly<Record<NodeGroup, number>> = { plugin: 58, skill: 34, work: 38, web: 32 }
const COMETS = 20
const TRAIL = 24
const DUST = 1100

const NODE_VERTEX = /* glsl */ `
  attribute float aSize;
  attribute float aIntensity;
  attribute vec3 aColor;
  uniform float uScale;
  uniform float uDist;
  varying vec3 vColor;
  varying float vIntensity;
  void main() {
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    gl_Position = projectionMatrix * mv;
    gl_PointSize = aSize * uScale * (1.0 + 0.9 * aIntensity) * (uDist / -mv.z);
    vColor = aColor;
    vIntensity = aIntensity;
  }
`

const NODE_FRAGMENT = /* glsl */ `
  varying vec3 vColor;
  varying float vIntensity;
  void main() {
    float d = length(gl_PointCoord - 0.5) * 2.0;
    if (d > 1.0) discard;
    float core = smoothstep(0.3, 0.0, d);
    float halo = pow(1.0 - d, 1.9);
    float ring = smoothstep(0.05, 0.0, abs(d - 0.62)) * vIntensity * 0.55;
    float alpha = core * (0.7 + 0.3 * vIntensity) + halo * (0.3 + 0.9 * vIntensity) + ring;
    gl_FragColor = vec4(mix(vColor, vec3(1.0), core * 0.65), min(alpha, 1.0));
  }
`

const DUST_VERTEX = /* glsl */ `
  attribute float aSize;
  attribute float aPhase;
  uniform float uTime;
  uniform float uScale;
  uniform float uBoost;
  varying float vAlpha;
  void main() {
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    gl_Position = projectionMatrix * mv;
    float twinkle = 0.55 + 0.45 * sin(uTime * (0.5 + aPhase * 1.6) + aPhase * 6.2831);
    vAlpha = twinkle * (0.32 + 0.5 * uBoost);
    gl_PointSize = aSize * uScale;
  }
`

const DUST_FRAGMENT = /* glsl */ `
  uniform vec3 uColor;
  varying float vAlpha;
  void main() {
    float d = length(gl_PointCoord - 0.5) * 2.0;
    if (d > 1.0) discard;
    gl_FragColor = vec4(uColor, pow(1.0 - d, 2.2) * vAlpha);
  }
`

const COMET_VERTEX = /* glsl */ `
  attribute float aSize;
  attribute float aAlpha;
  attribute vec3 aColor;
  uniform float uScale;
  uniform float uDist;
  varying float vAlpha;
  varying vec3 vColor;
  void main() {
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    gl_Position = projectionMatrix * mv;
    gl_PointSize = aSize * uScale * (uDist / -mv.z);
    vAlpha = aAlpha;
    vColor = aColor;
  }
`

const COMET_FRAGMENT = /* glsl */ `
  varying float vAlpha;
  varying vec3 vColor;
  void main() {
    float d = length(gl_PointCoord - 0.5) * 2.0;
    if (d > 1.0) discard;
    gl_FragColor = vec4(mix(vColor, vec3(1.0), 0.3), pow(1.0 - d, 1.8) * vAlpha);
  }
`

interface Comet {
  active: boolean
  from: Vector3
  control: Vector3
  color: Color
  start: number
  duration: number
  onArrive?: () => void
}

interface Wave {
  mesh: Mesh<RingGeometry, MeshBasicMaterial>
  start: number
  duration: number
  reach: number
  strength: number
}

const easeInOut = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2)
const easeOut = (t: number) => 1 - Math.pow(1 - t, 3)

function bezier(out: Vector3, from: Vector3, control: Vector3, t: number): Vector3 {
  const u = 1 - t
  // The core sits at the origin, so the end point's term vanishes.
  return out.set(
    u * u * from.x + 2 * u * t * control.x,
    u * u * from.y + 2 * u * t * control.y,
    u * u * from.z + 2 * u * t * control.z,
  )
}

export function createScene(canvas: HTMLCanvasElement, options: SceneOptions): ConstellationScene {
  const renderer = new WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'low-power' })
  renderer.setClearColor(0x000000, 0)
  const scene = new Scene()
  const camera = new PerspectiveCamera(34, 1, 0.1, 100)
  const root = new Group()
  scene.add(root)

  // Orbits.
  ORBIT_RADII.slice(1).forEach((radius, index) => {
    const points = 192
    const positions = new Float32Array(points * 3)
    for (let i = 0; i < points; i += 1) {
      const angle = (i / points) * Math.PI * 2
      positions.set([Math.cos(angle) * radius, 0, Math.sin(angle) * radius], i * 3)
    }
    const geometry = new BufferGeometry()
    geometry.setAttribute('position', new BufferAttribute(positions, 3))
    root.add(new LineLoop(geometry, new LineBasicMaterial({
      color: '#a9bce0', transparent: true, opacity: [0.2, 0.15, 0.1][index], depthWrite: false,
    })))
  })

  // Nodes: the core and its satellites.
  const count = NODES.length
  const nodePositions = NODES.map((node) => {
    const radius = ORBIT_RADII[node.orbit]
    const angle = MathUtils.degToRad(node.angle)
    return new Vector3(Math.cos(angle) * radius, 0, Math.sin(angle) * radius)
  })
  const nodeColors = NODES.map((node) => new Color(GROUP_COLORS[node.group]))
  const nodeGeometry = new BufferGeometry()
  const positionArray = new Float32Array(count * 3)
  const colorArray = new Float32Array(count * 3)
  const sizeArray = new Float32Array(count)
  const intensityArray = new Float32Array(count)
  nodePositions.forEach((position, i) => {
    positionArray.set([position.x, position.y, position.z], i * 3)
    colorArray.set([nodeColors[i].r, nodeColors[i].g, nodeColors[i].b], i * 3)
    sizeArray[i] = NODE_SIZES[NODES[i].group]
  })
  nodeGeometry.setAttribute('position', new BufferAttribute(positionArray, 3))
  const colorAttribute = new BufferAttribute(colorArray, 3)
  const intensityAttribute = new BufferAttribute(intensityArray, 1)
  nodeGeometry.setAttribute('aColor', colorAttribute)
  nodeGeometry.setAttribute('aSize', new BufferAttribute(sizeArray, 1))
  nodeGeometry.setAttribute('aIntensity', intensityAttribute)
  const shared = { uScale: { value: 1 }, uDist: { value: 10 } }
  const nodeMaterial = new ShaderMaterial({
    uniforms: shared, vertexShader: NODE_VERTEX, fragmentShader: NODE_FRAGMENT,
    transparent: true, depthWrite: false, blending: AdditiveBlending,
  })
  const nodes = new Points(nodeGeometry, nodeMaterial)
  nodes.renderOrder = 3
  root.add(nodes)

  // Dust: a thin disc of motes in the plugin's plane and a sparse sky above and below it.
  const dustPositions = new Float32Array(DUST * 3)
  const dustSizes = new Float32Array(DUST)
  const dustPhases = new Float32Array(DUST)
  for (let i = 0; i < DUST; i += 1) {
    const sky = i % 4 === 0
    const radius = sky ? 4 + Math.random() * 7 : 0.4 + Math.pow(Math.random(), 0.7) * 3.6
    const angle = Math.random() * Math.PI * 2
    const height = sky ? (Math.random() - 0.5) * 9 : (Math.random() - 0.5) * 0.5 * (radius / 3.6)
    dustPositions.set([Math.cos(angle) * radius, height, Math.sin(angle) * radius], i * 3)
    dustSizes[i] = sky ? 1.2 + Math.random() * 1.6 : 1.4 + Math.random() * 2.4
    dustPhases[i] = Math.random()
  }
  const dustGeometry = new BufferGeometry()
  dustGeometry.setAttribute('position', new BufferAttribute(dustPositions, 3))
  dustGeometry.setAttribute('aSize', new BufferAttribute(dustSizes, 1))
  dustGeometry.setAttribute('aPhase', new BufferAttribute(dustPhases, 1))
  const dustMaterial = new ShaderMaterial({
    uniforms: { uTime: { value: 0 }, uScale: shared.uScale, uBoost: { value: 0 }, uColor: { value: new Color('#c9d6f2') } },
    vertexShader: DUST_VERTEX, fragmentShader: DUST_FRAGMENT,
    transparent: true, depthWrite: false, blending: AdditiveBlending,
  })
  const dust = new Points(dustGeometry, dustMaterial)
  dust.renderOrder = 1
  root.add(dust)

  // Comets: a fixed pool of trails, each a run of points that fades towards its tail.
  const cometPositions = new Float32Array(COMETS * TRAIL * 3)
  const cometAlphas = new Float32Array(COMETS * TRAIL)
  const cometSizes = new Float32Array(COMETS * TRAIL)
  const cometColors = new Float32Array(COMETS * TRAIL * 3)
  const cometGeometry = new BufferGeometry()
  const cometPositionAttribute = new BufferAttribute(cometPositions, 3)
  const cometAlphaAttribute = new BufferAttribute(cometAlphas, 1)
  const cometSizeAttribute = new BufferAttribute(cometSizes, 1)
  const cometColorAttribute = new BufferAttribute(cometColors, 3)
  cometGeometry.setAttribute('position', cometPositionAttribute)
  cometGeometry.setAttribute('aAlpha', cometAlphaAttribute)
  cometGeometry.setAttribute('aSize', cometSizeAttribute)
  cometGeometry.setAttribute('aColor', cometColorAttribute)
  const cometMaterial = new ShaderMaterial({
    uniforms: shared, vertexShader: COMET_VERTEX, fragmentShader: COMET_FRAGMENT,
    transparent: true, depthWrite: false, blending: AdditiveBlending,
  })
  const cometPoints = new Points(cometGeometry, cometMaterial)
  cometPoints.frustumCulled = false
  cometPoints.renderOrder = 2
  root.add(cometPoints)
  const comets: Comet[] = Array.from({ length: COMETS }, () => ({
    active: false, from: new Vector3(), control: new Vector3(), color: new Color(), start: 0, duration: 1,
  }))

  // Shockwaves through the plugin's plane.
  const waves: Wave[] = Array.from({ length: 4 }, () => {
    const mesh = new Mesh(new RingGeometry(0.965, 1, 192), new MeshBasicMaterial({
      color: GROUP_COLORS.plugin, transparent: true, opacity: 0, blending: AdditiveBlending, depthWrite: false,
      side: DoubleSide,
    }))
    mesh.rotation.x = -Math.PI / 2
    mesh.visible = false
    root.add(mesh)
    return { mesh, start: 0, duration: 1, reach: 3, strength: 0 }
  })

  // State.
  const reduced = options.reducedMotion
  const indexOf = new Map(NODES.map((node, i) => [node.id, i]))
  const current = new Float32Array(count)
  const pulse = new Float32Array(count)
  const hold = new Int32Array(count)
  const touched = new Uint8Array(count)
  let hovered = -1
  let running = false
  let spin = 0.035
  let clock = 0
  let lastFrame = 0
  let quietSince = 0
  let frame = 0
  let raf = 0
  let visible = true
  let disposed = false
  const scheduled: { at: number; run: () => void }[] = []
  const projected: Projected[] = NODES.map((node) => ({ id: node.id, x: 0, y: 0, depth: 0 }))
  const world = new Vector3()
  const point = new Vector3()
  let width = 1
  let height = 1

  const baseline = (i: number) => (i === 0 ? (running ? 0.66 : 0.46) : touched[i] ? 0.58 : 0.3)

  function targetOf(i: number): number {
    let target = baseline(i) + pulse[i]
    if (hold[i] > 0) target = Math.max(target, 1)
    if (hovered === i) target = Math.max(target, 0.95)
    return Math.min(target, 1.6)
  }

  function after(seconds: number, run: () => void) {
    if (reduced) run()
    else scheduled.push({ at: clock + seconds, run })
  }

  function launch(from: number, color: Color, delay = 0, onArrive?: () => void) {
    if (reduced || from === 0) {
      onArrive?.()
      return
    }
    after(delay, () => {
      const comet = comets.find((candidate) => !candidate.active)
      if (!comet) {
        onArrive?.()
        return
      }
      const source = nodePositions[from]
      comet.active = true
      comet.from.copy(source)
      // Arc above the plane, bending a little sideways so simultaneous comets don't overlap.
      comet.control.set(source.x * 0.45 - source.z * 0.18, 0.75 + source.length() * 0.12, source.z * 0.45 + source.x * 0.18)
      comet.color.copy(color)
      comet.start = clock
      comet.duration = 0.85 + source.length() * 0.08
      comet.onArrive = onArrive
    })
  }

  function wave(color: string, reach: number, duration: number, strength: number, delay = 0) {
    if (reduced) return
    after(delay, () => {
      const free = waves.find((candidate) => !candidate.mesh.visible) ?? waves[0]
      free.mesh.material.color.set(color)
      free.mesh.visible = true
      free.start = clock
      free.duration = duration
      free.reach = reach
      free.strength = strength
    })
  }

  function bump(i: number, amount: number) {
    pulse[i] = Math.min(pulse[i] + amount, 1.2)
    if (reduced) render()
  }

  function resize() {
    const box = canvas.parentElement?.getBoundingClientRect()
    if (!box || box.width < 2 || box.height < 2) return
    // Ignore notifications that change nothing, so a resize can never feed back into another.
    if (Math.abs(box.width - width) < 0.5 && Math.abs(box.height - height) < 0.5) return
    width = box.width
    height = box.height
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
    renderer.setSize(width, height, false)
    camera.aspect = width / height
    // Tall rails look down on the plane; wide bands look across it.
    const elevation = MathUtils.degToRad(MathUtils.clamp(MathUtils.mapLinear(camera.aspect, 0.6, 2.4, 64, 24), 24, 64))
    const vHalf = MathUtils.degToRad(camera.fov / 2)
    const hHalf = Math.atan(Math.tan(vHalf) * camera.aspect)
    const reach = ORBIT_RADII[3] + 0.3
    const distance = Math.max(reach / Math.tan(hHalf), (reach * Math.sin(elevation) + 0.7) / Math.tan(vHalf)) * 1.04
    camera.position.set(0, Math.sin(elevation) * distance, Math.cos(elevation) * distance)
    camera.lookAt(0, -0.08, 0)
    camera.updateProjectionMatrix()
    shared.uDist.value = distance
    shared.uScale.value = MathUtils.clamp(height / 560, 0.55, 1.35) * renderer.getPixelRatio()
    render()
  }

  function step(dt: number) {
    clock += dt
    for (let i = scheduled.length - 1; i >= 0; i -= 1) {
      if (scheduled[i].at <= clock) {
        const [due] = scheduled.splice(i, 1)
        due.run()
      }
    }
    spin += ((running ? 0.12 : 0.035) - spin) * (1 - Math.exp(-dt * 1.5))
    root.rotation.y += spin * dt
    for (let i = 0; i < count; i += 1) {
      pulse[i] *= Math.exp(-dt * 1.7)
      current[i] += (targetOf(i) - current[i]) * (1 - Math.exp(-dt * 7))
      intensityArray[i] = current[i]
    }
    intensityAttribute.needsUpdate = true
    dustMaterial.uniforms.uTime.value = clock
    dustMaterial.uniforms.uBoost.value += ((running ? 1 : 0) - dustMaterial.uniforms.uBoost.value) * (1 - Math.exp(-dt * 2))

    let busy = running || scheduled.length > 0
    comets.forEach((comet, c) => {
      const base = c * TRAIL
      if (!comet.active) {
        for (let k = 0; k < TRAIL; k += 1) cometAlphas[base + k] = 0
        return
      }
      busy = true
      const progress = (clock - comet.start) / comet.duration
      for (let k = 0; k < TRAIL; k += 1) {
        const t = MathUtils.clamp(easeInOut(MathUtils.clamp(progress, 0, 1)) - k * 0.028, 0, 1)
        bezier(point, comet.from, comet.control, t)
        cometPositions.set([point.x, point.y, point.z], (base + k) * 3)
        const fade = progress > 1 ? Math.max(0, 1 - (progress - 1) * 4) : 1
        cometAlphas[base + k] = (1 - k / TRAIL) * fade * (t > 0 ? 0.95 : 0)
        cometSizes[base + k] = 11 * (1 - k / (TRAIL * 1.15))
        cometColors.set([comet.color.r, comet.color.g, comet.color.b], (base + k) * 3)
      }
      if (progress >= 1 && comet.onArrive) {
        const arrive = comet.onArrive
        comet.onArrive = undefined
        arrive()
      }
      if (progress >= 1.25) comet.active = false
    })
    cometPositionAttribute.needsUpdate = true
    cometAlphaAttribute.needsUpdate = true
    cometSizeAttribute.needsUpdate = true
    cometColorAttribute.needsUpdate = true

    for (const item of waves) {
      if (!item.mesh.visible) continue
      busy = true
      const t = (clock - item.start) / item.duration
      if (t >= 1) {
        item.mesh.visible = false
        continue
      }
      const scale = 0.12 + easeOut(t) * item.reach
      item.mesh.scale.setScalar(scale)
      item.mesh.material.opacity = Math.pow(1 - t, 2) * item.strength
    }
    return busy || pulse.some((value) => value > 0.02)
  }

  function render() {
    if (disposed) return
    root.updateMatrixWorld()
    renderer.render(scene, camera)
    let near = Infinity
    let far = -Infinity
    for (let i = 0; i < count; i += 1) {
      world.copy(nodePositions[i]).applyMatrix4(root.matrixWorld)
      const distance = world.distanceTo(camera.position)
      near = Math.min(near, distance)
      far = Math.max(far, distance)
      point.copy(world).project(camera)
      projected[i].x = (point.x * 0.5 + 0.5) * width
      projected[i].y = (-point.y * 0.5 + 0.5) * height
      projected[i].depth = distance
    }
    for (const entry of projected) entry.depth = far > near ? (entry.depth - near) / (far - near) : 0
    options.onFrame(projected, width, height)
  }

  function loop(now: number) {
    raf = requestAnimationFrame(loop)
    const dt = lastFrame ? Math.min((now - lastFrame) / 1000, 0.05) : 0.016
    lastFrame = now
    const busy = step(dt)
    if (busy) quietSince = clock
    frame += 1
    // When nothing is happening, half the frame rate is enough for the drift.
    if (!busy && clock - quietSince > 3 && frame % 2 === 1) return
    render()
  }

  function play() {
    if (reduced || disposed || raf || !visible || document.hidden) return
    lastFrame = 0
    raf = requestAnimationFrame(loop)
  }

  function pause() {
    if (raf) cancelAnimationFrame(raf)
    raf = 0
  }

  const resizer = new ResizeObserver(resize)
  if (canvas.parentElement) resizer.observe(canvas.parentElement)
  const watcher = new IntersectionObserver(([entry]) => {
    visible = entry?.isIntersecting ?? true
    if (visible) play()
    else pause()
  })
  watcher.observe(canvas)
  const onVisibility = () => (document.hidden ? pause() : play())
  document.addEventListener('visibilitychange', onVisibility)

  // Settle the first frame on the idle state.
  for (let i = 0; i < count; i += 1) current[i] = intensityArray[i] = targetOf(i)
  root.rotation.y = -0.35
  resize()
  play()

  const snap = () => {
    if (!reduced) return
    for (let i = 0; i < count; i += 1) current[i] = intensityArray[i] = targetOf(i)
    intensityAttribute.needsUpdate = true
    render()
  }

  return {
    start() {
      running = true
      touched.fill(0)
      hold.fill(0)
      bump(0, 0.6)
      snap()
    },
    touch(node, state) {
      const i = indexOf.get(node) ?? 0
      touched[i] = 1
      if (state === 'running') {
        hold[i] += 1
        snap()
        return
      }
      hold[i] = Math.max(0, hold[i] - 1)
      bump(i, state === 'failed' ? 0.5 : 0.8)
      const color = state === 'failed' ? new Color(FAILED_COLOR) : nodeColors[i]
      launch(i, color, 0, () => bump(0, 0.35))
      snap()
    },
    discover() {
      wave(GROUP_COLORS.plugin, 3.3, 1.6, 0.75)
      wave(GROUP_COLORS.work, 3.1, 1.9, 0.35, 0.18)
      NODES.forEach((node, i) => {
        if (node.group === 'skill' || node.group === 'work') after(0.12 + node.orbit * 0.22 + i * 0.03, () => bump(i, 0.55))
      })
      bump(0, 0.6)
      snap()
    },
    finish(status) {
      running = false
      hold.fill(0)
      if (status === 'answered') {
        let order = 0
        NODES.forEach((_, i) => {
          if (i === 0 || !touched[i]) return
          launch(i, nodeColors[i], order * 0.05)
          order += 1
        })
        after(order ? 0.95 : 0, () => {
          bump(0, 1.1)
          wave(GROUP_COLORS.plugin, 3.6, 1.4, 0.9)
        })
      } else {
        bump(0, 0.6)
        if (status === 'needs-consent') wave(CONSENT_COLOR, 2.2, 1.3, 0.6)
      }
      snap()
    },
    hover(node) {
      hovered = node ? indexOf.get(node) ?? -1 : -1
      snap()
    },
    dispose() {
      disposed = true
      pause()
      resizer.disconnect()
      watcher.disconnect()
      document.removeEventListener('visibilitychange', onVisibility)
      scene.traverse((object) => {
        const disposable = object as Partial<Mesh>
        disposable.geometry?.dispose()
        const material = disposable.material
        if (Array.isArray(material)) material.forEach((entry) => entry.dispose())
        else material?.dispose()
      })
      renderer.dispose()
    },
  }
}
