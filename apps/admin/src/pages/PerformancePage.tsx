import { useCallback, useEffect, useState } from 'react';
import {
  fetchAdminAIAnalytics,
  fetchAdminAnalyticsOverview,
  fetchAdminDoubts,
  type AdminAIAnalytics,
  type AdminAnalyticsOverview,
  type TopicDoubtRecord,
} from '../api/client';
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews';

export function PerformancePage() {
  const [data, setData] = useState<AdminAnalyticsOverview | null>(null);
  const [doubts, setDoubts] = useState<TopicDoubtRecord[]>([]);
  const [aiStats, setAiStats] = useState<AdminAIAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [overview, doubtRows, aiAnalytics] = await Promise.all([
        fetchAdminAnalyticsOverview(),
        fetchAdminDoubts(),
        fetchAdminAIAnalytics(),
      ]);
      setData(overview);
      setDoubts(doubtRows);
      setAiStats(aiAnalytics);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load analytics.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <LoadingState message="Loading concept and student analytics..." />;
  if (error) return <ErrorState message={error} onRetry={() => void load()} />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900">Performance Analytics</h2>
        <p className="text-sm text-slate-500">
          Concept-level accuracy, struggle indicators, and students requiring academic attention.
        </p>
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="mb-3 text-sm font-semibold text-slate-900">
          Subject Coverage & Performance ({data.subject_analytics?.length ?? 0})
        </h3>
        {!data.subject_analytics || data.subject_analytics.length === 0 ? (
          <EmptyState
            title="No subjects configured yet"
            description="Create subjects in Academic Management to monitor coverage and accuracy."
          />
        ) : (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {data.subject_analytics.map((sa) => (
              <div key={sa.subject_id} className="rounded-lg border border-slate-200 p-3.5">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-sm font-semibold text-slate-900">{sa.subject_name}</p>
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-700">
                    {sa.subject_code}
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  {sa.chapters_count} chapter(s) • {sa.concepts_count} concept(s) •{' '}
                  {sa.enrolled_students_count} enrolled
                </p>
                <p className="mt-2 text-xs font-bold text-brand-700">
                  Avg Accuracy:{' '}
                  {sa.avg_accuracy_pct !== null ? `${sa.avg_accuracy_pct}%` : 'No evaluated attempts yet'}
                </p>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="mb-3 text-sm font-semibold text-slate-900">
          Students Requiring Attention ({data.students_requiring_attention.length})
        </h3>
        {data.students_requiring_attention.length === 0 ? (
          <EmptyState
            title="No students currently flagged"
            description="Students below mastery thresholds (after minimum attempts) appear here."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-2.5">Student</th>
                  <th className="px-4 py-2.5">Class</th>
                  <th className="px-4 py-2.5">Weak Concepts</th>
                  <th className="px-4 py-2.5">Overall Accuracy</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.students_requiring_attention.map((st) => (
                  <tr key={st.student_id}>
                    <td className="px-4 py-2.5 font-semibold text-slate-800">{st.student_name}</td>
                    <td className="px-4 py-2.5 text-xs text-slate-600">{st.class_name ?? '—'}</td>
                    <td className="px-4 py-2.5">
                      <span className="rounded-full bg-rose-100 px-2.5 py-0.5 text-xs font-semibold text-rose-700">
                        {st.weak_concepts_count}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 text-xs text-slate-700">
                      {st.overall_accuracy_pct !== null ? `${st.overall_accuracy_pct}%` : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="mb-3 text-sm font-semibold text-slate-900">Concept-Wise Analytics</h3>
        {data.concept_analytics.length === 0 ? (
          <EmptyState
            title="No concept analytics yet"
            description="Initialize CBSE Class 10 chapters and record student attempts to populate concept metrics."
          />
        ) : (
          <div className="space-y-3">
            {data.concept_analytics.map((c) => (
              <div key={c.concept_id} className="rounded-lg border border-slate-200 p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="text-sm font-semibold text-slate-900">{c.concept_title}</p>
                    <p className="text-xs text-slate-500">
                      {c.subject_name} • {c.chapter_title}
                    </p>
                  </div>
                  <div className="flex items-center gap-3 text-xs">
                    <span className="text-slate-600">Assessed: {c.students_assessed}</span>
                    <span className="rounded bg-amber-100 px-2 py-0.5 font-semibold text-amber-800">
                      Struggling: {c.students_struggling}
                    </span>
                    <span className="font-bold text-slate-800">
                      {c.avg_accuracy_pct !== null ? `${c.avg_accuracy_pct}%` : 'Insufficient data'}
                    </span>
                  </div>
                </div>
                {c.avg_accuracy_pct !== null && (
                  <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full bg-brand-600"
                      style={{ width: `${Math.min(100, Math.max(0, c.avg_accuracy_pct))}%` }}
                    />
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="mb-3 text-sm font-semibold text-slate-900">
          Topic Doubt Clearance ({doubts.length})
        </h3>
        {doubts.length === 0 ? (
          <EmptyState
            title="No student doubts logged yet"
            description="Doubts raised by students on specific concepts and answered by teachers appear here."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-2.5">Topic</th>
                  <th className="px-4 py-2.5">Student</th>
                  <th className="px-4 py-2.5">Doubt Clearance</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5">Teacher Answer</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {doubts.map((d) => (
                  <tr key={d.id}>
                    <td className="px-4 py-2.5">
                      <p className="font-semibold text-slate-800">{d.concept_title}</p>
                      <p className="text-xs text-slate-500">
                        {d.subject_name} • {d.chapter_title}
                      </p>
                    </td>
                    <td className="px-4 py-2.5 text-xs font-medium text-slate-700">{d.student_name}</td>
                    <td className="px-4 py-2.5 text-xs text-slate-700">{d.doubt_text}</td>
                    <td className="px-4 py-2.5">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                          d.status === 'answered'
                            ? 'bg-emerald-100 text-emerald-700'
                            : 'bg-amber-100 text-amber-800'
                        }`}
                      >
                        {d.status}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 text-xs text-slate-700">
                      {d.teacher_answer ? (
                        <div>
                          <p>{d.teacher_answer}</p>
                          <p className="mt-0.5 text-[11px] text-slate-400">
                            By {d.answered_by_teacher_name ?? 'Teacher'}
                          </p>
                        </div>
                      ) : (
                        <span className="text-slate-400">Awaiting teacher reply</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            AI Doubt Session Analytics (Gemini Usage Oversight)
          </h3>
          <p className="text-xs text-slate-500">
            Aggregate usage, token estimates, and API quota/error telemetry (private student chats omitted).
          </p>
        </div>

        {!aiStats ? (
          <EmptyState title="No AI telemetry loaded" description="Telemetry appears once sessions run." />
        ) : (
          <>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-medium text-slate-500">AI Sessions</p>
                <p className="mt-1 text-xl font-bold text-slate-900">{aiStats.total_sessions}</p>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-medium text-slate-500">Total Messages</p>
                <p className="mt-1 text-xl font-bold text-slate-900">{aiStats.total_messages}</p>
                <p className="text-[11px] text-slate-500">
                  {aiStats.student_messages} student • {aiStats.assistant_messages} AI
                </p>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-medium text-slate-500">API Errors / Quota</p>
                <p className="mt-1 text-xl font-bold text-rose-700">
                  {aiStats.api_errors_count} / {aiStats.quota_failures_count}
                </p>
                <p className="text-[11px] text-slate-500">Errors / Quota failures</p>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-medium text-slate-500">Tokens Used</p>
                <p className="mt-1 text-xl font-bold text-slate-900">
                  {aiStats.total_tokens.toLocaleString()}
                </p>
                <p className="text-[11px] text-slate-500">
                  In {aiStats.total_prompt_tokens} • Out {aiStats.total_candidates_tokens}
                </p>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-medium text-slate-500">Approx. Cost (USD)</p>
                <p className="mt-1 text-xl font-bold text-slate-900">
                  ${aiStats.estimated_cost_usd.toFixed(4)}
                </p>
                <p className="text-[11px] text-slate-500">Reference flash estimate</p>
              </div>
            </div>

            <div className="grid gap-4 lg:grid-cols-2">
              <div className="rounded-lg border border-slate-200 p-3">
                <h4 className="mb-2 text-xs font-semibold uppercase text-slate-600">
                  Usage by Subject
                </h4>
                {aiStats.usage_by_subject.length === 0 ? (
                  <p className="text-xs text-slate-500">No AI Doubt sessions started yet.</p>
                ) : (
                  <ul className="divide-y divide-slate-100 text-xs">
                    {aiStats.usage_by_subject.map((s) => (
                      <li key={s.subject_id} className="flex items-center justify-between py-2">
                        <span className="font-semibold text-slate-800">{s.subject_name}</span>
                        <span className="text-slate-600">
                          {s.sessions_count} sessions • {s.messages_count} msgs
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="rounded-lg border border-slate-200 p-3">
                <h4 className="mb-2 text-xs font-semibold uppercase text-slate-600">
                  Usage by Chapter
                </h4>
                {aiStats.usage_by_chapter.length === 0 ? (
                  <p className="text-xs text-slate-500">No chapter usage recorded yet.</p>
                ) : (
                  <ul className="divide-y divide-slate-100 text-xs">
                    {aiStats.usage_by_chapter.map((ch, idx) => (
                      <li
                        key={`${ch.chapter_id ?? 'gen'}-${idx}`}
                        className="flex items-center justify-between py-2"
                      >
                        <div>
                          <p className="font-semibold text-slate-800">{ch.chapter_title}</p>
                          <p className="text-[11px] text-slate-500">{ch.subject_name}</p>
                        </div>
                        <span className="text-slate-600">
                          {ch.sessions_count} sessions • {ch.messages_count} msgs
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          </>
        )}
      </section>
    </div>
  );
}
