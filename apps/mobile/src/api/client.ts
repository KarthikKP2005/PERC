import * as FileSystem from 'expo-file-system';
import * as Sharing from 'expo-sharing';
import { Linking } from 'react-native';
import { supabase } from '../lib/supabase';

const BASE64_CHARS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';

function uint8ArrayToBase64(bytes: Uint8Array): string {
  let result = '';
  const len = bytes.length;
  for (let i = 0; i < len; i += 3) {
    const a = bytes[i];
    const b = i + 1 < len ? bytes[i + 1] : 0;
    const c = i + 2 < len ? bytes[i + 2] : 0;
    const triplet = (a << 16) | (b << 8) | c;
    result +=
      BASE64_CHARS[(triplet >> 18) & 63] +
      BASE64_CHARS[(triplet >> 12) & 63] +
      (i + 1 < len ? BASE64_CHARS[(triplet >> 6) & 63] : '=') +
      (i + 2 < len ? BASE64_CHARS[triplet & 63] : '=');
  }
  return result;
}

const API_BASE_URL = process.env.EXPO_PUBLIC_API_BASE_URL ?? 'http://10.0.2.2:8000/api/v1';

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

export interface StudentOverview {
  student_name: string;
  class_name: string | null;
  assigned_subjects_count: number;
  available_chapters_count: number;
  weak_concepts_count: number;
  pending_revisions_count: number;
  upcoming_tests_count: number;
}

export interface TeacherOverview {
  teacher_name: string;
  assigned_students_count: number;
  pending_interventions_count: number;
  pending_evaluations_count: number;
  upcoming_examinations: UpcomingExam[];
}

export interface LinkedChildSummary {
  student_id: string;
  full_name: string;
  class_name: string | null;
  attendance_pct: number | null;
  weak_concepts_count: number;
  pending_assignments_count: number;
  latest_weekly_report_date: string | null;
}

export interface ParentOverview {
  parent_name: string;
  children: LinkedChildSummary[];
  upcoming_examinations: UpcomingExam[];
}

export interface SubjectItem {
  id: string;
  class_id: string;
  name: string;
  code: string;
  description: string | null;
}

export interface ChapterItem {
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
  is_unlocked?: boolean;
  is_passed?: boolean;
  best_mastery_pct?: number;
  latest_mastery_pct?: number | null;
  total_attempts?: number;
  passing_threshold_pct?: number;
  latest_attempt_id?: string | null;
  latest_attempt_status?: string | null;
  first_unlocked_at?: string | null;
  passed_at?: string | null;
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

export interface ConceptItem {
  id: string;
  chapter_id: string;
  order_index: number;
  title: string;
  simple_explanation: string;
  detailed_explanation: string;
  examples: ConceptExample[];
  formulas_definitions: (ConceptFormula | string)[];
  quick_revision_notes: string;
  important_points?: string[];
  quick_revision_bullets?: string[];
  common_mistakes?: string[];
  exam_preparation?: string[];
  syllabus_status: 'active' | 'enrichment' | 'archived';
  is_taught: boolean | null;
}

export interface StudentMaterialItem {
  id: string;
  chapter_id: string;
  concept_id: string | null;
  title: string;
  material_type: 'pdf' | 'note' | 'video_link' | 'worksheet';
  storage_path: string | null;
  signed_url: string | null;
  content_body: string | null;
  created_at: string;
}

export interface StudentChapterDetail {
  chapter: ChapterItem;
  subject_name: string;
  concepts: ConceptItem[];
  materials: StudentMaterialItem[];
  mastery?: ChapterItem | null;
}

export interface StudentConceptDetail {
  concept: ConceptItem;
  chapter_id: string;
  chapter_number: number;
  chapter_title: string;
  subject_name: string;
  previous_concept_id: string | null;
  next_concept_id: string | null;
  materials: StudentMaterialItem[];
}

export interface QuestionOptionPublic {
  id: string;
  option_label: string;
  option_text: string;
  order_index: number;
}

export interface QuestionPublic {
  id: string;
  concept_id: string;
  question_type: 'mcq' | 'numerical' | 'subjective';
  difficulty: 'easy' | 'medium' | 'hard';
  prompt: string;
  marks: number;
  options: QuestionOptionPublic[];
}

export interface PracticeFeedback {
  attempt_id: string;
  question_id: string;
  is_correct: boolean | null;
  marks_awarded: number;
  max_marks: number;
  correct_answer_display: string;
  explanation: string;
  concept_accuracy_pct: number | null;
  concept_mastery_status: string;
}

export interface StudentTestSummary {
  id: string;
  subject_id: string;
  subject_name: string;
  chapter_id: string | null;
  chapter_title?: string | null;
  title: string;
  test_type: 'weekly' | 'practice' | 'diagnostic' | 'chapter_mastery';
  is_chapter_mastery?: boolean;
  passing_threshold_pct?: number;
  is_unlocked?: boolean;
  chapter_passed?: boolean | null;
  best_mastery_pct?: number | null;
  total_marks: number;
  duration_minutes: number;
  latest_attempt_id: string | null;
  latest_attempt_status: string | null;
  latest_score: number | null;
  latest_accuracy_pct: number | null;
}

export interface TestAttemptStart {
  attempt_id: string;
  test_id: string | null;
  chapter_id?: string | null;
  is_chapter_mastery?: boolean;
  passing_threshold_pct?: number;
  attempt_number?: number;
  current_chapter_question_count?: number;
  revision_question_count?: number;
  title: string;
  duration_minutes: number;
  total_marks: number;
  started_at: string;
  remaining_seconds: number;
  questions: QuestionPublic[];
}

export interface AnswerEvaluation {
  question_id: string;
  prompt: string;
  question_type: 'mcq' | 'numerical' | 'subjective';
  question_role?: 'current_chapter' | 'revision';
  selected_option_id: string | null;
  answer_text: string | null;
  is_correct: boolean | null;
  marks_awarded: number;
  max_marks: number;
  correct_answer_display: string;
  explanation: string;
  feedback_note: string | null;
}

export interface TestAttemptReview {
  attempt_id: string;
  test_id: string | null;
  chapter_id?: string | null;
  is_chapter_mastery?: boolean;
  passing_threshold_pct?: number;
  chapter_mastery_pct?: number | null;
  chapter_passed?: boolean | null;
  next_chapter_unlocked?: boolean;
  next_chapter_id?: string | null;
  next_chapter_title?: string | null;
  current_chapter_question_count?: number;
  revision_question_count?: number;
  current_chapter_score?: number;
  current_chapter_max_score?: number;
  revision_score?: number;
  revision_max_score?: number;
  title: string;
  status: string;
  started_at: string;
  submitted_at: string | null;
  total_score: number;
  max_score: number;
  accuracy_pct: number;
  answers: AnswerEvaluation[];
}

export interface TeacherQuestionItem {
  id: string;
  concept_id: string;
  concept_title?: string | null;
  chapter_id?: string | null;
  chapter_title?: string | null;
  subject_id?: string | null;
  subject_name?: string | null;
  question_type: 'mcq' | 'numerical' | 'subjective';
  difficulty: 'easy' | 'medium' | 'hard';
  prompt: string;
  marks: number;
}

export interface TeacherTestItem {
  id: string;
  subject_id: string;
  subject_name?: string | null;
  chapter_id: string | null;
  chapter_title?: string | null;
  title: string;
  test_type: string;
  total_marks: number;
  duration_minutes: number;
  status: string;
  question_count: number;
}

export interface TeacherTestDetailItem extends TeacherTestItem {
  questions: TeacherQuestionItem[];
}

export interface TeacherAttemptSummary {
  attempt_id: string;
  test_id: string | null;
  test_title?: string | null;
  chapter_id?: string | null;
  chapter_title?: string | null;
  subject_name?: string | null;
  attempt_mode?: string;
  student_id: string;
  student_name: string;
  status: string;
  total_score: number;
  max_score: number;
  accuracy_pct: number;
  pending_subjective_count: number;
}

export interface ConceptMasteryBreakdown {
  concept_id: string;
  concept_title: string;
  chapter_id: string;
  chapter_title: string;
  subject_id: string;
  subject_name: string;
  syllabus_status: string;
  attempted_count: number;
  correct_count: number;
  incorrect_count: number;
  raw_accuracy_pct: number;
  difficulty_weighted_pct: number;
  recent_accuracy_pct: number;
  consistency_pct: number;
  mastery_score: number;
  avg_time_seconds: number;
  mastery_status: string;
  is_sufficient_data: boolean;
}

export interface SubjectPerformance {
  subject_id: string;
  subject_name: string;
  attempted_questions: number;
  accuracy_pct: number | null;
  mastered_concepts: number;
  total_core_concepts: number;
}

export interface ChapterProgress {
  chapter_id: string;
  chapter_title: string;
  subject_name: string;
  total_core_concepts: number;
  mastered_concepts: number;
  student_mastery_pct: number;
  teaching_completed_concepts: number;
  teaching_completion_pct: number;
  is_unlocked?: boolean;
  is_passed?: boolean;
  chapter_mastery_pct?: number;
}

export interface TestHistoryItem {
  attempt_id: string;
  title: string;
  attempt_mode: string;
  total_score: number;
  max_score: number;
  accuracy_pct: number;
  status: string;
  submitted_at: string | null;
}

export interface RevisionScheduleItem {
  id: string;
  concept_id: string;
  concept_title: string;
  source_type: string;
  scheduled_for: string;
  priority: string;
  status: string;
  recommended_question_ids: string[];
}

export interface StudentProgress {
  student_id: string;
  student_name: string;
  overall_accuracy_pct: number | null;
  practice_accuracy_pct: number | null;
  learning_consistency_pct: number | null;
  total_questions_attempted: number;
  min_attempts_required: number;
  subject_performance: SubjectPerformance[];
  chapter_progress: ChapterProgress[];
  concept_mastery: ConceptMasteryBreakdown[];
  test_history: TestHistoryItem[];
  pending_revisions: RevisionScheduleItem[];
}

export interface IncorrectQuestion {
  question_id: string;
  prompt: string;
  difficulty: string;
  question_type: string;
  explanation: string;
  answered_at: string;
}

export interface RecommendedQuestion {
  id: string;
  concept_id: string;
  prompt: string;
  difficulty: string;
  question_type: string;
}

export interface WeakConceptDetail {
  concept_id: string;
  concept_title: string;
  subject_name: string;
  chapter_title: string;
  metrics: ConceptMasteryBreakdown;
  incorrect_questions: IncorrectQuestion[];
  recommended_questions: RecommendedQuestion[];
  revision_suggestion: string;
  scheduled_revision_date: string | null;
}

export interface CumulativeRevisionQuestion {
  question_id: string;
  concept_id: string;
  concept_title: string;
  chapter_id: string;
  chapter_number: number;
  chapter_title: string;
  subject_id: string;
  subject_name: string;
  prompt: string;
  difficulty: string;
  question_type: string;
  reason: string;
}

export interface WeakConceptsResponse {
  min_attempts_required: number;
  weak_concepts: WeakConceptDetail[];
  insufficient_data_concepts: ConceptMasteryBreakdown[];
  cumulative_revision_questions?: CumulativeRevisionQuestion[];
}

export interface TeacherAttemptAnswerItem {
  question_id: string;
  prompt: string;
  question_type: string;
  max_marks: number;
  selected_option_id: string | null;
  answer_text: string | null;
  is_correct: boolean | null;
  marks_awarded: number;
  feedback_note: string | null;
}

export interface TeacherAttemptDetail {
  attempt_id: string;
  test_id: string;
  test_title: string;
  student_id: string;
  student_name: string;
  status: string;
  total_score: number;
  max_score: number;
  accuracy_pct: number;
  answers: TeacherAttemptAnswerItem[];
}

export interface AttendanceRecord {
  id: string;
  student_id: string;
  attendance_date: string;
  status: 'present' | 'absent' | 'late' | 'excused';
  remarks: string | null;
}

export interface InterventionItem {
  id: string;
  teacher_id: string;
  student_id: string;
  student_name: string;
  trigger_reason: string;
  weak_concept_ids: string[];
  recommended_action: string | null;
  status: string;
  approved_at: string | null;
  created_at: string;
}

export interface TeacherStudentAnalytics {
  progress: StudentProgress;
  weak_concepts: WeakConceptsResponse;
}

export interface TeacherFeedbackItem {
  id: string;
  teacher_name: string | null;
  category: string;
  feedback_text: string;
  created_at: string;
}

export interface ParentChildDetail {
  student_id: string;
  student_name: string;
  class_name: string | null;
  attendance_pct: number | null;
  completed_chapters_count: number;
  total_chapters_count: number;
  strong_concepts: string[];
  weak_concepts: string[];
  test_history: { title: string; total_score: number; max_score: number; accuracy_pct: number; status: string }[];
  pending_assignments: { id: string; title: string; status: string; due_at: string }[];
  teacher_feedback: TeacherFeedbackItem[];
  upcoming_examinations: { id: string; title: string; event_date: string }[];
  subject_performance?: SubjectPerformance[];
  chapter_progress?: ChapterProgress[];
}

export interface ParentAttendanceSummary {
  student_id: string;
  student_name: string;
  total_days: number;
  present_days: number;
  absent_days: number;
  late_days: number;
  attendance_pct: number | null;
  records: AttendanceRecord[];
}

export interface WeeklyReportItem {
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

export interface LearningMaterialItem {
  id: string;
  chapter_id: string;
  concept_id: string | null;
  title: string;
  material_type: 'pdf' | 'note' | 'video_link' | 'worksheet';
  content_body: string | null;
}

export interface TeacherAssignedStudent {
  student_id: string;
  full_name: string;
  email: string;
  class_id: string | null;
  class_name: string | null;
  education_board?: string;
  other_board_name?: string | null;
  board_display?: string;
  batch_name: string | null;
  subject_id: string;
  subject_name: string;
  parent_name?: string | null;
  parent_phone?: string | null;
}

export interface TeacherAcademicBundle {
  subjects: SubjectItem[];
  chapters: ChapterItem[];
  concepts: ConceptItem[];
  materials: LearningMaterialItem[];
}

export interface StudentAcademicBundle {
  subjects: SubjectItem[];
  chapters: ChapterItem[];
}

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

async function apiRequest<T>(path: string, init?: RequestInit, timeoutMs = 25000): Promise<T> {
  if (!supabase) {
    throw new Error('Supabase environment variables are not configured.');
  }

  const {
    data: { session },
  } = await supabase.auth.getSession();

  if (!session?.access_token) {
    throw new Error('Authentication session not found. Please sign in.');
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      signal: init?.signal ?? controller.signal,
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${session.access_token}`,
        ...(init?.headers ?? {}),
      },
    });
  } catch (err) {
    if (err instanceof Error && err.name === 'AbortError') {
      throw new Error('Request timed out. Verify your network connection and backend server.');
    }
    throw new Error('Network error: Unable to reach the PERC server.');
  } finally {
    clearTimeout(timer);
  }

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(body?.detail ?? `Request failed with status ${response.status}`, response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

export const fetchCurrentSession = () => apiRequest<UserSession>('/auth/me');
export const fetchStudentOverview = () => apiRequest<StudentOverview>('/student/overview');
export const fetchTeacherOverview = () => apiRequest<TeacherOverview>('/teacher/overview');
export const fetchParentOverview = () => apiRequest<ParentOverview>('/parent/overview');

export const fetchTeacherStudents = () => apiRequest<TeacherAssignedStudent[]>('/teacher/students');
export const fetchTeacherAcademic = () => apiRequest<TeacherAcademicBundle>('/teacher/academic');
export const toggleConceptTeachingStatus = (
  conceptId: string,
  classId: string,
  isCompleted: boolean,
) =>
  apiRequest<{ is_completed: boolean }>(`/teacher/concepts/${conceptId}/teaching-status`, {
    method: 'POST',
    body: JSON.stringify({ class_id: classId, is_completed: isCompleted }),
  });

export const uploadTeacherMaterial = (payload: {
  chapter_id: string;
  title: string;
  material_type: 'note' | 'pdf' | 'video_link' | 'worksheet';
  content_body?: string;
}) =>
  apiRequest<LearningMaterialItem>('/teacher/materials', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export const fetchStudentAcademic = () => apiRequest<StudentAcademicBundle>('/student/academic');
export const fetchStudentChapterDetail = (chapterId: string) =>
  apiRequest<StudentChapterDetail>(`/student/chapters/${chapterId}`);
export const fetchStudentConceptDetail = (conceptId: string) =>
  apiRequest<StudentConceptDetail>(`/student/concepts/${conceptId}`);

export const fetchPracticeQuestions = (conceptId: string, difficulty?: string) =>
  apiRequest<QuestionPublic[]>(
    difficulty && difficulty !== 'all'
      ? `/student/practice/concepts/${conceptId}?difficulty=${difficulty}`
      : `/student/practice/concepts/${conceptId}`,
  );

export const submitPracticeAnswer = (payload: {
  question_id: string;
  selected_option_id?: string | null;
  answer_text?: string | null;
  time_taken_seconds: number;
}) =>
  apiRequest<PracticeFeedback>('/student/practice/submit', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export const fetchStudentTests = () => apiRequest<StudentTestSummary[]>('/student/tests');
export const startChapterAssessment = (chapterId: string) =>
  apiRequest<TestAttemptStart>(`/student/chapters/${chapterId}/assessment/start`, { method: 'POST' });
export const startWeeklyTest = (testId: string) =>
  apiRequest<TestAttemptStart>(`/student/tests/${testId}/start`, { method: 'POST' });
export const submitWeeklyTest = (
  attemptId: string,
  answers: {
    question_id: string;
    selected_option_id?: string | null;
    answer_text?: string | null;
    time_taken_seconds: number;
  }[],
) =>
  apiRequest<TestAttemptReview>(`/student/tests/attempts/${attemptId}/submit`, {
    method: 'POST',
    body: JSON.stringify({ answers }),
  });
export const fetchTestAttemptReview = (attemptId: string) =>
  apiRequest<TestAttemptReview>(`/student/tests/attempts/${attemptId}`);

export const fetchTeacherQuestions = (subjectId?: string) =>
  apiRequest<TeacherQuestionItem[]>(
    subjectId ? `/teacher/questions?subject_id=${subjectId}` : '/teacher/questions',
  );
export const createTeacherQuestion = (payload: {
  concept_id: string;
  question_type: 'mcq' | 'numerical' | 'subjective';
  difficulty: 'easy' | 'medium' | 'hard';
  prompt: string;
  correct_answer?: Record<string, unknown>;
  numeric_tolerance?: number;
  explanation?: string;
  marks?: number;
  options?: { option_label: string; option_text: string; is_correct: boolean; order_index: number }[];
}) =>
  apiRequest<TeacherQuestionItem>('/teacher/questions', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
export const fetchTeacherTests = () => apiRequest<TeacherTestItem[]>('/teacher/tests');
export const fetchTeacherTestDetail = (testId: string) =>
  apiRequest<TeacherTestDetailItem>(`/teacher/tests/${testId}`);
export const createTeacherTest = (payload: {
  subject_id: string;
  chapter_id?: string | null;
  title: string;
  test_type?: 'weekly' | 'practice' | 'diagnostic' | 'chapter_mastery';
  duration_minutes: number;
  status?: 'draft' | 'published';
  questions: { question_id: string; order_index: number; marks: number }[];
}) =>
  apiRequest<TeacherTestItem>('/teacher/tests', {
    method: 'POST',
    body: JSON.stringify({
      test_type: 'weekly',
      status: 'published',
      ...payload,
    }),
  });
export const autoAssembleTeacherTest = (payload: {
  subject_id: string;
  chapter_id?: string | null;
  title: string;
  test_type?: 'weekly' | 'practice' | 'diagnostic' | 'chapter_mastery';
  duration_minutes: number;
  easy_count: number;
  medium_count: number;
  hard_count: number;
  status?: 'draft' | 'published';
}) =>
  apiRequest<TeacherTestDetailItem>('/teacher/tests/auto-assemble', {
    method: 'POST',
    body: JSON.stringify({
      test_type: 'weekly',
      status: 'published',
      ...payload,
    }),
  });
export const updateTeacherTestStatus = (testId: string, status: 'draft' | 'published' | 'closed') =>
  apiRequest<TeacherTestItem>(`/teacher/tests/${testId}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ status }),
  });
export const fetchTeacherTestAttempts = (testId: string) =>
  apiRequest<TeacherAttemptSummary[]>(`/teacher/tests/${testId}/attempts`);
export const fetchTeacherPendingGradingAttempts = () =>
  apiRequest<TeacherAttemptSummary[]>('/teacher/attempts/pending-grading');

export const fetchStudentProgress = () =>
  apiRequest<StudentProgress>('/student/analytics/progress');
export const fetchStudentWeakConcepts = () =>
  apiRequest<WeakConceptsResponse>('/student/analytics/weak-concepts');
export const completeRevisionItem = (revisionId: string) =>
  apiRequest<RevisionScheduleItem>(`/student/revisions/${revisionId}/complete`, {
    method: 'POST',
  });

export const fetchTeacherAttemptDetail = (attemptId: string) =>
  apiRequest<TeacherAttemptDetail>(`/teacher/attempts/${attemptId}`);
export const evaluateSubjectiveAttempt = (
  attemptId: string,
  grades: { question_id: string; marks_awarded: number; is_correct: boolean; feedback_note?: string }[],
) =>
  apiRequest<TestAttemptReview>(`/teacher/attempts/${attemptId}/evaluate`, {
    method: 'POST',
    body: JSON.stringify({ grades }),
  });

export const recordTeacherAttendance = (payload: {
  attendance_date: string;
  subject_id?: string | null;
  records: { student_id: string; status: 'present' | 'absent' | 'late' | 'excused'; remarks?: string }[];
}) =>
  apiRequest<AttendanceRecord[]>('/teacher/attendance', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export const fetchTeacherStudentAttendance = (studentId: string) =>
  apiRequest<AttendanceRecord[]>(`/teacher/attendance/${studentId}`);
export const fetchTeacherStudentAnalytics = (studentId: string) =>
  apiRequest<TeacherStudentAnalytics>(`/teacher/analytics/students/${studentId}`);
export const postTeacherFeedback = (payload: {
  student_id: string;
  category: 'academic' | 'attendance' | 'intervention' | 'praise';
  feedback_text: string;
  requires_parent_visibility: boolean;
}) =>
  apiRequest<TeacherFeedbackItem>('/teacher/feedback', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export const fetchTeacherInterventions = () =>
  apiRequest<InterventionItem[]>('/teacher/interventions');
export const reviewTeacherIntervention = (
  interventionId: string,
  action: 'approve' | 'resolve' | 'dismiss',
  recommendedAction?: string,
) =>
  apiRequest<InterventionItem>(`/teacher/interventions/${interventionId}/review`, {
    method: 'POST',
    body: JSON.stringify({
      action,
      recommended_action: recommendedAction,
      notify_parent: true,
    }),
  });
export const generateTeacherStudentReport = (
  studentId: string,
  payload?: { teacher_feedback?: string; concepts_taught?: string[] },
) =>
  apiRequest<WeeklyReportItem>(`/teacher/reports/generate/${studentId}`, {
    method: 'POST',
    body: payload ? JSON.stringify(payload) : undefined,
  });

export interface SharedPdfReportResult {
  fileUri: string;
  fileName: string;
  sizeBytes: number;
  shared: boolean;
}

export function formatWhatsAppDigits(rawPhone?: string | null): string | null {
  if (!rawPhone) return null;
  const digits = rawPhone.replace(/\D/g, '');
  if (digits.length < 10) return null;
  if (digits.length === 10) return `91${digits}`;
  return digits;
}

export async function openWhatsAppChatForPhone(rawPhone: string): Promise<boolean> {
  const digits = formatWhatsAppDigits(rawPhone);
  if (!digits) return false;
  const appUrl = `whatsapp://send?phone=${digits}`;
  const webUrl = `https://wa.me/${digits}`;
  const canApp = await Linking.canOpenURL(appUrl).catch(() => false);
  if (canApp) {
    await Linking.openURL(appUrl);
    return true;
  }
  await Linking.openURL(webUrl);
  return true;
}

export async function attachLocalPdfToShareSheet(fileUri: string, studentName: string): Promise<boolean> {
  const canShare = await Sharing.isAvailableAsync();
  if (!canShare) return false;
  await Sharing.shareAsync(fileUri, {
    mimeType: 'application/pdf',
    dialogTitle: `Share ${studentName}'s PERC Weekly Report PDF`,
    UTI: 'com.adobe.pdf',
  });
  return true;
}

export const shareTeacherWeeklyReportPdf = async (
  studentId: string,
  studentName: string,
  payload?: { teacher_feedback?: string; concepts_taught?: string[] },
  options?: { autoShare?: boolean },
): Promise<SharedPdfReportResult> => {
  const sessionRes = supabase ? await supabase.auth.getSession() : { data: { session: null } };
  const token = sessionRes.data.session?.access_token;
  if (!token) {
    throw new Error('Authentication session not found. Please sign in again.');
  }

  const res = await fetch(`${API_BASE_URL}/teacher/reports/pdf/${studentId}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(payload ?? {}),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(body?.detail ?? `Unable to generate PDF report (${res.status}).`);
  }

  const buffer = await res.arrayBuffer();
  const bytes = new Uint8Array(buffer);
  if (bytes.byteLength < 10) {
    throw new Error('Generated PDF file appears empty.');
  }

  // Verify the server returned actual PDF bytes (%PDF-)
  const header = String.fromCharCode(bytes[0], bytes[1], bytes[2], bytes[3], bytes[4]);
  if (header !== '%PDF-') {
    throw new Error('Server did not return a valid PDF document.');
  }

  const safeStudent = studentName.replace(/[^a-zA-Z0-9_-]+/g, '_').replace(/^_+|_+$/g, '') || 'Student';
  const todayStr = new Date().toISOString().slice(0, 10);
  const fileName = `PERC_Weekly_Report_${safeStudent}_${todayStr}.pdf`;
  const targetDir = FileSystem.cacheDirectory ?? FileSystem.documentDirectory;
  if (!targetDir) {
    throw new Error('Device storage directory is unavailable for saving the PDF.');
  }

  const fileUri = `${targetDir}${fileName}`;
  await FileSystem.writeAsStringAsync(fileUri, uint8ArrayToBase64(bytes), {
    encoding: FileSystem.EncodingType.Base64,
  });

  let shared = false;
  if (options?.autoShare !== false) {
    shared = await attachLocalPdfToShareSheet(fileUri, studentName);
  }

  return {
    fileUri,
    fileName,
    sizeBytes: bytes.byteLength,
    shared,
  };
};

export const assignTeacherTestToStudents = (
  testId: string,
  payload: { student_ids: string[]; due_days?: number; note?: string },
) =>
  apiRequest<{ test_id: string; assigned_count: number }>(
    `/teacher/tests/${testId}/assign-students`,
    {
      method: 'POST',
      body: JSON.stringify(payload),
    },
  );

export const fetchParentChildProgress = (studentId: string) =>
  apiRequest<ParentChildDetail>(`/parent/children/${studentId}/progress`);
export const fetchParentChildAttendance = (studentId: string) =>
  apiRequest<ParentAttendanceSummary>(`/parent/children/${studentId}/attendance`);
export const fetchParentChildReports = (studentId: string) =>
  apiRequest<WeeklyReportItem[]>(`/parent/children/${studentId}/reports`);

export interface NotificationItem {
  id: string;
  type: string;
  title: string;
  body: string;
  channel: string;
  payload: Record<string, unknown>;
  is_read: boolean;
  sent_at: string | null;
  created_at: string;
}

export type DoubtStatus = 'open' | 'answered' | 'resolved';
export type DoubtOriginType = 'direct' | 'ai_escalation';

export interface TopicDoubtMessageItem {
  id: string;
  doubt_id: string;
  sender_user_id: string;
  sender_name: string;
  sender_role: 'student' | 'teacher';
  message_text: string;
  created_at: string;
  is_initial_doubt: boolean;
}

export interface TopicDoubtItem {
  id: string;
  student_id: string;
  student_name: string;
  student_email?: string | null;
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
  assigned_teacher_id?: string | null;
  assigned_teacher_name?: string | null;
  answered_at: string | null;
  student_read_at: string | null;
  origin_type?: DoubtOriginType;
  ai_session_id?: string | null;
  ai_session_title?: string | null;
  escalated_at?: string | null;
  resolved_at?: string | null;
  resolved_by_name?: string | null;
  is_expired?: boolean;
  message_count?: number;
  messages?: TopicDoubtMessageItem[];
  created_at: string;
}

export const fetchMyNotifications = () => apiRequest<NotificationItem[]>('/notifications');
export const markNotificationRead = (notificationId: string) =>
  apiRequest<NotificationItem>(`/notifications/${notificationId}/read`, { method: 'POST' });

export const sendTeacherReminder = (payload: {
  student_id: string;
  title: string;
  message: string;
  concept_id?: string;
  notify_parent?: boolean;
}) =>
  apiRequest<NotificationItem>('/teacher/reminders', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export const createStudentDoubt = (payload: { concept_id: string; doubt_text: string }) =>
  apiRequest<TopicDoubtItem>('/student/doubts', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export const fetchStudentDoubts = (conceptId?: string) =>
  apiRequest<TopicDoubtItem[]>(
    conceptId ? `/student/doubts?concept_id=${conceptId}` : '/student/doubts',
  );

export const fetchStudentDoubtDetail = (doubtId: string) =>
  apiRequest<TopicDoubtItem>(`/student/doubts/${doubtId}`);

export const sendStudentDoubtMessage = (doubtId: string, messageText: string) =>
  apiRequest<TopicDoubtItem>(`/student/doubts/${doubtId}/messages`, {
    method: 'POST',
    body: JSON.stringify({ message_text: messageText }),
  });

export const markStudentDoubtRead = (doubtId: string) =>
  apiRequest<TopicDoubtItem>(`/student/doubts/${doubtId}/read`, { method: 'POST' });

export const fetchTeacherDoubts = (statusFilter?: DoubtStatus) =>
  apiRequest<TopicDoubtItem[]>(
    statusFilter ? `/teacher/doubts?status_filter=${statusFilter}` : '/teacher/doubts',
  );

export const fetchTeacherDoubtDetail = (doubtId: string) =>
  apiRequest<TopicDoubtItem>(`/teacher/doubts/${doubtId}`);

export const answerTeacherDoubt = (doubtId: string, answerText: string, markResolved = false) =>
  apiRequest<TopicDoubtItem>(`/teacher/doubts/${doubtId}/answer`, {
    method: 'POST',
    body: JSON.stringify({ answer_text: answerText, mark_resolved: markResolved }),
  });

export const sendTeacherDoubtMessage = (doubtId: string, messageText: string) =>
  apiRequest<TopicDoubtItem>(`/teacher/doubts/${doubtId}/messages`, {
    method: 'POST',
    body: JSON.stringify({ message_text: messageText }),
  });

export const resolveTeacherDoubt = (doubtId: string) =>
  apiRequest<TopicDoubtItem>(`/teacher/doubts/${doubtId}/resolve`, { method: 'POST' });

export interface AIDoubtMessageItem {
  id: string;
  session_id: string;
  role: 'student' | 'assistant' | 'system';
  message: string;
  model: string | null;
  token_usage: Record<string, number>;
  status: string;
  error_category: string | null;
  created_at: string;
}

export interface AIDoubtSessionSummary {
  id: string;
  title: string;
  subject_id: string;
  subject_name: string;
  chapter_id: string | null;
  chapter_title: string | null;
  concept_id: string | null;
  concept_title: string | null;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface AIDoubtSessionDetail {
  session: AIDoubtSessionSummary;
  messages: AIDoubtMessageItem[];
  suggested_prompts: string[];
}

export interface AIDoubtSendMessageResponse {
  session_id: string;
  session_title: string;
  student_message: AIDoubtMessageItem;
  assistant_message: AIDoubtMessageItem;
  rate_limit_remaining: number;
}

export const createAIDoubtSession = (payload: {
  subject_id: string;
  chapter_id?: string | null;
  concept_id?: string | null;
  title?: string;
}) =>
  apiRequest<AIDoubtSessionDetail>('/student/ai-doubt/sessions', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export const listAIDoubtSessions = () =>
  apiRequest<AIDoubtSessionSummary[]>('/student/ai-doubt/sessions');

export const getAIDoubtSession = (sessionId: string) =>
  apiRequest<AIDoubtSessionDetail>(`/student/ai-doubt/sessions/${sessionId}`);

export const sendAIDoubtMessage = (sessionId: string, message: string) =>
  apiRequest<AIDoubtSendMessageResponse>(
    `/student/ai-doubt/sessions/${sessionId}/messages`,
    {
      method: 'POST',
      body: JSON.stringify({ message }),
    },
    35000,
  );

export const deleteAIDoubtSession = (sessionId: string) =>
  apiRequest<void>(`/student/ai-doubt/sessions/${sessionId}`, { method: 'DELETE' });

export const escalateAIDoubtToTeacher = (
  sessionId: string,
  payload: { concept_id?: string | null; doubt_text: string },
) =>
  apiRequest<TopicDoubtItem>(`/student/ai-doubt/sessions/${sessionId}/escalate`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });
