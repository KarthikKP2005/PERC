import type { NativeStackScreenProps } from '@react-navigation/native-stack';
import { useFocusEffect } from '@react-navigation/native';
import { CheckSquare, Share2, Square } from 'lucide-react-native';
import { useCallback, useRef, useState } from 'react';
import { Alert, Pressable, Text, TextInput, View } from 'react-native';
import {
  attachLocalPdfToShareSheet,
  fetchTeacherAcademic,
  fetchTeacherInterventions,
  fetchTeacherStudentAnalytics,
  fetchTeacherStudentAttendance,
  fetchTeacherStudents,
  formatWhatsAppDigits,
  openWhatsAppChatForPhone,
  postTeacherFeedback,
  reviewTeacherIntervention,
  sendTeacherReminder,
  shareTeacherWeeklyReportPdf,
  toggleConceptTeachingStatus,
  type AttendanceRecord,
  type InterventionItem,
  type TeacherAcademicBundle,
  type TeacherStudentAnalytics,
} from '../../api/client';
import {
  EmptyState,
  ErrorState,
  LoadingState,
  ScreenContainer,
} from '../../components/StateViews';
import { SlidingSegmentTabs } from '../../components/ui/SlidingSegmentTabs';
import { useTheme } from '../../context/ThemeContext';
import type { TeacherStudentsStackParamList } from '../../navigation/TeacherStudentsStackNavigator';
import { CARD_SHADOW, PERC_COLORS } from '../../theme/tokens';
import { haptics } from '../../utils/haptics';

type Props = NativeStackScreenProps<TeacherStudentsStackParamList, 'StudentDetail'>;
type DetailSubTab = 'performance' | 'completion' | 'feedback';

export function TeacherStudentDetailScreen({ route }: Props) {
  const {
    studentId,
    studentName,
    boardDisplay,
    parentName: routeParentName,
    parentPhone: routeParentPhone,
  } = route.params;
  const { colors, isDark } = useTheme();
  const [subTab, setSubTab] = useState<DetailSubTab>('performance');

  const [analytics, setAnalytics] = useState<TeacherStudentAnalytics | null>(null);
  const [academic, setAcademic] = useState<TeacherAcademicBundle | null>(null);
  const [attendance, setAttendance] = useState<AttendanceRecord[]>([]);
  const [interventions, setInterventions] = useState<InterventionItem[]>([]);
  const [parentName, setParentName] = useState<string | null>(routeParentName ?? null);
  const [parentPhone, setParentPhone] = useState<string | null>(routeParentPhone ?? null);
  const [lastSavedPdfUri, setLastSavedPdfUri] = useState<string | null>(null);

  const [feedbackText, setFeedbackText] = useState('');
  const [weeklyFeedback, setWeeklyFeedback] = useState('');
  const [reminderTitle, setReminderTitle] = useState('');
  const [reminderMessage, setReminderMessage] = useState('');
  const [togglingConceptId, setTogglingConceptId] = useState<string | null>(null);
  const [sharingReport, setSharingReport] = useState(false);

  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const hasLoadedRef = useRef(false);

  const load = useCallback(async () => {
    if (!hasLoadedRef.current) setLoading(true);
    setError(null);
    try {
      const [ana, att, ivs, acad, assignedList] = await Promise.all([
        fetchTeacherStudentAnalytics(studentId),
        fetchTeacherStudentAttendance(studentId),
        fetchTeacherInterventions(),
        fetchTeacherAcademic(),
        fetchTeacherStudents().catch(() => []),
      ]);
      setAnalytics(ana);
      setAttendance(att);
      setInterventions(ivs.filter((i) => i.student_id === studentId));
      setAcademic(acad);
      const matched = assignedList.find((s) => s.student_id === studentId);
      if (matched) {
        setParentName(matched.parent_name ?? null);
        setParentPhone(matched.parent_phone ?? null);
      }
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

  const handleToggleConcept = async (conceptId: string, chapterId: string, currentTaught: boolean) => {
    const ch = academic?.chapters.find((c) => c.id === chapterId);
    const subj = academic?.subjects.find((s) => s.id === ch?.subject_id);
    if (!subj?.class_id) {
      setError('Unable to determine class for this topic.');
      return;
    }
    haptics.selection();
    setTogglingConceptId(conceptId);
    setError(null);
    try {
      await toggleConceptTeachingStatus(conceptId, subj.class_id, !currentTaught);
      setAcademic((prev) =>
        prev
          ? {
              ...prev,
              concepts: prev.concepts.map((c) =>
                c.id === conceptId ? { ...c, is_taught: !currentTaught } : c,
              ),
            }
          : prev,
      );
      setNotice(!currentTaught ? 'Topic marked completed.' : 'Topic marked pending.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to update topic completion.');
    } finally {
      setTogglingConceptId(null);
    }
  };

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
      if (!weeklyFeedback.trim()) setWeeklyFeedback(feedbackText.trim());
      setFeedbackText('');
      haptics.success();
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
      haptics.success();
      setNotice('Reminder notification dispatched to student and linked parent.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to send reminder notification.');
    }
  };

  const taughtConceptTitles = (academic?.concepts ?? [])
    .filter((c) => c.is_taught)
    .map((c) => c.title);

  const normalizedWaDigits = formatWhatsAppDigits(parentPhone);

  const handleShareWeeklyPdfWhatsApp = async () => {
    setSharingReport(true);
    setError(null);
    setNotice(null);
    try {
      const result = await shareTeacherWeeklyReportPdf(
        studentId,
        studentName,
        {
          teacher_feedback: weeklyFeedback.trim() || undefined,
          concepts_taught: taughtConceptTitles,
        },
        { autoShare: false },
      );
      setLastSavedPdfUri(result.fileUri);
      const kb = Math.max(1, Math.round(result.sizeBytes / 1024));
      haptics.success();

      if (normalizedWaDigits && parentPhone) {
        const displayTarget = `${parentName ? `${parentName} ` : ''}(+${normalizedWaDigits})`;
        setNotice(
          `PDF saved (${result.fileName}, ${kb} KB). Ready to send to ${displayTarget} on WhatsApp.`,
        );
        Alert.alert(
          'Weekly Report PDF Ready',
          `Saved ${result.fileName} (${kb} KB).\n\nWhatsApp does not allow apps to auto-attach a local PDF to a pre-filled phone number without the Business API.\n\nChoose an action for ${displayTarget}:`,
          [
            {
              text: 'Attach PDF (Share Sheet)',
              onPress: () => {
                void attachLocalPdfToShareSheet(result.fileUri, studentName).catch(() => {});
              },
            },
            {
              text: `Open Parent's Chat`,
              onPress: () => {
                void openWhatsAppChatForPhone(parentPhone).catch(() => {});
              },
            },
            { text: 'Close', style: 'cancel' },
          ],
        );
      } else {
        const shared = await attachLocalPdfToShareSheet(result.fileUri, studentName);
        setNotice(
          shared
            ? `PDF report card (${result.fileName}, ${kb} KB) opened in Share Sheet. Note: parent WhatsApp phone is not set yet — ask Admin to add it.`
            : `PDF report card saved locally (${result.fileName}, ${kb} KB), but sharing is unavailable on this device.`,
        );
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to generate and share weekly PDF report.');
    } finally {
      setSharingReport(false);
    }
  };

  if (loading) return <LoadingState message="Loading student workspace..." />;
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

  const studentSubjectIds = new Set(analytics.progress.subject_performance.map((s) => s.subject_id));
  const relevantChapters = (academic?.chapters ?? []).filter((ch) =>
    studentSubjectIds.has(ch.subject_id),
  );

  return (
    <ScreenContainer showScrollToTop>
      <Text style={{ color: colors.textHeading }} className="text-xl font-extrabold">
        {studentName}
      </Text>
      <Text style={{ color: colors.textMuted }} className="mb-4 mt-1 text-xs">
        {boardDisplay ? `Board: ${boardDisplay} • ` : ''}Performance, Topic Completion & Weekly PDF Report
      </Text>

      <SlidingSegmentTabs<DetailSubTab>
        className="mb-4"
        activeKey={subTab}
        onChange={setSubTab}
        pillColor={isDark ? PERC_COLORS.indigo500 : PERC_COLORS.navy900}
        options={[
          { key: 'performance', label: 'Performance' },
          { key: 'completion', label: 'Completion' },
          { key: 'feedback', label: 'Feedback & PDF' },
        ]}
      />

      {notice ? (
        <View
          style={{ backgroundColor: colors.emeraldSoft, borderColor: '#10b98155' }}
          className="mb-3 rounded-xl border p-3"
        >
          <Text className="text-xs font-medium text-emerald-500">{notice}</Text>
        </View>
      ) : null}
      {error ? <ErrorState message={error} onRetry={() => void load()} /> : null}

      {subTab === 'performance' ? (
        <View>
          <View
            style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
            className="mb-4 rounded-2xl border p-4"
          >
            <Text style={{ color: colors.textMuted }} className="text-xs font-semibold">
              Overall Accuracy & Attendance
            </Text>
            <Text style={{ color: colors.textHeading }} className="mt-1.5 text-2xl font-extrabold">
              {analytics.progress.overall_accuracy_pct !== null
                ? `${analytics.progress.overall_accuracy_pct}%`
                : 'No attempts'}{' '}
              • {attPct !== null ? `${attPct}% att.` : 'No attendance'}
            </Text>
            <Text style={{ color: colors.textMuted }} className="mt-1 text-xs">
              {analytics.weak_concepts.weak_concepts.length} weak concept(s) detected
            </Text>
          </View>

          <Text style={{ color: colors.textHeading }} className="mb-2 text-sm font-bold">
            Subject Performance ({analytics.progress.subject_performance.length})
          </Text>
          {analytics.progress.subject_performance.length === 0 ? (
            <EmptyState
              title="No enrolled subjects"
              description="Subject mastery will appear once this student is enrolled in subjects."
            />
          ) : (
            analytics.progress.subject_performance.map((sp) => (
              <View
                key={sp.subject_id}
                style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
                className="mb-2.5 rounded-2xl border p-3.5"
              >
                <View className="flex-row items-center justify-between">
                  <Text style={{ color: colors.textHeading }} className="text-sm font-semibold">
                    {sp.subject_name}
                  </Text>
                  <Text style={{ color: colors.accent }} className="text-xs font-bold">
                    {sp.accuracy_pct !== null ? `${sp.accuracy_pct}%` : 'No attempts'}
                  </Text>
                </View>
                <Text style={{ color: colors.textMuted }} className="mt-1 text-xs">
                  Mastered {sp.mastered_concepts}/{sp.total_core_concepts} core concepts •{' '}
                  {sp.attempted_questions} attempted
                </Text>
              </View>
            ))
          )}

          <Text style={{ color: colors.textHeading }} className="mb-2 mt-3 text-sm font-bold">
            Interventions ({interventions.length})
          </Text>
          {interventions.length === 0 ? (
            <EmptyState
              title="No intervention alerts"
              description="Automated alerts appear when concepts require attention or attendance drops."
            />
          ) : (
            interventions.map((iv) => (
              <View
                key={iv.id}
                style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: '#f43f5e55' }]}
                className="mb-3 rounded-2xl border p-4"
              >
                <Text className="text-xs font-bold uppercase text-rose-500">{iv.status}</Text>
                <Text style={{ color: colors.textPrimary }} className="mt-1 text-xs font-semibold">
                  {iv.trigger_reason}
                </Text>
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
        </View>
      ) : null}

      {subTab === 'completion' ? (
        <View>
          <Text style={{ color: colors.textMuted }} className="mb-3 text-xs leading-4">
            Tick the checkbox beside each topic completed with this student. Unticked topics stay
            pending. Checked topics are automatically included in the Weekly PDF Report.
          </Text>
          {relevantChapters.length === 0 ? (
            <EmptyState
              title="No chapters available"
              description="Assigned subject chapters will appear here for completion tracking."
            />
          ) : (
            relevantChapters.map((ch) => {
              const chConcepts = (academic?.concepts ?? []).filter((c) => c.chapter_id === ch.id);
              const doneCount = chConcepts.filter((c) => c.is_taught).length;
              return (
                <View
                  key={ch.id}
                  style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
                  className="mb-3 rounded-2xl border p-4"
                >
                  <View className="flex-row items-center justify-between gap-2">
                    <Text style={{ color: colors.textHeading }} className="flex-1 text-sm font-bold">
                      Ch {ch.chapter_number}: {ch.title}
                    </Text>
                    <Text style={{ color: colors.accent }} className="text-xs font-bold">
                      {doneCount}/{chConcepts.length}
                    </Text>
                  </View>
                  <View className="mt-2.5 gap-2">
                    {chConcepts.map((con) => {
                      const checked = Boolean(con.is_taught);
                      const busy = togglingConceptId === con.id;
                      return (
                        <Pressable
                          key={con.id}
                          disabled={busy}
                          onPress={() => void handleToggleConcept(con.id, ch.id, checked)}
                          style={{
                            backgroundColor: checked ? colors.emeraldSoft : colors.cardElevated,
                            borderColor: checked ? '#10b98166' : colors.border,
                          }}
                          className="flex-row items-center gap-2.5 rounded-xl border p-3 active:opacity-80"
                        >
                          {checked ? (
                            <CheckSquare color="#10b981" size={18} />
                          ) : (
                            <Square color={colors.textMuted} size={18} />
                          )}
                          <Text
                            style={{ color: checked ? colors.textHeading : colors.textSecondary }}
                            className={`flex-1 text-xs ${checked ? 'font-bold' : 'font-medium'}`}
                          >
                            {con.order_index}. {con.title}
                          </Text>
                        </Pressable>
                      );
                    })}
                  </View>
                </View>
              );
            })
          )}
        </View>
      ) : null}

      {subTab === 'feedback' ? (
        <View className="gap-3">
          {/* Weekly PDF Report for WhatsApp */}
          <View
            style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
            className="rounded-2xl border p-4"
          >
            <Text style={{ color: colors.textHeading }} className="text-sm font-bold">
              Weekly Progress Report (PDF • WhatsApp)
            </Text>
            <Text style={{ color: colors.textMuted }} className="mt-1 text-xs leading-4">
              Includes {taughtConceptTitles.length} completed topic(s) from the Completion tab plus
              your weekly feedback below.
            </Text>
            <View
              style={{
                backgroundColor: normalizedWaDigits ? colors.emeraldSoft : colors.cardElevated,
                borderColor: normalizedWaDigits ? '#10b98155' : '#f59e0b55',
              }}
              className="mt-2.5 flex-row items-center justify-between rounded-xl border px-3 py-2"
            >
              <View className="flex-1 pr-2">
                <Text style={{ color: colors.textMuted }} className="text-[10px] font-bold uppercase">
                  Parent WhatsApp Number
                </Text>
                <Text
                  style={{ color: normalizedWaDigits ? colors.textHeading : '#f59e0b' }}
                  className="mt-0.5 text-xs font-bold"
                >
                  {normalizedWaDigits
                    ? `${parentName ? `${parentName} • ` : ''}+${normalizedWaDigits}`
                    : 'Missing — ask Admin to add parent phone'}
                </Text>
              </View>
              {normalizedWaDigits && parentPhone ? (
                <Pressable
                  onPress={() => void openWhatsAppChatForPhone(parentPhone)}
                  className="rounded-lg bg-emerald-600 px-2.5 py-1.5 active:opacity-80"
                >
                  <Text className="text-[11px] font-bold text-white">Open Chat</Text>
                </Pressable>
              ) : null}
            </View>
            <TextInput
              value={weeklyFeedback}
              onChangeText={setWeeklyFeedback}
              placeholder="Write this week's feedback for student & parent..."
              placeholderTextColor="#94a3b8"
              multiline
              style={{
                backgroundColor: colors.inputBg,
                borderColor: colors.border,
                color: colors.textPrimary,
                minHeight: 84,
              }}
              className="mt-2.5 rounded-xl border px-3 py-2.5 text-sm"
            />
            <Pressable
              disabled={sharingReport}
              onPress={() => void handleShareWeeklyPdfWhatsApp()}
              className={`mt-3 flex-row items-center justify-center gap-2 rounded-xl bg-emerald-600 py-3 ${
                sharingReport ? 'opacity-65' : 'active:opacity-85'
              }`}
            >
              <Share2 color="#ffffff" size={16} />
              <Text className="text-xs font-bold text-white">
                {sharingReport ? 'Generating PDF...' : 'Generate PDF & Share via WhatsApp'}
              </Text>
            </Pressable>
            {lastSavedPdfUri ? (
              <View className="mt-2 flex-row gap-2">
                <Pressable
                  onPress={() => void attachLocalPdfToShareSheet(lastSavedPdfUri, studentName)}
                  style={{ borderColor: colors.border, backgroundColor: colors.cardElevated }}
                  className="flex-1 items-center rounded-xl border py-2 active:opacity-80"
                >
                  <Text style={{ color: colors.textHeading }} className="text-[11px] font-bold">
                    Attach Saved PDF
                  </Text>
                </Pressable>
                {normalizedWaDigits && parentPhone ? (
                  <Pressable
                    onPress={() => void openWhatsAppChatForPhone(parentPhone)}
                    style={{ borderColor: '#10b98166', backgroundColor: colors.emeraldSoft }}
                    className="flex-1 items-center rounded-xl border py-2 active:opacity-80"
                  >
                    <Text className="text-[11px] font-bold text-emerald-500">
                      Open +{normalizedWaDigits}
                    </Text>
                  </Pressable>
                ) : null}
              </View>
            ) : null}
          </View>

          <View
            style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
            className="rounded-2xl border p-4"
          >
            <Text style={{ color: colors.textHeading }} className="text-sm font-bold">
              Send Parent-Visible Feedback
            </Text>
            <TextInput
              value={feedbackText}
              onChangeText={setFeedbackText}
              placeholder="Write constructive feedback..."
              placeholderTextColor="#94a3b8"
              multiline
              style={{
                backgroundColor: colors.inputBg,
                borderColor: colors.border,
                color: colors.textPrimary,
              }}
              className="mt-2 rounded-xl border px-3 py-2 text-sm"
            />
            <Pressable
              onPress={() => void handleSendFeedback()}
              className="mt-3 items-center rounded-xl bg-brand-600 py-2.5 active:opacity-85"
            >
              <Text className="text-xs font-semibold text-white">Submit Feedback</Text>
            </Pressable>
          </View>

          <View
            style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
            className="rounded-2xl border p-4"
          >
            <Text style={{ color: colors.textHeading }} className="text-sm font-bold">
              Send Study / Revision Reminder Notification
            </Text>
            <TextInput
              value={reminderTitle}
              onChangeText={setReminderTitle}
              placeholder="Reminder title (e.g., Revise Irrational Numbers)"
              placeholderTextColor="#94a3b8"
              style={{
                backgroundColor: colors.inputBg,
                borderColor: colors.border,
                color: colors.textPrimary,
              }}
              className="mt-2 rounded-xl border px-3 py-2 text-sm"
            />
            <TextInput
              value={reminderMessage}
              onChangeText={setReminderMessage}
              placeholder="Reminder message for student & parent notifications..."
              placeholderTextColor="#94a3b8"
              multiline
              style={{
                backgroundColor: colors.inputBg,
                borderColor: colors.border,
                color: colors.textPrimary,
              }}
              className="mt-2 rounded-xl border px-3 py-2 text-sm"
            />
            <Pressable
              onPress={() => void handleSendReminder()}
              style={{ backgroundColor: isDark ? PERC_COLORS.indigo500 : PERC_COLORS.navy900 }}
              className="mt-3 items-center rounded-xl py-2.5 active:opacity-85"
            >
              <Text className="text-xs font-semibold text-white">Send Reminder Notification</Text>
            </Pressable>
          </View>
        </View>
      ) : null}
    </ScreenContainer>
  );
}
