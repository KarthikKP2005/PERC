import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { AIDoubtSessionScreen } from '../screens/student/AIDoubtSessionScreen';
import { StudentHomeScreen } from '../screens/student/StudentHomeScreen';

export type HomeStackParamList = {
  StudentHome: undefined;
  AIDoubtSession:
    | {
        subjectId?: string;
        chapterId?: string;
        conceptId?: string;
        topicTitle?: string;
      }
    | undefined;
};

const Stack = createNativeStackNavigator<HomeStackParamList>();

export function HomeStackNavigator() {
  return (
    <Stack.Navigator>
      <Stack.Screen
        name="StudentHome"
        component={StudentHomeScreen}
        options={{ headerShown: false }}
      />
      <Stack.Screen
        name="AIDoubtSession"
        component={AIDoubtSessionScreen}
        options={{ title: 'PERC AI Doubt Session' }}
      />
    </Stack.Navigator>
  );
}
