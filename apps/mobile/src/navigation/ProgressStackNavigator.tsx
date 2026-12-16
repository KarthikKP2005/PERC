import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { StudentProgressScreen } from '../screens/student/StudentProgressScreen';
import { WeakConceptsScreen } from '../screens/student/WeakConceptsScreen';

export type ProgressStackParamList = {
  ProgressHome: undefined;
  WeakConcepts: undefined;
};

const Stack = createNativeStackNavigator<ProgressStackParamList>();

export function ProgressStackNavigator() {
  return (
    <Stack.Navigator>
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
