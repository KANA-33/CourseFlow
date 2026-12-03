export function resolveApiBase({override,platform,hostname,hostUri}) {
  if(override)return override.replace(/\/+$/,'');
  if(platform==='web')return `http://${hostname || 'localhost'}:8000`;
  if(hostUri){
    const host=new URL(hostUri.includes('://')?hostUri:`http://${hostUri}`).hostname;
    if(host.endsWith('.exp.direct'))throw new Error('Expo tunnel does not expose the backend. Use LAN mode or set EXPO_PUBLIC_API_URL.');
    return `http://${host}:8000`;
  }
  return platform==='android'?'http://10.0.2.2:8000':'http://localhost:8000';
}

export function createMobileSession(base, fetcher = fetch, now = () => Date.now() / 1000) {
  let token = null;
  let expiry = 0;
  let pending = null;

  function pairingRequired() {
    const error = new Error('Enter the pairing code from the backend terminal.');
    error.status = 401;
    return error;
  }

  async function start(pairingCode, previousToken) {
    const headers = { 'Content-Type': 'application/json' };
    if (previousToken) headers.Authorization = `Bearer ${previousToken}`;
    const response = await fetcher(`${base}/api/v1/development/mobile/session`, {
      method: 'POST',
      headers,
      credentials: 'omit',
      cache: 'no-store',
      body: pairingCode ? JSON.stringify({ pairing_code: pairingCode }) : undefined,
    });
    if (!response.ok) {
      if (response.status === 401) {
        token = null;
        expiry = 0;
        if (pairingCode) throw new Error('Pairing code is invalid, expired, or already used.');
        throw pairingRequired();
      }
      throw new Error(response.status === 403
        ? 'Mobile access is disabled or this is not a local-network connection.'
        : 'Could not connect to the backend.');
    }
    const data = await response.json();
    token = data.access_token;
    expiry = data.expires_at;
    return token;
  }

  function request(pairingCode, previousToken) {
    if (!pending) pending = start(pairingCode, previousToken).finally(() => { pending = null; });
    return pending;
  }

  async function connect() {
    if (pending) return pending;
    if (token && expiry > now() + 30) return token;
    if (!token || expiry <= now()) throw pairingRequired();
    return request(null, token);
  }

  return { connect, pair: code => request(code.trim(), null) };
}
