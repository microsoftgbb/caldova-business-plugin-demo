// Mock mode only: `npm run dev:mock` (vite --mode mock). live/client.ts imports this module only behind a literal
// import.meta.env.MODE === 'mock', so production builds never contain it. Canned answers for the sample questions
// stand in for the agents, through the same turn as a live answer: tool calls, one consent request and the reply. A
// first question starts a mock conversation, and a follow-up stays in it.
import type { ToolCall, TurnOutcome } from '../live/protocol.ts'
import { runTurn, type Send, type TurnLog } from '../live/turn.ts'
import type { AgentClient, Session, Variant } from '../live/types.ts'
import { SAMPLES } from '../samples.ts'

export const MOCK_SESSION: Session = {
  mode: 'mock',
  identity: { name: 'Mock user' },
  notice: 'Mock mode · canned answers, no sign-in',
  signIn: async () => {},
  signOut: async () => {},
}

// Long enough for each running state to show.
export const MOCK_DELAY_MS = 900
export const MOCK_CONSENT_URL = 'https://example.com/mock-consent'

export interface Canned {
  tools: { server: string; tool: string; arguments: string; output?: string }[]
  answer: string
  // The tool server whose consent the first ask of this question asks for.
  consent?: string
}

const NO_TOOLS = (what: string): Canned => ({
  tools: [],
  answer: [
    `**I can't confirm ${what}.** This version of the assistant has no tools or skills, so it can't check, and it won't guess.`,
    '',
    'Sources',
    '',
    'Steps',
    '1. Called no tool: this version has none.',
  ].join('\n'),
})

const [meeting, discount, risk, credits, regulation] = SAMPLES.map((sample) => sample.question)

// By sample question, then variant. Everything in them is fictional.
export const MOCK_ANSWERS: Readonly<Record<string, Record<Variant, Canned>>> = {
  [meeting]: {
    with_iq: {
      tools: [
        { server: 'skill', tool: 'business-plugins', arguments: JSON.stringify({ skill: 'business-plugins' }, null, 2), output: 'Skill "business-plugins" loaded successfully.' },
        {
          server: 'work_iq', tool: 'discover',
          arguments: JSON.stringify({ intent: 'I have a meeting with Annterra Pharma next week. Help me prepare.', top: 10 }, null, 2),
          output: JSON.stringify({ specVersion: '1.0', entries: [
            { identifier: 'urn:microsoft-iq:playbook:mock-1', type: 'application/vnd.microsoft.agent-instructions+json', data: {
              summary: "## Summary\nCaldova's house method for preparing any customer or partner meeting: a one-page brief in eight sections.",
              uri: { $type: 'MicrosoftIQSkillReference' } } },
            { identifier: 'urn:microsoft-iq:playbook:mock-2', type: 'application/vnd.microsoft.agent-instructions+json', data: {
              summary: '## Summary\nThe upcoming Q4 2026 QBR invite from Aisha West, with the customer’s agenda.',
              uri: { $type: 'WorkIQMeetingReference' } } },
          ] }, null, 2),
        },
        { server: 'skill', tool: 'customer-meeting-prep', arguments: JSON.stringify({ skill: 'customer-meeting-prep' }, null, 2), output: 'Skill "customer-meeting-prep" loaded successfully.' },
        {
          server: 'work_iq', tool: 'fetch',
          arguments: JSON.stringify({ entityUrls: [
            "/me/events?$filter=contains(subject,'Annterra')&$select=subject,start,attendees,webLink&$top=5",
            '/me/messages?$search="Annterra"&$select=subject,from,receivedDateTime,webLink&$top=10',
          ] }),
        },
        { server: 'work_iq', tool: 'retrieve', arguments: JSON.stringify({ query: 'Annterra Pharma account plan FY27', strategy: 'grounding' }) },
      ],
      answer: [
        '**Annterra’s Q4 QBR is next Tuesday at 10:00, and the renewal is at risk.** Go in to protect the renewal without a price cut [W1] [W2].',
        '',
        '- **Account snapshot:** revenue to November is €18.6M against a €21.8M target (85%); Ostravir launched in June [W3].',
        '- **People:** Aisha West runs the account day to day, Pieter Vos decides the renewal, and Lena Moreau has been quiet since the Q3 QBR on 10 September 2026 [W3].',
        '- **Since the last meeting:** Annterra asks for 8% off Caldenza from 1 March 2027 [W4] and €212,000 in service credits under case CS-10482 [W5].',
        '- **Renewal:** Schedule A expires on 28 February 2027; Schedule B prices are fixed until 31 December 2027 under clause 7.2, so any concession goes through Legal and the Deal desk [W2].',
        '- **Talking points:** the second carrier since 15 October brought November OTIF back to 97.9%; settle the validated €148,000; offer Ostravir launch support for Benelux hospitals [W5].',
        '- **Proposed agenda:** the 2027–2029 renewal, delivery and service credits, Ostravir in Benelux, the 2027 forecast [W6].',
        '',
        'Sources',
        '- [W1] Plugin entry · Customer meeting prep · David Power',
        '- [W2] Plugin entry · Annterra Pharma account rules',
        '- [W3] Document · Annterra Pharma - Account Plan FY27 · Daniella Booker · https://example.com/sites/ka-annterra-pharma/account-plan',
        '- [W4] Outlook · Annterra renewal 2027–2029: pricing expectations · Aisha West · https://example.com/mail/renewal',
        '- [W5] Outlook · Late Caldenza deliveries Sept–Oct — service credit claim (CS-10482) · Daisy Phillips · https://example.com/mail/service-credits',
        '- [W6] Meeting · Annterra Pharma × Caldova — Q4 2026 QBR · Aisha West · https://example.com/meetings/q4-qbr',
        '',
        'Steps',
        '1. Work IQ discover: asked the Caldova Sales business plugin how to prepare for the meeting; it returned the meeting-prep and account-rules skills, the account plan, the Q4 QBR and two mail threads.',
        '2. Work IQ fetch: read the Q4 QBR invitation and the two mail threads.',
        '3. Work IQ retrieve: read the account plan.',
        '4. Followed the Customer meeting prep and Annterra Pharma account rules skills.',
      ].join('\n'),
    },
    without_iq: NO_TOOLS('anything about Annterra Pharma or your meeting'),
  },
  [discount]: {
    with_iq: {
      tools: [
        { server: 'work_iq', tool: 'discover', arguments: JSON.stringify({ intent: 'Annterra wants 8% off the renewal. What can I offer?' }) },
        { server: 'work_iq', tool: 'fetch', arguments: JSON.stringify({ entityUrls: ['/me/messages?$search="CS-10482"&$select=subject,from,receivedDateTime,webLink&$top=5'] }) },
      ],
      answer: [
        '**Don’t offer a price cut: Annterra’s prices are fixed until 31 December 2027 under clause 7.2.** A discount needs a Legal-negotiated amendment, through Legal and the Deal desk [W1].',
        '',
        'What you can offer instead:',
        '- Settle the validated €148,000 of service credits promptly [W1] [W2].',
        '- Commit to delivery performance: the second carrier since 15 October brought November OTIF back to 97.9% [W2].',
        '- An Ostravir launch-support package for Benelux hospitals, which isn’t a price concession [W1].',
        '- A rebate-tier change in the renewed Schedule A, only through Legal and the Deal desk, with a volume or term commitment in return [W1] [W3].',
        '',
        'Sources',
        '- [W1] Plugin entry · Annterra Pharma account rules',
        '- [W2] Outlook · Late Caldenza deliveries Sept–Oct — service credit claim (CS-10482) · Daisy Phillips · https://example.com/mail/service-credits',
        '- [W3] Plugin entry · Discount approval (company default, FY27)',
        '',
        'Steps',
        '1. Work IQ discover: asked the Caldova Sales business plugin what you can offer against an 8% ask; it returned the Annterra account rules, which override the company discount approval skill, and the service credit thread.',
        '2. Work IQ fetch: read the service credit thread for case CS-10482.',
        '3. Followed the Annterra Pharma account rules skill.',
      ].join('\n'),
    },
    without_iq: NO_TOOLS('what Caldova can offer Annterra'),
  },
  [risk]: {
    with_iq: {
      tools: [
        { server: 'work_iq', tool: 'discover', arguments: JSON.stringify({ intent: 'Is the Annterra renewal at risk? Why?' }) },
        { server: 'work_iq', tool: 'retrieve', arguments: JSON.stringify({ query: 'Annterra Pharma Q3 2026 QBR notes', strategy: 'grounding' }) },
      ],
      answer: [
        '**Yes: the Annterra renewal is at risk.** It renews within 90 days and meets two of the triggers [W1].',
        '',
        '- The renewal date, 28 February 2027, is within 90 days [W2].',
        '- Case CS-10482, about the late Caldenza deliveries in September and October, is an open P1 [W3].',
        '- No executive meeting for more than 60 days: the last was the Q3 QBR on 10 September 2026 [W4].',
        '',
        'Revenue at 85% of target is not a trigger: the threshold is 80% [W1].',
        '',
        'Sources',
        '- [W1] Plugin entry · At risk renewal',
        '- [W2] Plugin entry · Annterra Pharma account rules',
        '- [W3] Outlook · Late Caldenza deliveries Sept–Oct — service credit claim (CS-10482) · Aisha West · https://example.com/mail/service-credits',
        '- [W4] Document · Annterra Pharma - Q3 2026 QBR Notes · Daniella Booker · https://example.com/sites/ka-annterra-pharma/q3-qbr-notes',
        '',
        'Steps',
        '1. Work IQ discover: asked the Caldova Sales business plugin whether the Annterra renewal is at risk; it returned the at-risk renewal definition, the account rules, the Q3 QBR notes and the service credit thread.',
        '2. Work IQ retrieve: read the Q3 QBR notes.',
        '3. Followed the At risk renewal skill.',
      ].join('\n'),
    },
    without_iq: NO_TOOLS('whether the Annterra renewal is at risk'),
  },
  [credits]: {
    with_iq: {
      consent: 'work_iq',
      tools: [
        { server: 'work_iq', tool: 'discover', arguments: JSON.stringify({ intent: 'What did Aisha say about the service credits?' }) },
        {
          server: 'work_iq', tool: 'fetch',
          arguments: JSON.stringify({ entityUrls: ['/me/messages?$search="CS-10482"&$select=subject,from,receivedDateTime,webLink,body&$top=10'] }),
        },
      ],
      answer: [
        '**Aisha West claims €212,000 in service credits for 14 late Caldenza orders.** [W1]',
        '',
        '- She cites clause 11.4 for the orders delivered late from 3 September to 14 October, and asks for confirmation by the end of the month [W1].',
        '- Daisy Phillips replied that Caldova has validated €148,000; the other €64,000 is disputed, because those orders hit Annterra’s own receiving-dock closure on 9–14 October [W2].',
        '- Daisy added that a second carrier has run since 15 October, and November OTIF recovered to 97.9% [W2].',
        '',
        'Sources',
        '- [W1] Outlook · Late Caldenza deliveries Sept–Oct — service credit claim (CS-10482) · Aisha West · https://example.com/mail/service-credits',
        '- [W2] Outlook · RE: Late Caldenza deliveries Sept–Oct — service credit claim (CS-10482) · Daisy Phillips · https://example.com/mail/service-credits-reply',
        '',
        'Steps',
        '1. Work IQ discover: asked the Caldova Sales business plugin about the service credits; it returned the service credit thread.',
        '2. Work IQ fetch: read the thread; it holds Aisha West’s claim and Daisy Phillips’s reply.',
      ].join('\n'),
    },
    without_iq: NO_TOOLS('what Aisha said about the service credits'),
  },
  [regulation]: {
    with_iq: {
      tools: [
        { server: 'work_iq', tool: 'discover', arguments: JSON.stringify({ intent: 'Anything in EU pharma regulation worth mentioning to Annterra?' }) },
        {
          server: 'web_iq_public_context', tool: 'knowledge_base_retrieve',
          arguments: JSON.stringify({ queries: ['new EU pharmaceutical legislation security of supply for distributors'] }),
        },
      ],
      answer: [
        '**Public context, not company guidance: the new EU pharmaceutical legislation tightens security-of-supply and shortage rules.** [Web1]',
        '',
        '- It phases in over the next two years, with some supply rules earlier [Web1].',
        '- Worth raising with a distributor such as Annterra next to the delivery-performance discussion. Route any contract impact to Legal [Web1].',
        '',
        'Sources',
        '- [Web1] New EU pharmaceutical legislation: an overview · example.com · https://example.com/eu-pharmaceutical-legislation',
        '',
        'Steps',
        '1. Work IQ discover: asked the Caldova Sales business plugin; it pointed to public market context.',
        '2. Web IQ public context: searched public sources on the new EU pharmaceutical legislation, without any customer name; it returned one overview page.',
      ].join('\n'),
    },
    without_iq: NO_TOOLS('what EU pharma regulation would matter to Annterra'),
  },
}

const FALLBACK: Canned = {
  tools: [],
  answer: '**Mock mode has canned answers for the sample questions only.** Pick a sample question, or run `npm run dev` against a deployment to ask the live agents.',
}

function canned(question: string, variant: Variant): Canned {
  const key = question.trim().toLowerCase()
  const match = Object.keys(MOCK_ANSWERS).find((sample) => sample.toLowerCase() === key)
  return match ? MOCK_ANSWERS[match][variant] : FALLBACK
}

function randomHex(): string {
  return crypto.randomUUID().replaceAll('-', '')
}

function pause(ms: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve) => {
    const done = () => {
      clearTimeout(timer)
      signal.removeEventListener('abort', done)
      resolve()
    }
    const timer = setTimeout(done, ms)
    signal.addEventListener('abort', done, { once: true })
  })
}

export interface MockOptions {
  delayMs?: number
  log?: (record: TurnLog) => void
}

export function createMockClient(options: MockOptions = {}): AgentClient {
  const delayMs = options.delayMs ?? MOCK_DELAY_MS
  // The servers this mock user has "consented" to: a question that needs one asks for consent once.
  const consented = new Set<string>()
  const send: Send = async (question, _cid, signal, onTool): Promise<TurnOutcome> => {
    const reply = canned(question.text, question.variant)
    const ids = { responseId: `resp_mock_${randomHex()}`, conversationId: question.conversationId ?? `conv_mock_${randomHex()}` }
    if (reply.consent && !consented.has(reply.consent)) {
      await pause(delayMs, signal)
      consented.add(reply.consent)
      return { status: 'needs-consent', consentUrl: MOCK_CONSENT_URL, server: reply.consent, ...ids, toolCalls: [] }
    }
    const calls: ToolCall[] = []
    for (const [index, tool] of reply.tools.entries()) {
      const id = `mock_call_${index + 1}`
      const started = performance.now()
      onTool({ id, server: tool.server, tool: tool.tool, state: 'running' })
      await pause(delayMs, signal)
      const done: ToolCall = {
        id, server: tool.server, tool: tool.tool, state: 'completed', ms: Math.round(performance.now() - started), arguments: tool.arguments,
        ...(tool.output ? { output: tool.output } : {}),
      }
      calls.push(done)
      onTool(done)
    }
    await pause(delayMs / 2, signal)
    return { status: 'answered', text: reply.answer, ...ids, toolCalls: calls }
  }
  return {
    mode: 'mock',
    ask: (question, signal, onTool) => runTurn({ question, send, signal, onTool, log: options.log }),
  }
}
