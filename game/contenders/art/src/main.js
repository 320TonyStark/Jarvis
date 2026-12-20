const canvas = document.getElementById('game-canvas');
const ctx = canvas.getContext('2d');
canvas.width = 800;
canvas.height = 600;

let health = 100;
let score = 0;

function draw() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  // Draw game elements
}

function update() {
  // Update game logic
}

function gameLoop() {
  update();
  draw();
  requestAnimationFrame(gameLoop);
}

document.addEventListener('keydown', (e) => {
  // Handle player input
});

gameLoop();