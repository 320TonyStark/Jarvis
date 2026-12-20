const canvas = document.getElementById('game-canvas');
const ctx = canvas.getContext('2d');
canvas.width = 800;
canvas.height = 600;

let score = 0;
let player = {
  x: 100,
  y: 100,
  width: 20,
  height: 20,
  color: 'green'
};

function drawPlayer() {
  ctx.fillStyle = player.color;
  ctx.fillRect(player.x, player.y, player.width, player.height);
}

function update() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  drawPlayer();
}

setInterval(update, 16);

window.addEventListener('keydown', (e) => {
  switch (e.key) {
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
});