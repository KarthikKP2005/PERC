import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AdminLayout } from './components/AdminLayout';
import { LoadingState } from './components/StateViews';
import { AuthProvider, useAuth } from './context/AuthContext';
import { DashboardPage } from './pages/DashboardPage';
import { LoginPage } from './pages/LoginPage';
import { PlaceholderSectionPage } from './pages/PlaceholderSectionPage';
import { AcademicManagementPage } from './pages/AcademicManagementPage';
import { StudentsPage } from './pages/StudentsPage';
import { TeachersPage } from './pages/TeachersPage';

function ProtectedRoutes() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 p-6">
        <LoadingState message="Verifying admin session..." />
      </div>
    );
  }

  if (!user) {
    return <LoginPage />;
  }

  return (
    <Routes>
      <Route element={<AdminLayout />}>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/students" element={<StudentsPage />} />
        <Route path="/teachers" element={<TeachersPage />} />
        <Route path="/academic" element={<AcademicManagementPage />} />
        <Route
          path="/performance"
          element={
            <PlaceholderSectionPage
              title="Performance Analytics"
              scheduledDay="Day 5"
              description="Inspect concept-level accuracy, weak-concept trends, and students requiring attention."
            />
          }
        />
        <Route
          path="/reports"
          element={
            <PlaceholderSectionPage
              title="Reports & Attendance"
              scheduledDay="Day 6"
              description="Review weekly parent progress summaries, attendance logs, and assessment reports."
            />
          }
        />
        <Route
          path="/settings"
          element={
            <PlaceholderSectionPage
              title="Platform Settings"
              scheduledDay="Day 5"
              description="Configure mastery thresholds, minimum attempt rules, and notification channels."
            />
          }
        />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ProtectedRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}
