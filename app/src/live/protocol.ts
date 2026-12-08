// The app's own wire format between the browser (live/client.ts) and its server (server/turn.ts): one POST per
// question, answered as newline-delimited JSON events. Pure types and checks, so both sides and the Node tests use it.
import type { IqKey, Variant } from './types.ts'

export const TURN_PATH = '/api/turns'
export const CONFIG_PATH = '/api/config'
// MSAL's redirect bridge (redirect.html, src/redirect.ts): Entra sends every sign-in response there, and the app
// registration (infra/app.tf) names it as the only redirect URI.
export const REDIRECT_PATH = '/redirect.html'

export const VARIANTS: readonly Variant[] = ['with_iq', 'without_iq']

// The Foundry agent's MCP server labels (agents/scenario-with-iq/tools/*.json) and the IQ each one is. work_iq is Work
// IQ's MCP server, through which the agent reaches the Caldova Sales business plugin.
export const SERVER_IQ: Readonly<Record<string, IqKey>> = {
  fabric_iq_ontology: 'fabric',
  foundry_iq_knowledge: 'foundry',
  web_iq_public_context: 'web',
  work_iq_mail: 'work',
  work_iq: 'work',
}

export const IQ_NAMES: Readonly<Record<IqKey, string>> = {
  fabric: 'Fabric IQ',
  foundry: 'Foundry IQ',
  web: 'Web IQ',
  work: 'Work IQ',
}

// The server label of a skill the Copilot harness loaded, which the timeline shows next to the tool calls.
export const SKILL_SERVER = 'skill'

export const QUESTION_LIMIT = 2000
export const FOUNDRY_SCOPE = 'https://ai.azure.com/user_impersonation'
// The timeline shows each call's query and response, formatted and shortened to these lengths.
export const ARGUMENTS_LIMIT = 2000
export const OUTPUT_LIMIT = 8000

export interface TurnRequest {
  // A lowercase UUID the browser picks for each question, so its log line, its trace and Foundry's run correlate.
  cid: string
  variant: Variant
  // Trimmed, 1 to QUESTION_LIMIT characters.
  question: string
  // The Foundry conversation this question follows up in, which continues it.
  conversationId?: string
}

export type ToolState = 'running' | 'completed' | 'failed'

// One MCP tool call, or skill the harness loaded, that Foundry ran during the turn, as its stream reported it. Shown
// only to the signed-in user who asked; never logged with its arguments or output.
export interface ToolCall {
  id: string
  server: string
  tool: string
  state: ToolState
  ms?: number
  // The call's query, shortened, so the user can check what each source was asked, and that a Web IQ query holds
  // nothing private.
  arguments?: string
  // What the source returned, shortened, so the user can see the evidence behind the answer.
  output?: string
  error?: string
}

export type TurnOutcome =
  | { status: 'answered'; text: string; responseId?: string; conversationId?: string; toolCalls: ToolCall[] }
  | { status: 'needs-consent'; consentUrl: string; server?: string; responseId?: string; conversationId?: string; toolCalls: ToolCall[] }
  | { status: 'failed'; message: string; code?: string; responseId?: string; conversationId?: string; toolCalls: ToolCall[] }

export type TurnEvent =
  | { type: 'tool'; call: ToolCall }
  | { type: 'heartbeat' }
  | { type: 'result'; outcome: TurnOutcome }

// What GET /api/config returns: only public sign-in settings.
export interface PublicConfig {
  tenantId: string
  clientId: string
  scopes: string[]
}

const GUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i
const CID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/
// Foundry's conversation IDs, such as conv_6f1c…, are opaque: letters, digits, underscores and hyphens.
export const CONVERSATION_ID = /^[A-Za-z0-9_-]{1,256}$/
const REQUEST_KEYS: ReadonlySet<string> = new Set(['cid', 'variant', 'question', 'conversationId'])

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function text(value: unknown): value is string {
  return typeof value === 'string'
}

export function isVariant(value: unknown): value is Variant {
  return value === 'with_iq' || value === 'without_iq'
}

export function iqOf(server: string): IqKey | undefined {
  return Object.hasOwn(SERVER_IQ, server) ? SERVER_IQ[server] : undefined
}

export function isPublicConfig(value: unknown): value is PublicConfig {
  return record(value) && text(value.tenantId) && GUID.test(value.tenantId) && text(value.clientId) && GUID.test(value.clientId)
    && Array.isArray(value.scopes) && value.scopes.length > 0 && value.scopes.every(text)
}

function isToolCall(value: unknown): value is ToolCall {
  return record(value) && text(value.id) && text(value.server) && text(value.tool)
    && (value.state === 'running' || value.state === 'completed' || value.state === 'failed')
    && (value.ms === undefined || (typeof value.ms === 'number' && Number.isFinite(value.ms) && value.ms >= 0))
    && (value.arguments === undefined || text(value.arguments))
    && (value.output === undefined || text(value.output))
    && (value.error === undefined || text(value.error))
}

function isOutcome(value: unknown): value is TurnOutcome {
  if (!record(value) || !Array.isArray(value.toolCalls) || !value.toolCalls.every(isToolCall)) return false
  if (value.responseId !== undefined && !text(value.responseId)) return false
  if (value.conversationId !== undefined && !text(value.conversationId)) return false
  switch (value.status) {
    case 'answered':
      return text(value.text)
    case 'needs-consent':
      return text(value.consentUrl) && (value.server === undefined || text(value.server))
    case 'failed':
      return text(value.message) && (value.code === undefined || text(value.code))
    default:
      return false
  }
}

// One line of the stream, or an error: the browser never trusts an unrecognized shape.
export function parseTurnEvent(line: string): TurnEvent {
  let value: unknown
  try {
    value = JSON.parse(line)
  } catch {
    throw new Error('The app server sent an unreadable event.')
  }
  if (record(value)) {
    if (value.type === 'heartbeat') return { type: 'heartbeat' }
    if (value.type === 'tool' && isToolCall(value.call)) return { type: 'tool', call: value.call }
    if (value.type === 'result' && isOutcome(value.outcome)) return { type: 'result', outcome: value.outcome }
  }
  throw new Error('The app server sent an unrecognized event.')
}

// The question as the server accepts it, trimmed, or undefined: only these four fields, each well formed.
export function parseTurnRequest(value: unknown): TurnRequest | undefined {
  if (!record(value) || !Object.keys(value).every((key) => REQUEST_KEYS.has(key))) return undefined
  const { cid, variant, question, conversationId } = value
  if (!text(cid) || !CID.test(cid) || !isVariant(variant) || !text(question)) return undefined
  const trimmed = question.trim()
  if (!trimmed || trimmed.length > QUESTION_LIMIT) return undefined
  if (conversationId === undefined) return { cid, variant, question: trimmed }
  if (!text(conversationId) || !CONVERSATION_ID.test(conversationId)) return undefined
  return { cid, variant, question: trimmed, conversationId }
}
