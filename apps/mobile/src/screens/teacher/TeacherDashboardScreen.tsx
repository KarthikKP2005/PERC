import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useRef, useState } from 'react';
import { Text, View } from 'react-native';
import {
  answerTeacherDoubt,
  fetchMyNotifications,
  fetchTeacherDoubts,
  fetchTeacherOverview,
  markNotificationRead,
  resolveTeacherDoubt,
  type NotificationItem,
  type TeacherOverview,
  type TopicDoubtItem,
} from '../../api/client';
import { NotificationsCard } from '../../components/NotificationsCard';
import {
  EmptyState,
  ErrorState,
  LoadingState,
  MetricCard,
  ScreenContainer,
} from '../../components/StateViews';
import { TopicDoubtThreadCard } from '../../components/TopicDoubtThreadCard';

export function TeacherDashboardScreen() {
  const [data, setData] = useState<TeacherOverview | null>(null);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [doubts, setDoubts] = useState<TopicDoubtItem[]>([]);
  const [answerDrafts, setAnswerDrafts] = useState<Record<string, string>>({});
  const [doubtSubmitting, setDoubtSubmitting] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);

  const load = useCallback(async () => {
    if (!hasLoadedRef.current) setLoading(true);
    setError(null);
    try {
      const [overview, notifs, doubtList] = await Promise.all([
        fetchTeacherOverview(),
        fetchMyNotifications(),
        fetchTeacherDoubts(),
      ]);
      setData(overview);
      setNotifications(notifs);
      setDoubts(doubtList);
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load teacher dashboard.');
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

  const handleAnswerDoubt = async (doubtId: string) => {
    const draft = (answerDrafts[doubtId] ?? '').trim();
    if (draft.length < 2) {
      setNotice('Please type an answer before submitting.');
      return;
    }
    setDoubtSubmitting(true);
    try {
      const updated = await answerTeacherDoubt(doubtId, draft);
      setDoubts((prev) => prev.map((d) => (d.id === doubtId ? updated : d)));
      setAnswerDrafts((prev) => ({ ...prev, [doubtId]: '' }));
      setNotice('Reply sent and student notified.');
    } catch (err) {
      setNotice(err instanceof Error ? err.message : 'Unable to submit doubt reply.');
    } finally {
      setDoubtSubmitting(false);
    }
  };

  const handleResolveDoubt = async (doubtId: string) => {
    setDoubtSubmitting(true);
    try {
      const updated = await resolveTeacherDoubt(doubtId);
      setDoubts((prev) => prev.map((d) => (d.id === doubtId ? updated : d)));
      setNotice('Doubt marked as resolved.');
    } catch (err) {
      setNotice(err instanceof Error ? err.message : 'Unable to resolve doubt.');
    } finally {
      setDoubtSubmitting(false);
    }
  };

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

      <View className="mt-4">
        <NotificationsCard notifications={notifications} onMarkRead={handleMarkRead} />
      </View>

      <Text className="mb-2 mt-1 text-sm font-semibold text-slate-800">
        Doubt Clearance Queue ({doubts.filter((d) => d.status === 'open').length} open)
      </Text>
      {notice ? (
        <Text className="mb-2 text-xs font-medium text-brand-700">{notice}</Text>
      ) : null}
      {doubts.length === 0 ? (
        <EmptyState
          title="No topic doubts yet"
          description="Student doubts on specific concepts will appear here for you to answer."
        />
      ) : (
        doubts.slice(0, 6).map((d) => (
          <TopicDoubtThreadCard
            key={d.id}
            doubt={d}
            viewerRole="teacher"
            draftText={answerDrafts[d.id] ?? ''}
            onChangeDraft={(txt) => setAnswerDrafts((prev) => ({ ...prev, [d.id]: txt }))}
            onSendMessage={() => void handleAnswerDoubt(d.id)}
            submitting={doubtSubmitting}
            onResolve={() => void handleResolveDoubt(d.id)}
          />
        ))
      )}
    </ScreenContainer>
  );
}
