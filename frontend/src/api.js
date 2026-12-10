import {Platform} from 'react-native';
import Constants from 'expo-constants';
import {makeCanvasApi} from './canvasApi.mjs';
import {createMobileSession,resolveApiBase} from './mobileConnection.mjs';

export const apiBase=resolveApiBase({override:process.env.EXPO_PUBLIC_API_URL,platform:Platform.OS,
  hostname:typeof window!=='undefined'?window.location?.hostname:null,
  hostUri:Constants.expoConfig?.hostUri || Constants.expoGoConfig?.debuggerHost});
export const accountAuthEnabled = process.env.EXPO_PUBLIC_ACCOUNT_AUTH === 'true';
const accountSession = accountAuthEnabled ? (Platform.OS === 'web' ? 'cookie' : 'bearer') : null;
const mobileSession = !accountAuthEnabled && Platform.OS !== 'web' ? createMobileSession(apiBase) : null;
export const api = makeCanvasApi(apiBase, fetch, mobileSession, { accountSession,
  allowLocalAccountHttp:process.env.EXPO_PUBLIC_ALLOW_LOCAL_AUTH==='true' });
