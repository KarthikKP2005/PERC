import { useCallback, useEffect, useState } from 'react';
import { fetchAdminAnalyticsOverview, type AdminAnalyticsOverview } from '../api/client';
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews';

export function PerformancePage() {
  const [data, setData] = useState<AdminAnalyticsOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await fetchAdminAnalyticsOverview());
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
    </div>
  );
}
