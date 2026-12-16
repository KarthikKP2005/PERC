import type { NativeStackScreenProps } from '@react-navigation/native-stack';
import { useCallback, useEffect, useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';
import {
  fetchTeacherInterventions,
  fetchTeacherStudentAnalytics,
  fetchTeacherStudentAttendance,
  generateTeacherStudentReport,
  postTeacherFeedback,
  reviewTeacherIntervention,
  type AttendanceRecord,
  type InterventionItem,
  type TeacherStudentAnalytics,
} from '../../api/client';
import { EmptyState, ErrorState, LoadingState, MetricCard, ScreenContainer } from '../../components/StateViews';
import type { TeacherStudentsStackParamList } from '../../navigation/TeacherStudentsStackNavigator';

type Props = NativeStackScreenProps<TeacherStudentsStackParamList, 'StudentDetail'>;

export function TeacherStudentDetailScreen({ route }: Props) {
  const { studentId, studentName } = route.params;
  const [analytics, setAnalytics] = useState<TeacherStudentAnalytics | null>(null);
  const [attendance, setAttendance] = useState<AttendanceRecord[]>([]);
  const [interventions, setInterventions] = useState<InterventionItem[]>([]);
  const [feedbackText, setFeedbackText] = useState('');
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ana, att, ivs] = await Promise.all([
        fetchTeacherStudentAnalytics(studentId),
        fetchTeacherStudentAttendance(studentId),
        fetchTeacherInterventions(),
      ]);
      setAnalytics(ana);
      setAttendance(att);
      setInterventions(ivs.filter((i) => i.student_id === studentId));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load student details.');
    } finally {
      setLoading(false);
    }
  }, [studentId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleReviewIntervention = async (
    id: string,
    action: 'approve' | 'resolve' | 'dismiss',
  ) => {
    try {
      await reviewTeacherIntervention(id, action);
      setNotice(`Intervention marked as ${action} (auditable record logged).`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to update intervention.');
    }
  };

  const handleSendFeedback = async () => {
    if (feedbackText.trim().length < 3) {
      setError('Enter at least 3 characters of feedback.');
      return;
    }
    try {
      setError(null);
      await postTeacherFeedback({
        student_id: studentId,
        category: 'academic',
        feedback_text: feedbackText.trim(),
        requires_parent_visibility: true,
      });
      setFeedbackText('');
      setNotice('Feedback saved and shared with student and linked parent.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to save feedback.');
    }
  };

  const handleGenerateReport = async () => {
    try {
      setError(null);
      const rep = await generateTeacherStudentReport(studentId);
      setNotice(
        `Weekly report generated (WhatsApp status: ${rep.whatsapp_sim_status}).`,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to generate weekly report.');
    }
  };

  if (loading) return <LoadingState message="Loading student analytics..." />;
  if (error && !analytics) {
    return (
      <ScreenContainer>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }
  if (!analytics) return null;

  const presentCount = attendance.filter((a) => a.status === 'present' || a.status === 'late').length;
  const attPct =
    attendance.length > 0 ? Math.round((presentCount / attendance.length) * 100) : null;

  return (
    <ScreenContainer>
      <Text className="text-xl font-bold text-slate-900">{studentName}</Text>
      <Text className="mb-4 mt-1 text-xs text-slate-500">
        Individual Performance, Attendance & Auditable Interventions
      </Text>

      {notice ? (
        <View className="mb-3 rounded-xl border border-emerald-200 bg-emerald-50 p-3">
          <Text className="text-xs font-medium text-emerald-800">{notice}</Text>
        </View>
      ) : null}
      {error ? <ErrorState message={error} onRetry={() => void load()} /> : null}

      <MetricCard
        label="Overall Accuracy & Attendance"
        value={`${
          analytics.progress.overall_accuracy_pct !== null
            ? `${analytics.progress.overall_accuracy_pct}%`
            : 'No attempts'
        } • ${attPct !== null ? `${attPct}% att.` : 'No attendance'}`}
        hint={`${analytics.weak_concepts.weak_concepts.length} weak concept(s) detected`}
      />

      <Pressable
        onPress={() => void handleGenerateReport()}
        className="mb-4 items-center rounded-xl bg-slate-900 py-3 active:opacity-85"
      >
        <Text className="text-xs font-semibold text-white">
          Generate Weekly Report & Notify Parent
        </Text>
      </Pressable>

      <Text className="mb-2 text-sm font-bold text-slate-900">
        Interventions ({interventions.length})
      </Text>
      {interventions.length === 0 ? (
        <EmptyState
          title="No intervention alerts"
          description="Automated alerts appear when concepts require attention or attendance drops."
        />
      ) : (
        interventions.map((iv) => (
          <View key={iv.id} className="mb-3 rounded-2xl border border-rose-200 bg-white p-4">
            <Text className="text-xs font-bold uppercase text-rose-700">{iv.status}</Text>
            <Text className="mt-1 text-xs font-semibold text-slate-900">{iv.trigger_reason}</Text>
            {iv.status === 'pending_review' ? (
              <View className="mt-3 flex-row gap-2">
                <Pressable
                  onPress={() => void handleReviewIntervention(iv.id, 'approve')}
                  className="flex-1 items-center rounded-lg bg-brand-600 py-2"
                >
                  <Text className="text-xs font-semibold text-white">Approve</Text>
                </Pressable>
                <Pressable
                  onPress={() => void handleReviewIntervention(iv.id, 'resolve')}
                  className="flex-1 items-center rounded-lg bg-emerald-600 py-2"
                >
                  <Text className="text-xs font-semibold text-white">Resolve</Text>
                </Pressable>
              </View>
            ) : null}
          </View>
        ))
      )}

      <View className="mt-3 rounded-2xl border border-slate-200 bg-white p-4">
        <Text className="text-sm font-bold text-slate-900">Send Parent-Visible Feedback</Text>
        <TextInput
          value={feedbackText}
          onChangeText={setFeedbackText}
          placeholder="Write constructive feedback..."
          multiline
          className="mt-2 rounded-xl border border-slate-300 px-3 py-2 text-sm"
        />
        <Pressable
          onPress={() => void handleSendFeedback()}
          className="mt-3 items-center rounded-xl bg-brand-600 py-2.5"
        >
          <Text className="text-xs font-semibold text-white">Submit Feedback</Text>
        </Pressable>
      </View>
    </ScreenContainer>
  );
}
