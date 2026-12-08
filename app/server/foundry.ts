// One question to one Foundry prompt agent, as the signed-in user: the Responses API on the agent's own endpoint, the
// only route a Copilot harness agent accepts, with the user's own Foundry token, streamed so each MCP tool call is
// reported as it starts and finishes. The harness answers only inside a conversation: a first question starts one, and
// a follow-up continues its thread's. Foundry runs the agent's tools and skills; the server only relays what the run
// reports. The requests carry the active span's W3C trace context, which Foundry's server-side trace of the run
// continues.
import { context, propagation } from '@opentelemetry/api'
import { ARGUMENTS_LIMIT, CONVERSATION_ID, OUTPUT_LIMIT, SKILL_SERVER, type ToolCall, type TurnOutcome } from '../src/live/protocol.ts'
import { readSse } from './sse.ts'

// As the Azure AI Projects SDK's agent-scoped client sends them: the API version on every request, and the preview
// features a Copilot harness agent with skills needs.
const API_VERSION = 'v1'
const FOUNDRY_FEATURES = 'MicrosoftCopilot=V1Preview,Skills=V1Preview'

export interface AgentRun {
  endpoint: string
  agent: string
  token: string
  question: string
  // Foundry's ID of the conversation this question follows up in; without one, the turn starts a conversation.
  conversationId?: string
  // Value-free labels Foundry stores with the run: the cid and the variant.
  metadata: Record<string, string>
  // Aborted when the browser goes away.
  signal: AbortSignal
  timeoutMs: number
  onTool: (call: ToolCall) => void
  fetch?: typeof fetch
  clock?: () => number
}

type Json = Record<string, unknown>
type Ids = { responseId?: string; conversationId?: string }

// The agent's OpenAI-compatible base URL on the project endpoint.
function agentEndpoint(endpoint: string, agent: string): string {
  return `${endpoint}/agents/${encodeURIComponent(agent)}/endpoint/protocols/openai`
}

function record(value: unknown): value is Json {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function shorten(value: unknown, limit: number): string | undefined {
  if (typeof value !== 'string' || !value) return undefined
  const text = value.replace(/\s+/g, ' ').trim()
  return text.length > limit ? `${text.slice(0, limit - 1)}…` : text
}

// A tool's query or response for the timeline: JSON indented so it reads, anything else as sent, then shortened.
function readable(value: unknown, limit: number): string | undefined {
  if (typeof value !== 'string' || !value.trim()) return undefined
  let text = value.trim()
  try {
    const parsed: unknown = JSON.parse(text)
    // Work IQ wraps its result as JSON in a string; unwrap one level so it indents too.
    const inner = typeof parsed === 'string' ? (() => { try { return JSON.parse(parsed) as unknown } catch { return parsed } })() : parsed
    text = typeof inner === 'string' ? inner : JSON.stringify(inner, null, 2)
  } catch {
    // Not JSON: shown as sent.
  }
  return text.length > limit ? `${text.slice(0, limit - 1)}…` : text
}

// The Copilot harness reports an agent's MCP tools through its managed toolset, as server managed_tools and tool
// <server_label>___<tool>; other runtimes report the server label and tool directly.
function toolOf(item: Json): { server: string; tool: string } {
  const server = String(item.server_label ?? '')
  const name = String(item.name ?? '')
  const split = name.indexOf('___')
  return split > 0 ? { server: name.slice(0, split), tool: name.slice(split + 3) } : { server, tool: name }
}

// The skill a harness skill call loads, from its arguments once they are complete.
function skillOf(item: Json): string {
  try {
    const args: unknown = JSON.parse(String(item.arguments ?? ''))
    if (record(args) && typeof args.skill === 'string' && args.skill) return args.skill
  } catch {
    // Arguments still streaming.
  }
  return 'skill'
}

function isSkillCall(item: Json): boolean {
  return item.type === 'function_call' && item.name === 'skill'
}

function httpsUrl(value: unknown): string | undefined {
  if (typeof value !== 'string') return undefined
  try {
    const url = new URL(value)
    return url.protocol === 'https:' ? url.href : undefined
  } catch {
    return undefined
  }
}

function errorText(value: unknown): string | undefined {
  if (typeof value === 'string') return value
  if (record(value)) return [value.code, value.message].filter((part) => typeof part === 'string' && part).join(': ') || undefined
  return undefined
}

function failed(message: string, toolCalls: ToolCall[] = [], extra: { code?: string } & Ids = {}): TurnOutcome {
  return { status: 'failed', message, toolCalls, ...extra }
}

// What a refused request means for the user, without echoing anything but the service's short message.
async function httpFailure(response: Response, agent: string, ids: Ids = {}): Promise<TurnOutcome> {
  let detail: string | undefined
  let code: string | undefined
  try {
    const body: unknown = await response.json()
    const error = record(body) && record(body.error) ? body.error : body
    if (record(error)) {
      detail = shorten(error.message, 300)
      code = typeof error.code === 'string' ? error.code : undefined
    }
  } catch {
    detail = undefined
  }
  const status = response.status
  const extra = { code: code ?? `HTTP ${status}`, ...ids }
  if (status === 401) return failed('Foundry did not accept your sign-in. Sign in again.', [], extra)
  if (status === 403) {
    return failed('Your account may not use these agents: it needs the Foundry User role on the Foundry project.', [], extra)
  }
  if (status === 404) return failed(`Foundry has no agent ${agent}. Publish the agents (deploy.py up, agent phase), then ask again.`, [], extra)
  if (status === 429) return failed('Foundry is throttling the agent model (HTTP 429). Wait a moment, then ask again.', [], extra)
  if (status >= 500) return failed(`Foundry answered HTTP ${status}. Ask again.`, [], extra)
  return failed(`Foundry refused the question (HTTP ${status})${detail ? `: ${detail}` : '.'}`, [], extra)
}

// The run's state, from its stream events.
class Run {
  readonly calls = new Map<string, ToolCall>()
  readonly started = new Map<string, number>()
  readonly listed = new Map<string, number>()
  // A harness skill call's call_id, by the item ID its timeline entry uses, so the call's output can join it.
  readonly skillCalls = new Map<string, string>()
  responseId?: string
  conversationId?: string
  consent?: { url: string; server?: string }
  final?: Json
  streamError?: { message: string; code?: string }
  deltas: string[] = []
  done = false
  private readonly clock: () => number
  private readonly onTool: (call: ToolCall) => void

  constructor(clock: () => number, onTool: (call: ToolCall) => void) {
    this.clock = clock
    this.onTool = onTool
  }

  apply(type: string, data: Json): void {
    const item = record(data.item) ? data.item : undefined
    switch (type) {
      case 'response.created':
      case 'response.in_progress':
        if (record(data.response) && typeof data.response.id === 'string') this.responseId = data.response.id
        return
      case 'response.output_item.added':
        if (item?.type === 'mcp_call') this.start(item)
        else if (item && isSkillCall(item)) this.startSkill(item)
        return
      case 'response.output_item.done':
        if (item?.type === 'mcp_call') this.finish(item)
        else if (item && isSkillCall(item)) this.finishSkill(item)
        else if (item?.type === 'function_call_output') this.skillOutput(item)
        else if (item?.type === 'oauth_consent_request') this.ask(item)
        else if (item?.type === 'mcp_list_tools' && typeof item.server_label === 'string') {
          this.listed.set(item.server_label, Array.isArray(item.tools) ? item.tools.length : 0)
        }
        return
      case 'response.output_text.delta':
        if (typeof data.delta === 'string') this.deltas.push(data.delta)
        return
      case 'response.completed':
      case 'response.incomplete':
      case 'response.failed':
        if (record(data.response)) {
          this.final = data.response
          if (typeof data.response.id === 'string') this.responseId = data.response.id
        }
        this.done = true
        return
      case 'error':
        this.streamError = {
          message: shorten(errorText(data.error) ?? data.message, 300) ?? 'Foundry reported an error.',
          ...(typeof data.code === 'string' ? { code: data.code } : {}),
        }
        this.done = true
        return
      default:
    }
  }

  private start(item: Json): void {
    const id = typeof item.id === 'string' ? item.id : `call-${this.calls.size + 1}`
    if (this.calls.has(id)) return
    this.started.set(id, this.clock())
    this.report({ id, ...toolOf(item), state: 'running' })
  }

  private finish(item: Json): void {
    const id = typeof item.id === 'string' ? item.id : `call-${this.calls.size + 1}`
    const began = this.started.get(id)
    const error = shorten(errorText(item.error), 300)
    const args = readable(item.arguments, ARGUMENTS_LIMIT)
    const output = readable(item.output, OUTPUT_LIMIT)
    this.report({
      id, ...toolOf(item), state: error ? 'failed' : 'completed',
      ...(began === undefined ? {} : { ms: Math.max(0, Math.round(this.clock() - began)) }),
      ...(args ? { arguments: args } : {}),
      ...(output ? { output } : {}),
      ...(error ? { error } : {}),
    })
  }

  private startSkill(item: Json): void {
    const id = typeof item.id === 'string' ? item.id : `skill-${this.calls.size + 1}`
    if (this.calls.has(id)) return
    this.started.set(id, this.clock())
    if (typeof item.call_id === 'string') this.skillCalls.set(id, item.call_id)
    this.report({ id, server: SKILL_SERVER, tool: skillOf(item), state: 'running' })
  }

  private finishSkill(item: Json): void {
    const id = typeof item.id === 'string' ? item.id : `skill-${this.calls.size + 1}`
    const began = this.started.get(id)
    if (typeof item.call_id === 'string') this.skillCalls.set(id, item.call_id)
    const args = readable(item.arguments, ARGUMENTS_LIMIT)
    this.report({
      id, server: SKILL_SERVER, tool: skillOf(item), state: 'completed',
      ...(began === undefined ? {} : { ms: Math.max(0, Math.round(this.clock() - began)) }),
      ...(args ? { arguments: args } : {}),
    })
  }

  // The harness's confirmation that it loaded a skill, joined to that skill's timeline entry.
  private skillOutput(item: Json): void {
    const id = [...this.skillCalls.entries()].find(([, callId]) => callId === item.call_id)?.[0]
    const call = id ? this.calls.get(id) : undefined
    const output = readable(item.output, OUTPUT_LIMIT)
    if (call && output) this.report({ ...call, output })
  }

  private ask(item: Json): void {
    const url = httpsUrl(item.consent_link)
    if (url && !this.consent) this.consent = { url, ...(typeof item.server_label === 'string' ? { server: item.server_label } : {}) }
  }

  private report(call: ToolCall): void {
    this.calls.set(call.id, call)
    this.onTool(call)
  }

  toolCalls(): ToolCall[] {
    return [...this.calls.values()].map((call) => (call.state === 'running' ? { ...call, state: 'failed' as const, error: 'The call did not finish.' } : call))
  }

  // Foundry's IDs for the run and its conversation, once known.
  ids(): Ids {
    return { ...(this.responseId ? { responseId: this.responseId } : {}), ...(this.conversationId ? { conversationId: this.conversationId } : {}) }
  }

  // A consent link that a tool's error carries instead of a consent item, as Fabric IQ's CONSENT_REQUIRED can.
  private consentFromErrors(): { url: string; server?: string } | undefined {
    for (const call of this.calls.values()) {
      if (call.state !== 'failed' || !call.error || !/consent/i.test(call.error)) continue
      const url = httpsUrl(/https:\/\/[^\s"'<>]+/.exec(call.error)?.[0])
      if (url) return { url, server: call.server }
    }
    return undefined
  }

  outcome(): TurnOutcome {
    const toolCalls = this.toolCalls()
    const extra = this.ids()
    const consent = this.consent ?? this.consentFromErrors()
    if (consent) return { status: 'needs-consent', consentUrl: consent.url, ...(consent.server ? { server: consent.server } : {}), ...extra, toolCalls }
    if (this.streamError) return failed(`Foundry stopped the run: ${this.streamError.message}`, toolCalls, { ...extra, ...(this.streamError.code ? { code: this.streamError.code } : {}) })
    const final = this.final
    if (!final) return failed('Foundry closed the stream before the answer finished. Ask again.', toolCalls, extra)
    if (final.status === 'failed') {
      const error = record(final.error) ? final.error : {}
      const code = typeof error.code === 'string' ? error.code : undefined
      return failed(`The agent run failed${typeof error.message === 'string' ? `: ${shorten(error.message, 300)}` : '.'}`, toolCalls, { ...extra, ...(code ? { code } : {}) })
    }
    if (final.status === 'incomplete') {
      const details = record(final.incomplete_details) ? final.incomplete_details : {}
      const reason = typeof details.reason === 'string' ? details.reason : 'unknown'
      return failed(`The agent's answer was cut off (${reason}). Ask again.`, toolCalls, { ...extra, code: reason })
    }
    const text = answerText(final) || this.deltas.join('')
    if (!text.trim()) return failed('The agent finished without an answer. Ask again.', toolCalls, extra)
    return { status: 'answered', text, ...extra, toolCalls }
  }

  // Servers whose tool list came back empty: the agent's allowed tools don't match what the server offers.
  emptyServers(): string[] {
    return [...this.listed.entries()].filter(([, count]) => count === 0).map(([server]) => server)
  }
}

// The assistant's answer: its last message with text. The Copilot harness sends short progress messages, such as
// what it is reading next, before the answer; the answer is the final one.
export function answerText(response: Json): string {
  let answer = ''
  for (const item of Array.isArray(response.output) ? response.output : []) {
    if (!record(item) || item.type !== 'message' || (item.role !== undefined && item.role !== 'assistant')) continue
    const parts: string[] = []
    for (const content of Array.isArray(item.content) ? item.content : []) {
      if (record(content) && content.type === 'output_text' && typeof content.text === 'string') parts.push(content.text)
    }
    const text = parts.join('\n\n')
    if (text.trim()) answer = text
  }
  return answer
}

// The ID of the conversation Foundry started, when it is one the app accepts back for a follow-up.
async function conversationIdOf(response: Response): Promise<string | undefined> {
  try {
    const body: unknown = await response.json()
    return record(body) && typeof body.id === 'string' && CONVERSATION_ID.test(body.id) ? body.id : undefined
  } catch {
    return undefined
  }
}

export async function askAgent(run: AgentRun): Promise<TurnOutcome> {
  const fetcher = run.fetch ?? fetch
  const clock = run.clock ?? Date.now
  const timeout = AbortSignal.timeout(run.timeoutMs)
  const signal = AbortSignal.any([run.signal, timeout])
  const state = new Run(clock, run.onTool)
  const stopped = (): TurnOutcome => (timeout.aborted
    ? failed(`The agent didn't finish within ${Math.round(run.timeoutMs / 1000)} seconds. Ask again.`, state.toolCalls(), { code: 'timeout', ...state.ids() })
    : failed('Cancelled: the answer was no longer needed.', state.toolCalls(), { code: 'cancelled', ...state.ids() }))
  const unreachable = (): TurnOutcome => (signal.aborted ? stopped() : failed('Foundry could not be reached. Check the network, then ask again.', [], state.ids()))
  const headers: Record<string, string> = {
    Authorization: `Bearer ${run.token}`,
    'Content-Type': 'application/json',
    'Foundry-Features': FOUNDRY_FEATURES,
    ...(run.metadata.cid ? { 'x-ms-client-request-id': run.metadata.cid } : {}),
  }
  // traceparent, and tracestate when set: a no-op until telemetry registers a propagator.
  propagation.inject(context.active(), headers)
  const post = (operation: 'conversations' | 'responses', accept: string, body: Json) => fetcher(
    `${agentEndpoint(run.endpoint, run.agent)}/${operation}?api-version=${API_VERSION}`,
    { method: 'POST', headers: { ...headers, Accept: accept }, body: JSON.stringify(body), signal },
  )
  let conversation = run.conversationId
  if (!conversation) {
    let created: Response
    try {
      created = await post('conversations', 'application/json', {})
    } catch {
      return unreachable()
    }
    if (!created.ok) return httpFailure(created, run.agent)
    conversation = await conversationIdOf(created)
    if (!conversation) {
      return signal.aborted ? stopped() : failed('Foundry did not start a conversation with the agent. Ask again.', [], { code: 'no_conversation' })
    }
  }
  state.conversationId = conversation
  let response: Response
  try {
    response = await post('responses', 'text/event-stream', { input: run.question, conversation, metadata: run.metadata, stream: true })
  } catch {
    return unreachable()
  }
  if (!response.ok) return httpFailure(response, run.agent, state.ids())
  if (!response.body) return failed('Foundry sent no answer stream. Ask again.', [], state.ids())
  try {
    for await (const event of readSse(response.body)) {
      if (event.data === '[DONE]') break
      let data: unknown
      try {
        data = JSON.parse(event.data)
      } catch {
        continue
      }
      if (!record(data)) continue
      state.apply(typeof data.type === 'string' ? data.type : event.event, data)
      if (state.done) break
    }
  } catch {
    if (signal.aborted) return stopped()
    return failed('The answer stream from Foundry broke off. Ask again.', state.toolCalls(), state.ids())
  }
  const outcome = state.outcome()
  const empty = state.emptyServers()
  if (outcome.status === 'answered' && empty.length) {
    // Keep the answer, but say plainly which tool offered none of its allowed operations.
    return { ...outcome, toolCalls: [...outcome.toolCalls, ...empty.map((server) => ({ id: `list-${server}`, server, tool: 'tools/list', state: 'failed' as const, error: 'The server offered none of the allowed tools.' }))] }
  }
  return outcome
}
