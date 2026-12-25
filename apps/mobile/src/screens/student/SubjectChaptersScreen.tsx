import { useFocusEffect, useNavigation, type RouteProp, useRoute } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { BookOpen, CheckCircle2, ChevronRight } from 'lucide-react-native';
import { useCallback, useRef, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import { fetchStudentAcademic, type StudentAcademicBundle } from '../../api/client';
import { EmptyState, ErrorState, ScreenContainer } from '../../components/StateViews';
import { GradientCard } from '../../components/ui/GradientCard';
import { AnimatedEntry, PressableScale } from '../../components/ui/Motion';
import { ProgressRing } from '../../components/ui/ProgressRing';
import { CardListSkeleton } from '../../components/ui/Skeleton';
import { StatusPill } from '../../components/ui/StatusPill';
import { useTheme } from '../../context/ThemeContext';
import type { LearnStackParamList } from '../../navigation/LearnStackNavigator';
import { CARD_SHADOW, PERC_COLORS } from '../../theme/tokens';

export function SubjectChaptersScreen() {
  const navigation = useNavigation<NativeStackNavigationProp<LearnStackParamList>>();
  const route = useRoute<RouteProp<LearnStackParamList, 'SubjectChapters'>>();
  const { subjectId, subjectName, subjectCode } = route.params;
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
      setError(err instanceof Error ? err.message : 'Unable to load chapters.');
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

  if (loading) return <CardListSkeleton count={4} />;
  if (error) {
    return (
      <ScreenContainer refreshing={refreshing} onRefresh={() => void load(true)}>
        <ErrorState message={error} onRetry={() => void load(false)} />
      </ScreenContainer>
    );
  }

  const chapters = (bundle?.chapters ?? []).filter((ch) => ch.subject_id === subjectId);
  const passedCount = chapters.filter((ch) => ch.is_passed).length;
  const progressPct = chapters.length > 0 ? Math.round((passedCount / chapters.length) * 100) : 0;

  return (
    <ScreenContainer refreshing={refreshing} onRefresh={() => void load(true)} showScrollToTop>
      <AnimatedEntry index={0}>
        <GradientCard idSuffix={`subject-${subjectId.slice(0, 8)}`} borderRadius={24} className="mb-4 p-5">
        <View className="flex-row items-center justify-between gap-3">
          <View className="flex-1">
            {subjectCode ? (
              <Text className="text-[10px] font-bold uppercase tracking-widest text-violet-200">
                {subjectCode}
              </Text>
            ) : null}
            <Text className="mt-1 text-xl font-extrabold leading-6 text-white">
              {subjectName}
            </Text>
            <Text className="mt-1 text-xs leading-4 text-white/80">
              {chapters.length} {chapters.length === 1 ? 'chapter' : 'chapters'} open • Study in
              any order
            </Text>
          </View>
          <ProgressRing
            value={progressPct}
            size={66}
            strokeWidth={6}
            color="#34d399"
            trackColor="rgba(255,255,255,0.2)"
            textColor="#ffffff"
            sublabel={`${passedCount}/${chapters.length}`}
            sublabelColor="rgba(255,255,255,0.75)"
          />
        </View>
      </GradientCard>
      </AnimatedEntry>

      {chapters.length === 0 ? (
        <EmptyState
          title={`No published chapters in ${subjectName}`}
          description="Published chapters will appear here."
        />
      ) : (
        chapters.map((ch, idx) => {
          const prevUnit = idx > 0 ? chapters[idx - 1].unit_name : null;
          const showUnitHeader = Boolean(ch.unit_name) && ch.unit_name !== prevUnit;
          const isPassed = Boolean(ch.is_passed);
          const threshold = ch.passing_threshold_pct ?? 80;
          const masteryPct = ch.best_mastery_pct ?? 0;

          return (
            <View key={ch.id}>
              {showUnitHeader ? (
                <View style={{ backgroundColor: colors.accentSoft, borderColor: colors.border }} className="mb-2 mt-2 rounded-xl border px-3 py-1.5">
                  <Text style={{ color: colors.accent }} className="text-[10px] font-bold uppercase tracking-wider">
                    Unit {ch.unit_number ?? ''}: {ch.unit_name}
                    {ch.unit_marks ? ` • ${ch.unit_marks} marks` : ''}
                  </Text>
                </View>
              ) : null}

              <AnimatedEntry index={idx}>
              <PressableScale
                onPress={() => navigation.navigate('ChapterOverview', { chapterId: ch.id })}
                style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: isPassed ? '#10b98166' : colors.border }]}
                className="mb-3 rounded-2xl border p-4"
              >
                <View className="flex-row items-start justify-between gap-2">
                  <View className="flex-1 flex-row items-center gap-2.5">
                    <View
                      style={{ backgroundColor: isPassed ? colors.emeraldSoft : colors.accentSoft }}
                      className="h-9 w-9 items-center justify-center rounded-xl"
                    >
                      {isPassed ? (
                        <CheckCircle2 color={PERC_COLORS.emerald600} size={18} />
                      ) : (
                        <BookOpen color={colors.accent} size={16} />
                      )}
                    </View>
                    <View className="flex-1">
                      <Text style={{ color: colors.textMuted }} className="text-[10px] font-bold uppercase tracking-wider">
                        Chapter {ch.chapter_number}
                      </Text>
                      <Text style={{ color: colors.textHeading }} className="text-sm font-bold leading-5">{ch.title}</Text>
                    </View>
                  </View>
                  <StatusPill
                    label={isPassed ? 'Passed' : 'Open'}
                    tone={isPassed ? 'emerald' : 'brand'}
                  />
                </View>

                <Text style={{ color: colors.textSecondary }} className="mt-2.5 text-xs leading-5">{ch.glimpse}</Text>

                {(ch.total_attempts ?? 0) > 0 ? (
                  <View className="mt-3">
                    <View style={{ backgroundColor: colors.borderSubtle }} className="h-1.5 w-full overflow-hidden rounded-full">
                      <View
                        className={`h-full rounded-full ${
                          isPassed ? 'bg-emerald-500' : 'bg-brand-500'
                        }`}
                        style={{ width: `${Math.min(100, masteryPct)}%` }}
                      />
                    </View>
                  </View>
                ) : null}

                <View className="mt-2.5 flex-row items-center justify-between">
                  <Text style={{ color: colors.textMuted }} className="text-[11px] font-medium">
                    {ch.total_attempts && ch.total_attempts > 0
                      ? `Best Mastery: ${masteryPct}% • ${ch.total_attempts} attempt(s)`
                      : `Target Mastery: ≥${threshold}%`}
                  </Text>
                  <View className="flex-row items-center">
                    <Text style={{ color: colors.accent }} className="text-xs font-bold">Study</Text>
                    <ChevronRight color={colors.accent} size={14} />
                  </View>
                </View>
              </PressableScale>
              </AnimatedEntry>
            </View>
          );
        })
      )}
    </ScreenContainer>
  );
}
