import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useFocusEffect, useNavigation } from '@react-navigation/native';
import { useCallback, useRef, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import type { HomeStackParamList } from '../../navigation/HomeStackNavigator';
import {
  fetchMyNotifications,
  fetchStudentDoubts,
  fetchStudentOverview,
  markNotificationRead,
  markStudentDoubtRead,
  sendStudentDoubtMessage,
  type NotificationItem,
  type StudentOverview,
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

export function StudentHomeScreen() {
  const navigation = useNavigation<NativeStackNavigationProp<HomeStackParamList>>();
  const [data, setData] = useState<StudentOverview | null>(null);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [doubts, setDoubts] = useState<TopicDoubtItem[]>([]);
  const [doubtDrafts, setDoubtDrafts] = useState<Record<string, string>>({});
  const [doubtNotice, setDoubtNotice] = useState<string | null>(null);
  const [doubtSubmitting, setDoubtSubmitting] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);

  const load = useCallback(async () => {
    if (!hasLoadedRef.current) setLoading(true);
    setError(null);
    try {
      const [overview, notifs, doubtList] = await Promise.all([
        fetchStudentOverview(),
        fetchMyNotifications(),
        fetchStudentDoubts(),
      ]);
      setData(overview);
      setNotifications(notifs);
      setDoubts(doubtList);
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load student dashboard.');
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
      // keep existing UI state on transient failure
    }
  };

  const handleMarkDoubtRead = async (doubtId: string) => {
    try {
      const updated = await markStudentDoubtRead(doubtId);
      setDoubts((prev) => prev.map((d) => (d.id === doubtId ? updated : d)));
    } catch {
      // ignore transient error
    }
  };

  const handleSendDoubtFollowUp = async (doubtId: string) => {
    const draft = (doubtDrafts[doubtId] ?? '').trim();
    if (!draft) {
      setDoubtNotice('Enter a follow-up message before sending.');
      return;
    }
    setDoubtSubmitting(true);
    setDoubtNotice(null);
    try {
      const updated = await sendStudentDoubtMessage(doubtId, draft);
      setDoubts((prev) => prev.map((d) => (d.id === doubtId ? updated : d)));
      setDoubtDrafts((prev) => ({ ...prev, [doubtId]: '' }));
      setDoubtNotice('Follow-up sent to your teacher.');
    } catch (err) {
      setDoubtNotice(err instanceof Error ? err.message : 'Unable to send follow-up.');
    } finally {
      setDoubtSubmitting(false);
    }
  };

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

      <Pressable
        onPress={() => navigation.navigate('AIDoubtSession')}
        className="mb-4 rounded-2xl border border-brand-200 bg-brand-600 p-4 active:opacity-85"
      >
        <Text className="text-xs font-bold uppercase tracking-wide text-brand-100">
          PERC AI Doubt Session
        </Text>
        <Text className="mt-1 text-base font-bold text-white">
          Ask CBSE Class 10 AI Tutor →
        </Text>
        <Text className="mt-1 text-xs text-brand-100">
          Step-by-step Maths & Science explanations, hints, or quick revision quizzes.
        </Text>
      </Pressable>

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

      <NotificationsCard notifications={notifications} onMarkRead={handleMarkRead} />

      <View className="mb-4 rounded-2xl border border-slate-200 bg-white p-4">
        <Text className="mb-2 text-sm font-bold text-slate-900">
          Doubt Clearance ({doubts.length})
        </Text>
        {doubtNotice ? (
          <Text className="mb-2 text-xs font-medium text-brand-700">{doubtNotice}</Text>
        ) : null}
        {doubts.length === 0 ? (
          <Text className="text-xs text-slate-500">
            Have a doubt on a topic? Open any concept in Learn and tap the Doubts tab to ask your teacher.
          </Text>
        ) : (
          doubts.slice(0, 4).map((d) => (
            <TopicDoubtThreadCard
              key={d.id}
              doubt={d}
              viewerRole="student"
              draftText={doubtDrafts[d.id] ?? ''}
              onChangeDraft={(txt) => setDoubtDrafts((prev) => ({ ...prev, [d.id]: txt }))}
              onSendMessage={() => void handleSendDoubtFollowUp(d.id)}
              submitting={doubtSubmitting}
              onMarkRead={() => void handleMarkDoubtRead(d.id)}
            />
          ))
        )}
      </View>
    </ScreenContainer>
  );
}
