import {Platform} from 'react-native';
import Constants from 'expo-constants';
import {makeCanvasApi} from './canvasApi.mjs';
import {createMobileSession,resolveApiBase} from './mobileConnection.mjs';

export const apiBase=resolveApiBase({override:process.env.EXPO_PUBLIC_API_URL,platform:Platform.OS,
  hostname:typeof window!=='undefined'?window.location?.hostname:null,
  hostUri:Constants.expoConfig?.hostUri || Constants.expoGoConfig?.debuggerHost});
export const mobileSession=Platform.OS==='web'?null:createMobileSession(apiBase);
export const api=makeCanvasApi(apiBase,fetch,mobileSession);
