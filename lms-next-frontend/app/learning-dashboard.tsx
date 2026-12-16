type Topic = { topic_id: string; topic: string; parent_topic_id?: string | null };
type Evidence = 'reliable' | 'unverified' | 'invalid';
type Answer = { possible_confusion?: string; question: string; topic: string; assessment_quality: Evidence; selected_answer?: string; correct_answer?: string;
  knowledge_entries?: { id: string; title: string; explanation: string; common_mistake: string; correction: string;
    example?: { text: string }; related_activities?: { quiz_ids: string[]; flashcard_ids: string[] };
    authorized_source: { document_id: string; title: string; pdf_pages: number[] } }[] };
export type AgentProfile = {
  quiz_answer_count: number; incorrect_answer_count: number; flashcard_review_count: number;
  overall_mastery: number | null;
  topic_catalog: Topic[];
  topic_mastery: (Topic & { mastery_score: number | null; evidence_count: number; confidence: string })[];
  assessment_quality: Record<Evidence, number>;
  assessment_coverage: { assessed_topics: number; catalog_topics: number; scored_topics: number };
  wrong_answers: Answer[];
  repeated_mistakes: { topic: string; question: string; wrong_count: number; reliable_wrong_count: number;
    possible_misconception?: string; recommendation: string; observed_choices: string[]; correct_answer?: string }[];
  mistake_analysis?: { topic_id?: string; mistake_category: string; evidence_strength: string;
    possible_misunderstanding?: string | null; recommended_remediation: string }[];
  last_activity_at?: string | null; activity_recency_days?: number | null;
  data_sufficiency?: { assessment: string; practice: string; activity: string };
  learning_tasks?: { available: boolean; completed_count: number; pending_count: number };
};
export type AgentTask = { knowledge_id?: string; task_id: string; topic_id: string; topic: string; task_type: string;
  estimated_minutes: number; quiz_difficulty?: 'easy' | 'medium' | 'hard' | 'mixed'; flashcard_difficulty?: 'easy' | 'medium' | 'hard' | 'mixed'; source_materials: { document_id?: string; title?: string; pages?: string | number }[];
  status: string; reason: string; priority?: number; reason_code?: string;
  recommendation_explanation?: string; supporting_evidence?: Record<string, unknown> };
export type AgentPlan = { plan_id: string; status: string; cold_start: boolean; tasks: AgentTask[];
  learning_objectives: string[]; updated_at?: string };

const activities: Record<string, { icon: string; label: string; action: string }> = {
  review_material: { icon: '▤', label: 'Ôn học liệu', action: 'Đọc học liệu' },
  introductory_material: { icon: '▤', label: 'Làm quen học liệu', action: 'Đọc học liệu' },
  tutor_review: { icon: '✳', label: 'Hỏi và tự giải thích', action: 'Học cùng Tutor' },
  targeted_quiz: { icon: '☑', label: 'Luyện tập theo chủ đề', action: 'Làm Quiz' },
  diagnostic_quiz: { icon: '☑', label: 'Đánh giá ban đầu', action: 'Làm Quiz' },
  generate_flashcard: { icon: '▱', label: 'Ôn thẻ phù hợp', action: 'Bắt đầu ôn tập' },
};
const evidenceLabels: Record<Evidence, string> = {
  reliable: 'Đã đối chiếu', unverified: 'Chưa xác minh', invalid: 'Không dùng để đánh giá',
};
const confidenceLabels: Record<string, string> = { LOW:'Thấp', MEDIUM:'Vừa', HIGH:'Cao' };

function Sources({ sources }: { sources: AgentTask['source_materials'] }) {
  const groups = new Map<string, { title: string; pages: Set<string> }>();
  for (const source of sources) {
    const title = source.title || 'Học liệu chính thức';
    const key = source.document_id || title;
    const group = groups.get(key) ?? { title, pages: new Set<string>() };
    if (source.pages != null) group.pages.add(String(source.pages));
    groups.set(key, group);
  }
  return groups.size > 0 && <ul className="agent-sources">{[...groups].map(([key, source]) =>
    <li key={key}>{source.title}{source.pages.size > 0 && ` · trang ${[...source.pages].join(', ')}`}</li>
  )}</ul>;
}

function Knowledge({ profile }: { profile: AgentProfile }) {
  const labels = new Map(profile.topic_catalog?.map(topic => [topic.topic_id, topic]));
  const groups = new Map<string, AgentProfile['topic_mastery']>();
  const catalogParents = new Set((profile.topic_catalog ?? []).map(topic => topic.parent_topic_id).filter((id): id is string => Boolean(id)));
  const topics = profile.topic_mastery.length ? profile.topic_mastery : (profile.topic_catalog ?? [])
    .filter(topic => !catalogParents.has(topic.topic_id))
    .map(topic => ({ ...topic, mastery_score: null, evidence_count: 0, confidence: 'LOW' }));
  for (const topic of topics) {
    let root = labels.get(topic.topic_id);
    if (!root && labels.size) continue;
    while (root?.parent_topic_id && labels.has(root.parent_topic_id)) root = labels.get(root.parent_topic_id);
    const label = root?.topic ?? 'Chủ đề ngoài danh mục';
    groups.set(label, [...(groups.get(label) ?? []), topic]);
  }
  return <section className="panel agent-panel">
    <h2>Bản đồ kiến thức</h2>
    {groups.size === 0 && <p className="hint">Chưa có danh mục chủ đề đã xác minh để hiển thị.</p>}
    {[...groups].map(([label, topics]) => <section className="agent-topic-group" key={label}>
      <h3>{label}</h3>
      {topics.map(topic => <div className="agent-topic" key={topic.topic_id}>
        <div className="agent-line"><strong>{topic.topic}</strong><span>{topic.evidence_count === 0 ? 'Chưa đánh giá' : topic.evidence_count < 5 || topic.mastery_score == null || topic.confidence === 'LOW' ? 'Chưa đủ bằng chứng' : `${topic.mastery_score}%`}</span></div>
        {topic.evidence_count >= 5 && topic.mastery_score != null && topic.confidence !== 'LOW' && <progress max={100} value={topic.mastery_score} aria-label={`Kết quả đã đánh giá: ${topic.topic}`} />}
        <small>{labels.get(topic.parent_topic_id ?? '')?.topic && `${labels.get(topic.parent_topic_id ?? '')?.topic} · `}
          {topic.evidence_count} câu khác nhau đã đối chiếu · cần ít nhất 5 câu{topic.evidence_count > 0 && ` · Độ tin cậy: ${confidenceLabels[topic.confidence] ?? topic.confidence}`}</small>
      </div>)}
    </section>)}
  </section>;
}

export function LearningDashboard({ course, profile, plan, busy, hasMaterials, update, open, acknowledge }: {
  course: string; profile: AgentProfile | null; plan: AgentPlan | null; busy: boolean;
  hasMaterials: boolean; update: () => void; open: (task: AgentTask) => void;
  acknowledge: (task: AgentTask) => void;
}) {
  const tasks = plan?.tasks.filter(task => task.status !== 'superseded') ?? [];
  const archived = plan?.tasks.filter(task => task.status === 'superseded') ?? [];
  const completed = tasks.filter(task => task.status === 'completed').length;
  const next = tasks.filter(task => task.status === 'pending' && activities[task.task_type] && task.source_materials.length)
    .sort((a, b) => (b.priority ?? 0) - (a.priority ?? 0))[0];
  const observed = profile?.repeated_mistakes?.find(group => group.reliable_wrong_count >= 2);
  const coverage = profile?.assessment_coverage;
  const quality = profile?.assessment_quality;
  return <section className="page-content agent-dashboard">
    <header className="page-heading agent-heading">
      <div><p className="eyebrow">HỌC PHẦN {course}</p><h1>Lộ trình học tập của bạn</h1>
        <p>Xem kết quả đã đánh giá và chọn việc học tiếp theo.</p>
        {plan?.updated_at && <small>Cập nhật {new Date(plan.updated_at).toLocaleString('vi-VN')}</small>}
      </div>
      <button className="primary" disabled={busy || !profile} onClick={update}>
        {busy ? 'Đang xử lý…' : plan?.status === 'active' ? 'Cập nhật kế hoạch' : 'Tạo kế hoạch'}
      </button>
    </header>
    <section className="agent-insight"><h2>Nhận xét từ Learning Agent</h2>
      {observed && <p><strong>Đã quan sát:</strong> {observed.reliable_wrong_count} lần trả lời sai cùng một câu đã đối chiếu về {observed.topic}.</p>}
      {observed?.possible_misconception && <p><strong>Giả thuyết:</strong> {observed.possible_misconception}</p>}
      {next ? <p><strong>Ưu tiên:</strong> {next.topic}. {next.recommendation_explanation || next.reason}
        {next.priority != null && <small> · Mức ưu tiên nội bộ {next.priority} (quy tắc thử nghiệm)</small>}</p>
        : <p>{profile ? 'Kế hoạch sẽ gợi ý bước tiếp theo từ học liệu và kết quả hiện có.' : 'Chưa tải được hồ sơ học tập.'}</p>}
      {profile?.data_sufficiency && <small>Dữ liệu: đánh giá {profile.data_sufficiency.assessment}, practice {profile.data_sufficiency.practice}, hoạt động {profile.data_sufficiency.activity}.</small>}
      {profile?.learning_tasks?.available && <small> Kế hoạch đã lưu: {profile.learning_tasks.completed_count} hoàn thành, {profile.learning_tasks.pending_count} đang chờ.</small>}
    </section>
    {profile && <section className="agent-metrics" aria-label="Tổng quan học tập">
      <article><span>Mức thành thạo đã đánh giá</span><strong>{profile.overall_mastery == null ? 'Chưa đủ dữ liệu' : `${profile.overall_mastery}%`}</strong>
        <small>{coverage?.scored_topics ?? 0} chủ đề đủ bằng chứng để tổng hợp</small></article>
      <article><span>Câu Quiz đã trả lời</span><strong>{profile.quiz_answer_count}</strong><small>{profile.incorrect_answer_count} câu trả lời sai</small></article>
      <article><span>Lượt ôn thẻ</span><strong>{profile.flashcard_review_count}</strong><small>Kết quả tự đánh giá</small></article>
      <article><span>Độ phủ đánh giá</span><strong>{coverage?.catalog_topics ? `${coverage.assessed_topics}/${coverage.catalog_topics}` : 'Chưa có danh mục'}</strong>
        <small>Chủ đề trong danh mục có câu đã đối chiếu</small></article>
    </section>}
    <div className="agent-grid">
      <section className="panel agent-panel agent-plan"><div className="agent-line"><h2>Lộ trình học tập</h2><strong>{completed}/{tasks.length} hoàn tất</strong></div>
        {tasks.length > 0 && <progress max={tasks.length} value={completed} aria-label="Số hoạt động hoàn tất" />}
        {plan?.cold_start && <p className="hint">Bắt đầu với học liệu chính thức. Chưa có lịch sử để xác định điểm yếu.</p>}
        {!tasks.length && <p className="hint">{plan ? 'Chưa có hoạt động khả dụng.' : 'Chưa có kế hoạch đã lưu.'}</p>}
        <ol className="agent-task-list">{tasks.map(task => {
          const activity = activities[task.task_type];
          const available = hasMaterials && !!activity && task.status === 'pending' && task.source_materials.length > 0;
          return <li key={task.task_id} className={task === next ? 'agent-next' : ''}>
            <span className="agent-task-icon" aria-hidden="true">{task.status === 'completed' ? '✓' : activity?.icon ?? '—'}</span>
            <div><strong>{task.topic}</strong><small>{activity?.label ?? 'Hoạt động'} · Ước tính {task.estimated_minutes} phút</small>
              <p>{task.reason}</p><Sources sources={task.source_materials} /></div>
            <div className="agent-task-actions">{available
              ? <><button className={task === next ? 'primary' : 'secondary'} disabled={busy} onClick={() => open(task)}>{activity.action}</button>
                {['review_material', 'introductory_material', 'tutor_review'].includes(task.task_type) &&
                  <button className="text-button" disabled={busy} onClick={() => acknowledge(task)}>Đánh dấu đã ôn</button>}</>
              : <small>{task.status === 'completed' ? 'Hoàn tất' : 'Chưa có nguồn phù hợp. Hãy xem mục Học liệu.'}</small>}</div>
          </li>;
        })}</ol>
        {archived.length > 0 && <details><summary>Đã thay thế ({archived.length})</summary>
          <ul>{archived.map(task => <li key={task.task_id}>{task.topic} · {activities[task.task_type]?.label}</li>)}</ul></details>}
      </section>
      {profile && <Knowledge profile={profile} />}
    </div>
    {profile && <section className="panel agent-panel agent-mistakes"><h2>Điểm cần ôn lại</h2>
      {quality && <p className="hint">{quality.reliable} lượt trả lời đã đối chiếu · {quality.unverified} chưa xác minh · {quality.invalid} không dùng để đánh giá</p>}
      {profile.repeated_mistakes?.length ? profile.repeated_mistakes.map((group, index) => <details key={`${group.topic}-${index}`}>
        <summary><strong>{group.topic}</strong> · {group.wrong_count} lần sai cùng câu</summary>
        <p>{group.question}</p><p>{group.recommendation}</p>
        {group.possible_misconception && <p><strong>Giả thuyết:</strong> {group.possible_misconception}</p>}
        {group.observed_choices.length > 0 && <p><strong>Đáp án đã chọn:</strong> {group.observed_choices.join(' · ')}</p>}
        {group.correct_answer && <p><strong>Đáp án đã đối chiếu:</strong> {group.correct_answer}</p>}
      </details>) : <p className="hint">Chưa ghi nhận câu nào trả lời sai nhiều lần.</p>}
      {profile.wrong_answers.length > 0 && <details><summary>Lịch sử câu trả lời sai ({profile.wrong_answers.length})</summary>
        {profile.wrong_answers.map((answer, i) => <article key={i}>
          <strong>{answer.topic} · {evidenceLabels[answer.assessment_quality] ?? 'Chưa xác minh'}</strong>
          <p>{answer.question}</p><small>Đã chọn: {answer.selected_answer || '—'} · Đáp án đã lưu: {answer.correct_answer || '—'}</small>
          {answer.possible_confusion && <p>{answer.possible_confusion}</p>}
          {!answer.knowledge_entries?.length && <p>Chưa xác minh được lời giải phù hợp. Hãy đối chiếu học liệu chính thức của học phần.</p>}
          {answer.knowledge_entries?.map(entry => <section key={entry.id} className="agent-knowledge-remediation">
            <h3>{entry.title}</h3><p>{entry.explanation}</p>{entry.common_mistake && <p><strong>Điểm dễ nhầm</strong> · {entry.common_mistake}</p>}
            {entry.correction && <p><strong>Điều chỉnh</strong> · {entry.correction}</p>}
            {entry.example?.text && (entry.example.text.startsWith("```") ? <pre className="markdown-code-block"><code>{entry.example.text.split("\n").slice(1,-1).join("\n")}</code></pre> : <p>{entry.example.text}</p>)}
            <small>Nguồn: <a target="_blank" rel="noreferrer"
              href={`/api/backend/learning/courses/${encodeURIComponent(course)}/documents/${encodeURIComponent(entry.authorized_source.document_id)}/file#page=${entry.authorized_source.pdf_pages[0]}`}>
              {entry.authorized_source.title} · trang {entry.authorized_source.pdf_pages.join(', ')}</a></small>
            {!!entry.related_activities?.quiz_ids.length && <p><strong>Quiz liên quan:</strong> {entry.related_activities.quiz_ids.join(', ')}</p>}
            {!!entry.related_activities?.flashcard_ids.length && <p><strong>Flashcard liên quan:</strong> {entry.related_activities.flashcard_ids.join(', ')}</p>}
          </section>)}
        </article>)}
      </details>}
    </section>}
  </section>;
}
