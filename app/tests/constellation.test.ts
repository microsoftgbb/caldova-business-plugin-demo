import assert from 'node:assert/strict'
import test from 'node:test'
import { NODES, activityText, nodeFor, tallyGroup } from '../src/constellation/nodes.ts'

const work = (tool: string, query?: object) => ({ server: 'work_iq', tool, ...(query ? { arguments: JSON.stringify(query) } : {}) })

test('each Work IQ call lights the source it reads, and Discover lights the plugin itself', () => {
  assert.equal(nodeFor(work('discover', { intent: 'prepare for a customer meeting', top: 10 })), 'core')
  assert.equal(nodeFor(work('fetch', { entityUrls: ['/me/messages/AAMkAGY1=?$select=subject,body'] })), 'mail')
  assert.equal(nodeFor(work('fetch', { entityUrls: ["/me/messages?$filter=internetMessageId eq '<a@b>'"] })), 'mail')
  assert.equal(nodeFor(work('fetch', { entityUrls: ["/me/events?$filter=iCalUId%20eq%20'0400'"] })), 'meetings')
  assert.equal(nodeFor(work('fetch', { entityUrls: ['/me?$select=displayName'] })), 'people')
  assert.equal(nodeFor(work('fetch', { entityUrls: ['/drives/b!x/items/01/content'] })), 'documents')
  assert.equal(nodeFor(work('retrieve', { query: 'Annterra account plan', strategy: 'grounding' })), 'documents')
  assert.equal(nodeFor({ server: 'web_iq_public_context', tool: 'knowledge_base_retrieve' }), 'web')
})

test("the plugin's skills light their own stars; the agent's guidance skills and unknown tools light the core", () => {
  assert.equal(nodeFor({ server: 'skill', tool: 'customer-meeting-prep' }), 'skill-meeting-prep')
  assert.equal(nodeFor({ server: 'skill', tool: 'annterra-account-rules' }), 'skill-account-rules')
  assert.equal(nodeFor({ server: 'skill', tool: 'business-plugins' }), 'core')
  assert.equal(nodeFor({ server: 'skill', tool: 'skill' }), 'core')
  assert.equal(nodeFor({ server: 'fabric_iq_ontology', tool: 'ask_ontology' }), 'core')
  assert.ok(NODES.every((node, index) => NODES.findIndex((other) => other.id === node.id) === index), 'node IDs are unique')
})

test('the rail tallies skills, Work IQ and Web IQ, and says what the agent is doing in plain words', () => {
  assert.deepEqual(['skill', 'work_iq', 'web_iq_public_context', 'fabric_iq_ontology'].map((server) => tallyGroup({ server })),
    ['skill', 'work', 'web', undefined])
  assert.equal(activityText({ ...work('discover'), state: 'running' }), 'Discovering the Caldova Sales plugin')
  assert.equal(activityText({ server: 'skill', tool: 'customer-meeting-prep', state: 'running' }), 'Loading Meeting prep')
  assert.equal(activityText({ server: 'skill', tool: 'customer-meeting-prep', state: 'completed' }), 'Following Meeting prep')
  assert.equal(activityText({ ...work('fetch', { entityUrls: ["/me/events?$filter=iCalUId eq '1'"] }), state: 'completed' }), 'Reading a meeting')
})
