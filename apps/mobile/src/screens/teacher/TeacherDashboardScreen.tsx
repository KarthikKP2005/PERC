import { useCallback, useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { fetchTeacherOverview, type TeacherOverview } from '../../api/client';
import {
  EmptyState,
  ErrorState,
  LoadingState,
  MetricCard,
  ScreenContainer,
} from '../../components/StateViews';

export function TeacherDashboardScreen() {
  const [data, setData] = useState<TeacherOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await fetchTeacherOverview());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load teacher dashboard.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <LoadingState message="Loading teacher workspace..." />;
  if (error) {
    return (
      <ScreenContainer>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }
  if (!data) {
    return (
      <ScreenContainer>
        <EmptyState
          title="No teacher profile linked"
          description="Ask your administrator to assign students and subjects."
        />
      </ScreenContainer>
    );
  }

  return (
    <ScreenContainer>
      <View className="mb-5">
        <Text className="text-xs font-semibold uppercase tracking-wide text-brand-600">
          Teacher Workspace
        </Text>
        <Text className="mt-1 text-2xl font-bold text-slate-900">{data.teacher_name}</Text>
        <Text className="mt-0.5 text-xs text-slate-500">
          Student monitoring, assessments, and intervention alerts
        </Text>
      </View>

      <MetricCard
        label="Assigned Students"
        value={String(data.assigned_students_count)}
        hint="Active teacher-student mappings"
      />
      <MetricCard
        label="Pending Interventions"
        value={String(data.pending_interventions_count)}
        hint="Alerts awaiting teacher review & approval"
      />
      <MetricCard
        label="Pending Subjective Evaluations"
        value={String(data.pending_evaluations_count)}
      />

      <Text className="mb-2 mt-3 text-sm font-semibold text-slate-800">Upcoming Examinations</Text>
      {data.upcoming_examinations.length === 0 ? (
        <EmptyState
          title="No upcoming exams"
          description="Examinations configured in the academic calendar will appear here."
        />
      ) : (
        data.upcoming_examinations.map((exam) => (
          <View key={exam.id} className="mb-2 rounded-2xl border border-slate-200 bg-white p-4">
            <Text className="text-sm font-semibold text-slate-900">{exam.title}</Text>
            <Text className="mt-0.5 text-xs text-slate-500">
              {exam.subject_name ?? 'General'} • {exam.event_date}
            </Text>
          </View>
        ))
      )}
    </ScreenContainer>
  );
}
