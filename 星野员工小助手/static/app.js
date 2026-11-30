const form = document.querySelector('.question-form');
const input = document.querySelector('#question');
const chat = document.querySelector('.chat');
const template = document.querySelector('#answer-template');
const setupCard = document.querySelector('#setup-card');

async function checkKnowledgeBase() {
  try {
    const response = await fetch('/api/status');
    const status = await response.json();
    setupCard.hidden = status.ready;
  } catch {
    // 服务未就绪时由提问请求显示连接错误。
  }
}

function addUserMessage(text) {
  const item = document.createElement('div');
  item.className = 'message user';
  item.textContent = text;
  chat.append(item);
}

function addAnswer(data) {
  const item = document.createElement('div');
  item.className = 'message assistant';
  item.textContent = data.answer;
  chat.append(item);
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const question = input.value.trim();
  if (!question) return;
  addUserMessage(question);
  input.value = '';
  input.disabled = true;
  try {
    const response = await fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
    });
    const data = await response.json();
    addAnswer({ answer: data.error || data.answer, sources: data.sources || [] });
  } catch {
    addAnswer({ answer: '暂时无法连接本地服务，请确认应用仍在运行。', sources: [] });
  } finally {
    input.disabled = false;
    input.focus();
    chat.scrollTop = chat.scrollHeight;
  }
});

checkKnowledgeBase();
