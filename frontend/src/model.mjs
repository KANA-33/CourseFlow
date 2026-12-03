export const daysUntil = (task, today) => Math.round((Date.parse(task.due) - Date.parse(today)) / 86400000);
export const priorityScore = (task, today) => Math.max(0, 7 - daysUntil(task, today)) * 3 + task.effort * 2 + task.importance;
export const gradeQuiz = (questions, answers) => questions.reduce((score, q, i) => score + (answers[i] === q.answer ? 1 : 0), 0);
export function visibleTasks(tasks, {
  filter,
  status,
  done,
  sort,
  today,
  date
}) {
  return tasks.filter(t => (!date || (t.plannedDate || t.due) === date) && (filter === 'all' || t.course === filter) && (status === 'all' || (status === 'done' ? done.includes(t.id) : !done.includes(t.id)))).sort((a, b) => sort === 'due' ? `${a.due}T${a.dueTime || '23:59'}`.localeCompare(`${b.due}T${b.dueTime || '23:59'}`) : priorityScore(b, today) - priorityScore(a, today));
}

// Match Canvas-style current grades: ignore ungraded items and normalize
// across categories that actually contain graded work.
export function courseGrades(groups, events) {
  const categories = groups.map(group => {
    const graded = events.filter(e => e.category === group.id && Number.isFinite(e.score) && e.possible > 0);
    const earned = graded.reduce((sum, e) => sum + e.score, 0);
    const possible = graded.reduce((sum, e) => sum + e.possible, 0);
    return { ...group, earned, possible, percent: possible ? earned / possible * 100 : null };
  });
  const countedWeight = categories.reduce((sum, g) => sum + (g.percent === null ? 0 : g.weight), 0);
  const weighted = categories.reduce((sum, g) => sum + (g.percent === null ? 0 : g.percent * g.weight), 0);
  return { categories, total: countedWeight ? weighted / countedWeight : null };
}
