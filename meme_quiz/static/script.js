const screens = {
    start: document.getElementById('start-screen'),
    quiz: document.getElementById('quiz-screen'),
    result: document.getElementById('result-screen'),
};
const errorBox = document.getElementById('error');

let questions = [];
let answers = [];
let current = 0;

function show(name) {
    Object.entries(screens).forEach(([key, el]) => {
        el.hidden = key !== name;
    });
}

function showError(text) {
    errorBox.textContent = text;
    errorBox.hidden = false;
}

function renderQuestion() {
    const q = questions[current];
    document.getElementById('counter').textContent = `Запитання ${current + 1} з ${questions.length}`;
    document.getElementById('progress-bar').style.width = `${(current / questions.length) * 100}%`;
    document.getElementById('question').textContent = q.text;

    const box = document.getElementById('options');
    box.innerHTML = '';
    q.options.forEach((text, index) => {
        const btn = document.createElement('button');
        btn.className = 'option';
        btn.textContent = text;
        btn.addEventListener('click', () => choose(index));
        box.appendChild(btn);
    });
}

function choose(index) {
    answers.push(index);
    current += 1;
    if (current < questions.length) {
        renderQuestion();
    } else {
        sendAnswers();
    }
}

async function sendAnswers() {
    try {
        const response = await fetch('/api/result', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ answers }),
        });
        if (!response.ok) {
            throw new Error('Помилка сервера');
        }
        const data = await response.json();
        document.getElementById('result-img').src = data.image;
        document.getElementById('result-img').alt = data.name;
        document.getElementById('result-name').textContent = data.name;
        document.getElementById('result-desc').textContent = data.description;
        show('result');
    } catch (err) {
        showError('Не вдалося отримати результат. Спробуй ще раз.');
        show('start');
    }
}

async function startQuiz() {
    errorBox.hidden = true;
    try {
        const response = await fetch('/api/questions');
        questions = await response.json();
    } catch (err) {
        showError('Не вдалося завантажити запитання.');
        return;
    }
    answers = [];
    current = 0;
    show('quiz');
    renderQuestion();
}

document.getElementById('start-btn').addEventListener('click', startQuiz);
document.getElementById('restart-btn').addEventListener('click', startQuiz);
