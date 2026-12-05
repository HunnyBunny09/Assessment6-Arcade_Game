// What the picker and the game pages show about each game. The gateway decides every rule and score.
export type GameSlug = 'mystery' | 'kitchen' | 'quiz'

export interface GameInfo {
  slug: GameSlug
  title: string
  tagline: string
  /** the small category label on the cabinet */
  badge: string
  /** the rules in one line */
  rule: string
  framework: string
  theme: string
}

export const GAME_LIST: GameInfo[] = [
  {
    slug: 'mystery',
    title: 'Midnight Mansion',
    tagline: 'Solve the crime before dawn.',
    badge: 'Mystery / Detective',
    rule: 'You get 12 questions. Grill the suspects, search the rooms, then name the killer and the weapon.',
    framework: 'LangChain + LangGraph',
    theme: 'theme-mystery',
  },
  {
    slug: 'kitchen',
    title: 'Fridge Wars',
    tagline: 'Cook something great from leftovers.',
    badge: 'Culinary Chaos',
    rule: 'Tell the crew what is in your fridge and what to avoid. They cook, and a critic scores the dish.',
    framework: 'CrewAI',
    theme: 'theme-kitchen',
  },
  {
    slug: 'quiz',
    title: 'Quiz Showdown',
    tagline: 'Beat the clock.',
    badge: 'Trivia Arena',
    rule: 'Answer against the clock. The server keeps the time and the score, so there is no cheating.',
    framework: 'Google ADK',
    theme: 'theme-quiz',
  },
]

export function gameInfo(slug: unknown): GameInfo | undefined {
  return GAME_LIST.find((game) => game.slug === slug)
}
