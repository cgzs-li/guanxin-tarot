const button = document.querySelector('#draw-button');
const result = document.querySelector('#result');
const status = document.querySelector('#status');
const image = document.querySelector('#card-image');
const name = document.querySelector('#card-name');
const meaning = document.querySelector('#card-meaning');
const question = document.querySelector('#card-question');
let deck;
let previous = -1;

button.disabled = false;

button.addEventListener('click', async () => {
  button.disabled = true;
  status.textContent = '';

  try {
    if (!deck) {
      status.textContent = 'Preparing the deck…';
      const response = await fetch('/en/deck.json');
      if (!response.ok) throw new Error('Deck unavailable');
      const cards = await response.json();
      if (cards.length !== 78) throw new Error('Incomplete deck');
      deck = cards;
    }

    const available = deck.filter((_, index) => index !== previous);
    const random = crypto.getRandomValues(new Uint32Array(1))[0] / 2 ** 32;
    const card = available[Math.floor(random * available.length)];
    previous = deck.indexOf(card);
    name.textContent = card.name;
    meaning.textContent = card.meaning;
    question.textContent = card.question;
    image.src = card.image;
    image.alt = card.name + ' tarot card, illustrated by Pamela Colman Smith';
    result.hidden = false;
    status.textContent = 'You drew ' + card.name + '.';
    button.textContent = 'Draw another card';
  } catch {
    status.textContent = 'The deck could not load. Try turning over a card again.';
  } finally {
    button.disabled = false;
  }
});
