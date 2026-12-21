import type { NativeStackScreenProps } from '@react-navigation/native-stack';
import { useCallback, useEffect, useRef, useState } from 'react';
import {
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  Text,
  TextInput,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import {
  createAIDoubtSession,
  deleteAIDoubtSession,
  escalateAIDoubtToTeacher,
  fetchStudentAcademic,
  getAIDoubtSession,
  listAIDoubtSessions,
  sendAIDoubtMessage,
  type AIDoubtMessageItem,
  type AIDoubtSessionDetail,
  type AIDoubtSessionSummary,
  type StudentAcademicBundle,
} from '../../api/client';
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews';
import type { HomeStackParamList } from '../../navigation/HomeStackNavigator';

type Props = NativeStackScreenProps<HomeStackParamList, 'AIDoubtSession'>;

const QUICK_LEARNING_MODES = [
  { label: 'Simpler explanation', text: 'Please explain this topic in simpler terms with a daily-life example.' },
  { label: 'Step-by-step', text: 'Break this down into numbered step-by-step instructions.' },
  { label: 'Hint only', text: 'Give me a hint to think through this instead of giving the final answer.' },
  { label: 'Follow-up quiz', text: 'Give me a quick 2-question Class 10 practice quiz on this topic.' },
];

export function AIDoubtSessionScreen({ route }: Props) {
  const initialSubjectId = route.params?.subjectId;
  const initialChapterId = route.params?.chapterId;
  const initialConceptId = route.params?.conceptId;

  const [bundle, setBundle] = useState<StudentAcademicBundle | null>(null);
  const [sessions, setSessions] = useState<AIDoubtSessionSummary[]>([]);
  const [activeDetail, setActiveDetail] = useState<AIDoubtSessionDetail | null>(null);
  const [selectedSubjectId, setSelectedSubjectId] = useState<string>('');
  const [selectedChapterId, setSelectedChapterId] = useState<string>('');
  const [showPicker, setShowPicker] = useState(false);

  const [inputText, setInputText] = useState('');
  const [sending, setSending] = useState(false);
  const [lastFailedMessage, setLastFailedMessage] = useState<string | null>(null);
  const [rateRemaining, setRateRemaining] = useState<number | null>(null);

  const [escalateOpen, setEscalateOpen] = useState(false);
  const [escalateText, setEscalateText] = useState('');
  const [escalating, setEscalating] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const scrollRef = useRef<ScrollView>(null);

  const loadInitial = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [acad, sessList] = await Promise.all([
        fetchStudentAcademic(),
        listAIDoubtSessions(),
      ]);
      setBundle(acad);
      setSessions(sessList);

      const resolvedInitialSubjectId =
        initialSubjectId ??
        (initialChapterId
          ? acad.chapters.find((ch) => ch.id === initialChapterId)?.subject_id
          : undefined);

      const eligible = acad.subjects.filter(
        (s) =>
          s.code.toUpperCase() === 'MATH-10' ||
          s.code.toUpperCase() === 'SCI-10' ||
          s.name.toLowerCase().includes('math') ||
          s.name.toLowerCase().includes('science'),
      );
      const isInitialEligible = Boolean(
        resolvedInitialSubjectId && eligible.some((s) => s.id === resolvedInitialSubjectId),
      );
      const defaultSubj =
        (isInitialEligible ? resolvedInitialSubjectId : undefined) ?? eligible[0]?.id ?? '';
      setSelectedSubjectId(defaultSubj);
      setSelectedChapterId(isInitialEligible ? initialChapterId ?? '' : '');

      // If opened directly from an eligible Class 10 Maths/Science concept, start a contextual session cleanly
      if (isInitialEligible && resolvedInitialSubjectId) {
        const created = await createAIDoubtSession({
          subject_id: resolvedInitialSubjectId,
          chapter_id: initialChapterId ?? null,
          concept_id: initialConceptId ?? null,
        });
        setActiveDetail(created);
        setSessions((prev) => [created.session, ...prev]);
        setShowPicker(false);
      } else if (sessList.length > 0) {
        const detail = await getAIDoubtSession(sessList[0].id);
        setActiveDetail(detail);
        setShowPicker(false);
      } else {
        setShowPicker(true);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load AI Doubt Session.');
    } finally {
      setLoading(false);
    }
  }, [initialSubjectId, initialChapterId, initialConceptId]);

  useEffect(() => {
    void loadInitial();
  }, [loadInitial]);

  const handleOpenSession = async (sessionId: string) => {
    try {
      setError(null);
      setNotice(null);
      setLastFailedMessage(null);
      const detail = await getAIDoubtSession(sessionId);
      setActiveDetail(detail);
      setShowPicker(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to open chat session.');
    }
  };

  const handleCreateSession = async () => {
    if (!selectedSubjectId) {
      setError('Select an enrolled Class 10 Mathematics or Science subject.');
      return;
    }
    try {
      setError(null);
      setNotice(null);
      setLastFailedMessage(null);
      const created = await createAIDoubtSession({
        subject_id: selectedSubjectId,
        chapter_id: selectedChapterId || null,
      });
      setActiveDetail(created);
      setSessions((prev) => [created.session, ...prev]);
      setShowPicker(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to create AI Doubt session.');
    }
  };

  const handleDeleteSession = async (sessionId: string) => {
    try {
      await deleteAIDoubtSession(sessionId);
      const remaining = sessions.filter((s) => s.id !== sessionId);
      setSessions(remaining);
      if (activeDetail?.session.id === sessionId) {
        if (remaining.length > 0) {
          await handleOpenSession(remaining[0].id);
        } else {
          setActiveDetail(null);
          setShowPicker(true);
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to delete session.');
    }
  };

  const handleSendMessage = async (overrideText?: string) => {
    if (!activeDetail) return;
    const text = (overrideText ?? inputText).trim();
    if (!text) return;

    setSending(true);
    setError(null);
    setNotice(null);
    setLastFailedMessage(null);
    if (!overrideText) setInputText('');

    try {
      const res = await sendAIDoubtMessage(activeDetail.session.id, text);
      setRateRemaining(res.rate_limit_remaining);
      setActiveDetail((prev) =>
        prev
          ? {
              ...prev,
              session: {
                ...prev.session,
                title: res.session_title,
                message_count: prev.messages.length + 2,
              },
              messages: [...prev.messages, res.student_message, res.assistant_message],
            }
          : prev,
      );
      setSessions((prev) =>
        prev.map((s) =>
          s.id === res.session_id
            ? { ...s, title: res.session_title, message_count: s.message_count + 2 }
            : s,
        ),
      );
      setTimeout(() => scrollRef.current?.scrollToEnd({ animated: true }), 120);
    } catch (err) {
      setLastFailedMessage(text);
      setError(err instanceof Error ? err.message : 'AI Tutor request failed. Please retry.');
    } finally {
      setSending(false);
    }
  };

  const openTeacherEscalation = (prefillText?: string) => {
    const lastStudentMsg = [...(activeDetail?.messages ?? [])]
      .reverse()
      .find((m) => m.role === 'student')?.message;
    setEscalateText(prefillText ?? lastFailedMessage ?? lastStudentMsg ?? '');
    setEscalateOpen(true);
  };

  const handleEscalateSubmit = async () => {
    if (!activeDetail) return;
    if (escalateText.trim().length < 3) {
      setError('Enter at least 3 characters for your teacher.');
      return;
    }
    setEscalating(true);
    setError(null);
    try {
      const created = await escalateAIDoubtToTeacher(activeDetail.session.id, {
        concept_id: activeDetail.session.concept_id,
        doubt_text: escalateText.trim(),
      });
      setEscalateOpen(false);
      setEscalateText('');
      setNotice(
        `Sent to your teacher under Topic Doubt Clearance (${created.concept_title}). Check your Home or Learn → Doubts tab for their reply.`,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to send doubt to teacher.');
    } finally {
      setEscalating(false);
    }
  };

  if (loading) return <LoadingState message="Opening PERC AI Doubt Session..." />;

  if (error && !bundle) {
    return (
      <SafeAreaView className="flex-1 bg-slate-50 p-4">
        <ErrorState message={error} onRetry={() => void loadInitial()} />
      </SafeAreaView>
    );
  }

  const eligibleSubjects =
    bundle?.subjects.filter(
      (s) =>
        s.code.toUpperCase() === 'MATH-10' ||
        s.code.toUpperCase() === 'SCI-10' ||
        s.name.toLowerCase().includes('math') ||
        s.name.toLowerCase().includes('science'),
    ) ?? [];
  const chaptersForSubj =
    bundle?.chapters.filter((ch) => ch.subject_id === selectedSubjectId) ?? [];

  if (eligibleSubjects.length === 0) {
    return (
      <SafeAreaView className="flex-1 bg-slate-50 p-4">
        <EmptyState
          title="AI Doubt Session unavailable"
          description="Enroll in CBSE Class 10 Mathematics or Science to start an AI Doubt Session."
        />
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView edges={['bottom']} className="flex-1 bg-slate-50">
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        className="flex-1"
      >
        {/* Session History Bar */}
        <View className="border-b border-slate-200 bg-white px-3 py-2.5">
          <View className="flex-row items-center justify-between gap-2">
            <ScrollView horizontal showsHorizontalScrollIndicator={false} className="flex-1">
              <Pressable
                onPress={() => setShowPicker((prev) => !prev)}
                className="mr-2 rounded-full bg-brand-600 px-3 py-1.5"
              >
                <Text className="text-xs font-semibold text-white">+ New Chat</Text>
              </Pressable>
              {sessions.map((s) => {
                const isSelected = activeDetail?.session.id === s.id && !showPicker;
                return (
                  <Pressable
                    key={s.id}
                    onPress={() => void handleOpenSession(s.id)}
                    className={`mr-2 max-w-[170px] rounded-full border px-3 py-1.5 ${
                      isSelected ? 'border-brand-600 bg-brand-50' : 'border-slate-200 bg-slate-50'
                    }`}
                  >
                    <Text
                      numberOfLines={1}
                      className={`text-xs font-medium ${
                        isSelected ? 'text-brand-700' : 'text-slate-700'
                      }`}
                    >
                      {s.title}
                    </Text>
                  </Pressable>
                );
              })}
            </ScrollView>
            {activeDetail && !showPicker ? (
              <Pressable
                onPress={() => void handleDeleteSession(activeDetail.session.id)}
                className="rounded-lg border border-rose-200 px-2.5 py-1.5"
              >
                <Text className="text-[11px] font-semibold text-rose-700">Delete</Text>
              </Pressable>
            ) : null}
          </View>
          {activeDetail && !showPicker ? (
            <Text className="mt-1.5 text-[11px] text-slate-500" numberOfLines={1}>
              Context: Class 10 • {activeDetail.session.subject_name}
              {activeDetail.session.chapter_title ? ` • ${activeDetail.session.chapter_title}` : ''}
              {activeDetail.session.concept_title ? ` • ${activeDetail.session.concept_title}` : ''}
              {rateRemaining !== null ? ` • ${rateRemaining} left/hr` : ''}
            </Text>
          ) : null}
        </View>

        {error ? (
          <View className="mx-3 mt-2 rounded-xl border border-rose-200 bg-rose-50 p-3">
            <Text className="text-xs text-rose-800">{error}</Text>
            <View className="mt-2 flex-row gap-2">
              {lastFailedMessage ? (
                <Pressable
                  onPress={() => void handleSendMessage(lastFailedMessage)}
                  className="rounded-lg bg-rose-700 px-3 py-1.5"
                >
                  <Text className="text-xs font-semibold text-white">Retry Question</Text>
                </Pressable>
              ) : (
                <Pressable
                  onPress={() => void loadInitial()}
                  className="rounded-lg bg-rose-700 px-3 py-1.5"
                >
                  <Text className="text-xs font-semibold text-white">Retry</Text>
                </Pressable>
              )}
              {activeDetail ? (
                <Pressable
                  onPress={() => openTeacherEscalation()}
                  className="rounded-lg border border-brand-600 bg-white px-3 py-1.5"
                >
                  <Text className="text-xs font-semibold text-brand-700">Ask Teacher Instead</Text>
                </Pressable>
              ) : null}
            </View>
          </View>
        ) : null}

        {notice ? (
          <View className="mx-3 mt-2 rounded-xl border border-emerald-200 bg-emerald-50 p-3">
            <Text className="text-xs text-emerald-900">{notice}</Text>
          </View>
        ) : null}

        {showPicker || !activeDetail ? (
          <ScrollView className="flex-1 p-4">
            <View className="rounded-2xl border border-slate-200 bg-white p-4">
              <Text className="text-base font-bold text-slate-900">Start New AI Doubt Session</Text>
              <Text className="mt-1 text-xs text-slate-500">
                Choose your CBSE Class 10 subject and optional chapter to ground the AI tutor.
              </Text>

              <Text className="mb-1.5 mt-4 text-xs font-semibold text-slate-700">Subject</Text>
              <View className="flex-row flex-wrap gap-2">
                {eligibleSubjects.map((s) => (
                  <Pressable
                    key={s.id}
                    onPress={() => {
                      setSelectedSubjectId(s.id);
                      setSelectedChapterId('');
                    }}
                    className={`rounded-xl border px-3 py-2 ${
                      selectedSubjectId === s.id
                        ? 'border-brand-600 bg-brand-50'
                        : 'border-slate-200 bg-white'
                    }`}
                  >
                    <Text
                      className={`text-xs font-semibold ${
                        selectedSubjectId === s.id ? 'text-brand-700' : 'text-slate-700'
                      }`}
                    >
                      {s.name}
                    </Text>
                  </Pressable>
                ))}
              </View>

              <Text className="mb-1.5 mt-4 text-xs font-semibold text-slate-700">
                Chapter (Optional)
              </Text>
              <View className="space-y-2">
                <Pressable
                  onPress={() => setSelectedChapterId('')}
                  className={`rounded-xl border px-3 py-2 ${
                    selectedChapterId === ''
                      ? 'border-brand-600 bg-brand-50'
                      : 'border-slate-200 bg-white'
                  }`}
                >
                  <Text className="text-xs font-medium text-slate-700">General Subject Doubt</Text>
                </Pressable>
                {chaptersForSubj.map((ch) => (
                  <Pressable
                    key={ch.id}
                    onPress={() => setSelectedChapterId(ch.id)}
                    className={`rounded-xl border px-3 py-2 ${
                      selectedChapterId === ch.id
                        ? 'border-brand-600 bg-brand-50'
                        : 'border-slate-200 bg-white'
                    }`}
                  >
                    <Text className="text-xs font-medium text-slate-800">
                      Ch {ch.chapter_number}: {ch.title}
                    </Text>
                  </Pressable>
                ))}
              </View>

              <Pressable
                onPress={() => void handleCreateSession()}
                className="mt-5 items-center rounded-xl bg-brand-600 py-3"
              >
                <Text className="text-sm font-semibold text-white">Start AI Chat</Text>
              </Pressable>
            </View>
          </ScrollView>
        ) : (
          <>
            <ScrollView
              ref={scrollRef}
              className="flex-1 px-3 pt-3"
              contentContainerStyle={{ paddingBottom: 16 }}
            >
              {activeDetail.messages.length === 0 ? (
                <View className="mb-3 rounded-2xl border border-brand-100 bg-white p-4">
                  <Text className="text-sm font-bold text-slate-900">
                    Hi! I'm your CBSE Class 10 AI Doubt Assistant
                  </Text>
                  <Text className="mt-1 text-xs leading-5 text-slate-600">
                    Ask anything about {activeDetail.session.concept_title ?? activeDetail.session.chapter_title ?? activeDetail.session.subject_name}. You can ask for simple explanations, step-by-step solutions, hints, or a quick quiz.
                  </Text>
                  <Text className="mt-2 text-[11px] font-semibold uppercase text-slate-500">
                    Suggested Questions
                  </Text>
                  <View className="mt-2 gap-2">
                    {activeDetail.suggested_prompts.map((prompt, idx) => (
                      <Pressable
                        key={idx}
                        onPress={() => void handleSendMessage(prompt)}
                        className="rounded-xl border border-brand-200 bg-brand-50 px-3 py-2 active:opacity-80"
                      >
                        <Text className="text-xs font-medium text-brand-800">{prompt}</Text>
                      </Pressable>
                    ))}
                  </View>
                </View>
              ) : (
                activeDetail.messages.map((msg: AIDoubtMessageItem) => {
                  const isStudent = msg.role === 'student';
                  return (
                    <View
                      key={msg.id}
                      className={`mb-3 max-w-[88%] rounded-2xl p-3.5 ${
                        isStudent
                          ? 'self-end bg-brand-600'
                          : 'self-start border border-slate-200 bg-white'
                      }`}
                    >
                      <Text
                        className={`text-[10px] font-bold uppercase ${
                          isStudent ? 'text-brand-100' : 'text-brand-700'
                        }`}
                      >
                        {isStudent ? 'You' : 'PERC AI Tutor • CBSE Class 10'}
                      </Text>
                      <Text
                        className={`mt-1 text-sm leading-5 ${
                          isStudent ? 'text-white' : 'text-slate-800'
                        }`}
                      >
                        {msg.message}
                      </Text>
                      {!isStudent ? (
                        <Text className="mt-2 text-[10px] text-slate-400">
                          AI guidance — verify critical exam steps with your teacher.
                        </Text>
                      ) : null}
                    </View>
                  );
                })
              )}

              {sending ? (
                <View className="mb-3 flex-row items-center gap-2 self-start rounded-2xl border border-slate-200 bg-white px-4 py-3">
                  <ActivityIndicator size="small" color="#2952e3" />
                  <Text className="text-xs font-medium text-slate-600">
                    PERC AI Tutor is thinking...
                  </Text>
                </View>
              ) : null}

              {escalateOpen ? (
                <View className="mt-2 rounded-2xl border border-amber-200 bg-amber-50 p-4">
                  <Text className="text-xs font-bold uppercase text-amber-900">
                    Still confused? Ask your teacher
                  </Text>
                  <Text className="mt-1 text-xs text-amber-800">
                    This sends your question directly to your assigned teacher via Topic Doubt Clearance.
                  </Text>
                  <TextInput
                    value={escalateText}
                    onChangeText={setEscalateText}
                    placeholder="Write or refine your doubt for the teacher..."
                    multiline
                    className="mt-2 rounded-xl border border-amber-300 bg-white px-3 py-2 text-sm text-slate-900"
                  />
                  <View className="mt-3 flex-row gap-2">
                    <Pressable
                      disabled={escalating}
                      onPress={() => void handleEscalateSubmit()}
                      className="flex-1 items-center rounded-xl bg-brand-600 py-2.5"
                    >
                      <Text className="text-xs font-semibold text-white">
                        {escalating ? 'Sending...' : 'Send to Teacher'}
                      </Text>
                    </Pressable>
                    <Pressable
                      onPress={() => setEscalateOpen(false)}
                      className="items-center rounded-xl border border-slate-300 bg-white px-4 py-2.5"
                    >
                      <Text className="text-xs font-semibold text-slate-700">Cancel</Text>
                    </Pressable>
                  </View>
                </View>
              ) : null}
            </ScrollView>

            {/* Quick Mode Pills + Teacher Escalation Trigger */}
            <View className="border-t border-slate-200 bg-white px-3 pt-2">
              <ScrollView horizontal showsHorizontalScrollIndicator={false} className="mb-2">
                <Pressable
                  onPress={() => openTeacherEscalation()}
                  className="mr-2 rounded-full border border-amber-300 bg-amber-50 px-3 py-1"
                >
                  <Text className="text-[11px] font-semibold text-amber-900">
                    Still confused? Ask your teacher
                  </Text>
                </Pressable>
                {QUICK_LEARNING_MODES.map((mode) => (
                  <Pressable
                    key={mode.label}
                    disabled={sending}
                    onPress={() => void handleSendMessage(mode.text)}
                    className="mr-2 rounded-full border border-slate-200 bg-slate-50 px-3 py-1"
                  >
                    <Text className="text-[11px] font-medium text-slate-700">{mode.label}</Text>
                  </Pressable>
                ))}
              </ScrollView>

              <View className="mb-2 flex-row items-end gap-2">
                <TextInput
                  value={inputText}
                  onChangeText={setInputText}
                  placeholder="Ask a CBSE Class 10 Maths or Science doubt..."
                  multiline
                  maxLength={1500}
                  className="max-h-24 flex-1 rounded-xl border border-slate-300 bg-slate-50 px-3 py-2.5 text-sm text-slate-900"
                />
                <Pressable
                  disabled={sending || !inputText.trim()}
                  onPress={() => void handleSendMessage()}
                  className={`rounded-xl px-4 py-3 ${
                    sending || !inputText.trim() ? 'bg-brand-500/50' : 'bg-brand-600 active:opacity-80'
                  }`}
                >
                  <Text className="text-xs font-bold text-white">Send</Text>
                </Pressable>
              </View>
            </View>
          </>
        )}
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}
