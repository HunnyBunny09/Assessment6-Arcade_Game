// Scripted studio lines. They are written in advance (not by the AI) and the stage labels them "Scripted line".
// Real AI words (the contestants' reasons and the host's line after a round) come only from the quiz service.
import type { SpotId } from './studiomap.ts'

export type Phase = 'before' | 'question' | 'after'
export interface Talk { title: string; role: string; purpose: string; lines: Record<Phase, string[]> }

export const TALK: Record<SpotId, Talk> = {
  host: {
    title: 'Max Spotlight', role: 'Your host', purpose: 'Starts the show, reads the rules and keeps the time.',
    lines: {
      before: ['Welcome to Quiz Showdown! Pick a topic, take your place and let the lights do the rest.', 'Rules are simple: one question, four podiums, and the studio clock is the only clock that counts.', 'Click any contestant to meet them. Then press Start quiz.'],
      question: ['Place your token on a podium, then lock it in. Until you lock, you can change your mind.', 'Remember: the studio clock is the real clock. I just announce it!', 'Studying is free. Pin or strike options as much as you like. It does not cost a point.'],
      after: ['What a round! The contestants will tell you what they were thinking.', 'Take a breath, check the scoreboard, then call the next round when you are ready.'],
    },
  },
  board: {
    title: 'Question board', role: 'The question', purpose: 'Shows the studio\'s question. Zoom and highlight words to study it.',
    lines: { before: ['The question appears here once the show starts.'], question: ['Zoom in or highlight words to read closely. The studio only gives you the question text, so there are no hidden clues.'], after: ['The round is over. The board shows the question and the correct answer.'] },
  },
  scoreboard: {
    title: 'Scoreboard', role: 'The standings', purpose: 'Real points from the studio, round by round.',
    lines: { before: ['Everyone starts on zero. Ten points for each right answer.'], question: ['Points only change when a round closes.'], after: ['These are the studio\'s real numbers.'] },
  },
  rookie: {
    title: 'Rookie', role: 'Beginner level', purpose: 'The eager first-timer: quick, nervous, sometimes lucky.',
    lines: { before: ['Hi! I am Rookie. I have never done this before. Okay, maybe once. Do not tell anyone.', 'I just go with my gut. Sometimes it is right!'], question: ['Eek, the clock! I am not looking. Okay I am looking.'], after: ['Was that right? Please say that was right.'] },
  },
  professor: {
    title: 'Professor', role: 'Expert level', purpose: 'The careful expert: reads every option before choosing.',
    lines: { before: ['Good evening. I shall consider each option on its merits.', 'Careful reasoning beats speed. Usually.'], question: ['Hmm. Interesting. Let us not rush.'], after: ['The reasoning, you will find, was sound. Mostly.'] },
  },
  joker: {
    title: 'Joker', role: 'Wild card', purpose: 'The comedian: unpredictable, here to entertain.',
    lines: { before: ['Why did the contestant cross the stage? To get to the right answer side!', 'I am here for the fun. And maybe the points.'], question: ['No pressure. I just work well under a spotlight. And a sweat.'], after: ['Win or lose, I am the funny one.'] },
  },
}

export function lineFor(id: SpotId, phase: Phase, visit: number): string {
  const pool = TALK[id].lines[phase]
  return pool[((visit % pool.length) + pool.length) % pool.length]!
}

/** What the host announces while the studio works (scripted). */
export function hostCue(kind: 'start' | 'question' | 'locked' | 'timeup' | 'next', round = 1, rounds = 5, topic = ''): string {
  if (kind === 'start') return `Round ${round} of ${rounds}. Today's topic: ${topic || 'a surprise'}.`
  if (kind === 'question') return round >= rounds ? 'This is the Final Showdown. Everything is on the line!' : `Round ${round} of ${rounds}. Take your place!`
  if (kind === 'locked') return 'Locked in! Now the panel answers. Drum roll, please…'
  if (kind === 'timeup') return 'Time is up! The studio clock has the final word.'
  return 'Writing the next question…'
}
