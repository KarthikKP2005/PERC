import { useCallback, useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { fetchTeacherStudents, type TeacherAssignedStudent } from '../../api/client';
import { EmptyState, ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';

export function TeacherStudentsScreen() {
  const [students, setStudents] = useState<TeacherAssignedStudent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setStudents(await fetchTeacherStudents());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load assigned students.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <LoadingState message="Loading assigned students..." />;
  if (error) {
    return (
      <ScreenContainer>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }

  return (
    <ScreenContainer>
      <Text className="text-xl font-bold text-slate-900">Assigned Students</Text>
      <Text className="mb-4 mt-1 text-xs text-slate-500">
        Only students allocated to your subjects appear here.
      </Text>

      {students.length === 0 ? (
        <EmptyState
          title="No assigned students yet"
          description="Your administrator will allocate students and subjects to your profile."
        />
      ) : (
        students.map((st) => (
          <View
            key={`${st.student_id}-${st.subject_id}`}
            className="mb-3 rounded-2xl border border-slate-200 bg-white p-4"
          >
            <View className="flex-row items-center justify-between">
              <Text className="text-base font-semibold text-slate-900">{st.full_name}</Text>
              <View className="rounded-full bg-brand-50 px-2.5 py-1">
                <Text className="text-xs font-semibold text-brand-700">{st.subject_name}</Text>
              </View>
            </View>
            <Text className="mt-1 text-xs text-slate-500">
              {st.class_name ?? 'Class 10'} {st.batch_name ? `• ${st.batch_name}` : ''}
            </Text>
            <Text className="mt-0.5 text-xs text-slate-400">{st.email}</Text>
          </View>
        ))
      )}
    </ScreenContainer>
  );
}
