import { useCallback, useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { fetchStudentOverview, type StudentOverview } from '../../api/client';
import {
  EmptyState,
  ErrorState,
  LoadingState,
  MetricCard,
  ScreenContainer,
} from '../../components/StateViews';

export function StudentHomeScreen() {
  const [data, setData] = useState<StudentOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await fetchStudentOverview());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load student dashboard.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <LoadingState message="Loading your learning space..." />;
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
          title="No student profile linked"
          description="Ask your administrator to complete your class and subject enrollment."
        />
      </ScreenContainer>
    );
  }

  return (
    <ScreenContainer>
      <View className="mb-5">
        <Text className="text-xs font-semibold uppercase tracking-wide text-brand-600">
          {data.class_name ?? 'CBSE Class 10'}
        </Text>
        <Text className="mt-1 text-2xl font-bold text-slate-900">
          Welcome, {data.student_name}
        </Text>
        <Text className="mt-0.5 text-xs text-slate-500">
          Personalized Learning & Weak-Concept Tracker
        </Text>
      </View>

      <MetricCard
        label="Assigned Subjects"
        value={String(data.assigned_subjects_count)}
        hint="Active enrolled subjects"
      />
      <MetricCard
        label="Available Chapters"
        value={String(data.available_chapters_count)}
        hint="Published for study in Learn"
      />
      <MetricCard
        label="Weak Concepts"
        value={String(data.weak_concepts_count)}
        hint="Identified from recorded practice & test attempts"
      />
      <MetricCard
        label="Pending Revisions & Weekly Tests"
        value={`${data.pending_revisions_count} revisions • ${data.upcoming_tests_count} tests`}
      />
    </ScreenContainer>
  );
}
