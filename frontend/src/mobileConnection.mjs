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

export function createMobileSession(base,fetcher=fetch,now=()=>Date.now()/1000) {
  let token=null,expiry=0,pending=null;
  async function start(){
    const response=await fetcher(`${base}/api/v1/development/mobile/session`,{
      method:'POST',headers:{'Content-Type':'application/json'},credentials:'omit',cache:'no-store'});
    if(!response.ok){
      token=null;expiry=0;
      const error=new Error(response.status===403?'Mobile access is disabled or this is not a local-network connection.':'Could not connect to the backend.');
      error.status=response.status;throw error;
    }
    const data=await response.json();token=data.access_token;expiry=data.expires_at;return token;
  }
  async function connect(){
    if(token&&expiry>now()+30)return token;
    if(!pending)pending=start().finally(()=>{pending=null;});
    return pending;
  }
  return {connect};
}
