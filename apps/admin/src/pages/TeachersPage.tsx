import { FormEvent, useCallback, useEffect, useState } from 'react';
import {
  createTeacher,
  createTeacherAllocation,
  deactivateTeacherAllocation,
  deleteTeacher,
  listStudents,
  listSubjects,
  listTeacherAllocations,
  listTeachers,
  updateTeacher,
  type StudentRecord,
  type Subject,
  type TeacherAllocation,
  type TeacherRecord,
} from '../api/client';
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews';

type TeacherSubTab = 'registration' | 'allocation' | 'assigned';

export function TeachersPage() {
  const [tab, setTab] = useState<TeacherSubTab>('registration');
  const [teachers, setTeachers] = useState<TeacherRecord[]>([]);
  const [students, setStudents] = useState<StudentRecord[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [allocations, setAllocations] = useState<TeacherAllocation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [employeeCode, setEmployeeCode] = useState('');
  const [expertise, setExpertise] = useState('');

  const [editingTeacher, setEditingTeacher] = useState<TeacherRecord | null>(null);
  const [editName, setEditName] = useState('');
  const [editPassword, setEditPassword] = useState('');
  const [editShowPassword, setEditShowPassword] = useState(false);
  const [editEmpCode, setEditEmpCode] = useState('');
  const [savingEdit, setSavingEdit] = useState(false);

  const [deletingTeacher, setDeletingTeacher] = useState<TeacherRecord | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);

  const [allocTeacherId, setAllocTeacherId] = useState('');
  const [allocStudentId, setAllocStudentId] = useState('');
  const [allocSubjectId, setAllocSubjectId] = useState('');

  // Quick-assign inside "Teachers Assigned" tab
  const [quickAddTeacherId, setQuickAddTeacherId] = useState<string | null>(null);
  const [quickStudentId, setQuickStudentId] = useState('');
  const [quickSubjectId, setQuickSubjectId] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [tList, sList, subjList, aList] = await Promise.all([
        listTeachers(),
        listStudents(),
        listSubjects(),
        listTeacherAllocations(),
      ]);
      setTeachers(tList);
      setStudents(sList);
      setSubjects(subjList);
      setAllocations(aList);
      const nextTeacherId = allocTeacherId || tList[0]?.teacher_id || '';
      const nextStudentId = allocStudentId || sList[0]?.student_id || '';
      const selectedStudent = sList.find((s) => s.student_id === nextStudentId);
      const eligibleSubjs = selectedStudent?.class_id
        ? subjList.filter((sub) => sub.class_id === selectedStudent.class_id)
        : subjList;
      if (!allocTeacherId && nextTeacherId) setAllocTeacherId(nextTeacherId);
      if (!allocStudentId && nextStudentId) setAllocStudentId(nextStudentId);
      if (!allocSubjectId || !eligibleSubjs.some((sub) => sub.id === allocSubjectId)) {
        setAllocSubjectId(eligibleSubjs[0]?.id ?? '');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load teachers.');
    } finally {
      setLoading(false);
    }
  }, [allocTeacherId, allocStudentId, allocSubjectId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleRegisterTeacher = async (e: FormEvent) => {
    e.preventDefault();
    if (!fullName.trim() || !email.includes('@')) {
      setError('Teacher name and valid email are required.');
      return;
    }
    if (password && password.length < 8) {
      setError('Initial password must be at least 8 characters.');
      return;
    }
    try {
      setError(null);
      setNotice(null);
      await createTeacher({
        full_name: fullName.trim(),
        email: email.trim(),
        password: password || undefined,
        employee_code: employeeCode.trim() || undefined,
        subject_expertise: expertise
          .split(',')
          .map((item) => item.trim())
          .filter(Boolean),
      });
      setFullName('');
      setEmail('');
      setPassword('');
      setEmployeeCode('');
      setExpertise('');
      setNotice('Teacher registered successfully.');
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to register teacher.');
    }
  };

  const openEditTeacher = (t: TeacherRecord) => {
    setEditingTeacher(t);
    setEditName(t.full_name);
    setEditEmpCode(t.employee_code ?? '');
    setEditPassword('');
    setEditShowPassword(false);
    setError(null);
    setNotice(null);
  };

  const handleSaveTeacherEdit = async (e: FormEvent) => {
    e.preventDefault();
    if (!editingTeacher) return;
    if (editName.trim().length < 2) {
      setError('Teacher name must be at least 2 characters.');
      return;
    }
    if (editPassword && editPassword.length < 8) {
      setError('New password must be at least 8 characters.');
      return;
    }
    setSavingEdit(true);
    setError(null);
    try {
      await updateTeacher(editingTeacher.teacher_id, {
        full_name: editName.trim(),
        employee_code: editEmpCode.trim() || undefined,
        password: editPassword || undefined,
      });
      setEditingTeacher(null);
      setEditPassword('');
      setNotice(
        editPassword
          ? 'Teacher name and password updated successfully.'
          : 'Teacher details updated successfully.',
      );
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update teacher.');
    } finally {
      setSavingEdit(false);
    }
  };

  const handleConfirmDeleteTeacher = async () => {
    if (!deletingTeacher) return;
    setIsDeleting(true);
    setError(null);
    setNotice(null);
    try {
      await deleteTeacher(deletingTeacher.teacher_id);
      const removedName = deletingTeacher.full_name;
      setDeletingTeacher(null);
      setNotice(`Permanently removed teacher account: ${removedName}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to remove teacher account.');
      setDeletingTeacher(null);
    } finally {
      setIsDeleting(false);
    }
  };

  const handleAllocate = async (e: FormEvent) => {
    e.preventDefault();
    if (!allocTeacherId || !allocStudentId || !allocSubjectId) {
      setError('Select teacher, student, and subject to allocate.');
      return;
    }
    const stu = students.find((s) => s.student_id === allocStudentId);
    try {
      setError(null);
      setNotice(null);
      await createTeacherAllocation({
        teacher_id: allocTeacherId,
        student_id: allocStudentId,
        subject_id: allocSubjectId,
        academic_year: stu?.academic_year ?? '2026-2027',
      });
      setNotice('Teacher assigned to student successfully.');
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to create allocation.');
    }
  };

  const handleQuickAddStudent = async (teacherId: string) => {
    if (!quickStudentId || !quickSubjectId) {
      setError('Select both student and subject.');
      return;
    }
    const stu = students.find((s) => s.student_id === quickStudentId);
    try {
      setError(null);
      await createTeacherAllocation({
        teacher_id: teacherId,
        student_id: quickStudentId,
        subject_id: quickSubjectId,
        academic_year: stu?.academic_year ?? '2026-2027',
      });
      setQuickAddTeacherId(null);
      setNotice('Student added under teacher successfully.');
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to assign student.');
    }
  };

  const handleChangeSubject = async (alloc: TeacherAllocation, newSubjectId: string) => {
    if (!newSubjectId || newSubjectId === alloc.subject_id) return;
    const stu = students.find((s) => s.student_id === alloc.student_id);
    try {
      setError(null);
      await deactivateTeacherAllocation(alloc.id);
      await createTeacherAllocation({
        teacher_id: alloc.teacher_id,
        student_id: alloc.student_id,
        subject_id: newSubjectId,
        academic_year: stu?.academic_year ?? alloc.academic_year ?? '2026-2027',
      });
      setNotice('Assigned subject updated.');
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to change subject.');
    }
  };

  if (loading && teachers.length === 0) return <LoadingState message="Loading teachers..." />;

  const activeAllocations = allocations.filter((a) => a.is_active);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Teacher Management</h2>
          <p className="text-sm text-slate-500">
            Organize teacher registration, allocations, and assigned student rosters.
          </p>
        </div>

        {/* Sub-dashboard switcher */}
        <div className="inline-flex rounded-xl border border-slate-200 bg-white p-1 shadow-sm">
          {(
            [
              { key: 'registration', label: `Registration (${teachers.length})` },
              { key: 'allocation', label: `Allocation (${activeAllocations.length})` },
              { key: 'assigned', label: 'Teachers Assigned' },
            ] as { key: TeacherSubTab; label: string }[]
          ).map((t) => (
            <button
              key={t.key}
              type="button"
              onClick={() => setTab(t.key)}
              className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                tab === t.key
                  ? 'bg-slate-900 text-white shadow-sm'
                  : 'text-slate-600 hover:bg-slate-50'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      {error && <ErrorState message={error} onRetry={() => void load()} />}
      {notice && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-semibold text-emerald-800">
          {notice}
        </div>
      )}

      {tab === 'registration' && (
        <div className="space-y-6">
          <form
            onSubmit={(e) => void handleRegisterTeacher(e)}
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3"
          >
            <h3 className="text-sm font-semibold text-slate-900">Register New Teacher</h3>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <input
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Full Name"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                required
              />
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="teacher@perc.edu"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                required
              />
              <div className="flex gap-1.5">
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Initial Password (min 8 chars)"
                  className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  autoComplete="new-password"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  className="rounded-lg border border-slate-300 px-2.5 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                >
                  {showPassword ? 'Hide' : 'Show'}
                </button>
              </div>
              <input
                value={employeeCode}
                onChange={(e) => setEmployeeCode(e.target.value)}
                placeholder="Emp Code (T101)"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                value={expertise}
                onChange={(e) => setExpertise(e.target.value)}
                placeholder="Expertise (e.g., Mathematics, Science)"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm sm:col-span-2"
              />
            </div>
            <button
              type="submit"
              className="rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700"
            >
              Register Teacher
            </button>
          </form>

          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="mb-3 text-sm font-semibold text-slate-900">
              Registered Teachers ({teachers.length})
            </h3>
            {teachers.length === 0 ? (
              <EmptyState
                title="No teachers registered yet"
                description="Register a teacher using the form above."
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="px-3 py-2.5">Teacher</th>
                      <th className="px-3 py-2.5">Code & Expertise</th>
                      <th className="px-3 py-2.5">Status</th>
                      <th className="px-3 py-2.5 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {teachers.map((t) => (
                      <tr key={t.teacher_id}>
                        <td className="px-3 py-2.5">
                          <p className="font-semibold text-slate-800">{t.full_name}</p>
                          <p className="text-xs text-slate-500">{t.email}</p>
                        </td>
                        <td className="px-3 py-2.5 text-xs text-slate-600">
                          <div>{t.employee_code || 'No code'}</div>
                          <div className="text-[11px] text-slate-400">
                            {t.subject_expertise.join(', ') || 'General'}
                          </div>
                        </td>
                        <td className="px-3 py-2.5">
                          <button
                            type="button"
                            onClick={() =>
                              void updateTeacher(t.teacher_id, { is_active: !t.is_active }).then(load)
                            }
                            className={`rounded-full px-2.5 py-1 text-xs font-semibold ${
                              t.is_active
                                ? 'bg-emerald-100 text-emerald-700'
                                : 'bg-rose-100 text-rose-700'
                            }`}
                          >
                            {t.is_active ? 'Active' : 'Inactive'}
                          </button>
                        </td>
                        <td className="px-3 py-2.5 text-right">
                          <div className="inline-flex items-center justify-end gap-1.5">
                            <button
                              type="button"
                              onClick={() => openEditTeacher(t)}
                              className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                            >
                              Edit / Password
                            </button>
                            <button
                              type="button"
                              onClick={() => {
                                setError(null);
                                setNotice(null);
                                setDeletingTeacher(t);
                              }}
                              className="rounded-md border border-rose-200 px-2.5 py-1 text-xs font-semibold text-rose-700 hover:bg-rose-50"
                            >
                              Remove
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>
      )}

      {tab === 'allocation' && (
        <div className="space-y-6">
          <form
            onSubmit={(e) => void handleAllocate(e)}
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3"
          >
            <h3 className="text-sm font-semibold text-slate-900">Allocate Teacher to Student</h3>
            <div className="grid gap-3 sm:grid-cols-3">
              <select
                value={allocTeacherId}
                onChange={(e) => setAllocTeacherId(e.target.value)}
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {teachers.map((t) => (
                  <option key={t.teacher_id} value={t.teacher_id}>
                    {t.full_name} ({t.subject_expertise.join(', ') || 'General'})
                  </option>
                ))}
              </select>
              <select
                value={allocStudentId}
                onChange={(e) => {
                  const nextStuId = e.target.value;
                  setAllocStudentId(nextStuId);
                  const stu = students.find((s) => s.student_id === nextStuId);
                  const eligible = stu?.class_id
                    ? subjects.filter((sub) => sub.class_id === stu.class_id)
                    : subjects;
                  if (!eligible.some((sub) => sub.id === allocSubjectId)) {
                    setAllocSubjectId(eligible[0]?.id ?? '');
                  }
                }}
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {students.map((s) => (
                  <option key={s.student_id} value={s.student_id}>
                    {s.full_name} ({s.class_name ?? 'No class'})
                  </option>
                ))}
              </select>
              <select
                value={allocSubjectId}
                onChange={(e) => setAllocSubjectId(e.target.value)}
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {(() => {
                  const stu = students.find((s) => s.student_id === allocStudentId);
                  const eligible = stu?.class_id
                    ? subjects.filter((sub) => sub.class_id === stu.class_id)
                    : subjects;
                  if (eligible.length === 0) {
                    return <option value="">No subjects in selected student's class</option>;
                  }
                  return eligible.map((sub) => (
                    <option key={sub.id} value={sub.id}>
                      {sub.name} ({sub.code})
                    </option>
                  ));
                })()}
              </select>
            </div>
            <button
              type="submit"
              className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
            >
              Assign Teacher
            </button>
          </form>

          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="mb-3 text-sm font-semibold text-slate-900">
              All Allocations ({allocations.length})
            </h3>
            {allocations.length === 0 ? (
              <EmptyState
                title="No teacher allocations yet"
                description="Assign teachers to students and subjects above."
              />
            ) : (
              <ul className="divide-y divide-slate-100">
                {allocations.map((a) => (
                  <li key={a.id} className="flex items-center justify-between py-3 text-sm">
                    <div>
                      <p className="font-medium text-slate-800">
                        {a.teacher_name} → {a.student_name}
                      </p>
                      <p className="text-xs text-slate-500">
                        {a.subject_name} • {a.academic_year}
                      </p>
                    </div>
                    {a.is_active ? (
                      <button
                        type="button"
                        onClick={() => void deactivateTeacherAllocation(a.id).then(load)}
                        className="rounded-md border border-rose-200 px-3 py-1 text-xs font-medium text-rose-700 hover:bg-rose-50"
                      >
                        Deactivate
                      </button>
                    ) : (
                      <span className="text-xs text-slate-400">Inactive</span>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      )}

      {tab === 'assigned' && (
        <div className="space-y-4">
          {teachers.length === 0 ? (
            <EmptyState
              title="No teachers available"
              description="Register teachers first in the Registration tab."
            />
          ) : (
            teachers.map((t) => {
              const tAllocs = activeAllocations.filter((a) => a.teacher_id === t.teacher_id);
              const isAdding = quickAddTeacherId === t.teacher_id;
              return (
                <section
                  key={t.teacher_id}
                  className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                    <div>
                      <h3 className="text-sm font-bold text-slate-900">
                        {t.full_name}{' '}
                        <span className="text-xs font-normal text-slate-500">
                          ({t.employee_code || t.email})
                        </span>
                      </h3>
                      <p className="text-xs text-slate-500">
                        {tAllocs.length} active student-subject assignment(s)
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => {
                        if (isAdding) {
                          setQuickAddTeacherId(null);
                        } else {
                          const firstStu = students[0];
                          setQuickAddTeacherId(t.teacher_id);
                          setQuickStudentId(firstStu?.student_id ?? '');
                          const elig = firstStu?.class_id
                            ? subjects.filter((s) => s.class_id === firstStu.class_id)
                            : subjects;
                          setQuickSubjectId(elig[0]?.id ?? '');
                        }
                      }}
                      className="rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
                    >
                      {isAdding ? 'Cancel' : '+ Add Student'}
                    </button>
                  </div>

                  {isAdding && (
                    <div className="mt-3 flex flex-wrap items-center gap-2 rounded-lg border border-brand-200 bg-brand-50/50 p-3">
                      <select
                        value={quickStudentId}
                        onChange={(e) => {
                          const sid = e.target.value;
                          setQuickStudentId(sid);
                          const stu = students.find((s) => s.student_id === sid);
                          const elig = stu?.class_id
                            ? subjects.filter((s) => s.class_id === stu.class_id)
                            : subjects;
                          setQuickSubjectId(elig[0]?.id ?? '');
                        }}
                        className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs"
                      >
                        {students.map((s) => (
                          <option key={s.student_id} value={s.student_id}>
                            {s.full_name} ({s.class_name ?? 'No class'})
                          </option>
                        ))}
                      </select>
                      <select
                        value={quickSubjectId}
                        onChange={(e) => setQuickSubjectId(e.target.value)}
                        className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs"
                      >
                        {(() => {
                          const stu = students.find((s) => s.student_id === quickStudentId);
                          const elig = stu?.class_id
                            ? subjects.filter((s) => s.class_id === stu.class_id)
                            : subjects;
                          return elig.map((s) => (
                            <option key={s.id} value={s.id}>
                              {s.name} ({s.code})
                            </option>
                          ));
                        })()}
                      </select>
                      <button
                        type="button"
                        onClick={() => void handleQuickAddStudent(t.teacher_id)}
                        className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
                      >
                        Assign
                      </button>
                    </div>
                  )}

                  {tAllocs.length === 0 ? (
                    <p className="mt-3 text-xs text-slate-400">
                      No students assigned yet. Click "+ Add Student" above to assign one.
                    </p>
                  ) : (
                    <ul className="mt-3 divide-y divide-slate-100">
                      {tAllocs.map((a) => {
                        const stu = students.find((s) => s.student_id === a.student_id);
                        const eligSubjects = stu?.class_id
                          ? subjects.filter((s) => s.class_id === stu.class_id)
                          : subjects;
                        return (
                          <li
                            key={a.id}
                            className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-sm"
                          >
                            <div>
                              <p className="font-semibold text-slate-800">{a.student_name}</p>
                              <p className="text-xs text-slate-500">
                                {stu?.class_name ?? 'Class'} • {stu?.board_display ?? stu?.education_board ?? ''}
                              </p>
                            </div>
                            <div className="flex items-center gap-2">
                              <select
                                value={a.subject_id}
                                onChange={(e) => void handleChangeSubject(a, e.target.value)}
                                className="rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-700"
                                title="Change assigned subject"
                              >
                                {eligSubjects.map((s) => (
                                  <option key={s.id} value={s.id}>
                                    {s.name} ({s.code})
                                  </option>
                                ))}
                              </select>
                              <button
                                type="button"
                                onClick={() => void deactivateTeacherAllocation(a.id).then(load)}
                                className="rounded-md border border-rose-200 px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-50"
                              >
                                Remove
                              </button>
                            </div>
                          </li>
                        );
                      })}
                    </ul>
                  )}
                </section>
              );
            })
          )}
        </div>
      )}

      {deletingTeacher && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="w-full max-w-md space-y-4 rounded-xl bg-white p-6 shadow-xl">
            <div>
              <h3 className="text-base font-bold text-rose-700">Remove Teacher Account</h3>
              <p className="mt-1 text-xs text-slate-600">
                Are you sure you want to permanently remove{' '}
                <span className="font-semibold text-slate-900">{deletingTeacher.full_name}</span>{' '}
                ({deletingTeacher.email})?
              </p>
              <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                Teachers who own question paper sets cannot be deleted to preserve exam history
                (you will see a safe warning instead). Uploaded learning materials are reassigned to
                your admin account. To pause access instead, toggle status to{' '}
                <span className="font-semibold">Inactive</span>.
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-1">
              <button
                type="button"
                disabled={isDeleting}
                onClick={() => setDeletingTeacher(null)}
                className="rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-60"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={isDeleting}
                onClick={() => void handleConfirmDeleteTeacher()}
                className="rounded-lg bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-60"
              >
                {isDeleting ? 'Removing...' : 'Delete Account'}
              </button>
            </div>
          </div>
        </div>
      )}

      {editingTeacher && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <form
            onSubmit={(e) => void handleSaveTeacherEdit(e)}
            className="w-full max-w-md space-y-4 rounded-xl bg-white p-6 shadow-xl"
          >
            <div>
              <h3 className="text-base font-bold text-slate-900">Edit Teacher Account</h3>
              <p className="text-xs text-slate-500">{editingTeacher.email}</p>
            </div>
            <div className="space-y-3">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Full Name
                </label>
                <input
                  value={editName}
                  onChange={(e) => setEditName(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  required
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Employee Code
                </label>
                <input
                  value={editEmpCode}
                  onChange={(e) => setEditEmpCode(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  New Password (leave blank to keep unchanged)
                </label>
                <div className="flex gap-1.5">
                  <input
                    type={editShowPassword ? 'text' : 'password'}
                    value={editPassword}
                    onChange={(e) => setEditPassword(e.target.value)}
                    placeholder="Minimum 8 characters"
                    className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    autoComplete="new-password"
                  />
                  <button
                    type="button"
                    onClick={() => setEditShowPassword((v) => !v)}
                    className="rounded-lg border border-slate-300 px-2.5 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                  >
                    {editShowPassword ? 'Hide' : 'Show'}
                  </button>
                </div>
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setEditingTeacher(null)}
                className="rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={savingEdit}
                className="rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
              >
                {savingEdit ? 'Saving...' : 'Save Changes'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
