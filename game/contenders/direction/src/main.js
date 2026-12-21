document.addEventListener('DOMContentLoaded', () => {
  const blocks = document.getElementById('blocks');
  const restartButton = document.getElementById('restart');
  const continueButton = document.getElementById('continue');

  const colors = ['red', 'blue', 'green', 'yellow', 'purple', 'orange'];
  let blockOrder = [];
  let currentBlock = null;

  function initGame() {
    blockOrder = shuffle(colors);
    blocks.innerHTML = '';
    blockOrder.forEach(color => {
      const block = document.createElement('div');
      block.className = `block ${color}`;
      block.addEventListener('click', () => pickBlock(block));
      blocks.appendChild(block);
    });
  }

  function pickBlock(block) {
    if (currentBlock) {
      currentBlock.classList.remove('picked');
    }
    currentBlock = block;
    currentBlock.classList.add('picked');
  }

  function rotateBlock() {
    if (currentBlock) {
      currentBlock.classList.remove(currentBlock.classList.item(1));
      const nextColor = blockOrder.indexOf(currentBlock.classList.item(1)) + 1;
      currentBlock.classList.add(blockOrder[nextColor % blockOrder.length]);
    }
  }

  function placeBlock() {
    if (currentBlock) {
      currentBlock.classList.remove('picked');
      const slot = document.createElement('div');
      slot.className = 'slot';
      blocks.appendChild(slot);
      currentBlock = null;
    }
  }

  function shuffle(array) {
    return array.sort(() => Math.random() - 0.5);
  }

  restartButton.addEventListener('click', initGame);
  continueButton.addEventListener('click', placeBlock);

  initGame();
});