import type { NativeStackScreenProps } from '@react-navigation/native-stack';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';
import {
  fetchPracticeQuestions,
  submitPracticeAnswer,
  type PracticeFeedback,
  type QuestionPublic,
} from '../../api/client';
import { EmptyState, ErrorState, LoadingState, ScreenContainer } from '../../components/StateViews';
import type { PracticeStackParamList } from '../../navigation/PracticeStackNavigator';

type Props = NativeStackScreenProps<PracticeStackParamList, 'PracticeSession'>;

export function PracticeSessionScreen({ route, navigation }: Props) {
  const { conceptId, conceptTitle, difficulty } = route.params;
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
      <ScreenContainer>
        <ErrorState message={error} onRetry={() => void load()} />
      </ScreenContainer>
    );
  }
  if (questions.length === 0) {
    return (
      <ScreenContainer>
        <EmptyState
          title="No practice questions match this filter"
          description="Try switching difficulty to All or check back after your teacher adds questions."
        />
      </ScreenContainer>
    );
  }

  const current = questions[index];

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

  return (
    <ScreenContainer>
      <View className="mb-3 flex-row items-center justify-between">
        <Text className="flex-1 text-xs font-semibold uppercase text-brand-600" numberOfLines={1}>
          {conceptTitle}
        </Text>
        <Text className="text-xs font-semibold text-slate-500">
          Q {index + 1} / {questions.length} • {current.difficulty}
        </Text>
      </View>

      {error ? <ErrorState message={error} /> : null}

      <View className="mb-4 rounded-2xl border border-slate-200 bg-white p-5">
        <Text className="text-base font-semibold leading-6 text-slate-900">{current.prompt}</Text>
      </View>

      {current.question_type === 'mcq' ? (
        <View className="mb-4">
          {current.options.map((opt) => {
            const selected = selectedOptId === opt.id;
            return (
              <Pressable
                key={opt.id}
                disabled={Boolean(feedback)}
                onPress={() => setSelectedOptId(opt.id)}
                className={`mb-2.5 rounded-2xl border p-4 ${
                  selected
                    ? 'border-brand-600 bg-brand-50'
                    : 'border-slate-200 bg-white'
                }`}
              >
                <Text className="text-sm font-medium text-slate-900">
                  {opt.option_label}. {opt.option_text}
                </Text>
              </Pressable>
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
            className="rounded-2xl border border-slate-300 bg-white px-4 py-3 text-base text-slate-900"
          />
        </View>
      )}

      {!feedback ? (
        <Pressable
          disabled={submitting}
          onPress={() => void handleSubmit()}
          className="items-center rounded-xl bg-brand-600 py-3.5 active:opacity-85"
        >
          <Text className="text-sm font-semibold text-white">
            {submitting ? 'Checking...' : 'Check Answer'}
          </Text>
        </Pressable>
      ) : (
        <View
          className={`rounded-2xl border p-4 ${
            feedback.is_correct
              ? 'border-emerald-200 bg-emerald-50'
              : 'border-rose-200 bg-rose-50'
          }`}
        >
          <Text
            className={`text-sm font-bold ${
              feedback.is_correct ? 'text-emerald-800' : 'text-rose-800'
            }`}
          >
            {feedback.is_correct ? 'Correct!' : 'Incorrect'}
          </Text>
          {!feedback.is_correct ? (
            <Text className="mt-1 text-xs font-semibold text-slate-800">
              Correct answer: {feedback.correct_answer_display}
            </Text>
          ) : null}
          <Text className="mt-2 text-xs leading-5 text-slate-700">{feedback.explanation}</Text>

          <Pressable
            onPress={handleNext}
            className="mt-4 items-center rounded-xl bg-slate-900 py-3 active:opacity-85"
          >
            <Text className="text-xs font-semibold text-white">
              {index + 1 >= questions.length ? 'Finish Practice' : 'Next Question →'}
            </Text>
          </Pressable>
        </View>
      )}
    </ScreenContainer>
  );
}
