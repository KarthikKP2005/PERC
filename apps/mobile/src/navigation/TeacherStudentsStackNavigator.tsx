import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { useTheme } from '../context/ThemeContext';
import { TeacherStudentDetailScreen } from '../screens/teacher/TeacherStudentDetailScreen';
import { TeacherStudentsScreen } from '../screens/teacher/TeacherStudentsScreen';

export type TeacherStudentsStackParamList = {
  StudentsHome: undefined;
  StudentDetail: {
    studentId: string;
    studentName: string;
    boardDisplay?: string;
    parentName?: string | null;
    parentPhone?: string | null;
  };
};

const Stack = createNativeStackNavigator<TeacherStudentsStackParamList>();

export function TeacherStudentsStackNavigator() {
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
        name="StudentsHome"
        component={TeacherStudentsScreen}
        options={{ headerShown: false }}
      />
      <Stack.Screen
        name="StudentDetail"
        component={TeacherStudentDetailScreen}
        options={{ title: 'Student Analytics' }}
      />
    </Stack.Navigator>
  );
}
