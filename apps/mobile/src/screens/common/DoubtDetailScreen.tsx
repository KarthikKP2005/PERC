import type { NativeStackScreenProps } from '@react-navigation/native-stack';
import { useCallback, useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import {
  answerTeacherDoubt,
  fetchStudentDoubtDetail,
  fetchTeacherDoubtDetail,
  markStudentDoubtRead,
  resolveTeacherDoubt,
  sendStudentDoubtMessage,
  type TopicDoubtItem,
} from '../../api/client';
import { ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';
import { TopicDoubtThreadCard } from '../../components/TopicDoubtThreadCard';
import { useAuth } from '../../context/AuthContext';
import {
  cacheSingleDoubt,
  getOfflineDoubtById,
} from '../../utils/offlineDoubtsStore';
import { StatusPill } from '../../components/ui/StatusPill';

type Props = NativeStackScreenProps<any, 'DoubtDetail'>;

export function DoubtDetailScreen({ route }: Props) {
  const { doubtId } = route.params as { doubtId: string };
  const { user } = useAuth();
  const isTeacher = user?.role === 'teacher';
  const userId = user?.id ?? 'anonymous';

  const [doubt, setDoubt] = useState<TopicDoubtItem | null>(null);
  const [isOfflineCopy, setIsOfflineCopy] = useState(false);
  const [draft, setDraft] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    setIsOfflineCopy(false);
    try {
      const detail = isTeacher
        ? await fetchTeacherDoubtDetail(doubtId)
        : await fetchStudentDoubtDetail(doubtId);
      setDoubt(detail);
      await cacheSingleDoubt(userId, detail);
    } catch (err) {
      const offline = await getOfflineDoubtById(userId, doubtId);
      if (offline) {
        setDoubt(offline);
        setIsOfflineCopy(true);
      } else {
        setError(err instanceof Error ? err.message : 'Unable to load doubt conversation.');
      }
    } finally {
      setLoading(false);
    }
  }, [doubtId, isTeacher, userId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSend = async () => {
    const clean = draft.trim();
    if (!clean) {
      setNotice('Type a message before sending.');
      return;
    }
    setSubmitting(true);
    setNotice(null);
    try {
      const updated = isTeacher
        ? await answerTeacherDoubt(doubtId, clean)
        : await sendStudentDoubtMessage(doubtId, clean);
      setDoubt(updated);
      await cacheSingleDoubt(userId, updated);
      setDraft('');
      setNotice(isTeacher ? 'Reply sent and student notified.' : 'Follow-up sent to your teacher.');
    } catch (err) {
      setNotice(err instanceof Error ? err.message : 'Unable to send message.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleResolve = async () => {
    setSubmitting(true);
    setNotice(null);
    try {
      const updated = await resolveTeacherDoubt(doubtId);
      setDoubt(updated);
      await cacheSingleDoubt(userId, updated);
      setNotice('Doubt marked as resolved.');
    } catch (err) {
      setNotice(err instanceof Error ? err.message : 'Unable to resolve doubt.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleMarkRead = async () => {
    try {
      const updated = await markStudentDoubtRead(doubtId);
      setDoubt(updated);
      await cacheSingleDoubt(userId, updated);
    } catch {
      // keep existing UI state on transient failure
    }
  };

  if (loading) return <LoadingState message="Loading doubt thread..." />;
  if (error) {
    return (
      <ScreenContainer bottomPadding={40}>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }
  if (!doubt) return null;

  return (
    <ScreenContainer bottomPadding={40}>
      {isOfflineCopy ? (
        <View className="mb-3 flex-row items-center justify-between rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5">
          <Text className="flex-1 text-xs font-medium text-amber-900">
            Showing your saved offline copy (deleted or unavailable on server).
          </Text>
          <StatusPill label="Offline" tone="amber" uppercase={false} />
        </View>
      ) : null}
      {notice ? (
        <View className="mb-3 rounded-xl border border-brand-200 bg-brand-50 px-3.5 py-2.5">
          <Text className="text-xs font-semibold text-brand-800">{notice}</Text>
        </View>
      ) : null}
      <TopicDoubtThreadCard
        doubt={doubt}
        viewerRole={isTeacher ? 'teacher' : 'student'}
        draftText={draft}
        onChangeDraft={setDraft}
        onSendMessage={() => void handleSend()}
        submitting={submitting}
        onMarkRead={!isTeacher ? () => void handleMarkRead() : undefined}
        onResolve={isTeacher ? () => void handleResolve() : undefined}
      />
    </ScreenContainer>
  );
}
