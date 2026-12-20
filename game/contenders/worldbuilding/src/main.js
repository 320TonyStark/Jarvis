document.addEventListener('DOMContentLoaded', () => {
  const mazeContainer = document.getElementById('maze');
  const player = document.getElementById('player');
  const mazeSize = 10;
  let playerPosition = { x: 0, y: 0 };
  let treasures = [];

  const createMaze = () => {
    mazeContainer.innerHTML = '';
    for (let y = 0; y < mazeSize; y++) {
      for (let x = 0; x < mazeSize; x++) {
        const cell = document.createElement('div');
        cell.classList.add('cell');
        if (x === playerPosition.x && y === playerPosition.y) {
          cell.classList.add('player');
        }
        mazeContainer.appendChild(cell);
      }
    }

    // Add treasures randomly
    while (treasures.length < 5) {
      const x = Math.floor(Math.random() * mazeSize);
      const y = Math.floor(Math.random() * mazeSize);
      if (!treasures.some(t => t.x === x && t.y === y) && (x !== playerPosition.x || y !== playerPosition.y)) {
        treasures.push({ x, y });
      }
    }
  };

  const updateMaze = () => {
    const cells = document.querySelectorAll('.cell');
    cells.forEach((cell, index) => {
      const x = index % mazeSize;
      const y = Math.floor(index / mazeSize);
      cell.classList.remove('treasure');
      if (x === playerPosition.x && y === playerPosition.y) {
        cell.classList.add('player');
      } else {
        cell.classList.remove('player');
      }
      if (treasures.some(t => t.x === x && t.y === y)) {
        cell.classList.add('treasure');
      }
    });
  };

  const movePlayer = (direction) => {
    let newX = playerPosition.x;
    let newY = playerPosition.y;

    if (direction === 'ArrowUp' && newY > 0) {
      newY--;
    } else if (direction === 'ArrowDown' && newY < mazeSize - 1) {
      newY++;
    } else if (direction === 'ArrowLeft' && newX > 0) {
      newX--;
    } else if (direction === 'ArrowRight' && newX < mazeSize - 1) {
      newX++;
    }

    playerPosition = { x: newX, y: newY };
    updateMaze();

    // Check for treasures
    const foundTreasure = treasures.find(t => t.x === newX && t.y === newY);
    if (foundTreasure) {
      treasures = treasures.filter(t => t !== foundTreasure);
      alert('Treasure found! ' + (treasures.length === 0 ? 'You win!' : ''));
    }
  };

  document.addEventListener('keydown', (e) => {
    movePlayer(e.key);
  });

  createMaze();
  updateMaze();
});