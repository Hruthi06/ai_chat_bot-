import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

const client = axios.create({
  baseURL: API_BASE,
  timeout: 45000,
});

client.interceptors.request.use((config) => {
  try {
    const token = localStorage.getItem('mathgenius_auth_token');
    if (token) {
      config.headers = config.headers || {};
      config.headers.Authorization = `Bearer ${token}`;
    }
  } catch {
    // ignore storage errors
  }
  return config;
});

export async function registerUser({ name, email, password }) {
  const { data } = await client.post('/api/auth/register', { name, email, password });
  return data;
}

export async function loginUser({ email, password }) {
  const { data } = await client.post('/api/auth/login', { email, password });
  return data;
}

export async function getCurrentUser() {
  const { data } = await client.get('/api/auth/me');
  return data;
}

export function extractApiError(err) {
  if (err?.response?.status === 405) {
    return 'Backend API URL is not configured (HTTP 405). Set VITE_API_BASE_URL to your Render backend URL and redeploy.';
  }
  if (err?.response?.data?.detail) {
    return typeof err.response.data.detail === 'string'
      ? err.response.data.detail
      : 'Request validation failed. Please check your input.';
  }
  if (err?.code === 'ECONNABORTED') {
    return 'The request timed out. Please try a simpler expression or retry.';
  }
  if (err?.message === 'Network Error' || !err?.response) {
    return 'Cannot reach the MathGenius AI backend server. Ensure FastAPI is running on port 8000.';
  }
  return 'An unexpected error occurred. Please try again.';
}

export async function getHealth() {
  const { data } = await client.get('/api/health');
  return data;
}

export async function sendChat({ message, history = [], learningMode = 'learning', domainMode = 'mixed' }) {
  const { data } = await client.post('/api/chat', {
    message,
    history: history.map((m) => ({ role: m.role, content: m.content })),
    learning_mode: learningMode,
    domain_mode: domainMode,
  });
  return data;
}

export async function solveMath(payload) {
  const { data } = await client.post('/api/solve', payload);
  return data;
}

export async function calculateExpression(expression) {
  const { data } = await client.post('/api/calculate', { expression });
  return data;
}

export async function generateGraph({ expressions, xMin = -10, xMax = 10, numPoints = 400 }) {
  const { data } = await client.post('/api/graph', {
    expressions,
    x_min: Number(xMin),
    x_max: Number(xMax),
    num_points: numPoints,
  });
  return data;
}

export async function uploadImageQuestion({ file, note = '', domainHint = 'mixed' }) {
  const form = new FormData();
  form.append('image', file);
  form.append('note', note);
  form.append('domain_hint', domainHint);
  const { data } = await client.post('/api/image-question', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

export async function generatePractice({ topic, difficulty, questionType }) {
  const { data } = await client.post('/api/practice', {
    topic,
    difficulty,
    question_type: questionType,
  });
  return data;
}

export async function checkPracticeAnswer({ question, correctAnswer, userAnswer, topic, questionType }) {
  const { data } = await client.post('/api/practice/check', {
    question,
    correct_answer: correctAnswer,
    user_answer: userAnswer,
    topic,
    question_type: questionType,
  });
  return data;
}

export async function solveReasoning({ question, category = 'auto', options = [], difficulty = 'intermediate', learningMode = 'learning' }) {
  const { data } = await client.post('/api/reasoning/solve', {
    question,
    category,
    options,
    difficulty,
    learning_mode: learningMode,
  });
  return data;
}

export async function getReasoningHint({ question, category = 'auto', options = [] }) {
  const { data } = await client.post('/api/reasoning/hint', {
    question,
    category,
    options,
  });
  return data;
}

export async function analyzeTruthTable({ expression, compareExpression = '', premises = [], conclusion = '' }) {
  const { data } = await client.post('/api/reasoning/truth-table', {
    expression,
    compare_expression: compareExpression || null,
    premises,
    conclusion: conclusion || null,
  });
  return data;
}

export async function analyzeSequence(terms) {
  const { data } = await client.post('/api/reasoning/sequence', { terms });
  return data;
}

export async function verifyAnswer({ problem, proposedAnswer, operation = 'auto', variable = 'x' }) {
  const { data } = await client.post('/api/verify', {
    problem,
    proposed_answer: proposedAnswer,
    operation,
    variable,
  });
  return data;
}
