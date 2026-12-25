import { FormEvent, useCallback, useEffect, useState } from 'react';
import {
  createStudent,
  createTeacherAllocation,
  deactivateTeacherAllocation,
  deleteStudent,
  listClasses,
  listStudents,
  listSubjects,
  listTeacherAllocations,
  listTeachers,
  mapStudentSubject,
  updateStudentStatus,
  type EducationBoard,
  type SchoolClass,
  type StudentRecord,
  type Subject,
  type TeacherAllocation,
  type TeacherRecord,
} from '../api/client';
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews';

type StudentSubTab = 'registration' | 'allocation' | 'assigned';

export function StudentsPage() {
  const [tab, setTab] = useState<StudentSubTab>('registration');
  const [students, setStudents] = useState<StudentRecord[]>([]);
  const [teachers, setTeachers] = useState<TeacherRecord[]>([]);
  const [classes, setClasses] = useState<SchoolClass[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [allocations, setAllocations] = useState<TeacherAllocation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [phone, setPhone] = useState('');
  const [classId, setClassId] = useState('');
  const [educationBoard, setEducationBoard] = useState<EducationBoard>('CBSE');
  const [otherBoardName, setOtherBoardName] = useState('');
  const [batchName, setBatchName] = useState('');
  const [parentName, setParentName] = useState('');
  const [parentEmail, setParentEmail] = useState('');
  const [parentPhone, setParentPhone] = useState('');
  const [parentPassword, setParentPassword] = useState('');
  const [selectedSubjects, setSelectedSubjects] = useState<string[]>([]);

  const [editingStudent, setEditingStudent] = useState<StudentRecord | null>(null);
  const [editName, setEditName] = useState('');
  const [editParentPhone, setEditParentPhone] = useState('');
  const [editPassword, setEditPassword] = useState('');
  const [editShowPassword, setEditShowPassword] = useState(false);
  const [savingEdit, setSavingEdit] = useState(false);

  const [deletingStudent, setDeletingStudent] = useState<StudentRecord | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);

  // Allocation tab state
  const [allocStudentId, setAllocStudentId] = useState('');
  const [allocTeacherId, setAllocTeacherId] = useState('');
  const [allocSubjectId, setAllocSubjectId] = useState('');

  // Quick-assign inside "Students Assigned" tab
  const [quickAddStudentId, setQuickAddStudentId] = useState<string | null>(null);
  const [quickTeacherId, setQuickTeacherId] = useState('');
  const [quickSubjectId, setQuickSubjectId] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sList, tList, cList, subjList, aList] = await Promise.all([
        listStudents(),
        listTeachers(),
        listClasses(),
        listSubjects(),
        listTeacherAllocations(),
      ]);
      setStudents(sList);
      setTeachers(tList);
      setClasses(cList);
      setSubjects(subjList);
      setAllocations(aList);
      if (!classId && cList[0]) setClassId(cList[0].id);
      if (!allocStudentId && sList[0]) setAllocStudentId(sList[0].student_id);
      if (!allocTeacherId && tList[0]) setAllocTeacherId(tList[0].teacher_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load students.');
    } finally {
      setLoading(false);
    }
  }, [allocStudentId, allocTeacherId, classId]);

  useEffect(() => {
    void load();
  }, [load]);

  const toggleSubject = (id: string) => {
    setSelectedSubjects((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id],
    );
  };

  const handleRegister = async (e: FormEvent) => {
    e.preventDefault();
    if (!fullName.trim() || !email.includes('@') || !classId) {
      setError('Student name, valid email, and class are required.');
      return;
    }
    if (educationBoard === 'OTHER' && otherBoardName.trim().length < 2) {
      setError('Please enter the custom education board name (at least 2 characters).');
      return;
    }
    const cleanedParentPhone = parentPhone.trim();
    const parentPhoneDigits = cleanedParentPhone.replace(/\D/g, '');
    if (!parentName.trim() || !parentEmail.includes('@')) {
      setError('Parent full name and valid parent email are required.');
      return;
    }
    if (parentPhoneDigits.length < 10 || parentPhoneDigits.length > 15) {
      setError('Parent WhatsApp phone number is mandatory (10 to 15 digits, e.g., +919876543210).');
      return;
    }
    if (password && password.length < 8) {
      setError('Student initial password must be at least 8 characters.');
      return;
    }
    if (parentPassword && parentPassword.length < 8) {
      setError('Parent initial password must be at least 8 characters.');
      return;
    }
    const targetClass = classes.find((c) => c.id === classId);
    try {
      setError(null);
      setNotice(null);
      await createStudent({
        full_name: fullName.trim(),
        email: email.trim(),
        password: password || undefined,
        phone: phone.trim() || undefined,
        class_id: classId,
        academic_year: targetClass?.academic_year ?? '2026-2027',
        education_board: educationBoard,
        other_board_name: educationBoard === 'OTHER' ? otherBoardName.trim() : undefined,
        batch_name: batchName.trim() || undefined,
        subject_ids: selectedSubjects,
        parent: {
          full_name: parentName.trim(),
          email: parentEmail.trim(),
          phone: cleanedParentPhone,
          relationship: 'guardian',
          password: parentPassword || undefined,
        },
      });
      setFullName('');
      setEmail('');
      setPassword('');
      setPhone('');
      setEducationBoard('CBSE');
      setOtherBoardName('');
      setBatchName('');
      setParentName('');
      setParentEmail('');
      setParentPhone('');
      setParentPassword('');
      setSelectedSubjects([]);
      setNotice('Student registered successfully.');
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to register student.');
    }
  };

  const openEdit = (st: StudentRecord) => {
    setEditingStudent(st);
    setEditName(st.full_name);
    setEditParentPhone(st.parent_phones?.[0] ?? '');
    setEditPassword('');
    setEditShowPassword(false);
    setError(null);
    setNotice(null);
  };

  const handleSaveEdit = async (e: FormEvent) => {
    e.preventDefault();
    if (!editingStudent) return;
    if (editName.trim().length < 2) {
      setError('Full name must be at least 2 characters.');
      return;
    }
    const cleanedParentPhone = editParentPhone.trim();
    if (cleanedParentPhone) {
      const digits = cleanedParentPhone.replace(/\D/g, '');
      if (digits.length < 10 || digits.length > 15) {
        setError('Parent WhatsApp phone number must contain 10 to 15 digits.');
        return;
      }
    }
    if (editPassword && editPassword.length < 8) {
      setError('New password must be at least 8 characters.');
      return;
    }
    setSavingEdit(true);
    setError(null);
    try {
      await updateStudentStatus(editingStudent.student_id, {
        full_name: editName.trim(),
        password: editPassword || undefined,
        parent_phone:
          cleanedParentPhone && editingStudent.parent_names.length > 0
            ? cleanedParentPhone
            : undefined,
      });
      setEditingStudent(null);
      setEditPassword('');
      setNotice(
        editPassword
          ? 'Student details and password updated successfully.'
          : 'Student details updated successfully.',
      );
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update student.');
    } finally {
      setSavingEdit(false);
    }
  };

  const handleConfirmDeleteStudent = async () => {
    if (!deletingStudent) return;
    setIsDeleting(true);
    setError(null);
    setNotice(null);
    try {
      await deleteStudent(deletingStudent.student_id);
      const removedName = deletingStudent.full_name;
      setDeletingStudent(null);
      setNotice(`Permanently removed student account: ${removedName}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to remove student account.');
      setDeletingStudent(null);
    } finally {
      setIsDeleting(false);
    }
  };

  const handleAllocateTeacher = async (e: FormEvent) => {
    e.preventDefault();
    if (!allocStudentId || !allocTeacherId || !allocSubjectId) {
      setError('Select student, teacher, and subject.');
      return;
    }
    const stu = students.find((s) => s.student_id === allocStudentId);
    try {
      setError(null);
      await createTeacherAllocation({
        teacher_id: allocTeacherId,
        student_id: allocStudentId,
        subject_id: allocSubjectId,
        academic_year: stu?.academic_year ?? '2026-2027',
      });
      setNotice('Teacher allocated to student successfully.');
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to allocate teacher.');
    }
  };

  const handleQuickAssignTeacher = async (stu: StudentRecord) => {
    if (!quickTeacherId || !quickSubjectId) {
      setError('Select teacher and subject.');
      return;
    }
    try {
      setError(null);
      await createTeacherAllocation({
        teacher_id: quickTeacherId,
        student_id: stu.student_id,
        subject_id: quickSubjectId,
        academic_year: stu.academic_year,
      });
      setQuickAddStudentId(null);
      setNotice('Teacher assigned to student.');
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to assign teacher.');
    }
  };

  const handleChangeTeacher = async (alloc: TeacherAllocation, newTeacherId: string) => {
    if (!newTeacherId || newTeacherId === alloc.teacher_id) return;
    const stu = students.find((s) => s.student_id === alloc.student_id);
    try {
      setError(null);
      await deactivateTeacherAllocation(alloc.id);
      await createTeacherAllocation({
        teacher_id: newTeacherId,
        student_id: alloc.student_id,
        subject_id: alloc.subject_id,
        academic_year: stu?.academic_year ?? alloc.academic_year ?? '2026-2027',
      });
      setNotice('Assigned teacher updated.');
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to change teacher.');
    }
  };

  if (loading && students.length === 0) return <LoadingState message="Loading students..." />;

  const activeAllocations = allocations.filter((a) => a.is_active);
  const allocStu = students.find((s) => s.student_id === allocStudentId);
  const allocEligibleSubjects = allocStu?.class_id
    ? subjects.filter((sub) => sub.class_id === allocStu.class_id)
    : subjects;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Student Management</h2>
          <p className="text-sm text-slate-500">
            Organize student registration, subject/teacher allocations, and assigned teachers.
          </p>
        </div>

        {/* Sub-dashboard switcher */}
        <div className="inline-flex rounded-xl border border-slate-200 bg-white p-1 shadow-sm">
          {(
            [
              { key: 'registration', label: `Registration (${students.length})` },
              { key: 'allocation', label: 'Allocation' },
              { key: 'assigned', label: 'Students Assigned' },
            ] as { key: StudentSubTab; label: string }[]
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
            onSubmit={(e) => void handleRegister(e)}
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4"
          >
            <h3 className="text-sm font-semibold text-slate-900">Register New Student</h3>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <input
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Student Full Name"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                required
              />
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="student@perc.edu"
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
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="Phone (optional)"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <select
                value={classId}
                onChange={(e) => {
                  setClassId(e.target.value);
                  setSelectedSubjects([]);
                }}
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                required
              >
                {classes.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} ({c.academic_year})
                  </option>
                ))}
              </select>
              <select
                value={educationBoard}
                onChange={(e) => {
                  const next = e.target.value as EducationBoard;
                  setEducationBoard(next);
                  if (next !== 'OTHER') setOtherBoardName('');
                }}
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                required
              >
                <option value="CBSE">Board: CBSE</option>
                <option value="ICSE">Board: ICSE</option>
                <option value="STATE_BOARD">Board: State Board</option>
                <option value="OTHER">Board: Other</option>
              </select>
              {educationBoard === 'OTHER' && (
                <input
                  value={otherBoardName}
                  onChange={(e) => setOtherBoardName(e.target.value)}
                  placeholder="Enter custom board name"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  required
                />
              )}
              <input
                value={batchName}
                onChange={(e) => setBatchName(e.target.value)}
                placeholder="Batch (e.g., Morning)"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                value={parentName}
                onChange={(e) => setParentName(e.target.value)}
                placeholder="Parent Name *"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                required
              />
              <input
                type="email"
                value={parentEmail}
                onChange={(e) => setParentEmail(e.target.value)}
                placeholder="Parent Email *"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                required
              />
              <input
                type="tel"
                value={parentPhone}
                onChange={(e) => setParentPhone(e.target.value)}
                placeholder="Parent WhatsApp Phone * (+91...)"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                required
              />
              <input
                type="password"
                value={parentPassword}
                onChange={(e) => setParentPassword(e.target.value)}
                placeholder="Parent Password (min 8 chars, optional)"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                autoComplete="new-password"
              />
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <span className="text-xs font-semibold text-slate-600">Assign Subjects:</span>
              {subjects.filter((s) => !classId || s.class_id === classId).length === 0 ? (
                <span className="text-xs text-slate-400">
                  No subjects created for this class yet.
                </span>
              ) : (
                subjects
                  .filter((s) => !classId || s.class_id === classId)
                  .map((s) => (
                    <label key={s.id} className="flex items-center gap-1.5 text-xs text-slate-700">
                      <input
                        type="checkbox"
                        checked={selectedSubjects.includes(s.id)}
                        onChange={() => toggleSubject(s.id)}
                      />
                      <span>{s.name}</span>
                    </label>
                  ))
              )}
            </div>

            <button
              type="submit"
              className="rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700"
            >
              Register Student
            </button>
          </form>

          {students.length === 0 ? (
            <EmptyState
              title="No students registered"
              description="Use the form above to enroll students."
            />
          ) : (
            <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Student</th>
                    <th className="px-4 py-3">Class & Board</th>
                    <th className="px-4 py-3">Parent</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {students.map((st) => (
                    <tr key={st.student_id}>
                      <td className="px-4 py-3">
                        <p className="font-semibold text-slate-800">{st.full_name}</p>
                        <p className="text-xs text-slate-500">{st.email}</p>
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-600">
                        <div>
                          {st.class_name ?? 'Unassigned'} {st.batch_name ? `• ${st.batch_name}` : ''}
                        </div>
                        <span className="mt-1 inline-block rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
                          {st.board_display ?? st.education_board}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-600">
                        <div>
                          {st.parent_names.length > 0 ? st.parent_names.join(', ') : 'Not linked'}
                        </div>
                        {st.parent_phones && st.parent_phones.length > 0 ? (
                          <div className="mt-0.5 text-[11px] font-medium text-emerald-700">
                            WhatsApp: {st.parent_phones[0]}
                          </div>
                        ) : (
                          <div className="mt-0.5 text-[11px] font-medium text-amber-600">
                            Missing parent phone
                          </div>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <button
                          type="button"
                          onClick={() =>
                            void updateStudentStatus(st.student_id, {
                              is_active: !st.is_active,
                            }).then(load)
                          }
                          className={`rounded-full px-2.5 py-1 text-xs font-semibold ${
                            st.is_active
                              ? 'bg-emerald-100 text-emerald-700'
                              : 'bg-rose-100 text-rose-700'
                          }`}
                        >
                          {st.is_active ? 'Active' : 'Inactive'}
                        </button>
                      </td>
                      <td className="px-4 py-3 text-right">
                        <div className="inline-flex items-center justify-end gap-1.5">
                          <button
                            type="button"
                            onClick={() => openEdit(st)}
                            className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                          >
                            Edit / Password
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setError(null);
                              setNotice(null);
                              setDeletingStudent(st);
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
        </div>
      )}

      {tab === 'allocation' && (
        <div className="space-y-6">
          <form
            onSubmit={(e) => void handleAllocateTeacher(e)}
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3"
          >
            <h3 className="text-sm font-semibold text-slate-900">Assign Teacher to Student</h3>
            <div className="grid gap-3 sm:grid-cols-3">
              <select
                value={allocStudentId}
                onChange={(e) => {
                  const sid = e.target.value;
                  setAllocStudentId(sid);
                  const stu = students.find((s) => s.student_id === sid);
                  const elig = stu?.class_id
                    ? subjects.filter((sub) => sub.class_id === stu.class_id)
                    : subjects;
                  setAllocSubjectId(elig[0]?.id ?? '');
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
                value={allocTeacherId}
                onChange={(e) => setAllocTeacherId(e.target.value)}
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {teachers.map((t) => (
                  <option key={t.teacher_id} value={t.teacher_id}>
                    {t.full_name}
                  </option>
                ))}
              </select>
              <select
                value={allocSubjectId}
                onChange={(e) => setAllocSubjectId(e.target.value)}
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {allocEligibleSubjects.map((sub) => (
                  <option key={sub.id} value={sub.id}>
                    {sub.name} ({sub.code})
                  </option>
                ))}
              </select>
            </div>
            <button
              type="submit"
              className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
            >
              Allocate Teacher
            </button>
          </form>

          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="mb-3 text-sm font-semibold text-slate-900">
              Enroll Student in Subjects
            </h3>
            {students.length === 0 ? (
              <EmptyState title="No students yet" description="Register students first." />
            ) : (
              <div className="divide-y divide-slate-100">
                {students.map((st) => (
                  <div
                    key={st.student_id}
                    className="flex flex-wrap items-center justify-between gap-2 py-3"
                  >
                    <div>
                      <p className="text-sm font-semibold text-slate-800">{st.full_name}</p>
                      <p className="text-xs text-slate-500">
                        {st.class_name ?? 'Unassigned'} • {st.board_display ?? st.education_board}
                      </p>
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {subjects
                        .filter((sub) => !st.class_id || sub.class_id === st.class_id)
                        .map((sub) => {
                          const assigned = st.subject_ids.includes(sub.id);
                          return (
                            <button
                              key={sub.id}
                              type="button"
                              disabled={assigned}
                              onClick={() =>
                                void mapStudentSubject({
                                  student_id: st.student_id,
                                  subject_id: sub.id,
                                  academic_year: st.academic_year,
                                }).then(load)
                              }
                              className={`rounded px-2.5 py-1 text-xs ${
                                assigned
                                  ? 'bg-brand-50 font-semibold text-brand-700'
                                  : 'border border-dashed border-slate-300 text-slate-500 hover:text-slate-900'
                              }`}
                            >
                              {assigned ? sub.code : `+ ${sub.code}`}
                            </button>
                          );
                        })}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      )}

      {tab === 'assigned' && (
        <div className="space-y-4">
          {students.length === 0 ? (
            <EmptyState
              title="No students available"
              description="Register students first in the Registration tab."
            />
          ) : (
            students.map((st) => {
              const sAllocs = activeAllocations.filter((a) => a.student_id === st.student_id);
              const isAdding = quickAddStudentId === st.student_id;
              const eligSubjects = st.class_id
                ? subjects.filter((s) => s.class_id === st.class_id)
                : subjects;
              return (
                <section
                  key={st.student_id}
                  className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                    <div>
                      <h3 className="text-sm font-bold text-slate-900">{st.full_name}</h3>
                      <p className="text-xs text-slate-500">
                        {st.class_name ?? 'Unassigned'} • {st.board_display ?? st.education_board} •{' '}
                        {sAllocs.length} assigned teacher(s)
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => {
                        if (isAdding) {
                          setQuickAddStudentId(null);
                        } else {
                          setQuickAddStudentId(st.student_id);
                          setQuickTeacherId(teachers[0]?.teacher_id ?? '');
                          setQuickSubjectId(eligSubjects[0]?.id ?? '');
                        }
                      }}
                      className="rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
                    >
                      {isAdding ? 'Cancel' : '+ Assign Teacher'}
                    </button>
                  </div>

                  {isAdding && (
                    <div className="mt-3 flex flex-wrap items-center gap-2 rounded-lg border border-brand-200 bg-brand-50/50 p-3">
                      <select
                        value={quickTeacherId}
                        onChange={(e) => setQuickTeacherId(e.target.value)}
                        className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs"
                      >
                        {teachers.map((t) => (
                          <option key={t.teacher_id} value={t.teacher_id}>
                            {t.full_name}
                          </option>
                        ))}
                      </select>
                      <select
                        value={quickSubjectId}
                        onChange={(e) => setQuickSubjectId(e.target.value)}
                        className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs"
                      >
                        {eligSubjects.map((s) => (
                          <option key={s.id} value={s.id}>
                            {s.name} ({s.code})
                          </option>
                        ))}
                      </select>
                      <button
                        type="button"
                        onClick={() => void handleQuickAssignTeacher(st)}
                        className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
                      >
                        Assign
                      </button>
                    </div>
                  )}

                  {sAllocs.length === 0 ? (
                    <p className="mt-3 text-xs text-slate-400">
                      No teachers assigned to this student yet.
                    </p>
                  ) : (
                    <ul className="mt-3 divide-y divide-slate-100">
                      {sAllocs.map((a) => (
                        <li
                          key={a.id}
                          className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-sm"
                        >
                          <div>
                            <p className="font-semibold text-slate-800">{a.subject_name}</p>
                            <p className="text-xs text-slate-500">Academic Year: {a.academic_year}</p>
                          </div>
                          <div className="flex items-center gap-2">
                            <select
                              value={a.teacher_id}
                              onChange={(e) => void handleChangeTeacher(a, e.target.value)}
                              className="rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-700"
                              title="Change assigned teacher"
                            >
                              {teachers.map((t) => (
                                <option key={t.teacher_id} value={t.teacher_id}>
                                  {t.full_name}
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
                      ))}
                    </ul>
                  )}
                </section>
              );
            })
          )}
        </div>
      )}

      {deletingStudent && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="w-full max-w-md space-y-4 rounded-xl bg-white p-6 shadow-xl">
            <div>
              <h3 className="text-base font-bold text-rose-700">Remove Student Account</h3>
              <p className="mt-1 text-xs text-slate-600">
                Are you sure you want to permanently remove{' '}
                <span className="font-semibold text-slate-900">{deletingStudent.full_name}</span>{' '}
                ({deletingStudent.email})?
              </p>
              <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                This permanently deletes the student's login account, enrollments, attempts,
                attendance, doubts, and reports. If you only want to suspend access temporarily,
                cancel and toggle their status to <span className="font-semibold">Inactive</span>.
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-1">
              <button
                type="button"
                disabled={isDeleting}
                onClick={() => setDeletingStudent(null)}
                className="rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-60"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={isDeleting}
                onClick={() => void handleConfirmDeleteStudent()}
                className="rounded-lg bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-60"
              >
                {isDeleting ? 'Removing...' : 'Delete Account'}
              </button>
            </div>
          </div>
        </div>
      )}

      {editingStudent && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <form
            onSubmit={(e) => void handleSaveEdit(e)}
            className="w-full max-w-md space-y-4 rounded-xl bg-white p-6 shadow-xl"
          >
            <div>
              <h3 className="text-base font-bold text-slate-900">Edit Student Account</h3>
              <p className="text-xs text-slate-500">{editingStudent.email}</p>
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
              {editingStudent.parent_names.length > 0 && (
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Parent WhatsApp Phone ({editingStudent.parent_names[0]})
                  </label>
                  <input
                    type="tel"
                    value={editParentPhone}
                    onChange={(e) => setEditParentPhone(e.target.value)}
                    placeholder="+91 9876543210"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    required
                  />
                </div>
              )}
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
                onClick={() => setEditingStudent(null)}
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
