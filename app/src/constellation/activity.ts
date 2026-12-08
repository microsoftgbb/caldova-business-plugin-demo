// What the agents are doing, broadcast from the app's turns to the constellation rail. Nothing here leaves the browser.
import type { ToolCall } from '../live/protocol.ts'
import type { TurnResult, Variant } from '../live/types.ts'
import type { NodeId } from './nodes.ts'

export type ActivityEvent =
  | { type: 'start'; variant: Variant }
  | { type: 'tool'; variant: Variant; call: ToolCall }
  | { type: 'finish'; variant: Variant; status: TurnResult['status'] }
  // A tool call the user points at in a timeline, or none.
  | { type: 'hover'; node?: NodeId }

type Listener = (event: ActivityEvent) => void

const listeners = new Set<Listener>()

export const activity = {
  emit(event: ActivityEvent): void {
    for (const listener of listeners) listener(event)
  },
  subscribe(listener: Listener): () => void {
    listeners.add(listener)
    return () => {
      listeners.delete(listener)
    }
  },
}
