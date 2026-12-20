document.addEventListener('DOMContentLoaded', () => {
  const resources = document.getElementById('resources');
  const population = document.getElementById('population');
  const buildButton = document.getElementById('build-button');
  const tradeButton = document.getElementById('trade-button');

  let resourceCount = 100;
  let populationCount = 10;

  function updateDisplay() {
    resources.textContent = `Resources: ${resourceCount}`;
    population.textContent = `Population: ${populationCount}`;
  }

  buildButton.addEventListener('click', () => {
    if (resourceCount >= 50) {
      resourceCount -= 50;
      populationCount += 1;
      updateDisplay();
    }
  });

  tradeButton.addEventListener('click', () => {
    if (resourceCount >= 20) {
      resourceCount -= 20;
      resourceCount += 10;
      updateDisplay();
    }
  });

  updateDisplay();
});