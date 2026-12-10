export function makeCanvasApi(base = 'http://localhost:8000', fetcher = fetch, mobileSession = null, { accountSession = null, allowLocalAccountHttp = false } = {}) {
  const useBearer = accountSession === 'bearer';
  let accessToken = null;
  const sessionListeners=new Set();
  const localHttp=allowLocalAccountHttp && /^http:\/\/(localhost|127\.0\.0\.1|\[::1\])(?::\d+)?\/?$/i.test(base);

  async function request(path, options = {}) {
    if ((accountSession || ['/api/v1/auth/login','/api/v1/auth/register'].includes(path)) && !/^https:\/\//i.test(base) && !localHttp) {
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
      if(accountSession && response.status===401 && !['/api/v1/auth/login','/api/v1/auth/register'].includes(path)){
        accessToken=null;sessionListeners.forEach(handler=>handler());
      }
      const messages = { 401: 'Your session has expired. Please sign in again.', 403: 'Access unavailable.',
        404: 'This item is no longer available.', 429:'Too many sign-in attempts. Please try again later.',503: 'Local backend is not configured.' };
      const message = path === '/api/v1/auth/login' && response.status === 401
        ? 'The email or password is incorrect.'
        : messages[response.status] || `Request failed (${response.status}).`;
      const error = new Error(message);
      if(path.includes('/study-') || path.startsWith('/api/v1/canvas/connection') || path==='/api/v1/auth/register'){
        try{const data=await response.json();if(typeof data.detail==='string')error.message=data.detail;
          else if(Array.isArray(data.detail)&&data.detail[0]?.msg)error.message=data.detail[0].msg;}catch{}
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
        body: JSON.stringify({ email, password, ...(useBearer?{session_type:'bearer'}:{}) }),
      });
      if (useBearer) {
        if (!session?.access_token) throw new Error('The server did not return a mobile session.');
        accessToken = session.access_token;
      }
    },
    async register(displayName,email,password,confirmPassword) {
      const session=await request('/api/v1/auth/register',{method:'POST',body:JSON.stringify({
        display_name:displayName,email,password,confirm_password:confirmPassword,...(useBearer?{session_type:'bearer'}:{})})});
      if(useBearer){if(!session?.access_token)throw new Error('The server did not return a mobile session.');accessToken=session.access_token;}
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
    onSessionExpired(handler) {sessionListeners.add(handler);return()=>sessionListeners.delete(handler);},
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
    studySourceScope: (course,file) => request(`/api/v1/courses/${course}/study-sources/${file}/scope`),
    studySourceContent: (course,file) => request(`/api/v1/courses/${course}/study-sources/${file}/content`),
    prepareStudySource: (course,file) => request(`/api/v1/courses/${course}/study-sources/${file}/prepare`,{method:'POST'}),
    studyHistory: course => request(`/api/v1/courses/${course}/study-content`),
    studyVideos: (course,id) => request(`/api/v1/courses/${course}/study-content/${id}/videos`,{method:'POST'}),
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
