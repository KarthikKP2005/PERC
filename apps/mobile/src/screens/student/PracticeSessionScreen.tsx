import type { NativeStackScreenProps } from '@react-navigation/native-stack';
import { CheckCircle2, XCircle } from 'lucide-react-native';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';
import Animated, { FadeInDown, SlideInRight, SlideOutLeft } from 'react-native-reanimated';
import {
  fetchPracticeQuestions,
  submitPracticeAnswer,
  type PracticeFeedback,
  type QuestionPublic,
} from '../../api/client';
import { EmptyState, ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';
import { CelebrationBurst } from '../../components/ui/CelebrationBurst';
import { PressableScale } from '../../components/ui/Motion';
import { StatusPill } from '../../components/ui/StatusPill';
import { useAuth } from '../../context/AuthContext';
import { useTheme } from '../../context/ThemeContext';
import type { PracticeStackParamList } from '../../navigation/PracticeStackNavigator';
import { CARD_SHADOW, PERC_COLORS } from '../../theme/tokens';
import { haptics } from '../../utils/haptics';
import { recordStudyActivityToday } from '../../utils/studyPrefs';

type Props = NativeStackScreenProps<PracticeStackParamList, 'PracticeSession'>;

export function PracticeSessionScreen({ route, navigation }: Props) {
  const { conceptId, conceptTitle, difficulty } = route.params;
  const { user } = useAuth();
  const { colors } = useTheme();
  const [questions, setQuestions] = useState<QuestionPublic[]>([]);
  const [index, setIndex] = useState(0);
  const [selectedOptId, setSelectedOptId] = useState<string | null>(null);
  const [numericAnswer, setNumericAnswer] = useState('');
  const [feedback, setFeedback] = useState<PracticeFeedback | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const startedAtRef = useRef<number>(Date.now());

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await fetchPracticeQuestions(conceptId, difficulty);
      setQuestions(list);
      setIndex(0);
      startedAtRef.current = Date.now();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load practice questions.');
    } finally {
      setLoading(false);
    }
  }, [conceptId, difficulty]);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <LoadingState message="Loading practice questions..." />;
  if (error && questions.length === 0) {
    return (
      <ScreenContainer bottomPadding={40}>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }
  if (questions.length === 0) {
    return (
      <ScreenContainer bottomPadding={40}>
        <EmptyState
          title="No practice questions match this filter"
          description="Try switching difficulty to All or check back after your teacher adds questions."
        />
      </ScreenContainer>
    );
  }

  const current = questions[index];
  const progressPct = Math.round(((index + 1) / questions.length) * 100);

  const handleSubmit = async () => {
    if (current.question_type === 'mcq' && !selectedOptId) {
      setError('Select an option before submitting.');
      return;
    }
    if (current.question_type === 'numerical' && !numericAnswer.trim()) {
      setError('Enter a numerical answer before submitting.');
      return;
    }

    setError(null);
    setSubmitting(true);
    const elapsedSec = Math.max(1, Math.round((Date.now() - startedAtRef.current) / 1000));
    try {
      const res = await submitPracticeAnswer({
        question_id: current.id,
        selected_option_id: selectedOptId,
        answer_text: current.question_type === 'numerical' ? numericAnswer.trim() : undefined,
        time_taken_seconds: elapsedSec,
      });
      setFeedback(res);
      void recordStudyActivityToday(user?.id);
      if (res.is_correct) haptics.success();
      else haptics.warning();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to evaluate answer.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleNext = () => {
    if (index + 1 >= questions.length) {
      navigation.goBack();
      return;
    }
    setIndex((prev) => prev + 1);
    setSelectedOptId(null);
    setNumericAnswer('');
    setFeedback(null);
    setError(null);
    startedAtRef.current = Date.now();
  };

  const diffTone =
    current.difficulty === 'easy'
      ? 'emerald'
      : current.difficulty === 'hard'
      ? 'rose'
      : 'amber';

  return (
    <ScreenContainer bottomPadding={40}>
      <View
        style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
        className="mb-4 rounded-2xl border p-3.5"
      >
        <View className="flex-row items-center justify-between gap-2">
          <Text
            style={{ color: colors.accent }}
            className="flex-1 text-xs font-bold uppercase tracking-wider"
            numberOfLines={1}
          >
            {conceptTitle}
          </Text>
          <StatusPill label={current.difficulty} tone={diffTone} />
        </View>
        <View className="mt-2.5 flex-row items-center justify-between">
          <Text style={{ color: colors.textSecondary }} className="text-xs font-semibold">
            Question {index + 1} of {questions.length}
          </Text>
          <Text style={{ color: colors.textHeading }} className="text-xs font-bold">{progressPct}%</Text>
        </View>
        <View style={{ backgroundColor: colors.borderSubtle }} className="mt-1.5 h-2 w-full overflow-hidden rounded-full">
          <View
            className="h-full rounded-full bg-brand-600"
            style={{ width: `${progressPct}%` }}
          />
        </View>
      </View>

      {error ? (
        <View className="mb-3">
          <ErrorState message={error} />
        </View>
      ) : null}

      <Animated.View
        key={current.id}
        entering={SlideInRight.duration(260).springify().damping(20)}
        exiting={SlideOutLeft.duration(170)}
      >
      <View
        style={[CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]}
        className="mb-4 rounded-2xl border p-5"
      >
        <Text style={{ color: colors.textHeading }} className="text-base font-bold leading-6">{current.prompt}</Text>
      </View>

      {current.question_type === 'mcq' ? (
        <View className="mb-4">
          {current.options.map((opt) => {
            const selected = selectedOptId === opt.id;
            return (
              <PressableScale
                key={opt.id}
                disabled={Boolean(feedback)}
                haptic={false}
                scaleTo={0.98}
                onPress={() => {
                  haptics.selection();
                  setSelectedOptId(opt.id);
                }}
                style={
                  selected
                    ? { backgroundColor: colors.accentSoft, borderColor: colors.accent }
                    : [CARD_SHADOW, { backgroundColor: colors.card, borderColor: colors.border }]
                }
                className="mb-2.5 flex-row items-center gap-3 rounded-2xl border p-4"
              >
                <View
                  style={{ backgroundColor: selected ? colors.accent : colors.cardElevated }}
                  className="h-8 w-8 items-center justify-center rounded-xl"
                >
                  <Text
                    style={{ color: selected ? '#ffffff' : colors.textSecondary }}
                    className="text-xs font-extrabold"
                  >
                    {opt.option_label}
                  </Text>
                </View>
                <Text
                  style={{ color: selected ? colors.textHeading : colors.textPrimary }}
                  className="flex-1 text-sm font-semibold leading-5"
                >
                  {opt.option_text}
                </Text>
              </PressableScale>
            );
          })}
        </View>
      ) : (
        <View className="mb-4">
          <TextInput
            value={numericAnswer}
            onChangeText={setNumericAnswer}
            editable={!feedback}
            keyboardType="numeric"
            placeholder="Enter numerical value"
            placeholderTextColor="#94a3b8"
            className="rounded-2xl border border-slate-300 bg-white px-4 py-3.5 text-base font-semibold text-navy-900"
          />
        </View>
      )}

      </Animated.View>

      {!feedback ? (
        <PressableScale
          disabled={submitting}
          onPress={() => void handleSubmit()}
          className={`items-center rounded-2xl py-4 ${
            submitting ? 'bg-brand-500/60' : 'bg-brand-600'
          }`}
        >
          <Text className="text-sm font-bold text-white">
            {submitting ? 'Checking...' : 'Check Answer'}
          </Text>
        </PressableScale>
      ) : (
        <Animated.View
          entering={FadeInDown.duration(260).springify().damping(17)}
          className={`relative rounded-2xl border p-4 ${
            feedback.is_correct
              ? 'border-emerald-200 bg-emerald-50'
              : 'border-rose-200 bg-rose-50'
          }`}
        >
          <CelebrationBurst active={Boolean(feedback.is_correct)} triggerKey={current.id} />
          <View className="flex-row items-center gap-2">
            {feedback.is_correct ? (
              <CheckCircle2 color={PERC_COLORS.emerald600} size={20} />
            ) : (
              <XCircle color={PERC_COLORS.rose600} size={20} />
            )}
            <Text
              className={`text-sm font-extrabold ${
                feedback.is_correct ? 'text-emerald-800' : 'text-rose-800'
              }`}
            >
              {feedback.is_correct ? 'Correct!' : 'Incorrect'}
            </Text>
          </View>
          {!feedback.is_correct ? (
            <Text className="mt-2 text-xs font-bold text-slate-900">
              Correct answer: {feedback.correct_answer_display}
            </Text>
          ) : null}
          <Text className="mt-1.5 text-xs leading-5 text-slate-700">{feedback.explanation}</Text>

          <PressableScale
            onPress={handleNext}
            className="mt-4 items-center rounded-xl bg-navy-900 py-3.5"
          >
            <Text className="text-xs font-bold text-white">
              {index + 1 >= questions.length ? 'Finish Practice' : 'Next Question →'}
            </Text>
          </PressableScale>
        </Animated.View>
      )}
    </ScreenContainer>
  );
}
