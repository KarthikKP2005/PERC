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
import { NotificationBellButton } from '../../components/NotificationBellButton';
import { EmptyState, ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';
import { AppHeader } from '../../components/ui/AppHeader';
import { useTheme } from '../../context/ThemeContext';
import type { TeacherStudentsStackParamList } from '../../navigation/TeacherStudentsStackNavigator';
import { CARD_SHADOW } from '../../theme/tokens';

export function TeacherStudentsScreen() {
  const navigation =
    useNavigation<NativeStackNavigationProp<TeacherStudentsStackParamList>>();
  const { colors } = useTheme();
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
      <AppHeader
        eyebrow="Teacher Workspace"
        title="Assigned Students"
        subtitle="Tap a student to inspect analytics, approve interventions, or send feedback."
        rightSlot={<NotificationBellButton />}
      />

      {pendingInterventions.length > 0 ? (
        <View
          style={{ backgroundColor: colors.roseSoft, borderColor: '#f43f5e55' }}
          className="mb-4 rounded-2xl border p-4"
        >
          <Text className="text-xs font-bold uppercase text-rose-500">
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
              style={{ backgroundColor: colors.card }}
              className="mt-2 rounded-xl p-3"
            >
              <Text style={{ color: colors.textHeading }} className="text-xs font-bold">{iv.student_name}</Text>
              <Text className="mt-0.5 text-xs text-rose-500">{iv.trigger_reason}</Text>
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
                parentName: st.parent_name ?? null,
                parentPhone: st.parent_phone ?? null,
              })
            }
            style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
            className="mb-3 rounded-2xl border p-4 active:opacity-80"
          >
            <View className="flex-row items-center justify-between">
              <Text style={{ color: colors.textHeading }} className="text-base font-semibold">{st.full_name}</Text>
              <View style={{ backgroundColor: colors.accentSoft }} className="rounded-full px-2.5 py-1">
                <Text style={{ color: colors.accent }} className="text-xs font-semibold">{st.subject_name}</Text>
              </View>
            </View>
            <Text style={{ color: colors.textMuted }} className="mt-1 text-xs">
              {st.class_name ?? 'Class 10'}
              {st.board_display ? ` • ${st.board_display}` : ''}
              {st.batch_name ? ` • ${st.batch_name}` : ''}
            </Text>
            <Text style={{ color: colors.accent }} className="mt-1 text-xs font-semibold">
              View Progress, Completion & Reports →
            </Text>
          </Pressable>
        ))
      )}
    </ScreenContainer>
  );
}
