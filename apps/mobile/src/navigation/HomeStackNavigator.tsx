import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { AIDoubtSessionScreen } from '../screens/student/AIDoubtSessionScreen';
import { StudentHomeScreen } from '../screens/student/StudentHomeScreen';
import { PERC_COLORS } from '../theme/tokens';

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
    <Stack.Navigator
      screenOptions={{
        headerStyle: { backgroundColor: '#ffffff' },
        headerTintColor: PERC_COLORS.navy900,
        headerTitleStyle: { fontWeight: '700', fontSize: 16 },
        headerShadowVisible: false,
      }}
    >
      <Stack.Screen
        name="StudentHome"
        component={StudentHomeScreen}
        options={{ headerShown: false }}
      />
      <Stack.Screen
        name="AIDoubtSession"
        component={AIDoubtSessionScreen}
        options={{ title: 'PERC AI Tutor' }}
      />
    </Stack.Navigator>
  );
}
