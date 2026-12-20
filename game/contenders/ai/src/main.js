document.addEventListener('DOMContentLoaded', () => {
  const startButton = document.getElementById('start-button');
  const gameScreen = document.getElementById('game-screen');
  const startScreen = document.getElementById('start-screen');
  const interactButton = document.getElementById('interact-button');

  startButton.addEventListener('click', () => {
    startScreen.style.display = 'none';
    gameScreen.style.display = 'block';
  });

  interactButton.addEventListener('click', () => {
    // Logic for interacting with NPCs
    alert('Interacting with NPCs!');
  });
});