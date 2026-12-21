const canvas = document.getElementById('gameCanvas');
const ctx = canvas.getContext('2d');
canvas.width = 800;
canvas.height = 600;

const mazeSize = 20;
let maze = [];
let player = { x: 1, y: 1, size: 20, color: 'blue' };
let score = 0;
let debugMode = false;

function generateMaze() {
  maze = Array.from({ length: mazeSize }, () => Array(mazeSize).fill(0));
  maze[1][1] = 1; // Start point
  maze[mazeSize - 2][mazeSize - 2] = 2; // End point
  // Add treasures, traps, and secret rooms
}

function drawMaze() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  maze.forEach((row, y) => {
    row.forEach((cell, x) => {
      switch (cell) {
        case 1:
          ctx.fillStyle = 'white';
          break;
        case 2:
          ctx.fillStyle = 'green';
          break;
        case 3:
          ctx.fillStyle = 'gold';
          break;
        case 4:
          ctx.fillStyle = 'red';
          break;
        case 5:
          ctx.fillStyle = 'purple';
          break;
        default:
          ctx.fillStyle = 'black';
          break;
      }
      ctx.fillRect(x * player.size, y * player.size, player.size, player.size);
    });
  });
}

function drawPlayer() {
  ctx.fillStyle = player.color;
  ctx.fillRect(player.x * player.size, player.y * player.size, player.size, player.size);
}

function updateGame() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  drawMaze();
  drawPlayer();
}

function handleInput(event) {
  if (event.key === 'ArrowUp' && maze[player.y - 1][player.x] !== 0) player.y--;
  if (event.key === 'ArrowDown' && maze[player.y + 1][player.x] !== 0) player.y++;
  if (event.key === 'ArrowLeft' && maze[player.y][player.x - 1] !== 0) player.x--;
  if (event.key === 'ArrowRight' && maze[player.y][player.x + 1] !== 0) player.x++;
  if (event.key === ' ') debugMode = !debugMode;
  updateGame();
}

document.addEventListener('keydown', handleInput);
generateMaze();
updateGame();