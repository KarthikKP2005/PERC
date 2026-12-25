import {
  DarkTheme as NavDarkTheme,
  DefaultTheme as NavDefaultTheme,
  NavigationContainer,
  createNavigationContainerRef,
  type NavigationState,
} from '@react-navigation/native';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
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
  X,
} from 'lucide-react-native';
import { useCallback, useState } from 'react';
import { Pressable, View } from 'react-native';
import { FloatingAIButton } from '../components/FloatingAIButton';
import { ProfileScreen } from '../components/ProfileScreen';
import { LoadingState } from '../components/StateViews';
import { useAuth } from '../context/AuthContext';
import { NotificationProvider } from '../context/NotificationContext';
import { ParentChildProvider } from '../context/ParentChildContext';
import { useTheme } from '../context/ThemeContext';
import { LoginScreen } from '../screens/auth/LoginScreen';
import { DoubtDetailScreen } from '../screens/common/DoubtDetailScreen';
import { MyDoubtsScreen } from '../screens/common/MyDoubtsScreen';
import { NotificationCenterScreen } from '../screens/common/NotificationCenterScreen';
import { ParentAttendanceScreen } from '../screens/parent/ParentAttendanceScreen';
import { ParentOverviewScreen } from '../screens/parent/ParentOverviewScreen';
import { ParentProgressScreen } from '../screens/parent/ParentProgressScreen';
import { ParentReportsScreen } from '../screens/parent/ParentReportsScreen';
import { AIDoubtSessionScreen } from '../screens/student/AIDoubtSessionScreen';
import { TeacherAssessmentsHubScreen } from '../screens/teacher/TeacherAssessmentsHubScreen';
import { TeacherAttendanceScreen } from '../screens/teacher/TeacherAttendanceScreen';
import { TeacherDashboardScreen } from '../screens/teacher/TeacherDashboardScreen';
import { PERC_COLORS, TAB_BAR_HEIGHT } from '../theme/tokens';
import { HomeStackNavigator } from './HomeStackNavigator';
import { LearnStackNavigator } from './LearnStackNavigator';
import { PracticeStackNavigator } from './PracticeStackNavigator';
import { ProgressStackNavigator } from './ProgressStackNavigator';
import { TeacherStudentsStackNavigator } from './TeacherStudentsStackNavigator';

const Tab = createBottomTabNavigator();
const RootStack = createNativeStackNavigator();
const navigationRef = createNavigationContainerRef<any>();

const HIDDEN_AI_FAB_ROUTES = new Set([
  'AIDoubtSession',
  'AIDoubtModal',
  'WeeklyTestRunner',
  'PracticeSession',
  'NotificationCenter',
  'DoubtDetail',
  'MyDoubts',
]);

interface ActiveRouteInfo {
  name: string;
  params?: Record<string, any>;
}

function getActiveLeafRoute(state: NavigationState | undefined): ActiveRouteInfo {
  if (!state || !state.routes || state.routes.length === 0) {
    return { name: '' };
  }
  const route = state.routes[state.index ?? 0];
  if (route.state) {
    return getActiveLeafRoute(route.state as NavigationState);
  }
  return { name: route.name, params: route.params as Record<string, any> | undefined };
}

function useSharedTabOptions() {
  const { colors, isDark } = useTheme();
  return {
    headerShown: false,
    tabBarActiveTintColor: colors.accent,
    tabBarInactiveTintColor: isDark ? '#94a3b8' : '#64748b',
    tabBarLabelStyle: {
      fontSize: 11,
      fontWeight: '600' as const,
      marginBottom: 4,
    },
    tabBarStyle: {
      backgroundColor: colors.tabBarBg,
      borderTopColor: colors.border,
      borderTopWidth: 1,
      height: TAB_BAR_HEIGHT,
      paddingTop: 6,
      elevation: 10,
      shadowColor: '#0f1b3d',
      shadowOffset: { width: 0, height: -4 },
      shadowOpacity: isDark ? 0.25 : 0.05,
      shadowRadius: 12,
    },
  };
}

function StudentTabs() {
  const tabOptions = useSharedTabOptions();
  return (
    <Tab.Navigator screenOptions={tabOptions}>
      <Tab.Screen
        name="Home"
        component={HomeStackNavigator}
        options={{ tabBarIcon: ({ color, size }) => <Home color={color} size={size - 2} /> }}
      />
      <Tab.Screen
        name="Learn"
        component={LearnStackNavigator}
        options={{ tabBarIcon: ({ color, size }) => <BookOpen color={color} size={size - 2} /> }}
      />
      <Tab.Screen
        name="Practice"
        component={PracticeStackNavigator}
        options={{ tabBarIcon: ({ color, size }) => <Target color={color} size={size - 2} /> }}
      />
      <Tab.Screen
        name="Progress"
        component={ProgressStackNavigator}
        options={{ tabBarIcon: ({ color, size }) => <BarChart3 color={color} size={size - 2} /> }}
      />
      <Tab.Screen
        name="Profile"
        component={ProfileScreen}
        options={{ tabBarIcon: ({ color, size }) => <User color={color} size={size - 2} /> }}
      />
    </Tab.Navigator>
  );
}

function TeacherTabs() {
  const tabOptions = useSharedTabOptions();
  return (
    <Tab.Navigator screenOptions={tabOptions}>
      <Tab.Screen
        name="Dashboard"
        component={TeacherDashboardScreen}
        options={{ tabBarIcon: ({ color, size }) => <LayoutDashboard color={color} size={size - 2} /> }}
      />
      <Tab.Screen
        name="Students"
        component={TeacherStudentsStackNavigator}
        options={{ tabBarIcon: ({ color, size }) => <Users color={color} size={size - 2} /> }}
      />
      <Tab.Screen
        name="Attendance"
        component={TeacherAttendanceScreen}
        options={{ tabBarIcon: ({ color, size }) => <CalendarCheck color={color} size={size - 2} /> }}
      />
      <Tab.Screen
        name="Assessments"
        component={TeacherAssessmentsHubScreen}
        options={{
          title: 'Assessments',
          tabBarIcon: ({ color, size }) => <ClipboardCheck color={color} size={size - 2} />,
        }}
      />
      <Tab.Screen
        name="Profile"
        component={ProfileScreen}
        options={{ tabBarIcon: ({ color, size }) => <User color={color} size={size - 2} /> }}
      />
    </Tab.Navigator>
  );
}

function ParentTabs() {
  const tabOptions = useSharedTabOptions();
  return (
    <ParentChildProvider>
      <Tab.Navigator screenOptions={tabOptions}>
        <Tab.Screen
          name="Overview"
          component={ParentOverviewScreen}
          options={{ tabBarIcon: ({ color, size }) => <Home color={color} size={size - 2} /> }}
        />
        <Tab.Screen
          name="Progress"
          component={ParentProgressScreen}
          options={{ tabBarIcon: ({ color, size }) => <BarChart3 color={color} size={size - 2} /> }}
        />
        <Tab.Screen
          name="Attendance"
          component={ParentAttendanceScreen}
          options={{ tabBarIcon: ({ color, size }) => <CalendarCheck color={color} size={size - 2} /> }}
        />
        <Tab.Screen
          name="Reports"
          component={ParentReportsScreen}
          options={{ tabBarIcon: ({ color, size }) => <FileText color={color} size={size - 2} /> }}
        />
        <Tab.Screen
          name="Profile"
          component={ProfileScreen}
          options={{ tabBarIcon: ({ color, size }) => <User color={color} size={size - 2} /> }}
        />
      </Tab.Navigator>
    </ParentChildProvider>
  );
}

function StudentRootShell({ activeRoute }: { activeRoute: ActiveRouteInfo }) {
  const { colors, isDark } = useTheme();
  const showFab = !HIDDEN_AI_FAB_ROUTES.has(activeRoute.name);

  const handleOpenAI = () => {
    if (!navigationRef.isReady()) return;
    const p = activeRoute.params ?? {};
    const contextParams =
      activeRoute.name === 'ChapterOverview' && p.chapterId
        ? { chapterId: p.chapterId }
        : activeRoute.name === 'ConceptDetail' && p.conceptId
        ? { conceptId: p.conceptId }
        : undefined;
    navigationRef.navigate('AIDoubtModal', contextParams);
  };

  return (
    <View style={{ flex: 1, backgroundColor: colors.surface }}>
      <RootStack.Navigator
        screenOptions={{
          headerStyle: { backgroundColor: colors.headerBg },
          headerTintColor: colors.textHeading,
          headerTitleStyle: { fontWeight: '700', fontSize: 16 },
          headerShadowVisible: false,
        }}
      >
        <RootStack.Screen
          name="MainTabs"
          component={StudentTabs}
          options={{ headerShown: false }}
        />
        <RootStack.Screen
          name="NotificationCenter"
          component={NotificationCenterScreen}
          options={{ title: 'Notifications' }}
        />
        <RootStack.Screen
          name="DoubtDetail"
          component={DoubtDetailScreen}
          options={{ title: 'Doubt Conversation' }}
        />
        <RootStack.Screen
          name="MyDoubts"
          component={MyDoubtsScreen}
          options={{ title: 'My Doubts' }}
        />
        <RootStack.Screen
          name="AIDoubtModal"
          component={AIDoubtSessionScreen as any}
          options={({ navigation }) => ({
            title: 'PERC AI Tutor',
            presentation: 'modal',
            animation: 'slide_from_bottom',
            gestureEnabled: true,
            fullScreenGestureEnabled: true,
            headerRight: () => (
              <Pressable
                onPress={() => navigation.goBack()}
                accessibilityRole="button"
                accessibilityLabel="Close AI Tutor"
                hitSlop={8}
                style={{ backgroundColor: isDark ? '#1e2b47' : '#f1f5f9' }}
                className="h-8 w-8 items-center justify-center rounded-full active:opacity-75"
              >
                <X color={colors.textHeading} size={18} />
              </Pressable>
            ),
          })}
        />
      </RootStack.Navigator>
      <FloatingAIButton visible={showFab} onPress={handleOpenAI} />
    </View>
  );
}

function TeacherRootShell() {
  const { colors } = useTheme();
  return (
    <RootStack.Navigator
      screenOptions={{
        headerStyle: { backgroundColor: colors.headerBg },
        headerTintColor: colors.textHeading,
        headerTitleStyle: { fontWeight: '700', fontSize: 16 },
        headerShadowVisible: false,
      }}
    >
      <RootStack.Screen
        name="MainTabs"
        component={TeacherTabs}
        options={{ headerShown: false }}
      />
      <RootStack.Screen
        name="NotificationCenter"
        component={NotificationCenterScreen}
        options={{ title: 'Notifications' }}
      />
      <RootStack.Screen
        name="DoubtDetail"
        component={DoubtDetailScreen}
        options={{ title: 'Student Doubt' }}
      />
      <RootStack.Screen
        name="MyDoubts"
        component={MyDoubtsScreen}
        options={{ title: 'My Doubts' }}
      />
    </RootStack.Navigator>
  );
}

export function RootNavigator() {
  const { user, loading } = useAuth();
  const { colors, isDark } = useTheme();
  const [activeRoute, setActiveRoute] = useState<ActiveRouteInfo>({ name: 'StudentHome' });

  const handleStateChange = useCallback((state: NavigationState | undefined) => {
    setActiveRoute(getActiveLeafRoute(state));
  }, []);

  if (loading) {
    return <LoadingState message="Checking authentication..." />;
  }

  const baseNavTheme = isDark ? NavDarkTheme : NavDefaultTheme;
  const navTheme = {
    ...baseNavTheme,
    colors: {
      ...baseNavTheme.colors,
      background: colors.surface,
      card: colors.headerBg,
      text: colors.textHeading,
      border: colors.border,
      primary: colors.accent,
    },
  };

  return (
    <NotificationProvider>
      <NavigationContainer
        ref={navigationRef}
        theme={navTheme}
        onReady={() => {
          if (navigationRef.isReady()) {
            setActiveRoute(getActiveLeafRoute(navigationRef.getRootState()));
          }
        }}
        onStateChange={handleStateChange}
      >
        {!user ? (
          <LoginScreen />
        ) : user.role === 'teacher' ? (
          <TeacherRootShell />
        ) : user.role === 'parent' ? (
          <ParentTabs />
        ) : (
          <StudentRootShell activeRoute={activeRoute} />
        )}
      </NavigationContainer>
    </NotificationProvider>
  );
}
