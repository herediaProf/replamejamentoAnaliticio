// src/services/api.js
const API_URL = 'http://127.0.0.1:8000/api';

export const getResumoBimestre = async () => {
  const response = await fetch(`${API_URL}/desempenhos/resumo_bimestre/`);
  if (!response.ok) throw new Error('Erro ao buscar resumo do bimestre');
  return response.json();
};

export const getAlunos = async () => {
  const response = await fetch(`${API_URL}/alunos/`);
  if (!response.ok) throw new Error('Erro ao buscar alunos');
  return response.json();
};

export const getComponentes = async () => {
  const response = await fetch(`${API_URL}/componentes/`);
  if (!response.ok) throw new Error('Erro ao buscar componentes');
  return response.json();
};