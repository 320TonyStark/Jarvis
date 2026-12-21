const canvas = document.getElementById('gameCanvas');
const ctx = canvas.getContext('2d');
canvas.width = 800;
canvas.height = 600;

const player = {
  x: 50,
  y: canvas.height - 100,
  width: 50,
  height: 50,
  color: 'blue',
  dx: 0,
  dy: 0,
  jumping: false
};

function drawPlayer() {
  ctx.fillStyle = player.color;
  ctx.fillRect(player.x, player.y, player.width, player.height);
}

function updatePlayer() {
  if (player.jumping) {
    player.dy -= 1;
  } else {
    player.dy += 1;
  }
  player.x += player.dx;
  player.y += player.dy;
  if (player.y + player.height > canvas.height) {
    player.y = canvas.height - player.height;
    player.jumping = false;
  }
}

function gameLoop() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  drawPlayer();
  updatePlayer();
  requestAnimationFrame(gameLoop);
}

document.addEventListener('keydown', (e) => {
  if (e.code === 'ArrowLeft') {
    player.dx = -5;
  } else if (e.code === 'ArrowRight') {
    player.dx = 5;
  } else if (e.code === 'Space') {
    if (!player.jumping) {
      player.jumping = true;
      player.dy = -10;
    }
  }
});
document.addEventListener('keyup', (e) => {
  if (e.code === 'ArrowLeft' || e.code === 'ArrowRight') {
    player.dx = 0;
  }
});

gameLoop();