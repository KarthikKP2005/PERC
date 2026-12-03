import { supabase } from '../lib/supabase';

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
  is_published: boolean;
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
  batch_name: string | null;
  subject_id: string;
  subject_name: string;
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
