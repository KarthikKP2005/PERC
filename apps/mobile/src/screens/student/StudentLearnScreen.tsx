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
              chapters.map((ch) => (
                <Pressable
                  key={ch.id}
                  onPress={() => navigation.navigate('ChapterOverview', { chapterId: ch.id })}
                  className="mb-3 rounded-2xl border border-slate-200 bg-white p-4 active:opacity-80"
                >
                  <View className="flex-row items-center justify-between">
                    <Text className="flex-1 text-sm font-bold text-slate-900">
                      Chapter {ch.chapter_number}: {ch.title}
                    </Text>
                    <Text className="ml-2 text-xs font-semibold text-brand-600">Study →</Text>
                  </View>
                  <Text className="mt-1.5 text-xs leading-5 text-slate-600">{ch.glimpse}</Text>
                </Pressable>
              ))
            )}
          </View>
        );
      })}
    </ScreenContainer>
  );
}
