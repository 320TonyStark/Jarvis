const forest = document.getElementById('forest');
const healthBar = document.getElementById('health-bar');
const artifactCounter = document.getElementById('artifact-counter');
let health = 100;
let artifacts = 0;

const createForest = () => {
  // Create forest elements
  for (let i = 0; i < 20; i++) {
    const tree = document.createElement('div');
    tree.classList.add('tree');
    forest.appendChild(tree);
  }
  for (let i = 0; i < 5; i++) {
    const goblin = document.createElement('div');
    goblin.classList.add('goblin');
    forest.appendChild(goblin);
  }
  for (let i = 0; i < 3; i++) {
    const artifact = document.createElement('div');
    artifact.classList.add('artifact');
    forest.appendChild(artifact);
  }
};

const updateHealthBar = () => {
  healthBar.style.width = `${health}%`;
};

const updateArtifactCounter = () => {
  artifactCounter.textContent = `Artifacts: ${artifacts}`;
};

const checkCollision = () => {
  // Check for collisions with goblins and artifacts
};

const gameLoop = () => {
  checkCollision();
  updateHealthBar();
  updateArtifactCounter();
  requestAnimationFrame(gameLoop);
};

const handleInput = (event) => {
  // Handle player input
};

document.addEventListener('DOMContentLoaded', () => {
  createForest();
  gameLoop();
  document.addEventListener('keydown', handleInput);
});