import { useNavigation } from '@react-navigation/native';
import {
  AlertTriangle,
  ArrowUp,
  Bell,
  BookOpen,
  CalendarClock,
  CheckCheck,
  FileText,
  Info,
  MessageCircleQuestion,
  Sparkles,
} from 'lucide-react-native';
import { useMemo, useRef, useState } from 'react';
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';
import Animated, { FadeIn, FadeOut } from 'react-native-reanimated';
import { SafeAreaView } from 'react-native-safe-area-context';
import type { NotificationItem } from '../../api/client';
import { EmptyState, ErrorState } from '../../components/StateViews';
import { StatusPill, type PillTone } from '../../components/ui/StatusPill';
import { SwipeableRow } from '../../components/ui/SwipeableRow';
import { useAuth } from '../../context/AuthContext';
import { useNotifications } from '../../context/NotificationContext';
import { useTheme } from '../../context/ThemeContext';
import { CARD_SHADOW, ELEVATED_SHADOW, PERC_COLORS } from '../../theme/tokens';
import { haptics } from '../../utils/haptics';

type FilterKey = 'all' | 'unread' | 'doubts' | 'academic' | 'reminders';

function formatRelativeTime(iso: string): string {
  const then = new Date(iso).getTime();
  if (Number.isNaN(then)) return '';
  const diffSec = Math.max(0, Math.floor((Date.now() - then) / 1000));
  if (diffSec < 60) return 'Just now';
  const diffMin = Math.floor(diffSec / 60);
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHr = Math.floor(diffMin / 60);
  if (diffHr < 24) return `${diffHr}h ago`;
  const diffDay = Math.floor(diffHr / 24);
  if (diffDay < 7) return `${diffDay}d ago`;
  return new Date(iso).toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
}

function getCategoryMeta(type: string): {
  label: string;
  tone: PillTone;
  group: Exclude<FilterKey, 'all' | 'unread'>;
  icon: React.ReactNode;
  iconBg: string;
} {
  if (type.includes('doubt')) {
    return {
      label: 'Doubt',
      tone: 'violet',
      group: 'doubts',
      icon: <MessageCircleQuestion color={PERC_COLORS.violet600} size={17} />,
      iconBg: 'bg-violet-50',
    };
  }
  if (type.includes('exam')) {
    return {
      label: 'Exam',
      tone: 'amber',
      group: 'reminders',
      icon: <CalendarClock color={PERC_COLORS.amber600} size={17} />,
      iconBg: 'bg-amber-50',
    };
  }
  if (type.includes('revision')) {
    return {
      label: 'Revision',
      tone: 'brand',
      group: 'reminders',
      icon: <Sparkles color={PERC_COLORS.indigo600} size={17} />,
      iconBg: 'bg-brand-50',
    };
  }
  if (type.includes('intervention')) {
    return {
      label: 'Alert',
      tone: 'rose',
      group: 'academic',
      icon: <AlertTriangle color={PERC_COLORS.rose600} size={17} />,
      iconBg: 'bg-rose-50',
    };
  }
  if (type.includes('feedback')) {
    return {
      label: 'Feedback',
      tone: 'emerald',
      group: 'academic',
      icon: <BookOpen color={PERC_COLORS.emerald600} size={17} />,
      iconBg: 'bg-emerald-50',
    };
  }
  if (type.includes('report')) {
    return {
      label: 'Report',
      tone: 'brand',
      group: 'academic',
      icon: <FileText color={PERC_COLORS.indigo600} size={17} />,
      iconBg: 'bg-brand-50',
    };
  }
  if (type.includes('reminder')) {
    return {
      label: 'Reminder',
      tone: 'amber',
      group: 'reminders',
      icon: <Bell color={PERC_COLORS.amber600} size={17} />,
      iconBg: 'bg-amber-50',
    };
  }
  return {
    label: 'Update',
    tone: 'slate',
    group: 'academic',
    icon: <Info color={PERC_COLORS.navy700} size={17} />,
    iconBg: 'bg-slate-100',
  };
}

export function NotificationCenterScreen() {
  const navigation = useNavigation<any>();
  const { user } = useAuth();
  const { colors, isDark } = useTheme();
  const { notifications, unreadCount, loading, error, refresh, markRead } = useNotifications();
  const [filter, setFilter] = useState<FilterKey>('all');
  const [busyId, setBusyId] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [showTopPill, setShowTopPill] = useState(false);
  const scrollRef = useRef<ScrollView>(null);

  const filtered = useMemo(() => {
    if (filter === 'all') return notifications;
    if (filter === 'unread') return notifications.filter((n) => !n.is_read);
    return notifications.filter((n) => getCategoryMeta(n.type).group === filter);
  }, [notifications, filter]);

  const handleMarkRead = async (id: string) => {
    setBusyId(id);
    setActionError(null);
    try {
      await markRead(id);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Unable to mark notification as read.');
    } finally {
      setBusyId(null);
    }
  };

  const handleOpenNotification = (item: NotificationItem) => {
    const payload = item.payload ?? {};
    const doubtId = typeof payload.doubt_id === 'string' ? payload.doubt_id : null;
    const conceptId = typeof payload.concept_id === 'string' ? payload.concept_id : null;

    if (item.type.includes('doubt') && doubtId) {
      navigation.navigate('DoubtDetail', { doubtId });
      return;
    }

    if (user?.role === 'teacher') {
      navigation.navigate('MainTabs', { screen: 'Dashboard' });
      return;
    }

    if (user?.role === 'student') {
      if (item.type.includes('exam')) {
        navigation.navigate('MainTabs', { screen: 'Practice', params: { screen: 'PracticeHome' } });
        return;
      }
      if (item.type.includes('revision') || item.type.includes('intervention')) {
        navigation.navigate('MainTabs', { screen: 'Progress', params: { screen: 'WeakConcepts' } });
        return;
      }
      if (item.type.includes('reminder') && conceptId) {
        navigation.navigate('MainTabs', {
          screen: 'Learn',
          params: { screen: 'ConceptDetail', params: { conceptId } },
        });
        return;
      }
      if (item.type.includes('feedback')) {
        navigation.navigate('MainTabs', { screen: 'Progress', params: { screen: 'ProgressHome' } });
        return;
      }
      navigation.navigate('MainTabs', { screen: 'Home', params: { screen: 'StudentHome' } });
    }
  };

  const filters: { key: FilterKey; label: string }[] = [
    { key: 'all', label: `All (${notifications.length})` },
    { key: 'unread', label: `Unread (${unreadCount})` },
    { key: 'doubts', label: 'Doubts' },
    { key: 'academic', label: 'Academic' },
    { key: 'reminders', label: 'Reminders' },
  ];

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: colors.surface }} edges={['bottom']}>
      <View
        style={{ backgroundColor: colors.headerBg, borderBottomColor: colors.border }}
        className="border-b px-4 pb-3 pt-2"
      >
        <View className="flex-row items-center justify-between">
          <Text style={{ color: colors.textMuted }} className="text-xs font-medium">
            {unreadCount > 0
              ? `${unreadCount} unread update${unreadCount === 1 ? '' : 's'} — tap to open`
              : 'All notifications are read'}
          </Text>
          <StatusPill
            label={unreadCount > 0 ? `${unreadCount} new` : 'Caught up'}
            tone={unreadCount > 0 ? 'rose' : 'emerald'}
          />
        </View>

        <ScrollView horizontal showsHorizontalScrollIndicator={false} className="mt-3">
          {filters.map((f) => {
            const active = filter === f.key;
            return (
              <Pressable
                key={f.key}
                onPress={() => setFilter(f.key)}
                style={
                  active
                    ? { backgroundColor: isDark ? PERC_COLORS.indigo500 : PERC_COLORS.navy900 }
                    : { backgroundColor: colors.cardElevated, borderColor: colors.border }
                }
                className={`mr-2 rounded-full px-3.5 py-1.5 ${active ? '' : 'border'}`}
              >
                <Text
                  style={{ color: active ? '#ffffff' : colors.textSecondary }}
                  className="text-xs font-semibold"
                >
                  {f.label}
                </Text>
              </Pressable>
            );
          })}
        </ScrollView>
      </View>

      <ScrollView
        ref={scrollRef}
        className="flex-1 px-4 pt-3"
        contentContainerStyle={{ paddingBottom: 36 }}
        scrollEventThrottle={32}
        onScroll={(e) => {
          const y = e.nativeEvent.contentOffset.y;
          setShowTopPill((prev) => (prev ? y > 260 : y > 380));
        }}
        refreshControl={
          <RefreshControl
            refreshing={loading}
            onRefresh={() => void refresh()}
            tintColor={PERC_COLORS.indigo600}
            colors={[PERC_COLORS.indigo600]}
          />
        }
      >
        {error ? (
          <View className="mb-3">
            <ErrorState message={error} onRetry={() => void refresh()} />
          </View>
        ) : null}

        {actionError ? (
          <View className="mb-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2">
            <Text className="text-xs text-rose-800">{actionError}</Text>
          </View>
        ) : null}

        {filtered.length === 0 ? (
          <View className="mt-4">
            <EmptyState
              title={
                filter === 'unread'
                  ? "You're all caught up"
                  : filter === 'doubts'
                  ? 'No doubt updates right now'
                  : 'No notifications yet'
              }
              description={
                user?.role === 'teacher'
                  ? 'New student doubts, follow-ups, and intervention alerts will appear here.'
                  : 'Doubt replies, exam and revision reminders, teacher feedback, and updates will appear here.'
              }
              icon={<Bell color={PERC_COLORS.indigo600} size={22} />}
            />
          </View>
        ) : (
          filtered.map((item) => {
            const meta = getCategoryMeta(item.type);
            const hasDoubtLink =
              item.type.includes('doubt') && typeof item.payload?.doubt_id === 'string';
            return (
              <SwipeableRow
                key={item.id}
                className="mb-3"
                disabled={item.is_read || busyId === item.id}
                onSwipeRight={
                  !item.is_read ? () => void handleMarkRead(item.id) : undefined
                }
                rightLabel="Mark read"
                rightColor="#10b981"
                rightIcon={<CheckCheck color="#ffffff" size={16} />}
              >
              <Pressable
                onPress={() => handleOpenNotification(item)}
                style={[
                  CARD_SHADOW,
                  {
                    backgroundColor: item.is_read ? colors.card : colors.accentSoft,
                    borderColor: item.is_read ? colors.border : colors.accent,
                  },
                ]}
                className="rounded-2xl border p-4 active:opacity-90"
              >
                <View className="flex-row items-start gap-3">
                  <View
                    className={`mt-0.5 h-9 w-9 items-center justify-center rounded-xl ${meta.iconBg}`}
                  >
                    {meta.icon}
                  </View>

                  <View className="flex-1">
                    <View className="flex-row items-center justify-between gap-2">
                      <View className="flex-row items-center gap-1.5">
                        {!item.is_read ? (
                          <View className="h-2 w-2 rounded-full bg-violet-600" />
                        ) : null}
                        <StatusPill label={meta.label} tone={meta.tone} />
                      </View>
                      <Text className="text-[10px] font-medium text-slate-400">
                        {formatRelativeTime(item.created_at)}
                      </Text>
                    </View>

                    <Text
                      style={{ color: item.is_read ? colors.textSecondary : colors.textHeading }}
                      className={`mt-1.5 text-sm leading-5 ${
                        item.is_read ? 'font-semibold' : 'font-bold'
                      }`}
                    >
                      {item.title}
                    </Text>
                    <Text style={{ color: colors.textMuted }} className="mt-1 text-xs leading-5">{item.body}</Text>

                    <View className="mt-2.5 flex-row flex-wrap items-center justify-between gap-2">
                      <Text className="text-[11px] font-semibold text-brand-700">
                        {hasDoubtLink
                          ? 'Open doubt thread →'
                          : 'Open related view →'}
                      </Text>
                      {!item.is_read ? (
                        <Pressable
                          disabled={busyId === item.id}
                          onPress={(e) => {
                            e.stopPropagation();
                            void handleMarkRead(item.id);
                          }}
                          className="flex-row items-center gap-1 rounded-lg bg-brand-600 px-2.5 py-1.5 active:opacity-85"
                        >
                          <CheckCheck color="#ffffff" size={12} />
                          <Text className="text-[10px] font-bold text-white">
                            {busyId === item.id ? 'Saving...' : 'Mark read'}
                          </Text>
                        </Pressable>
                      ) : (
                        <Text className="text-[10px] font-medium text-slate-400">Read</Text>
                      )}
                    </View>
                  </View>
                </View>
              </Pressable>
              </SwipeableRow>
            );
          })
        )}

        <View className="mt-2 rounded-2xl border border-slate-200/70 bg-white/80 p-3.5">
          <Text className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
            Live Backend Notification Feed
          </Text>
          <Text className="mt-1 text-[11px] leading-4 text-slate-500">
            Showing real notifications from PERC. Assignment-submission, attendance-update, and
            test-graded notifications are not yet emitted by the backend. Opening this screen does
            not auto-mark items as read.
          </Text>
        </View>
      </ScrollView>

      {showTopPill ? (
        <Animated.View
          entering={FadeIn.duration(180)}
          exiting={FadeOut.duration(150)}
          style={notifTopStyles.pillWrap}
        >
          <Pressable
            onPress={() => {
              haptics.tapLight();
              scrollRef.current?.scrollTo({ y: 0, animated: true });
            }}
            style={[ELEVATED_SHADOW, { elevation: 8 }]}
            accessibilityRole="button"
            accessibilityLabel="Scroll back to top"
            className="flex-row items-center gap-1 rounded-full bg-navy-900 px-3.5 py-2 active:opacity-85"
          >
            <ArrowUp color="#ffffff" size={14} strokeWidth={2.5} />
            <Text className="text-xs font-bold text-white">Top</Text>
          </Pressable>
        </Animated.View>
      ) : null}
    </SafeAreaView>
  );
}

const notifTopStyles = StyleSheet.create({
  pillWrap: {
    position: 'absolute',
    bottom: 24,
    left: 16,
    zIndex: 60,
  },
});
