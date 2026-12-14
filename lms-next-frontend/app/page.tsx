'use client';

import { FormEvent, Fragment, useEffect, useMemo, useRef, useState } from 'react';
import { LearningDashboard, type AgentProfile, type AgentTask, type AgentPlan } from './learning-dashboard';
import { courseDisplayName } from '../lib/course-display';

type Course = { course_key: string; fullname?: string | null; can_sync: boolean };
type Document = { document_id: string; resource_id?: string; filename?: string; status?: string };
type CardSource = { document_id: string; document_version_id: string; filename: string; pdf_page: number; source_sha256: string; page_evidence_kind: 'verified_original_pdf_page' };
type Card = { flashcard_id: string; curated_card_id?: string; front_text: string; back_text: string; topic?: string; difficulty?: 'basic' | 'intermediate' | 'advanced'; chapter_label?: string; source?: CardSource; review_status?: string; assessment_eligible?: boolean; reviewed?: boolean; needs_review?: boolean; latest_rating?: string | null };
type Option = { id: string; text: string };
type Quiz = { quiz_id: string; assessment_mode?: 'practice' | 'reviewed'; source_mode?: 'curated_bank'; requested_count?: number; generated_count?: number; questions: { question_id: string; question: string; options: Option[] }[] };
type Result = { attempt_id: string; score_percent: number; correct_count: number; total_questions: number };
type ChatSource = { source_id?: string; document_id?: string; title?: string; filename?: string; page?: string | number };
type History = { question: string; response: { answer?: string; sources?: ChatSource[] } };
type Summary = { accessible_document_count: number; completed_quiz_attempts?: number; reviewed_flashcards?: number; overall_mastery?: number | null };
type ProgressDocument = { title: string; activity_count: number; mastery_score?: number | null; confidence?: 'LOW' | 'MEDIUM' | 'HIGH' | null; recommendation?: { reason?: string } };
type Progress = { summary: Summary; documents: ProgressDocument[] };
type Review = { results: { question_id: string; correct_answer?: string; explanation?: string; explanation_status?: string; sources?: ChatSource[] }[] };
type DemoAccount = { key: string; label: string; description: string; icon: 'teacher' | 'student' };
type Tab = 'Tổng quan' | 'Học liệu' | 'Trợ lý AI' | 'Luyện tập' | 'Thẻ ôn tập' | 'Tiến độ học tập' | 'Kế hoạch cá nhân';

const tabs: { label: Tab; mark: string }[] = [
  { label: 'Tổng quan', mark: '◫' }, { label: 'Học liệu', mark: '▤' },
  { label: 'Trợ lý AI', mark: '✳' }, { label: 'Luyện tập', mark: '☑' },
  { label: 'Thẻ ôn tập', mark: '▱' }, { label: 'Tiến độ học tập', mark: '⌁' }, { label: 'Kế hoạch cá nhân', mark: '◎' },
];

function renderQuizText(value: string) {
  return value.split(/(```[\s\S]*?```|`[^`\n]+`)/g).map((part, index) => {
    if (part.startsWith('```')) return <code className="quiz-code-block" key={index}>{part.replace(/^```[^\n]*\n?/, '').replace(/```$/, '')}</code>;
    if (part.startsWith('`') && part.endsWith('`')) return <code className="quiz-inline-code" key={index}>{part.slice(1, -1)}</code>;
    return <Fragment key={index}>{part.split(/(\b[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*\([^()\n]*\))/g).map((text, codeIndex) =>
      codeIndex % 2 ? <code className="quiz-inline-code" key={codeIndex}>{text}</code> : text)}</Fragment>;
  });
}

class LearningApiError extends Error {
  constructor(message: string, readonly status: number) { super(message); }
}

async function api<T>(path: string, method = 'GET', body?: unknown, signal?: AbortSignal): Promise<T> {
  let response: Response;
  try {
    response = await fetch('/api/backend' + path, {
      method, headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body), cache: 'no-store', signal,
    });
  } catch { throw new Error('Không kết nối được backend DeepTutor.'); }
  let data: any;
  try { data = await response.json(); } catch { data = {}; }
  if (!response.ok) {
    const code = data?.detail?.code;
    if ([422, 502].includes(response.status)
      && ['INVALID_QUIZ_SCHEMA', 'INVALID_FLASHCARD_SCHEMA'].includes(code)) {
      const kind = code === 'INVALID_QUIZ_SCHEMA' ? 'câu hỏi' : 'thẻ ôn tập';
      if (Number.isInteger(data?.detail?.requested_count)
        && Number.isInteger(data?.detail?.validated_count))
        throw new LearningApiError(`Không thể lưu nội dung chưa đạt kiểm tra: chỉ xác minh được ${data.detail.validated_count}/${data.detail.requested_count} ${kind}. Hãy chọn học liệu đầy đủ hơn hoặc giảm số lượng.`, response.status);
      throw new LearningApiError(`Mô hình chưa tạo được ${kind} đáp ứng kiểm tra chất lượng. Hãy dùng học liệu chính thức hoặc thử yêu cầu ngắn hơn.`, response.status);
    }
    if (response.status === 502 && code === 'QUIZ_GENERATION_FAILED')
      throw new LearningApiError('Mô hình chưa trả về được Quiz có thể xác minh. Hãy dùng học liệu chính thức hoặc thử lại sau.', response.status);
    if (response.status === 422 && ['QUIZ_ANSWER_SPAN_MISMATCH', 'QUIZ_GROUNDING_FAILED'].includes(code)
      && Number.isInteger(data?.detail?.requested_count) && Number.isInteger(data?.detail?.validated_count))
      throw new LearningApiError(`Chỉ xác minh được ${data.detail.validated_count}/${data.detail.requested_count} câu. Hãy giảm số câu hoặc chọn học liệu đầy đủ hơn.`, response.status);
    if (response.status === 409 && code === 'curated_question_unavailable')
      throw new LearningApiError('Hiện có 0 câu luyện tập phù hợp với học phần, học liệu, chủ đề và độ khó đã chọn. Hãy chọn lại bộ lọc.', response.status);
    if (response.status === 409 && code === 'curated_flashcard_unavailable')
      throw new LearningApiError(data?.detail?.message || 'Hiện không có thẻ ôn tập phù hợp với bộ lọc đã chọn.', response.status);
    if ([409, 422].includes(response.status) && ['QUIZ_ANSWER_SPAN_MISMATCH', 'QUIZ_GROUNDING_FAILED', 'INSUFFICIENT_GROUNDED_CONTEXT', 'INVALID_QUIZ_SCHEMA'].includes(code))
      throw new LearningApiError('Chưa thể tạo câu hỏi phù hợp từ học liệu hiện có. Hãy chọn tài liệu đầy đủ hơn hoặc giảm số câu hỏi.', response.status);
    if (response.status === 504 || ['LEARNING_GENERATION_TIMEOUT', 'CLIENT_TIMEOUT'].includes(code))
      throw new LearningApiError('Quá thời gian xử lý. Hãy thử lại sau hoặc giảm số câu hỏi.', response.status);
    const safe: Record<number, string> = {
      401: 'Phiên đăng nhập không hợp lệ hoặc đã hết hạn.', 403: 'Bạn không có quyền thực hiện thao tác này.',
      409: 'Học liệu chưa sẵn sàng hoặc trạng thái đã thay đổi.', 502: 'Dịch vụ xử lý nội dung chưa sẵn sàng.',
      503: 'Dịch vụ hiện chưa khả dụng.',
    };
    throw new LearningApiError(safe[response.status] ?? data.error ?? 'Không thể hoàn tất yêu cầu.', response.status);
  }
  return data as T;
}

function sourceGroups(sources: ChatSource[]) {
  const grouped = new Map<string, { title: string; pages: Set<string>; chunks: ChatSource[] }>();
  for (const source of sources) {
    const title = source.title || source.filename || 'Tài liệu đã xác minh';
    const key = title.trim().toLocaleLowerCase('vi');
    const group = grouped.get(key) ?? { title, pages: new Set<string>(), chunks: [] };
    if (source.page !== undefined && source.page !== null && String(source.page).trim()) group.pages.add(String(source.page));
    group.chunks.push(source);
    grouped.set(key, group);
  }
  return [...grouped.values()];
}

function MarkdownAnswer({ text }: { text: string }) {
  const inline = (value: string) => value.split(/(\*\*[^*]+\*\*|`[^`]+`)/g).map((part, i) =>
    part.startsWith('**') ? <strong key={i}>{part.slice(2, -2)}</strong> :
      part.startsWith('`') ? <code key={i}>{part.slice(1, -1)}</code> : part);
  const blocks = (text || '').split(/\n\s*\n/);
  return <div className="markdown-answer">{blocks.map((block, i) => {
    const lines = block.split('\n').filter(Boolean);
    if (lines.every(line => /^\s*[-*]\s+/.test(line))) return <ul key={i}>{lines.map((line, n) => <li key={n}>{inline(line.replace(/^\s*[-*]\s+/, ''))}</li>)}</ul>;
    if (lines.length === 1 && /^#{1,3}\s/.test(lines[0])) return <h4 key={i}>{inline(lines[0].replace(/^#{1,3}\s+/, ''))}</h4>;
    return <p key={i}>{lines.map((line, n) => <span key={n}>{n > 0 && <br />}{inline(line)}</span>)}</p>;
  })}</div>;
}

function FlashcardCopy({ text }: { text: string }) {
  return <>{text.split(/(```[\s\S]*?```|`[^`]+`)/g).map((part, index) =>
    part.startsWith('```') ? <code className="flashcard-code" key={index}>{part.slice(3, -3)}</code> :
      part.startsWith('`') ? <code key={index}>{part.slice(1, -1)}</code> :
        <span key={index} style={{ whiteSpace: 'pre-wrap' }}>{part}</span>)}</>;
}

export default function Home() {
  const [courses, setCourses] = useState<Course[]>([]), [course, setCourse] = useState(''), [userId, setUserId] = useState<number | null>(null);
  const [tab, setTab] = useState<Tab>('Tổng quan'), [authenticated, setAuthenticated] = useState(false), [mobileNav, setMobileNav] = useState(false);
  const [token, setToken] = useState(''), [error, setError] = useState(''), [busy, setBusy] = useState(false), [loading, setLoading] = useState(false);
  const [demoAccounts, setDemoAccounts] = useState<DemoAccount[]>([]), [quickLoginError, setQuickLoginError] = useState(''), [quickLoginKey, setQuickLoginKey] = useState('');
  const [publications, setPublications] = useState<Document[]>([]), [resources, setResources] = useState<Document[]>([]), [history, setHistory] = useState<History[]>([]);
  const [cards, setCards] = useState<Card[]>([]), [progress, setProgress] = useState<Progress | null>(null);
  const [agentProfile, setAgentProfile] = useState<AgentProfile | null>(null), [agentPlan, setAgentPlan] = useState<AgentPlan | null>(null);
  const [plannedGeneration, setPlannedGeneration] = useState<AgentTask | null>(null);
  const [failedGeneration, setFailedGeneration] = useState<AgentTask | null>(null);
  const scopeVersion = useRef(0);
  const actionInFlight = useRef(false);
  const [pendingUnpublish, setPendingUnpublish] = useState<Document | null>(null);
  const [syncingDocumentId, setSyncingDocumentId] = useState<string | null>(null);
  const [question, setQuestion] = useState(''), [chatDoc, setChatDoc] = useState(''), [quizDoc, setQuizDoc] = useState(''), [flashcardDoc, setFlashcardDoc] = useState('');
  const [quizCount, setQuizCount] = useState(3), [quizTopic, setQuizTopic] = useState(''), [difficulty, setDifficulty] = useState<'easy' | 'medium' | 'hard' | 'mixed'>('medium');
  const [flashcardCount, setFlashcardCount] = useState(5), [flashcardTopic, setFlashcardTopic] = useState(''), [chatPending, setChatPending] = useState(false);
  const [quiz, setQuiz] = useState<Quiz | null>(null), [answers, setAnswers] = useState<Record<string, string>>({});
  const [grade, setGrade] = useState<Result | null>(null), [review, setReview] = useState<Review | null>(null);
  const [shown, setShown] = useState(false), [cardIndex, setCardIndex] = useState(0), [message, setMessage] = useState('');
  const [reviewedThisDeck, setReviewedThisDeck] = useState<Set<string>>(new Set());
  const chatAbortRef = useRef<AbortController | null>(null), chatRequestRef = useRef(0);

  const selectedCourse = courses.find(item => item.course_key === course);
  const selectedCourseName = courseDisplayName(selectedCourse ?? { course_key: course });
  const canSync = selectedCourse?.can_sync === true;
  const prefix = '/learning/courses/' + encodeURIComponent(course);
  const currentCard = cards[cardIndex];
  const dueCount = cards.filter(card => card.needs_review === true).length;
  const masteryReliable = Boolean(progress?.documents.length && progress.documents.every(document =>
    document.confidence === 'MEDIUM' || document.confidence === 'HIGH'));
  const courseOptions = useMemo(() => courses.map(item => item.course_key), [courses]);

  function cancelChatRequest() {
    chatRequestRef.current += 1;
    chatAbortRef.current?.abort(); chatAbortRef.current = null; setChatPending(false);
  }
  function clearScope() {
    scopeVersion.current += 1;
    cancelChatRequest();
    setPublications([]); setResources([]); setHistory([]); setCards([]); setProgress(null); setAgentProfile(null); setAgentPlan(null); setQuiz(null); setGrade(null); setChatDoc('');
    setPlannedGeneration(null); setFailedGeneration(null);
    setReview(null); setAnswers({}); setShown(false); setCardIndex(0); setMessage(''); setQuestion(''); setQuizTopic(''); setFlashcardTopic(''); setQuizDoc(''); setFlashcardDoc('');
    setReviewedThisDeck(new Set());
  }
  function clearSession() {
    clearScope(); setToken(''); setCourses([]); setCourse(''); setUserId(null); setAuthenticated(false); setTab('Tổng quan');
  }
  async function establishSession(data: { courses: Course[]; moodle_user_id?: number }) {
    setAuthenticated(true); setCourses(data.courses); setUserId(data.moodle_user_id ?? null);
    setCourse(data.courses[0]?.course_key ?? ''); setTab('Tổng quan');
  }
  async function login(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError('');
    try {
      const response = await fetch('/api/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ token }) });
      const data = await response.json(); if (!response.ok) throw new Error(data.error || 'Không thể đăng nhập.');
      setToken(''); await establishSession(data);
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Không thể đăng nhập.'); }
    finally { setBusy(false); }
  }
  async function quickLogin(accountKey: string) {
    setBusy(true); setQuickLoginKey(accountKey); setQuickLoginError('');
    try {
      const response = await fetch('/api/quick-login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ account_key: accountKey }) });
      const data = await response.json(); if (!response.ok) throw new Error(data.error || 'Không thể đăng nhập nhanh.');
      setToken(''); await establishSession(data);
    } catch (reason) { setQuickLoginError(reason instanceof Error ? reason.message : 'Không thể đăng nhập nhanh.'); }
    finally { setBusy(false); setQuickLoginKey(''); }
  }
  async function logout() {
    try { await fetch('/api/logout', { method: 'POST' }); } finally { clearSession(); }
  }
  useEffect(() => {
    let cancelled = false;
    api<{ courses: Course[]; moodle_user_id?: number }>('/auth/me').then(data => { if (!cancelled) void establishSession(data); }).catch(() => {});
    return () => { cancelled = true; };
  }, []);
  useEffect(() => {
    let cancelled = false;
    fetch('/api/quick-login', { cache: 'no-store' }).then(response => response.ok ? response.json() : null)
      .then(data => { if (!cancelled && Array.isArray(data?.accounts)) setDemoAccounts(data.accounts); }).catch(() => {});
    return () => { cancelled = true; };
  }, []);
  useEffect(() => {
    if (!authenticated || !course) return;
    let cancelled = false; setLoading(true); setError(''); clearScope();
    const load = async () => {
      const result = await Promise.allSettled([
        api<{ publications: Document[] }>(prefix + '/documents'), api<{ history: History[] }>(prefix + '/history'),
        api<{ flashcards: Card[] }>(prefix + '/flashcards'), api<Progress>(prefix + '/progress'),
        api<AgentProfile>(prefix + '/agent/profile'), api<{ plan: AgentPlan | null }>(prefix + '/agent/plan'),
        canSync ? api<{ resources: Document[] }>(prefix + '/resources') : Promise.resolve({ resources: [] as Document[] }),
      ] as const);
      if (cancelled) return;
      const [documents, chat, flashcards, learningProgress, profile, plan, availableResources] = result;
      if (documents.status === 'fulfilled') {
        const activeDocuments = documents.value.publications;
        setPublications(activeDocuments);
        setChatDoc(current => activeDocuments.some(doc => doc.document_id === current) ? current :
          activeDocuments.find(doc => /\.pdf$/i.test(doc.filename || ''))?.document_id || '');
      }
      if (chat.status === 'fulfilled') setHistory(chat.value.history);
      if (flashcards.status === 'fulfilled') {
        setCards(flashcards.value.flashcards);
        setReviewedThisDeck(new Set(flashcards.value.flashcards.filter(card => card.reviewed).map(card => card.flashcard_id)));
      }
      if (learningProgress.status === 'fulfilled') setProgress(learningProgress.value);
      if (profile.status === 'fulfilled') setAgentProfile(profile.value);
      if (plan.status === 'fulfilled') setAgentPlan(plan.value.plan);
      if (availableResources.status === 'fulfilled') setResources(availableResources.value.resources);
      if (result.some(item => item.status === 'rejected')) setError('Một phần dữ liệu chưa tải được. Các phần còn lại vẫn có thể sử dụng.');
      setLoading(false);
    };
    void load().catch(() => { if (!cancelled) { setError('Không tải được dữ liệu học phần.'); setLoading(false); } });
    return () => { cancelled = true; };
  }, [authenticated, course, canSync, prefix]);
  async function action(run: () => Promise<void>) {
    if (actionInFlight.current) return;
    actionInFlight.current = true;
    setBusy(true); setError(''); setMessage('');
    try { await run(); } catch (reason) { if (!(reason instanceof DOMException && reason.name === 'AbortError')) setError(reason instanceof Error ? reason.message : 'Không thể hoàn tất yêu cầu.'); }
    finally { actionInFlight.current = false; setBusy(false); }
  }
  async function unpublishDocument(document: Document) {
    await action(async () => {
      const documentPath = prefix + '/documents/' + encodeURIComponent(document.document_id);
      await api(documentPath, 'DELETE');
      const refreshed = (await api<{ publications: Document[] }>(prefix + '/documents')).publications;
      setPublications(refreshed);
      if (refreshed.some(item => item.document_id === document.document_id))
        throw new Error('Yêu cầu đã nhận nhưng tài liệu vẫn còn ACTIVE.');
      if (quizDoc === document.document_id) setQuizDoc('');
      if (flashcardDoc === document.document_id) setFlashcardDoc('');
      setMessage('Đã hủy đồng bộ học liệu. Tài liệu Moodle và lịch sử học tập vẫn được giữ nguyên.');
    });
    setPendingUnpublish(null);
  }
  async function syncDocument(document: Document) {
    setSyncingDocumentId(document.document_id);
    await action(async () => {
      await api(prefix + '/documents/' + encodeURIComponent(document.document_id) + '/sync', 'POST');
      const refreshed = (await api<{ publications: Document[] }>(prefix + '/documents')).publications;
      setPublications(refreshed);
      if (!refreshed.some(item => item.document_id === document.document_id))
        throw new Error('Yêu cầu đã nhận nhưng tài liệu chưa ở trạng thái ACTIVE.');
      setMessage('Tài liệu đã được xác minh ACTIVE.');
    });
    setSyncingDocumentId(null);
  }
  function generationQuestion(documentId: string, kind: 'quiz' | 'flashcard') {
    const label = kind === 'quiz' ? 'bài luyện tập' : 'thẻ ôn tập';
    if (!documentId) return `Tạo ${label} từ các kiến thức trọng tâm trong toàn bộ học liệu ACTIVE của học phần.`;
    const title = publications.find(document => document.document_id === documentId)?.filename || 'học liệu đã chọn';
    return `Tạo ${label} từ các kiến thức trọng tâm trong tài liệu ${title}.`;
  }
  async function sendTutorQuestion(submitted: string) {
    const controller = new AbortController();
    chatAbortRef.current?.abort(); chatAbortRef.current = controller;
    const requestId = ++chatRequestRef.current;
    setChatPending(true); setError('');
    try {
      const answer = await api<History['response']>(prefix + '/chat', 'POST', { question: submitted, document_id: chatDoc || null }, controller.signal);
      if (requestId === chatRequestRef.current) {
        setHistory(previous => [...previous, { question: submitted, response: answer }]); setQuestion('');
      }
    } catch (reason) {
      if (requestId === chatRequestRef.current && !(reason instanceof DOMException && reason.name === 'AbortError'))
        setError(reason instanceof Error ? reason.message : 'Không thể gửi câu hỏi.');
    } finally {
      if (requestId === chatRequestRef.current) { chatAbortRef.current = null; setChatPending(false); }
    }
  }
  async function clearTutorHistory() {
    if (!window.confirm(`Xóa toàn bộ lịch sử Trợ lý AI của bạn trong học phần ${selectedCourseName}? Quiz, thẻ ôn tập và tiến độ không bị ảnh hưởng.`)) return;
    cancelChatRequest(); setError(''); setMessage('');
    try {
      await api(prefix + '/history', 'DELETE'); setHistory([]); setMessage('Đã xóa lịch sử Trợ lý AI của học phần này.');
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Không thể xóa lịch sử.'); }
  }

  async function openMaterialFile(document: Document, page?: number, download = false) {
    const popup = window.open('', '_blank');
    if (!popup) { setError('Trình duyệt đã chặn cửa sổ tài liệu. Hãy cho phép mở tab mới rồi thử lại.'); return; }
    try {
      const path = `/api/backend/learning/courses/${encodeURIComponent(course)}/documents/${encodeURIComponent(document.document_id)}/file`;
      const response = await fetch(path, { cache: 'no-store' });
      if (!response.ok) {
        let detail: any = {};
        try { detail = await response.json(); } catch { /* keep the safe fallback */ }
        throw new Error(response.status === 404 ? 'Tài liệu không còn ACTIVE hoặc không khả dụng.'
          : response.status === 403 ? 'Bạn không có quyền mở tài liệu này.'
          : detail?.detail?.message || 'Không thể tải tài liệu từ Moodle.');
      }
      const file = URL.createObjectURL(await response.blob());
      if (download) {
        const link = window.document.createElement('a'); link.href = file;
        link.download = document.filename || 'tai-lieu'; link.click(); popup.close();
      } else {
        popup.opener = null;
        popup.location.replace(`${file}${page ? `#page=${page}` : ''}`);
      }
      window.setTimeout(() => URL.revokeObjectURL(file), 60000);
    } catch (reason) {
      popup.close(); setError(reason instanceof Error ? reason.message : 'Không thể mở tài liệu.');
    }
  }
  async function refreshCards(preferredCardId?: string) {
    const data = await api<{ flashcards: Card[] }>(prefix + '/flashcards'); setCards(data.flashcards);
    const preferredIndex = preferredCardId ? data.flashcards.findIndex(card => card.flashcard_id === preferredCardId) : -1;
    setCardIndex(current => preferredIndex >= 0 ? preferredIndex : Math.min(current, Math.max(0, data.flashcards.length - 1))); setShown(false);
  }
  async function refreshProgress() { setProgress(await api<Progress>(prefix + '/progress')); }
  async function refreshAgent() {
    const version = scopeVersion.current;
    const [profile, plan] = await Promise.all([api<AgentProfile>(prefix + '/agent/profile'), api<{ plan: AgentPlan | null }>(prefix + '/agent/plan')]);
    if (version === scopeVersion.current) { setAgentProfile(profile); setAgentPlan(plan.plan); }
  }
  async function evaluateAgentPlan() {
    const version = scopeVersion.current;
    if (!agentPlan || agentPlan.status !== 'active') {
      const profile = await api<AgentProfile>(prefix + '/agent/profile');
      if (version === scopeVersion.current) setAgentProfile(profile);
      return;
    }
    const plan = await api<AgentPlan>(prefix + '/agent/plans/' + encodeURIComponent(agentPlan.plan_id) + '/evaluate', 'POST');
    if (version !== scopeVersion.current) return;
    setAgentPlan(plan);
    const profile = await api<AgentProfile>(prefix + '/agent/profile');
    if (version === scopeVersion.current) setAgentProfile(profile);
  }
  async function createAgentPlan() {
    const version = scopeVersion.current;
    const plan = await api<AgentPlan>(prefix + '/agent/plan', 'POST');
    if (version !== scopeVersion.current) return;
    setAgentPlan(plan);
    await refreshAgent();
  }
  async function markMaterialReviewed(task: AgentTask) {
    if (!agentPlan) return;
    const version = scopeVersion.current;
    const path = '/agent/plans/' + encodeURIComponent(agentPlan.plan_id) + '/tasks/' + encodeURIComponent(task.task_id) + '/reviewed';
    const result = await api<AgentPlan>(prefix + path, 'POST');
    if (version === scopeVersion.current) setAgentPlan(result);
  }
  async function generateWithPlanFallback<T>(path: string, topic: string, payload: unknown): Promise<T> {
    const version = scopeVersion.current;
    setFailedGeneration(null);
    try {
      const result = await api<T>(prefix + path, 'POST', payload);
      if (version !== scopeVersion.current) throw new DOMException('Course or session changed', 'AbortError');
      return result;
    } catch (reason) {
      if (version === scopeVersion.current && plannedGeneration && plannedGeneration.topic === topic && reason instanceof LearningApiError
        && [409, 422, 429, 502, 503, 504].includes(reason.status)) setFailedGeneration(plannedGeneration);
      throw reason;
    }
  }
  function openTutorReview(task: AgentTask) {
    const source = task.source_materials.find(item => item.document_id && publications.some(doc => doc.document_id === item.document_id));
    const canonicalTopic = agentProfile?.topic_catalog?.find(topic => topic.topic_id === task.topic_id)?.topic;
    const mistake = agentProfile?.wrong_answers.find(answer => answer.topic === task.topic || answer.topic === canonicalTopic);
    const mistakeContext = mistake
      ? ` Gần đây em trả lời chưa đúng câu: “${mistake.question}” Em đã chọn: “${mistake.selected_answer || 'chưa ghi nhận'}”; đáp án đã đối chiếu: “${mistake.correct_answer || 'chưa có'}”. Hãy giải thích ngắn gọn vì sao lựa chọn chưa đúng, nêu khái niệm đúng và đưa một ví dụ ngắn nếu học liệu được chọn có hỗ trợ; nếu không có ví dụ trong nguồn, hãy nói rõ.`
      : '';
    setQuestion(`Giúp tôi ôn tập chủ đề ${task.topic}${source?.pages ? ` trong trang ${source.pages}` : ''}, dựa trên học liệu ACTIVE.${mistakeContext}`);
    setChatDoc(source?.document_id ?? '');
    setFailedGeneration(null);
    navigate('Trợ lý AI');
  }
  function openPlanTask(task: AgentTask) {
    const source = task.source_materials.find(item => item.document_id && publications.some(doc => doc.document_id === item.document_id));
    setFailedGeneration(null);
    if (task.task_type === 'targeted_quiz' || task.task_type === 'diagnostic_quiz') {
      setPlannedGeneration(task);
      setQuizTopic(task.topic); setQuizCount(1); setQuizDoc(source?.document_id ?? ''); if (task.quiz_difficulty) setDifficulty(task.quiz_difficulty); navigate('Luyện tập'); return;
    }
    if (task.task_type === 'generate_flashcard') {
      setPlannedGeneration(task);
      setFlashcardTopic(task.topic); setFlashcardCount(1); setFlashcardDoc(source?.document_id ?? '');
      if (task.flashcard_difficulty) setDifficulty(task.flashcard_difficulty);
      setMessage(`Bộ thẻ được chọn theo chủ đề ${task.topic} và học liệu của nhiệm vụ.`); navigate('Thẻ ôn tập'); return;
    }
    setPlannedGeneration(null);
    if (task.task_type === 'tutor_review') { openTutorReview(task); return; }
    if (['review_material', 'introductory_material'].includes(task.task_type)) {
      if (!source) { setError('Tài liệu của nhiệm vụ này không còn ACTIVE hoặc không khả dụng.'); return; }
      void openMaterialFile(publications.find(doc => doc.document_id === source.document_id)!);
      return;
    }
    setMessage('');
    navigate('Học liệu');
  }
  function navigate(next: Tab) { setTab(next); setMobileNav(false); setError(''); }
  useEffect(() => () => { chatAbortRef.current?.abort(); }, []);

  return <div className="app-shell">
    <header className="header">
      <button className="mobile-menu" aria-label="Mở điều hướng" aria-expanded={mobileNav} onClick={() => setMobileNav(open => !open)}>☰</button>
      <div className="brand"><span className="brandmark">D</span><div><strong>DeepTutor</strong><small>Ứng dụng minh họa tích hợp Moodle</small></div></div>
      <span className="testbadge">Backend kiểm thử</span>
      {authenticated && <div className="user-area"><span>{userId ? `Moodle ID ${userId}` : 'Tài khoản đã xác thực'}</span><button className="ghost" onClick={() => void logout()}>Đăng xuất</button></div>}
    </header>
    {!authenticated ? <main className="login-layout">
      <section className="panel login-panel"><p className="eyebrow">CHÀO MỪNG BẠN</p><h1>Học tập cùng DeepTutor</h1><p>Kết nối học phần Moodle và khai thác học liệu bạn được cấp quyền.</p>
        {demoAccounts.length > 0 && <section className="quick-login" aria-labelledby="quick-login-title">
          <h2 id="quick-login-title">Đăng nhập nhanh</h2><p className="hint">Chọn tài khoản demo đã được cấu hình trên máy này.</p>
          <div className="quick-account-list">{demoAccounts.map(account => <button className="quick-account" type="button" key={account.key} disabled={busy} onClick={() => void quickLogin(account.key)} aria-label={`${account.label}: ${account.description}`}>
            <span className="quick-account-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">{account.icon === 'teacher' ? <><path d="M3 5h18v12H3z"/><path d="M8 21h8M12 17v4M7 9h10"/></> : <><path d="m12 3 9 5-9 5-9-5 9-5Z"/><path d="M7 11v5c3 3 7 3 10 0v-5M21 8v6"/></>}</svg></span>
            <span className="quick-account-copy"><strong>{quickLoginKey === account.key ? 'Đang xác thực…' : account.label}</strong><small>{account.description}</small></span><span className="quick-account-arrow" aria-hidden="true">→</span>
          </button>)}</div>
          {quickLoginError && <div className="error quick-login-error" role="alert">{quickLoginError}</div>}
          <div className="quick-login-divider"><span>Hoặc đăng nhập thủ công</span></div>
        </section>}
        <form onSubmit={login}><label htmlFor="token">Token Moodle cá nhân</label><input id="token" type="password" autoComplete="off" value={token} onChange={event => setToken(event.target.value)} required placeholder="Dán token Moodle đã được cấp" />
          <p className="hint">Token chỉ được dùng để xác thực phiên; không hiển thị lại sau khi đăng nhập.</p>{error && <div className="error" role="alert">{error}</div>}
          <button className="primary full-width" disabled={busy}>{busy ? 'Đang xác thực…' : 'Đăng nhập bằng Moodle'}</button>
        </form>
      </section>
      <aside className="intro"><p className="eyebrow">KHÔNG GIAN HỌC TẬP</p><h2>Học liệu, hỏi đáp và ôn tập trong cùng một nơi.</h2>
        <ol><li>Đăng nhập bằng token Moodle được cấp.</li><li>Chọn học phần bạn được phép truy cập.</li><li>Hỏi đáp trên tài liệu đã ACTIVE, luyện Quiz và ôn thẻ.</li></ol>
        <p>DeepTutor là ứng dụng minh họa phục vụ đồ án, không phải website LMS chính thức.</p>
      </aside>
    </main> : <div className="learning-layout">
      <aside className={`sidebar ${mobileNav ? 'sidebar-open' : ''}`} aria-label="Điều hướng học tập">
        <div className="sidebar-course"><span className="eyebrow">HỌC PHẦN HIỆN TẠI</span><strong>{selectedCourseName || 'Chưa có học phần'}</strong>
          {courseOptions.length > 1 && <label htmlFor="course-select">Chuyển học phần</label>}
          {courseOptions.length > 1 && <select id="course-select" value={course} disabled={busy} onChange={event => { clearScope(); setCourse(event.target.value); }}>{courses.map(item => <option key={item.course_key} value={item.course_key}>{courseDisplayName(item)}</option>)}</select>}
        </div>
        <nav aria-label="Điều hướng chính">{tabs.map(item => <button key={item.label} className={tab === item.label ? 'nav-active' : ''} aria-current={tab === item.label ? 'page' : undefined} onClick={() => navigate(item.label)}><span aria-hidden="true">{item.mark}</span>{item.label}</button>)}</nav>
        <div className="sidebar-footer"><span className="status-dot"/> Moodle · Học phần được xác thực</div>
      </aside>
      {mobileNav && <button className="nav-scrim" aria-label="Đóng điều hướng" onClick={() => setMobileNav(false)} />}
      <main className="main-area">
        <div className="topbar"><div className="breadcrumb">DeepTutor <span>/</span> Học phần <span>/</span> <strong>{selectedCourseName || 'Chưa có học phần'}</strong> <span>/</span> {tab}</div>
          <label className="course-picker">Học phần<select value={course} disabled={busy || courses.length < 2} onChange={event => { clearScope(); setCourse(event.target.value); }}>{courses.map(item => <option key={item.course_key} value={item.course_key}>{courseDisplayName(item)}</option>)}</select></label>
        </div>
        {courses.length === 0 && <div className="empty-state"><h1>Chưa có học phần được cấp quyền</h1><p>Tài khoản đã xác thực nhưng Moodle hiện không trả về học phần khả dụng.</p><button onClick={() => void logout()}>Đăng xuất</button></div>}
        {error && <div className="error page-alert" role="alert">{error}{failedGeneration && publications.length > 0 && <div className="actions">
          <button className="secondary" onClick={() => { setFailedGeneration(null); navigate('Học liệu'); }}>Xem học liệu chính thức</button>
          <button className="secondary" onClick={() => openTutorReview(failedGeneration)}>Ôn chủ đề với Trợ lý AI</button>
        </div>}</div>}{message && <div className="notice page-alert" role="status">{message}</div>}
        {loading ? <div className="panel loading" role="status"><span className="spinner"/> Đang tải dữ liệu học phần…</div> : course && <>
          {tab === 'Tổng quan' && <section className="page-content">
            <div className="page-heading"><div><p className="eyebrow">TỔNG QUAN HỌC PHẦN</p><h1>Chào mừng bạn trở lại</h1><p>Học phần {selectedCourseName} · Nội dung hiển thị theo quyền Moodle của phiên hiện tại.</p></div><span className="capability-pill">{canSync ? 'Có quyền đồng bộ học liệu' : 'Quyền xem và học'}</span></div>
            <div className="stats"><article><span className="stat-icon">▤</span><strong>{progress?.summary.accessible_document_count ?? publications.length}</strong><span>Học liệu</span></article><article><span className="stat-icon">☑</span><strong>{progress?.summary.completed_quiz_attempts ?? '—'}</strong><span>Quiz hoàn thành</span></article><article><span className="stat-icon">▱</span><strong>{progress?.summary.reviewed_flashcards ?? '—'}</strong><span>Lượt ôn tập</span></article></div>
            <div className="overview-grid"><section className="panel"><div className="section-title"><span/>Tiếp tục học tập</div><div className="action-grid">{tabs.slice(2).map(item => <button className="action-card" key={item.label} onClick={() => navigate(item.label)}><span aria-hidden="true">{item.mark}</span><strong>{item.label}</strong><small>{item.label === 'Trợ lý AI' ? 'Giải đáp dựa trên học liệu' : item.label === 'Luyện tập' ? 'Kiểm tra kiến thức' : item.label === 'Thẻ ôn tập' ? 'Củng cố kiến thức' : 'Theo dõi kết quả học tập'}</small></button>)}</div></section>
              <section className="panel ready-panel"><div className="section-title"><span/>Học liệu đã sẵn sàng</div>{publications.length ? <ul className="ready-list">{publications.map(doc => <li key={doc.document_id}><span aria-hidden="true">▤</span><strong>{doc.filename || 'Tài liệu đã xác minh'}</strong><span className="pill">ACTIVE</span></li>)}</ul> : <p className="empty">Chưa có tài liệu ACTIVE trong học phần này.</p>}<button className="text-button" onClick={() => navigate('Học liệu')}>Mở danh sách học liệu →</button></section></div>
          </section>}
          {tab === 'Học liệu' && <section className="page-content"><div className="page-heading"><div><p className="eyebrow">HỌC PHẦN {selectedCourseName}</p><h1>Học liệu</h1><p>Tài liệu ACTIVE có thể dùng trong AI Tutor và hoạt động học tập.</p></div></div><section className="panel"><div className="section-title"><span/>Tài liệu đã sẵn sàng</div>{publications.length ? <div className="document-list">{publications.map(doc => <article key={doc.document_id}><div><span className="doc-icon">▤</span><div><strong>{doc.filename || 'Tài liệu đã xác minh'}</strong><small>Nguồn đã xác minh · trạng thái ACTIVE · {doc.filename?.split('.').pop()?.toUpperCase() || 'Tài liệu'}</small></div></div><div className="actions"><span className="pill">ACTIVE</span><button className="secondary" onClick={() => void openMaterialFile(doc)}>{/\.pdf$/i.test(doc.filename || '') ? 'Đọc tài liệu' : 'Mở tài liệu'}</button><button onClick={() => void openMaterialFile(doc, undefined, true)}>Tải xuống</button></div></article>)}</div> : <p className="empty">Chưa có tài liệu ACTIVE trong học phần này.</p>}</section>
            {canSync && resources.length > 0 && <section className="panel"><div className="section-title"><span/>Tài nguyên Moodle</div><p>Đồng bộ chỉ báo hoàn tất khi tài liệu xuất hiện trong danh sách ACTIVE.</p><div className="document-list">{resources.map(doc => { const active = publications.some(pub => pub.document_id === doc.document_id); return <article key={doc.document_id}><div><span className="doc-icon">▤</span><div><strong>{doc.filename || 'Tài liệu Moodle'}</strong><small>{active ? 'Đã ACTIVE' : 'Chưa đồng bộ'}</small></div></div>{active ? <button className="secondary" disabled={busy} onClick={() => setPendingUnpublish(doc)}>Hủy đồng bộ</button> : <button disabled={busy} onClick={() => void syncDocument(doc)}>{busy && syncingDocumentId === doc.document_id ? 'Đang đồng bộ…' : 'Đồng bộ'}</button>}</article>; })}</div></section>}</section>}
          {tab === 'Trợ lý AI' && <section className="page-content"><div className="page-heading"><div><p className="eyebrow">HỎI ĐÁP TỪ HỌC LIỆU</p><h1>Trợ lý AI</h1><p>Câu trả lời chỉ hiển thị khi có trích dẫn phù hợp với học liệu.</p></div><button className="secondary clear-history" onClick={() => void clearTutorHistory()} disabled={!history.length && !chatPending}>Xóa lịch sử</button></div><section className="panel tutor-panel"><div className="conversation" aria-live="polite">{history.length ? history.map((item, index) => <div key={index} className="exchange"><div className="user-message"><strong>Bạn</strong><p>{item.question}</p></div><div className="assistant-message"><strong>DeepTutor</strong><MarkdownAnswer text={item.response?.answer || 'Chưa có nội dung trả lời.'}/>{item.response?.sources?.length ? <div className="sources"><strong>Nguồn tham khảo</strong>{sourceGroups(item.response.sources).map((source, i) => { const ids = [...new Set(source.chunks.map(chunk => chunk.document_id).filter((id): id is string => Boolean(id)))]; const document = ids.length === 1 ? publications.find(doc => doc.document_id === ids[0]) : undefined; const pageValues = [...source.pages]; const page = pageValues.length === 1 && /^\d+$/.test(pageValues[0]) ? Number(pageValues[0]) : undefined; const label = `${source.title}${source.pages.size ? ` · trang ${[...source.pages].join(', ')}` : ''}`; return document ? <button className="text-button" key={`${source.title}-${i}`} onClick={() => void openMaterialFile(document, page)}>{label} ↗</button> : <span key={`${source.title}-${i}`}>{label}</span>; })}</div> : null}</div></div>) : <div className="empty tutor-empty"><strong>Bắt đầu từ một câu hỏi</strong><span>Hỏi về khái niệm trong tài liệu ACTIVE của học phần {selectedCourseName}.</span></div>}</div>
              <form className="chat-form" onSubmit={event => { event.preventDefault(); const submitted = question.trim(); if (!submitted || chatPending) return; void sendTutorQuestion(submitted); }}><label htmlFor="chat-document">Tài liệu truy xuất</label><select id="chat-document" value={chatDoc} disabled={!publications.length || chatPending} onChange={event => setChatDoc(event.target.value)}><option value="">Toàn bộ học liệu ACTIVE</option>{publications.map(doc => <option key={doc.document_id} value={doc.document_id}>{doc.filename || 'Tài liệu đã xác minh'}</option>)}</select><label htmlFor="question">Câu hỏi của bạn</label><div className="chat-compose"><textarea id="question" value={question} onChange={event => setQuestion(event.target.value)} required placeholder="Nhập câu hỏi về học liệu…"/><button className="primary" disabled={chatPending || !question.trim()}>{chatPending ? 'Đang tìm…' : 'Gửi câu hỏi'}</button></div></form></section></section>}
          {tab === 'Luyện tập' && <section className="page-content"><div className="page-heading"><div><p className="eyebrow">ÔN TẬP KIẾN THỨC</p><h1>Luyện tập Quiz</h1><p>Câu hỏi được tạo từ học liệu ACTIVE và kiểm tra grounding ở backend.</p></div></div><section className="panel"><div className="section-title"><span/>Tạo bài luyện tập</div><form className="quiz-config" onSubmit={event => { event.preventDefault(); void action(async () => { const scope = quizDoc ? { scope_mode: 'chapter', chapter_id: quizDoc } : { scope_mode: 'course', chapter_id: null }; const topic = quizTopic.trim(); const created = await generateWithPlanFallback<Quiz>('/quizzes', topic, { question: topic || generationQuestion(quizDoc, 'quiz'), ...(topic ? { topic } : {}), count: quizCount, difficulty, ...scope }); setQuiz(created); setAnswers({}); setGrade(null); setReview(null); }); }}>
              <label htmlFor="quiz-document">Học liệu</label><select id="quiz-document" value={quizDoc} disabled={!publications.length || busy} onChange={event => setQuizDoc(event.target.value)}><option value="">Toàn bộ học liệu ACTIVE</option>{publications.map(doc => <option key={doc.document_id} value={doc.document_id}>{doc.filename || 'Tài liệu đã xác minh'}</option>)}</select>
              <label htmlFor="quiz-topic">Chủ đề trọng tâm (tùy chọn)<input id="quiz-topic" type="text" maxLength={256} value={quizTopic} onChange={event => setQuizTopic(event.target.value)} placeholder="Ví dụ: Lệnh break trong vòng lặp Python"/></label>
              <label htmlFor="quiz-count">Số câu hỏi<input id="quiz-count" type="number" min={1} max={20} step={1} value={quizCount} onChange={event => setQuizCount(Math.max(1, Math.min(20, Number(event.target.value) || 1)))}/></label>
              <div className="segmented" role="group" aria-label="Chọn nhanh số câu hỏi">{[5, 10, 15, 20].map(count => <button type="button" key={count} aria-pressed={quizCount === count} className={quizCount === count ? 'selected' : ''} onClick={() => setQuizCount(count)}>{count} câu</button>)}</div>
              <label htmlFor="difficulty">Độ khó<select id="difficulty" value={difficulty} onChange={event => setDifficulty(event.target.value as typeof difficulty)}><option value="easy">Cơ bản</option><option value="medium">Trung bình</option><option value="hard">Nâng cao</option><option value="mixed">Kết hợp</option></select></label>
              <button className="primary" disabled={busy || publications.length === 0}>{busy ? 'Đang tạo bài…' : 'Tạo bài luyện tập'}</button>
              {!publications.length && <p className="hint">{loading ? 'Đang kiểm tra học liệu ACTIVE của học phần…' : 'Học phần chưa có học liệu ACTIVE. Hãy chọn học phần có tài liệu đã xác minh trước khi tạo Quiz.'}</p>}
            </form>
            {quiz?.assessment_mode && <p className="hint">{quiz.assessment_mode === 'reviewed' ? 'Câu hỏi đã được duyệt và đối chiếu với học liệu.' : quiz.source_mode === 'curated_bank' ? 'Câu hỏi từ ngân hàng biên soạn, đang chờ giảng viên duyệt; chỉ dùng để luyện tập và không tính vào mức thành thạo đã đánh giá.' : 'Câu hỏi luyện tập do AI tạo, không tính vào mức thành thạo đã đánh giá.'}</p>}
            {quiz && typeof quiz.generated_count === 'number' && typeof quiz.requested_count === 'number' && quiz.generated_count < quiz.requested_count && <p className="hint">Hiện có {quiz.generated_count} câu phù hợp với học phần, học liệu, chủ đề và độ khó đã chọn. Hãy chọn số câu không vượt quá số này.</p>}
            {quiz && !grade && <form className="quiz-questions" onSubmit={event => { event.preventDefault(); if (busy) return; void action(async () => { const attempt = await api<{ attempt_id: string }>('/learning/quizzes/' + quiz.quiz_id + '/attempts', 'POST'); const result = await api<Result>('/learning/attempts/' + attempt.attempt_id + '/submit', 'POST', { answers: quiz.questions.map(item => ({ question_id: item.question_id, selected_option_id: answers[item.question_id] ?? null })) }); setGrade(result); await refreshProgress(); await evaluateAgentPlan(); await refreshAgent(); }); }}>
              <div className="quiz-intro"><span className="pill">{quiz.questions.length}{quiz.requested_count && quiz.requested_count !== quiz.questions.length ? `/${quiz.requested_count}` : ''} câu</span><span>{quizDoc ? publications.find(doc => doc.document_id === quizDoc)?.filename : 'Học liệu của học phần'}</span></div>
              {quiz.questions.map((item, index) => <fieldset key={item.question_id} className="question-card"><legend><span className="question-number">Câu {index + 1}</span><span className="quiz-question-text">{renderQuizText(item.question)}</span></legend><div className="option-list">{item.options.map(option => <label className="option" key={option.id}><input type="radio" name={item.question_id} checked={answers[item.question_id] === option.id} onChange={() => setAnswers(previous => ({ ...previous, [item.question_id]: option.id }))}/><span className="quiz-option-text">{renderQuizText(option.text)}</span></label>)}</div></fieldset>)}
              <button className="primary" disabled={busy || Object.keys(answers).length !== quiz.questions.length}>{busy ? 'Đang nộp bài…' : 'Nộp bài'}</button>
            </form>}
            {grade && <div className="result"><div className="result-score"><span>Kết quả</span><strong>{grade.score_percent}%</strong><p>Đúng {grade.correct_count}/{grade.total_questions} câu</p></div><div className="actions"><button disabled={busy} onClick={() => void action(async () => setReview(await api<Review>('/learning/attempts/' + grade.attempt_id + '/review')))}>Xem giải thích</button>{grade.correct_count < grade.total_questions && <button disabled={busy} onClick={() => void action(async () => { const batch = await api<{ status: string }>('/learning/attempts/' + grade.attempt_id + '/review-flashcards', 'POST'); await refreshCards(); setMessage(batch.status === 'READY' ? 'Đã tạo bộ thẻ ôn cho câu trả lời sai.' : batch.status === 'NO_REVIEW_NEEDED' ? 'Không có câu trả lời sai cần ôn.' : 'Trạng thái bộ ôn: ' + batch.status); navigate('Thẻ ôn tập'); })}>Ôn câu sai bằng thẻ</button>}</div>{review?.results.map((item, index) => <article className="explanation" key={item.question_id}><strong>Câu {index + 1} · Đáp án: {item.correct_answer || 'Đang tải'}</strong><p>{item.explanation || (item.explanation_status ? 'Giải thích chưa khả dụng.' : '')}</p>{item.sources?.map((source, sourceIndex) => { const document = publications.find(candidate => candidate.document_id === source.document_id); return document ? <button className="explanation-source" type="button" key={`${item.question_id}-${sourceIndex}`} onClick={() => void openMaterialFile(document, typeof source.page === 'number' ? source.page : Number(source.page) || undefined)}>Mở nguồn: {source.title || document.filename}{source.page ? ` · trang ${source.page}` : ''}</button> : null; })}</article>)}</div>}
          </section></section>}
          {tab === 'Thẻ ôn tập' && <section className="page-content"><div className="page-heading"><div><p className="eyebrow">ÔN TẬP CÁ NHÂN</p><h1>Thẻ ôn tập</h1><p>{dueCount} thẻ đang cần ôn · {cards.length} thẻ đã lưu</p></div></div><section className="panel flashcard-panel"><div className="section-title"><span/>Bộ thẻ ôn tập</div>
              <form className="create-card-form" onSubmit={event => { event.preventDefault(); void action(async () => {
                const deck = await api<{ requested_count: number; available_count: number; selected_count: number; flashcards: Card[] }>(prefix + '/flashcard-decks', 'POST', {
                  count: flashcardCount, difficulty, topic: flashcardTopic.trim() || undefined,
                  document_id: flashcardDoc || undefined,
                });
                setCards(deck.flashcards.map(card => ({ ...card, chapter_label: card.source?.filename || card.topic || 'Học liệu đã xác minh' })));
                setCardIndex(0); setShown(false);
                setReviewedThisDeck(new Set(deck.flashcards.filter(card => card.reviewed).map(card => card.flashcard_id)));
                setMessage(`Đã chọn ${deck.selected_count}/${deck.requested_count} thẻ ôn tập · ${deck.available_count} thẻ phù hợp.`);
              }); }}>
                <label htmlFor="flashcard-document">Học liệu<select id="flashcard-document" value={flashcardDoc} disabled={!publications.length || busy} onChange={event => setFlashcardDoc(event.target.value)}><option value="">Toàn bộ học liệu ACTIVE</option>{publications.map(doc => <option key={doc.document_id} value={doc.document_id}>{doc.filename || 'Tài liệu đã xác minh'}</option>)}</select></label>
                <label htmlFor="flashcard-topic">Chủ đề trọng tâm (tùy chọn)<input id="flashcard-topic" type="text" maxLength={256} value={flashcardTopic} onChange={event => setFlashcardTopic(event.target.value)} placeholder="Ví dụ: Hàm thư viện và hàm do người dùng định nghĩa"/></label>
                <label htmlFor="flashcard-count">Số thẻ<input id="flashcard-count" type="number" min={1} max={20} step={1} value={flashcardCount} onChange={event => setFlashcardCount(Math.max(1, Math.min(20, Number(event.target.value) || 1)))}/></label>
                <div className="segmented" role="group" aria-label="Chọn nhanh số thẻ">{[5, 10, 15, 20].map(count => <button type="button" key={count} aria-pressed={flashcardCount === count} className={flashcardCount === count ? 'selected' : ''} onClick={() => setFlashcardCount(count)}>{count}</button>)}</div>
                <label htmlFor="flashcard-difficulty">Độ khó<select id="flashcard-difficulty" value={difficulty} onChange={event => setDifficulty(event.target.value as typeof difficulty)}><option value="easy">Cơ bản</option><option value="medium">Trung bình</option><option value="hard">Nâng cao</option><option value="mixed">Kết hợp</option></select></label>
                <button className="secondary" disabled={busy || publications.length === 0}>{busy ? 'Đang chuẩn bị thẻ…' : 'Bắt đầu ôn tập'}</button>
                {!publications.length && <p className="hint">{loading ? 'Đang kiểm tra học liệu ACTIVE của học phần…' : 'Học phần chưa có học liệu ACTIVE. Hãy chọn học phần có tài liệu đã xác minh trước khi ôn tập.'}</p>}
              </form>
              {currentCard ? <><div className="flashcard-meta"><span>{currentCard.topic || currentCard.chapter_label || 'Thẻ học tập'}{currentCard.difficulty ? ` · ${currentCard.difficulty === 'basic' ? 'Cơ bản' : currentCard.difficulty === 'intermediate' ? 'Trung bình' : 'Nâng cao'}` : ''}</span><span>Thẻ {cardIndex + 1}/{cards.length} · Đã đánh giá {reviewedThisDeck.size}/{cards.length}</span></div><div className="flash-progress"><span style={{ width: `${((cardIndex + 1) / cards.length) * 100}%` }}/></div><button className={`flashcard ${shown ? 'revealed' : ''}`} aria-label={shown ? 'Ẩn đáp án thẻ' : 'Xem đáp án'} onClick={() => setShown(value => !value)}><span className="card-face-label">{shown ? 'ĐÁP ÁN' : 'CÂU HỎI'}</span><strong><FlashcardCopy text={shown ? currentCard.back_text : currentCard.front_text}/></strong><small>{shown ? 'Nhấn để ẩn đáp án' : 'Nhấn để xem đáp án'}</small></button>
                {currentCard.source && publications.some(doc => doc.document_id === currentCard.source?.document_id) && <button className="flashcard-source" type="button" onClick={() => { const sourceDoc = publications.find(doc => doc.document_id === currentCard.source?.document_id); if (sourceDoc) void openMaterialFile(sourceDoc, currentCard.source?.pdf_page); }}>Mở PDF: {currentCard.source.filename} · trang {currentCard.source.pdf_page}</button>}
                <div className="card-controls"><button disabled={cardIndex === 0} onClick={() => { setCardIndex(index => Math.max(0, index - 1)); setShown(false); }}>← Trước</button><span>{currentCard.needs_review ? 'Cần ôn' : currentCard.latest_rating ? `Đã đánh giá · ${currentCard.latest_rating}` : 'Chưa đánh giá'}</span><button disabled={cardIndex >= cards.length - 1} onClick={() => { setCardIndex(index => Math.min(cards.length - 1, index + 1)); setShown(false); }}>Tiếp →</button></div>
                {shown && <div className="ratings" aria-label="Đánh giá mức độ ghi nhớ">{([['AGAIN', 'Chưa nhớ'], ['HARD', 'Khó nhớ'], ['GOOD', 'Nhớ tốt'], ['EASY', 'Rất dễ']] as const).map(([rating, label]) => <button disabled={busy} key={rating} onClick={() => void action(async () => {
                  const reviewedId=currentCard.flashcard_id, reviewedIndex=cardIndex;
                  await api('/learning/flashcards/' + reviewedId + '/reviews', 'POST', { rating, review_id: crypto.randomUUID() });
                  setCards(previous => previous.map(card => card.flashcard_id===reviewedId ? {...card,reviewed:true,latest_rating:rating,needs_review:rating==='AGAIN'||rating==='HARD'} : card));
                  const completed=new Set(reviewedThisDeck); completed.add(reviewedId); setReviewedThisDeck(completed);
                  await refreshProgress(); await evaluateAgentPlan(); await refreshAgent(); setShown(false);
                  if (reviewedIndex < cards.length - 1) setCardIndex(reviewedIndex + 1);
                  setMessage(completed.size===cards.length ? 'Hoàn thành ôn tập. Lượt tự đánh giá đã được lưu làm hoạt động practice.' : 'Đã lưu lượt ôn tập và chuyển đến thẻ tiếp theo.');
                })}>{label}</button>)}</div>}
                {reviewedThisDeck.size===cards.length && <p className="hint">Hoàn thành ôn tập · đánh giá tự báo cáo không làm tăng assessed mastery.</p>}
              </> : <p className="empty">Chưa có thẻ trong bộ ôn tập. Chọn học liệu, chủ đề và độ khó rồi bắt đầu.</p>}
            </section></section>}
          {tab === 'Tiến độ học tập' && <section className="page-content"><div className="page-heading"><div><p className="eyebrow">TỔNG KẾT HOẠT ĐỘNG</p><h1>Tiến độ học tập</h1><p>Chỉ số được hiển thị khi backend có dữ liệu học tập tương ứng.</p></div></div>{progress ? <><div className="stats"><article><span className="stat-icon">▤</span><strong>{progress.summary.accessible_document_count}</strong><span>Học liệu được phép</span></article><article><span className="stat-icon">☑</span><strong>{progress.summary.completed_quiz_attempts ?? '—'}</strong><span>Quiz hoàn thành</span></article><article><span className="stat-icon">▱</span><strong>{progress.summary.reviewed_flashcards ?? '—'}</strong><span>Lượt ôn thẻ</span></article></div>{masteryReliable && typeof progress.summary.overall_mastery === 'number' ? <section className="panel mastery-summary"><div className="section-title"><span/>Mức thành thạo tổng hợp</div><strong>{Math.round(progress.summary.overall_mastery)}%</strong><div className="mastery-track"><span style={{ width: `${Math.max(0, Math.min(100, progress.summary.overall_mastery))}%` }}/></div></section> : <section className="panel mastery-summary"><div className="section-title"><span/>Mức thành thạo tổng hợp</div><p className="progress-confidence-note">Chưa đủ bằng chứng có độ tin cậy phù hợp để hiển thị mức thành thạo tổng hợp.</p></section>}<section className="panel"><div className="section-title"><span/>Theo học liệu</div>{progress.documents.length ? <div className="progress-list">{progress.documents.map((document, index) => <article className="progress-item" key={`${document.title}-${index}`}><div className="progress-title"><strong>{document.title}</strong><span>{document.activity_count ? `${document.activity_count} hoạt động` : 'Chưa có hoạt động học tập'}</span></div>{typeof document.mastery_score === 'number' && (document.confidence === 'MEDIUM' || document.confidence === 'HIGH') ? <><div className="mastery-track"><span style={{ width: `${Math.max(0, Math.min(100, document.mastery_score))}%` }}/></div><small>Mức thành thạo {Math.round(document.mastery_score)}%</small></> : document.confidence === 'LOW' ? <p className="progress-confidence-note">Độ tin cậy còn thấp với {document.activity_count} hoạt động; chưa hiển thị mức thành thạo.</p> : null}{document.recommendation?.reason && <p className="recommendation">{document.recommendation.reason}</p>}</article>)}</div> : <p className="empty">Chưa có học liệu hoặc dữ liệu tiến độ.</p>}</section></> : <p className="empty">Chưa có dữ liệu tiến độ.</p>}</section>}
          {tab === 'Kế hoạch cá nhân' && <LearningDashboard
            course={course} profile={agentProfile} plan={agentPlan} busy={busy}
            hasMaterials={publications.length > 0}
            update={() => void action(agentPlan?.status === 'active' ? evaluateAgentPlan : createAgentPlan)}
            open={openPlanTask}
            acknowledge={task => void action(() => markMaterialReviewed(task))}
          />}
        </>}
      </main>
    </div>}
    {pendingUnpublish && <div className="confirm-backdrop"><section className="confirm-dialog" role="alertdialog" aria-modal="true" aria-labelledby="unpublish-title" aria-describedby="unpublish-description" onKeyDown={event => { if (event.key === 'Escape' && !busy) setPendingUnpublish(null); }}><h2 id="unpublish-title">Hủy đồng bộ học liệu?</h2><p id="unpublish-description"><strong>{pendingUnpublish.filename || 'Tài liệu này'}</strong> sẽ không còn ACTIVE và sẽ bị loại khỏi retrieval, AI Tutor, Quiz và Flashcard mới. Tài liệu Moodle, Quiz, thẻ ôn tập, tiến độ và lịch sử hiện có không bị xóa.</p><div className="confirm-actions"><button type="button" className="secondary" autoFocus disabled={busy} onClick={() => setPendingUnpublish(null)}>Quay lại</button><button type="button" className="danger-button" disabled={busy} onClick={() => void unpublishDocument(pendingUnpublish)}>{busy ? 'Đang hủy đồng bộ…' : 'Xác nhận hủy đồng bộ'}</button></div></section></div>}
    <footer>DeepTutor · Ứng dụng minh họa tích hợp Moodle phục vụ đồ án</footer>
  </div>;
}
