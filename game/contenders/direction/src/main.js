const canvas = document.getElementById('game-container');
const ctx = canvas.getContext('2d');

class Player {
  constructor() {
    this.x = 50;
    this.y = 50;
    this.width = 32;
    this.height = 32;
    this.color = 'blue';
  }

  draw() {
    ctx.fillStyle = this.color;
    ctx.fillRect(this.x, this.y, this.width, this.height);
  }
}

const player = new Player();

function gameLoop() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  player.draw();

  requestAnimationFrame(gameLoop);
}

gameLoop();