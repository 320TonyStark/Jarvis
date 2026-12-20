const gameContainer = document.getElementById('game-container');
const resourceBar = document.getElementById('resource-bar');
const foodElement = document.getElementById('food');
const woodElement = document.getElementById('wood');
const tradeButton = document.getElementById('trade-button');
const buildButton = document.getElementById('build-button');
const saveButton = document.getElementById('save-button');
const loadButton = document.getElementById('load-button');

let food = 0;
let wood = 0;

function updateResources() {
  foodElement.textContent = `Food: ${food}`;
  woodElement.textContent = `Wood: ${wood}`;
}

function trade() {
  // Simple trade mechanism
  food += 1;
  wood += 1;
  updateResources();
}

function build() {
  // Simple build mechanism
  food -= 1;
  wood -= 1;
  updateResources();
}

function saveGame() {
  localStorage.setItem('gameData', JSON.stringify({ food, wood }));
  alert('Game saved!');
}

function loadGame() {
  const savedData = localStorage.getItem('gameData');
  if (savedData) {
    const data = JSON.parse(savedData);
    food = data.food;
    wood = data.wood;
    updateResources();
    alert('Game loaded!');
  } else {
    alert('No saved game found!');
  }
}

tradeButton.addEventListener('click', trade);
buildButton.addEventListener('click', build);
saveButton.addEventListener('click', saveGame);
loadButton.addEventListener('click', loadGame);

updateResources();