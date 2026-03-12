const state = {
  allQuestions: [],
  queue: [],
  currentIndex: 0,
  correctCount: 0,
  desiredCount: 10,
};

const yearSelect = document.querySelector("#year-select");
const startButton = document.querySelector("#start-button");
const countButtons = [...document.querySelectorAll(".count-button")];
const metaList = document.querySelector("#meta-list");
const progressLabel = document.querySelector("#progress-label");
const scoreLabel = document.querySelector("#score-label");
const progressBar = document.querySelector("#progress-bar");
const questionCard = document.querySelector("#question-card");
const emptyState = document.querySelector("#empty-state");
const questionState = document.querySelector("#question-state");
const badgeYear = document.querySelector("#badge-year");
const badgeLevel = document.querySelector("#badge-level");
const badgeSection = document.querySelector("#badge-section");
const promptImage = document.querySelector("#prompt-image");
const choiceList = document.querySelector("#choice-list");
const feedback = document.querySelector("#feedback");
const nextButton = document.querySelector("#next-button");

async function loadQuestions() {
  const [questionsResponse] = await Promise.all([fetch("./data/questions.json")]);
  state.allQuestions = await questionsResponse.json();
  renderMeta();
}

function renderMeta() {
  const grouped = state.allQuestions.reduce((map, item) => {
    const key = `${item.year} / ${item.level}`;
    map.set(key, (map.get(key) ?? 0) + 1);
    return map;
  }, new Map());

  metaList.innerHTML = "";
  [...grouped.entries()].forEach(([label, count]) => {
    const li = document.createElement("li");
    li.textContent = `${label}: ${count}問`;
    metaList.append(li);
  });
}

function stableShuffle(items, seedKey) {
  const seed = [...seedKey].reduce((sum, char) => sum + char.charCodeAt(0), 0);
  return [...items]
    .map((item, index) => ({
      item,
      weight: Math.sin(seed + index * 999) * 10000,
    }))
    .sort((a, b) => a.weight - b.weight)
    .map(({ item }) => item);
}

function startQuiz() {
  const selectedYear = yearSelect.value;
  const filtered = state.allQuestions.filter((item) => {
    return selectedYear === "all" ? true : item.year === selectedYear;
  });

  if (filtered.length < state.desiredCount) {
    window.alert(`選択条件では ${state.desiredCount} 問を用意できません。`);
    return;
  }

  const seed = `${selectedYear}:${state.desiredCount}:${filtered.length}`;
  state.queue = stableShuffle(filtered, seed).slice(0, state.desiredCount);
  state.currentIndex = 0;
  state.correctCount = 0;

  emptyState.hidden = true;
  questionState.hidden = false;
  questionCard.classList.remove("is-empty");
  renderQuestion();
}

function renderQuestion() {
  const question = state.queue[state.currentIndex];
  const progress = state.queue.length ? ((state.currentIndex) / state.queue.length) * 100 : 0;

  progressLabel.textContent = `${state.currentIndex + 1} / ${state.queue.length}`;
  scoreLabel.textContent = `正解 ${state.correctCount}`;
  progressBar.style.width = `${progress}%`;

  badgeYear.textContent = question.year;
  badgeLevel.textContent = question.level;
  badgeSection.textContent = `${question.sectionLabel} ${question.number}番`;
  promptImage.src = question.promptImage;
  promptImage.alt = `${question.examLabel} ${question.sectionLabel} ${question.number}番の問題`;

  feedback.hidden = true;
  feedback.textContent = "";
  feedback.className = "feedback";
  nextButton.hidden = true;

  choiceList.innerHTML = "";
  question.choices.forEach((choice) => {
    const button = document.createElement("button");
    button.className = "choice-button";
    button.type = "button";
    button.textContent = choice;
    button.addEventListener("click", () => submitAnswer(choice, button));
    choiceList.append(button);
  });
}

function submitAnswer(choice, selectedButton) {
  const question = state.queue[state.currentIndex];
  const correct = choice === question.answer;
  if (correct) {
    state.correctCount += 1;
  }

  [...choiceList.children].forEach((button) => {
    button.disabled = true;
    if (button.textContent === question.answer) {
      button.classList.add("is-correct");
    } else if (button === selectedButton) {
      button.classList.add("is-wrong");
    }
  });

  scoreLabel.textContent = `正解 ${state.correctCount}`;
  feedback.hidden = false;
  feedback.classList.add(correct ? "is-correct" : "is-wrong");
  feedback.textContent = correct
    ? `正解です。答えは「${question.answer}」です。`
    : `不正解です。正解は「${question.answer}」です。`;

  if (state.currentIndex === state.queue.length - 1) {
    progressBar.style.width = "100%";
    nextButton.textContent = `結果を見る`;
  } else {
    nextButton.textContent = "次の問題へ";
  }
  nextButton.hidden = false;
}

function showResult() {
  questionState.hidden = false;
  choiceList.innerHTML = "";
  progressLabel.textContent = "終了";
  scoreLabel.textContent = `${state.correctCount} / ${state.queue.length}`;
  progressBar.style.width = "100%";

  feedback.hidden = false;
  feedback.className = "feedback is-correct";
  feedback.textContent = `演習終了。${state.correctCount} / ${state.queue.length} 問正解でした。`;

  const question = state.queue[state.currentIndex];
  badgeYear.textContent = question.year;
  badgeLevel.textContent = question.level;
  badgeSection.textContent = "結果";
  nextButton.textContent = "同じ条件でやり直す";
  nextButton.hidden = false;
}

nextButton.addEventListener("click", () => {
  if (state.currentIndex === state.queue.length - 1 && nextButton.textContent === "結果を見る") {
    showResult();
    nextButton.textContent = "同じ条件でやり直す";
    return;
  }

  if (nextButton.textContent === "同じ条件でやり直す") {
    startQuiz();
    return;
  }

  state.currentIndex += 1;
  renderQuestion();
});

countButtons.forEach((button) => {
  button.addEventListener("click", () => {
    countButtons.forEach((item) => item.classList.remove("is-active"));
    button.classList.add("is-active");
    state.desiredCount = Number(button.dataset.count);
  });
});

startButton.addEventListener("click", startQuiz);

loadQuestions().catch((error) => {
  metaList.innerHTML = `<li>読込に失敗しました: ${error.message}</li>`;
});
