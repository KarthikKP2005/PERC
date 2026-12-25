import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useFocusEffect, useNavigation } from '@react-navigation/native';
import {
  AlertTriangle,
  BookOpen,
  Calendar,
  CalendarClock,
  Flame,
  Layers,
  MessageCircleQuestion,
  Target,
  X,
} from 'lucide-react-native';
import { useCallback, useRef, useState } from 'react';
import {
  Pressable,
  RefreshControl,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import Animated, {
  Extrapolation,
  interpolate,
  useAnimatedScrollHandler,
  useAnimatedStyle,
  useSharedValue,
} from 'react-native-reanimated';
import { SafeAreaView } from 'react-native-safe-area-context';
import {
  fetchMyNotifications,
  fetchStudentOverview,
  fetchStudentProgress,
  type StudentOverview,
} from '../../api/client';
import { NotificationBellButton } from '../../components/NotificationBellButton';
import { EmptyState, ErrorState, ScreenContainer } from '../../components/StateViews';
import { AnimatedCounter } from '../../components/ui/AnimatedCounter';
import { BottomSheetModal } from '../../components/ui/BottomSheetModal';
import { GradientCard } from '../../components/ui/GradientCard';
import { AnimatedEntry, PressableScale } from '../../components/ui/Motion';
import { HomeSkeleton } from '../../components/ui/Skeleton';
import { useAuth } from '../../context/AuthContext';
import { useNotifications } from '../../context/NotificationContext';
import { useTheme } from '../../context/ThemeContext';
import type { HomeStackParamList } from '../../navigation/HomeStackNavigator';
import { CARD_SHADOW, PERC_COLORS } from '../../theme/tokens';
import { haptics } from '../../utils/haptics';
import {
  computeStudyStreak,
  daysUntilDate,
  DEFAULT_BOARD_EXAM_DATE,
  getBoardExamDate,
  isValidIsoDate,
  setBoardExamDate,
} from '../../utils/studyPrefs';

export function StudentHomeScreen() {
  const navigation = useNavigation<NativeStackNavigationProp<HomeStackParamList>>();
  const { user } = useAuth();
  const userId = user?.id ?? 'anonymous';
  const { syncNotifications } = useNotifications();
  const { colors, isDark } = useTheme();

  const [data, setData] = useState<StudentOverview | null>(null);
  const [streakDays, setStreakDays] = useState(0);
  const [examDate, setExamDate] = useState(DEFAULT_BOARD_EXAM_DATE);
  const [showDateModal, setShowDateModal] = useState(false);
  const [dateDraft, setDateDraft] = useState(DEFAULT_BOARD_EXAM_DATE);
  const [dateError, setDateError] = useState<string | null>(null);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);

  const scrollY = useSharedValue(0);
  const onScroll = useAnimatedScrollHandler((e) => {
    scrollY.value = e.contentOffset.y;
  });

  const heroParallaxStyle = useAnimatedStyle(() => ({
    transform: [
      {
        translateY: interpolate(
          scrollY.value,
          [-60, 0, 180],
          [-18, 0, 42],
          Extrapolation.CLAMP,
        ),
      },
      {
        scale: interpolate(
          scrollY.value,
          [-60, 0, 180],
          [1.03, 1, 0.95],
          Extrapolation.CLAMP,
        ),
      },
    ],
    opacity: interpolate(scrollY.value, [0, 165], [1, 0.45], Extrapolation.CLAMP),
  }));

  const stickyHeaderStyle = useAnimatedStyle(() => ({
    opacity: interpolate(scrollY.value, [80, 130], [0, 1], Extrapolation.CLAMP),
    transform: [
      {
        translateY: interpolate(scrollY.value, [80, 130], [-12, 0], Extrapolation.CLAMP),
      },
    ],
  }));

  const load = useCallback(
    async (isPull = false) => {
      if (isPull) setRefreshing(true);
      else if (!hasLoadedRef.current) setLoading(true);
      setError(null);
      try {
        const [overview, notifs, progress, storedDate] = await Promise.all([
          fetchStudentOverview(),
          fetchMyNotifications(),
          fetchStudentProgress().catch(() => null),
          getBoardExamDate(userId),
        ]);
        setData(overview);
        syncNotifications(notifs);
        setExamDate(storedDate);
        setDateDraft(storedDate);

        const submittedTimestamps = (progress?.test_history ?? []).map((t) => t.submitted_at);
        const streak = await computeStudyStreak(userId, submittedTimestamps);
        setStreakDays(streak);
        hasLoadedRef.current = true;
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Unable to load student dashboard.');
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [syncNotifications, userId],
  );

  useFocusEffect(
    useCallback(() => {
      void load(false);
    }, [load]),
  );

  const handleSaveExamDate = async () => {
    if (!isValidIsoDate(dateDraft)) {
      haptics.warning();
      setDateError('Use YYYY-MM-DD format (for example 2027-02-15).');
      return;
    }
    haptics.success();
    const saved = await setBoardExamDate(userId, dateDraft);
    setExamDate(saved);
    setDateError(null);
    setShowDateModal(false);
  };

  const openMyDoubts = () => {
    haptics.tapLight();
    navigation.getParent()?.getParent()?.navigate('MyDoubts');
  };

  if (loading) return <HomeSkeleton />;
  if (error) {
    return (
      <ScreenContainer refreshing={refreshing} onRefresh={() => void load(true)}>
        <ErrorState message={error} onRetry={() => void load(false)} />
      </ScreenContainer>
    );
  }
  if (!data) {
    return (
      <ScreenContainer refreshing={refreshing} onRefresh={() => void load(true)}>
        <EmptyState
          title="No student profile linked"
          description="Ask your administrator to complete your class and subject enrollment."
        />
      </ScreenContainer>
    );
  }

  const daysToBoards = daysUntilDate(examDate);

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: colors.surface }} edges={['top']}>
      {/* Sticky mini-header revealed on scroll */}
      <Animated.View
        pointerEvents="box-none"
        style={[
          styles.stickyBar,
          stickyHeaderStyle,
          { backgroundColor: colors.headerBg, borderBottomColor: colors.border },
        ]}
        className="flex-row items-center justify-between border-b px-4 py-2.5"
      >
        <View>
          <Text style={{ color: colors.accent }} className="text-[10px] font-bold uppercase tracking-wider">
            {data.class_name ?? 'CBSE Class 10'}
          </Text>
          <Text style={{ color: colors.textHeading }} className="text-sm font-extrabold">
            {data.student_name}
          </Text>
        </View>
        <View className="flex-row items-center gap-2">
          <Pressable
            onPress={openMyDoubts}
            accessibilityLabel="Open My Doubts"
            style={{ backgroundColor: colors.accentSoft }}
            className="h-9 w-9 items-center justify-center rounded-full"
          >
            <MessageCircleQuestion color={colors.accent} size={17} />
          </Pressable>
          <NotificationBellButton />
        </View>
      </Animated.View>

      <Animated.ScrollView
        onScroll={onScroll}
        scrollEventThrottle={16}
        className="flex-1 px-4 pt-3"
        contentContainerStyle={{ paddingBottom: 100 }}
        showsVerticalScrollIndicator={false}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={() => void load(true)}
            tintColor={colors.accent}
            colors={[colors.accent, colors.violet]}
            progressBackgroundColor={colors.card}
          />
        }
      >
        {/* Parallax Navy-Violet Welcome Card */}
        <AnimatedEntry index={0}>
          <Animated.View style={heroParallaxStyle}>
            <GradientCard idSuffix="student-home" borderRadius={26} className="mb-4 p-5">
              <View className="flex-row items-start justify-between gap-2.5">
                <View className="flex-1">
                  <Text className="text-[11px] font-bold uppercase tracking-widest text-violet-200">
                    {data.class_name ?? 'CBSE Class 10'}
                  </Text>
                  <Text className="mt-1 text-2xl font-extrabold tracking-tight text-white">
                    Welcome, {data.student_name}
                  </Text>
                  <Text className="mt-1 text-xs leading-4 text-white/80">
                    Personalized Learning & Weak-Concept Tracker
                  </Text>
                </View>
                <View className="flex-row items-center gap-2">
                  <Pressable
                    onPress={openMyDoubts}
                    accessibilityRole="button"
                    accessibilityLabel="Open My Doubts"
                    hitSlop={6}
                    className="h-10 w-10 items-center justify-center rounded-full border border-white/20 bg-white/15 active:opacity-75"
                  >
                    <MessageCircleQuestion color="#ffffff" size={19} />
                  </Pressable>
                  <NotificationBellButton variant="dark" />
                </View>
              </View>

              {/* Daily Practice Streak & Board-Exam Countdown chips */}
              <View className="mt-3.5 flex-row flex-wrap items-center gap-2">
                <View className="flex-row items-center gap-1.5 rounded-full border border-white/20 bg-white/12 px-3 py-1.5">
                  <Flame color={streakDays > 0 ? '#fbbf24' : '#cbd5e1'} size={13} />
                  <Text className="text-[11px] font-bold text-white">
                    {streakDays > 0 ? `${streakDays}-day streak` : 'Start streak today'}
                  </Text>
                </View>
                <Pressable
                  onPress={() => {
                    haptics.selection();
                    setDateDraft(examDate);
                    setDateError(null);
                    setShowDateModal(true);
                  }}
                  className="flex-row items-center gap-1.5 rounded-full border border-white/20 bg-white/12 px-3 py-1.5 active:opacity-75"
                >
                  <Calendar color="#c4b5fd" size={13} />
                  <Text className="text-[11px] font-bold text-white">
                    {daysToBoards > 0 ? `${daysToBoards} days to Boards` : 'Board Exam Day'}
                  </Text>
                </Pressable>
              </View>

              <View className="mt-4 flex-row gap-2.5">
                <View className="flex-1 rounded-2xl border border-white/15 bg-white/10 p-3">
                  <Text className="text-[10px] font-semibold uppercase tracking-wide text-violet-200">
                    Revisions
                  </Text>
                  <AnimatedCounter
                    value={data.pending_revisions_count}
                    className="mt-0.5 text-xl font-extrabold text-white"
                  />
                </View>
                <View className="flex-1 rounded-2xl border border-white/15 bg-white/10 p-3">
                  <Text className="text-[10px] font-semibold uppercase tracking-wide text-violet-200">
                    Tests
                  </Text>
                  <AnimatedCounter
                    value={data.upcoming_tests_count}
                    className="mt-0.5 text-xl font-extrabold text-white"
                  />
                </View>
                <View className="flex-1 rounded-2xl border border-white/15 bg-white/10 p-3">
                  <Text className="text-[10px] font-semibold uppercase tracking-wide text-violet-200">
                    Weak
                  </Text>
                  <AnimatedCounter
                    value={data.weak_concepts_count}
                    className="mt-0.5 text-xl font-extrabold text-white"
                  />
                </View>
              </View>
            </GradientCard>
          </Animated.View>
        </AnimatedEntry>

        {/* 2x2 Key Metrics Grid */}
        <AnimatedEntry index={1}>
          <View className="mb-3 flex-row gap-3">
            <PressableScale
              onPress={() => navigation.getParent()?.navigate('Learn')}
              style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
              className="flex-1 rounded-2xl border p-4"
            >
              <View style={{ backgroundColor: colors.accentSoft }} className="h-8 w-8 items-center justify-center rounded-xl">
                <BookOpen color={colors.accent} size={17} />
              </View>
              <AnimatedCounter
                value={data.assigned_subjects_count}
                style={{ color: colors.textHeading }}
                className="mt-2.5 text-2xl font-extrabold"
              />
              <Text style={{ color: colors.textSecondary }} className="mt-0.5 text-xs font-semibold">Assigned Subjects</Text>
              <Text style={{ color: colors.textMuted }} className="mt-0.5 text-[10px]">Active enrolled subjects</Text>
            </PressableScale>

            <PressableScale
              onPress={() => navigation.getParent()?.navigate('Learn')}
              style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
              className="flex-1 rounded-2xl border p-4"
            >
              <View style={{ backgroundColor: colors.violetSoft }} className="h-8 w-8 items-center justify-center rounded-xl">
                <Layers color={colors.violet} size={17} />
              </View>
              <AnimatedCounter
                value={data.available_chapters_count}
                style={{ color: colors.textHeading }}
                className="mt-2.5 text-2xl font-extrabold"
              />
              <Text style={{ color: colors.textSecondary }} className="mt-0.5 text-xs font-semibold">Available Chapters</Text>
              <Text style={{ color: colors.textMuted }} className="mt-0.5 text-[10px]">Published in Learn</Text>
            </PressableScale>
          </View>
        </AnimatedEntry>

        <AnimatedEntry index={2}>
          <View className="mb-4 flex-row gap-3">
            <PressableScale
              onPress={() =>
                navigation.getParent()?.navigate('Progress', { screen: 'WeakConcepts' })
              }
              style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
              className="flex-1 rounded-2xl border p-4"
            >
              <View style={{ backgroundColor: colors.roseSoft }} className="h-8 w-8 items-center justify-center rounded-xl">
                <AlertTriangle color={PERC_COLORS.rose600} size={17} />
              </View>
              <AnimatedCounter
                value={data.weak_concepts_count}
                style={{ color: colors.textHeading }}
                className="mt-2.5 text-2xl font-extrabold"
              />
              <Text style={{ color: colors.textSecondary }} className="mt-0.5 text-xs font-semibold">Weak Concepts</Text>
              <Text style={{ color: colors.textMuted }} className="mt-0.5 text-[10px]">From practice & tests</Text>
            </PressableScale>

            <PressableScale
              onPress={() => navigation.getParent()?.navigate('Practice')}
              style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
              className="flex-1 rounded-2xl border p-4"
            >
              <View style={{ backgroundColor: colors.amberSoft }} className="h-8 w-8 items-center justify-center rounded-xl">
                <CalendarClock color={PERC_COLORS.amber600} size={17} />
              </View>
              <Text style={{ color: colors.textHeading }} className="mt-2.5 text-sm font-extrabold leading-5">
                {data.pending_revisions_count} rev • {data.upcoming_tests_count} tests
              </Text>
              <Text style={{ color: colors.textSecondary }} className="mt-1 text-xs font-semibold">Pending Tasks</Text>
              <Text style={{ color: colors.textMuted }} className="mt-0.5 text-[10px]">Revisions & weekly tests</Text>
            </PressableScale>
          </View>
        </AnimatedEntry>

        {/* Quick Study Shortcuts */}
        <AnimatedEntry index={3}>
          <View className="mb-4 flex-row gap-2">
            <PressableScale
              onPress={() => navigation.getParent()?.navigate('Practice')}
              style={{ backgroundColor: isDark ? PERC_COLORS.indigo500 : PERC_COLORS.navy900 }}
              className="flex-1 flex-row items-center justify-center gap-1.5 rounded-xl py-3.5"
            >
              <Target color="#ffffff" size={15} />
              <Text className="text-xs font-bold text-white">Practice Arena</Text>
            </PressableScale>
            <PressableScale
              onPress={() => navigation.getParent()?.navigate('Learn')}
              style={{ backgroundColor: colors.card, borderColor: colors.border }}
              className="flex-1 flex-row items-center justify-center gap-1.5 rounded-xl border py-3.5"
            >
              <BookOpen color={colors.accent} size={15} />
              <Text style={{ color: colors.accent }} className="text-xs font-bold">Continue Learning</Text>
            </PressableScale>
          </View>
        </AnimatedEntry>
      </Animated.ScrollView>

      {/* Draggable Spring Bottom Sheet for Board Exam Target Date */}
      <BottomSheetModal
        visible={showDateModal}
        onClose={() => setShowDateModal(false)}
      >
        <View className="flex-row items-center justify-between">
          <Text style={{ color: colors.textHeading }} className="text-lg font-extrabold">
            Board Exam Target Date
          </Text>
          <Pressable
            onPress={() => setShowDateModal(false)}
            hitSlop={8}
            style={{ backgroundColor: colors.cardElevated }}
            className="h-8 w-8 items-center justify-center rounded-full"
          >
            <X color={colors.textHeading} size={16} />
          </Pressable>
        </View>
        <Text style={{ color: colors.textMuted }} className="mt-1.5 text-xs leading-4">
          Update your target exam start date (YYYY-MM-DD) for the countdown badge on Home. Swipe
          down anytime to dismiss.
        </Text>
        <TextInput
          value={dateDraft}
          onChangeText={(txt) => {
            setDateDraft(txt);
            setDateError(null);
          }}
          placeholder="2027-02-15"
          placeholderTextColor="#94a3b8"
          autoCapitalize="none"
          style={{
            backgroundColor: colors.inputBg,
            borderColor: colors.border,
            color: colors.textPrimary,
          }}
          className="mt-3.5 rounded-xl border px-3.5 py-3 text-sm font-semibold"
        />
        {dateError ? (
          <Text className="mt-1.5 text-xs font-medium text-rose-500">{dateError}</Text>
        ) : null}
        <View className="mt-4 flex-row justify-end gap-2">
          <Pressable
            onPress={() => setShowDateModal(false)}
            style={{ backgroundColor: colors.cardElevated }}
            className="rounded-xl px-4 py-3"
          >
            <Text style={{ color: colors.textSecondary }} className="text-xs font-bold">Cancel</Text>
          </Pressable>
          <Pressable
            onPress={() => void handleSaveExamDate()}
            className="rounded-xl bg-brand-600 px-5 py-3"
          >
            <Text className="text-xs font-bold text-white">Save Date</Text>
          </Pressable>
        </View>
      </BottomSheetModal>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  stickyBar: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    zIndex: 30,
  },
});
