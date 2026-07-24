import React, { useState, useEffect } from 'react';
import {
  Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  BarChart, Bar, XAxis, YAxis, Tooltip, Legend, ResponsiveContainer
} from 'recharts';
import { User, Search, AlertTriangle, BookOpen, Users, ExternalLink, FileText } from 'lucide-react';

const API_BASE = 'http://127.0.0.1:8000/api';

export default function App() {
  const [alunos, setAlunos] = useState([]);
  const [alunoSelecionado, setAlunoSelecionado] = useState(null);
  const [analyticsAluno, setAnalyticsAluno] = useState(null);
  const [componentes, setComponentes] = useState([]);
  const [filtroDisciplina, setFiltroDisciplina] = useState('TODAS');
  const [buscaAluno, setBuscaAluno] = useState('');
  const [carregando, setCarregando] = useState(false);

  // 1. Carregar lista de alunos e componentes
  useEffect(() => {
    fetch(`${API_BASE}/alunos/`)
      .then((res) => res.json())
      .then((data) => {
        const lista = Array.isArray(data) ? data : (data.results || []);
        setAlunos(lista);
        if (lista.length > 0) {
          selecionarAluno(lista[0]);
        }
      })
      .catch((err) => console.error('Erro ao carregar alunos:', err));

    fetch(`${API_BASE}/componentes/`)
      .then((res) => res.json())
      .then((data) => {
        const listaComp = Array.isArray(data) ? data : (data.results || []);
        setComponentes(listaComp);
      })
      .catch((err) => console.error('Erro ao carregar componentes:', err));
  }, []);

  // 2. Carregar o Analytics do aluno
  const selecionarAluno = (aluno) => {
    setAlunoSelecionado(aluno);
    setCarregando(true);
    fetch(`${API_BASE}/alunos/${aluno.id}/analytics/`)
      .then((res) => res.json())
      .then((data) => {
        setAnalyticsAluno(data);
        setCarregando(false);
      })
      .catch((err) => {
        console.error('Erro ao carregar analytics do aluno:', err);
        setCarregando(false);
      });
  };

  const alunosFiltrados = alunos.filter((a) =>
    a.nome.toLowerCase().includes(buscaAluno.toLowerCase()) ||
    (a.ra && a.ra.toLowerCase().includes(buscaAluno.toLowerCase()))
  );

  const dadosRadarExibicao = analyticsAluno?.radar
    ? analyticsAluno.radar.filter((item) =>
        filtroDisciplina === 'TODAS'
          ? true
          : item.disciplina.includes(filtroDisciplina) || item.codigo === filtroDisciplina
      )
    : [];

  return (
    <div className="flex flex-row h-screen w-screen bg-slate-950 text-slate-100 font-sans overflow-hidden">
      
      {/* 📌 PAINEL LATERAL: LISTA DE ALUNOS (LARGURA FIXA E SCROLL VERTICAL) */}
      <aside className="w-80 shrink-0 bg-slate-900 border-r border-slate-800 flex flex-col h-full overflow-hidden">
        {/* Cabeçalho da Sidebar */}
        <div className="p-4 border-b border-slate-800 shrink-0">
          <div className="flex items-center gap-2 mb-3">
            <Users className="text-blue-400 w-5 h-5" />
            <h2 className="text-sm font-bold text-slate-200">Alunos ({alunos.length})</h2>
          </div>
          <div className="relative">
            <Search className="absolute left-3 top-2.5 text-slate-500 w-4 h-4" />
            <input
              type="text"
              placeholder="Buscar por nome ou RA..."
              value={buscaAluno}
              onChange={(e) => setBuscaAluno(e.target.value)}
              className="w-full bg-slate-950 border border-slate-800 rounded-lg pl-9 pr-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-blue-500 transition"
            />
          </div>
        </div>

        {/* Lista Vertical de Alunos */}
        <div className="flex-1 overflow-y-auto p-2 flex flex-col gap-1">
          {alunosFiltrados.length > 0 ? (
            alunosFiltrados.map((aluno) => {
              const isSelected = alunoSelecionado?.id === aluno.id;
              return (
                <button
                  key={aluno.id}
                  onClick={() => selecionarAluno(aluno)}
                  className={`w-full text-left px-3 py-2.5 rounded-lg text-xs transition-all flex justify-between items-center shrink-0 ${
                    isSelected
                      ? 'bg-blue-600 font-semibold text-white shadow-lg shadow-blue-900/40'
                      : 'hover:bg-slate-800/60 text-slate-400 hover:text-slate-200'
                  }`}
                >
                  <div className="truncate pr-2">
                    <p className="truncate font-medium">{aluno.nome}</p>
                    <p className="text-[10px] opacity-70">RA: {aluno.ra || 'N/I'}</p>
                  </div>
                  {isSelected && <div className="w-2 h-2 rounded-full bg-emerald-400 shrink-0"></div>}
                </button>
              );
            })
          ) : (
            <p className="text-center text-xs text-slate-500 py-4">Nenhum aluno encontrado</p>
          )}
        </div>
      </aside>

      {/* 📌 ÁREA DE CONTEÚDO PRINCIPAL (OCUPA O RESTANTE DA TELA) */}
      <main className="flex-1 h-full overflow-y-auto p-6 space-y-6">
        
        {/* HEADER E FILTRO DE COMPONENTES */}
        <div className="flex flex-wrap items-center justify-between gap-4 bg-slate-900 p-4 rounded-xl border border-slate-800">
          <div>
            <h1 className="text-xl font-bold text-white flex items-center gap-2">
              <User className="text-blue-400" />
              {alunoSelecionado ? alunoSelecionado.nome : 'Selecione um Aluno'}
            </h1>
            <p className="text-xs text-slate-400 mt-0.5">
              Turma: {alunoSelecionado?.turma || '2ª SÉRIE C INTEGRAL'} | Faltas: {analyticsAluno?.aluno?.faltas || 0}
            </p>
          </div>

          <div className="flex items-center gap-2">
            <BookOpen className="text-emerald-400 w-4 h-4" />
            <div className="flex flex-wrap gap-1.5">
              <button
                onClick={() => setFiltroDisciplina('TODAS')}
                className={`px-2.5 py-1 rounded-md text-xs font-medium transition ${
                  filtroDisciplina === 'TODAS'
                    ? 'bg-emerald-500 text-slate-950 font-bold'
                    : 'bg-slate-800 hover:bg-slate-700 text-slate-300'
                }`}
              >
                TODAS
              </button>
              {componentes.map((comp) => (
                <button
                  key={comp.id}
                  onClick={() => setFiltroDisciplina(comp.codigo)}
                  className={`px-2.5 py-1 rounded-md text-xs font-medium transition ${
                    filtroDisciplina === comp.codigo
                      ? 'bg-emerald-500 text-slate-950 font-bold'
                      : 'bg-slate-800 hover:bg-slate-700 text-slate-300'
                  }`}
                >
                  {comp.codigo || comp.nome.slice(0, 10)}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* ÁREA DOS GRÁFICOS */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          
          {/* RADAR DE DESEMPENHO */}
          <div className="bg-slate-900 p-5 rounded-xl border border-slate-800">
            <h3 className="text-sm font-bold text-slate-200">Perfil Multidisciplinar (Radar)</h3>
            <p className="text-[11px] text-slate-500 mb-4">Nota do Aluno vs Média da Turma</p>
            <div className="h-72">
              {carregando ? (
                <div className="h-full flex items-center justify-center text-xs text-slate-500">Carregando dados...</div>
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart cx="50%" cy="50%" outerRadius="75%" data={dadosRadarExibicao}>
                    <PolarGrid stroke="#334155" />
                    <PolarAngleAxis dataKey="disciplina" stroke="#94a3b8" tick={{ fill: '#cbd5e1', fontSize: 10 }} />
                    <PolarRadiusAxis angle={30} domain={[0, 100]} stroke="#334155" />
                    <Radar name="Aluno" dataKey="aluno" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.4} />
                    <Radar name="Média Turma" dataKey="turma" stroke="#10b981" fill="#10b981" fillOpacity={0.15} />
                    <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '10px' }} />
                    <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', fontSize: '12px' }} />
                  </RadarChart>
                </ResponsiveContainer>
              )}
            </div>
          </div>

          {/* BARRAS DE ENGAJAMENTO */}
          <div className="bg-slate-900 p-5 rounded-xl border border-slate-800">
            <h3 className="text-sm font-bold text-slate-200">Rendimento (%) vs Assiduidade (%)</h3>
            <p className="text-[11px] text-slate-500 mb-4">Relação entre Desempenho e Frequência</p>
            <div className="h-72">
              {carregando ? (
                <div className="h-full flex items-center justify-center text-xs text-slate-500">Carregando dados...</div>
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analyticsAluno?.engajamento || []}>
                    <XAxis dataKey="disciplina" stroke="#64748b" fontSize={10} />
                    <YAxis domain={[0, 100]} stroke="#64748b" fontSize={10} />
                    <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', fontSize: '12px' }} />
                    <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '10px' }} />
                    <Bar dataKey="desempenho" name="% Rendimento" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="frequencia" name="% Frequência" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              )}
            </div>
          </div>

        </div>

        {/* ⚠️ DESCRITORES CRÍTICOS & INTERVENÇÃO PEDAGÓGICA */}
        <div className="bg-slate-900 p-5 rounded-xl border border-slate-800">
          <div className="flex items-center gap-2 mb-4 text-rose-400">
            <AlertTriangle className="w-5 h-5" />
            <div>
              <h3 className="font-bold text-sm text-slate-200">Áreas de Intervenção Prioritária (&lt; 50% de Acertos)</h3>
              <p className="text-xs text-slate-500">Descritores que exigem recomposição pedagógica e recursos de apoio</p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {analyticsAluno?.intervencoes && analyticsAluno.intervencoes.length > 0 ? (
              analyticsAluno.intervencoes.map((item, idx) => (
                <div key={idx} className="p-4 bg-slate-950/60 border border-slate-800 hover:border-rose-900/50 rounded-xl flex flex-col justify-between transition">
                  <div>
                    <div className="flex justify-between items-center mb-2">
                      <span className="text-[10px] font-bold px-2 py-0.5 bg-rose-500/10 border border-rose-500/20 text-rose-300 rounded">
                        {item.componente__nome || 'Geral'}
                      </span>
                      <span className="text-xs font-extrabold text-rose-400 bg-rose-950/40 px-2 py-0.5 rounded">
                        {item.porcentagem_acertos}% acertos
                      </span>
                    </div>

                    <p className="text-xs font-bold text-slate-200 mt-2">
                      [{item.descritor_codigo}]
                    </p>
                    <p className="text-xs text-slate-400 mt-1 line-clamp-3 leading-relaxed">
                      {item.descritor_texto}
                    </p>
                  </div>

                  <div className="mt-4 pt-3 border-t border-slate-800/80 space-y-2">
                    {item.link_questao && (
                      <a
                        href={item.link_questao}
                        target="_blank"
                        rel="noreferrer"
                        className="flex items-center justify-between px-2.5 py-1.5 bg-slate-800 hover:bg-slate-700 text-blue-400 text-[11px] font-medium rounded-lg transition"
                      >
                        <span className="flex items-center gap-1.5">
                          <FileText className="w-3.5 h-3.5" /> Ver Questão do Simulados
                        </span>
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    )}

                    {item.link_aula && (
                      <a
                        href={item.link_aula}
                        target="_blank"
                        rel="noreferrer"
                        className="flex items-center justify-between px-2.5 py-1.5 bg-slate-800 hover:bg-slate-700 text-emerald-400 text-[11px] font-medium rounded-lg transition"
                      >
                        <span className="flex items-center gap-1.5">
                          <BookOpen className="w-3.5 h-3.5" /> Abrir Aula do Acervo (CMSP)
                        </span>
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    )}

                    {!item.link_questao && !item.link_aula && (
                      <p className="text-[10px] text-slate-500 italic">📍 Sugestão: Retomada teórica na Matriz</p>
                    )}
                  </div>
                </div>
              ))
            ) : (
              <div className="col-span-full py-8 text-center text-xs text-slate-500">
                Nenhuma defasagem crítica registrada para este aluno.
              </div>
            )}
          </div>
        </div>

      </main>
    </div>
  );
}