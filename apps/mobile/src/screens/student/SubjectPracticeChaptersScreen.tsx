import { type RouteProp, useFocusEffect, useNavigation, useRoute } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import {
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  ChevronUp,
  Target,
} from 'lucide-react-native';
import { useCallback, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, Text, View } from 'react-native';
import Animated, { FadeIn, FadeOut, LinearTransition } from 'react-native-reanimated';
import {
  fetchStudentAcademic,
  fetchStudentChapterDetail,
  type ConceptItem,
  type StudentAcademicBundle,
} from '../../api/client';
import { EmptyState, ErrorState, ScreenContainer } from '../../components/StateViews';
import { GradientCard } from '../../components/ui/GradientCard';
import { AnimatedEntry, PressableScale } from '../../components/ui/Motion';
import { ProgressRing } from '../../components/ui/ProgressRing';
import { CardListSkeleton } from '../../components/ui/Skeleton';
import { StatusPill } from '../../components/ui/StatusPill';
import { useTheme } from '../../context/ThemeContext';
import type { PracticeStackParamList } from '../../navigation/PracticeStackNavigator';
import { CARD_SHADOW, PERC_COLORS } from '../../theme/tokens';
import { haptics } from '../../utils/haptics';

export function SubjectPracticeChaptersScreen() {
  const navigation = useNavigation<NativeStackNavigationProp<PracticeStackParamList>>();
  const route = useRoute<RouteProp<PracticeStackParamList, 'SubjectPracticeChapters'>>();
  const { subjectId, subjectName, subjectCode } = route.params;
  const { colors } = useTheme();

  const [bundle, setBundle] = useState<StudentAcademicBundle | null>(null);
  const [difficulty, setDifficulty] = useState<'all' | 'easy' | 'medium' | 'hard'>('all');
  const [expandedChapterId, setExpandedChapterId] = useState<string | null>(null);
  const [conceptsByChapter, setConceptsByChapter] = useState<Record<string, ConceptItem[]>>({});
  const [loadingChapterId, setLoadingChapterId] = useState<string | null>(null);
  const [chapterError, setChapterError] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);
  const cacheRef = useRef<Record<string, ConceptItem[]>>({});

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

  const toggleChapter = async (chapterId: string) => {
    haptics.selection();
    if (expandedChapterId === chapterId) {
      setExpandedChapterId(null);
      return;
    }
    setExpandedChapterId(chapterId);
    if (chapterId in cacheRef.current) return;

    setLoadingChapterId(chapterId);
    setChapterError((prev) => ({ ...prev, [chapterId]: '' }));
    try {
      const detail = await fetchStudentChapterDetail(chapterId);
      cacheRef.current = { ...cacheRef.current, [chapterId]: detail.concepts };
      setConceptsByChapter(cacheRef.current);
    } catch (err) {
      setChapterError((prev) => ({
        ...prev,
        [chapterId]: err instanceof Error ? err.message : 'Unable to load concepts.',
      }));
    } finally {
      setLoadingChapterId((prev) => (prev === chapterId ? null : prev));
    }
  };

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
      <GradientCard
        idSuffix={`practice-subj-${subjectId.slice(0, 8)}`}
        borderRadius={24}
        className="mb-4 p-5"
      >
        <View className="flex-row items-center justify-between gap-3">
          <View className="flex-1">
            {subjectCode ? (
              <Text className="text-[10px] font-bold uppercase tracking-widest text-violet-200">
                {subjectCode} • Practice Arena
              </Text>
            ) : null}
            <Text className="mt-1 text-xl font-extrabold leading-6 text-white">
              {subjectName}
            </Text>
            <Text className="mt-1 text-xs leading-4 text-white/80">
              Tap a chapter to pick a concept and start practicing.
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

      {/* Difficulty filter */}
      <View className="mb-4 flex-row gap-2">
        {(['all', 'easy', 'medium', 'hard'] as const).map((lvl) => (
          <Pressable
            key={lvl}
            onPress={() => {
              haptics.selection();
              setDifficulty(lvl);
            }}
            style={
              difficulty === lvl
                ? { backgroundColor: colors.accent }
                : { backgroundColor: colors.card, borderColor: colors.border }
            }
            className={`rounded-full px-3.5 py-1.5 ${
              difficulty === lvl ? '' : 'border'
            }`}
          >
            <Text
              style={{ color: difficulty === lvl ? '#ffffff' : colors.textSecondary }}
              className="text-xs font-bold capitalize"
            >
              {lvl}
            </Text>
          </Pressable>
        ))}
      </View>

      {chapters.length === 0 ? (
        <EmptyState
          title={`No published chapters in ${subjectName}`}
          description="Practice concepts appear once chapters and concepts are published."
        />
      ) : (
        chapters.map((ch, idx) => {
          const prevUnit = idx > 0 ? chapters[idx - 1].unit_name : null;
          const showUnitHeader = Boolean(ch.unit_name) && ch.unit_name !== prevUnit;
          const isExpanded = expandedChapterId === ch.id;
          const isPassed = Boolean(ch.is_passed);
          const concepts = conceptsByChapter[ch.id] ?? [];
          const isLoadingConcepts = loadingChapterId === ch.id;
          const chErr = chapterError[ch.id];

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

              <Animated.View
                layout={LinearTransition.springify().damping(18)}
                style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: isPassed ? '#10b98166' : colors.border }]}
                className="mb-3 overflow-hidden rounded-2xl border"
              >
                <Pressable
                  onPress={() => void toggleChapter(ch.id)}
                  className="flex-row items-center justify-between gap-2.5 p-4 active:opacity-80"
                >
                  <View className="flex-1 flex-row items-center gap-2.5">
                    <View
                      style={{ backgroundColor: isPassed ? colors.emeraldSoft : colors.accentSoft }}
                      className="h-9 w-9 items-center justify-center rounded-xl"
                    >
                      {isPassed ? (
                        <CheckCircle2 color={PERC_COLORS.emerald600} size={18} />
                      ) : (
                        <Target color={colors.accent} size={16} />
                      )}
                    </View>
                    <View className="flex-1">
                      <Text style={{ color: colors.textMuted }} className="text-[10px] font-bold uppercase tracking-wider">
                        Chapter {ch.chapter_number}
                      </Text>
                      <Text style={{ color: colors.textHeading }} className="text-sm font-bold leading-5">{ch.title}</Text>
                    </View>
                  </View>
                  <View className="flex-row items-center gap-2">
                    {isPassed ? <StatusPill label="Passed" tone="emerald" /> : null}
                    {isExpanded ? (
                      <ChevronUp color={colors.accent} size={18} />
                    ) : (
                      <ChevronDown color={colors.textMuted} size={18} />
                    )}
                  </View>
                </Pressable>

                {isExpanded ? (
                  <Animated.View
                    entering={FadeIn.duration(180)}
                    exiting={FadeOut.duration(140)}
                    style={{ backgroundColor: colors.cardElevated, borderTopColor: colors.borderSubtle }}
                    className="border-t px-3 pb-3 pt-2.5"
                  >
                    {isLoadingConcepts ? (
                      <View className="flex-row items-center justify-center gap-2 py-4">
                        <ActivityIndicator size="small" color={colors.accent} />
                        <Text style={{ color: colors.textMuted }} className="text-xs font-medium">
                          Loading concepts...
                        </Text>
                      </View>
                    ) : chErr ? (
                      <Text className="px-1 py-2 text-xs font-medium text-rose-500">{chErr}</Text>
                    ) : concepts.length === 0 ? (
                      <Text style={{ color: colors.textMuted }} className="px-1 py-2 text-xs">
                        No concepts added to this chapter yet.
                      </Text>
                    ) : (
                      concepts.map((c) => (
                        <PressableScale
                          key={c.id}
                          onPress={() =>
                            navigation.navigate('PracticeSession', {
                              conceptId: c.id,
                              conceptTitle: c.title,
                              difficulty,
                            })
                          }
                          style={{ backgroundColor: colors.card, borderColor: colors.border }}
                          className="mb-2 flex-row items-center justify-between rounded-xl border p-3"
                        >
                          <View style={{ backgroundColor: colors.accentSoft }} className="mr-3 h-7 w-7 items-center justify-center rounded-lg">
                            <Text style={{ color: colors.accent }} className="text-xs font-extrabold">
                              {c.order_index}
                            </Text>
                          </View>
                          <View className="flex-1 pr-2">
                            <Text style={{ color: colors.textHeading }} className="text-xs font-bold">{c.title}</Text>
                            {c.syllabus_status === 'enrichment' ? (
                              <Text className="mt-0.5 text-[10px] font-medium text-amber-500">
                                Optional Enrichment
                              </Text>
                            ) : null}
                          </View>
                          <View className="flex-row items-center">
                            <Text style={{ color: colors.accent }} className="text-xs font-bold">Practice</Text>
                            <ChevronRight color={colors.accent} size={14} />
                          </View>
                        </PressableScale>
                      ))
                    )}
                  </Animated.View>
                ) : null}
              </Animated.View>
            </View>
          );
        })
      )}
    </ScreenContainer>
  );
}
