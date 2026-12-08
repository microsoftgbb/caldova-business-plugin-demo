// The Caldova Sales business plugin as the constellation draws it: the plugin at the core, the plugin's skills on the
// inner orbit, the Work IQ sources on the middle one and Web IQ's public context outside. Pure data and mapping, so
// the scene, the rail's captions and the tests share one definition of which call touches which node.
import { SKILL_SERVER, iqOf, type ToolCall } from '../live/protocol.ts'

export type Group = 'plugin' | 'skill' | 'work' | 'web'

export type NodeId =
  | 'core'
  | 'skill-meeting-prep' | 'skill-account-rules' | 'skill-at-risk' | 'skill-discount'
  | 'mail' | 'meetings' | 'documents' | 'people'
  | 'web'

export interface NodeDef {
  id: NodeId
  label: string
  group: Group
  // 0 is the core; 1 to 3 are the orbits, from the inside out.
  orbit: number
  // Degrees around the orbit.
  angle: number
}

export const NODES: readonly NodeDef[] = [
  { id: 'core', label: 'Caldova Sales', group: 'plugin', orbit: 0, angle: 0 },
  { id: 'skill-meeting-prep', label: 'Meeting prep', group: 'skill', orbit: 1, angle: 28 },
  { id: 'skill-account-rules', label: 'Account rules', group: 'skill', orbit: 1, angle: 118 },
  { id: 'skill-at-risk', label: 'At-risk renewal', group: 'skill', orbit: 1, angle: 208 },
  { id: 'skill-discount', label: 'Discount approval', group: 'skill', orbit: 1, angle: 298 },
  { id: 'mail', label: 'Mail', group: 'work', orbit: 2, angle: 70 },
  { id: 'meetings', label: 'Meetings', group: 'work', orbit: 2, angle: 160 },
  { id: 'documents', label: 'Documents', group: 'work', orbit: 2, angle: 250 },
  { id: 'people', label: 'People', group: 'work', orbit: 2, angle: 340 },
  { id: 'web', label: 'Public web', group: 'web', orbit: 3, angle: 12 },
]

export const GROUP_NAMES: Readonly<Record<Exclude<Group, 'plugin'>, string>> = {
  skill: 'Skills',
  work: 'Work IQ',
  web: 'Web IQ',
}

// The plugin's own skills by their Foundry names; the agent's own skills (business-plugins, workiq-preview-1) guide
// how it reaches the plugin, so they light the core.
const SKILL_NODES: Readonly<Record<string, NodeId>> = {
  'customer-meeting-prep': 'skill-meeting-prep',
  'annterra-account-rules': 'skill-account-rules',
  'at-risk-renewal': 'skill-at-risk',
  'discount-approval': 'skill-discount',
}

const SKILL_NAMES: Readonly<Record<string, string>> = {
  'business-plugins': 'Business plugins guide',
  'workiq-preview-1': 'Work IQ guide',
  'customer-meeting-prep': 'Meeting prep',
  'annterra-account-rules': 'Annterra account rules',
  'at-risk-renewal': 'At-risk renewal',
  'discount-approval': 'Discount approval',
}

export function skillName(skill: string): string {
  return SKILL_NAMES[skill] ?? skill
}

// The node a tool call or skill load touches.
export function nodeFor(call: Pick<ToolCall, 'server' | 'tool' | 'arguments'>): NodeId {
  if (call.server === SKILL_SERVER) return SKILL_NODES[call.tool] ?? 'core'
  const iq = iqOf(call.server)
  if (iq === 'web') return 'web'
  if (iq !== 'work') return 'core'
  if (call.tool === 'discover') return 'core'
  if (call.tool === 'retrieve' || call.tool === 'fetch_blob') return 'documents'
  const query = call.arguments ?? ''
  if (/\/me\/(events|calendar)|calendarView|iCalUId/i.test(query)) return 'meetings'
  if (/\/me\/messages|mailFolders|internetMessageId/i.test(query)) return 'mail'
  if (/\/drives?\b|\/sites\b/i.test(query)) return 'documents'
  if (/\/me\b|\/users\b|\/people\b/i.test(query)) return 'people'
  return 'documents'
}

export function groupOf(node: NodeId): Group {
  return NODES.find((entry) => entry.id === node)?.group ?? 'plugin'
}

// The group a call counts towards in the rail's tally: skills, Work IQ or Web IQ.
export function tallyGroup(call: Pick<ToolCall, 'server'>): Exclude<Group, 'plugin'> | undefined {
  if (call.server === SKILL_SERVER) return 'skill'
  const iq = iqOf(call.server)
  return iq === 'work' ? 'work' : iq === 'web' ? 'web' : undefined
}

// What the rail says the agent is doing, in the product's own words.
export function activityText(call: Pick<ToolCall, 'server' | 'tool' | 'arguments' | 'state'>): string {
  if (call.server === SKILL_SERVER) {
    return call.tool === 'skill' ? 'Loading a skill' : `${call.state === 'running' ? 'Loading' : 'Following'} ${skillName(call.tool)}`
  }
  if (iqOf(call.server) === 'work' && call.tool === 'discover') return 'Discovering the Caldova Sales plugin'
  switch (nodeFor(call)) {
    case 'mail': return 'Reading mail'
    case 'meetings': return 'Reading a meeting'
    case 'documents': return 'Reading documents'
    case 'people': return 'Looking up people'
    case 'web': return 'Searching public context'
    default: return `Calling ${call.tool}`
  }
}
