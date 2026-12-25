import { supabase } from '../lib/supabase';

const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? 'http://localhost:8000/api/v1';

export interface UserSession {
  id: string;
  email: string;
  full_name: string;
  phone: string | null;
  role: 'admin' | 'teacher' | 'student' | 'parent';
  is_active: boolean;
  profile_id: string | null;
}

export interface UpcomingExam {
  id: string;
  title: string;
  event_date: string;
  subject_name: string | null;
}

export interface AdminSubjectSummary {
  subject_id: string;
  name: string;
  code: string;
  class_name: string | null;
  chapters_count: number;
  enrolled_students_count: number;
}

export interface AdminOverview {
  total_students: number;
  total_teachers: number;
  active_batches: number;
  active_subjects_count?: number;
  attendance_pct: number | null;
  overall_performance_pct: number | null;
  interventions_pending: number;
  upcoming_examinations: UpcomingExam[];
  subject_summaries?: AdminSubjectSummary[];
}

export interface SchoolClass {
  id: string;
  name: string;
  board: string;
  academic_year: string;
  is_active: boolean;
}

export interface Subject {
  id: string;
  class_id: string;
  name: string;
  code: string;
  description: string | null;
  is_active: boolean;
}

export interface Chapter {
  id: string;
  subject_id: string;
  chapter_number: number;
  title: string;
  glimpse: string;
  learning_objectives: string[];
  unit_number?: number | null;
  unit_name?: string | null;
  unit_marks?: number | null;
  is_published: boolean;
  is_active: boolean;
}

export interface ConceptExample {
  title?: string;
  problem: string;
  steps?: string[];
  solution: string;
  concept_tag?: string;
}

export interface ConceptFormula {
  kind?: string;
  label: string;
  expression: string;
  notes?: string;
}

export interface Concept {
  id: string;
  chapter_id: string;
  order_index: number;
  title: string;
  simple_explanation: string;
  detailed_explanation: string;
  examples: ConceptExample[];
  formulas_definitions: (ConceptFormula | string)[];
  quick_revision_notes: string;
  syllabus_status: 'active' | 'enrichment' | 'archived';
  is_active: boolean;
}

export interface LearningMaterial {
  id: string;
  chapter_id: string;
  concept_id: string | null;
  uploaded_by: string;
  title: string;
  material_type: 'pdf' | 'note' | 'video_link' | 'worksheet';
  storage_path: string | null;
  content_body: string | null;
  is_published: boolean;
  created_at: string;
}

export interface QuestionOptionRecord {
  id: string;
  option_label: string;
  option_text: string;
  is_correct: boolean;
  order_index: number;
}

export interface QuestionRecord {
  id: string;
  concept_id: string;
  question_type: 'mcq' | 'numerical' | 'subjective';
  difficulty: 'easy' | 'medium' | 'hard';
  prompt: string;
  correct_answer: Record<string, unknown>;
  numeric_tolerance: number | null;
  explanation: string;
  marks: number;
  is_active: boolean;
  options: QuestionOptionRecord[];
}

export type EducationBoard = 'CBSE' | 'ICSE' | 'STATE_BOARD' | 'OTHER';

export interface StudentRecord {
  student_id: string;
  user_id: string;
  email: string;
  full_name: string;
  phone: string | null;
  class_id: string | null;
  class_name: string | null;
  academic_year: string;
  education_board: EducationBoard;
  other_board_name: string | null;
  board_display: string;
  batch_name: string | null;
  roll_number: string | null;
  joining_date: string;
  is_active: boolean;
  subject_ids: string[];
  parent_names: string[];
  parent_phones: string[];
}

export interface TeacherRecord {
  teacher_id: string;
  user_id: string;
  email: string;
  full_name: string;
  phone: string | null;
  employee_code: string | null;
  subject_expertise: string[];
  qualification: string | null;
  is_active: boolean;
  assigned_student_count: number;
}

export interface TeacherAllocation {
  id: string;
  teacher_id: string;
  teacher_name: string;
  student_id: string;
  student_name: string;
  subject_id: string;
  subject_name: string;
  academic_year: string;
  is_active: boolean;
}

export interface StudentSubjectMapping {
  id: string;
  student_id: string;
  student_name: string;
  subject_id: string;
  subject_name: string;
  academic_year: string;
  is_active: boolean;
}

async function apiRequest<T>(path: string, init?: RequestInit): Promise<T> {
  if (!supabase) {
    throw new Error('Supabase environment variables are not configured.');
  }
  const {
    data: { session },
  } = await supabase.auth.getSession();

  if (!session?.access_token) {
    throw new Error('Authentication session not found. Please sign in.');
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${session.access_token}`,
      ...(init?.headers ?? {}),
    },
  });

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? `Request failed with status ${response.status}`);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

export const fetchCurrentSession = () => apiRequest<UserSession>('/auth/me');
export const fetchAdminOverview = () => apiRequest<AdminOverview>('/admin/overview');

export const listClasses = () => apiRequest<SchoolClass[]>('/admin/classes');
export const createClass = (payload: { name: string; board: string; academic_year: string }) =>
  apiRequest<SchoolClass>('/admin/classes', { method: 'POST', body: JSON.stringify(payload) });

export const initializeCbseClass10 = (classId: string) =>
  apiRequest<{ subjects_created: number; chapters_created: number; concepts_created: number }>(
    `/admin/syllabus/initialize-cbse-10/${classId}`,
    { method: 'POST' },
  );

export const expandCbseClass10 = (classId: string) =>
  apiRequest<{ subjects_created: number; chapters_created: number; concepts_created: number }>(
    `/admin/syllabus/expand-cbse-10/${classId}`,
    { method: 'POST' },
  );

export const seedCbseQuestions = (classId: string) =>
  apiRequest<{ class_id: string; questions_created: number }>(
    `/admin/syllabus/initialize-cbse-10-questions/${classId}`,
    { method: 'POST' },
  );

export const listQuestions = (
  chapterId?: string,
  options?: { includeArchived?: boolean; archivedOnly?: boolean },
) => {
  const params = new URLSearchParams();
  if (chapterId) params.set('chapter_id', chapterId);
  if (options?.includeArchived) params.set('include_archived', 'true');
  if (options?.archivedOnly) params.set('archived_only', 'true');
  const qs = params.toString();
  return apiRequest<QuestionRecord[]>(qs ? `/admin/questions?${qs}` : '/admin/questions');
};

export const archiveQuestion = (questionId: string) =>
  apiRequest<QuestionRecord>(`/admin/questions/${questionId}/archive`, { method: 'POST' });

export const restoreQuestion = (questionId: string) =>
  apiRequest<QuestionRecord>(`/admin/questions/${questionId}/restore`, { method: 'POST' });

export const createQuestion = (payload: {
  concept_id: string;
  question_type: 'mcq' | 'numerical' | 'subjective';
  difficulty: 'easy' | 'medium' | 'hard';
  prompt: string;
  correct_answer: Record<string, unknown>;
  numeric_tolerance?: number;
  explanation: string;
  marks: number;
  options: { option_label: string; option_text: string; is_correct: boolean; order_index: number }[];
}) => apiRequest<QuestionRecord>('/admin/questions', { method: 'POST', body: JSON.stringify(payload) });

export const listSubjects = (classId?: string, includeArchived = false) => {
  const params = new URLSearchParams();
  if (classId) params.set('class_id', classId);
  if (includeArchived) params.set('include_archived', 'true');
  const qs = params.toString();
  return apiRequest<Subject[]>(qs ? `/admin/subjects?${qs}` : '/admin/subjects');
};

export const archiveSubject = (subjectId: string) =>
  apiRequest<Subject>(`/admin/subjects/${subjectId}/archive`, { method: 'POST' });

export const restoreSubject = (subjectId: string) =>
  apiRequest<Subject>(`/admin/subjects/${subjectId}/restore`, { method: 'POST' });
export const createSubject = (payload: {
  class_id: string;
  name: string;
  code: string;
  description?: string;
}) => apiRequest<Subject>('/admin/subjects', { method: 'POST', body: JSON.stringify(payload) });

export const listChapters = (subjectId?: string) =>
  apiRequest<Chapter[]>(subjectId ? `/admin/chapters?subject_id=${subjectId}` : '/admin/chapters');
export const createChapter = (payload: {
  subject_id: string;
  chapter_number: number;
  title: string;
  glimpse: string;
  is_published: boolean;
}) => apiRequest<Chapter>('/admin/chapters', { method: 'POST', body: JSON.stringify(payload) });
export const updateChapter = (chapterId: string, payload: { is_published?: boolean; title?: string; glimpse?: string }) =>
  apiRequest<Chapter>(`/admin/chapters/${chapterId}`, { method: 'PATCH', body: JSON.stringify(payload) });

export const listConcepts = (chapterId?: string) =>
  apiRequest<Concept[]>(chapterId ? `/admin/concepts?chapter_id=${chapterId}` : '/admin/concepts');
export const createConcept = (payload: {
  chapter_id: string;
  order_index: number;
  title: string;
  simple_explanation: string;
  detailed_explanation: string;
  examples?: ConceptExample[];
  formulas_definitions?: ConceptFormula[];
  quick_revision_notes: string;
  syllabus_status: 'active' | 'enrichment' | 'archived';
}) => apiRequest<Concept>('/admin/concepts', { method: 'POST', body: JSON.stringify(payload) });
export const updateConcept = (
  conceptId: string,
  payload: {
    title?: string;
    simple_explanation?: string;
    detailed_explanation?: string;
    quick_revision_notes?: string;
    examples?: ConceptExample[];
    formulas_definitions?: ConceptFormula[];
    syllabus_status?: 'active' | 'enrichment' | 'archived';
    is_active?: boolean;
  },
) => apiRequest<Concept>(`/admin/concepts/${conceptId}`, { method: 'PATCH', body: JSON.stringify(payload) });

export const listMaterials = (chapterId?: string) =>
  apiRequest<LearningMaterial[]>(chapterId ? `/admin/materials?chapter_id=${chapterId}` : '/admin/materials');
export const createMaterial = (payload: {
  chapter_id: string;
  concept_id?: string | null;
  title: string;
  material_type: 'pdf' | 'note' | 'video_link' | 'worksheet';
  content_body?: string;
  storage_path?: string;
  is_published?: boolean;
}) => apiRequest<LearningMaterial>('/admin/materials', { method: 'POST', body: JSON.stringify(payload) });
export const updateMaterial = (materialId: string, payload: { is_published?: boolean }) =>
  apiRequest<LearningMaterial>(`/admin/materials/${materialId}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  });

export const listStudents = () => apiRequest<StudentRecord[]>('/admin/students');
export const createStudent = (payload: {
  email: string;
  full_name: string;
  phone?: string;
  class_id: string;
  academic_year: string;
  education_board: EducationBoard;
  other_board_name?: string | null;
  batch_name?: string;
  roll_number?: string;
  password?: string;
  subject_ids: string[];
  parent?: {
    email: string;
    full_name: string;
    phone: string;
    relationship: 'mother' | 'father' | 'guardian';
    password?: string;
  };
}) => apiRequest<StudentRecord>('/admin/students', { method: 'POST', body: JSON.stringify(payload) });
export const updateStudentStatus = (
  studentId: string,
  payload: { is_active?: boolean; full_name?: string; password?: string; parent_phone?: string },
) =>
  apiRequest<StudentRecord>(`/admin/students/${studentId}`, { method: 'PATCH', body: JSON.stringify(payload) });

export const deleteStudent = (studentId: string) =>
  apiRequest<{ deleted: boolean; student_id: string }>(`/admin/students/${studentId}`, {
    method: 'DELETE',
  });

export const listTeachers = () => apiRequest<TeacherRecord[]>('/admin/teachers');
export const createTeacher = (payload: {
  email: string;
  full_name: string;
  phone?: string;
  employee_code?: string;
  subject_expertise: string[];
  qualification?: string;
  password?: string;
}) => apiRequest<TeacherRecord>('/admin/teachers', { method: 'POST', body: JSON.stringify(payload) });
export const updateTeacher = (
  teacherId: string,
  payload: {
    full_name?: string;
    phone?: string;
    is_active?: boolean;
    employee_code?: string;
    subject_expertise?: string[];
    qualification?: string;
    password?: string;
  },
) =>
  apiRequest<TeacherRecord>(`/admin/teachers/${teacherId}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  });

export const deleteTeacher = (teacherId: string) =>
  apiRequest<{ deleted: boolean; teacher_id: string }>(`/admin/teachers/${teacherId}`, {
    method: 'DELETE',
  });

export const listTeacherAllocations = () =>
  apiRequest<TeacherAllocation[]>('/admin/allocations/teacher-student');
export const createTeacherAllocation = (payload: {
  teacher_id: string;
  student_id: string;
  subject_id: string;
  academic_year: string;
}) =>
  apiRequest<TeacherAllocation>('/admin/allocations/teacher-student', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
export const deactivateTeacherAllocation = (allocationId: string) =>
  apiRequest<void>(`/admin/allocations/teacher-student/${allocationId}`, { method: 'DELETE' });

export const mapStudentSubject = (payload: {
  student_id: string;
  subject_id: string;
  academic_year: string;
}) =>
  apiRequest<StudentSubjectMapping>('/admin/allocations/student-subject', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export interface AdminConceptAnalytics {
  concept_id: string;
  concept_title: string;
  chapter_title: string;
  subject_name: string;
  students_assessed: number;
  avg_accuracy_pct: number | null;
  students_struggling: number;
}

export interface AdminStudentAttention {
  student_id: string;
  student_name: string;
  class_name: string | null;
  weak_concepts_count: number;
  overall_accuracy_pct: number | null;
}

export interface AdminSubjectAnalytics {
  subject_id: string;
  subject_name: string;
  subject_code: string;
  class_name: string | null;
  chapters_count: number;
  concepts_count: number;
  enrolled_students_count: number;
  avg_accuracy_pct: number | null;
}

export interface AdminAnalyticsOverview {
  concept_analytics: AdminConceptAnalytics[];
  students_requiring_attention: AdminStudentAttention[];
  subject_analytics?: AdminSubjectAnalytics[];
}

export const fetchAdminAnalyticsOverview = () =>
  apiRequest<AdminAnalyticsOverview>('/admin/analytics/overview');

export interface AdminStudentAnalytics {
  progress: {
    student_id: string;
    student_name: string;
    overall_accuracy_pct: number | null;
    practice_accuracy_pct: number | null;
    learning_consistency_pct: number | null;
    total_questions_attempted: number;
    min_attempts_required: number;
    subject_performance: {
      subject_id: string;
      subject_name: string;
      attempted_questions: number;
      accuracy_pct: number | null;
      mastered_concepts: number;
      total_core_concepts: number;
    }[];
    chapter_progress: {
      chapter_id: string;
      chapter_title: string;
      subject_name: string;
      total_core_concepts: number;
      mastered_concepts: number;
      student_mastery_pct: number;
      teaching_completed_concepts: number;
      teaching_completion_pct: number;
      is_passed?: boolean;
      chapter_mastery_pct?: number;
    }[];
    test_history: {
      attempt_id: string;
      title: string;
      total_score: number;
      max_score: number;
      accuracy_pct: number;
      status: string;
      submitted_at: string | null;
    }[];
  };
  weak_concepts: {
    weak_concepts: {
      concept_id: string;
      concept_title: string;
      chapter_title: string;
      subject_name: string;
      mastery_status: string;
      recent_accuracy_pct: number;
      attempted_count: number;
    }[];
  };
}

export const fetchAdminStudentAnalytics = (studentId: string) =>
  apiRequest<AdminStudentAnalytics>(`/admin/analytics/students/${studentId}`);

export interface CalendarEvent {
  id: string;
  class_id: string;
  subject_id: string | null;
  event_type: 'exam' | 'holiday' | 'milestone';
  title: string;
  description: string | null;
  event_date: string;
}

export interface WeeklyReportRecord {
  id: string;
  student_id: string;
  student_name: string | null;
  week_start: string;
  week_end: string;
  attendance_pct: number;
  avg_test_score: number;
  practice_accuracy_pct: number;
  whatsapp_sim_status: string;
  summary_json: Record<string, unknown>;
  generated_at: string;
}

export const listCalendarEvents = (classId?: string) =>
  apiRequest<CalendarEvent[]>(classId ? `/admin/calendar?class_id=${classId}` : '/admin/calendar');
export const createCalendarEvent = (payload: {
  class_id: string;
  subject_id?: string | null;
  event_type: 'exam' | 'holiday' | 'milestone';
  title: string;
  event_date: string;
}) => apiRequest<CalendarEvent>('/admin/calendar', { method: 'POST', body: JSON.stringify(payload) });

export const listWeeklyReports = () => apiRequest<WeeklyReportRecord[]>('/admin/reports');
export const generateWeeklyReports = () =>
  apiRequest<WeeklyReportRecord[]>('/admin/reports/generate-weekly', { method: 'POST' });
export const triggerExamReminders = () =>
  apiRequest<{ reminders_dispatched: number }>('/admin/automation/exam-reminders?days_ahead=7', {
    method: 'POST',
  });

export type DoubtStatus = 'open' | 'answered' | 'resolved';
export type DoubtOriginType = 'direct' | 'ai_escalation';

export interface TopicDoubtMessageRecord {
  id: string;
  doubt_id: string;
  sender_user_id: string;
  sender_name: string;
  sender_role: 'student' | 'teacher';
  message_text: string;
  created_at: string;
  is_initial_doubt: boolean;
}

export interface TopicDoubtRecord {
  id: string;
  student_id: string;
  student_name: string;
  student_email: string | null;
  subject_id: string;
  subject_name: string;
  chapter_id: string;
  chapter_title: string;
  concept_id: string;
  concept_title: string;
  doubt_text: string;
  status: DoubtStatus;
  teacher_answer: string | null;
  answered_by_teacher_id: string | null;
  answered_by_teacher_name: string | null;
  assigned_teacher_id: string | null;
  assigned_teacher_name: string | null;
  answered_at: string | null;
  student_read_at: string | null;
  origin_type: DoubtOriginType;
  ai_session_id: string | null;
  ai_session_title: string | null;
  escalated_at: string | null;
  resolved_at: string | null;
  resolved_by_user_id: string | null;
  resolved_by_name: string | null;
  expired_at: string | null;
  is_expired: boolean;
  message_count: number;
  messages: TopicDoubtMessageRecord[];
  created_at: string;
}

export interface AdminDoubtFilters {
  statusFilter?: '' | DoubtStatus;
  originType?: '' | DoubtOriginType;
  visibility?: 'all' | 'active' | 'expired';
  studentQ?: string;
  teacherQ?: string;
}

export const fetchAdminDoubts = (filters: AdminDoubtFilters = {}) => {
  const params = new URLSearchParams();
  if (filters.statusFilter) params.set('status_filter', filters.statusFilter);
  if (filters.originType) params.set('origin_type', filters.originType);
  if (filters.visibility && filters.visibility !== 'all') params.set('visibility', filters.visibility);
  if (filters.studentQ?.trim()) params.set('student_q', filters.studentQ.trim());
  if (filters.teacherQ?.trim()) params.set('teacher_q', filters.teacherQ.trim());
  const qs = params.toString();
  return apiRequest<TopicDoubtRecord[]>(qs ? `/admin/doubts?${qs}` : '/admin/doubts');
};

export const fetchAdminDoubtDetail = (doubtId: string) =>
  apiRequest<TopicDoubtRecord>(`/admin/doubts/${doubtId}`);

export interface AdminAISubjectUsage {
  subject_id: string;
  subject_name: string;
  sessions_count: number;
  messages_count: number;
}

export interface AdminAIChapterUsage {
  chapter_id: string | null;
  chapter_title: string;
  subject_name: string;
  sessions_count: number;
  messages_count: number;
}

export interface AdminAIAnalytics {
  total_sessions: number;
  total_messages: number;
  student_messages: number;
  assistant_messages: number;
  api_errors_count: number;
  quota_failures_count: number;
  error_breakdown: Record<string, number>;
  total_prompt_tokens: number;
  total_candidates_tokens: number;
  total_tokens: number;
  estimated_cost_usd: number;
  usage_by_subject: AdminAISubjectUsage[];
  usage_by_chapter: AdminAIChapterUsage[];
}

export const fetchAdminAIAnalytics = () =>
  apiRequest<AdminAIAnalytics>('/admin/ai-doubt/analytics');

export interface AIQuestionGenerateResult {
  questions_generated: number;
  questions_saved: number;
  model: string;
  token_usage: Record<string, number>;
  items: QuestionRecord[];
}

export const generateAIQuestions = (payload: {
  concept_id: string;
  question_type: 'mcq' | 'numerical' | 'subjective';
  difficulty: 'easy' | 'medium' | 'hard';
  count: number;
  save_to_bank?: boolean;
}) =>
  apiRequest<AIQuestionGenerateResult>('/admin/questions/ai-generate', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export type QuestionSetType = 'weekly' | 'practice' | 'diagnostic' | 'chapter_mastery';
export type QuestionSetStatus = 'draft' | 'published' | 'closed';

export interface QuestionPaperSetRecord {
  id: string;
  teacher_id: string;
  teacher_name?: string | null;
  subject_id: string;
  subject_name?: string | null;
  chapter_id?: string | null;
  chapter_title?: string | null;
  title: string;
  test_type: QuestionSetType;
  is_chapter_mastery: boolean;
  passing_threshold_pct: number;
  total_marks: number;
  duration_minutes: number;
  status: QuestionSetStatus;
  question_count: number;
}

export interface QuestionPaperSetDetail extends QuestionPaperSetRecord {
  questions: QuestionRecord[];
}

export const listAdminTests = (params?: { subjectId?: string; chapterId?: string }) => {
  const qs = new URLSearchParams();
  if (params?.subjectId) qs.set('subject_id', params.subjectId);
  if (params?.chapterId) qs.set('chapter_id', params.chapterId);
  const query = qs.toString();
  return apiRequest<QuestionPaperSetRecord[]>(query ? `/admin/tests?${query}` : '/admin/tests');
};

export const getAdminTestDetail = (testId: string) =>
  apiRequest<QuestionPaperSetDetail>(`/admin/tests/${testId}`);

export const createAdminTest = (payload: {
  subject_id: string;
  chapter_id?: string | null;
  teacher_id?: string | null;
  title: string;
  test_type: QuestionSetType;
  duration_minutes: number;
  status?: QuestionSetStatus;
  questions: { question_id: string; order_index: number; marks: number }[];
}) =>
  apiRequest<QuestionPaperSetRecord>('/admin/tests', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export const autoAssembleAdminTest = (payload: {
  subject_id: string;
  chapter_id?: string | null;
  teacher_id?: string | null;
  title: string;
  test_type: QuestionSetType;
  duration_minutes: number;
  easy_count: number;
  medium_count: number;
  hard_count: number;
  status?: QuestionSetStatus;
}) =>
  apiRequest<QuestionPaperSetDetail>('/admin/tests/auto-assemble', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export const updateAdminTestStatus = (testId: string, status: QuestionSetStatus) =>
  apiRequest<QuestionPaperSetRecord>(`/admin/tests/${testId}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ status }),
  });

export interface AdminAccountRecord {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  created_at: string;
}

export interface AdminSettingsStatus {
  student_ai_configured: boolean;
  student_ai_fallback_configured: boolean;
  student_ai_key_count: number;
  admin_qgen_configured: boolean;
  admin_qgen_fallback_configured: boolean;
  admin_qgen_key_count: number;
  teacher_ai_configured: boolean;
  gmail_otp_configured: boolean;
  gmail_sender_masked: string | null;
  gemini_model: string;
}

export const fetchAdminSettingsStatus = () =>
  apiRequest<AdminSettingsStatus>('/admin/settings/status');

export const listAdminAccounts = () => apiRequest<AdminAccountRecord[]>('/admin/admins');

export const requestAddAdminOtp = (currentAdminPassword: string) =>
  apiRequest<{ sent: boolean; sent_to_masked: string; expires_in_seconds: number }>(
    '/admin/admins/request-otp',
    {
      method: 'POST',
      body: JSON.stringify({ current_admin_password: currentAdminPassword }),
    },
  );

export const createAdminAccount = (payload: {
  current_admin_password: string;
  otp_code: string;
  full_name: string;
  email: string;
  password: string;
}) =>
  apiRequest<AdminAccountRecord>('/admin/admins', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export const requestDeleteAdminOtp = (adminId: string, currentAdminPassword: string) =>
  apiRequest<{ sent: boolean; sent_to_masked: string; expires_in_seconds: number }>(
    `/admin/admins/${adminId}/request-delete-otp`,
    {
      method: 'POST',
      body: JSON.stringify({ current_admin_password: currentAdminPassword }),
    },
  );

export const deleteAdminAccount = (
  adminId: string,
  payload: { current_admin_password: string; otp_code: string },
) =>
  apiRequest<{ deleted: boolean; admin_id: string; email: string }>(
    `/admin/admins/${adminId}/delete`,
    {
      method: 'POST',
      body: JSON.stringify(payload),
    },
  );
