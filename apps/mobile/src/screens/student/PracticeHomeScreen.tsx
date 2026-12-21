import { useFocusEffect, useNavigation } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useCallback, useRef, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import {
  fetchStudentAcademic,
  fetchStudentChapterDetail,
  fetchStudentTests,
  type ConceptItem,
  type StudentAcademicBundle,
  type StudentTestSummary,
} from '../../api/client';
import { EmptyState, ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';
import type { PracticeStackParamList } from '../../navigation/PracticeStackNavigator';

export function PracticeHomeScreen() {
  const navigation = useNavigation<NativeStackNavigationProp<PracticeStackParamList>>();
  const [mode, setMode] = useState<'practice' | 'tests'>('practice');
  const [academic, setAcademic] = useState<StudentAcademicBundle | null>(null);
  const [conceptsByChapter, setConceptsByChapter] = useState<Record<string, ConceptItem[]>>({});
  const [tests, setTests] = useState<StudentTestSummary[]>([]);
  const [difficulty, setDifficulty] = useState<'all' | 'easy' | 'medium' | 'hard'>('all');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);

  const load = useCallback(async () => {
    if (!hasLoadedRef.current) setLoading(true);
    setError(null);
    try {
      const [acad, testList] = await Promise.all([fetchStudentAcademic(), fetchStudentTests()]);
      setAcademic(acad);
      setTests(testList);

      const unlockedChapters = acad.chapters.filter((ch) => ch.is_unlocked !== false);
      const details = await Promise.all(
        unlockedChapters.map((ch) => fetchStudentChapterDetail(ch.id)),
      );
      const map: Record<string, ConceptItem[]> = {};
      details.forEach((d) => {
        map[d.chapter.id] = d.concepts;
      });
      setConceptsByChapter(map);
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load practice and tests.');
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  if (loading) return <LoadingState message="Loading Practice Arena & Tests..." />;
  if (error) {
    return (
      <ScreenContainer>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }

  return (
    <ScreenContainer>
      <Text className="text-xl font-bold text-slate-900">Practice & Assessments</Text>
      <Text className="mb-4 mt-1 text-xs text-slate-500">
        Build mastery concept-by-concept or take assigned weekly tests.
      </Text>

      <View className="mb-4 flex-row rounded-xl bg-slate-200/70 p-1">
        <Pressable
          onPress={() => setMode('practice')}
          className={`flex-1 items-center rounded-lg py-2 ${mode === 'practice' ? 'bg-white' : ''}`}
        >
          <Text
            className={`text-xs font-semibold ${
              mode === 'practice' ? 'text-brand-700' : 'text-slate-600'
            }`}
          >
            Practice Arena
          </Text>
        </Pressable>
        <Pressable
          onPress={() => setMode('tests')}
          className={`flex-1 items-center rounded-lg py-2 ${mode === 'tests' ? 'bg-white' : ''}`}
        >
          <Text
            className={`text-xs font-semibold ${
              mode === 'tests' ? 'text-brand-700' : 'text-slate-600'
            }`}
          >
            Weekly Tests ({tests.length})
          </Text>
        </Pressable>
      </View>

      {mode === 'practice' ? (
        <View>
          <View className="mb-4 flex-row gap-2">
            {(['all', 'easy', 'medium', 'hard'] as const).map((lvl) => (
              <Pressable
                key={lvl}
                onPress={() => setDifficulty(lvl)}
                className={`rounded-full px-3 py-1.5 ${
                  difficulty === lvl ? 'bg-brand-600' : 'bg-white border border-slate-200'
                }`}
              >
                <Text
                  className={`text-xs font-semibold capitalize ${
                    difficulty === lvl ? 'text-white' : 'text-slate-700'
                  }`}
                >
                  {lvl}
                </Text>
              </Pressable>
            ))}
          </View>

          {!academic || academic.subjects.length === 0 ? (
            <EmptyState
              title="No enrolled subjects available"
              description="Enrolled subjects and published chapters will appear here."
            />
          ) : (
            academic.subjects.map((subj) => {
              const subjChapters = academic.chapters.filter((ch) => ch.subject_id === subj.id);
              return (
                <View key={subj.id} className="mb-5">
                  <Text className="mb-2 text-base font-bold text-brand-700">
                    {subj.name} ({subj.code})
                  </Text>
                  {subjChapters.length === 0 ? (
                    <EmptyState
                      title={`No published chapters in ${subj.name}`}
                      description="Practice concepts appear once chapters and concepts are published."
                    />
                  ) : (
                    subjChapters.map((ch) => {
                      const isUnlocked = ch.is_unlocked !== false;
                      const concepts = conceptsByChapter[ch.id] ?? [];
                      return (
                        <View key={ch.id} className="mb-4">
                          <View className="mb-2 flex-row items-center justify-between">
                            <Text className="text-sm font-bold text-slate-900">
                              Ch {ch.chapter_number}: {ch.title}
                            </Text>
                            {!isUnlocked ? (
                              <Text className="rounded-full bg-slate-200 px-2 py-0.5 text-[10px] font-bold text-slate-600">
                                Locked
                              </Text>
                            ) : null}
                          </View>
                          {!isUnlocked ? (
                            <Text className="mb-2 text-xs text-slate-500">
                              Locked — score ≥{ch.passing_threshold_pct ?? 80}% in the previous chapter assessment to unlock practice.
                            </Text>
                          ) : concepts.length === 0 ? (
                            <Text className="mb-2 text-xs text-slate-500">
                              No concepts added to this chapter yet.
                            </Text>
                          ) : (
                            concepts.map((c) => (
                              <Pressable
                                key={c.id}
                                onPress={() =>
                                  navigation.navigate('PracticeSession', {
                                    conceptId: c.id,
                                    conceptTitle: c.title,
                                    difficulty,
                                  })
                                }
                                className="mb-2 flex-row items-center justify-between rounded-2xl border border-slate-200 bg-white p-4 active:opacity-80"
                              >
                                <View className="flex-1 pr-2">
                                  <Text className="text-sm font-semibold text-slate-900">
                                    {c.order_index}. {c.title}
                                  </Text>
                                  {c.syllabus_status === 'enrichment' ? (
                                    <Text className="mt-0.5 text-[11px] text-amber-700">
                                      Optional Enrichment
                                    </Text>
                                  ) : null}
                                </View>
                                <Text className="text-xs font-semibold text-brand-600">
                                  Practice →
                                </Text>
                              </Pressable>
                            ))
                          )}
                        </View>
                      );
                    })
                  )}
                </View>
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
              const isLocked = t.is_unlocked === false;
              const isMastery = Boolean(t.is_chapter_mastery);
              const needsRetake =
                isMastery &&
                t.chapter_passed === false &&
                t.latest_attempt_status === 'evaluated';
              return (
                <View key={t.id} className="mb-3 rounded-2xl border border-slate-200 bg-white p-4">
                  <View className="flex-row items-center justify-between gap-2">
                    <Text className="flex-1 text-xs font-semibold uppercase text-brand-600">
                      {t.subject_name} • {t.duration_minutes} mins • {t.total_marks} marks
                    </Text>
                    {isMastery ? (
                      <Text
                        className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${
                          t.chapter_passed
                            ? 'bg-emerald-100 text-emerald-800'
                            : isLocked
                            ? 'bg-slate-200 text-slate-600'
                            : 'bg-amber-100 text-amber-800'
                        }`}
                      >
                        {t.chapter_passed
                          ? 'Passed ≥80%'
                          : isLocked
                          ? 'Locked'
                          : 'Mastery Gate'}
                      </Text>
                    ) : null}
                  </View>
                  <Text className="mt-1 text-base font-bold text-slate-900">{t.title}</Text>
                  {t.chapter_title ? (
                    <Text className="mt-0.5 text-xs text-slate-500">Chapter: {t.chapter_title}</Text>
                  ) : null}

                  {isLocked ? (
                    <Text className="mt-2 rounded-xl bg-slate-100 p-3 text-xs text-slate-600">
                      Locked: pass the previous chapter assessment with at least{' '}
                      {t.passing_threshold_pct ?? 80}% to unlock.
                    </Text>
                  ) : t.latest_attempt_id && t.latest_attempt_status !== 'in_progress' ? (
                    <View className="mt-3 flex-row items-center justify-between gap-2 rounded-xl bg-slate-50 p-3">
                      <Text className="flex-1 text-xs font-semibold text-slate-700">
                        Score: {t.latest_score}/{t.total_marks} ({t.latest_accuracy_pct}%)
                      </Text>
                      <Pressable
                        onPress={() =>
                          navigation.navigate('TestResult', { attemptId: t.latest_attempt_id! })
                        }
                        className="rounded-lg bg-slate-900 px-3 py-1.5"
                      >
                        <Text className="text-xs font-semibold text-white">Review</Text>
                      </Pressable>
                      {needsRetake ? (
                        <Pressable
                          onPress={() => navigation.navigate('WeeklyTestRunner', { testId: t.id })}
                          className="rounded-lg bg-brand-600 px-3 py-1.5"
                        >
                          <Text className="text-xs font-semibold text-white">Retake</Text>
                        </Pressable>
                      ) : null}
                    </View>
                  ) : (
                    <Pressable
                      onPress={() => navigation.navigate('WeeklyTestRunner', { testId: t.id })}
                      className="mt-3 items-center rounded-xl bg-brand-600 py-2.5 active:opacity-80"
                    >
                      <Text className="text-xs font-semibold text-white">
                        {t.latest_attempt_status === 'in_progress' ? 'Resume Test' : 'Start Test'}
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
