import { useCallback, useEffect, useState } from 'react';
import {
  AlertTriangle,
  BookOpen,
  Calendar,
  CheckCircle2,
  GraduationCap,
  Layers,
  TrendingUp,
  Users,
} from 'lucide-react';
import { fetchAdminOverview, type AdminOverview } from '../api/client';
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews';

export function DashboardPage() {
  const [data, setData] = useState<AdminOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const overview = await fetchAdminOverview();
      setData(overview);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load admin overview.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <LoadingState message="Loading institutional overview..." />;
  if (error) return <ErrorState message={error} onRetry={() => void load()} />;
  if (!data) {
    return (
      <EmptyState
        title="No overview metrics yet"
        description="Onboard students, teachers, and CBSE Class 10 subjects to view institutional metrics."
      />
    );
  }

  const activeSubjectsCount =
    data.active_subjects_count ?? data.subject_summaries?.length ?? 0;

  const metrics = [
    { label: 'Total Students', value: String(data.total_students), icon: GraduationCap },
    { label: 'Total Teachers', value: String(data.total_teachers), icon: Users },
    { label: 'Active Subjects', value: String(activeSubjectsCount), icon: BookOpen },
    { label: 'Active Batches', value: String(data.active_batches), icon: Layers },
    {
      label: 'Attendance Rate',
      value: data.attendance_pct !== null ? `${data.attendance_pct}%` : 'No records yet',
      icon: CheckCircle2,
    },
    {
      label: 'Overall Performance',
      value: data.overall_performance_pct !== null ? `${data.overall_performance_pct}%` : 'No tests yet',
      icon: TrendingUp,
    },
    {
      label: 'Students Requiring Intervention',
      value: String(data.interventions_pending),
      icon: AlertTriangle,
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900">Admin Dashboard Overview</h2>
        <p className="text-sm text-slate-500">
          Real-time institutional metrics synchronized from Supabase PostgreSQL.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {metrics.map(({ label, value, icon: Icon }) => (
          <div
            key={label}
            className="flex items-center justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <div>
              <p className="text-xs font-medium text-slate-500">{label}</p>
              <p className="mt-1 text-2xl font-bold text-slate-900">{value}</p>
            </div>
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
              <Icon className="h-5 w-5" />
            </div>
          </div>
        ))}
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-center gap-2">
          <BookOpen className="h-5 w-5 text-brand-600" />
          <h3 className="text-base font-semibold text-slate-900">
            Active Subjects ({activeSubjectsCount})
          </h3>
        </div>
        {!data.subject_summaries || data.subject_summaries.length === 0 ? (
          <EmptyState
            title="No active subjects yet"
            description="Add subjects in Academic Management to start managing chapters and enrollments."
          />
        ) : (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {data.subject_summaries.map((subj) => (
              <div
                key={subj.subject_id}
                className="rounded-lg border border-slate-200 bg-slate-50 p-3.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <p className="text-sm font-semibold text-slate-900">{subj.name}</p>
                  <span className="rounded bg-brand-50 px-2 py-0.5 text-xs font-semibold text-brand-700">
                    {subj.code}
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  {subj.class_name ?? 'Class'} • {subj.chapters_count} chapter(s) •{' '}
                  {subj.enrolled_students_count} student(s)
                </p>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-center gap-2">
          <Calendar className="h-5 w-5 text-brand-600" />
          <h3 className="text-base font-semibold text-slate-900">Upcoming Examinations</h3>
        </div>
        {data.upcoming_examinations.length === 0 ? (
          <EmptyState
            title="No upcoming examinations scheduled"
            description="Schedule upcoming assessments under Reports & Academic Calendar."
          />
        ) : (
          <ul className="divide-y divide-slate-100">
            {data.upcoming_examinations.map((exam) => (
              <li key={exam.id} className="flex items-center justify-between py-3 text-sm">
                <div>
                  <p className="font-medium text-slate-800">{exam.title}</p>
                  <p className="text-xs text-slate-500">{exam.subject_name ?? 'General'}</p>
                </div>
                <span className="rounded-md bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-700">
                  {exam.event_date}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
