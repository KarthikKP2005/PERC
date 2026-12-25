import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { useTheme } from '../context/ThemeContext';
import { StudentProgressScreen } from '../screens/student/StudentProgressScreen';
import { WeakConceptsScreen } from '../screens/student/WeakConceptsScreen';

export type ProgressStackParamList = {
  ProgressHome: undefined;
  WeakConcepts: undefined;
};

const Stack = createNativeStackNavigator<ProgressStackParamList>();

export function ProgressStackNavigator() {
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
        name="ProgressHome"
        component={StudentProgressScreen}
        options={{ headerShown: false }}
      />
      <Stack.Screen
        name="WeakConcepts"
        component={WeakConceptsScreen}
        options={{ title: 'My Weak Concepts' }}
      />
    </Stack.Navigator>
  );
}
