const game = document.getElementById('game');

const state = {
  player: {
    position: { x: 0, y: 0 },
    resources: { wood: 0, food: 0, gold: 0 }
  },
  world: []
};

function init() {
  // Initialize the game world
  for (let i = 0; i < 10; i++) {
    state.world.push({ x: i, y: 0, type: 'forest' });
  }
  // Initialize the player
  state.player.position = { x: 5, y: 0 };
  // Render the game
  render();
}

function render() {
  game.innerHTML = '';
  state.world.forEach(cell => {
    const cellElement = document.createElement('div');
    cellElement.className = `cell ${cell.type}`;
    game.appendChild(cellElement);
  });
}

function move(direction) {
  const { x, y } = state.player.position;
  switch (direction) {
    case 'up':
      state.player.position = { x, y: y - 1 };
      break;
    case 'down':
      state.player.position = { x, y: y + 1 };
      break;
    case 'left':
      state.player.position = { x: x - 1, y };
      break;
    case 'right':
      state.player.position = { x: x + 1, y };
      break;
  }
  render();
}

document.addEventListener('keydown', e => {
  switch (e.key) {
    case 'ArrowUp':
      move('up');
      break;
    case 'ArrowDown':
      move('down');
      break;
    case 'ArrowLeft':
      move('left');
      break;
    case 'ArrowRight':
      move('right');
      break;
  }
});

init();