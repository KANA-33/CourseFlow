export function makeCanvasApi(base = 'http://localhost:8000', fetcher = fetch, mobileSession = null, { accountSession = null } = {}) {
  const useBearer = accountSession === 'bearer';
  let accessToken = null;

  async function request(path, options = {}) {
    if ((accountSession || path === '/api/v1/auth/login') && !/^https:\/\//i.test(base)) {
      throw new Error('Account sign-in requires an HTTPS API address. Set EXPO_PUBLIC_API_URL.');
    }
    const token = mobileSession ? await mobileSession.connect() : accessToken;
    let response;
    try {
      response = await fetcher(`${base}${path}`, {
      ...options, credentials: mobileSession || useBearer ? 'omit' : 'include', cache: 'no-store',
      headers: { 'Content-Type': 'application/json', ...(token?{Authorization:`Bearer ${token}`} : {}), ...options.headers },
      });
    } catch {
      throw new Error('Cannot reach the API. Check that the backend is running and this web address is allowed.');
    }
    if (!response.ok) {
      const messages = { 401: 'Your session has expired. Please sign in again.', 403: 'Access unavailable.',
        404: 'This item is no longer available.', 503: 'Local backend is not configured.' };
      const message = path === '/api/v1/auth/login' && response.status === 401
        ? 'The email or password is incorrect.'
        : messages[response.status] || `Request failed (${response.status}).`;
      const error = new Error(message);
      if(path.includes('/study-') || path.startsWith('/api/v1/canvas/connection')){
        try{const data=await response.json();if(typeof data.detail==='string')error.message=data.detail;}catch{}
      }
      error.status = response.status;
      throw error;
    }
    return response.status === 204 ? null : response.json();
  }
  return {
    connect: () => mobileSession?mobileSession.connect():request('/api/v1/development/session', { method: 'POST' }),
    async signIn(email, password) {
      const session = await request('/api/v1/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      });
      if (useBearer) {
        if (!session?.access_token) throw new Error('The server did not return a mobile session.');
        accessToken = session.access_token;
      }
    },
    async signOut() {
      try {
        await request('/api/v1/auth/logout', { method: 'POST' });
      } catch (error) {
        if (error.status !== 401) throw error;
      }
      accessToken = null;
    },
    clearSession() { accessToken = null; },
    canvasConnection: () => request('/api/v1/canvas/connection'),
    authorizeCanvas: () => request('/api/v1/canvas/connection/authorize', { method: 'POST' }),
    disconnectCanvas: () => request('/api/v1/canvas/connection', { method: 'DELETE' }),
    courses: () => request('/api/v1/courses'),
    profile: () => request('/api/v1/me'),
    syncStatus: () => request('/api/v1/canvas/sync'),
    syncCanvas: () => request('/api/v1/canvas/sync', {method:'POST'}),
    calendar: (courseIds, start, end) => {
      const params=new URLSearchParams({start,end});
      courseIds.forEach(id=>params.append('course_ids',String(id)));
      return request(`/api/v1/calendar?${params}`);
    },
    assignments: id => request(`/api/v1/courses/${id}/assignments`),
    modules: id => request(`/api/v1/courses/${id}/modules`),
    syllabus: id => request(`/api/v1/courses/${id}/syllabus`),
    grades: id => request(`/api/v1/courses/${id}/grades`),
    studySources: id => request(`/api/v1/courses/${id}/study-sources`),
    prepareStudySource: (course,file) => request(`/api/v1/courses/${course}/study-sources/${file}/prepare`,{method:'POST'}),
    studyHistory: course => request(`/api/v1/courses/${course}/study-content`),
    generateStudy: (course,body) => request(`/api/v1/courses/${course}/study-content`,{method:'POST',body:JSON.stringify(body)}),
    submitStudyQuiz: (course,id,answers) => request(`/api/v1/courses/${course}/study-content/${id}/attempts`,{method:'POST',body:JSON.stringify({answers})}),
    moduleItems: (course,module) => request(`/api/v1/courses/${course}/modules/${module}/items`),
    moduleContent: (course,module,item) => request(`/api/v1/courses/${course}/modules/${module}/items/${item}/content`),
    files: course => request(`/api/v1/courses/${course}/files`),
    fileContent: (course,file) => request(`/api/v1/courses/${course}/files/${file}/content`),
    tasks: () => request('/api/v1/tasks?include_done=true'),
    addTask: task => request('/api/v1/tasks', { method: 'POST', body: JSON.stringify(task) }),
    updateTask: (id, status) => request(`/api/v1/tasks/${id}`, { method: 'PATCH', body: JSON.stringify({ status }) }),
  };
}

export function deadlineOrder(items) {
  return [...items].sort((a, b) => {
    const first = a.due_at ? Date.parse(a.due_at) : Infinity;
    const second = b.due_at ? Date.parse(b.due_at) : Infinity;
    return first === second ? a.id - b.id : first - second;
  });
}
