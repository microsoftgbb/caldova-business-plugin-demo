// The sample questions for the fictional Caldova scenario: a seller at Caldova, a pharma supplier, asks about the
// Annterra Pharma account, which the agent answers from the Caldova Sales business plugin through Work IQ, with Web IQ
// for public context.
export interface Sample {
  question: string
  // Shown next to a sample that needs an IQ a deployment may leave off.
  note?: string
}

export const SAMPLES: readonly Sample[] = [
  { question: 'I have a meeting with Annterra Pharma next week. Help me prepare.' },
  { question: 'Annterra wants 8% off the renewal. What can I offer?' },
  { question: 'Is the Annterra renewal at risk? Why?' },
  { question: 'What did Aisha say about the service credits?' },
  { question: 'Anything in EU pharma regulation worth mentioning to Annterra?' },
]
