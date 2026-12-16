import { NavigationContainer } from '@react-navigation/native';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import {
  BarChart3,
  BookOpen,
  CalendarCheck,
  ClipboardCheck,
  FileText,
  Home,
  LayoutDashboard,
  Target,
  User,
  Users,
} from 'lucide-react-native';
import { ProfileScreen } from '../components/ProfileScreen';
import { LoadingState } from '../components/StateViews';
import { useAuth } from '../context/AuthContext';
import { LoginScreen } from '../screens/auth/LoginScreen';
import { ParentAttendanceScreen } from '../screens/parent/ParentAttendanceScreen';
import { ParentOverviewScreen } from '../screens/parent/ParentOverviewScreen';
import { ParentProgressScreen } from '../screens/parent/ParentProgressScreen';
import { ParentReportsScreen } from '../screens/parent/ParentReportsScreen';
import { StudentHomeScreen } from '../screens/student/StudentHomeScreen';
import { LearnStackNavigator } from './LearnStackNavigator';
import { PracticeStackNavigator } from './PracticeStackNavigator';
import { ProgressStackNavigator } from './ProgressStackNavigator';
import { TeacherAssessmentsHubScreen } from '../screens/teacher/TeacherAssessmentsHubScreen';
import { TeacherAttendanceScreen } from '../screens/teacher/TeacherAttendanceScreen';
import { TeacherDashboardScreen } from '../screens/teacher/TeacherDashboardScreen';
import { TeacherStudentsStackNavigator } from './TeacherStudentsStackNavigator';

const Tab = createBottomTabNavigator();

function StudentTabs() {
  return (
    <Tab.Navigator screenOptions={{ headerShown: false, tabBarActiveTintColor: '#2952e3' }}>
      <Tab.Screen
        name="Home"
        component={StudentHomeScreen}
        options={{ tabBarIcon: ({ color, size }) => <Home color={color} size={size} /> }}
      />
      <Tab.Screen
        name="Learn"
        component={LearnStackNavigator}
        options={{ tabBarIcon: ({ color, size }) => <BookOpen color={color} size={size} /> }}
      />
      <Tab.Screen
        name="Practice"
        component={PracticeStackNavigator}
        options={{ tabBarIcon: ({ color, size }) => <Target color={color} size={size} /> }}
      />
      <Tab.Screen
        name="Progress"
        component={ProgressStackNavigator}
        options={{ tabBarIcon: ({ color, size }) => <BarChart3 color={color} size={size} /> }}
      />
      <Tab.Screen
        name="Profile"
        component={ProfileScreen}
        options={{ tabBarIcon: ({ color, size }) => <User color={color} size={size} /> }}
      />
    </Tab.Navigator>
  );
}

function TeacherTabs() {
  return (
    <Tab.Navigator screenOptions={{ headerShown: false, tabBarActiveTintColor: '#2952e3' }}>
      <Tab.Screen
        name="Dashboard"
        component={TeacherDashboardScreen}
        options={{ tabBarIcon: ({ color, size }) => <LayoutDashboard color={color} size={size} /> }}
      />
      <Tab.Screen
        name="Students"
        component={TeacherStudentsStackNavigator}
        options={{ tabBarIcon: ({ color, size }) => <Users color={color} size={size} /> }}
      />
      <Tab.Screen
        name="Attendance"
        component={TeacherAttendanceScreen}
        options={{ tabBarIcon: ({ color, size }) => <CalendarCheck color={color} size={size} /> }}
      />
      <Tab.Screen
        name="Assessments"
        component={TeacherAssessmentsHubScreen}
        options={{
          title: 'Assessments',
          tabBarIcon: ({ color, size }) => <ClipboardCheck color={color} size={size} />,
        }}
      />
      <Tab.Screen
        name="Profile"
        component={ProfileScreen}
        options={{ tabBarIcon: ({ color, size }) => <User color={color} size={size} /> }}
      />
    </Tab.Navigator>
  );
}

function ParentTabs() {
  return (
    <Tab.Navigator screenOptions={{ headerShown: false, tabBarActiveTintColor: '#2952e3' }}>
      <Tab.Screen
        name="Overview"
        component={ParentOverviewScreen}
        options={{ tabBarIcon: ({ color, size }) => <Home color={color} size={size} /> }}
      />
      <Tab.Screen
        name="Progress"
        component={ParentProgressScreen}
        options={{ tabBarIcon: ({ color, size }) => <BarChart3 color={color} size={size} /> }}
      />
      <Tab.Screen
        name="Attendance"
        component={ParentAttendanceScreen}
        options={{ tabBarIcon: ({ color, size }) => <CalendarCheck color={color} size={size} /> }}
      />
      <Tab.Screen
        name="Reports"
        component={ParentReportsScreen}
        options={{ tabBarIcon: ({ color, size }) => <FileText color={color} size={size} /> }}
      />
      <Tab.Screen
        name="Profile"
        component={ProfileScreen}
        options={{ tabBarIcon: ({ color, size }) => <User color={color} size={size} /> }}
      />
    </Tab.Navigator>
  );
}

export function RootNavigator() {
  const { user, loading } = useAuth();

  if (loading) {
    return <LoadingState message="Checking authentication..." />;
  }

  return (
    <NavigationContainer>
      {!user ? (
        <LoginScreen />
      ) : user.role === 'teacher' ? (
        <TeacherTabs />
      ) : user.role === 'parent' ? (
        <ParentTabs />
      ) : (
        <StudentTabs />
      )}
    </NavigationContainer>
  );
}
