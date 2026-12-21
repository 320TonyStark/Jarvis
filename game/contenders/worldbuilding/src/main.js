const canvas = document.getElementById('game-canvas');
const ctx = canvas.getContext('2d');
const restartButton = document.getElementById('restart-button');
const statusElement = document.getElementById('status');

const width = 800;
const height = 600;
canvas.width = width;
canvas.height = height;

let gameRunning = false;
let player = {
  x: 0,
  y: 0,
  width: 20,
  height: 20,
  color: 'blue'
};

function drawPlayer() {
  ctx.fillStyle = player.color;
  ctx.fillRect(player.x, player.y, player.width, player.height);
}

function update() {
  ctx.clearRect(0, 0, width, height);
  drawPlayer();
  statusElement.textContent = 'Player: ' + player.x + ', ' + player.y;
}

function handleInput(event) {
  switch (event.key) {
    case 'ArrowUp':
      player.y -= 5;
      break;
    case 'ArrowDown':
      player.y += 5;
      break;
    case 'ArrowLeft':
      player.x -= 5;
      break;
    case 'ArrowRight':
      player.x += 5;
      break;
  }
}

function startGame() {
  gameRunning = true;
  setInterval(update, 16);
}

restartButton.addEventListener('click', () => {
  player.x = 0;
  player.y = 0;
  startGame();
});

document.addEventListener('keydown', handleInput);

startGame();