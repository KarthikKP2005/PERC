import { useFocusEffect, useNavigation } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { BookOpen, ChevronRight } from 'lucide-react-native';
import { useCallback, useRef, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import { fetchStudentAcademic, type StudentAcademicBundle } from '../../api/client';
import { NotificationBellButton } from '../../components/NotificationBellButton';
import { EmptyState, ErrorState, ScreenContainer } from '../../components/StateViews';
import { AppHeader } from '../../components/ui/AppHeader';
import { AnimatedEntry, PressableScale } from '../../components/ui/Motion';
import { CardListSkeleton } from '../../components/ui/Skeleton';
import { StatusPill } from '../../components/ui/StatusPill';
import { useTheme } from '../../context/ThemeContext';
import type { LearnStackParamList } from '../../navigation/LearnStackNavigator';
import { CARD_SHADOW } from '../../theme/tokens';

const SUBJECT_ACCENTS = [
  { bg: 'bg-navy-900', bar: 'bg-brand-600' },
  { bg: 'bg-violet-700', bar: 'bg-violet-600' },
  { bg: 'bg-brand-700', bar: 'bg-emerald-500' },
  { bg: 'bg-indigo-800', bar: 'bg-brand-500' },
];

export function StudentLearnScreen() {
  const navigation = useNavigation<NativeStackNavigationProp<LearnStackParamList>>();
  const { colors } = useTheme();
  const [bundle, setBundle] = useState<StudentAcademicBundle | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);

  const load = useCallback(async (isPull = false) => {
    if (isPull) setRefreshing(true);
    else if (!hasLoadedRef.current) setLoading(true);
    setError(null);
    try {
      setBundle(await fetchStudentAcademic());
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load subjects.');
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
  if (!bundle || bundle.subjects.length === 0) {
    return (
      <ScreenContainer>
        <AppHeader
          eyebrow="Curriculum"
          title="My Learning"
          rightSlot={<NotificationBellButton />}
        />
        <EmptyState
          title="No subjects assigned yet"
          description="Your administrator will enroll you in your class subjects."
        />
      </ScreenContainer>
    );
  }

  return (
    <ScreenContainer refreshing={refreshing} onRefresh={() => void load(true)}>
      <AppHeader
        eyebrow="Curriculum"
        title="My Learning"
        subtitle="Select a subject to explore all its chapters and study in any order."
        rightSlot={<NotificationBellButton />}
      />

      {bundle.subjects.map((subj, idx) => {
        const chapters = bundle.chapters.filter((ch) => ch.subject_id === subj.id);
        const passedCount = chapters.filter((ch) => ch.is_passed).length;
        const pct = chapters.length > 0 ? Math.round((passedCount / chapters.length) * 100) : 0;
        const accent = SUBJECT_ACCENTS[idx % SUBJECT_ACCENTS.length];

        return (
          <AnimatedEntry key={subj.id} index={idx}>
            <PressableScale
              onPress={() =>
                navigation.navigate('SubjectChapters', {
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
                <View className={`h-12 w-12 items-center justify-center rounded-2xl ${accent.bg}`}>
                  <BookOpen color="#ffffff" size={22} />
                </View>
                <View className="flex-1">
                  <Text style={{ color: colors.accent }} className="text-[11px] font-bold uppercase tracking-wider">
                    {subj.code}
                  </Text>
                  <Text style={{ color: colors.textHeading }} className="mt-0.5 text-lg font-extrabold">{subj.name}</Text>
                </View>
              </View>
              <StatusPill
                label={`${passedCount}/${chapters.length} passed`}
                tone={passedCount === chapters.length && chapters.length > 0 ? 'emerald' : 'brand'}
                uppercase={false}
              />
            </View>

            <View className="mt-4">
              <View className="mb-1.5 flex-row items-center justify-between">
                <Text style={{ color: colors.textMuted }} className="text-[11px] font-semibold">
                  {chapters.length} {chapters.length === 1 ? 'chapter' : 'chapters'} available
                </Text>
                <Text style={{ color: colors.textHeading }} className="text-[11px] font-bold">{pct}% mastered</Text>
              </View>
              <View style={{ backgroundColor: colors.borderSubtle }} className="h-2 w-full overflow-hidden rounded-full">
                <View
                  className={`h-full rounded-full ${
                    passedCount === chapters.length && chapters.length > 0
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
      })}
    </ScreenContainer>
  );
}
