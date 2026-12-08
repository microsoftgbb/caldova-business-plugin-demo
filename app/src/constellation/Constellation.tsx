import { useEffect, useRef, useState } from 'react'
import { activity, type ActivityEvent } from './activity.ts'
import { GROUP_NAMES, NODES, activityText, nodeFor, tallyGroup, type Group, type NodeId } from './nodes.ts'
import type { ConstellationScene, Projected } from './scene.ts'

type Tone = 'idle' | 'busy' | 'done' | 'warn'
type Tally = Record<Exclude<Group, 'plugin'>, number>

const EMPTY_TALLY: Tally = { skill: 0, work: 0, web: 0 }
const IDLE_CAPTION = 'Ask a question to watch the plugin at work'
// The closest a label comes to the rail's sides, in pixels.
const EDGE = 10

type Side = 'left' | 'right' | 'top' | 'bottom'
interface Box { left: number; right: number; top: number; bottom: number }

// Where a label's box falls for each placement, matching the label translate rules in index.css.
function labelBox(side: Side | 'core', x: number, y: number, width: number, height: number, nudge: number): Box {
  switch (side) {
    case 'left': return { left: x - 12 - width, right: x - 12, top: y - height / 2, bottom: y + height / 2 }
    case 'right': return { left: x + 12, right: x + 12 + width, top: y - height / 2, bottom: y + height / 2 }
    case 'top': return { left: x - width / 2 + nudge, right: x + width / 2 + nudge, top: y - 10 - height, bottom: y - 10 }
    case 'bottom': return { left: x - width / 2 + nudge, right: x + width / 2 + nudge, top: y + 10, bottom: y + 10 + height }
    case 'core': return { left: x - width / 2, right: x + width / 2, top: y + 24, bottom: y + 24 + height }
  }
}

function clashes(box: Box, taken: readonly Box[], margin: number): boolean {
  return taken.some((other) => box.left < other.right + margin && other.left < box.right + margin
    && box.top < other.bottom + margin && other.top < box.bottom + margin)
}

// Where each label sits when there is no WebGL: the same orbits, drawn flat.
function staticPosition(orbit: number, angle: number): { left: string; top: string } {
  const radians = (angle * Math.PI) / 180
  const radius = [0, 0.4, 0.68, 0.94][orbit]
  return { left: `${50 + Math.cos(radians) * radius * 46}%`, top: `${50 + Math.sin(radians) * radius * 34}%` }
}

// The rail beside the conversation: the Caldova Sales business plugin as a living constellation that lights up the
// skills and sources the with-IQ agent uses, as it uses them. A visual companion to each turn's tool timeline, which
// stays the accessible record; the canvas is decorative.
export function Constellation() {
  const canvas = useRef<HTMLCanvasElement>(null)
  const labels = useRef(new Map<NodeId, HTMLSpanElement>())
  const [mode, setMode] = useState<'loading' | 'webgl' | 'static'>('loading')
  const [caption, setCaption] = useState<{ text: string; tone: Tone }>({ text: IDLE_CAPTION, tone: 'idle' })
  const [tally, setTally] = useState<Tally>(EMPTY_TALLY)
  const [lit, setLit] = useState<ReadonlySet<NodeId>>(new Set())
  const [hovered, setHovered] = useState<NodeId>()
  const foot = useRef<HTMLDivElement>(null)
  const [footInView, setFootInView] = useState(true)
  const [working, setWorking] = useState(false)

  useEffect(() => {
    const element = foot.current
    if (!element || typeof IntersectionObserver === 'undefined') return
    // Measured below the sticky header, so the caption counts as gone once it slides under it.
    const header = getComputedStyle(document.documentElement).getPropertyValue('--topbar').trim() || '64px'
    const observer = new IntersectionObserver(([entry]) => setFootInView(entry.isIntersecting), { rootMargin: `-${header} 0px 0px 0px` })
    observer.observe(element)
    return () => observer.disconnect()
  }, [])

  useEffect(() => {
    let scene: ConstellationScene | undefined
    let disposed = false
    let rest: number | undefined
    // A call's last state forwarded to the scene, so a repeated report (such as a skill's output) doesn't fire twice.
    const seen = new Map<string, string>()
    const counted = new Set<string>()
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    // Label sizes, measured when the rail's width changes (its lettering steps up in a wide rail) and once fonts
    // load, so placing labels never forces a layout on every frame.
    const sizes = new Map<NodeId, { width: number; height: number }>()
    const nudges = new Map<NodeId, string>()
    let measuredFor = 0
    void document.fonts.ready.then(() => {
      measuredFor = 0
    })

    const place = (nodes: readonly Projected[], width: number) => {
      if (width !== measuredFor) {
        measuredFor = width
        for (const [id, label] of labels.current) sizes.set(id, { width: label.offsetWidth, height: label.offsetHeight })
      }
      const core = nodes.find((node) => node.id === 'core')
      // The core's label first, then the one being hovered, then lit ones, then the rest front to back. A label that
      // would cover one placed before it tries another side, and an unlit one fades until there is room.
      const ranked = nodes
        .flatMap((node) => {
          const label = labels.current.get(node.id)
          if (!label) return []
          const rank = node.id === 'core' ? 0 : label.classList.contains('is-hovered') ? 1 : label.classList.contains('is-lit') ? 2 : 3
          return [{ node, label, rank }]
        })
        .sort((a, b) => a.rank - b.rank || a.node.depth - b.node.depth)
      const taken: Box[] = []
      for (const { node, label, rank } of ranked) {
        label.style.transform = `translate3d(${node.x.toFixed(1)}px, ${node.y.toFixed(1)}px, 0)`
        label.style.setProperty('--depth', node.depth.toFixed(3))
        const size = sizes.get(node.id) ?? { width: 0, height: 0 }
        if (!core || node.id === 'core') {
          taken.push(labelBox('core', node.x, node.y, size.width, size.height, 0))
          continue
        }
        // Beside its star, facing away from the core, if it fits inside the rail; otherwise above or below the star,
        // nudged sideways to stay inside.
        const dx = node.x - core.x
        const dy = node.y - core.y
        const vertical: Side = dy < 0 ? 'top' : 'bottom'
        const beside: Side | undefined = Math.abs(dx) > Math.abs(dy) * 1.4 ? (dx < 0 ? 'left' : 'right') : undefined
        const fits = beside === 'left' ? node.x - size.width - 12 >= EDGE : node.x + size.width + 12 <= width - EDGE
        const options: Side[] = beside && fits ? [beside, vertical] : [vertical]
        options.push(vertical === 'top' ? 'bottom' : 'top')
        const nudgeFor = (side: Side) => {
          if (side === 'left' || side === 'right') return 0
          const left = EDGE - (node.x - size.width / 2)
          const right = node.x + size.width / 2 - (width - EDGE)
          return left > 0 ? left : right > 0 ? -right : 0
        }
        // A label keeps its side, and stays shown, with a smaller margin than it needs to move or reappear, so a
        // label at a boundary doesn't flicker.
        const current = label.dataset.side
        const crowdedBefore = label.hasAttribute('data-crowded')
        let side = options[0]
        let box = labelBox(side, node.x, node.y, size.width, size.height, nudgeFor(side))
        let clear = false
        for (const option of options) {
          const candidate = labelBox(option, node.x, node.y, size.width, size.height, nudgeFor(option))
          if (!clashes(candidate, taken, option === current && !crowdedBefore ? 2 : 6)) {
            side = option
            box = candidate
            clear = true
            break
          }
        }
        const crowded = !clear && rank === 3
        if (!crowded) taken.push(box)
        if (label.dataset.side !== side) label.dataset.side = side
        if (crowded !== crowdedBefore) label.toggleAttribute('data-crowded', crowded)
        const nudge = `${nudgeFor(side).toFixed(0)}px`
        if (nudges.get(node.id) !== nudge) {
          nudges.set(node.id, nudge)
          label.style.setProperty('--nudge', nudge)
        }
      }
    }

    import('./scene.ts')
      .then(({ createScene }) => {
        if (disposed || !canvas.current) return
        try {
          scene = createScene(canvas.current, { reducedMotion: reduced, onFrame: place })
          setMode('webgl')
        } catch {
          setMode('static')
        }
      })
      .catch(() => {
        if (!disposed) setMode('static')
      })

    const onEvent = (event: ActivityEvent) => {
      if (event.type === 'hover') {
        setHovered(event.node)
        scene?.hover(event.node)
        return
      }
      // Only the with-IQ agent reaches the plugin.
      if (event.variant !== 'with_iq') return
      switch (event.type) {
        case 'start':
          seen.clear()
          counted.clear()
          window.clearTimeout(rest)
          setWorking(true)
          setTally(EMPTY_TALLY)
          setLit(new Set())
          setCaption({ text: 'Asking the agent', tone: 'busy' })
          scene?.start()
          return
        case 'tool': {
          const { call } = event
          if (seen.get(call.id) === call.state) return
          const first = !seen.has(call.id)
          seen.set(call.id, call.state)
          const node = nodeFor(call)
          if (call.tool === 'discover' && call.state === 'running') scene?.discover()
          if (first || call.state !== 'running') scene?.touch(node, call.state)
          setLit((previous) => (previous.has(node) ? previous : new Set(previous).add(node)))
          setCaption({ text: activityText(call), tone: call.state === 'failed' ? 'warn' : 'busy' })
          const group = tallyGroup(call)
          if (group && call.state === 'completed' && !counted.has(call.id)) {
            counted.add(call.id)
            setTally((previous) => ({ ...previous, [group]: previous[group] + 1 }))
          }
          return
        }
        case 'finish':
          scene?.finish(event.status)
          // The pinned strip shows the outcome briefly, then leaves the answer to itself.
          rest = window.setTimeout(() => setWorking(false), 4000)
          setCaption(event.status === 'answered'
            ? { text: 'Answer ready', tone: 'done' }
            : event.status === 'needs-consent'
              ? { text: 'Waiting for your consent', tone: 'warn' }
              : { text: 'Not answered', tone: 'warn' })
      }
    }
    const unsubscribe = activity.subscribe(onEvent)
    return () => {
      disposed = true
      window.clearTimeout(rest)
      unsubscribe()
      scene?.dispose()
    }
  }, [])

  const groups = Object.keys(GROUP_NAMES) as (keyof Tally)[]
  return (
    <>
      <aside className="rail" aria-labelledby="rail-title" data-mode={mode}>
        <div className="rail-head">
          <h2 id="rail-title">Context in play</h2>
          <p>The Caldova Sales business plugin, and the skills and sources the agent draws from it as it answers.</p>
        </div>
        <div className="sky" aria-hidden="true">
          <canvas ref={canvas} />
          <div className="node-labels">
            {NODES.map((node) => (
              <span
                key={node.id}
                ref={(element) => {
                  if (element) labels.current.set(node.id, element)
                  else labels.current.delete(node.id)
                }}
                className={[
                  'node-label',
                  `node-${node.group}`,
                  lit.has(node.id) ? 'is-lit' : '',
                  hovered === node.id ? 'is-hovered' : '',
                ].join(' ')}
                style={mode === 'static' ? staticPosition(node.orbit, node.angle) : undefined}
              >
                {node.label}
              </span>
            ))}
          </div>
        </div>
        <div ref={foot} className="rail-foot">
          <p className={`caption tone-${caption.tone}`} aria-hidden="true">
            <span className="caption-dot" />
            <span key={caption.text} className="caption-text">{caption.text}</span>
          </p>
          <ul className="tally" aria-label="Used in the latest answer">
            {groups.map((group) => (
              <li key={group} className={`tally-${group}`}>
                <span className="tally-count">{tally[group]}</span>
                <span className="tally-name">{GROUP_NAMES[group]}</span>
              </li>
            ))}
          </ul>
        </div>
      </aside>
      <div className="rail-pip" aria-hidden="true" data-on={working && !footInView ? '' : undefined}>
        <div className={`pip tone-${caption.tone}`}>
          <span className="caption-dot" />
          <span className="pip-text">{caption.text}</span>
          <span className="pip-tally">
            {groups.map((group) => <span key={group} className={`pip-${group}`}>{tally[group]}</span>)}
          </span>
        </div>
      </div>
    </>
  )
}
