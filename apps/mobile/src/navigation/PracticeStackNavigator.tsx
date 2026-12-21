import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { PracticeHomeScreen } from '../screens/student/PracticeHomeScreen';
import { PracticeSessionScreen } from '../screens/student/PracticeSessionScreen';
import { TestResultScreen } from '../screens/student/TestResultScreen';
import { WeeklyTestRunnerScreen } from '../screens/student/WeeklyTestRunnerScreen';

export type PracticeStackParamList = {
  PracticeHome: undefined;
  PracticeSession: {
    conceptId: string;
    conceptTitle: string;
    difficulty: 'all' | 'easy' | 'medium' | 'hard';
  };
  WeeklyTestRunner: { testId?: string; chapterId?: string };
  TestResult: { attemptId: string };
};

const Stack = createNativeStackNavigator<PracticeStackParamList>();

export function PracticeStackNavigator() {
  return (
    <Stack.Navigator>
      <Stack.Screen
        name="PracticeHome"
        component={PracticeHomeScreen}
        options={{ headerShown: false }}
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
