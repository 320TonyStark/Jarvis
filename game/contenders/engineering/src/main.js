const gameContainer = document.getElementById('game');

const gameState = {
  location: 'forest',
  resources: { food: 0, wood: 0, stone: 0 },
  shelter: { health: 100 }
};

const locations = {
  forest: { events: ['encounter monster', 'find food'], resources: { food: 10, wood: 5 } },
  hill: { events: ['find shelter', 'encounter bandits'], resources: { stone: 20 } }
};

function renderGame() {
  gameContainer.innerHTML = `Location: ${gameState.location}<br>Resources: ${JSON.stringify(gameState.resources)}<br>Shelter Health: ${gameState.shelter.health}`;
}

function handleMove(direction) {
  const newLocation = locations[direction] || gameState.location;
  gameState.location = newLocation;
  gameState.resources = { ...gameState.resources, ...locations[newLocation].resources };
  renderGame();
}

function handleAction(action) {
  switch (action) {
    case 'gather':
      gameState.resources = { ...gameState.resources, ...locations[gameState.location].resources };
      break;
    case 'build':
      gameState.shelter.health += 10;
      break;
    default:
      break;
  }
  renderGame();
}

renderGame();

document.addEventListener('keydown', (e) => {
  switch (e.key) {
    case 'ArrowUp':
      handleMove('hill');
      break;
    case 'ArrowDown':
      handleMove('forest');
      break;
    case 'g':
      handleAction('gather');
      break;
    case 'b':
      handleAction('build');
      break;
    default:
      break;
  }
});