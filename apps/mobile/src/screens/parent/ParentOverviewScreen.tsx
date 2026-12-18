import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useRef, useState } from 'react';
import { Text, View } from 'react-native';
import {
  fetchMyNotifications,
  fetchParentOverview,
  markNotificationRead,
  type NotificationItem,
  type ParentOverview,
} from '../../api/client';
import { NotificationsCard } from '../../components/NotificationsCard';
import {
  EmptyState,
  ErrorState,
  LoadingState,
  MetricCard,
  ScreenContainer,
} from '../../components/StateViews';

export function ParentOverviewScreen() {
  const [data, setData] = useState<ParentOverview | null>(null);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);

  const load = useCallback(async () => {
    if (!hasLoadedRef.current) setLoading(true);
    setError(null);
    try {
      const [overview, notifs] = await Promise.all([
        fetchParentOverview(),
        fetchMyNotifications(),
      ]);
      setData(overview);
      setNotifications(notifs);
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load parent overview.');
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  const handleMarkRead = async (id: string) => {
    try {
      const updated = await markNotificationRead(id);
      setNotifications((prev) => prev.map((n) => (n.id === id ? updated : n)));
    } catch {
      // ignore transient error
    }
  };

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

      <NotificationsCard notifications={notifications} onMarkRead={handleMarkRead} />
    </ScreenContainer>
  );
}
