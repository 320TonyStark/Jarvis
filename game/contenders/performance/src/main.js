const canvas = document.getElementById('gameCanvas');
const ctx = canvas.getContext('2d');

const width = 800;
const height = 600;

let playerX = 50;
let playerY = 50;

function update() {
    ctx.clearRect(0, 0, width, height);
    // Player logic here
    ctx.fillStyle = 'blue';
    ctx.fillRect(playerX, playerY, 50, 50);
}

function render() {
    requestAnimationFrame(render);
    update();
}

render();