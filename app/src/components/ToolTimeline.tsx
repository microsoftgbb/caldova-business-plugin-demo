import { activity } from '../constellation/activity.ts'
import { nodeFor } from '../constellation/nodes.ts'
import { STATE_LABELS, duration } from '../labels.ts'
import { IQ_NAMES, SKILL_SERVER, iqOf, type ToolCall } from '../live/protocol.ts'

// The tool calls Foundry reported for one turn, and the skills the agent loaded, as they start and finish: each
// with what the agent asked and what came back.
export function ToolTimeline({ calls }: { calls: readonly ToolCall[] }) {
  return (
    <ol className="timeline" aria-label="Tool calls">
      {calls.map((call) => {
        const iq = iqOf(call.server)
        const skill = call.server === SKILL_SERVER
        // Pointing at a call lights the skill or source it used in the context rail.
        const point = () => activity.emit({ type: 'hover', node: nodeFor(call) })
        const leave = () => activity.emit({ type: 'hover' })
        return (
          <li
            key={call.id}
            className={`tool tool-${call.state} tool-${iq ?? (skill ? 'skill' : 'other')}`}
            onMouseEnter={point}
            onMouseLeave={leave}
            onFocus={point}
            onBlur={leave}
          >
            <span className="tool-icon" aria-hidden="true" />
            <span className={`iq-badge iq-${iq ?? (skill ? 'skill' : 'other')}`}>
              {iq ? IQ_NAMES[iq] : skill ? 'Skill' : call.server || 'Tool'}
            </span>
            <code className="tool-name">{call.tool}</code>
            <span className="tool-state">
              {STATE_LABELS[call.state]}
              {call.ms !== undefined && <> · <span className="tool-ms">{duration(call.ms)}</span></>}
            </span>
            {call.error && <p className="tool-error">{call.error}</p>}
            {call.arguments && (
              <details className="tool-args">
                <summary>Query</summary>
                <pre><code>{call.arguments}</code></pre>
              </details>
            )}
            {call.output && (
              <details className="tool-args tool-output">
                <summary>Response</summary>
                <pre><code>{call.output}</code></pre>
              </details>
            )}
          </li>
        )
      })}
    </ol>
  )
}
