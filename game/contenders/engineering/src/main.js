const canvas = document.getElementById('gameCanvas');
const ctx = canvas.getContext('2d');
canvas.width = 800;
canvas.height = 600;

const craft = {
  x: canvas.width / 2,
  y: canvas.height / 2,
  width: 50,
  height: 50,
  speed: 5,
  fuel: 100,
  artifacts: []
};

const obstacles = [];

function createObstacle() {
  const x = Math.random() * (canvas.width - 50);
  const y = Math.random() * (canvas.height - 50);
  obstacles.push({ x, y, width: 50, height: 50 });
}

function createArtifact() {
  const x = Math.random() * (canvas.width - 50);
  const y = Math.random() * (canvas.height - 50);
  const effects = ['speed', 'appearance'];
  const effect = effects[Math.floor(Math.random() * effects.length)];
  artifacts.push({ x, y, width: 50, height: 50, effect });
}

function update() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = 'blue';
  ctx.fillRect(craft.x, craft.y, craft.width, craft.height);
  obstacles.forEach(obstacle => {
    ctx.fillStyle = 'red';
    ctx.fillRect(obstacle.x, obstacle.y, obstacle.width, obstacle.height);
  });
  artifacts.forEach(artifact => {
    ctx.fillStyle = 'green';
    ctx.fillRect(artifact.x, artifact.y, artifact.width, artifact.height);
  });
  craft.fuel--;
  if (craft.fuel <= 0) {
    alert('Game Over!');
    resetGame();
  }
  requestAnimationFrame(update);
}

function resetGame() {
  craft.x = canvas.width / 2;
  craft.y = canvas.height / 2;
  craft.fuel = 100;
  obstacles.length = 0;
  artifacts.length = 0;
}

document.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowLeft') {
    craft.x -= craft.speed;
  } else if (e.key === 'ArrowRight') {
    craft.x += craft.speed;
  } else if (e.key === 'ArrowUp') {
    craft.y -= craft.speed;
  }
});

setInterval(createObstacle, 2000);
setInterval(createArtifact, 3000);

update();