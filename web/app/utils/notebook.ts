// The detective's notebook helpers: topic chips for the case files, question chips, and the hint helper.
// Everything here is worked out from what the game already shows the player. Nothing here reads or guesses the solution,
// and nothing here costs a question or a turn.
import { type MysteryGame, askedSuspectIds } from './mystery.ts'

export interface CaseTopic { label: string; query: string; heading: string }

// The case-file search matches the words of a question against the files, so a chip sends the file's own headline words.
// `heading` is the passage the search is expected to find first (checked by mystery/tests/test_web_topics.py).
export const CASE_TOPICS: CaseTopic[] = [
  { label: 'Time of death', query: 'time of death', heading: 'Time of death' },
  { label: 'Cause of death', query: 'cause of death', heading: 'Cause of death' },
  { label: 'Blood tests', query: 'blood tests', heading: 'Blood tests' },
  { label: 'Wounds not found', query: 'wounds that were not found', heading: 'Wounds that were not found' },
  { label: 'The fireplace poker', query: 'the fireplace poker', heading: 'The fireplace poker' },
  { label: 'Discovery of the body', query: 'discovery of the body', heading: 'Discovery of the body' },
  { label: 'People in the house', query: 'people in or near the house', heading: 'People in or near the house' },
  { label: 'Storm and doors', query: 'the storm and the doors', heading: 'The storm and the doors' },
  { label: 'Footwear', query: 'footwear in the house', heading: 'Footwear in the house' },
  { label: 'Ashford station', query: 'enquiry at Ashford station', heading: 'Enquiry at Ashford station' },
  { label: "Edmund's letter", query: "Lord Edmund's unsent letter to his solicitor", heading: 'Letter to his solicitor, dated Saturday' },
  { label: 'Where the letter was found', query: 'where the letter was found', heading: 'Where the letter was found' },
  { label: 'Lady Margaret says', query: 'statement of Lady Margaret Blackthorn', heading: 'Statement of Lady Margaret Blackthorn' },
  { label: 'Dr Crane says', query: 'statement of Dr Julian Crane', heading: 'Statement of Dr Julian Crane' },
  { label: 'Agnes Pike says', query: 'statement of Agnes Pike', heading: 'Statement of Agnes Pike' },
  { label: 'Rosalind says', query: 'statement of Rosalind Blackthorn', heading: 'Statement of Rosalind Blackthorn' },
  { label: 'Mr Hale says', query: 'statement of Mr Hale, taken in London', heading: 'Statement of Mr Hale, taken in London on Sunday' },
]

export const NO_FILES_MATCH = 'The case files say nothing about that.'

export const FILES_TIP = 'The files are searched by the words in them, so ask about a topic ("time of death", "footwear") rather than "who did it?".'

export const ASK_CHIPS = [
  'Where were you at ten past midnight?',
  'What was your relationship with Lord Edmund?',
  'Did you hear or see anything unusual tonight?',
  'Can anyone confirm where you were?',
  'Who do you think did this?',
  'Is there anything you have not told me?',
]
export const COMPARE_CHIPS = [
  'Where was each of you at ten past midnight?',
  'Do your stories about the evening agree?',
  'Which of you has the weaker alibi?',
]

/** Topics already looked up: the chip text is sent as the question, so it shows in the log as the player's own line. */
export function usedTopics(game: Pick<MysteryGame, 'history'>): Set<string> {
  const asked = new Set(game.history.filter((line) => line.who === 'you').map((line) => line.text))
  return new Set(CASE_TOPICS.filter((topic) => asked.has(topic.query)).map((topic) => topic.query))
}

export function lastFilesMissed(game: Pick<MysteryGame, 'history'>): boolean {
  const last = game.history[game.history.length - 1]
  return last?.who === 'files' && last.text.startsWith(NO_FILES_MATCH)
}

export type HintGo =
  | { tab: 'search'; room: string }
  | { tab: 'ask'; suspect: string }
  | { tab: 'files'; query: string }
  | { tab: 'compare' }
  | { tab: 'accuse' }

export interface Hint { id: string; text: string; go: HintGo }

/** Where to look next. It only points at things that have not been tried yet, in the order the case lists them. */
export function buildHints(game: MysteryGame): Hint[] {
  if (game.status !== 'playing') return []
  const hints: Hint[] = []
  for (const room of game.rooms) {
    if (!game.searched.includes(room.id)) {
      hints.push({ id: `room-${room.id}`, text: `You have not searched ${room.name} yet. Searching does not use up a question.`, go: { tab: 'search', room: room.id } })
    }
  }
  const asked = askedSuspectIds(game)
  for (const suspect of game.suspects) {
    if (!asked.has(suspect.id)) {
      hints.push({ id: `who-${suspect.id}`, text: `You have not questioned ${suspect.name} (${suspect.role.toLowerCase()}).`, go: { tab: 'ask', suspect: suspect.id } })
    }
  }
  const used = usedTopics(game)
  for (const topic of CASE_TOPICS.filter((t) => !used.has(t.query)).slice(0, 4)) {
    hints.push({ id: `topic-${topic.query}`, text: `The case files have a section on "${topic.label}". Reading the files does not use up a question.`, go: { tab: 'files', query: topic.query } })
  }
  if (!hints.length) {
    hints.push({ id: 'compare', text: 'You have covered every room and suspect. Compare two suspects whose stories touch, then decide.', go: { tab: 'compare' } })
    hints.push({ id: 'accuse', text: 'When the clues point one way, you are ready to accuse.', go: { tab: 'accuse' } })
  }
  return hints
}
