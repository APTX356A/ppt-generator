import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import './App.css';

const API_BASE = 'http://localhost:8000';

const TOPIC_MAP = {
  '人工智能': 'AI', 'AI': 'AI',
  '机器学习': 'MachineLearning',
  'Python': 'Python', 'Python编程': 'Python',
  '毕业设计': 'Graduation', '毕设': 'Graduation',
  'Web开发': 'WebDevelopment', '网页开发': 'WebDevelopment', '前端开发': 'WebDevelopment',
  '数据科学': 'DataScience', '数据分析': 'DataScience',
  '深度学习': 'DeepLearning', '神经网络': 'DeepLearning',
  '云计算': 'CloudComputing', '云原生': 'CloudComputing',
  '网络安全': 'Cybersecurity', '信息安全': 'Cybersecurity',
  '区块链': 'Blockchain',
  '软件工程': 'SoftwareEngineering', '项目管理': 'SoftwareEngineering',
  '大数据': 'BigData',
};
const TOPIC_CN = {
  'AI': '人工智能', 'Python': 'Python编程', 'Graduation': '毕业设计',
  'MachineLearning': '机器学习', 'WebDevelopment': 'Web开发', 'DataScience': '数据科学',
  'DeepLearning': '深度学习', 'CloudComputing': '云计算', 'Cybersecurity': '网络安全',
  'Blockchain': '区块链', 'SoftwareEngineering': '软件工程', 'BigData': '大数据',
};
const toEnglish = (input) => {
  const t = input.trim();
  if (TOPIC_MAP[t]) return TOPIC_MAP[t];
  for (const [k, v] of Object.entries(TOPIC_MAP))
    if (k.toLowerCase() === t.toLowerCase()) return v;
  return t;
};

// ── 多Agent进度步骤（对应真实Agent流程）──
const AGENT_STEPS = [
  { icon: '🔍', label: 'PlannerAgent', text: '正在解析需求，规划大纲…' },
  { icon: '✍️', label: 'ContentAgent', text: '正在生成每章节详细内容…' },
  { icon: '🎨', label: 'VisualAgent',  text: '正在规划视觉元素与配图…' },
  { icon: '🖼️', label: 'ImageAgent',  text: '正在获取配图…' },
  { icon: '⭐', label: 'ReviewAgent',  text: '正在评估内容质量…' },
  { icon: '📊', label: 'PPTBuilder',   text: '正在生成 PPT 文件…' },
];

// ── 错误类型映射 ──
const ERROR_HINTS = [
  {
    match: (e, d) => !e.response,
    icon: '🔌',
    title: '无法连接后端',
    desc: '请确认后端已启动',
    action: 'cd backend → python app.py',
  },
  {
    match: (e, d) => d?.includes('不存在') || d?.includes('不在预设'),
    icon: '📋',
    title: '主题不在预设列表',
    desc: '当前主题需要 API 生成，请确认 DeepSeek Key 已配置',
    action: null,
  },
  {
    match: (e, d) => d?.includes('API') || d?.includes('key') || d?.includes('401'),
    icon: '🔑',
    title: 'API Key 无效或过期',
    desc: '请检查 config.py 中的 DEEPSEEK_API_KEY',
    action: null,
  },
  {
    match: () => true,
    icon: '⚠️',
    title: '生成失败',
    desc: '请稍后重试，或更换主题',
    action: null,
  },
];

function ProviderBadge({ provider }) {
  const cfg = {
    openai:   { label: 'GPT-4o',   color: '#10a37f', bg: '#d4f4e8' },
    claude:   { label: 'Claude',   color: '#d97706', bg: '#fef3c7' },
    deepseek: { label: 'DeepSeek', color: '#4f46e5', bg: '#ede9fe' },
    none:     { label: '预设模式', color: '#065a82', bg: '#e0f2fe' },
  }[provider] ?? { label: '预设模式', color: '#065a82', bg: '#e0f2fe' };
  return (
    <span style={{
      display: 'inline-flex', alignItems: 'center', gap: 5,
      padding: '3px 10px', borderRadius: 20,
      background: cfg.bg, color: cfg.color,
      fontSize: 12, fontWeight: 700, fontFamily: 'Consolas, monospace',
      border: `1px solid ${cfg.color}33`,
    }}>
      <span style={{
        width: 7, height: 7, borderRadius: '50%',
        background: cfg.color, display: 'inline-block',
        boxShadow: `0 0 0 2px ${cfg.color}44`,
      }} />
      {cfg.label}
    </span>
  );
}

// ── Agent进度条组件 ──
function AgentProgress({ stepIdx }) {
  return (
    <div className="agent-progress">
      {AGENT_STEPS.map((s, i) => {
        const state = i < stepIdx ? 'done' : i === stepIdx ? 'active' : 'pending';
        return (
          <div key={i} className={`agent-step agent-step-${state}`}>
            <div className="agent-step-dot">
              {state === 'done' ? '✓' : state === 'active' ? (
                <span className="agent-dot-spinner" />
              ) : ''}
            </div>
            <div className="agent-step-info">
              <span className="agent-step-label">{s.label}</span>
              {state === 'active' && (
                <span className="agent-step-text">{s.text}</span>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}

// ── 错误提示组件 ──
function ErrorBox({ error, detail, topics }) {
  const hint = ERROR_HINTS.find(h => h.match(error, detail)) || ERROR_HINTS[ERROR_HINTS.length - 1];
  const topicList = topics.map(t => TOPIC_CN[t] ?? t).join('、');
  return (
    <div className="error-box">
      <div className="error-header">
        <span className="error-icon">{hint.icon}</span>
        <span className="error-title">{hint.title}</span>
      </div>
      <p className="error-desc">{hint.desc}</p>
      {hint.action && (
        <code className="error-action">{hint.action}</code>
      )}
      {detail?.includes('不在预设') && topicList && (
        <p className="error-topics">预设主题：{topicList}</p>
      )}
    </div>
  );
}

// ── 历史记录组件 ──
function HistoryPanel({ history, onReuse }) {
  if (!history.length) return null;
  return (
    <div className="history-panel">
      <div className="history-title">
        <span>🕘</span> 最近生成
      </div>
      <div className="history-list">
        {history.map((h, i) => (
          <div key={i} className="history-item" onClick={() => onReuse(h)}>
            <span className="history-topic">{h.topic}</span>
            <span className="history-time">{h.time}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

// ── 主应用 ──
export default function App() {
  const [topic, setTopic]               = useState('');
  const [requirements, setRequirements] = useState('');
  const [showAdv, setShowAdv]           = useState(false);
  const [loading, setLoading]           = useState(false);
  const [agentStep, setAgentStep]       = useState(0);
  const [message, setMessage]           = useState('');
  const [msgType, setMsgType]           = useState('');
  const [errorData, setErrorData]       = useState(null);
  const [downloadUrl, setDownloadUrl]   = useState('');
  const [topics, setTopics]             = useState([]);
  const [provider, setProvider]         = useState('none');
  const [providerModel, setProviderModel] = useState('');
  const [history, setHistory]           = useState(() => {
    try { return JSON.parse(localStorage.getItem('ppt_history') || '[]'); }
    catch { return []; }
  });
  const timerRef = useRef(null);

  useEffect(() => {
    axios.get(`${API_BASE}/api/topics`).then(r => setTopics(r.data.topics)).catch(() => {});
    axios.get(`${API_BASE}/api/status`).then(r => {
      const p = r.data.provider ?? (r.data.gpt4_enabled ? 'openai' : 'none');
      setProvider(p);
      setProviderModel(r.data.model ?? '');
    }).catch(() => {});
  }, []);

  const startProgress = () => {
    setAgentStep(0);
    timerRef.current = setInterval(() => {
      setAgentStep(i => {
        if (i < AGENT_STEPS.length - 1) return i + 1;
        clearInterval(timerRef.current);
        return i;
      });
    }, 5500);
  };
  const stopProgress = () => clearInterval(timerRef.current);

  const addHistory = (topicName, url) => {
    const now = new Date();
    const timeStr = `${(now.getMonth()+1).toString().padStart(2,'0')}/${now.getDate().toString().padStart(2,'0')} ${now.getHours().toString().padStart(2,'0')}:${now.getMinutes().toString().padStart(2,'0')}`;
    const item = { topic: topicName, url, time: timeStr };
    const next = [item, ...history].slice(0, 5);
    setHistory(next);
    try { localStorage.setItem('ppt_history', JSON.stringify(next)); } catch {}
  };

  const generate = async () => {
    if (!topic.trim()) {
      setErrorData({ error: null, detail: '请先输入主题！', type: 'warn' });
      setMsgType('warn');
      return;
    }
    const eng = toEnglish(topic);
    setLoading(true);
    setDownloadUrl('');
    setMessage('');
    setMsgType('');
    setErrorData(null);
    startProgress();

    try {
      const { data } = await axios.post(`${API_BASE}/api/generate`, {
        topic: eng,
        requirements: requirements || null,
      });
      stopProgress();
      setAgentStep(AGENT_STEPS.length - 1);
      if (data.success) {
        const url = `${API_BASE}${data.download_url}`;
        setDownloadUrl(url);
        setMessage('PPT 已生成，点击下方按钮下载！');
        setMsgType('success');
        addHistory(topic, url);
        window.location.href = url;
      } else {
        setErrorData({ error: null, detail: data.message });
        setMsgType('error');
      }
    } catch (err) {
      stopProgress();
      const detail = err.response?.data?.detail ?? '';
      setErrorData({ error: err, detail });
      setMsgType('error');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-root">
      <div className="bg-orb bg-orb-1" />
      <div className="bg-orb bg-orb-2" />

      <div className="card">
        {/* 头部 */}
        <header className="card-header">
          <div className="header-top">
            <div className="logo-mark">PPT</div>
            <ProviderBadge provider={provider} />
          </div>
          <h1 className="title">智能 PPT 生成器</h1>
          <p className="subtitle">
            {provider === 'none'
              ? '预设主题模式 · 接入 API 后支持任意主题'
              : `由 ${providerModel || provider} 驱动 · 支持任意主题`}
          </p>
        </header>

        {/* 主题标签 */}
        {topics.length > 0 && (
          <div className="topics-row">
            {topics.map(t => (
              <button key={t} className="topic-chip"
                onClick={() => setTopic(TOPIC_CN[t] ?? t)} disabled={loading}>
                {TOPIC_CN[t] ?? t}
              </button>
            ))}
          </div>
        )}

        {/* 输入区 */}
        <div className="input-wrap">
          <input className="topic-input" type="text"
            placeholder="输入主题，例如：人工智能、毕业设计…"
            value={topic}
            onChange={e => setTopic(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && !showAdv && generate()}
            disabled={loading}
          />
        </div>

        {/* 高级选项 */}
        <div className="adv-section">
          <button className="adv-toggle" onClick={() => setShowAdv(v => !v)} disabled={loading}>
            <span className={`adv-arrow ${showAdv ? 'open' : ''}`}>›</span>
            高级选项（补充要求，可选）
          </button>
          {showAdv && (
            <textarea className="req-input" rows={3}
              placeholder="例如：侧重实际案例，适合技术人员，包含数据图表…"
              value={requirements}
              onChange={e => setRequirements(e.target.value)}
              disabled={loading}
            />
          )}
        </div>

        {/* 生成按钮 */}
        <button className={`gen-btn ${loading ? 'is-loading' : ''}`}
          onClick={generate} disabled={loading}>
          <span className="btn-inner">
            {loading ? <><span className="spinner" /> 生成中…</> : '生成 PPT'}
          </span>
        </button>

        {/* Agent进度（生成中显示）*/}
        {loading && <AgentProgress stepIdx={agentStep} />}

        {/* 成功消息 */}
        {msgType === 'success' && message && (
          <div className="msg-box msg-success">✅ {message}</div>
        )}

        {/* 错误提示 */}
        {msgType === 'error' && errorData && (
          <ErrorBox error={errorData.error} detail={errorData.detail} topics={topics} />
        )}

        {/* 下载按钮 */}
        {downloadUrl && (
          <a className="dl-btn" href={downloadUrl} download>
            <span>📥</span> 下载 PPT 文件
          </a>
        )}

        {/* 历史记录 */}
        <HistoryPanel history={history} onReuse={h => {
          setTopic(h.topic);
          setDownloadUrl(h.url);
          setMessage('PPT 已生成，点击下方按钮下载！');
          setMsgType('success');
        }} />

        {/* 底部 */}
        <footer className="card-footer">
          React · FastAPI · python-pptx
          {provider !== 'none' && ` · ${{ openai: 'OpenAI', claude: 'Claude', deepseek: 'DeepSeek' }[provider] || provider} API`}
          <br />
          <span style={{ opacity: 0.5 }}>基于大模型的多模态 PPT 生成 Agent · 毕业设计</span>
        </footer>
      </div>
    </div>
  );
}