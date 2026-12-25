import { useFocusEffect, useNavigation } from '@react-navigation/native';
import {
  AlertTriangle,
  CalendarClock,
  ClipboardCheck,
  MessageCircleQuestion,
  Users,
} from 'lucide-react-native';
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
import { NotificationBellButton } from '../../components/NotificationBellButton';
import { NotificationsCard } from '../../components/NotificationsCard';
import {
  EmptyState,
  ErrorState,
  LoadingState,
  ScreenContainer,
} from '../../components/StateViews';
import { TopicDoubtThreadCard } from '../../components/TopicDoubtThreadCard';
import { GradientCard } from '../../components/ui/GradientCard';
import { useNotifications } from '../../context/NotificationContext';
import { useTheme } from '../../context/ThemeContext';
import { CARD_SHADOW, PERC_COLORS } from '../../theme/tokens';

export function TeacherDashboardScreen() {
  const navigation = useNavigation<any>();
  const { syncNotifications } = useNotifications();
  const { colors } = useTheme();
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
      syncNotifications(notifs);
      setDoubts(doubtList);
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load teacher dashboard.');
    } finally {
      setLoading(false);
    }
  }, [syncNotifications]);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  const handleMarkRead = async (id: string) => {
    try {
      const updated = await markNotificationRead(id);
      setNotifications((prev) => {
        const next = prev.map((n) => (n.id === id ? updated : n));
        syncNotifications(next);
        return next;
      });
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

  const openNotificationCenter = () => {
    navigation.getParent()?.navigate('NotificationCenter');
  };

  if (loading) return <LoadingState message="Loading teacher workspace..." />;
  if (error) {
    return (
      <ScreenContainer bottomPadding={40}>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }
  if (!data) {
    return (
      <ScreenContainer bottomPadding={40}>
        <EmptyState
          title="No teacher profile linked"
          description="Ask your administrator to assign students and subjects."
        />
      </ScreenContainer>
    );
  }

  return (
    <ScreenContainer bottomPadding={40}>
      <GradientCard idSuffix="teacher-hero" borderRadius={26} className="mb-4 p-5">
        <View className="flex-row items-start justify-between gap-3">
          <View className="flex-1">
            <Text className="text-[11px] font-bold uppercase tracking-widest text-violet-200">
              Teacher Workspace
            </Text>
            <Text className="mt-1 text-2xl font-extrabold tracking-tight text-white">
              {data.teacher_name}
            </Text>
            <Text className="mt-1 text-xs text-white/80">
              Student monitoring, assessments, and intervention alerts
            </Text>
          </View>
          <NotificationBellButton variant="dark" />
        </View>
      </GradientCard>

      <View className="mb-4 flex-row gap-2.5">
        <View
          style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
          className="flex-1 rounded-2xl border p-3.5"
        >
          <View style={{ backgroundColor: colors.accentSoft }} className="h-8 w-8 items-center justify-center rounded-xl">
            <Users color={colors.accent} size={16} />
          </View>
          <Text style={{ color: colors.textHeading }} className="mt-2 text-2xl font-extrabold">
            {data.assigned_students_count}
          </Text>
          <Text style={{ color: colors.textMuted }} className="text-[11px] font-semibold">Students</Text>
        </View>
        <View
          style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
          className="flex-1 rounded-2xl border p-3.5"
        >
          <View style={{ backgroundColor: colors.amberSoft }} className="h-8 w-8 items-center justify-center rounded-xl">
            <AlertTriangle color={PERC_COLORS.amber600} size={16} />
          </View>
          <Text style={{ color: colors.textHeading }} className="mt-2 text-2xl font-extrabold">
            {data.pending_interventions_count}
          </Text>
          <Text style={{ color: colors.textMuted }} className="text-[11px] font-semibold">Interventions</Text>
        </View>
        <View
          style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
          className="flex-1 rounded-2xl border p-3.5"
        >
          <View style={{ backgroundColor: colors.violetSoft }} className="h-8 w-8 items-center justify-center rounded-xl">
            <ClipboardCheck color={colors.violet} size={16} />
          </View>
          <Text style={{ color: colors.textHeading }} className="mt-2 text-2xl font-extrabold">
            {data.pending_evaluations_count}
          </Text>
          <Text style={{ color: colors.textMuted }} className="text-[11px] font-semibold">To Grade</Text>
        </View>
      </View>

      <Text style={{ color: colors.textHeading }} className="mb-2 text-sm font-bold">Upcoming Examinations</Text>
      {data.upcoming_examinations.length === 0 ? (
        <View className="mb-4">
          <EmptyState
            title="No upcoming exams"
            description="Examinations configured in the academic calendar will appear here."
            icon={<CalendarClock color={colors.accent} size={20} />}
          />
        </View>
      ) : (
        <View className="mb-4">
          {data.upcoming_examinations.map((exam) => (
            <View
              key={exam.id}
              style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
              className="mb-2 flex-row items-center gap-3 rounded-2xl border p-4"
            >
              <View style={{ backgroundColor: colors.amberSoft }} className="h-9 w-9 items-center justify-center rounded-xl">
                <CalendarClock color={PERC_COLORS.amber600} size={17} />
              </View>
              <View className="flex-1">
                <Text style={{ color: colors.textHeading }} className="text-sm font-bold">{exam.title}</Text>
                <Text style={{ color: colors.textMuted }} className="mt-0.5 text-xs">
                  {exam.subject_name ?? 'General'} • {exam.event_date}
                </Text>
              </View>
            </View>
          ))}
        </View>
      )}

      <NotificationsCard
        notifications={notifications}
        onMarkRead={handleMarkRead}
        onViewAll={openNotificationCenter}
      />

      <View className="mb-2 mt-1 flex-row items-center gap-2">
        <View style={{ backgroundColor: colors.violetSoft }} className="h-7 w-7 items-center justify-center rounded-lg">
          <MessageCircleQuestion color={colors.violet} size={15} />
        </View>
        <Text style={{ color: colors.textHeading }} className="text-sm font-bold">
          Doubt Clearance Queue ({doubts.filter((d) => d.status === 'open').length} open)
        </Text>
      </View>
      {notice ? (
        <View style={{ backgroundColor: colors.accentSoft }} className="mb-2 rounded-xl px-3 py-2">
          <Text style={{ color: colors.accent }} className="text-xs font-semibold">{notice}</Text>
        </View>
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
