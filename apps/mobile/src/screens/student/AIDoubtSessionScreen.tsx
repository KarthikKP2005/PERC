import type { NativeStackScreenProps } from '@react-navigation/native-stack';
import { ArrowRight, MessageCircleQuestion, Plus, Send, Sparkles, Trash2 } from 'lucide-react-native';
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
import Animated, { FadeInDown } from 'react-native-reanimated';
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
import { TypingWave } from '../../components/ui/TypingWave';
import { useTheme } from '../../context/ThemeContext';
import type { HomeStackParamList } from '../../navigation/HomeStackNavigator';
import { CARD_SHADOW, PERC_COLORS } from '../../theme/tokens';
import { haptics } from '../../utils/haptics';

type Props = NativeStackScreenProps<HomeStackParamList, 'AIDoubtSession'>;

const QUICK_LEARNING_MODES = [
  {
    label: 'Simpler explanation',
    text: 'Please explain this topic in simpler terms with a daily-life example.',
  },
  { label: 'Step-by-step', text: 'Break this down into numbered step-by-step instructions.' },
  {
    label: 'Hint only',
    text: 'Give me a hint to think through this instead of giving the final answer.',
  },
  {
    label: 'Follow-up quiz',
    text: 'Give me a quick 2-question Class 10 practice quiz on this topic.',
  },
];

export function AIDoubtSessionScreen({ route }: Props) {
  const { colors, isDark } = useTheme();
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
  const [creating, setCreating] = useState(false);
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

  const handleCreateSession = async (overrideChapterId?: string | null) => {
    if (!selectedSubjectId) {
      haptics.warning();
      setError('Select an enrolled Class 10 Mathematics or Science subject.');
      return;
    }
    const chapterToUse =
      overrideChapterId !== undefined ? overrideChapterId : selectedChapterId;
    try {
      setCreating(true);
      haptics.tapLight();
      setError(null);
      setNotice(null);
      setLastFailedMessage(null);
      const created = await createAIDoubtSession({
        subject_id: selectedSubjectId,
        chapter_id: chapterToUse || null,
      });
      setActiveDetail(created);
      setSessions((prev) => [created.session, ...prev]);
      setShowPicker(false);
      haptics.success();
    } catch (err) {
      haptics.warning();
      setError(err instanceof Error ? err.message : 'Unable to create AI Doubt session.');
    } finally {
      setCreating(false);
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
      <SafeAreaView className="flex-1 bg-surface p-4">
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
      <SafeAreaView className="flex-1 bg-surface p-4">
        <EmptyState
          title="AI Doubt Session unavailable"
          description="Enroll in CBSE Class 10 Mathematics or Science to start an AI Doubt Session."
        />
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView edges={['bottom']} style={{ flex: 1, backgroundColor: colors.surface }}>
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        className="flex-1"
      >
        {/* Session History Bar */}
        <View
          style={{ backgroundColor: colors.headerBg, borderBottomColor: colors.border }}
          className="border-b px-3 py-2.5"
        >
          <View className="flex-row items-center justify-between gap-2">
            <ScrollView horizontal showsHorizontalScrollIndicator={false} className="flex-1">
              <Pressable
                onPress={() => setShowPicker((prev) => !prev)}
                className="mr-2 flex-row items-center gap-1 rounded-full bg-navy-900 px-3 py-1.5 active:opacity-85"
              >
                <Plus color="#ffffff" size={13} />
                <Text className="text-xs font-bold text-white">New Chat</Text>
              </Pressable>
              {sessions.map((s) => {
                const isSelected = activeDetail?.session.id === s.id && !showPicker;
                return (
                  <Pressable
                    key={s.id}
                    onPress={() => void handleOpenSession(s.id)}
                    className={`mr-2 max-w-[175px] rounded-full border px-3 py-1.5 ${
                      isSelected
                        ? 'border-brand-500 bg-brand-50'
                        : 'border-slate-200 bg-slate-50'
                    }`}
                  >
                    <Text
                      numberOfLines={1}
                      className={`text-xs font-semibold ${
                        isSelected ? 'text-brand-700' : 'text-slate-600'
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
                accessibilityLabel="Delete session"
                className="flex-row items-center gap-1 rounded-xl border border-rose-200 bg-rose-50 px-2.5 py-1.5 active:opacity-80"
              >
                <Trash2 color={PERC_COLORS.rose600} size={13} />
                <Text className="text-[11px] font-bold text-rose-700">Delete</Text>
              </Pressable>
            ) : null}
          </View>
          {activeDetail && !showPicker ? (
            <Text className="mt-1.5 text-[11px] font-medium text-slate-500" numberOfLines={1}>
              Class 10 • {activeDetail.session.subject_name}
              {activeDetail.session.chapter_title ? ` • ${activeDetail.session.chapter_title}` : ''}
              {activeDetail.session.concept_title ? ` • ${activeDetail.session.concept_title}` : ''}
              {rateRemaining !== null ? ` • ${rateRemaining} left/hr` : ''}
            </Text>
          ) : null}
        </View>

        {error ? (
          <View className="mx-3 mt-2 rounded-2xl border border-rose-200 bg-rose-50 p-3">
            <Text className="text-xs font-medium text-rose-800">{error}</Text>
            <View className="mt-2 flex-row gap-2">
              {lastFailedMessage ? (
                <Pressable
                  onPress={() => void handleSendMessage(lastFailedMessage)}
                  className="rounded-xl bg-rose-700 px-3 py-1.5"
                >
                  <Text className="text-xs font-bold text-white">Retry Question</Text>
                </Pressable>
              ) : (
                <Pressable
                  onPress={() => void loadInitial()}
                  className="rounded-xl bg-rose-700 px-3 py-1.5"
                >
                  <Text className="text-xs font-bold text-white">Retry</Text>
                </Pressable>
              )}
              {activeDetail ? (
                <Pressable
                  onPress={() => openTeacherEscalation()}
                  className="rounded-xl border border-brand-600 bg-white px-3 py-1.5"
                >
                  <Text className="text-xs font-bold text-brand-700">Ask Teacher Instead</Text>
                </Pressable>
              ) : null}
            </View>
          </View>
        ) : null}

        {notice ? (
          <View className="mx-3 mt-2 rounded-2xl border border-emerald-200 bg-emerald-50 p-3">
            <Text className="text-xs font-medium text-emerald-900">{notice}</Text>
          </View>
        ) : null}

        {showPicker || !activeDetail ? (
          <View className="flex-1">
            <ScrollView className="flex-1 px-4 pt-3" contentContainerStyle={{ paddingBottom: 24 }}>
              <View
                style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
                className="rounded-3xl border p-5"
              >
                <View style={{ backgroundColor: colors.violetSoft }} className="mb-3 h-11 w-11 items-center justify-center rounded-2xl">
                  <Sparkles color={colors.violet} size={22} />
                </View>
                <Text style={{ color: colors.textHeading }} className="text-lg font-extrabold">
                  Start New AI Doubt Session
                </Text>
                <Text style={{ color: colors.textMuted }} className="mt-1 text-xs leading-5">
                  Pick a subject & chapter, then tap the arrow to start chatting right away.
                </Text>

                <Text style={{ color: colors.textMuted }} className="mb-2 mt-4 text-xs font-bold uppercase tracking-wider">
                  Subject
                </Text>
                <View className="flex-row flex-wrap gap-2">
                  {eligibleSubjects.map((s) => (
                    <Pressable
                      key={s.id}
                      onPress={() => {
                        haptics.selection();
                        setSelectedSubjectId(s.id);
                        setSelectedChapterId('');
                      }}
                      style={
                        selectedSubjectId === s.id
                          ? { backgroundColor: colors.accentSoft, borderColor: colors.accent }
                          : { backgroundColor: colors.cardElevated, borderColor: colors.border }
                      }
                      className="rounded-xl border px-3.5 py-2.5"
                    >
                      <Text
                        style={{ color: selectedSubjectId === s.id ? colors.accent : colors.textSecondary }}
                        className="text-xs font-bold"
                      >
                        {s.name}
                      </Text>
                    </Pressable>
                  ))}
                </View>

                <Text style={{ color: colors.textMuted }} className="mb-2 mt-4 text-xs font-bold uppercase tracking-wider">
                  Chapter (Optional)
                </Text>
                <View className="gap-2">
                  <Pressable
                    onPress={() => {
                      haptics.selection();
                      setSelectedChapterId('');
                    }}
                    style={
                      selectedChapterId === ''
                        ? { backgroundColor: colors.accentSoft, borderColor: colors.accent }
                        : { backgroundColor: colors.cardElevated, borderColor: colors.border }
                    }
                    className="flex-row items-center justify-between gap-2 rounded-xl border px-3.5 py-2.5"
                  >
                    <Text
                      style={{ color: selectedChapterId === '' ? colors.accent : colors.textSecondary }}
                      className="flex-1 text-xs font-semibold"
                    >
                      General Subject Doubt
                    </Text>
                    {selectedChapterId === '' ? (
                      <Pressable
                        disabled={creating}
                        onPress={(e) => {
                          e.stopPropagation();
                          void handleCreateSession('');
                        }}
                        accessibilityRole="button"
                        accessibilityLabel="Start general subject AI chat"
                        hitSlop={8}
                        className="h-8 w-8 items-center justify-center rounded-full bg-brand-600 active:opacity-80"
                      >
                        <ArrowRight color="#ffffff" size={16} strokeWidth={2.5} />
                      </Pressable>
                    ) : null}
                  </Pressable>
                  {chaptersForSubj.map((ch) => {
                    const isSelected = selectedChapterId === ch.id;
                    return (
                      <Pressable
                        key={ch.id}
                        onPress={() => {
                          haptics.selection();
                          setSelectedChapterId(ch.id);
                        }}
                        style={
                          isSelected
                            ? { backgroundColor: colors.accentSoft, borderColor: colors.accent }
                            : { backgroundColor: colors.cardElevated, borderColor: colors.border }
                        }
                        className="flex-row items-center justify-between gap-2 rounded-xl border px-3.5 py-2.5"
                      >
                        <Text
                          style={{ color: isSelected ? colors.accent : colors.textPrimary }}
                          className="flex-1 text-xs font-semibold"
                        >
                          Ch {ch.chapter_number}: {ch.title}
                        </Text>
                        {isSelected ? (
                          <Pressable
                            disabled={creating}
                            onPress={(e) => {
                              e.stopPropagation();
                              void handleCreateSession(ch.id);
                            }}
                            accessibilityRole="button"
                            accessibilityLabel={`Start AI chat for ${ch.title}`}
                            hitSlop={8}
                            className="h-8 w-8 items-center justify-center rounded-full bg-brand-600 active:opacity-80"
                          >
                            <ArrowRight color="#ffffff" size={16} strokeWidth={2.5} />
                          </Pressable>
                        ) : null}
                      </Pressable>
                    );
                  })}
                </View>
              </View>
            </ScrollView>

            {/* Sticky bottom proceed bar so user never has to scroll past 14 chapters */}
            <View
              style={{ backgroundColor: colors.headerBg, borderTopColor: colors.border }}
              className="border-t px-4 pb-5 pt-3"
            >
              <Pressable
                disabled={creating || !selectedSubjectId}
                onPress={() => void handleCreateSession()}
                style={{ backgroundColor: isDark ? PERC_COLORS.indigo500 : PERC_COLORS.indigo600, opacity: creating || !selectedSubjectId ? 0.6 : 1 }}
                className="flex-row items-center justify-center gap-2 rounded-2xl py-3.5 active:opacity-85"
              >
                <Sparkles color="#ffffff" size={16} />
                <Text className="text-sm font-bold text-white">
                  {creating ? 'Starting Chat...' : 'Start AI Chat'}
                </Text>
                {!creating ? <ArrowRight color="#ffffff" size={17} strokeWidth={2.5} /> : null}
              </Pressable>
            </View>
          </View>
        ) : (
          <>
            <ScrollView
              ref={scrollRef}
              className="flex-1 px-3 pt-3"
              contentContainerStyle={{ paddingBottom: 18 }}
              keyboardShouldPersistTaps="handled"
            >
              {activeDetail.messages.length === 0 ? (
                <View
                  style={CARD_SHADOW}
                  className="mb-3 rounded-3xl border border-violet-200/80 bg-white p-5"
                >
                  <View className="mb-2.5 flex-row items-center gap-2">
                    <View className="h-9 w-9 items-center justify-center rounded-xl bg-violet-100">
                      <Sparkles color={PERC_COLORS.violet600} size={18} />
                    </View>
                    <Text className="flex-1 text-sm font-extrabold text-navy-900">
                      Hi! I'm your CBSE Class 10 AI Tutor
                    </Text>
                  </View>
                  <Text className="text-xs leading-5 text-slate-600">
                    Ask anything about{' '}
                    {activeDetail.session.concept_title ??
                      activeDetail.session.chapter_title ??
                      activeDetail.session.subject_name}
                    . Request simple explanations, step-by-step solutions, hints, or a quick quiz.
                  </Text>
                  <Text className="mt-3 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                    Suggested Questions
                  </Text>
                  <View className="mt-2 gap-2">
                    {activeDetail.suggested_prompts.map((prompt, idx) => (
                      <Pressable
                        key={idx}
                        onPress={() => void handleSendMessage(prompt)}
                        className="rounded-xl border border-brand-200 bg-brand-50 px-3.5 py-2.5 active:opacity-80"
                      >
                        <Text className="text-xs font-semibold text-brand-800">{prompt}</Text>
                      </Pressable>
                    ))}
                  </View>
                </View>
              ) : (
                activeDetail.messages.map((msg: AIDoubtMessageItem) => {
                  const isStudent = msg.role === 'student';
                  return (
                    <Animated.View
                      key={msg.id}
                      entering={FadeInDown.duration(260).springify().damping(18)}
                      style={!isStudent ? CARD_SHADOW : undefined}
                      className={`mb-3 max-w-[88%] rounded-2xl p-3.5 ${
                        isStudent
                          ? 'self-end rounded-br-sm bg-brand-600'
                          : 'self-start rounded-bl-sm border border-slate-200/80 bg-white'
                      }`}
                    >
                      <View className="flex-row items-center gap-1">
                        {!isStudent ? <Sparkles color={PERC_COLORS.violet600} size={11} /> : null}
                        <Text
                          className={`text-[10px] font-bold uppercase tracking-wide ${
                            isStudent ? 'text-brand-100' : 'text-violet-700'
                          }`}
                        >
                          {isStudent ? 'You' : 'PERC AI Tutor • CBSE Class 10'}
                        </Text>
                      </View>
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
                    </Animated.View>
                  );
                })
              )}

              {sending ? (
                <Animated.View
                  entering={FadeInDown.duration(200)}
                  style={CARD_SHADOW}
                  className="mb-3 flex-row items-center gap-3 self-start rounded-2xl border border-slate-200/80 bg-white px-4 py-3"
                >
                  <TypingWave color={PERC_COLORS.violet600} />
                  <Text className="text-xs font-semibold text-slate-500">
                    Thinking...
                  </Text>
                </Animated.View>
              ) : null}

              {escalateOpen ? (
                <View className="mt-2 rounded-2xl border border-amber-200 bg-amber-50 p-4">
                  <Text className="text-xs font-bold uppercase tracking-wider text-amber-900">
                    Still confused? Ask your teacher
                  </Text>
                  <Text className="mt-1 text-xs leading-4 text-amber-800">
                    This sends your question directly to your assigned teacher via Topic Doubt
                    Clearance.
                  </Text>
                  <TextInput
                    value={escalateText}
                    onChangeText={setEscalateText}
                    placeholder="Write or refine your doubt for the teacher..."
                    placeholderTextColor="#94a3b8"
                    multiline
                    className="mt-2 rounded-xl border border-amber-300 bg-white px-3.5 py-2.5 text-sm text-slate-900"
                  />
                  <View className="mt-3 flex-row gap-2">
                    <Pressable
                      disabled={escalating}
                      onPress={() => void handleEscalateSubmit()}
                      className="flex-1 items-center rounded-xl bg-brand-600 py-2.5 active:opacity-85"
                    >
                      <Text className="text-xs font-bold text-white">
                        {escalating ? 'Sending...' : 'Send to Teacher'}
                      </Text>
                    </Pressable>
                    <Pressable
                      onPress={() => setEscalateOpen(false)}
                      className="items-center rounded-xl border border-slate-300 bg-white px-4 py-2.5"
                    >
                      <Text className="text-xs font-bold text-slate-700">Cancel</Text>
                    </Pressable>
                  </View>
                </View>
              ) : null}
            </ScrollView>

            {/* Quick Mode Pills + Teacher Escalation Trigger */}
            <View className="border-t border-slate-200/80 bg-white px-3 pb-2 pt-2.5">
              <ScrollView horizontal showsHorizontalScrollIndicator={false} className="mb-2.5">
                <Pressable
                  onPress={() => openTeacherEscalation()}
                  className="mr-2 flex-row items-center gap-1 rounded-full border border-amber-300 bg-amber-50 px-3 py-1.5"
                >
                  <MessageCircleQuestion color={PERC_COLORS.amber600} size={13} />
                  <Text className="text-[11px] font-bold text-amber-900">
                    Still confused? Ask your teacher
                  </Text>
                </Pressable>
                {QUICK_LEARNING_MODES.map((mode) => (
                  <Pressable
                    key={mode.label}
                    disabled={sending}
                    onPress={() => void handleSendMessage(mode.text)}
                    className="mr-2 rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 active:opacity-80"
                  >
                    <Text className="text-[11px] font-semibold text-slate-700">{mode.label}</Text>
                  </Pressable>
                ))}
              </ScrollView>

              <View className="flex-row items-end gap-2">
                <TextInput
                  value={inputText}
                  onChangeText={setInputText}
                  placeholder="Ask a CBSE Class 10 Maths or Science doubt..."
                  placeholderTextColor="#94a3b8"
                  multiline
                  maxLength={1500}
                  className="max-h-24 flex-1 rounded-2xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm text-slate-900"
                />
                <Pressable
                  disabled={sending || !inputText.trim()}
                  onPress={() => void handleSendMessage()}
                  accessibilityLabel="Send message"
                  className={`h-11 w-11 items-center justify-center rounded-2xl ${
                    sending || !inputText.trim()
                      ? 'bg-brand-500/40'
                      : 'bg-brand-600 active:opacity-85'
                  }`}
                >
                  <Send color="#ffffff" size={17} />
                </Pressable>
              </View>
            </View>
          </>
        )}
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}
