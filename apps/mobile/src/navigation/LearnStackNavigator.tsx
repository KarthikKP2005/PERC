import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { ChapterOverviewScreen } from '../screens/student/ChapterOverviewScreen';
import { ConceptDetailScreen } from '../screens/student/ConceptDetailScreen';
import { StudentLearnScreen } from '../screens/student/StudentLearnScreen';

export type LearnStackParamList = {
  LearnHome: undefined;
  ChapterOverview: { chapterId: string };
  ConceptDetail: { conceptId: string };
};

const Stack = createNativeStackNavigator<LearnStackParamList>();

export function LearnStackNavigator() {
  return (
    <Stack.Navigator>
      <Stack.Screen
        name="LearnHome"
        component={StudentLearnScreen}
        options={{ headerShown: false }}
      />
      <Stack.Screen
        name="ChapterOverview"
        component={ChapterOverviewScreen}
        options={{ title: 'Chapter Overview' }}
      />
      <Stack.Screen
        name="ConceptDetail"
        component={ConceptDetailScreen}
        options={{ title: 'Concept Study' }}
      />
    </Stack.Navigator>
  );
}
