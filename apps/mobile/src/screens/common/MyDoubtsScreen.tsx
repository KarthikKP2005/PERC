import { useFocusEffect, useNavigation } from '@react-navigation/native';
import {
  CheckCheck,
  Clock,
  MessageCircleQuestion,
  ShieldCheck,
  Trash2,
  WifiOff,
} from 'lucide-react-native';
import { useCallback, useRef, useState } from 'react';
import { Alert, Pressable, Text, View } from 'react-native';
import Animated, { FadeIn, FadeOut, LinearTransition } from 'react-native-reanimated';
import {
  answerTeacherDoubt,
  fetchStudentDoubts,
  fetchTeacherDoubts,
  markStudentDoubtRead,
  resolveTeacherDoubt,
  sendStudentDoubtMessage,
} from '../../api/client';
import { EmptyState, ScreenContainer } from '../../components/StateViews';
import { TopicDoubtThreadCard } from '../../components/TopicDoubtThreadCard';
import { AnimatedEntry, PressableScale } from '../../components/ui/Motion';
import { DoubtListSkeleton } from '../../components/ui/Skeleton';
import { SlidingSegmentTabs } from '../../components/ui/SlidingSegmentTabs';
import { StatusPill } from '../../components/ui/StatusPill';
import { SwipeableRow } from '../../components/ui/SwipeableRow';
import { useAuth } from '../../context/AuthContext';
import { useTheme } from '../../context/ThemeContext';
import { CARD_SHADOW, PERC_COLORS } from '../../theme/tokens';
import { haptics } from '../../utils/haptics';
import {
  clearOfflineDoubts,
  formatRetentionLabel,
  getOfflineDoubts,
  getRetentionDays,
  removeOfflineDoubtById,
  RETENTION_OPTIONS,
  setRetentionDays,
  syncAndMergeDoubts,
  type OfflineDoubtRecord,
  type RetentionDays,
} from '../../utils/offlineDoubtsStore';

type DoubtFilter = 'all' | 'open' | 'answered' | 'offline';

export function MyDoubtsScreen() {
  const navigation = useNavigation<any>();
  const { user } = useAuth();
  const { colors } = useTheme();
  const userId = user?.id ?? 'anonymous';
  const isTeacher = user?.role === 'teacher';

  const [doubts, setDoubts] = useState<OfflineDoubtRecord[]>([]);
  const [filter, setFilter] = useState<DoubtFilter>('all');
  const [retention, setRetention] = useState<RetentionDays>(7);
  const [showTimerPicker, setShowTimerPicker] = useState(false);
  const [offlineMode, setOfflineMode] = useState(false);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const hasLoadedRef = useRef(false);

  const load = useCallback(
    async (isPull = false) => {
      if (isPull) setRefreshing(true);
      else if (!hasLoadedRef.current) setLoading(true);
      setNotice(null);

      try {
        const days = await getRetentionDays(userId);
        setRetention(days);
        const serverList = isTeacher
          ? await fetchTeacherDoubts()
          : await fetchStudentDoubts();
        const merged = await syncAndMergeDoubts(userId, serverList);
        setDoubts(merged);
        setOfflineMode(false);
        hasLoadedRef.current = true;
      } catch {
        const cached = await getOfflineDoubts(userId);
        setDoubts(cached);
        setOfflineMode(true);
        hasLoadedRef.current = true;
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [isTeacher, userId],
  );

  useFocusEffect(
    useCallback(() => {
      void load(false);
    }, [load]),
  );

  const handleSelectRetention = async (days: RetentionDays) => {
    haptics.selection();
    setRetention(days);
    await setRetentionDays(userId, days);
    const refreshed = await getOfflineDoubts(userId);
    setDoubts(refreshed);
    setShowTimerPicker(false);
    setNotice(
      days === 0
        ? 'Offline messages will stay saved until you clear them.'
        : `Offline messages will auto-delete after ${formatRetentionLabel(days)}.`,
    );
  };

  const handleClearOffline = () => {
    haptics.warning();
    Alert.alert(
      'Clear offline messages?',
      'This deletes locally stored doubt copies from this device. Active server doubts will re-sync on refresh.',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Clear Now',
          style: 'destructive',
          onPress: async () => {
            await clearOfflineDoubts(userId);
            setDoubts((prev) => prev.filter((d) => !d.is_offline_copy));
            setNotice('Offline message copies cleared from this device.');
          },
        },
      ],
    );
  };

  const handleSend = async (doubtId: string) => {
    const clean = (drafts[doubtId] ?? '').trim();
    if (!clean) {
      haptics.warning();
      setNotice('Type a message before sending.');
      return;
    }
    setSubmitting(true);
    setNotice(null);
    try {
      const updated = isTeacher
        ? await answerTeacherDoubt(doubtId, clean)
        : await sendStudentDoubtMessage(doubtId, clean);
      const merged = await syncAndMergeDoubts(userId, [
        updated,
        ...doubts.filter((d) => d.id !== doubtId && !d.is_offline_copy),
      ]);
      setDoubts(merged);
      setDrafts((prev) => ({ ...prev, [doubtId]: '' }));
      haptics.success();
      setNotice(
        isTeacher ? 'Reply sent and saved offline.' : 'Follow-up sent to your teacher.',
      );
    } catch (err) {
      haptics.warning();
      setNotice(err instanceof Error ? err.message : 'Unable to send message right now.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleMarkRead = async (doubtId: string) => {
    try {
      const updated = await markStudentDoubtRead(doubtId);
      const merged = await syncAndMergeDoubts(userId, [
        updated,
        ...doubts.filter((d) => d.id !== doubtId && !d.is_offline_copy),
      ]);
      setDoubts(merged);
      haptics.selection();
      setNotice('Marked read — server deletes read messages for admin after 24 hours.');
    } catch {
      // ignore transient error
    }
  };

  const handleResolve = async (doubtId: string) => {
    try {
      const updated = await resolveTeacherDoubt(doubtId);
      const merged = await syncAndMergeDoubts(userId, [
        updated,
        ...doubts.filter((d) => d.id !== doubtId && !d.is_offline_copy),
      ]);
      setDoubts(merged);
      haptics.success();
      setNotice('Doubt marked resolved.');
    } catch {
      // ignore transient error
    }
  };

  const filtered = doubts.filter((d) => {
    if (filter === 'open') return d.status === 'open' && !d.is_offline_copy;
    if (filter === 'answered')
      return (d.status === 'answered' || d.status === 'resolved') && !d.is_offline_copy;
    if (filter === 'offline') return Boolean(d.is_offline_copy);
    return true;
  });

  const offlineCount = doubts.filter((d) => d.is_offline_copy).length;

  return (
    <ScreenContainer
      bottomPadding={48}
      refreshing={refreshing}
      onRefresh={() => void load(true)}
      showScrollToTop
    >
      {/* Privacy & WhatsApp-style Offline Retention Banner */}
      <AnimatedEntry index={0}>
        <Animated.View
          layout={LinearTransition.springify().damping(18)}
          style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
          className="mb-4 rounded-2xl border p-4"
        >
          <View className="flex-row items-start justify-between gap-2">
            <View className="flex-1 flex-row items-center gap-2.5">
              <View style={{ backgroundColor: colors.accentSoft }} className="h-9 w-9 items-center justify-center rounded-xl">
                <ShieldCheck color={colors.accent} size={18} />
              </View>
              <View className="flex-1">
                <Text style={{ color: colors.textHeading }} className="text-xs font-extrabold">
                  Message Retention & Offline Copy
                </Text>
                <Text style={{ color: colors.textMuted }} className="mt-0.5 text-[11px] leading-4">
                  Read messages are deleted from server/admin view after 24 hours.
                </Text>
              </View>
            </View>
            <StatusPill
              label={offlineMode ? 'Offline' : 'Synced'}
              tone={offlineMode ? 'amber' : 'emerald'}
              uppercase={false}
            />
          </View>

          <View style={{ backgroundColor: colors.cardElevated }} className="mt-3 flex-row items-center justify-between gap-2 rounded-xl px-3 py-2.5">
            <Pressable
              onPress={() => {
                haptics.selection();
                setShowTimerPicker((v) => !v);
              }}
              className="flex-1 flex-row items-center gap-2"
            >
              <Clock color={colors.violet} size={15} />
              <Text style={{ color: colors.textHeading }} className="text-xs font-bold">
                Offline auto-delete:{' '}
                <Text style={{ color: colors.accent }}>{formatRetentionLabel(retention)}</Text>
              </Text>
            </Pressable>
            <Pressable
              onPress={handleClearOffline}
              accessibilityRole="button"
              accessibilityLabel="Clear offline message copies"
              hitSlop={8}
              style={{ backgroundColor: colors.roseSoft }}
              className="h-8 w-8 items-center justify-center rounded-lg active:opacity-75"
            >
              <Trash2 color={PERC_COLORS.rose600} size={15} />
            </Pressable>
          </View>

          {showTimerPicker ? (
            <Animated.View
              entering={FadeIn.duration(180)}
              exiting={FadeOut.duration(140)}
              className="mt-2.5 flex-row flex-wrap gap-2 border-t border-slate-100 pt-2.5"
            >
              {RETENTION_OPTIONS.map((opt) => {
                const active = retention === opt.days;
                return (
                  <Pressable
                    key={opt.days}
                    onPress={() => void handleSelectRetention(opt.days)}
                    className={`rounded-full px-3 py-1.5 ${
                      active
                        ? 'bg-navy-900'
                        : 'border border-slate-200 bg-white'
                    }`}
                  >
                    <Text
                      className={`text-xs font-bold ${
                        active ? 'text-white' : 'text-slate-600'
                      }`}
                    >
                      {opt.label}
                    </Text>
                  </Pressable>
                );
              })}
            </Animated.View>
          ) : null}
        </Animated.View>
      </AnimatedEntry>

      {offlineMode ? (
        <View className="mb-3 flex-row items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5">
          <WifiOff color={PERC_COLORS.amber600} size={15} />
          <Text className="flex-1 text-xs font-medium text-amber-900">
            Showing offline cached doubts. Pull down to retry syncing.
          </Text>
        </View>
      ) : null}

      {notice ? (
        <View className="mb-3 rounded-xl border border-brand-200 bg-brand-50 px-3.5 py-2.5">
          <Text className="text-xs font-semibold text-brand-800">{notice}</Text>
        </View>
      ) : null}

      {/* Sliding Filter tabs */}
      <SlidingSegmentTabs<DoubtFilter>
        className="mb-4"
        activeKey={filter}
        onChange={setFilter}
        pillColor={PERC_COLORS.indigo600}
        options={[
          { key: 'all', label: `All (${doubts.length})` },
          { key: 'open', label: 'Open' },
          { key: 'answered', label: 'Answered' },
          { key: 'offline', label: `Offline (${offlineCount})` },
        ]}
      />

      {loading ? (
        <DoubtListSkeleton count={3} />
      ) : filtered.length === 0 ? (
        <EmptyState
          title={
            filter === 'offline'
              ? 'No offline-only copies saved'
              : 'No doubts here yet'
          }
          description={
            isTeacher
              ? 'Assigned student doubts will appear here and cache offline per your retention timer.'
              : 'Open any concept in Learn and tap the Doubts tab to ask your teacher.'
          }
          icon={<MessageCircleQuestion color={PERC_COLORS.indigo600} size={20} />}
        />
      ) : (
        filtered.map((d, idx) => (
          <AnimatedEntry key={d.id} index={idx}>
            <SwipeableRow
              className="mb-3"
              onSwipeRight={
                !isTeacher && !d.is_offline_copy && !d.student_read_at
                  ? () => void handleMarkRead(d.id)
                  : undefined
              }
              rightLabel="Mark read"
              rightColor="#10b981"
              rightIcon={<CheckCheck color="#ffffff" size={16} />}
              onSwipeLeft={
                d.is_offline_copy
                  ? () => {
                      void removeOfflineDoubtById(userId, d.id).then(() => {
                        setDoubts((prev) => prev.filter((item) => item.id !== d.id));
                        setNotice('Offline copy removed from this device.');
                      });
                    }
                  : undefined
              }
              leftLabel="Remove"
              leftColor="#e11d48"
              leftIcon={<Trash2 color="#ffffff" size={15} />}
            >
              {d.is_offline_copy ? (
                <View className="mb-1.5 flex-row items-center justify-between px-1">
                  <StatusPill
                    label="Saved offline copy"
                    tone="amber"
                    uppercase={false}
                  />
                  <PressableScale
                    onPress={() => navigation.navigate('DoubtDetail', { doubtId: d.id })}
                  >
                    <Text className="text-[11px] font-bold text-brand-700">
                      Open thread →
                    </Text>
                  </PressableScale>
                </View>
              ) : null}
              <TopicDoubtThreadCard
                doubt={d}
                viewerRole={isTeacher ? 'teacher' : 'student'}
                draftText={drafts[d.id] ?? ''}
                onChangeDraft={(txt) =>
                  setDrafts((prev) => ({ ...prev, [d.id]: txt }))
                }
                onSendMessage={() => void handleSend(d.id)}
                submitting={submitting || Boolean(d.is_offline_copy)}
                onMarkRead={
                  !isTeacher && !d.is_offline_copy
                    ? () => void handleMarkRead(d.id)
                    : undefined
                }
                onResolve={
                  isTeacher && !d.is_offline_copy
                    ? () => void handleResolve(d.id)
                    : undefined
                }
              />
            </SwipeableRow>
          </AnimatedEntry>
        ))
      )}
    </ScreenContainer>
  );
}
