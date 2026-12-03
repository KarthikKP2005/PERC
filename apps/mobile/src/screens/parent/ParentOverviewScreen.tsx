import { useCallback, useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { fetchParentOverview, type ParentOverview } from '../../api/client';
import {
  EmptyState,
  ErrorState,
  LoadingState,
  MetricCard,
  ScreenContainer,
} from '../../components/StateViews';

export function ParentOverviewScreen() {
  const [data, setData] = useState<ParentOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await fetchParentOverview());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load parent overview.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <LoadingState message="Loading child academic overview..." />;
  if (error) {
    return (
      <ScreenContainer>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }
  if (!data || data.children.length === 0) {
    return (
      <ScreenContainer>
        <EmptyState
          title="No linked child profile found"
          description="Only your linked child's academic data is visible here. Contact the school admin to link your account."
        />
      </ScreenContainer>
    );
  }

  return (
    <ScreenContainer>
      <View className="mb-5">
        <Text className="text-xs font-semibold uppercase tracking-wide text-brand-600">
          Parent Overview
        </Text>
        <Text className="mt-1 text-2xl font-bold text-slate-900">Hello, {data.parent_name}</Text>
        <Text className="mt-0.5 text-xs text-slate-500">
          Scoped strictly to your linked student profile
        </Text>
      </View>

      {data.children.map((child) => (
        <View key={child.student_id} className="mb-4">
          <Text className="mb-2 text-base font-bold text-slate-900">
            {child.full_name} {child.class_name ? `(${child.class_name})` : ''}
          </Text>
          <MetricCard
            label="Attendance"
            value={child.attendance_pct !== null ? `${child.attendance_pct}%` : 'No records yet'}
          />
          <MetricCard
            label="Weak Concepts / Pending Assignments"
            value={`${child.weak_concepts_count} weak • ${child.pending_assignments_count} pending`}
            hint={
              child.latest_weekly_report_date
                ? `Latest weekly report: ${child.latest_weekly_report_date}`
                : 'Weekly report not generated yet'
            }
          />
        </View>
      ))}
    </ScreenContainer>
  );
}
