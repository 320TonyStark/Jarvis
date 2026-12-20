document.addEventListener('DOMContentLoaded', () => {
    const game = new Game(document.getElementById('game'));
    game.start();
});

function Game(element) {
    this.element = element;
    this.score = 0;
}

Game.prototype.start = function() {
    this.element.innerHTML = '<p>Score: ' + this.score + '</p>';
    this.loop();
}

Game.prototype.loop = function() {
    setTimeout(() => {
        this.score++;
        this.element.innerHTML = '<p>Score: ' + this.score + '</p>';
        this.loop();
    }, 1000);
}