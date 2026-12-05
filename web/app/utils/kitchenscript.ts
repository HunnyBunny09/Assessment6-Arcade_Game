// SCRIPTED lines for the Fridge Wars cast while the player explores. They are written by the game's author and are
// NOT AI output; the page labels them "Scripted". Real AI output (the recipe, the nutrition tip, the critic's comment
// and improvement note) only ever comes from the kitchen service and is labelled as such.
import type { StationId } from './kitchenmap.ts'

export interface Talk { portrait: 'alex' | 'inspector' | 'chef' | 'nutritionist' | 'critic' | null; title: string; role: string; purpose: string; lines: string[] }
export interface Ctx { ingredients: number; allergies: number }

export const TALK: Record<StationId, Talk> = {
  host: { portrait: 'alex', title: 'Alex, your host', role: 'Host of the show', purpose: 'Alex runs the show. The host is part of the page, not an AI agent.',
    lines: ["Welcome to the Last Chance Kitchen, contestant! Take a look around.", "The fridge is over there. Fill your pantry and the crew gets to work.", "Walk up to anyone you like. They do not bite. Chef Gordon only criticises."] },
  board: { portrait: null, title: 'The challenge board', role: 'Rules of the show', purpose: 'The rules the kitchen service enforces.',
    lines: ['Read the rules, then head for the fridge.'] },
  fridge: { portrait: null, title: 'The fridge', role: 'Your pantry', purpose: 'Open it to fill your basket with up to 12 ingredients and name your allergies.',
    lines: ['The fridge hums. Time to see what you have got.'] },
  inspector: { portrait: 'inspector', title: 'Pantry Inspector', role: 'Checks whether ingredients are usable', purpose: 'Looks at every ingredient you submit and sorts it onto the accepted, rejected or set-aside tray.',
    lines: ['Is it food? That is the only question I ask.', 'Bring me something odd and it goes on the rejected tray. No exceptions.', 'And if it is on your allergy list, I set it aside. Safety first.'] },
  chef: { portrait: 'chef', title: 'Chef Marco', role: 'Creates the recipe', purpose: 'Turns your accepted ingredients into a recipe, then redoes it if the critic is not impressed.',
    lines: ["Let's make something incredible!", 'Give me a few leftovers and I will give you a masterpiece. Probably.', 'If Gordon sends it back, I will fix it. I have two more tries.'] },
  nutritionist: { portrait: 'nutritionist', title: 'Dr. Olivia', role: 'Reviews the nutrition', purpose: 'Reviews each recipe and adds a calorie count and a practical tip.',
    lines: ['Healthy food, smart choices.', 'Every dish passes my desk before it reaches the judge.', 'I count the calories per serving, then add one useful tip.'] },
  critic: { portrait: 'critic', title: 'Chef Gordon', role: 'Judges the finished dish', purpose: 'Tastes only the finished recipe and gives a score, a comment and what to improve. He never sees what you typed.',
    lines: ['Impress me if you can.', 'I only judge the finished dish. Flattery does nothing here.', 'Score high enough and your dish is served. If not, back to the stove.'] },
}

/** The line for the Nth visit (it cycles), nudged by what the player has done so far. */
export function lineFor(id: StationId, visit: number, ctx: Ctx): string {
  const lines = TALK[id].lines
  const base = lines[((visit % lines.length) + lines.length) % lines.length]!
  if (id === 'host' && visit > 0 && ctx.ingredients === 0) return 'Your basket is still empty, contestant. The fridge is waiting.'
  if (id === 'host' && ctx.ingredients > 0) return `${ctx.ingredients} ingredient${ctx.ingredients === 1 ? '' : 's'} in your basket already. Ready when you are!`
  if (id === 'inspector' && ctx.allergies > 0) return `You listed ${ctx.allergies} allerg${ctx.allergies === 1 ? 'y' : 'ies'}. I will keep an eye out, but the final check is the kitchen's own.`
  return base
}

// ---- scripted flavour lines while the game is running. They are the show's patter, NOT AI output and NOT results. ----
import type { CastId } from './cast.ts'
import { MAX_INGREDIENTS } from './kitchen.ts'

export function pantryLine(count: number): string {
  if (count === 0) return 'Fill the basket from the shelves. I will check every single item.'
  if (count >= MAX_INGREDIENTS) return `That is the limit: ${MAX_INGREDIENTS} ingredients. Send them over when you are ready.`
  return `${count} ingredient${count === 1 ? '' : 's'} so far. I will check each one.`
}

export interface Live { at: CastId; text: string }
export function liveLine(stage: 'inspect' | 'cook' | 'judge', attempt: number, usable: number): Live {
  if (stage === 'inspect') return { at: 'inspector', text: 'Is it food? Is it safe? Let me see every item.' }
  if (stage === 'judge') return { at: 'critic', text: attempt > 1 ? 'Second chance. This had better be better.' : 'Hmm. Let us see what you have made.' }
  if (attempt > 1) return { at: 'chef', text: `Back to the stove! Attempt ${attempt}. I heard the critic's note.` }
  return { at: 'chef', text: usable > 0 ? `${usable} ingredient${usable === 1 ? '' : 's'} on the board. Let us cook!` : 'Let us cook something incredible!' }
}
