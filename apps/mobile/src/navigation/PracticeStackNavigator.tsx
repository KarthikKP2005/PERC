import { createNativeStackNavigator } from '@react-navigation/native-stack';
import type { TestAttemptReview } from '../api/client';
import { useTheme } from '../context/ThemeContext';
import { PracticeHomeScreen } from '../screens/student/PracticeHomeScreen';
import { PracticeSessionScreen } from '../screens/student/PracticeSessionScreen';
import { SubjectPracticeChaptersScreen } from '../screens/student/SubjectPracticeChaptersScreen';
import { TestResultScreen } from '../screens/student/TestResultScreen';
import { WeeklyTestRunnerScreen } from '../screens/student/WeeklyTestRunnerScreen';

export type PracticeStackParamList = {
  PracticeHome: undefined;
  SubjectPracticeChapters: { subjectId: string; subjectName: string; subjectCode?: string };
  PracticeSession: {
    conceptId: string;
    conceptTitle: string;
    difficulty: 'all' | 'easy' | 'medium' | 'hard';
  };
  WeeklyTestRunner: { testId?: string; chapterId?: string };
  TestResult: { attemptId: string; initialReview?: TestAttemptReview };
};

const Stack = createNativeStackNavigator<PracticeStackParamList>();

export function PracticeStackNavigator() {
  const { colors } = useTheme();
  return (
    <Stack.Navigator
      screenOptions={{
        headerStyle: { backgroundColor: colors.headerBg },
        headerTintColor: colors.textHeading,
        headerTitleStyle: { fontWeight: '700', fontSize: 16 },
        headerShadowVisible: false,
      }}
    >
      <Stack.Screen
        name="PracticeHome"
        component={PracticeHomeScreen}
        options={{ headerShown: false }}
      />
      <Stack.Screen
        name="SubjectPracticeChapters"
        component={SubjectPracticeChaptersScreen}
        options={({ route }) => ({ title: route.params.subjectName })}
      />
      <Stack.Screen
        name="PracticeSession"
        component={PracticeSessionScreen}
        options={{ title: 'Practice Arena' }}
      />
      <Stack.Screen
        name="WeeklyTestRunner"
        component={WeeklyTestRunnerScreen}
        options={{ title: 'Weekly Assessment' }}
      />
      <Stack.Screen
        name="TestResult"
        component={TestResultScreen}
        options={{ title: 'Assessment Result' }}
      />
    </Stack.Navigator>
  );
}
