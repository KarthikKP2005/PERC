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
import { ComingSoonTab } from '../components/ComingSoonTab';
import { ProfileScreen } from '../components/ProfileScreen';
import { LoadingState } from '../components/StateViews';
import { useAuth } from '../context/AuthContext';
import { LoginScreen } from '../screens/auth/LoginScreen';
import { ParentOverviewScreen } from '../screens/parent/ParentOverviewScreen';
import { StudentHomeScreen } from '../screens/student/StudentHomeScreen';
import { LearnStackNavigator } from './LearnStackNavigator';
import { TeacherAcademicScreen } from '../screens/teacher/TeacherAcademicScreen';
import { TeacherDashboardScreen } from '../screens/teacher/TeacherDashboardScreen';
import { TeacherStudentsScreen } from '../screens/teacher/TeacherStudentsScreen';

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
        options={{ tabBarIcon: ({ color, size }) => <Target color={color} size={size} /> }}
      >
        {() => (
          <ComingSoonTab
            title="Practice & Tests"
            scheduledDay="Day 4"
            description="Attempt concept-wise MCQ/numerical practice and weekly timed assessments."
          />
        )}
      </Tab.Screen>
      <Tab.Screen
        name="Progress"
        options={{ tabBarIcon: ({ color, size }) => <BarChart3 color={color} size={size} /> }}
      >
        {() => (
          <ComingSoonTab
            title="My Progress"
            scheduledDay="Day 5"
            description="Track concept mastery, weak concepts, targeted practice, and chapter completion."
          />
        )}
      </Tab.Screen>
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
        component={TeacherStudentsScreen}
        options={{ tabBarIcon: ({ color, size }) => <Users color={color} size={size} /> }}
      />
      <Tab.Screen
        name="Attendance"
        options={{ tabBarIcon: ({ color, size }) => <CalendarCheck color={color} size={size} /> }}
      >
        {() => (
          <ComingSoonTab
            title="Attendance"
            scheduledDay="Day 6"
            description="Record and review daily/subject attendance for assigned students."
          />
        )}
      </Tab.Screen>
      <Tab.Screen
        name="Assessments"
        component={TeacherAcademicScreen}
        options={{
          title: 'Syllabus',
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
        options={{ tabBarIcon: ({ color, size }) => <BarChart3 color={color} size={size} /> }}
      >
        {() => (
          <ComingSoonTab
            title="Academic Progress"
            scheduledDay="Day 6"
            description="Monitor syllabus completion, test marks, weak concepts, and teacher feedback."
          />
        )}
      </Tab.Screen>
      <Tab.Screen
        name="Attendance"
        options={{ tabBarIcon: ({ color, size }) => <CalendarCheck color={color} size={size} /> }}
      >
        {() => (
          <ComingSoonTab
            title="Attendance History"
            scheduledDay="Day 6"
            description="View daily attendance status and remarks."
          />
        )}
      </Tab.Screen>
      <Tab.Screen
        name="Reports"
        options={{ tabBarIcon: ({ color, size }) => <FileText color={color} size={size} /> }}
      >
        {() => (
          <ComingSoonTab
            title="Weekly Reports"
            scheduledDay="Day 6"
            description="Access weekly academic summaries and simulated WhatsApp report deliveries."
          />
        )}
      </Tab.Screen>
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
