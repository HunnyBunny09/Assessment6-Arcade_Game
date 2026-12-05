// The virtual pantry shelves. These are only SUGGESTIONS to click or drag into the basket: the player can still type
// any ingredient, and the kitchen service decides what is food. Every name here passes the same cleaning rule.
export interface Shelf { id: string; name: string; items: string[] }

export const SHELVES: Shelf[] = [
  { id: 'veg', name: 'Vegetables', items: ['spinach', 'carrot', 'tomato', 'onion', 'garlic', 'broccoli', 'potato', 'mushroom'] },
  { id: 'protein', name: 'Meat and fish', items: ['chicken', 'beef', 'pork', 'salmon', 'tuna', 'shrimp', 'sausage', 'bacon'] },
  { id: 'dairy', name: 'Dairy and eggs', items: ['eggs', 'milk', 'cheese', 'butter', 'yogurt', 'cream'] },
  { id: 'grain', name: 'Grains and bread', items: ['rice', 'pasta', 'bread', 'noodles', 'flour', 'oats', 'tortilla'] },
  { id: 'staple', name: 'Pantry staples', items: ['beans', 'lentils', 'tofu', 'peanut butter', 'olive oil', 'soy sauce', 'honey', 'chili'] },
]
