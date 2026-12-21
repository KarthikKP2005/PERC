import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { TeacherStudentDetailScreen } from '../screens/teacher/TeacherStudentDetailScreen';
import { TeacherStudentsScreen } from '../screens/teacher/TeacherStudentsScreen';

export type TeacherStudentsStackParamList = {
  StudentsHome: undefined;
  StudentDetail: { studentId: string; studentName: string; boardDisplay?: string };
};

const Stack = createNativeStackNavigator<TeacherStudentsStackParamList>();

export function TeacherStudentsStackNavigator() {
  return (
    <Stack.Navigator>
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
