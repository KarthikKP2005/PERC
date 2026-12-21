import type { NativeStackScreenProps } from '@react-navigation/native-stack';
import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useRef, useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';
import {
  fetchTeacherInterventions,
  fetchTeacherStudentAnalytics,
  fetchTeacherStudentAttendance,
  generateTeacherStudentReport,
  postTeacherFeedback,
  reviewTeacherIntervention,
  sendTeacherReminder,
  type AttendanceRecord,
  type InterventionItem,
  type TeacherStudentAnalytics,
} from '../../api/client';
import { EmptyState, ErrorState, LoadingState, MetricCard, ScreenContainer } from '../../components/StateViews';
import type { TeacherStudentsStackParamList } from '../../navigation/TeacherStudentsStackNavigator';

type Props = NativeStackScreenProps<TeacherStudentsStackParamList, 'StudentDetail'>;

export function TeacherStudentDetailScreen({ route }: Props) {
  const { studentId, studentName, boardDisplay } = route.params;
  const [analytics, setAnalytics] = useState<TeacherStudentAnalytics | null>(null);
  const [attendance, setAttendance] = useState<AttendanceRecord[]>([]);
  const [interventions, setInterventions] = useState<InterventionItem[]>([]);
  const [feedbackText, setFeedbackText] = useState('');
  const [reminderTitle, setReminderTitle] = useState('');
  const [reminderMessage, setReminderMessage] = useState('');
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);

  const load = useCallback(async () => {
    if (!hasLoadedRef.current) setLoading(true);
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
      hasLoadedRef.current = true;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load student details.');
    } finally {
      setLoading(false);
    }
  }, [studentId]);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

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

  const handleSendReminder = async () => {
    if (reminderTitle.trim().length < 3 || reminderMessage.trim().length < 3) {
      setError('Enter both reminder title and message (at least 3 characters).');
      return;
    }
    try {
      setError(null);
      await sendTeacherReminder({
        student_id: studentId,
        title: reminderTitle.trim(),
        message: reminderMessage.trim(),
        notify_parent: true,
      });
      setReminderTitle('');
      setReminderMessage('');
      setNotice('Reminder notification dispatched to student and linked parent.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to send reminder notification.');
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
        {boardDisplay ? `Board: ${boardDisplay} • ` : ''}Individual Performance, Attendance & Auditable Interventions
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

      <Text className="mb-2 text-sm font-bold text-slate-900">
        Subject Performance ({analytics.progress.subject_performance.length})
      </Text>
      {analytics.progress.subject_performance.length === 0 ? (
        <EmptyState
          title="No enrolled subjects"
          description="Subject mastery will appear once this student is enrolled in subjects."
        />
      ) : (
        analytics.progress.subject_performance.map((sp) => (
          <View key={sp.subject_id} className="mb-2.5 rounded-2xl border border-slate-200 bg-white p-3.5">
            <View className="flex-row items-center justify-between">
              <Text className="text-sm font-semibold text-slate-900">{sp.subject_name}</Text>
              <Text className="text-xs font-bold text-brand-700">
                {sp.accuracy_pct !== null ? `${sp.accuracy_pct}%` : 'No attempts'}
              </Text>
            </View>
            <Text className="mt-1 text-xs text-slate-500">
              Mastered {sp.mastered_concepts}/{sp.total_core_concepts} core concepts •{' '}
              {sp.attempted_questions} attempted
            </Text>
          </View>
        ))
      )}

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

      <View className="mt-3 rounded-2xl border border-slate-200 bg-white p-4">
        <Text className="text-sm font-bold text-slate-900">Send Study / Revision Reminder Notification</Text>
        <TextInput
          value={reminderTitle}
          onChangeText={setReminderTitle}
          placeholder="Reminder title (e.g., Revise Irrational Numbers)"
          className="mt-2 rounded-xl border border-slate-300 px-3 py-2 text-sm"
        />
        <TextInput
          value={reminderMessage}
          onChangeText={setReminderMessage}
          placeholder="Reminder message for student & parent notifications..."
          multiline
          className="mt-2 rounded-xl border border-slate-300 px-3 py-2 text-sm"
        />
        <Pressable
          onPress={() => void handleSendReminder()}
          className="mt-3 items-center rounded-xl bg-slate-800 py-2.5"
        >
          <Text className="text-xs font-semibold text-white">Send Reminder Notification</Text>
        </Pressable>
      </View>
    </ScreenContainer>
  );
}
