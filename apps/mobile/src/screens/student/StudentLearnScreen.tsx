import { useFocusEffect, useNavigation } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useCallback, useRef, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import { fetchStudentAcademic, type StudentAcademicBundle } from '../../api/client';
import { EmptyState, ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';
import type { LearnStackParamList } from '../../navigation/LearnStackNavigator';

export function StudentLearnScreen() {
  const navigation = useNavigation<NativeStackNavigationProp<LearnStackParamList>>();
  const [bundle, setBundle] = useState<StudentAcademicBundle | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);

  const load = useCallback(async () => {
    if (!hasLoadedRef.current) setLoading(true);
    setError(null);
    try {
      setBundle(await fetchStudentAcademic());
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load subjects.');
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  if (loading) return <LoadingState message="Loading assigned subjects..." />;
  if (error) {
    return (
      <ScreenContainer>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }
  if (!bundle || bundle.subjects.length === 0) {
    return (
      <ScreenContainer>
        <EmptyState
          title="No subjects assigned yet"
          description="Your administrator will enroll you in your class subjects."
        />
      </ScreenContainer>
    );
  }

  return (
    <ScreenContainer>
      <Text className="text-xl font-bold text-slate-900">My Learning</Text>
      <Text className="mb-4 mt-1 text-xs text-slate-500">
        Tap a chapter to view learning objectives, concepts, worked examples, formulas, and notes.
      </Text>

      {bundle.subjects.map((subj) => {
        const chapters = bundle.chapters.filter((ch) => ch.subject_id === subj.id);
        return (
          <View key={subj.id} className="mb-5">
            <Text className="mb-2 text-base font-bold text-brand-700">
              {subj.name} ({subj.code})
            </Text>
            {chapters.length === 0 ? (
              <EmptyState
                title={`No published chapters in ${subj.name}`}
                description="Published chapters will appear here."
              />
            ) : (
              chapters.map((ch, idx) => {
                const prevUnit = idx > 0 ? chapters[idx - 1].unit_name : null;
                const showUnitHeader = Boolean(ch.unit_name) && ch.unit_name !== prevUnit;
                const isUnlocked = ch.is_unlocked !== false;
                const isPassed = Boolean(ch.is_passed);
                const threshold = ch.passing_threshold_pct ?? 80;
                return (
                  <View key={ch.id}>
                    {showUnitHeader ? (
                      <View className="mb-2 mt-1 rounded-xl border border-slate-200 bg-slate-100 px-3 py-1.5">
                        <Text className="text-[11px] font-bold uppercase text-slate-700">
                          Unit {ch.unit_number ?? ''}: {ch.unit_name}
                          {ch.unit_marks ? ` • ${ch.unit_marks} marks` : ''}
                        </Text>
                      </View>
                    ) : null}
                    <Pressable
                      onPress={() => navigation.navigate('ChapterOverview', { chapterId: ch.id })}
                      className={`mb-3 rounded-2xl border p-4 active:opacity-80 ${
                        isUnlocked
                          ? 'border-slate-200 bg-white'
                          : 'border-slate-200 bg-slate-100/80'
                      }`}
                    >
                    <View className="flex-row items-center justify-between gap-2">
                      <Text
                        className={`flex-1 text-sm font-bold ${
                          isUnlocked ? 'text-slate-900' : 'text-slate-500'
                        }`}
                      >
                        Chapter {ch.chapter_number}: {ch.title}
                      </Text>
                      <Text
                        className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                          isPassed
                            ? 'bg-emerald-100 text-emerald-800'
                            : isUnlocked
                            ? 'bg-brand-100 text-brand-800'
                            : 'bg-slate-200 text-slate-600'
                        }`}
                      >
                        {isPassed ? 'Passed' : isUnlocked ? 'Unlocked' : 'Locked'}
                      </Text>
                    </View>
                    <Text className="mt-1.5 text-xs leading-5 text-slate-600">{ch.glimpse}</Text>
                    <View className="mt-2.5 flex-row items-center justify-between">
                      <Text className="text-[11px] font-medium text-slate-500">
                        {!isUnlocked
                          ? `Pass previous chapter (≥${threshold}%) to unlock`
                          : ch.total_attempts && ch.total_attempts > 0
                          ? `Best Mastery: ${ch.best_mastery_pct ?? 0}% • ${ch.total_attempts} attempt(s)`
                          : `Target Mastery: ≥${threshold}%`}
                      </Text>
                      <Text
                        className={`text-xs font-semibold ${
                          isUnlocked ? 'text-brand-600' : 'text-slate-500'
                        }`}
                      >
                        {isUnlocked ? 'Study →' : 'Locked'}
                      </Text>
                    </View>
                    </Pressable>
                  </View>
                );
              })
            )}
          </View>
        );
      })}
    </ScreenContainer>
  );
}
