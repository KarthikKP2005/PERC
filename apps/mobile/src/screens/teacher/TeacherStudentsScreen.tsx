import { useFocusEffect, useNavigation } from '@react-navigation/native';
import type { NativeStackNavigationProp } from '@react-navigation/native-stack';
import { useCallback, useRef, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import {
  fetchTeacherInterventions,
  fetchTeacherStudents,
  type InterventionItem,
  type TeacherAssignedStudent,
} from '../../api/client';
import { EmptyState, ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';
import type { TeacherStudentsStackParamList } from '../../navigation/TeacherStudentsStackNavigator';

export function TeacherStudentsScreen() {
  const navigation =
    useNavigation<NativeStackNavigationProp<TeacherStudentsStackParamList>>();
  const [students, setStudents] = useState<TeacherAssignedStudent[]>([]);
  const [interventions, setInterventions] = useState<InterventionItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);

  const load = useCallback(async () => {
    if (!hasLoadedRef.current) setLoading(true);
    setError(null);
    try {
      const [sList, ivList] = await Promise.all([
        fetchTeacherStudents(),
        fetchTeacherInterventions(),
      ]);
      setStudents(sList);
      setInterventions(ivList);
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load assigned students.');
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  if (loading) return <LoadingState message="Loading assigned students..." />;
  if (error) {
    return (
      <ScreenContainer>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }

  const pendingInterventions = interventions.filter((i) => i.status === 'pending_review');

  return (
    <ScreenContainer>
      <Text className="text-xl font-bold text-slate-900">Assigned Students</Text>
      <Text className="mb-4 mt-1 text-xs text-slate-500">
        Tap a student to inspect analytics, approve interventions, or send feedback.
      </Text>

      {pendingInterventions.length > 0 ? (
        <View className="mb-4 rounded-2xl border border-rose-200 bg-rose-50 p-4">
          <Text className="text-xs font-bold uppercase text-rose-800">
            {pendingInterventions.length} Intervention Alert(s) Pending Review
          </Text>
          {pendingInterventions.map((iv) => (
            <Pressable
              key={iv.id}
              onPress={() =>
                navigation.navigate('StudentDetail', {
                  studentId: iv.student_id,
                  studentName: iv.student_name,
                })
              }
              className="mt-2 rounded-xl bg-white p-3"
            >
              <Text className="text-xs font-bold text-slate-900">{iv.student_name}</Text>
              <Text className="mt-0.5 text-xs text-rose-700">{iv.trigger_reason}</Text>
            </Pressable>
          ))}
        </View>
      ) : null}

      {students.length === 0 ? (
        <EmptyState
          title="No assigned students yet"
          description="Your administrator will allocate students and subjects to your profile."
        />
      ) : (
        students.map((st) => (
          <Pressable
            key={`${st.student_id}-${st.subject_id}`}
            onPress={() =>
              navigation.navigate('StudentDetail', {
                studentId: st.student_id,
                studentName: st.full_name,
                boardDisplay: st.board_display ?? st.education_board,
              })
            }
            className="mb-3 rounded-2xl border border-slate-200 bg-white p-4 active:opacity-80"
          >
            <View className="flex-row items-center justify-between">
              <Text className="text-base font-semibold text-slate-900">{st.full_name}</Text>
              <View className="rounded-full bg-brand-50 px-2.5 py-1">
                <Text className="text-xs font-semibold text-brand-700">{st.subject_name}</Text>
              </View>
            </View>
            <Text className="mt-1 text-xs text-slate-500">
              {st.class_name ?? 'Class 10'}
              {st.board_display ? ` • ${st.board_display}` : ''}
              {st.batch_name ? ` • ${st.batch_name}` : ''}
            </Text>
            <Text className="mt-1 text-xs font-semibold text-brand-600">
              View Progress & Interventions →
            </Text>
          </Pressable>
        ))
      )}
    </ScreenContainer>
  );
}
