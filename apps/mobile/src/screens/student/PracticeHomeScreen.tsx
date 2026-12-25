import { useFocusEffect, useNavigation } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { BookOpen, ChevronRight, ClipboardCheck, Target } from 'lucide-react-native';
import { useCallback, useRef, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import {
  fetchStudentAcademic,
  fetchStudentTests,
  type StudentAcademicBundle,
  type StudentTestSummary,
} from '../../api/client';
import { NotificationBellButton } from '../../components/NotificationBellButton';
import { EmptyState, ErrorState, ScreenContainer } from '../../components/StateViews';
import { AppHeader } from '../../components/ui/AppHeader';
import { AnimatedEntry, PressableScale } from '../../components/ui/Motion';
import { CardListSkeleton } from '../../components/ui/Skeleton';
import { SlidingSegmentTabs } from '../../components/ui/SlidingSegmentTabs';
import { StatusPill } from '../../components/ui/StatusPill';
import { useTheme } from '../../context/ThemeContext';
import type { PracticeStackParamList } from '../../navigation/PracticeStackNavigator';
import { CARD_SHADOW, PERC_COLORS } from '../../theme/tokens';
import { haptics } from '../../utils/haptics';

const SUBJECT_ACCENTS = [
  { bg: 'bg-navy-900', bar: 'bg-brand-600' },
  { bg: 'bg-violet-700', bar: 'bg-violet-600' },
  { bg: 'bg-brand-700', bar: 'bg-emerald-500' },
  { bg: 'bg-indigo-800', bar: 'bg-brand-500' },
];

export function PracticeHomeScreen() {
  const navigation = useNavigation<NativeStackNavigationProp<PracticeStackParamList>>();
  const { colors, isDark } = useTheme();
  const [mode, setMode] = useState<'practice' | 'tests'>('practice');
  const [academic, setAcademic] = useState<StudentAcademicBundle | null>(null);
  const [tests, setTests] = useState<StudentTestSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);

  const load = useCallback(async (isPull = false) => {
    if (isPull) setRefreshing(true);
    else if (!hasLoadedRef.current) setLoading(true);
    setError(null);
    try {
      const [acad, testList] = await Promise.all([fetchStudentAcademic(), fetchStudentTests()]);
      setAcademic(acad);
      setTests(testList);
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load practice and tests.');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void load(false);
    }, [load]),
  );

  if (loading) return <CardListSkeleton count={3} />;
  if (error) {
    return (
      <ScreenContainer refreshing={refreshing} onRefresh={() => void load(true)}>
        <ErrorState message={error} onRetry={() => void load(false)} />
      </ScreenContainer>
    );
  }

  return (
    <ScreenContainer refreshing={refreshing} onRefresh={() => void load(true)}>
      <AppHeader
        eyebrow="Mastery Lab"
        title="Practice & Tests"
        subtitle="Select a subject to practice its chapters or take assigned weekly assessments."
        rightSlot={<NotificationBellButton />}
      />

      <SlidingSegmentTabs
        className="mb-4"
        activeKey={mode}
        onChange={setMode}
        pillColor={isDark ? PERC_COLORS.indigo500 : PERC_COLORS.navy900}
        options={[
          {
            key: 'practice',
            label: 'Practice Arena',
            icon: (active) => <Target color={active ? '#ffffff' : colors.textMuted} size={15} />,
          },
          {
            key: 'tests',
            label: `Weekly Tests (${tests.length})`,
            icon: (active) => <ClipboardCheck color={active ? '#ffffff' : colors.textMuted} size={15} />,
          },
        ]}
      />

      {mode === 'practice' ? (
        <View>
          {!academic || academic.subjects.length === 0 ? (
            <EmptyState
              title="No enrolled subjects available"
              description="Enrolled subjects and published chapters will appear here."
            />
          ) : (
            academic.subjects.map((subj, idx) => {
              const subjChapters = academic.chapters.filter((ch) => ch.subject_id === subj.id);
              const passedCount = subjChapters.filter((ch) => ch.is_passed).length;
              const pct =
                subjChapters.length > 0
                  ? Math.round((passedCount / subjChapters.length) * 100)
                  : 0;
              const accent = SUBJECT_ACCENTS[idx % SUBJECT_ACCENTS.length];

              return (
                <AnimatedEntry key={subj.id} index={idx}>
                <PressableScale
                  onPress={() =>
                    navigation.navigate('SubjectPracticeChapters', {
                      subjectId: subj.id,
                      subjectName: subj.name,
                      subjectCode: subj.code,
                    })
                  }
                  style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
                  className="mb-4 rounded-2xl border p-5"
                >
                  <View className="flex-row items-center justify-between gap-3">
                    <View className="flex-1 flex-row items-center gap-3.5">
                      <View
                        className={`h-12 w-12 items-center justify-center rounded-2xl ${accent.bg}`}
                      >
                        <BookOpen color="#ffffff" size={22} />
                      </View>
                      <View className="flex-1">
                        <Text style={{ color: colors.accent }} className="text-[11px] font-bold uppercase tracking-wider">
                          {subj.code}
                        </Text>
                        <Text style={{ color: colors.textHeading }} className="mt-0.5 text-lg font-extrabold">
                          {subj.name}
                        </Text>
                      </View>
                    </View>
                    <StatusPill
                      label={`${passedCount}/${subjChapters.length} passed`}
                      tone={
                        passedCount === subjChapters.length && subjChapters.length > 0
                          ? 'emerald'
                          : 'brand'
                      }
                      uppercase={false}
                    />
                  </View>

                  <View className="mt-4">
                    <View className="mb-1.5 flex-row items-center justify-between">
                      <Text style={{ color: colors.textMuted }} className="text-[11px] font-semibold">
                        {subjChapters.length}{' '}
                        {subjChapters.length === 1 ? 'chapter' : 'chapters'} to practice
                      </Text>
                      <Text style={{ color: colors.textHeading }} className="text-[11px] font-bold">{pct}% mastered</Text>
                    </View>
                    <View style={{ backgroundColor: colors.borderSubtle }} className="h-2 w-full overflow-hidden rounded-full">
                      <View
                        className={`h-full rounded-full ${
                          passedCount === subjChapters.length && subjChapters.length > 0
                            ? 'bg-emerald-500'
                            : accent.bar
                        }`}
                        style={{ width: `${Math.min(100, pct)}%` }}
                      />
                    </View>
                  </View>

                  <View style={{ borderTopColor: colors.borderSubtle }} className="mt-3.5 flex-row items-center justify-end gap-0.5 border-t pt-3">
                    <Text style={{ color: colors.accent }} className="text-xs font-bold">View chapters</Text>
                    <ChevronRight color={colors.accent} size={15} />
                  </View>
                </PressableScale>
                </AnimatedEntry>
              );
            })
          )}
        </View>
      ) : (
        <View>
          {tests.length === 0 ? (
            <EmptyState
              title="No weekly tests assigned yet"
              description="Published weekly assessments from your teachers will appear here."
            />
          ) : (
            tests.map((t) => {
              const isMastery = Boolean(t.is_chapter_mastery);
              const needsRetake =
                isMastery &&
                t.chapter_passed === false &&
                t.latest_attempt_status === 'evaluated';
              return (
                <View
                  key={t.id}
                  style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
                  className="mb-3 rounded-2xl border p-4"
                >
                  <View className="flex-row items-center justify-between gap-2">
                    <Text style={{ color: colors.accent }} className="flex-1 text-[11px] font-bold uppercase tracking-wider">
                      {t.subject_name} • {t.duration_minutes} mins • {t.total_marks} marks
                    </Text>
                    {isMastery ? (
                      <StatusPill
                        label={t.chapter_passed ? 'Passed ≥80%' : 'Mastery Check'}
                        tone={t.chapter_passed ? 'emerald' : 'amber'}
                      />
                    ) : null}
                  </View>
                  <Text style={{ color: colors.textHeading }} className="mt-1.5 text-base font-extrabold">{t.title}</Text>
                  {t.chapter_title ? (
                    <Text style={{ color: colors.textMuted }} className="mt-0.5 text-xs">
                      Chapter: {t.chapter_title}
                    </Text>
                  ) : null}

                  {t.latest_attempt_id && t.latest_attempt_status !== 'in_progress' ? (
                    <View
                      style={{ backgroundColor: colors.cardElevated, borderColor: colors.border }}
                      className="mt-3 flex-row items-center justify-between gap-2 rounded-xl border p-3"
                    >
                      <Text style={{ color: colors.textSecondary }} className="flex-1 text-xs font-bold">
                        Score: {t.latest_score}/{t.total_marks} ({t.latest_accuracy_pct}%)
                      </Text>
                      <Pressable
                        onPress={() =>
                          navigation.navigate('TestResult', { attemptId: t.latest_attempt_id! })
                        }
                        className="rounded-xl bg-navy-900 px-3 py-2 active:opacity-85"
                      >
                        <Text className="text-xs font-bold text-white">Review</Text>
                      </Pressable>
                      {needsRetake ? (
                        <Pressable
                          onPress={() => navigation.navigate('WeeklyTestRunner', { testId: t.id })}
                          className="rounded-xl bg-brand-600 px-3 py-2 active:opacity-85"
                        >
                          <Text className="text-xs font-bold text-white">Retake</Text>
                        </Pressable>
                      ) : null}
                    </View>
                  ) : (
                    <Pressable
                      onPress={() => navigation.navigate('WeeklyTestRunner', { testId: t.id })}
                      className="mt-3 items-center rounded-xl bg-brand-600 py-3 active:opacity-85"
                    >
                      <Text className="text-xs font-bold text-white">
                        {t.latest_attempt_status === 'in_progress' ? 'Resume Test' : 'Start Test →'}
                      </Text>
                    </Pressable>
                  )}
                </View>
              );
            })
          )}
        </View>
      )}
    </ScreenContainer>
  );
}
