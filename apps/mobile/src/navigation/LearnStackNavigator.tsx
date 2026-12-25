import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { useTheme } from '../context/ThemeContext';
import { ChapterOverviewScreen } from '../screens/student/ChapterOverviewScreen';
import { ConceptDetailScreen } from '../screens/student/ConceptDetailScreen';
import { StudentLearnScreen } from '../screens/student/StudentLearnScreen';
import { SubjectChaptersScreen } from '../screens/student/SubjectChaptersScreen';

export type LearnStackParamList = {
  LearnHome: undefined;
  SubjectChapters: { subjectId: string; subjectName: string; subjectCode?: string };
  ChapterOverview: { chapterId: string };
  ConceptDetail: { conceptId: string };
};

const Stack = createNativeStackNavigator<LearnStackParamList>();

export function LearnStackNavigator() {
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
        name="LearnHome"
        component={StudentLearnScreen}
        options={{ headerShown: false }}
      />
      <Stack.Screen
        name="SubjectChapters"
        component={SubjectChaptersScreen}
        options={({ route }) => ({ title: route.params.subjectName })}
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
