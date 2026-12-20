document.addEventListener('DOMContentLoaded', () => {
  const gameContainer = document.getElementById('game-container');
  const hud = document.getElementById('hud');

  // Game state
  let player = { x: 0, y: 0, health: 100, resources: 0 };
  let NPCs = [];

  // Initialize game
  function initGame() {
    generateWorld();
    createPlayer();
    createNPCs();
  }

  // Generate world
  function generateWorld() {
    // Simple grid
    for (let y = 0; y < 10; y++) {
      for (let x = 0; x < 10; x++) {
        const cell = document.createElement('div');
        cell.classList.add('cell');
        gameContainer.appendChild(cell);
      }
    }
  }

  // Create player
  function createPlayer() {
    const playerElement = document.createElement('div');
    playerElement.classList.add('player');
    playerElement.style.transform = `translate(${player.x * 50}px, ${player.y * 50}px)`;
    gameContainer.appendChild(playerElement);
  }

  // Create NPCs
  function createNPCs() {
    for (let i = 0; i < 5; i++) {
      const npc = { x: Math.floor(Math.random() * 10), y: Math.floor(Math.random() * 10) };
      NPCs.push(npc);
      const npcElement = document.createElement('div');
      npcElement.classList.add('npc');
      npcElement.style.transform = `translate(${npc.x * 50}px, ${npc.y * 50}px)`;
      gameContainer.appendChild(npcElement);
    }
  }

  // Game loop
  function gameLoop() {
    // Player movement
    document.addEventListener('keydown', (e) => {
      switch (e.key) {
        case 'ArrowUp':
          player.y--;
          break;
        case 'ArrowDown':
          player.y++;
          break;
        case 'ArrowLeft':
          player.x--;
          break;
        case 'ArrowRight':
          player.x++;
          break;
      }
      playerElement.style.transform = `translate(${player.x * 50}px, ${player.y * 50}px)`;
    });

    requestAnimationFrame(gameLoop);
  }

  // Initialize and start game loop
  initGame();
  gameLoop();
});